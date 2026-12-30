# How our results compare with published research

The relevant parts of each source were opened and checked, except where marked. Calculations of ours are labelled.

## Summary

| Our result | What others found | Match? |
|---|---|---|
| Proof of work alone does not stop a determined attacker | Laurie and Clayton (2004) concluded the same for spam | Agrees |
| It should be used with rate limits, and only for suspicious logins | Liu and Camp (2006) argue it can work when combined with reputation. Tor turns it on only under attack | Agrees |
| A gaming laptop is 68 to 74 times ahead of the phone on Equihash | Equi-X's author says graphics cards can be up to 100 times faster than processors at Equihash | Same range, different comparison |
| Equihash narrows the attacker's lead 8.8 to 9.6 times compared with SHA-256 | Memory speeds vary less between machines than processor speeds (Dwork, Goldberg and Naor, 2003) | Same direction |
| Memory-hard puzzles hold a graphics card back | Feng and Luo (2020): true for some, but one made the gap **wider** | **Only partly** |
| Our Equihash attacker speed is only a lower limit | Early Zcash graphics card solvers were later beaten by a wide margin | **A real warning for our result** |

## Sources that support the results

**Laurie and Clayton, "Proof-of-Work" Proves Not to Work, 2004.** They worked out how hard an email puzzle must be to stop spam, from both cost and security. Data from a large internet provider showed that such puzzles would also block many honest senders, partly because spammers can use other people's hacked machines. They conclude that proof of work is not enough *on its own*. We reach the same view for logins: one laptop can still try a million passwords in about four hours.

**Liu and Camp, Proof of Work can Work, 2006.** A reply to that paper. They agree that one fixed puzzle for everyone fails, and argue that it can work if the difficulty depends on the sender's reputation. Our server uses a simple form of this idea: only logins with recent failures get a puzzle.

**Dwork, Goldberg and Naor, On Memory-Bound Functions for Fighting Spam, CRYPTO 2003** (summary page read, not the full paper). They proposed puzzles limited by memory speed, because it varies much less between machines. Their puzzle was about 4 times slower on a 233 MHz set-top box than on a 3.06 GHz workstation. That is a far smaller gap than our 68 times, but they compared processors, not a phone and a graphics card.

**Tor's defence for onion services, 2023.** The puzzle is off in normal use and turns on when a service is under stress. Tor reports about 5 to 30 milliseconds of work at first, rising to about a minute during an attack. Tor lets the difficulty rise, while we keep it fixed.

**Biryukov and Khovratovich, Equihash, NDSS 2016 and Ledger 2017.** The original paper. It argues that a graphics card gains little because sorting is limited by memory speed, and points to a sorting test where a graphics card was only about 4 times faster than a processor. That covers one part of the work, not a whole Equihash solver, and later graphics card solvers did better than this. The paper also says that halving the memory needs about 1,000 times more computing, but that is for its 700 MB setting, not our 9 to 37 MB ones.

## Sources that limit the results

**tevador, development notes for Equi-X, 2020.** Equihash was *rejected* for Tor's puzzle because graphics cards can be up to 100 times faster than processors at it. Equi-X was made to fix this. The notes expect a graphics card to reach less than half the speed of the processor used for comparison, but call this an estimate, because no graphics card version existed. So Equi-X may be the stronger choice, and our results cannot settle it: we only tested it on a processor.

**Early Equihash miners.** One author's first graphics card solver for Zcash reached 27.2 solutions a second on a GTX 980, no faster than his own processor version. A 2021 report by Equihash's designers lists 800 a second on a GTX 1080. The cards differ, but not by nearly that much, so most of the gain came from better code. Our conclusion would change if someone made our Equihash solver only 1.8 to 1.9 times faster, so **the result holds for the solver we tested, and a faster one could reduce this benefit.**

Our graphics card was 8.5 to 8.8 times faster than our processor at Equihash. For Zcash's settings, tevador's figures give about 13 times (400 solutions a second against 30), and the 2021 report's give about 30 times (800 against 27). The settings and hardware differ, so this is only a hint, but it points the same way: our solver may have room to improve.

**Feng and Luo, Evaluating Memory-Hard Proof-of-Work Algorithms on Three Processors, VLDB 2020.** The strongest warning, because it is peer-reviewed. They ran one plain and three memory-hard algorithms on a server processor and a Tesla V100 graphics card. These are our divisions of the figures in their Table 3:

| Algorithm | Graphics card's lead over the processor |
|---|---|
| SHA-256 Hashcash (not memory-hard) | 14.3 times |
| CryptoNight | 2.8 times |
| Cuckoo Cycle | 8.0 times |
| Ethash | **40.8 times** |

Two of the memory-hard algorithms narrowed the gap, but Ethash made it **wider** than SHA-256 did. They conclude that such algorithms are in general not effective at making different processors equal. So "memory-hard" is not a guarantee. It depends on the algorithm, and our result is only about the Equihash settings we tested.

**Biryukov and Khovratovich, Equihash-Nano report, 2021.** Special mining chips for Zcash's Equihash are about 90 times more energy-efficient than graphics cards, and about 500 times more than laptop processors. They saw much less room for such chips when the puzzle needs gigabytes of memory. Ours needs 9 to 37 MB, so it would not have that protection.

