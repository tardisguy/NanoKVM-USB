"""Capture keyboard events and forward them to the NanoKVM over serial.

The script is primarily intended for Windows where it can grab the keyboard
globally using the :mod:`keyboard` package.  All key presses are suppressed so
that they do not reach other applications until the stop key (``F19`` by
default) is pressed.
"""
from __future__ import annotations

import argparse
import json
import signal
import sys
import threading
import time
from typing import Iterable

from serial_transport import SerialTransport

try:  # pragma: no cover - import guard
    import keyboard
except ImportError as exc:  # pragma: no cover - explicit error path
    raise ImportError(
        "The 'keyboard' package is required for keyboard capture. "
        "Install it with `pip install keyboard`."
    ) from exc


STOP_KEY_DEFAULT = "f19"


def _encode_event(event: keyboard.KeyboardEvent) -> bytes:
    """Convert a :mod:`keyboard` event to a JSON payload."""

    if event.event_type not in {keyboard.KEY_DOWN, keyboard.KEY_UP}:
        return b""

    payload = {
        "type": "key_down" if event.event_type == keyboard.KEY_DOWN else "key_up",
        "scan_code": event.scan_code,
        "name": event.name or "",
        "time": event.time,
    }
    return (json.dumps(payload) + "\n").encode("utf-8")


def _list_ports() -> None:
    """Print the available serial devices."""

    for port in SerialTransport.available_ports():
        print(port)


def _parse_args(argv: Iterable[str]) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", nargs="?", help="Serial port to open (e.g. COM4)")
    parser.add_argument(
        "--baudrate",
        type=int,
        default=57_600,
        help="Serial baudrate. Defaults to 57600.",
    )
    parser.add_argument(
        "--stop-key",
        default=STOP_KEY_DEFAULT,
        help="Key that releases the capture (default: F19).",
    )
    parser.add_argument(
        "--list-ports",
        action="store_true",
        help="List available serial ports and exit.",
    )
    return parser.parse_args(list(argv))


def _ensure_windows() -> None:
    if sys.platform != "win32":
        raise SystemExit("Keyboard capture is currently only supported on Windows.")


def _install_signal_handlers(stop_event: threading.Event) -> None:
    def handler(signum, _frame) -> None:  # pragma: no cover - runtime handler
        stop_event.set()

    for sig in (signal.SIGINT, signal.SIGTERM):  # pragma: no branch - deterministic list
        try:
            signal.signal(sig, handler)
        except ValueError:  # pragma: no cover - unsupported platforms
            pass


def main(argv: Iterable[str] | None = None) -> int:
    args = _parse_args(argv or sys.argv[1:])

    if args.list_ports:
        _list_ports()
        return 0

    _ensure_windows()

    if not args.port:
        raise SystemExit("Please provide the serial port, e.g. `python keyboard_capture.py COM4`.")

    stop_event = threading.Event()
    _install_signal_handlers(stop_event)

    transport = SerialTransport()
    transport.open(args.port, baudrate=args.baudrate)

    def on_event(event: keyboard.KeyboardEvent) -> None:
        if event.name and event.name.lower() == args.stop_key.lower():
            stop_event.set()
            return

        payload = _encode_event(event)
        if payload:
            transport.write(payload)

    hook = keyboard.hook(on_event, suppress=True)

    print(
        "Keyboard captured. Press {key} to release control.".format(
            key=args.stop_key.upper()
        )
    )

    try:
        while not stop_event.is_set():
            time.sleep(0.05)
    finally:
        keyboard.unhook(hook)
        transport.close()

    return 0


if __name__ == "__main__":  # pragma: no cover - manual execution path
    raise SystemExit(main())
