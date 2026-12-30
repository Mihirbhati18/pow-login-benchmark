"""The login lottery: when an address is under attack, a few logins are drawn at random.

One solved puzzle is one ticket. Tickets are drawn at a fixed rate, so a faster attacker
gets more tickets but never more password checks than the rate allows.
"""

import secrets
import threading
from collections.abc import Callable, Iterable
from dataclasses import dataclass, field

TICKET_LIFE = 15  # seconds, from when the puzzle was issued
WIN_LIFE = 10  # seconds a winner has to come back
CLEANUP = 15

Ticket = tuple[str, str]  # account, puzzle seed


@dataclass
class _Pool:
    """The tickets of one address."""

    next_draw: float
    tickets: list[tuple[float, Ticket]] = field(default_factory=list)  # expiry, ticket
    winners: dict[Ticket, float] = field(default_factory=dict)  # ticket -> last moment to use it


class Lottery:
    """There is no timer. Draws that have come due are made whenever the pool is next used."""

    def __init__(self, interval: float, clock: Callable[[], float], choose: Callable[[int], int] = secrets.randbelow):
        if interval <= 0:
            raise ValueError("The time between draws must be above zero")
        self._interval = interval
        self._clock = clock
        self._choose = choose
        self._pools: dict[str, _Pool] = {}
        self._next_cleanup = 0.0
        self._lock = threading.Lock()

    @property
    def tracked(self) -> int:
        return sum(len(pool.tickets) + len(pool.winners) for pool in self._pools.values())

    def add(self, address: str, account: str, seed: str, expires: float) -> None:
        with self._lock:
            now = self._clock()
            self._cleanup(now)
            pool = self._pools.setdefault(address, _Pool(next_draw=now))
            self._draw(pool, now)
            # Draws missed while the pool was empty are not saved up.
            pool.next_draw = max(pool.next_draw, now) if not pool.tickets else pool.next_draw
            pool.tickets.append((expires, (account, seed)))
            self._draw(pool, now)

    def claim(self, address: str, account: str, seeds: Iterable[str]) -> bool:
        """Uses up one winning ticket, if this login holds one."""
        with self._lock:
            now = self._clock()
            pool = self._pools.get(address)
            if not pool:
                return False
            self._draw(pool, now)
            for seed in seeds:
                deadline = pool.winners.get((account, seed))
                if deadline is not None and now < deadline:
                    del pool.winners[account, seed]
                    return True
            return False

    def _draw(self, pool: _Pool, now: float) -> None:
        while pool.tickets and pool.next_draw <= now:
            # Swap the drawn ticket with the last one, so removing it takes the same time in any pool.
            index = self._choose(len(pool.tickets))
            pool.tickets[index], pool.tickets[-1] = pool.tickets[-1], pool.tickets[index]
            expires, ticket = pool.tickets.pop()
            if expires <= pool.next_draw:
                continue  # expired before this draw, so draw again
            pool.winners[ticket] = pool.next_draw + WIN_LIFE
            pool.next_draw += self._interval

    def _cleanup(self, now: float) -> None:
        if now < self._next_cleanup:
            return
        self._next_cleanup = now + CLEANUP
        for address, pool in list(self._pools.items()):
            self._draw(pool, now)
            pool.tickets = [entry for entry in pool.tickets if entry[0] > now]
            pool.winners = {ticket: deadline for ticket, deadline in pool.winners.items() if deadline > now}
            # A pool is kept until its next draw is due, or forgetting it would allow an early one.
            if not pool.tickets and not pool.winners and pool.next_draw <= now:
                del self._pools[address]
