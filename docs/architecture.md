# How it works

```mermaid
flowchart LR
  S[server.js on a laptop] -->|page and solver over Wi-Fi| P[Test page on a phone]
  P -->|seed, parts, target| W[Web Worker]
  W --> A[SHA-256 solver in WebAssembly]
  A -->|winning nonces and time| P
  P -->|CSV download| C[check-csv.js]
  C -->|recomputes each answer| R[Summary]
```

## The puzzle

The solver hashes 40 bytes: a random 32-byte seed, a 4-byte part number and a 4-byte nonce. It tries nonces from 0 until the first 32 bits of the SHA-256 hash are below a target. A lower target means more work.

Bitcoin mining works the same way, but it hashes an 80-byte block header twice and compares the whole hash.

A puzzle can be split into parts. Five small parts need the same average work as one large part, but the total varies less.

## Files

| File | Job |
|---|---|
| `assembly/sha256.ts` | Solver, compiled to WebAssembly |
| `public/worker.js` | Runs and times one puzzle |
| `public/main.js` | Page controls, saved results, crash recovery |
| `public/lib.js` | Target, statistics and CSV code shared by the page and scripts |
| `server.js` | Serves a fixed list of files |
| `scripts/check-csv.js` | Checks and summarises results |

## Safety

The server only answers GET requests for six listed files, so it cannot expose anything else on the laptop. It has no login and receives no results. Stop it when testing is finished.
