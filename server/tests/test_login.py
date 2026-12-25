"""Attacks and misuse against the login itself."""

import json
from concurrent.futures import ThreadPoolExecutor

import pytest
from conftest import get_puzzle, login, payload_of, solve

from app.challenges import _encode
from app.limits import Limits, normal_address
from app.main import MAX_BODY, example_accounts

RIGHT = example_accounts()["asha"]


def reason(reply):
    assert reply.status_code == 428
    return reply.json()["reason"]


def test_normal_login_needs_no_puzzle(visit):
    assert login(visit(), password=RIGHT).json() == {"ok": True}


def test_puzzle_after_three_failures_then_login_works(visit):
    client = visit()
    assert [login(client).status_code for _ in range(4)] == [401, 401, 401, 428]
    assert reason(login(client, password=RIGHT)) == "too_many_failures"  # even the right password waits
    answer = solve(get_puzzle(client))
    assert login(client, password=RIGHT, answer=answer).status_code == 200
    assert login(client, password=RIGHT).status_code == 200  # cleared by the success


def test_valid_answer_does_not_replace_the_password(visit):
    client = visit()
    assert login(client, answer=solve(get_puzzle(client))).status_code == 401


def test_wrong_answer(visit):
    client = visit()
    answer = solve(get_puzzle(client))
    answer["nonces"][-1] += 1
    assert reason(login(client, password=RIGHT, answer=answer)) == "wrong_answer"


def test_reused_answer(visit):
    client = visit()
    answer = solve(get_puzzle(client))
    assert login(client, answer=answer).status_code == 401
    assert reason(login(client, password=RIGHT, answer=answer)) == "already_used"


def test_wrong_answer_cannot_be_corrected_and_sent_again(visit):
    client = visit()
    answer = solve(get_puzzle(client))
    login(client, answer=answer | {"nonces": [n + 1 for n in answer["nonces"]]})
    assert reason(login(client, password=RIGHT, answer=answer)) == "already_used"


def test_copies_sent_together_pass_once(visit):
    client = visit()
    answer = solve(get_puzzle(client))
    with ThreadPoolExecutor(8) as pool:
        codes = list(pool.map(lambda _: login(client, answer=answer).status_code, range(8)))
    assert sorted(codes) == [401] + [428] * 7


def test_expired_puzzle(visit, clock):
    client = visit()
    answer = solve(get_puzzle(client))
    clock.now += 120
    assert reason(login(client, password=RIGHT, answer=answer)) == "expired"


def test_used_puzzle_stays_refused_after_it_is_forgotten(visit, clock, app):
    client = visit()
    answer = solve(get_puzzle(client))
    login(client, answer=answer)
    clock.now += 121
    login(client, answer=solve(get_puzzle(client)))
    assert app.state.challenges.used_count == 1  # the old one is gone from memory
    assert reason(login(client, answer=answer)) == "expired"


@pytest.mark.parametrize("change", [
    lambda p: ["sha256-5", p[1], p[2]],
    lambda p: [p[0], "00" * 32, p[2]],
    lambda p: [p[0], p[1], p[2] + 9999],
])
def test_edited_puzzle(visit, change):
    client = visit()
    answer = solve(get_puzzle(client))
    signature = answer["token"].split(".")[1]
    answer["token"] = _encode(json.dumps(change(payload_of(answer["token"]))).encode()) + "." + signature
    assert reason(login(client, password=RIGHT, answer=answer)) == "bad_signature"


def test_answer_moved_to_another_account_or_address(visit):
    first, second = visit("203.0.113.5"), visit("203.0.113.6")
    answer = solve(get_puzzle(first, "asha"))
    get_puzzle(first, "ravi")
    assert reason(login(first, "ravi", answer=answer)) == "bad_signature"
    get_puzzle(second, "asha")
    assert reason(login(second, "asha", answer=answer)) == "bad_signature"
    assert login(first, "asha", RIGHT, answer).status_code == 200  # still good for its owner


@pytest.mark.parametrize("token", ["", ".", "a.b.c", "!!.!!", "é.é", "A" * 512])
def test_broken_token(visit, token):
    client = visit()
    get_puzzle(client)
    assert reason(login(client, answer={"token": token, "nonces": [0, 0, 0]})) in ("malformed", "bad_signature")


