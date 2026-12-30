"""The login lottery: a fast attacker may win often, but never more often than the draw rate."""

import random
from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import login, solve

from app.limits import Limits
from app.lottery import TICKET_LIFE, WIN_LIFE, Lottery
from app.main import Settings, create_app, example_accounts

ACCOUNTS = example_accounts()
DRAWS = 60  # one every 5 seconds
EVERY = 300 / DRAWS


@pytest.fixture
def app(clock):
    return create_app(Settings(puzzle="easy", clock=clock, remember_devices=True, limits=Limits(lottery_draws=DRAWS)))


@pytest.fixture
def under_attack(visit):
    """Ten failures, which is when the lottery starts."""
    bot = visit()
    assert [login(bot, f"user{i}").status_code for i in range(10)] == [401] * 10
    return bot


def send(client, username="asha", password="wrong", answer=None, tickets=()):
    body = {"username": username, "password": password, "tickets": list(tickets)}
    return client.post("/api/login", json=body | ({"answer": answer} if answer else {}))


def enter(client, username="asha", password="wrong"):
    """Solves one puzzle and hands it in. Returns the reply and the ticket."""
    challenge = send(client, username, password).json()["challenge"]
    return send(client, username, password, solve(challenge)), challenge["seed"]


def seeded(clock, interval=1.0, seed=1):
    return Lottery(interval, clock, random.Random(seed).randrange)


# The lottery on its own


def test_first_ticket_wins_at_once_and_the_next_one_waits(clock):
    lottery = seeded(clock, 5)
    lottery.add("wifi", "asha", "a", clock.now + 15)
    lottery.add("wifi", "ravi", "b", clock.now + 15)
    assert lottery.claim("wifi", "asha", ["a"])
    assert not lottery.claim("wifi", "ravi", ["b"])
    clock.now += 5
    assert lottery.claim("wifi", "ravi", ["b"])


def test_a_win_works_once_and_only_for_its_account_and_address(clock):
    lottery = seeded(clock)
    lottery.add("wifi", "asha", "a", clock.now + 15)
    assert not lottery.claim("wifi", "ravi", ["a"])
    assert not lottery.claim("home", "asha", ["a"])
    assert lottery.claim("wifi", "asha", ["a"])
    assert not lottery.claim("wifi", "asha", ["a"])


def test_a_win_must_be_used_in_time(clock):
    lottery = seeded(clock)
    lottery.add("wifi", "asha", "a", clock.now + 15)
    clock.now += WIN_LIFE
    assert not lottery.claim("wifi", "asha", ["a"])


def test_expired_tickets_never_win(clock):
    lottery = seeded(clock, 20)
    lottery.add("wifi", "bot", "first", clock.now + 15)
    lottery.add("wifi", "asha", "a", clock.now + 15)
    clock.now += 20
    assert not lottery.claim("wifi", "asha", ["a"])


def test_quiet_time_does_not_save_up_draws(clock):
    lottery = seeded(clock)
    lottery.add("wifi", "asha", "a", clock.now + 15)
    clock.now += 1000
    for name in "bcdef":
        lottery.add("wifi", "bot", name, clock.now + 15)
    assert sum(lottery.claim("wifi", "bot", [name]) for name in "bcdef") == 1


@pytest.mark.parametrize("speed", [5, 100, 1000])
def test_a_faster_bot_never_gets_more_than_the_draw_rate(clock, speed):
    lottery, wins = seeded(clock), 0
    for second in range(60):
        names = [f"{second}-{i}" for i in range(speed)]
        for name in names:
            lottery.add("wifi", "bot", name, clock.now + 15)
        clock.now += 1
        live = [f"{s}-{i}" for s in range(max(0, second - 15), second + 1) for i in range(speed)]
        while lottery.claim("wifi", "bot", live):
            wins += 1
    assert 60 <= wins <= 61  # one a second, and the first one at once


def test_every_ticket_has_the_same_chance(clock):
    """A phone with 1 ticket for every 9 of the bot's should win about 1 draw in 10."""
    lottery, wins, rounds = seeded(clock), 0, 4000
    for n in range(rounds):
        for i in range(9):
            lottery.add("wifi", "bot", f"{n}-{i}", clock.now + 15)
        lottery.add("wifi", "asha", str(n), clock.now + 15)
        clock.now += 1
        wins += lottery.claim("wifi", "asha", [str(m) for m in range(max(0, n - 20), n + 1)])
    assert wins / rounds == pytest.approx(0.1, abs=0.015)


def test_addresses_do_not_share_draws(clock):
    lottery = seeded(clock, 5)
    lottery.add("wifi", "bot", "a", clock.now + 15)
    lottery.add("home", "asha", "b", clock.now + 15)
    assert lottery.claim("home", "asha", ["b"])


def test_memory_is_bounded_and_given_back(clock):
    lottery = seeded(clock)
    for second in range(120):
        for i in range(100):
            lottery.add("wifi", "bot", f"{second}-{i}", clock.now + 15)
        clock.now += 1
    assert lottery.tracked < 100 * 32
    clock.now += 60
    lottery.add("home", "asha", "a", clock.now + 15)
    assert lottery.tracked == 1 and len(lottery._pools) == 1


# The lottery in the login


def test_no_lottery_on_a_quiet_address(visit):
    assert login(visit(), password=ACCOUNTS["asha"]).status_code == 200


