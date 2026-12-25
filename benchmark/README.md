# Puzzle speed test

A web page that times SHA-256 proof-of-work puzzles in a phone or laptop browser and saves the results as a CSV file.

## Run it

Needs Node 22.9 or newer. To use another port, copy `.env.example` to `.env` and edit it.

```
npm install
npm test
npm start
```

`npm start` prints the addresses to open. Use the Wi-Fi one on the phone, with both devices on the same Wi-Fi. If Windows Firewall asks, allow Node on private networks. Press Ctrl+C to stop the server.

## Test method

1. Set the phone's screen timeout to 10 minutes or more. Turn battery saver off.
2. Choose 5 small parts and enter the difficulty from [the test method](../docs/method.md). For a new device, **Set for a 1-second median** suggests one.
3. Do 30 runs first, then 300 for the final test, spread over several sessions.
4. Repeat with 1 large part, using the same number of hashes.
5. Download the CSV, move it to `results/` on the laptop and check it:

```
npm run check -- results/your-file.csv
```

The checker recomputes every answer with Node's own SHA-256 and prints the median and p95 wait.

## What is measured

- `total_ms`: the full wait, including starting the solver. **Compare this with the pass marks.**
- `solve_ms`: only the puzzle.
- `wasm_memory_mb`: memory given to the solver, not the whole browser.
- Every run starts a new worker, because a real login is always a first run.
- A run cut off by a crash or closed page is saved as `interrupted`.

## Limits

- Results stay in that browser until deleted. Download them before clearing browser data.
- The page cannot read temperature or battery level, so the power setting is entered by hand.
