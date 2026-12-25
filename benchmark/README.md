# Puzzle speed test

A web page that times proof-of-work puzzles in a phone or laptop browser and saves the results as a CSV file.

## Run it

Needs Node 22.9 or newer. To use another port, copy `.env.example` to `.env` and edit it.

```
npm install
npm test
npm start
```

To include Equi-X, start Docker and run `npm run build:equix` once.

`npm start` prints the addresses to open. Use the Wi-Fi one on the phone, with both devices on the same Wi-Fi. If Windows Firewall asks, allow Node on private networks. Press Ctrl+C to stop the server.

## Test method

1. Set the phone's screen timeout to 10 minutes or more. Turn battery saver off.
2. For SHA-256, choose 5 small parts and enter the difficulty from [the test method](../docs/method.md). For a new device, **Set for a 1-second median** suggests one. For Equihash and Equi-X, tap that button once on the phone, then keep the same number of puzzles for every test of that setting.
3. Do 30 runs first, then 300 for the final test, spread over several sessions.
4. Repeat SHA-256 with 1 large part, using the same number of hashes.
5. Download the CSV, move it to `results/` on the laptop and check it:

```
npm run check -- results/your-file.csv
```

The checker verifies every answer without using the solvers and prints the median and p95 wait.

## What is measured

- `total_ms`: the full wait, including starting the solver. **Compare this with the pass marks.**
- `solve_ms`: only the puzzle.
- `attempts`: hashes tried (SHA-256) or lists tried (Equihash and Equi-X).
- `wasm_memory_mb`: memory given to the solver, not the whole browser.
- Every run starts a new worker, because a real login is always a first run.
- A run cut off by a crash or closed page is saved as `interrupted`.

## Limits

- Equihash answers are large, especially at 5 MB. Download and delete saved results before a 300-run test. The page stops and warns you if browser storage fills up.
- Results stay in that browser until deleted. Download them before clearing browser data.
- The page cannot read temperature or battery level, so the power setting is entered by hand.
