"""Puzzle settings and answer checks.

These checks are written separately from the browser solvers, so a solver bug
cannot hide itself. Equi-X is the exception: it uses the Tor Project's verify code.
"""

import atexit
import base64
import binascii
import hashlib
import re
import subprocess
import threading
from dataclasses import dataclass
from pathlib import Path

BENCHMARK = Path(__file__).resolve().parents[2] / "benchmark"
EQUIX_WASM = BENCHMARK / "public" / "equix.wasm"
EQUIX_VERIFY = BENCHMARK / "scripts" / "equix-verify.js"
HEX_PROOF = re.compile(r"[0-9a-f]{32}")
EQUIHASH_PROOF = 32  # entries in one Equihash answer
MAX_NONCE = 0xFFFFFFFF


@dataclass(frozen=True)
class Puzzle:
    kind: str  # "sha256", "equihash" or "equix"
    parts: int  # small puzzles per login
    hashes: int = 0  # average work, SHA-256 only
    bits: int = 0  # collision bits, Equihash only

    @property
    def target(self) -> int:
        """SHA-256: the first 32 bits of the hash must be below this."""
        return max(1, min(MAX_NONCE, round(2**32 / (self.hashes / self.parts)))) if self.hashes else 0

    @property
    def proof_length(self) -> int:
        """Length of one part's proof as text."""
        if self.kind == "equihash":
            return len(base64.b64encode(bytes((EQUIHASH_PROOF * (self.bits + 1) + 7) // 8)))
        return 32 if self.kind == "equix" else 0


# The study settings. See docs/method.md.
PUZZLES = {
    "sha256-5": Puzzle("sha256", parts=5, hashes=2_800_000),
    "sha256-20": Puzzle("sha256", parts=20, hashes=2_800_000),
    "sha256-50": Puzzle("sha256", parts=50, hashes=2_800_000),
    "equihash-15": Puzzle("equihash", parts=50, bits=15),
    "equihash-16": Puzzle("equihash", parts=20, bits=16),
    "equihash-17": Puzzle("equihash", parts=7, bits=17),
    "equihash-18": Puzzle("equihash", parts=3, bits=18),
    "equix": Puzzle("equix", parts=7),
}


def answer_has_right_shape(puzzle: Puzzle, nonces: list[int], proofs: list[str]) -> bool:
    """Cheap check that needs no hashing."""
    if len(nonces) != puzzle.parts or not all(0 <= n <= MAX_NONCE for n in nonces):
        return False
    if puzzle.kind == "sha256":
        return not proofs
    return len(proofs) == puzzle.parts and all(len(p) == puzzle.proof_length for p in proofs)


def answer_is_valid(puzzle: Puzzle, seed: bytes, nonces: list[int], proofs: list[str]) -> bool:
    """Checks every part and stops at the first wrong one."""
    if not answer_has_right_shape(puzzle, nonces, proofs):
        return False
    for part, nonce in enumerate(nonces):
        challenge = seed + part.to_bytes(4, "big") + nonce.to_bytes(4, "big")
        if puzzle.kind == "sha256":
            ok = int.from_bytes(hashlib.sha256(challenge).digest()[:4], "big") < puzzle.target
        elif puzzle.kind == "equihash":
            ok = _equihash_is_valid(challenge, puzzle.bits, proofs[part])
        else:
            ok = _equix.is_valid(challenge, proofs[part])
        if not ok:
            return False
    return True


def _equihash_is_valid(challenge: bytes, bits: int, proof: str) -> bool:
    width = bits + 1
    try:
        raw = base64.b64decode(proof, validate=True)
    except (binascii.Error, ValueError):
        return False
    packed = int.from_bytes(raw, "big")
    spare = len(raw) * 8 - EQUIHASH_PROOF * width
    if packed & ((1 << spare) - 1):  # unused bits must be zero, so each answer has one spelling
        return False
    packed >>= spare
    entries = [(packed >> (width * i)) & ((1 << width) - 1) for i in reversed(range(EQUIHASH_PROOF))]
    if len(set(entries)) != EQUIHASH_PROOF:
        return False

    # At every level the left half must start with the smaller entry. Checked first: no hashing.
    for half in (1, 2, 4, 8, 16):
        if any(entries[i] >= entries[i + half] for i in range(0, EQUIHASH_PROOF, 2 * half)):
            return False

    base = hashlib.blake2b(challenge)
    level = []
    for entry in entries:
        block = base.copy()
        block.update((entry >> 2).to_bytes(4, "big"))
        start = (entry & 3) * 16
        level.append(int.from_bytes(block.digest()[start : start + 16], "big"))
    for zero_bits in (bits, 2 * bits, 3 * bits, 4 * bits, 6 * bits):  # the last round clears two groups
        level = [a ^ b for a, b in zip(level[::2], level[1::2])]
        if any(value >> (128 - zero_bits) for value in level):
            return False
    return True


class _Equix:
    """Asks a small Node program that runs Tor's verify code. It stays open between checks."""

    def __init__(self) -> None:
        self._lock = threading.Lock()
        self._node: subprocess.Popen | None = None

    def is_valid(self, challenge: bytes, proof: str) -> bool:
        if not HEX_PROOF.fullmatch(proof):  # also keeps spaces and line breaks out of the message
            return False
        with self._lock:
            if self._node is None or self._node.poll() is not None:
                self._node = subprocess.Popen(
                    ["node", str(EQUIX_VERIFY)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1
                )
                atexit.register(self._node.kill)
            self._node.stdin.write(f"{challenge.hex()} {proof}\n")
            self._node.stdin.flush()
            reply = self._node.stdout.readline().strip()
        if reply not in ("0", "1"):
            raise RuntimeError("The Equi-X checker stopped")  # the login fails, never passes
        return reply == "1"


_equix = _Equix()
