"""Signed puzzles that expire, work once, and belong to one account and address."""

import base64
import binascii
import enum
import hashlib
import hmac
import json
import secrets
import threading
from collections.abc import Callable
from dataclasses import dataclass

from .puzzles import PUZZLES, answer_has_right_shape, answer_is_valid

MAX_TOKEN = 512


class Result(str, enum.Enum):
    OK = "ok"
    MALFORMED = "malformed"
    BAD_SIGNATURE = "bad_signature"  # edited, forged, or made for another account or address
    EXPIRED = "expired"
    ALREADY_USED = "already_used"
    WRONG_ANSWER = "wrong_answer"
    BUSY = "busy"


@dataclass(frozen=True)
class Answer:
    token: str
    nonces: list[int]
    proofs: list[str]


class Challenges:
    def __init__(self, secret: bytes, puzzle: str, lifetime: int, clock: Callable[[], float], max_used: int = 100_000):
        if len(secret) < 32:
            raise ValueError("The signing secret must be at least 32 bytes")
        self._secret = secret
        self._name = puzzle
        self._lifetime = lifetime
        self._clock = clock
        self._max_used = max_used
        self._used: dict[bytes, float] = {}  # seed -> expiry, oldest first
        self._lock = threading.Lock()

    @property
    def used_count(self) -> int:
        return len(self._used)

    def issue(self, account: str, address: str, lottery_life: int | None = None) -> dict:
        """Nothing is stored here, so asking for many puzzles costs the server no memory.

        A lottery puzzle is marked as one, so nobody can save up ordinary puzzles and turn
        them into tickets."""
        lifetime = lottery_life or self._lifetime
        puzzle = PUZZLES[self._name]
        seed = secrets.token_bytes(32)
        payload = json.dumps([self._name, seed.hex(), int(self._clock()) + lifetime, bool(lottery_life)]).encode()
        token = f"{_encode(payload)}.{_encode(self._sign(payload, account, address))}"
        return {
            "token": token,
            "puzzle": puzzle.kind,
            "parts": puzzle.parts,
            "bits": puzzle.bits,
            "target": puzzle.target,
            "seed": seed.hex(),
            "expires_in": lifetime,
        }

    def redeem(self, answer: Answer, account: str, address: str) -> Result:
        """Checks an answer, cheapest step first. Each puzzle gets one try."""
        if len(answer.token) > MAX_TOKEN:
            return Result.MALFORMED
        try:
            payload, signature = (_decode(part) for part in answer.token.split("."))
        except (ValueError, binascii.Error):
            return Result.MALFORMED
        if not hmac.compare_digest(signature, self._sign(payload, account, address)):
            return Result.BAD_SIGNATURE
        name, seed_hex, expires, _ = json.loads(payload)  # signed by us, so safe to read
        if self._clock() >= expires:
            return Result.EXPIRED
        puzzle, seed = PUZZLES[name], bytes.fromhex(seed_hex)
        if not answer_has_right_shape(puzzle, answer.nonces, answer.proofs):
            return Result.MALFORMED
        # Marked as used before the costly step, so copies sent together cannot both pass.
        claimed = self._claim(seed, expires)
        if claimed is not Result.OK:
            return claimed
        return Result.OK if answer_is_valid(puzzle, seed, answer.nonces, answer.proofs) else Result.WRONG_ANSWER

    @staticmethod
    def ticket(answer: Answer) -> tuple[str, int] | None:
        """The seed and expiry of a lottery puzzle. Only for answers that redeem has accepted."""
        _, seed, expires, for_lottery = json.loads(_decode(answer.token.split(".")[0]))
        return (seed, expires) if for_lottery else None

    def _claim(self, seed: bytes, expires: float) -> Result:
        with self._lock:
            now = self._clock()
            while self._used and next(iter(self._used.values())) <= now:
                del self._used[next(iter(self._used))]
            if seed in self._used:
                return Result.ALREADY_USED
            if len(self._used) >= self._max_used:
                return Result.BUSY
            self._used[seed] = expires
            return Result.OK

    def _sign(self, payload: bytes, account: str, address: str) -> bytes:
        # JSON keeps the three values apart, so they cannot be shifted into each other.
        message = json.dumps([payload.hex(), account, address]).encode()
        return hmac.new(self._secret, message, hashlib.sha256).digest()


def _encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).decode().rstrip("=")


def _decode(text: str) -> bytes:
    data = base64.b64decode(text + "=" * (-len(text) % 4), altchars=b"-_", validate=True)
    if _encode(data) != text:
        raise ValueError("not the standard spelling")
    return data
