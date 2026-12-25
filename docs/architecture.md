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
