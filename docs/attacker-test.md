# Attacker test

Status: done, see [the results](attacker-results.md). This plan was written on 26 December 2026, before any attacker measurement.

## Question

How much faster is an attacker's computer than a phone at solving these puzzles, and does using memory reduce that lead?

## Who the attacker is

Someone with one gaming laptop who runs the fastest code they can, with no browser:

| Part | Hardware |
|---|---|
| Graphics card | NVIDIA GeForce RTX 3050 Laptop, 4 GB |
| Processor | AMD Ryzen 7 7435HS, 8 cores, 16 threads |
| Memory | 16 GB |

The phone is the iQOO Z9, using its results from the final phone tests.

This test only times solvers on our own computer. It never sends guesses to any website.

## What is measured

One **login** is a full set of puzzles at the study settings, such as 20 Equihash 9 MB puzzles.

1. **Logins per second**, on each device
2. **Attacker's lead:** laptop logins per second divided by phone logins per second
3. **Time to try 1,000,000 passwords** with a puzzle for each one
4. **Cost per 1,000 logins**, from measured graphics card power and a stated electricity price

## Stages

**Stage A: the parts we know how to build**

| Puzzle | Graphics card | Processor, all cores |
|---|---|---|
| SHA-256, 20 parts | Our own CUDA program | Native code, using the processor's SHA instructions |
| Equihash 9 MB and 37 MB | Stage B | Native code |
| Equi-X | Not planned | Tor's library, with its compiler turned on |

**Decision after stage A.** Stage B goes ahead only if stage A is finished and checked.

**Stage B: Equihash on the graphics card.** This is the main test of memory-hard puzzles, and the hardest to build. It gets two weeks. If no correct solver exists by then, the result is reported as inconclusive. It is not reported as a win for Equihash.

## Making it fair

A slow attacker program would make a puzzle look safer than it is. So:

- Every answer sampled from an attacker program must pass the same checkers as the phone's answers.
- The SHA-256 graphics card program must reach at least half the speed of hashcat, a well-known tool, on the same card. If it does not, hashcat's speed is used instead.
- There is no equal reference for our version of Equihash. Its graphics card result is therefore a **lower limit** on the attacker's speed, and is always described that way.
- Several batch sizes are tried for each program, and the fastest is reported.
- Phone answers come from a browser, and attacker answers from native code, because that is how each would really be solved.

## How it is run

1. Laptop plugged in, in its fastest power mode, with other programs and containers stopped.
2. A 30-second warm-up, then 5 runs of 60 seconds for each puzzle.
3. Report the median and the lowest and highest run.
4. Record power and temperature, and note if the hardware slowed itself down.

The programs run in Docker, which can use the graphics card and all 16 threads.

## How the result is judged

Fixed before measuring. The comparison is the attacker's lead on the graphics card, SHA-256 against Equihash:

| Equihash lead compared with SHA-256 | Conclusion |
|---|---|
| At least 5 times smaller | Memory gives a clear benefit |
| 2 to 5 times smaller | Memory gives a small benefit |
| Less than 2 times smaller | No useful benefit found |

If the processor beats the graphics card on a puzzle, the faster of the two is used, because an attacker would choose it.

Whatever the result, the time to try 1,000,000 passwords is reported next to it. A smaller lead can still leave the attacker fast enough to matter.

## Limits

- One laptop is not a large attacker. Rented servers, better cards and special chips would be faster.
- Hacked devices cost an attacker nothing, so cost per login does not apply to botnets.
- Equihash can be solved with less memory in exchange for more time. This test does not look for the best trade.
