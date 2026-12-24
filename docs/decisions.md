# Decisions

| Date | Choice | Alternatives | Why |
|---|---|---|---|
| 25 Dec 2026 | Study proof of work for logins | Certificate checking, file integrity monitor | Proof of work is central to a Bitcoin course, and its value for logins can be measured |
| 25 Dec 2026 | Fixed difficulty | Raise it during attacks | Attackers could trigger the increase and slow down real users |
| 25 Dec 2026 | WebAssembly solver | Plain JavaScript, WebCrypto | WebCrypto is unavailable on a plain HTTP page opened over Wi-Fi, and memory-hard solvers will also need WebAssembly |
| 25 Dec 2026 | AssemblyScript | Rust, C | Readable, and installs with npm alone |
| 25 Dec 2026 | One thread | Several threads | Shared memory needs HTTPS and special headers |
| 25 Dec 2026 | Solver called for 5,000 nonces at a time | One long call | See below |
| 25 Dec 2026 | New worker for every run | Reuse one worker | A real login is always a first run |
| 25 Dec 2026 | Test one phone and limit the claims to it | Ask classmates to test through a public page | Only one phone is available, and the page stays local |

## The slow first run

In the first laptop trial, run 1 reached about 1 million hashes per second and run 2 about 5 million. The likely cause is that browsers start WebAssembly in quickly compiled, slow code and switch to optimised code only when a function is called again. One long call never got that chance.

Calling the solver in short chunks removed the gap: in the next trial the first run was as fast as the others. Without this, the benchmark would have hidden the cost that real users pay.
