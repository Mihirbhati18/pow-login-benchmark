"""A small login server that asks suspicious logins to solve a puzzle first.

This is a test environment. Accounts are made up, and a successful login only says so.
"""

import json
import secrets
import threading
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Annotated

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from fastapi import FastAPI, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import FileResponse, JSONResponse
from starlette.exceptions import HTTPException
from pydantic import BaseModel, ConfigDict, Field

from .challenges import MAX_TOKEN, Answer, Challenges, Result
from .devices import LIFETIME, Devices
from .limits import Guard, Limits, Status, normal_account, normal_address
from .lottery import TICKET_LIFE, Lottery
from .puzzles import PUZZLES

SERVER = Path(__file__).resolve().parents[1]
STATIC = SERVER / "app" / "static"
SOLVERS = SERVER.parent / "benchmark" / "public"
MAX_BODY = 16 * 1024  # the largest real answer is about 5 KB

FILES = {
    "/": (STATIC / "index.html", "text/html"),
    "/login.js": (STATIC / "login.js", "text/javascript"),
    "/login.css": (STATIC / "login.css", "text/css"),
    "/lib.js": (SOLVERS / "lib.js", "text/javascript"),
    "/worker.js": (SOLVERS / "worker.js", "text/javascript"),
    "/sha256.wasm": (SOLVERS / "sha256.wasm", "application/wasm"),
    "/equihash.wasm": (SOLVERS / "equihash.wasm", "application/wasm"),
    "/equix.wasm": (SOLVERS / "equix.wasm", "application/wasm"),
}

HEADERS = {
    "content-security-policy": "default-src 'self'; img-src 'self' data:; script-src 'self' 'wasm-unsafe-eval'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'",
    "x-content-type-options": "nosniff",
    "referrer-policy": "no-referrer",
    "cache-control": "no-store",
}


def example_accounts() -> dict[str, str]:
    return json.loads((SERVER / "accounts.example.json").read_text(encoding="utf-8"))


@dataclass
class Settings:
    secret: bytes = field(default_factory=lambda: secrets.token_bytes(32))
    puzzle: str = "sha256-20"
    puzzle_lifetime: int = 120  # seconds
    limits: Limits = field(default_factory=Limits)
    remember_devices: bool = False
    accounts: dict[str, str] = field(default_factory=example_accounts)
    clock: Callable[[], float] = time.time


