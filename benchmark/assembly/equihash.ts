// Equihash puzzle solver (Wagner's algorithm) with k = 5 and a chosen collision size.
//
// Goal: find 32 different list entries whose hashes XOR to zero in the first n bits,
// n = 6 * bits. The list has 2^(bits + 1) entries, so `bits` sets the memory needed.
//
// Entry i is a 16-byte slice of BLAKE2b-512(seed 32 | part 4 | nonce 4 | block 4), numbers
// big-endian, where block = i / 4 and slice = i % 4. This follows the Equihash design but
// is not byte-compatible with Zcash, which packs its hashes differently.
//
// Work is split into short calls driven by the worker, so browsers can switch to
// optimised code part-way through the first puzzle.

const ROUNDS = 5;
const SEED = memory.data(40); // seed, part, nonce
const SOLUTION = memory.data(128); // 32 entry numbers
const STATE = memory.data(64); // BLAKE2b h
const V = memory.data(128);
const M = memory.data(128);
const IV = memory.data<u64>([
  0x6a09e667f3bcc908, 0xbb67ae8584caa73b, 0x3c6ef372fe94f82b, 0xa54ff53a5f1d36f1,
  0x510e527fade682d1, 0x9b05688c2b3e6c1f, 0x1f83d9abfb41bd6b, 0x5be0cd19137e2179,
]);
const SIGMA = memory.data<u8>([
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15,
  14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3,
  11, 8, 12, 0, 5, 2, 15, 13, 10, 14, 3, 6, 7, 1, 9, 4,
  7, 9, 3, 1, 13, 12, 11, 14, 2, 6, 5, 10, 4, 0, 15, 8,
  9, 0, 5, 7, 2, 4, 10, 15, 14, 1, 11, 12, 6, 8, 3, 13,
  2, 12, 6, 10, 0, 11, 8, 3, 4, 13, 7, 5, 15, 14, 1, 9,
  12, 5, 1, 15, 14, 13, 4, 10, 0, 7, 6, 3, 9, 2, 8, 11,
  13, 11, 7, 14, 12, 1, 3, 9, 5, 0, 15, 4, 8, 6, 2, 10,
  6, 15, 14, 9, 11, 3, 0, 8, 12, 2, 13, 7, 1, 4, 10, 5,
  10, 2, 8, 4, 7, 6, 1, 5, 15, 11, 9, 14, 3, 12, 13, 0,
  0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15,
  14, 10, 4, 8, 9, 15, 13, 6, 1, 12, 0, 2, 11, 7, 5, 3,
]);

let bits: u32 = 0;
let size: u32 = 0; // entries in the first list
let capacity: u32 = 0; // room per list; extra pairs beyond this are dropped
let base: usize = 0;
let rowsA: usize = 0; // current list, 16 bytes per row
let rowsB: usize = 0; // next list
let pairs: usize = 0; // which two rows made each row, for rounds 1 to 4
let heads: usize = 0; // newest row per bucket, plus 1
let links: usize = 0; // previous row in the same bucket, plus 1
let count: u32 = 0;
let nextCount: u32 = 0;

export function seedPtr(): usize { return SEED; }
export function solutionPtr(): usize { return SOLUTION; }

// Reserves memory. Returns the list size, or 0 if there is not enough memory.
export function setup(collisionBits: u32): u32 {
  bits = collisionBits;
  size = 1 << (bits + 1);
  capacity = size + (size >>> 4);
  base = (__heap_base + 15) & ~15;
  rowsA = base;
  rowsB = rowsA + <usize>capacity * 16;
  pairs = rowsB + <usize>capacity * 16;
  links = pairs + <usize>capacity * 8 * (ROUNDS - 1);
  heads = links + <usize>capacity * 4;
  const end = heads + ((<usize>1 << bits) * 4);
  const pages = <i32>((end + 65535) >>> 16);
  if (pages > memory.size() && memory.grow(pages - memory.size()) < 0) return 0;
  return size;
}

// @ts-ignore: decorator
@inline
function mix(a: usize, b: usize, c: usize, d: usize, x: u64, y: u64): void {
  let va = load<u64>(V + a), vb = load<u64>(V + b), vc = load<u64>(V + c), vd = load<u64>(V + d);
  va += vb + x; vd = rotr<u64>(vd ^ va, 32); vc += vd; vb = rotr<u64>(vb ^ vc, 24);
  va += vb + y; vd = rotr<u64>(vd ^ va, 16); vc += vd; vb = rotr<u64>(vb ^ vc, 63);
  store<u64>(V + a, va); store<u64>(V + b, vb); store<u64>(V + c, vc); store<u64>(V + d, vd);
}

// @ts-ignore: decorator
@inline
function word(round: usize, i: usize): u64 {
  return load<u64>(M + ((<usize>load<u8>(SIGMA + round * 16 + i)) << 3));
}

