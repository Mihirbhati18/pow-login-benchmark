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
| 25 Dec 2026 | Write our own Equihash solver | Port an existing C++ one | No browser version was found, and one solver that covers four memory sizes makes them comparable |
| 25 Dec 2026 | Four memory sizes, 5 to 37 MB | One size | Shows how memory affects the wait, within the 64 MB limit |
| 25 Dec 2026 | Several small puzzles per login | One puzzle with an extra difficulty rule | One Equihash takes far less than a second, and several small ones give a steadier wait |
| 25 Dec 2026 | Use Tor's Equi-X library | Rewrite it | HashX is complex, and Tor's version comes with known answers to test against |
| 25 Dec 2026 | Add SHA-256 with 20 and 50 parts | Compare 5 parts with 50 Equihash puzzles | More parts make any puzzle steadier, so the first comparison was unfair |
| 25 Dec 2026 | Leave out runs where the page was hidden, and repeat them | Keep every run | Phones slow hidden pages, which does not reflect someone waiting to log in |
| 25 Dec 2026 | Check answers in Python, separately from the solvers | Reuse the browser code | A solver bug cannot hide itself |
| 25 Dec 2026 | Check Equi-X through a Node process | The `wasmtime` Python library | Windows blocked its library file on the study laptop, and Node is already needed |
| 25 Dec 2026 | Signed puzzles, with only used ones stored | Store every puzzle handed out | Asking for many puzzles then costs the server no memory |
| 25 Dec 2026 | One try per puzzle | Allow corrections | Stops someone sending the same puzzle repeatedly to use up server time |
| 25 Dec 2026 | Keep counts in memory | Redis | One process is enough for this step |
| 26 Dec 2026 | Add an attacker test, including our own graphics card programs | Stop after the phone and server tests | More time is available, and this is the reason for using memory-hard puzzles |
| 26 Dec 2026 | Fix the conclusions table before measuring | Decide after seeing results | Stops us choosing a mark that suits the result |
| 31 Dec 2026 | Compare five ways to protect a shared address | Study puzzles on top of rate limits only | Our rate limit already stops an address after about 40 puzzles, so puzzles on top of it add little |
| 31 Dec 2026 | Test a login lottery | Puzzle priority, where the most work goes first | A fixed draw caps the bot's guesses however fast it is, and nobody has to outbid it |
| 31 Dec 2026 | Tickets last 15 seconds | Tickets for one draw only | A fast lottery draws several times before a phone can finish one puzzle |
| 31 Dec 2026 | Remember devices with a signed cookie | Keep a list of devices on the server | Nothing to store. The cost is that one cookie cannot be cancelled on its own |
| 31 Dec 2026 | A remembered device past its allowance is treated like any other | Refuse it | Its owner still has the normal ways in, and a stolen cookie gains only 10 guesses |
| 31 Dec 2026 | Browser sends its tickets again with each answer | Keep the password on the server until the draw | Passwords are never stored, even for a few seconds |
| 31 Dec 2026 | Mark lottery puzzles in the signature | Accept any solved puzzle as a ticket | A bot could save up ordinary puzzles, which last 2 minutes, before the lottery starts |

## The slow first run

In the first laptop trial, run 1 reached about 1 million hashes per second and run 2 about 5 million. The likely cause is that browsers start WebAssembly in quickly compiled, slow code and switch to optimised code only when a function is called again. One long call never got that chance.

Calling the solver in short chunks removed the gap: in the next trial the first run was as fast as the others. Without this, the benchmark would have hidden the cost that real users pay.