class AnswerIn(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    token: Annotated[str, Field(max_length=MAX_TOKEN)]
    nonces: Annotated[list[int], Field(max_length=64)]
    proofs: Annotated[list[Annotated[str, Field(max_length=128)]], Field(max_length=64)] = []


class LoginIn(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)
    username: Annotated[str, Field(min_length=1, max_length=64)]
    password: Annotated[str, Field(min_length=1, max_length=128)]
    answer: AnswerIn | None = None
    # Seeds of puzzles this login has already solved for the lottery.
    tickets: Annotated[list[Annotated[str, Field(max_length=64)]], Field(max_length=128)] = []


class Passwords:
    """Argon2id. An unknown name costs the same time as a known one."""

    def __init__(self, accounts: dict[str, str]):
        self._hasher = PasswordHasher(time_cost=2, memory_cost=19 * 1024, parallelism=1)
        self._hashes = {normal_account(name): self._hasher.hash(password) for name, password in accounts.items()}
        self._nobody = self._hasher.hash(secrets.token_hex(16))
        self._slots = threading.BoundedSemaphore(4)  # each check needs 19 MB

    def match(self, account: str, password: str) -> bool:
        with self._slots:
            try:
                self._hasher.verify(self._hashes.get(account, self._nobody), password)
            except VerifyMismatchError:
                return False
        return account in self._hashes


class SafeResponses:
    """Refuses large requests before reading them, and adds security headers."""

    def __init__(self, app):
        self._app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            return await self._app(scope, receive, send)

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                names = {name for name, _ in message["headers"]}
                message["headers"] += [(k.encode(), v.encode()) for k, v in HEADERS.items() if k.encode() not in names]
            await send(message)

        # Read up to the limit first, whatever length the client claims.
        body = b""
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return None
            body += message.get("body", b"")
            if len(body) > MAX_BODY:
                return await _error(413, "too_large")(scope, receive, send_with_headers)
            if not message.get("more_body"):
                break

        async def replay():
            nonlocal body
            if body is None:
                return await receive()
            message, body = {"type": "http.request", "body": body, "more_body": False}, None
            return message

        await self._app(scope, replay, send_with_headers)


def _error(status: int, code: str, headers: dict[str, str] | None = None, **extra) -> JSONResponse:
    return JSONResponse({"error": code, **extra}, status_code=status, headers=headers)


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings()
    if settings.puzzle not in PUZZLES:
        raise ValueError(f"Unknown puzzle {settings.puzzle!r}. Choose from: {', '.join(PUZZLES)}")
    guard = Guard(settings.limits, settings.clock)
    challenges = Challenges(settings.secret, settings.puzzle, settings.puzzle_lifetime, settings.clock)
    devices = Devices(settings.secret, settings.clock)
    draws = settings.limits.lottery_draws
    lottery = Lottery(settings.limits.window / draws, settings.clock) if draws else None
    passwords = Passwords(settings.accounts)

    app = FastAPI(title="Proof-of-work login", docs_url=None, redoc_url=None, openapi_url=None)
    app.add_middleware(SafeResponses)
    app.state.guard, app.state.challenges, app.state.devices = guard, challenges, devices
    app.state.lottery = lottery

    @app.exception_handler(RequestValidationError)
    def bad_request(_request, _error_details):
        return _error(422, "bad_request")  # the default reply repeats the input, password included

    @app.exception_handler(HTTPException)
    def other_error(_request, error: HTTPException):
        return _error(error.status_code, {404: "not_found", 405: "method_not_allowed"}.get(error.status_code, "bad_request"))

    def puzzle_needed(account: str, address: str, status: Status, reason: str) -> JSONResponse:
        in_lottery = status is Status.LOTTERY
        challenge = challenges.issue(account, address, TICKET_LIFE if in_lottery else None)
        return _error(428, "puzzle_needed", reason=reason, lottery=in_lottery, challenge=challenge)

    def refused(status: Status) -> JSONResponse:
        if status is Status.BUSY:
            return _error(503, "busy", {"retry-after": "60"})
        return _error(429, "too_many_attempts", {"retry-after": str(settings.limits.window)})

    @app.post("/api/login")
    def login(body: LoginIn, request: Request, response: Response):
        account = normal_account(body.username)
        # The direct connection. Behind a proxy this must become the proxy's trusted header.
        address = normal_address(request.client.host)

        cookie = devices.cookie_name(account)
        device = devices.read(request.cookies.get(cookie), account) if settings.remember_devices else None

        status = guard.status(account, address, device)
        if status is Status.BLOCKED:
            return refused(status)

        reason = "too_many_failures"
        solved = False
        drawn = status is Status.LOTTERY and lottery.claim(address, account, body.tickets)
        if status in (Status.PUZZLE, Status.LOTTERY) and body.answer and not drawn:
            answer = Answer(body.answer.token, body.answer.nonces, body.answer.proofs)
            result = challenges.redeem(answer, account, address)
            if result is Result.BUSY:
                return refused(Status.BUSY)
            if result is not Result.OK:
                if result is not Result.EXPIRED:  # a slow phone is not an attack
                    guard.bad_answer(address)
                return puzzle_needed(account, address, status, result.value)
            if status is Status.PUZZLE:
                solved = True
            elif ticket := challenges.ticket(answer):
                seed, expires = ticket
                lottery.add(address, account, seed, expires)
                drawn = lottery.claim(address, account, [seed])
                reason = "not_drawn"

        attempt = guard.begin(account, address, solved, device, drawn)
        if attempt.status in (Status.PUZZLE, Status.LOTTERY):
            return puzzle_needed(account, address, attempt.status, reason)
        if attempt.status is not Status.ALLOWED:
            return refused(attempt.status)
        if not passwords.match(account, body.password):
            return _error(401, "wrong_login")
        guard.succeeded(attempt)
        if settings.remember_devices:
            response.set_cookie(
                cookie, devices.issue(account, device), max_age=LIFETIME, path="/api/login",
                httponly=True, samesite="strict", secure=request.url.scheme == "https",
            )
        return {"ok": True}

    def serve(path: str):
        file, kind = FILES[path]

        def handler():
            if not file.exists():
                return _error(404, "not_built")
            return FileResponse(file, media_type=kind)

        app.get(path)(handler)

    for path in FILES:
        serve(path)
    return app