@pytest.mark.parametrize("body", [
    b"", b"{", b"[]", b"null", b'{"username":"asha"}', b"\xff\xfe", b"[" * 9000,
    b'{"username":"asha","password":1}', b'{"username":"\\ud800","password":"x"}',
    b'{"username":"asha","password":"x","extra":1}',
    b'{"username":"asha","password":"x","answer":{"token":"a.b","nonces":["1"]}}',
    json.dumps({"username": "asha", "password": "x", "answer": {"token": "a.b", "nonces": [0] * 65}}).encode(),
])
def test_malformed_request(visit, body):
    reply = visit().post("/api/login", content=body, headers={"content-type": "application/json"})
    assert reply.status_code in (400, 422) and reply.json() == {"error": "bad_request"}


def test_oversized_request(visit):
    big = b'{"username":"' + b"a" * MAX_BODY + b'"}'
    assert visit().post("/api/login", content=big).status_code == 413
    chunks = (b"a" * 1024 for _ in range(1000))  # no length given up front
    assert visit().post("/api/login", content=chunks).status_code == 413


def test_one_address_trying_many_accounts_gets_a_puzzle(visit):
    client = visit()
    codes = [login(client, f"user{i}").status_code for i in range(11)]
    assert codes == [401] * 10 + [428]


def test_guesses_sent_together_cannot_slip_past(visit):
    client = visit()
    with ThreadPoolExecutor(20) as pool:
        codes = list(pool.map(lambda i: login(client, password=f"guess{i}").status_code, range(20)))
    assert codes.count(401) == 3


def test_solving_puzzles_does_not_beat_the_rate_limit(visit, clock):
    client = visit()
    codes = []
    for _ in range(12):
        reply = login(client)
        if reply.status_code == 428:
            reply = login(client, answer=solve(reply.json()["challenge"]))
        codes.append(reply.status_code)
    assert codes == [401] * 10 + [429] * 2
    clock.now += 300
    assert login(client, password=RIGHT).status_code == 200


def test_junk_answers_block_the_sender_but_not_the_account(visit):
    attacker = visit("198.51.100.7")
    get_puzzle(attacker)
    codes = [login(attacker, answer={"token": "a.b", "nonces": [0]}).status_code for _ in range(60)]
    assert codes[-1] == 429
    assert login(visit("203.0.113.9"), password=RIGHT).status_code == 200


def test_unknown_account_gets_the_same_replies(visit):
    def replies(client, name):
        return [(r.status_code, r.json().get("reason", r.json()["error"])) for r in (login(client, name) for _ in range(5))]

    assert replies(visit("203.0.113.1"), "asha") == replies(visit("203.0.113.2"), "nobody")


def test_changing_capitals_does_not_dodge_the_limits(visit):
    client = visit()
    assert [login(client, name).status_code for name in ("asha", "ASHA", " Asha ", "aSHA")] == [401, 401, 401, 428]


def test_ipv6_block_counts_as_one_address():
    assert normal_address("2001:db8::1") == normal_address("2001:db8::ffff:2") != normal_address("2001:db8:0:1::1")
    assert normal_address("::ffff:203.0.113.5") == "203.0.113.5"


def test_limits_must_leave_room_for_the_puzzle():
    with pytest.raises(ValueError):
        Limits(puzzle_after_pair=10)
    with pytest.raises(ValueError):
        Limits(puzzle_after_address=50)


def test_junk_does_not_grow_memory(visit, app, clock):
    client = visit()
    get_puzzle(client)
    for _ in range(500):
        login(client, answer={"token": "a.b", "nonces": [0]})
    assert app.state.challenges.used_count == 0
    assert app.state.guard.tracked <= 3
    assert sum(len(times) for times in app.state.guard._failures.values()) <= 60
    clock.now += 400
    login(visit("203.0.113.8"), "meera", example_accounts()["meera"])
    assert app.state.guard.tracked == 0


def test_only_listed_files_are_served_with_safe_headers(visit):
    client = visit()
    for path in ("/accounts.example.json", "/app/main.py", "/..%2faccounts.example.json", "/docs", "/openapi.json"):
        assert client.get(path).status_code == 404
    reply = client.get("/lib.js")
    assert reply.status_code == 200 and "javascript" in reply.headers["content-type"]
    assert "frame-ancestors 'none'" in reply.headers["content-security-policy"]
