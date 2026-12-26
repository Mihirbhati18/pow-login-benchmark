import hashlib
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app.challenges import _decode
from app.main import Settings, create_app
from app.puzzles import EQUIX_WASM, PUZZLES, Puzzle

SOLVED = json.loads((Path(__file__).parent / "answers.json").read_text())
needs_equix = pytest.mark.skipif(not EQUIX_WASM.exists(), reason="run npm run build:equix first")


class Clock:
    def __init__(self):
        self.now = 1_800_000_000.0

    def __call__(self):
        return self.now


@pytest.fixture
def clock():
    return Clock()


@pytest.fixture(autouse=True)
def easy_puzzle(monkeypatch):
    """A SHA-256 puzzle that Python can solve quickly."""
    monkeypatch.setitem(PUZZLES, "easy", Puzzle("sha256", parts=3, hashes=600))


@pytest.fixture
def app(clock):
    return create_app(Settings(puzzle="easy", clock=clock))


@pytest.fixture
def visit(app):
    """visit("1.2.3.4") is a browser at that address."""
    return lambda address="203.0.113.5": TestClient(app, client=(address, 50000))


def solve(challenge):
    seed, nonces = bytes.fromhex(challenge["seed"]), []
    for part in range(challenge["parts"]):
        nonce = 0
        while int.from_bytes(hashlib.sha256(seed + part.to_bytes(4, "big") + nonce.to_bytes(4, "big")).digest()[:4], "big") >= challenge["target"]:
            nonce += 1
        nonces.append(nonce)
    return {"token": challenge["token"], "nonces": nonces}


def login(client, username="asha", password="wrong", answer=None):
    body = {"username": username, "password": password}
    return client.post("/api/login", json=body | ({"answer": answer} if answer else {}))


def get_puzzle(client, username="asha"):
    """Fails until a puzzle is asked for."""
    for _ in range(4):
        reply = login(client, username)
        if reply.status_code == 428:
            return reply.json()["challenge"]
    raise AssertionError("no puzzle was asked for")


def payload_of(token):
    return json.loads(_decode(token.split(".")[0]))