## Checking our Equi-X speed

Tor's figures use a different unit, single solutions instead of full logins, so ours must be converted. Each list gives about 2 solutions on average.

| Device | Solutions a second |
|---|---|
| Ryzen 7 1700, 16 threads, reported by tevador | 2,400 |
| Our Ryzen 7 7435HS, 16 threads | about 2,800 (our calculation) |
| 2018 phone, native code, reported by Tor | 87 |
| 2018 phone, without the compiler, from Tor's 25.6 minutes for 10,000 solutions | about 6.5 |
| Our iQOO Z9 in a browser, also without the compiler | about 18 (our calculation) |

Ours are in a believable range. Tor says devices without the HashX compiler are roughly 10 to 40 times slower. That is a large part of why the laptop is 164 times ahead of the browser, along with its 16 threads and faster cores.

## Projects like ours

**HeCAPTe, 2025 to 2026.** The closest match. It uses Equihash in WebAssembly, and its own admin login asks for a puzzle, uses each puzzle once **before** checking the password, and adds an address limit. Our login server works in nearly the same way, so **that design is not new**. Its "high" setting, (108, 5), has the same n and k as our 37 MB puzzle. It publishes a rough native time of 0.5 seconds at its recommended setting. We found no published phone or graphics card results from it.

**ALTCHA and mCaptcha.** ALTCHA uses PBKDF2 with SHA-256 by default and offers Argon2id and scrypt as memory-hard options. mCaptcha uses SHA-256 and raises the difficulty as traffic grows.

**Ding and others, NgCaptcha, December 2025 (preprint).** It puts a SHA-256 puzzle in front of an image question. The puzzle takes a browser about 1 to 2 seconds, close to our target. It needs about 65,536 hashes, against our 2,800,000.

Our calculation: at the speed measured on our RTX 3050 (608.66 logins of 2,800,000 hashes, or about 1.7 billion hashes a second), the puzzles for 100,000 of its CAPTCHAs would take about 4 seconds. This covers only the puzzle, not the image question. The authors suggest memory-hard puzzles as future work, which is what this project tests.

## What this project adds

Not the login design, which HeCAPTe already has, and not the puzzles. What it adds is **measurement**: the wait on a real phone, the server's checking cost and an attacker's speed, for SHA-256, Equihash and Equi-X at matched settings, with targets fixed beforehand. We did not find a published study that measures all of these together. Our search was limited, so this means "we did not find one", not "none exists".

## References

1. B. Laurie and R. Clayton, ["Proof-of-Work" Proves Not to Work](https://www.cl.cam.ac.uk/~rnc1/proofwork.pdf), 2004.
2. D. Liu and L. J. Camp, [Proof of Work can Work](https://sites.cs.ucsb.edu/~rich/class/cs293b-cloud/papers/lui-pow.pdf), 2006.
3. C. Dwork, A. Goldberg and M. Naor, [On Memory-Bound Functions for Fighting Spam](https://www.microsoft.com/en-us/research/publication/on-memory-bound-functions-for-fighting-spam/), CRYPTO 2003.
4. A. Biryukov and D. Khovratovich, [Equihash-Nano Research Report](https://content.nano.org/ABDK-Nano-Equihash-Report.pdf), ABDK Consulting, February 2021.
5. tevador, [DoS protection for onion services: from RandomX to Equi-X](https://github.com/tevador/equix/blob/master/devlog.md), 2020.
6. J. Tromp, [Cuckoo Cycle GPU notes](https://github.com/tromp/cuckoo/blob/master/GPU.md), for the early Equihash figure.
7. The Tor Project, [Introducing Proof-of-Work Defense for Onion Services](https://blog.torproject.org/introducing-proof-of-work-defense-for-onion-services/), August 2023.
8. Z. Ding, S. Xu, W. Song and Y. Li, [NgCaptcha: A CAPTCHA Bridging the Past and the Future](https://arxiv.org/abs/2512.16223), December 2025.
9. A. Biryukov and D. Khovratovich, [Equihash: Asymmetric Proof-of-Work Based on the Generalized Birthday Problem](https://www.ndss-symposium.org/wp-content/uploads/2017/09/equihash-asymmetric-proof-of-work-based-generalized-birthday-problem.pdf), NDSS 2016. Extended version in [Ledger, volume 2, 2017](https://ledger.pitt.edu/ojs/ledger/article/view/48).
10. Z. Feng and Q. Luo, [Evaluating Memory-Hard Proof-of-Work Algorithms on Three Processors](https://www.vldb.org/pvldb/vol13/p898-feng.pdf), Proceedings of the VLDB Endowment, volume 13, number 6, 2020.
11. K. Suricata, [HeCAPTe](https://tangled.org/katsuricata.com/HeCAPTe/blob/main/README.md), project README, read December 2026.
12. The Tor Project, [Proof of Work FAQ](https://tpo.pages.torproject.net/onion-services/ecosystem/technology/security/pow/), read December 2026.
13. ALTCHA, [README](https://github.com/altcha-org/altcha), and mCaptcha, [Terminology](https://mcaptcha.org/docs/webmasters/terminology), read December 2026.
