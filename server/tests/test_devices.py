"""Remembered devices: they must help their owner and nobody else."""

from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import get_puzzle, login, solve
from fastapi.testclient import TestClient

from app.devices import LIFETIME
from app.main import Settings, create_app, example_accounts

ACCOUNTS = example_accounts()
SHARED = "203.0.113.5"  # everyone on the college Wi-Fi


@pytest.fixture
def app(clock):
    return create_app(Settings(puzzle="easy", clock=clock, remember_devices=True))


@pytest.fixture
def known(visit):
    """A browser that has logged in as asha before."""
    client = visit()
    assert login(client, password=ACCOUNTS["asha"]).status_code == 200
    return client


def attack_address(client, count=60):
    """A bot that solves every puzzle and uses a new name for each guess, until it is refused."""
    for i in range(count):
        reply = login(client, f"user{i}")
        if reply.status_code == 428:
            reply = login(client, f"user{i}", answer=solve(reply.json()["challenge"]))
    assert reply.status_code == 429


def token_of(client):
    return next(iter(client.cookies.jar)).value


def test_known_device_gets_in_while_its_address_is_blocked(visit, known):
    attack_address(visit())
    assert login(visit(), password=ACCOUNTS["asha"]).status_code == 429  # a new device cannot
    assert login(known, password=ACCOUNTS["asha"]).status_code == 200


def test_known_device_gets_in_while_its_account_is_locked(visit, known):
    for i in range(3):
        bot = visit(f"198.51.100.{i}")
        for _ in range(10):
            reply = login(bot)
            if reply.status_code == 428:
                login(bot, answer=solve(reply.json()["challenge"]))
    assert login(visit("198.51.100.9"), password=ACCOUNTS["asha"]).status_code == 429
    assert login(known, password=ACCOUNTS["asha"]).status_code == 200


def test_known_device_has_a_limit_too(known):
    codes = [login(known).status_code for _ in range(14)]
    # 10 of its own, then the same 3 free tries as any other device.
    assert codes == [401] * 13 + [428]


def test_guesses_sent_together_from_a_known_device(known):
    with ThreadPoolExecutor(20) as pool:
        codes = list(pool.map(lambda _: login(known).status_code, range(30)))
    assert codes.count(401) == 13


def test_success_gives_the_allowance_back(known):
    for _ in range(3):
        assert [login(known).status_code for _ in range(9)] == [401] * 9
        assert login(known, password=ACCOUNTS["asha"]).status_code == 200


def test_known_device_failures_do_not_count_against_others(visit, known):
    for _ in range(10):
        login(known)
    assert [login(visit()).status_code for _ in range(4)] == [401, 401, 401, 428]


def test_token_is_only_good_for_its_own_account(visit, known, app):
    attack_address(visit())
    assert login(known, "ravi", ACCOUNTS["ravi"]).status_code == 429
    # Even renamed to look like ravi's cookie.
    cookie = app.state.devices.cookie_name("ravi")
    known.cookies.set(cookie, token_of(known), path="/api/login")
    assert login(known, "ravi", ACCOUNTS["ravi"]).status_code == 429


def test_two_people_sharing_a_computer_are_both_remembered(visit, known):
    assert login(known, "ravi", ACCOUNTS["ravi"]).status_code == 200
    attack_address(visit())
    assert login(known, "asha", ACCOUNTS["asha"]).status_code == 200
    assert login(known, "ravi", ACCOUNTS["ravi"]).status_code == 200


def test_token_expires(visit, known, app, clock):
    token = token_of(known)
    clock.now += LIFETIME - 1
    assert app.state.devices.read(token, "asha")
    clock.now += 1
    assert app.state.devices.read(token, "asha") is None


@pytest.mark.parametrize("change", [
    lambda d, e, s: f"{'0' * 32}.{e}.{s}",
    lambda d, e, s: f"{d}.{int(e) + 9999}.{s}",
    lambda d, e, s: f"{d}.{e}.{'0' * 64}",
    lambda d, e, s: f"{d}{e}..{s}",
    lambda d, e, s: "",
    lambda d, e, s: "..",
    lambda d, e, s: "a.b.é",
    lambda d, e, s: "a." * 5000,
])
def test_edited_or_broken_token(known, app, change):
    assert app.state.devices.read(change(*token_of(known).split(".")), "asha") is None


def test_wrong_password_is_never_remembered(visit):
    client = visit()
    answer = solve(get_puzzle(client))
    login(client, answer=answer)
    login(client, "nobody")
    assert not client.cookies


def test_cookie_is_hidden_from_scripts_and_does_not_name_the_account(visit):
    header = login(visit(), password=ACCOUNTS["asha"]).headers["set-cookie"]
    assert "HttpOnly" in header and "SameSite=strict" in header and "Path=/api/login" in header
    assert "asha" not in header and "Secure" not in header


def test_cookie_is_secure_over_https(app):
    client = TestClient(app, base_url="https://testserver", client=(SHARED, 50000))
    assert "Secure" in login(client, password=ACCOUNTS["asha"]).headers["set-cookie"]


def test_off_by_default(clock):
    client = TestClient(create_app(Settings(puzzle="easy", clock=clock)), client=(SHARED, 50000))
    assert "set-cookie" not in login(client, password=ACCOUNTS["asha"]).headers
