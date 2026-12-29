# How our results compare with published research

Each source was opened and read, except where marked. Calculations of ours are labelled.

## Summary

| Our result | What others found | Match? |
|---|---|---|
| Proof of work alone does not stop a determined attacker | Laurie and Clayton (2004) concluded the same for spam | Agrees |
| It should be used with rate limits, and only for suspicious logins | Liu and Camp (2006) argue it can work when combined with reputation. Tor turns it on only under attack | Agrees |
| A gaming laptop is 63 to 74 times ahead of the phone on Equihash | Equi-X's author says graphics cards can be up to 100 times faster than processors at Equihash | Same range, different comparison |
| Equihash narrows the attacker's lead 8 to 9.5 times compared with SHA-256 | Memory speeds vary less between machines than processor speeds (Dwork, Goldberg and Naor, 2003) | Same direction |
| Our Equihash attacker speed is only a lower limit | Early Zcash graphics card solvers were later beaten by a wide margin | **A real warning for our result** |

## Sources that support the results

**Laurie and Clayton, "Proof-of-Work" Proves Not to Work, 2004.** They worked out how hard an email puzzle must be to stop spam, from both cost and security. Data from a large internet provider showed that such puzzles would also block many honest senders, partly because spammers can use other people's hacked machines. They conclude that proof of work is not enough *on its own*. We reach the same view for logins: one laptop can still try a million passwords in about four hours.

**Liu and Camp, Proof of Work can Work, 2006.** A reply to that paper. They agree that one fixed puzzle for everyone fails, and argue that it can work if the difficulty depends on the sender's reputation. Our server uses a simple form of this idea: only logins with recent failures get a puzzle.

**Dwork, Goldberg and Naor, On Memory-Bound Functions for Fighting Spam, CRYPTO 2003** (summary page read, not the full paper). They proposed puzzles limited by memory speed, because it varies much less between machines. Their puzzle was about 4 times slower on a 233 MHz set-top box than on a 3.06 GHz workstation. That is a far smaller gap than our 63 times, but they compared processors, not a phone and a graphics card.

**Tor's defence for onion services, 2023.** The puzzle is off in normal use and turns on when a service is under stress. Tor reports about 5 to 30 milliseconds of work at first, rising to about a minute during an attack. Tor lets the difficulty rise, while we keep it fixed.

## Sources that limit the results

**tevador, development notes for Equi-X, 2020.** Equihash was *rejected* for Tor's puzzle because graphics cards can be up to 100 times faster than processors at it. Equi-X was made to fix this. The notes expect a graphics card to reach less than half the speed of the processor used for comparison, but call this an estimate, because no graphics card version existed. So Equi-X may be the stronger choice, and our results cannot settle it: we only tested it on a processor.

**Early Equihash miners.** One author's first graphics card solver for Zcash reached 27.2 solutions a second on a GTX 980, no faster than his own processor version. A 2021 report by Equihash's designers lists 800 a second on a GTX 1080. The cards differ, but not by nearly that much, so most of the gain came from better code. Our conclusion would change if someone made our Equihash solver only 1.6 to 1.9 times faster, so **it should be treated as provisional.**

Our graphics card was 8.5 to 8.8 times faster than our processor at Equihash. The 2021 report's figures for Zcash suggest a gap of about 30 times: 800 solutions a second on a GTX 1080, against 27 for a fast multi-threaded processor version. The settings and hardware differ, so this is only a hint, but it points the same way: our solver may have room to improve.

**Biryukov and Khovratovich, Equihash-Nano report, 2021.** Special mining chips for Zcash's Equihash are about 90 times more energy-efficient than graphics cards, and about 500 times more than laptop processors. They saw much less room for such chips when the puzzle needs gigabytes of memory. Ours needs 9 to 37 MB, so it would not have that protection.

## A recent project like ours

**Ding and others, NgCaptcha, December 2025 (preprint).** It puts a SHA-256 puzzle in front of an image question. The puzzle takes a browser about 1 to 2 seconds, close to our target. It needs about 65,536 hashes, against our 2,800,000.

Our calculation: at the speed measured on our RTX 3050 (608.66 logins of 2,800,000 hashes, or about 1.7 billion hashes a second), the puzzles for 100,000 of its CAPTCHAs would take about 4 seconds. This covers only the puzzle, not the image question. The authors suggest memory-hard puzzles as future work, which is what this project tests.

## What this project adds

We did not find a published study that measures all of these together: the wait on a real phone, the server's checking cost and an attacker's speed, for SHA-256, Equihash and Equi-X in a login. Our search was short, so this means "we did not find one", not "none exists".

## References

1. B. Laurie and R. Clayton, ["Proof-of-Work" Proves Not to Work](https://www.cl.cam.ac.uk/~rnc1/proofwork.pdf), 2004.
2. D. Liu and L. J. Camp, [Proof of Work can Work](https://sites.cs.ucsb.edu/~rich/class/cs293b-cloud/papers/lui-pow.pdf), 2006.
3. C. Dwork, A. Goldberg and M. Naor, [On Memory-Bound Functions for Fighting Spam](https://www.microsoft.com/en-us/research/publication/on-memory-bound-functions-for-fighting-spam/), CRYPTO 2003.
4. A. Biryukov and D. Khovratovich, [Equihash-Nano Research Report](https://content.nano.org/ABDK-Nano-Equihash-Report.pdf), ABDK Consulting, February 2021.
5. tevador, [DoS protection for onion services: from RandomX to Equi-X](https://github.com/tevador/equix/blob/master/devlog.md), 2020.
6. J. Tromp, [Cuckoo Cycle GPU notes](https://github.com/tromp/cuckoo/blob/master/GPU.md), for the early Equihash figure.
7. The Tor Project, [Introducing Proof-of-Work Defense for Onion Services](https://blog.torproject.org/introducing-proof-of-work-defense-for-onion-services/), August 2023.
8. Z. Ding, S. Xu, W. Song and Y. Li, [NgCaptcha: A CAPTCHA Bridging the Past and the Future](https://arxiv.org/abs/2512.16223), December 2025.
9. A. Biryukov and D. Khovratovich, [Equihash: Asymmetric Proof-of-Work Based on the Generalized Birthday Problem](https://eprint.iacr.org/2015/946), 2016. The original Equihash paper. Not read for this page, because the site refused access.
