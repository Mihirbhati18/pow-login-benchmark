# Attacker test results

Measured in December 2026 on the study laptop, following [the plan](attacker-test.md). The conclusions table was fixed before measuring.

The solvers and timing runs were done separately from this repository, and the solver code is not included. These are the reported figures. They have not been measured a second time.

## Results

![The laptop's lead over the phone: 650 times for SHA-256, 164 for Equi-X on the processor only, 74 for Equihash 37 MB and 68 for Equihash 9 MB](images/graph-lead.png)

| Puzzle | Fastest laptop part | Laptop logins per second | Phone logins per second | Laptop's lead | Lead compared with SHA-256 |
|---|---|---|---|---|---|
| SHA-256, 20 parts | RTX 3050 | 608.66 | 0.937 | 650 times | – |
| Equi-X, 7 puzzles | Ryzen 7, 16 threads | 171.04 | 1.043 | 164 times | 4.0 times smaller |
| Equihash 9 MB, 20 puzzles | RTX 3050 | 65.69 | 0.971 | 67.7 times | 9.6 times smaller |
| Equihash 37 MB, 3 puzzles | RTX 3050 | 72.48 | 0.977 | 74.2 times | 8.8 times smaller |

Phone figures come from the median wait over all [300 final runs](results.md).

| Puzzle | Time to try 1,000,000 passwords |
|---|---|
| SHA-256 | about 27 minutes |
| Equi-X | about 1.6 hours |
| Equihash 37 MB | 3.83 hours |
| Equihash 9 MB | 4.23 hours |

For Equihash, the graphics card drew about 60 W, so a million tries cost roughly ₹2 of electricity. It did not slow itself down. The five 60-second runs differed by 1.06% (9 MB) and 0.28% (37 MB), and 10 of 10 sampled logins were reported as passing both checkers.

## Fairness check

The plan says our SHA-256 graphics card program must reach at least half of hashcat's speed on the same card. **It passed:** 1,704 million hashes a second against hashcat's 1,909 million, or 89%.

Two more reported figures:

- On Equihash, the graphics card was 8.5 times faster than all 16 processor threads at 9 MB, and 8.8 times at 37 MB.
- On Equi-X, one login of 7 puzzles took the processor about 47 milliseconds, or about 6.7 milliseconds per puzzle.

## Conclusion

Under the rule fixed in advance, a lead at least 5 times smaller than SHA-256's counts as a **clear benefit**. Both Equihash settings meet it.

**This does not make the login safe by itself.** One gaming laptop can still try a million passwords in about four hours for a few rupees. Rate limits are still needed.

## How far to trust this

- **Equihash speeds are a lower limit.** No other tool solves this version, so a better solver may exist. The conclusion would change if someone made one about 1.9 times faster for 9 MB, or 1.8 times faster for 37 MB. Zcash's early solvers improved by more than that, so [a faster solver could reduce this benefit](related-work.md).
- For example, a solver 2.5 times faster would leave Equihash's lead only 3.8 times (9 MB) and 3.5 times (37 MB) smaller than SHA-256's. Under the rule, that is a small benefit, not a clear one.
- **A faster SHA-256 program would not weaken the conclusion.** It would make the gap larger.
- **Equi-X was only tested on the processor.** A graphics card might be faster, so its row is not a verdict.
- One laptop is not every attacker. See the limits in the plan.

## More memory did not help more

The 37 MB puzzle gave the attacker a slightly larger lead than the 9 MB one: 74 times against 68.

Both settings take about a second on the phone, but one 37 MB login handles less data overall. It uses 3 lists of 524,288 entries, about 1.6 million in all, against 20 lists of 131,072, about 2.6 million. Large lists slow the phone down more than they slow the graphics card: going from 9 MB to 37 MB, one list took about 7.6 times longer on the phone and 6.1 times longer on the card.

So these results show that Equihash narrows the gap, but not that using more memory narrows it further.