def test_lottery_starts_and_a_new_device_can_win(visit, under_attack, clock):
    first, _ = enter(under_attack, "user99")
    assert first.status_code == 401  # the first ticket is drawn at once, and the bot guesses wrong
    phone = visit()
    reply, ticket = enter(phone, password=ACCOUNTS["asha"])
    assert reply.status_code == 428
    assert (reply.json()["lottery"], reply.json()["reason"]) == (True, "not_drawn")
    clock.now += EVERY
    assert send(phone, password=ACCOUNTS["asha"], tickets=[ticket]).status_code == 200
    assert send(phone, password=ACCOUNTS["asha"]).status_code == 200  # remembered from now on


def test_address_is_never_blocked_but_guesses_are_capped(under_attack, clock):
    start, guesses, tickets, n = clock.now, 0, [], 0
    while clock.now < start + 300:
        n += 1
        name = f"bot{n}"
        challenge = send(under_attack, name).json()["challenge"]
        reply = send(under_attack, name, answer=solve(challenge))
        assert reply.status_code in (401, 428)
        guesses += reply.status_code == 401
        tickets.append((name, challenge["seed"]))
        for owner, seed in tickets[-15:]:
            guesses += send(under_attack, owner, tickets=[seed]).status_code == 401
        clock.now += 1
    assert DRAWS * 0.9 <= guesses <= DRAWS + 1


def test_a_solved_puzzle_is_not_enough(visit, under_attack):
    enter(under_attack, "user99")
    codes = [enter(visit(), "ravi", ACCOUNTS["ravi"])[0].status_code for _ in range(20)]
    assert codes == [428] * 20


def test_tickets_cannot_be_made_up_reused_or_moved(visit, under_attack, clock):
    enter(under_attack, "user99")
    phone = visit()
    _, ticket = enter(phone)
    clock.now += EVERY
    assert send(phone, tickets=["00" * 32, "", "junk"]).status_code == 428
    assert send(phone, "ravi", ACCOUNTS["ravi"], tickets=[ticket]).status_code == 428
    assert send(visit("198.51.100.7"), "asha", tickets=[ticket]).status_code == 401  # quiet address, ticket ignored
    assert send(phone, tickets=[ticket]).status_code == 401
    assert send(phone, tickets=[ticket]).status_code == 428


def test_one_puzzle_gives_one_ticket(under_attack, app):
    enter(under_attack, "user99")
    challenge = send(under_attack).json()["challenge"]
    answer, before = solve(challenge), app.state.lottery.tracked
    with ThreadPoolExecutor(8) as pool:
        list(pool.map(lambda _: send(under_attack, answer=answer), range(8)))
    assert app.state.lottery.tracked == before + 1


def test_a_win_sent_many_times_gives_one_guess(under_attack, clock):
    enter(under_attack, "user99")
    _, ticket = enter(under_attack)
    clock.now += EVERY
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda _: send(under_attack, tickets=[ticket]).status_code, range(8)))
    assert sorted(codes) == [401] + [428] * 7


def test_ordinary_puzzles_cannot_be_saved_up_for_the_lottery(visit, app):
    bot = visit()
    for _ in range(3):
        login(bot)
    saved = solve(login(bot).json()["challenge"])
    for i in range(7):
        login(bot, f"user{i}")
    reply = send(bot, answer=saved)
    assert reply.status_code == 428 and reply.json()["lottery"]
    assert app.state.lottery.tracked == 0


def test_lottery_puzzles_expire_sooner(under_attack, clock):
    challenge = send(under_attack).json()["challenge"]
    assert challenge["expires_in"] == TICKET_LIFE
    clock.now += TICKET_LIFE
    assert send(under_attack, answer=solve(challenge)).json()["reason"] == "expired"


def test_wrong_answer_gives_no_ticket(under_attack, app):
    answer = solve(send(under_attack).json()["challenge"])
    answer["nonces"][-1] += 1
    assert send(under_attack, answer=answer).json()["reason"] == "wrong_answer"
    assert app.state.lottery.tracked == 0


def test_account_limit_still_holds(visit, under_attack, clock):
    codes = []
    for _ in range(12):
        reply = send(under_attack, "asha")
        if reply.status_code == 428:
            challenge = reply.json()["challenge"]
            reply = send(under_attack, "asha", answer=solve(challenge))
        codes.append(reply.status_code)
        clock.now += EVERY
    assert codes == [401] * 10 + [429] * 2


def test_remembered_device_skips_the_lottery(visit):
    known = visit()
    login(known, password=ACCOUNTS["asha"])
    bot = visit()
    for i in range(10):
        login(bot, f"user{i}")
    enter(bot, "user99")
    assert login(known, password=ACCOUNTS["asha"]).status_code == 200


def test_too_many_tickets_in_one_request_are_refused(under_attack):
    assert send(under_attack, tickets=["a" * 64] * 129).status_code == 422
    assert send(under_attack, tickets=["a" * 65]).status_code == 422


def test_largest_real_request_fits(under_attack):
    """128 tickets and the longest real answer, 50 Equihash proofs."""
    answer = {"token": "a" * 512, "nonces": [4_000_000_000] * 50, "proofs": ["f" * 80] * 50}
    assert send(under_attack, answer=answer, tickets=["a" * 64] * 128).status_code == 428


def test_settings_are_checked(clock):
    with pytest.raises(ValueError):
        Limits(lottery_draws=-1)
    with pytest.raises(ValueError):
        Lottery(0, clock)
