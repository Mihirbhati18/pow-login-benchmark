"""Rate limits, and the rule for when a login needs a puzzle.

An attempt is counted as failed before the password is checked and taken back if it
succeeds. Otherwise many guesses sent together would all get in before any was counted.
"""

import enum
import ipaddress
import threading
import unicodedata
from collections import deque
from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class Limits:
    window: int = 300  # seconds
    # A puzzle is needed from this many failures.
    puzzle_after_pair: int = 3  # same account from the same address
    puzzle_after_address: int = 10  # one address, any accounts
    # Logins are refused from this many failures.
    block_pair: int = 10
    block_address: int = 50
    block_account: int = 30  # one account, any address
    # A remembered device has its own allowance, so other people's failures cannot lock it out.
    device_allowance: int = 10
    # Password checks per minute for the whole server.
    checks_per_minute: int = 600
    # Logins drawn per window for an address under attack. It replaces the block on that address.
    lottery_draws: int = 0  # 0 turns the lottery off

    def __post_init__(self) -> None:
        if self.puzzle_after_pair >= min(self.block_pair, self.block_account):
            raise ValueError("The pair must reach a puzzle before it is blocked")
        if self.puzzle_after_address >= self.block_address:
            raise ValueError("The address must reach a puzzle before it is blocked")
        if self.lottery_draws < 0:
            raise ValueError("The lottery cannot draw fewer than 0 logins")


class Status(enum.Enum):
    ALLOWED = "allowed"
    PUZZLE = "puzzle"
    LOTTERY = "lottery"
    BLOCKED = "blocked"
    BUSY = "busy"


@dataclass(frozen=True)
class Attempt:
    status: Status
    keys: tuple[tuple, ...] = ()  # what the attempt was counted against


class Guard:
    def __init__(self, limits: Limits, clock: Callable[[], float]):
        self._limits = limits
        self._clock = clock
        self._failures: dict[tuple, deque[float]] = {}
        self._checks: deque[float] = deque()
        self._next_cleanup = 0.0
        self._lock = threading.Lock()

    @property
    def tracked(self) -> int:
        return len(self._failures)

    def status(self, account: str, address: str, device: str | None = None) -> Status:
        with self._lock:
            return self._status(account, address, device)[0]

    def begin(self, account: str, address: str, solved: bool, device: str | None = None, drawn: bool = False) -> Attempt:
        """Takes a place for one password check, or says why not."""
        with self._lock:
            status, keys = self._status(account, address, device)
            if (
                status is Status.BLOCKED
                or (status is Status.PUZZLE and not (solved or drawn))
                or (status is Status.LOTTERY and not drawn)
            ):
                return Attempt(status)
            now = self._clock()
            while self._checks and self._checks[0] <= now - 60:
                self._checks.popleft()
            if len(self._checks) >= self._limits.checks_per_minute:
                return Attempt(Status.BUSY)
            self._checks.append(now)
            for key in keys:
                self._failures.setdefault(key, deque()).append(now)
            return Attempt(Status.ALLOWED, keys)

    def succeeded(self, attempt: Attempt) -> None:
        """Takes back the attempt counted by begin, and clears this account at this address,
        or this device if it was a remembered one."""
        own, *others = attempt.keys
        with self._lock:
            self._failures.pop(own, None)
            for key in others:
                times = self._failures.get(key)
                if times:
                    times.pop()
                if not times:
                    self._failures.pop(key, None)

    def bad_answer(self, address: str) -> None:
        """A wrong puzzle answer counts against the address only. Counting it against the
        account would let anyone lock an account without solving a puzzle."""
        with self._lock:
            times = self._failures.setdefault(("address", address), deque())
            if len(times) < self._limits.block_address:
                times.append(self._clock())

    def _status(self, account: str, address: str, device: str | None) -> tuple[Status, tuple[tuple, ...]]:
        self._cleanup()
        limits = self._limits
        # Past its allowance, a remembered device is treated like any other.
        if device and self._count(("device", device)) < limits.device_allowance:
            return Status.ALLOWED, (("device", device),)
        keys = self._keys(account, address)
        pair, by_address, by_account = (self._count(key) for key in keys)
        if pair >= limits.block_pair or by_account >= limits.block_account:
            return Status.BLOCKED, keys
        if limits.lottery_draws and by_address >= limits.puzzle_after_address:
            return Status.LOTTERY, keys
        if by_address >= limits.block_address:
            return Status.BLOCKED, keys
        if pair >= limits.puzzle_after_pair or by_address >= limits.puzzle_after_address:
            return Status.PUZZLE, keys
        return Status.ALLOWED, keys

    @staticmethod
    def _keys(account: str, address: str) -> tuple[tuple, tuple, tuple]:
        return ("pair", account, address), ("address", address), ("account", account)

    def _count(self, key: tuple) -> int:
        times = self._failures.get(key)
        if not times:
            return 0
        oldest = self._clock() - self._limits.window
        while times and times[0] <= oldest:
            times.popleft()
        if not times:
            del self._failures[key]
        return len(times)

    def _cleanup(self) -> None:
        """Once a minute, forget everyone whose failures are all too old."""
        now = self._clock()
        if now < self._next_cleanup:
            return
        self._next_cleanup = now + 60
        for key in list(self._failures):
            self._count(key)


def normal_account(name: str) -> str:
    """One spelling per account, so changing capitals does not dodge the limits."""
    return unicodedata.normalize("NFKC", name).strip().casefold()


def normal_address(address: str) -> str:
    """One IPv6 user usually controls a whole /64 block, so it counts as one address."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return address
    if ip.version == 6:
        if ip.ipv4_mapped:
            return str(ip.ipv4_mapped)
        return str(ipaddress.IPv6Network((int(ip), 64), strict=False))
    return str(ip)
