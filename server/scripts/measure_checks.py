"""Times how long the server takes to check puzzle answers.

Run from the server folder: python scripts/measure_checks.py
The password check is not included. Nothing else should be running.
"""

import json
import sys
import time
from pathlib import Path

SERVER = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SERVER))

from app import challenges as module  # noqa: E402
from app.challenges import Answer, Challenges, Result  # noqa: E402
from app.puzzles import EQUIX_WASM  # noqa: E402

RUNS = 2000


def p95(times: list[float]) -> float:
    return sorted(times)[int(len(times) * 0.95)]


def measure(name: str, answers: list[dict], junk: bool) -> tuple[float, float, float]:
    """Full check: signature, expiry, single use and the solution, in milliseconds."""
    challenges = Challenges(b"x" * 32, name, 120, time.time)
    times = []
    for run in range(RUNS + 50):
        answer = answers[run % len(answers)]
        # Issue a real token for the solved seed.
        module.secrets.token_bytes = lambda _n, seed=answer["seed"]: bytes.fromhex(seed)
        token = challenges.issue("asha", "203.0.113.5")["token"]
        challenges._used.clear()
        nonces = [n + 1 for n in answer["nonces"]] if junk else answer["nonces"]
        start = time.perf_counter()
        result = challenges.redeem(Answer(token, nonces, answer["proofs"]), "asha", "203.0.113.5")
        times.append((time.perf_counter() - start) * 1000)
        assert (result is Result.OK) != junk, result
    times = times[50:]  # warm-up
    return p95(times), sorted(times)[len(times) // 2], max(times)


def main() -> None:
    solved = json.loads((SERVER / "tests" / "answers.json").read_text())
    print(f"{RUNS} checks each, in milliseconds")
    print(f"{'puzzle':<13}{'answer':<8}{'median':>8}{'p95':>8}{'slowest':>9}{'answer size':>13}")
    for name, data in solved.items():
        if name == "equix" and not EQUIX_WASM.exists():
            continue
        size = len(json.dumps(data["answers"][0]))
        for junk in (False, True):
            high, middle, slowest = measure(name, data["answers"], junk)
            print(f"{name:<13}{'wrong' if junk else 'right':<8}{middle:>8.2f}{high:>8.2f}{slowest:>9.2f}{size:>11} B")


if __name__ == "__main__":
    main()
