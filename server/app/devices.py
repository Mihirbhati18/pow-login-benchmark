"""Signed tokens that let a browser prove it has logged in to an account before."""

import hashlib
import hmac
import json
import secrets
from collections.abc import Callable

LIFETIME = 30 * 24 * 3600  # seconds
MAX_TOKEN = 128


class Devices:
    """Nothing is stored here. The browser keeps the token, and the signature proves we made it."""

    def __init__(self, secret: bytes, clock: Callable[[], float]):
        self._secret = secret
        self._clock = clock

    def cookie_name(self, account: str) -> str:
        """One cookie per account, so people sharing a computer do not push each other out.
        The account name is hidden, because cookies can be read by others using the computer."""
        return "device_" + self._sign("cookie", account)[:16]

    def issue(self, account: str, device: str | None = None) -> str:
        device = device or secrets.token_hex(16)
        expires = str(int(self._clock()) + LIFETIME)
        return f"{device}.{expires}.{self._sign('device', account, device, expires)}"

    def read(self, token: str | None, account: str) -> str | None:
        """The device's ID, or None if the token is not a good one for this account."""
        if not token or len(token) > MAX_TOKEN or token.count(".") != 2:
            return None
        device, expires, signature = token.split(".")
        if not hmac.compare_digest(signature.encode(), self._sign("device", account, device, expires).encode()):
            return None
        return device if self._clock() < int(expires) else None  # signed by us, so safe to read

    def _sign(self, *parts: str) -> str:
        # The first part says what the signature is for, so it cannot be used for anything else.
        return hmac.new(self._secret, json.dumps(parts).encode(), hashlib.sha256).hexdigest()
