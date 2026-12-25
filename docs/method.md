# Test method

## Question

Can a mid-range phone's browser solve a useful puzzle quickly enough for a login?

Only one phone is available, an iQOO Z9. The original aim was to include a cheaper phone. Without one, the results apply to this phone only.

## Pass marks

Set on 25 December 2026, before any phone was tested.

| Measure | Target |
|---|---|
| Median wait | 1 second or less |
| 95th percentile (p95) wait | 2 seconds or less |
| Extra memory | 64 MB or less |
| Failures or crashes | 0 in 300 runs |

The wait is `total_ms`: from starting the solver to receiving the answer.

## Steps

1. Choose settings from a short screening, for a median near 1 second. Then keep them fixed:

   | Puzzle | Setting |
   |---|---|
   | SHA-256 | 2,800,000 average hashes, in 5, 20 or 50 parts |
   | Equihash 5 MB | 50 puzzles |
   | Equihash 9 MB | 20 puzzles |
   | Equihash 19 MB | 7 puzzles |
   | Equihash 37 MB | 3 puzzles |
   | Equi-X | 7 puzzles |

   The first screening used 3,000,000 hashes and 57, 23, 9 and 3 Equihash puzzles. These were lowered before the final tests, because several medians came out just over 1 second. Equi-X was screened with 7 puzzles and is unchanged.
2. Screen each setting with 30 runs.
3. Confirm the best settings with 300 runs on the phone, spread over several sessions.
4. Repeat with battery saver on. This shows one slower condition. It does not stand in for a cheap phone.
5. Recompute every answer with `npm run check`.
6. Report the phone and laptop separately.

A run is left out of the timing if the page was hidden while it ran, because phones slow down hidden pages. The CSV marks these runs. They are repeated, and the number left out is reported. A run is never left out just for being slow. This rule was added after the screening, where one hidden run took 5.7 seconds, and before the final tests.

Zero failures in 300 independent runs means the true failure rate is below about 1%, with 95% confidence, for that device.

## Why split a puzzle into parts

The work in one puzzle is random. In theory, the wait varies less as the number of parts grows:

| SHA-256 parts | p95 compared with median |
|---|---|
| 1 | 4.32 times |
| 5 | 1.96 times |
| 20 | 1.42 times |
| 50 | 1.25 times |

This assumes a steady speed, so a phone that slows down when hot will do worse.

## Keeping the comparison fair

The number of parts has a large effect on how steady the wait is, so steadiness is only compared between settings with a similar number of parts. SHA-256 with 20 and 50 parts was added for this.

Equihash is still steadier at the same number of parts. In the screening, 85% of its puzzles were solved with the first list, so each one takes a similar time, while the work in every SHA-256 part is random. In theory, the p95 for 20 parts is 1.17 times the median for Equihash and 1.42 times for SHA-256. This comes from how the puzzle works, not from how much memory it uses.

The reason to use memory is to reduce an attacker's hardware advantage, which these phone tests do not measure.

## Server checks

The pass marks for the login server were also set before it was built.

| Measure | Target |
|---|---|
| p95 time to check an answer | under 5 ms |
| Reused, expired or edited puzzles accepted | 0 |
| Junk answers | refused without a crash or growing memory |

First measurement, 25 December 2026, on the study laptop. 2,000 checks for each row, one at a time, not counting the password check:

| Puzzle | Correct answer, p95 | Wrong answer, p95 |
|---|---|---|
| SHA-256, 20 parts | 0.06 ms | 0.03 ms |
| SHA-256, 50 parts | 0.11 ms | 0.04 ms |
| Equihash 5 MB | 2.55 ms | 0.16 ms |
| Equihash 9 MB | 0.99 ms | 0.11 ms |
| Equihash 19 MB | 0.36 ms | 0.08 ms |
| Equihash 37 MB | 0.17 ms | 0.08 ms |
| Equi-X | 2.46 ms | 0.40 ms |

All are under 5 ms. The wrong answers here fail at the first part. Someone who sends mostly correct parts can make a check take up to the time for a correct answer. These are Python checks, and faster code would lower the times.

## Stop rule

Equihash and Equi-X get one week to run in a browser. If neither works, SHA-256 will be compared with Argon2id, and the failed attempt will be reported.
