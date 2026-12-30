# Login server

A small login that asks suspicious visitors to solve a puzzle before their password is checked. It is a test environment with made-up accounts, not a ready-made login system.

## Run it

Needs Python 3.10 or newer, Node.js 22.9 or newer, and the solvers built from the `benchmark` folder (`npm ci`, then `npm run build`).

```
cd server
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements-dev.txt
python -m app --puzzle equihash-16
```

On macOS or Linux, activate with `source .venv/bin/activate`. Open http://localhost:8000. The accounts are in `accounts.example.json`. Enter a wrong password three times to see the puzzle.

Puzzles: `sha256-5`, `sha256-20`, `sha256-50`, `equihash-15` to `equihash-18`, and `equix`, which must be built first with `npm run build:equix`.

Set `POW_SECRET` (at least 32 characters) to keep puzzles valid across restarts. Without it, a new secret is made each time.

## Test and measure

```
python -m pytest
python scripts/measure_checks.py
```

## Rules

Failures are counted over 5 minutes.

| Failures | Same account, same address | One address, any account | One account, any address |
|---|---|---|---|
| Puzzle needed from | 3 | 10 | – |
| Refused from | 10 | 50 | 30 |

The server also does at most 600 password checks a minute.

### Remembered devices

Off unless the server is started with `--remember-devices`. After a correct login, the browser keeps a signed cookie for that account for 30 days. That browser then has its own allowance of 10 failures in 5 minutes for that account. Failures by anyone else, on the same address or the same account, do not affect it.

After 10 failures of its own, it is treated like any other device. The cookie only skips the limits. The password is always checked.

### Login lottery

Off unless the server is started with `--lottery DRAWS`, for example `--lottery 250`. It replaces the block on an address:

1. From 10 failures in 5 minutes, logins from that address enter a lottery.
2. Each solved puzzle is one ticket. It works for 15 seconds from when the puzzle was issued.
3. The server draws tickets at random, `DRAWS` times every 5 minutes, evenly spaced. Only a drawn login has its password checked.
4. A winner has 10 seconds to use the ticket. The page does this by itself, and gives up after 2 minutes.

A faster attacker gets more tickets, but never more guesses than the draws allow. The limits for each account still apply, and remembered devices skip the lottery.

## Limits

- Counts are kept in memory, so they reset on restart and work for one server process only.
- Someone using several addresses can lock an account for 5 minutes by failing 30 times. Any per-account limit has this problem.
- Behind a proxy, the server would see only the proxy's address.
- A copied device cookie gives its holder up to 10 extra guesses in 5 minutes on that one account. The server keeps no list of cookies, so it cannot cancel a single one. Changing `POW_SECRET` cancels them all.
- The lottery does not block an address that keeps sending wrong puzzle answers, so checking them costs some server time.
- There are no sessions. A successful login just says so.
- It uses plain HTTP. A real login needs HTTPS.
