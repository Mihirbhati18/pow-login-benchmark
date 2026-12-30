# Final phone results

One phone (iQOO Z9, 8 GB, Chrome 159, on battery), three sessions: one on 26 December and two on 30 December 2026, about 13 hours apart. The settings and [targets](method.md) were fixed before the final tests. The data is in [`data/phone-final.csv`](../data/phone-final.csv).

**All 1,201 answers are correct, with no failures.** One run was left out of the timing because the page was hidden, and it was replaced.

## The wait

![Every login wait for the four puzzles, with medians, p95 values and the two targets. Only Equi-X has a median under 1,000 ms, and every p95 is under 2,000 ms](images/graph-wait.png)

300 timed runs for each puzzle. Brackets show the 95% interval.

| Puzzle | Median wait | p95 wait | Slowest | Over 2 seconds |
|---|---|---|---|---|
| Equi-X, 7 puzzles | 958 ms (948 to 973) | 1,256 ms (1,193 to 1,287) | 1,413 ms | 0 |
| Equihash 9 MB, 20 puzzles | 1,030 ms (1,016 to 1,043) | 1,265 ms (1,225 to 1,308) | 1,444 ms | 0 |
| Equihash 37 MB, 3 puzzles | 1,024 ms (1,003 to 1,052) | 1,645 ms (1,576 to 1,799) | 2,230 ms | 5 |
| SHA-256, 20 parts | 1,068 ms (1,036 to 1,098) | 1,491 ms (1,453 to 1,529) | 1,852 ms | 0 |

## Were the targets met?

| Target | Equi-X | Equihash 9 MB | Equihash 37 MB | SHA-256 |
|---|---|---|---|---|
| Median 1 second or less | **Met** | Missed by 30 ms | Missed by 24 ms | Missed by 68 ms |
| p95 2 seconds or less | Met | Met | Met | Met |
| Memory 64 MB or less | Met (3 MB) | Met (9 MB) | Met (37 MB) | Met (under 1 MB) |
| No failures in 300 runs | Met | Met | Met | Met |

**Only Equi-X met every target.** The other three missed the median by 2 to 7%. The settings were not changed to make them pass.

Memory is what the solver was given, not the whole browser.

## Why the median crept up

The settings gave medians under 1 second in the screening. Two things added time later:

- **Downloading the solver.** Every run fetches it again over Wi-Fi, as a first visit would. The typical start-up time was 63 to 190 ms, depending on the test.
- **The phone's own speed.** In session 3 it solved SHA-256 and Equihash 9 MB about 10% slower than before, while Equi-X was unchanged. The cause is unknown.

Solving time alone, without the start-up, had a median of 889 to 933 ms for every puzzle. This is extra information. The targets are judged on the full wait, as decided beforehand.

## Steadiness

![Two histograms of the wait. Equihash 9 MB is bunched around 1,030 ms, while SHA-256 is spread from about 600 to 1,850 ms](images/graph-steadiness.png)

SHA-256 and Equihash 9 MB both use 20 parts, so they can be compared directly. The p95 wait was 1.40 times the median for SHA-256 and **1.23 times for Equihash**. In theory, without start-up time, these would be 1.42 and 1.17. Looked at another way, 60% of Equihash logins finished within 10% of the median wait, against 35% for SHA-256. [Why this happens](method.md#keeping-the-comparison-fair).

## Choosing a puzzle

![The p95 wait on the phone against the laptop's lead. Equihash 9 MB is lowest and second furthest left, SHA-256 is far above the others](images/graph-tradeoff.png)

Among the three puzzles tested on the laptop's graphics card, **Equihash 9 MB had both the shortest p95 wait and the smallest attacker's lead**. Equi-X had a similar wait, but was only tested on the processor, so its lead may be larger than shown. The attacker figures are explained in [the attacker results](attacker-results.md).

## Drawing the graphs again

```
pip install -r analysis/requirements.txt
python analysis/make_graphs.py
```

## Limits

- One mid-range phone. Cheaper or older phones could take longer.
- Two of the three sessions were on the same date.
- One browser and one Wi-Fi network at a time.
