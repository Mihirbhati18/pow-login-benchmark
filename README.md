# Proof-of-Work Login Benchmark

[![CI](https://github.com/Mihirbhati18/pow-login-benchmark/actions/workflows/ci.yml/badge.svg)](https://github.com/Mihirbhati18/pow-login-benchmark/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

**Can Bitcoin's mining puzzle protect a website login from bots without making a phone user wait?**

Small websites often rely on third-party CAPTCHAs to stop password-guessing bots. A proof-of-work puzzle is an alternative: the browser does a little work before logging in, which costs one user almost nothing but adds up for a bot. The catch is that attackers have faster hardware than phones. This project measures whether the trade is worth it, including where it fails, using one mid-range phone (iQOO Z9) and a laptop.

<img src="docs/images/benchmark-page.jpg" alt="The test page after 20 runs on a laptop, showing the median, the slowest 5% and a CSV download button" width="300">

*A demo run on a laptop with an easy puzzle. These are not study results.*

## Status

| Step | State |
|---|---|
| Test page | Working |
| Phone measurements | [Done](docs/results.md), 300 runs per puzzle on one phone |
| Equihash and Equi-X in the browser | Working |
| Login server with signed, single-use puzzles | Working |
| Attacker test on a graphics card and processor | [Done](docs/attacker-results.md) |
| Shared network test: stopping one bot without locking out everyone else | [Planned](docs/shared-network-test.md) |

## What works now

- Three puzzles in WebAssembly, run in a Web Worker so the page stays responsive:
  - **SHA-256**, as in Bitcoin, as 1 large puzzle or 5, 20 or 50 small ones
  - **Equihash**, written for this project, at four memory sizes from 5 to 37 MB
  - **Equi-X**, using Tor's own library, with about 3 MB
- A login server that asks for a puzzle after repeated failures, and refuses reused, expired, edited or stolen answers
- A setting that finds the difficulty for a 1-second median on a device
- Crashes, timeouts and closed pages are recorded instead of lost
- CSV export, plus a checker that verifies every answer without using the solvers

## Quick start

Needs [Node.js](https://nodejs.org) 22.9 or newer.

```
git clone https://github.com/Mihirbhati18/pow-login-benchmark.git
cd pow-login-benchmark/benchmark
npm ci
npm start
```

The Equi-X puzzle needs one extra build step with [Docker](https://www.docker.com): `npm run build:equix`. The other puzzles work without it.

Open the address it prints. To test a phone, use the Wi-Fi address with both devices on the same network. The full steps are in [benchmark/README.md](benchmark/README.md).

To try the login server, see [server/README.md](server/README.md).

## Tests

```
cd benchmark
npm test
```

The 18 tests check that:

- SHA-256 matches Node's own version on 2,000 inputs
- every Equihash answer passes a separately written checker, with about 2 answers per list, as theory predicts
- Equi-X gives the same answers as Tor's original C version
- altered answers are rejected

The login server has 142 tests of its own, covering replayed, expired, edited and moved puzzles, junk input, guesses sent all at once, copied or edited device cookies, and attempts to cheat the login lottery. Run them with `python -m pytest` in the `server` folder.

The Equi-X tests are skipped until it has been built.

## Results

<img src="docs/images/graph-tradeoff.png" alt="The p95 wait on the phone against a gaming laptop's lead. Equihash 9 MB has a short wait and the smallest lead" width="700">

| Puzzle | Median wait on the phone | p95 wait | Server check, p95 | Gaming laptop's lead over the phone |
|---|---|---|---|---|
| Equi-X | **958 ms** | 1,256 ms | 2.46 ms | 164 times (processor only) |
| Equihash 9 MB | 1,030 ms | 1,265 ms | 0.99 ms | **68 times** |
| Equihash 37 MB | 1,024 ms | 1,645 ms | 0.17 ms | 74 times |
| SHA-256, 20 parts | 1,068 ms | 1,491 ms | 0.06 ms | 650 times |

- Only Equi-X met every target, including a median of 1 second or less. All four kept the p95 under 2 seconds.
- Equihash cut the laptop's lead by about 9 times compared with SHA-256, with the solver we tested.
- **No puzzle is enough by itself.** One laptop could still try a million passwords in about four hours.

Details: [phone results](docs/results.md), [attacker results](docs/attacker-results.md), [related research](docs/related-work.md). The targets were [set before testing](docs/method.md).

## Limits

- Proof of work does not stop a large botnet that makes one attempt per device.
- It does not help when an attacker already has the right password. MFA and passkeys do more there.
- It needs JavaScript and uses battery.
- Only one mid-range phone is tested, so the results say nothing certain about cheaper or older phones, where the wait could be longer.

## Related work

The idea is not new. [ALTCHA](https://altcha.org), [mCaptcha](https://mcaptcha.org) and [HeCAPTe](https://www.drupal.org/project/hecapte_captcha) use proof of work in place of CAPTCHAs, and HeCAPTe already protects a login with Equihash in much the same way as this project, and Tor uses [Equi-X](https://spec.torproject.org/hspow-spec/v1-equix.html) to protect onion services. This project's aim is a fair, repeatable measurement.

## Tech stack

AssemblyScript, Rust, WebAssembly, JavaScript, Node.js, Python, FastAPI, pytest, Docker, GitHub Actions

## Docs

- [How it works](docs/architecture.md)
- [Test method and pass marks](docs/method.md)
- [Attacker test plan](docs/attacker-test.md) and [results](docs/attacker-results.md)
- [Shared network test: the rules](docs/shared-network-test.md)
- [How the results compare with published research](docs/related-work.md)
- [Decisions](docs/decisions.md)

## Author

Mihir Bhati ([@Mihirbhati18](https://github.com/Mihirbhati18)), B.Tech CSE, VIT Chennai. Course project.

Released under the [MIT License](LICENSE). The Equi-X build uses the `equix` and `hashx` libraries from the Tor Project, which are LGPL-3.0-only. They are downloaded when you build and are not stored in this repository.
