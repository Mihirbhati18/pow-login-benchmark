"""Starts the server: python -m app --puzzle equihash-16"""

import argparse
import os

import uvicorn

from .limits import Limits
from .main import Settings, create_app
from .puzzles import EQUIX_WASM, PUZZLES


def main() -> None:
    parser = argparse.ArgumentParser(description="Login server for the proof-of-work study")
    parser.add_argument("--puzzle", choices=PUZZLES, default="sha256-20")
    parser.add_argument("--host", default="127.0.0.1", help="use 0.0.0.0 to reach it from a phone on the same Wi-Fi")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--remember-devices", action="store_true", help="let browsers that have logged in before skip the shared limits")
    parser.add_argument("--lottery", type=int, default=0, metavar="DRAWS", help="draw this many logins every 5 minutes for an address under attack, instead of blocking it")
    args = parser.parse_args()
    if args.lottery < 0:
        parser.error("--lottery must be 0 or more")
    if args.puzzle == "equix" and not EQUIX_WASM.exists():
        parser.error("Equi-X is not built. In the benchmark folder, run: npm run build:equix")
    settings = Settings(
        puzzle=args.puzzle,
        remember_devices=args.remember_devices,
        limits=Limits(lottery_draws=args.lottery),
    )
    if secret := os.environ.get("POW_SECRET"):
        settings.secret = secret.encode()
    uvicorn.run(create_app(settings), host=args.host, port=args.port, server_header=False)


if __name__ == "__main__":
    main()