// BLAKE2b-512 of the 40-byte seed area followed by the block number.
function blake(block: u32): void {
  memory.fill(M, 0, 128);
  memory.copy(M, SEED, 40);
  store<u32>(M + 40, bswap<u32>(block));
  for (let i: usize = 0; i < 64; i += 8) {
    const iv = load<u64>(IV + i);
    store<u64>(V + i, iv);
    store<u64>(V + 64 + i, iv);
  }
  store<u64>(V, load<u64>(V) ^ 0x01010040); // 64-byte output, no key
  store<u64>(V + 96, load<u64>(V + 96) ^ 44); // message length
  store<u64>(V + 112, ~load<u64>(V + 112)); // last block
  for (let r: usize = 0; r < 12; r++) {
    mix(0, 32, 64, 96, word(r, 0), word(r, 1));
    mix(8, 40, 72, 104, word(r, 2), word(r, 3));
    mix(16, 48, 80, 112, word(r, 4), word(r, 5));
    mix(24, 56, 88, 120, word(r, 6), word(r, 7));
    mix(0, 40, 80, 120, word(r, 8), word(r, 9));
    mix(8, 48, 88, 96, word(r, 10), word(r, 11));
    mix(16, 56, 64, 104, word(r, 12), word(r, 13));
    mix(24, 32, 72, 112, word(r, 14), word(r, 15));
  }
  for (let i: usize = 0; i < 64; i += 8) {
    let h = load<u64>(IV + i);
    if (i == 0) h ^= 0x01010040;
    store<u64>(STATE + i, h ^ load<u64>(V + i) ^ load<u64>(V + 64 + i));
  }
}

// Fills list entries for hash blocks [from, to). There are size / 4 blocks.
export function generate(from: u32, to: u32): void {
  const drop = <u64>(128 - 6 * bits); // unused bits at the end of each slice
  for (let block = from; block < to; block++) {
    blake(block);
    for (let s: usize = 0; s < 4; s++) {
      const row = rowsA + (<usize>block * 4 + s) * 16;
      store<u64>(row, bswap<u64>(load<u64>(STATE + s * 16)));
      store<u64>(row + 8, bswap<u64>(load<u64>(STATE + s * 16 + 8)) >>> drop << drop);
    }
  }
  count = size;
}

export function startRound(): u32 {
  memory.fill(heads, 0, (<usize>1 << bits) * 4);
  nextCount = 0;
  return count;
}

// Rounds 1 to 4: pair rows that share the next `bits` bits, keep the XOR of the rest.
export function collide(round: u32, from: u32, to: u32): void {
  const shift = <u64>(64 - bits);
  const b = <u64>bits;
  const refs = pairs + <usize>(round - 1) * capacity * 8;
  for (let i = from; i < to; i++) {
    const row = rowsA + <usize>i * 16;
    const hi = load<u64>(row), lo = load<u64>(row + 8);
    const head = heads + (<usize>(hi >>> shift)) * 4;
    const newest = load<u32>(head);
    for (let j = newest; j != 0 && nextCount < capacity; j = load<u32>(links + <usize>(j - 1) * 4)) {
      const other = rowsA + <usize>(j - 1) * 16;
      const x = hi ^ load<u64>(other), y = lo ^ load<u64>(other + 8);
      if ((x | y) == 0) continue; // the same entries on both sides, never a real solution
      const target = rowsB + <usize>nextCount * 16;
      store<u64>(target, (x << b) | (y >>> shift));
      store<u64>(target + 8, y << b);
      store<u32>(refs + <usize>nextCount * 8, j - 1);
      store<u32>(refs + <usize>nextCount * 8 + 4, i);
      nextCount++;
    }
    store<u32>(links + <usize>i * 4, newest);
    store<u32>(head, i + 1);
  }
}

export function endRound(): u32 {
  const t = rowsA; rowsA = rowsB; rowsB = t;
  count = nextCount;
  return count;
}

// Writes the entries behind a row, smaller first at every level, as the rules require.
function expand(round: u32, row: u32, out: usize): void {
  if (round == 0) { store<u32>(out, row); return; }
  const ref = pairs + <usize>(round - 1) * capacity * 8 + <usize>row * 8;
  const half: usize = (<usize>1 << (round - 1)) * 4;
  expand(round - 1, load<u32>(ref), out);
  expand(round - 1, load<u32>(ref + 4), out + half);
  order(out, half);
}

function order(at: usize, half: usize): void {
  if (load<u32>(at) < load<u32>(at + half)) return;
  for (let i: usize = 0; i < half; i += 4) {
    const t = load<u32>(at + i);
    store<u32>(at + i, load<u32>(at + half + i));
    store<u32>(at + half + i, t);
  }
}

function allDifferent(): bool {
  for (let i: usize = 0; i < 128; i += 4) {
    for (let j: usize = i + 4; j < 128; j += 4) {
      if (load<u32>(SOLUTION + i) == load<u32>(SOLUTION + j)) return false;
    }
  }
  return true;
}

// Round 5: the last 2 * bits must match. Returns the next row to continue from
// after a solution is written, or 0 when the range has none.
export function finish(from: u32, to: u32): u32 {
  const shift = <u64>(64 - bits);
  for (let i = from; i < to; i++) {
    const hi = load<u64>(rowsA + <usize>i * 16);
    const head = heads + (<usize>(hi >>> shift)) * 4;
    const newest = load<u32>(head);
    store<u32>(links + <usize>i * 4, newest);
    store<u32>(head, i + 1);
    for (let j = newest; j != 0; j = load<u32>(links + <usize>(j - 1) * 4)) {
      const other = rowsA + <usize>(j - 1) * 16;
      if (load<u64>(other) != hi || load<u64>(other + 8) != load<u64>(rowsA + <usize>i * 16 + 8)) continue;
      expand(ROUNDS - 1, j - 1, SOLUTION);
      expand(ROUNDS - 1, i, SOLUTION + 64);
      order(SOLUTION, 64);
      if (allDifferent()) return i + 1;
    }
  }
  return 0;
}
