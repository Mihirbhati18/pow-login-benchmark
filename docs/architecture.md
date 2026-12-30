# How it works

```mermaid
flowchart LR
  S[server.js on a laptop] -->|page and solver over Wi-Fi| P[Test page on a phone]
  P -->|seed, parts, target| W[Web Worker]
  W --> A[SHA-256, Equihash or Equi-X solver in WebAssembly]
  A -->|answers and time| P
  P -->|CSV download| C[check-csv.js]
  C -->|verifies each answer| R[Summary]
```

## SHA-256

The solver hashes 40 bytes: a random 32-byte seed, a 4-byte part number and a 4-byte nonce. It tries nonces from 0 until the first 32 bits of the SHA-256 hash are below a target. A lower target means more work.

Bitcoin mining works the same way, but it hashes an 80-byte block header twice and compares the whole hash.

A puzzle can be split into parts. Five small parts need the same average work as one large part, but the total varies less.

## Equihash

Equihash is a birthday problem. The solver makes a list of hashes and looks for 32 different entries that XOR to zero. It does this in five rounds: sort the list into buckets, pair entries that match in the next few bits, and keep the XOR of each pair.

The number of bits matched per round sets the list size, and so the memory:

| Bits per round | Equihash (n, k) | First list | Memory |
|---|---|---|---|
| 15 | (90, 5) | 65,536 | 5 MB |
| 16 | (96, 5) | 131,072 | 9 MB |
| 17 | (102, 5) | 262,144 | 19 MB |
| 18 | (108, 5) | 524,288 | 37 MB |

Checking an answer needs only 32 hashes. The hashes are BLAKE2b, but they are cut up differently from Zcash's, so the answers are not interchangeable.

These sizes are what this solver uses, not the least possible. An attacker can trade extra time for less memory.

## Equi-X

Equi-X is a small Equihash that uses HashX, a hash function made of random programs. Tor compiles those programs to machine code, which is fast. A browser cannot do that, so this build interprets them. An attacker running natively will have an advantage that this page does not show.

## One login

A login can ask for several small puzzles. Each one uses the same seed with its own part number, and the answer is one solution per part.

## Files

| File | Job |
|---|---|
| `assembly/sha256.ts` | SHA-256 solver |
| `assembly/equihash.ts` | Equihash solver |
| `equix/` | Rust wrapper and Docker build for Equi-X |
| `public/worker.js` | Runs and times one puzzle |
| `public/main.js` | Page controls, saved results, crash recovery |
| `public/lib.js` | Target, statistics and CSV code shared by the page and scripts |
| `server.js` | Serves a fixed list of files |
| `scripts/check-csv.js` | Checks and summarises results |
| `scripts/equihash.js` | Separate Equihash checker |
| `scripts/equix.js` | Calls Tor's verify function |

## Safety

The server only answers GET requests for eight listed files, so it cannot expose anything else on the laptop. It has no login and receives no results. Stop it when testing is finished.

The login server listens only on this computer unless told otherwise, and also serves a fixed list of files.

## Login server

```mermaid
sequenceDiagram
  participant B as Browser
  participant S as Server
  B->>S: username and password
  alt few recent failures
    S-->>B: logged in, or wrong password
  else too many
    S-->>B: signed puzzle
    B->>B: solve it in a worker
    B->>S: username, password and answer
    S->>S: check the answer, then the password
    S-->>B: logged in, or wrong password
  end
```

An answer is checked in this order, cheapest first:

1. **Size and format**, before any hashing
2. **Signature**, which also covers the account and address, so an answer cannot be moved to another login
3. **Expiry**, after 2 minutes
4. **Single use.** The puzzle is marked as used before its solution is checked, so copies sent together cannot both pass
5. **Solution**, stopping at the first wrong part

Nothing is stored when a puzzle is handed out, so asking for many puzzles uses no memory. Only used puzzles are remembered, until they expire.

Each attempt is counted as a failure before the password check, and taken back if the password is right. Without this, many guesses sent together would all get in before the first one was counted.

A wrong puzzle answer counts against the address, not the account. Otherwise anyone could lock an account without solving anything.

### Login lottery

This is optional and replaces the block on an address. A solved puzzle becomes a ticket, and the server draws tickets at a fixed rate.

- **No timer.** Draws that have come due are made the next time the address is used. The result is the same as drawing on time, because a ticket only counts if it had not expired at the moment of the draw.
- **No saving up.** Draws missed while nobody was waiting are lost. Lottery puzzles carry their own signed mark and last 15 seconds, so ordinary puzzles cannot be collected in advance and used as tickets.
- **Passwords are not stored.** The browser sends its earlier tickets with each new answer. If one was drawn, the password in that request is checked.
- **Bounded memory.** Each ticket needs a used puzzle, and the server remembers at most 100,000 of those. Expired tickets are cleared every 15 seconds.

| File in `server/app` | Job |
|---|---|
| `main.py` | Login endpoint, password check, size limit |
| `challenges.py` | Makes and checks signed puzzles |
| `puzzles.py` | Checks SHA-256 and Equihash in Python, and Equi-X through Node |
| `limits.py` | Rate limits and the rule for needing a puzzle |
| `devices.py` | Signed cookies for browsers that have logged in before |
| `lottery.py` | Collects tickets for an address under attack and draws winners |
