# Shared network test: the rules

Status: planned, nothing measured yet. These rules were written on 31 December 2026, before any code for this test. Later changes will be listed at the end, with the reason.

## Question

A bot is guessing passwords from an address that many people share, such as college Wi-Fi. How can a login server stop it without locking out everyone else?

## Where the idea comes from

None of the parts are new. What this project adds is putting them together for logins and measuring the result.

- Sharing a limited resource by puzzle work, partly because of shared addresses: [Portcullis, 2007](https://netsec.ethz.ch/publications/papers/parno_wendlandt_shi_perrig_maggs_hu_portcullis.pdf), for network connections.
- A puzzle for each login, and going easier on known machines: [Pinkas and Sander, 2002](https://www.pinkas.net/PAPERS/pwdweb.pdf).
- Challenging unknown machines and letting known ones fail more often, tested on real university logs: [Alsaleh, Mannan and van Oorschot, 2011](https://people.scs.carleton.ca/~paulv/papers/att-revisited-13feb2011.pdf).

We did not find a published test of a login lottery. Our search was limited, so this does not mean that none exists.

## The five methods

| | Remembered device | Any other device, once the address is under attack |
|---|---|---|
| 1. Block | Same as any other | Refused after 50 failures in 5 minutes |
| 2. Puzzle | Same as any other | Solves a puzzle for each login, never refused because of the address |
| 3. Remember, then block | Goes straight in | Refused after 50 failures in 5 minutes |
| 4. Lottery | Same as any other | Enters the lottery |
| 5. **Remember, then lottery** | Goes straight in | Enters the lottery |

Method 5 is the proposal. **Comparing it with method 3 shows what the lottery adds**, because remembered devices are treated the same way in both.

An address counts as under attack from 10 failures in 5 minutes. In methods 1 and 3 a puzzle is needed between 10 and 50 failures, as in the present server.

**Remembered device:** after a correct login, the browser keeps a signed token for that account. It gets its own allowance of 10 failures in 5 minutes, so failures by others cannot lock it out. A token is only good for its own account.

**Lottery:** one solved puzzle is one ticket. At a fixed rate, the server draws one ticket at random and checks only that login. A ticket works for 15 seconds from when its puzzle was issued, which leaves time to solve it and stops anyone saving up tickets. A phone keeps solving until it is drawn or 2 minutes have passed.

**In every method** the limits for each account stay on, and the whole server checks at most 600 passwords a minute.

## How it is tested

The real rule code runs with a simulated clock, simulated logins and a simulated bot. **These are not real users.** Nothing is sent to any website.

- **Bot speed:** the measured laptop speeds, 65.69 Equihash 9 MB logins a second and 608.66 for SHA-256.
- **Phone wait:** drawn at random from the 300 measured waits for the same puzzle in [`data/phone-final.csv`](../data/phone-final.csv).
- **Main puzzle:** Equihash 9 MB, with SHA-256 for comparison. Equi-X is left out, because its attacker speed was not measured on a graphics card.
- **Length:** the attack runs for 30 minutes. People arrive at random times between minutes 5 and 25.
- **People:** each one tries for up to 2 minutes. If refused, they try again every 10 seconds. After a mistyped password they try again after 10 seconds.
- **Repeats:** 200 runs for each setting, with saved random seeds.

| Setting | Main value | Also tested |
|---|---|---|
| Bot | One laptop, a different account for each guess | Ten laptops; every guess on one account; 1,000 addresses with 5 guesses each in 5 minutes |
| People logging in from the address | 100 | 30 and 300 |
| New devices | 10% | 30% |
| Mistyped passwords | 5% | 0% and 15% |
| Lottery rate, logins checked in 5 minutes | 50, 100, 150, 250, 500, 1,000 and 1,500 | |

The share of new devices follows the simulation in [StopGuessing](https://cormac.herley.org/docs/stopGuessing.pdf). The number of people and the share of mistyped passwords are our assumptions.

## What is measured

1. **People who get in within 2 minutes**, separately for remembered and new devices
2. **Their wait:** median and p95, counting only those who got in
3. **Bot guesses checked** in 5 minutes
4. **Puzzle time on the phone**, as a sign of battery use
5. **Server time spent checking tickets**, from the measured checking times

Results are given with 95% intervals across runs.

## How the result is judged

Judged at the main values, with Equihash 9 MB. "Guesses" means bot guesses compared with method 1.

| Result for method 5 | Conclusion |
|---|---|
| At least half of new-device logins get in within 2 minutes, with at most 5 times the guesses | The lottery is useful |
| The same, but it needs 5 to 20 times the guesses | The lottery gives a small benefit |
| Anything else | No useful benefit found |

The first two also need both of these:

- New devices get in more often than with method 3, and the 95% intervals do not overlap.
- Remembered devices get in at least as often as with method 3, within 1 percentage point.

"At least half" means that the lower end of the 95% interval is 50% or more. All settings are reported, including the ones where the lottery does badly.

## What we already knew

These rules were not set blind. A rough simulation on 31 December 2026, with one bot laptop, one phone and Equihash 9 MB, gave these median waits:

| Logins checked in 5 minutes | Median wait |
|---|---|
| 50 | 4.6 minutes |
| 300 | 48 seconds |
| 1,500 | 10 seconds |

It had no remembered devices, mistyped passwords, account limits or 2-minute limit. Those are what this test adds. Ten laptops made the waits about 10 times longer. We therefore expect the lottery to do badly there.

Portcullis proves that, in its model, the wait must grow with the attacker's computing power. We do not expect to avoid that.

## Expected weak points

- **Many addresses:** a bot that sends a few guesses from each address never starts the lottery. We expect every method to fail this test.
- **Extra guesses:** each step up in speed for real people is also a step up for the bot.
- **Battery:** a phone may solve puzzles for 2 minutes and still not get in.
- **Rivals not tested:** a code sent by email, and the other rules in StopGuessing.

## Changes

- **31 December 2026, before any test run:** the rules did not say what happens when a remembered device uses up its own 10 failures. It is then treated like any other device.
- **31 December 2026, before any test run:** details of the lottery that the rules left open. A drawn ticket must be used within 10 seconds. If nobody is waiting, the next ticket is drawn at once, but missed draws are not saved up.
