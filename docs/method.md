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

1. Choose one difficulty from a short screening on the phone, then use it for every SHA-256 test. A first 30-run screening pointed to 3,000,000 average hashes. For Equihash and Equi-X, choose the number of puzzles per login the same way, for a median near 1 second.
2. Screen each setting with 30 runs.
3. Confirm the best settings with 300 runs on the phone, spread over several sessions.
4. Repeat with battery saver on. This shows one slower condition. It does not stand in for a cheap phone.
5. Recompute every answer with `npm run check`.
6. Report the phone and laptop separately.

Zero failures in 300 independent runs means the true failure rate is below about 1%, with 95% confidence, for that device.

## Why five parts

The work in one puzzle is random. In theory, a single puzzle's p95 is about 4.32 times its median, so it cannot meet both time targets at a 1-second median. With five parts the ratio is about 1.96. This assumes a steady speed, so a phone that slows down when hot will do worse.

## Stop rule

Equihash and Equi-X get one week to run in a browser. If neither works, SHA-256 will be compared with Argon2id, and the failed attempt will be reported.
