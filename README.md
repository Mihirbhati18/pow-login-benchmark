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
| SHA-256 test page | Working |
| Phone measurements | First screening done on one phone |
| Equihash and Equi-X in the browser | Not started |
| Login server with signed, single-use puzzles | Not started |

## What works now

- SHA-256 puzzle solver in WebAssembly, run in a Web Worker so the page stays responsive
- One large puzzle or five small ones, to compare how much the wait varies
- A setting that finds the difficulty for a 1-second median on a device
- Crashes, timeouts and closed pages are recorded instead of lost
- CSV export, plus a checker that recomputes every answer with a separate SHA-256

## Quick start

Needs [Node.js](https://nodejs.org) 22.9 or newer.

```
git clone https://github.com/Mihirbhati18/pow-login-benchmark.git
cd pow-login-benchmark/benchmark
npm ci
npm start
```

Open the address it prints. To test a phone, use the Wi-Fi address with both devices on the same network. The full steps are in [benchmark/README.md](benchmark/README.md).

## Tests

```
cd benchmark
npm test
```

The tests compare the solver with Node's own SHA-256 on 2,000 inputs, check that the difficulty gives the expected amount of work, and confirm that altered answers are rejected.

## Results

No final results yet. Phone results will be added here with the raw CSV files. The pass marks were [set before testing](docs/method.md).

## Limits

- Proof of work does not stop a large botnet that makes one attempt per device.
- It does not help when an attacker already has the right password. MFA and passkeys do more there.
- It needs JavaScript and uses battery.
- Only one mid-range phone is tested, so the results say nothing certain about cheaper or older phones, where the wait could be longer.

## Related work

The idea is not new. [ALTCHA](https://altcha.org), [mCaptcha](https://mcaptcha.org) and [HeCAPTe](https://www.drupal.org/project/hecapte_captcha) use proof of work in place of CAPTCHAs, and Tor uses [Equi-X](https://spec.torproject.org/hspow-spec/v1-equix.html) to protect onion services. This project's aim is a fair, repeatable measurement.

## Tech stack

AssemblyScript, WebAssembly, JavaScript, Node.js, GitHub Actions

## Docs

- [How it works](docs/architecture.md)
- [Test method and pass marks](docs/method.md)
- [Decisions](docs/decisions.md)

## Author

Mihir Bhati ([@Mihirbhati18](https://github.com/Mihirbhati18)), B.Tech CSE, VIT Chennai. Course project.

Released under the [MIT License](LICENSE).
