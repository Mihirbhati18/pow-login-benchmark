//! Lets a web page call Tor's Equi-X solver.
//! The caller writes a challenge of up to 40 bytes, calls `solve`, then reads 16-byte solutions.

use std::cell::RefCell;

const CHALLENGE: usize = 40;
const SOLUTION: usize = 16;
const MAX_SOLUTIONS: usize = 8;

struct Buffers {
    challenge: [u8; CHALLENGE],
    solutions: [u8; SOLUTION * MAX_SOLUTIONS],
}

thread_local! {
    static BUFFERS: RefCell<Buffers> = const {
        RefCell::new(Buffers { challenge: [0; CHALLENGE], solutions: [0; SOLUTION * MAX_SOLUTIONS] })
    };
    static MEMORY: RefCell<Option<equix::SolverMemory>> = const { RefCell::new(None) };
}

#[unsafe(no_mangle)]
pub extern "C" fn challenge_ptr() -> *mut u8 {
    BUFFERS.with_borrow_mut(|b| b.challenge.as_mut_ptr())
}

#[unsafe(no_mangle)]
pub extern "C" fn solutions_ptr() -> *mut u8 {
    BUFFERS.with_borrow_mut(|b| b.solutions.as_mut_ptr())
}

/// Solves the first `length` challenge bytes. Returns the number of solutions, or -1 when this
/// challenge cannot be used (try the next nonce).
#[unsafe(no_mangle)]
pub extern "C" fn solve(length: usize) -> i32 {
    BUFFERS.with_borrow_mut(|b| {
        let Ok(puzzle) = equix::EquiX::new(&b.challenge[..length.min(CHALLENGE)]) else { return -1 };
        MEMORY.with_borrow_mut(|memory| {
            let found = puzzle.solve_with_memory(memory.get_or_insert_with(equix::SolverMemory::new));
            for (slot, solution) in b.solutions.chunks_exact_mut(SOLUTION).zip(found.iter()) {
                slot.copy_from_slice(&solution.to_bytes());
            }
            found.len().min(MAX_SOLUTIONS) as i32
        })
    })
}

/// Checks the first solution in the buffer against the challenge. Returns 1 if it is valid.
/// This path does not use the solver.
#[unsafe(no_mangle)]
pub extern "C" fn verify(length: usize) -> i32 {
    BUFFERS.with_borrow(|b| {
        let mut bytes = [0u8; SOLUTION];
        bytes.copy_from_slice(&b.solutions[..SOLUTION]);
        equix::Solution::try_from_bytes(&bytes)
            .is_ok_and(|s| equix::verify(&b.challenge[..length.min(CHALLENGE)], &s).is_ok()) as i32
    })
}
