"""Utilities for talking to the NanoKVM serial interface in Python.

This module mirrors the behaviour of the browser and desktop clients which
rely on WebSerial / node-serialport.  It exposes a small class that handles
opening, reading from and writing to the device with a 500 ms timeout window.
"""
from __future__ import annotations

import time
from typing import Iterable, List, Optional, Sequence

try:
    import serial
    from serial import Serial
    from serial.tools import list_ports
except ImportError as exc:  # pragma: no cover - explicit error path
    raise ImportError(
        "pyserial is required to use the NanoKVM serial transport. "
        "Install it with `pip install pyserial`."
    ) from exc


class SerialTransport:
    """High level helper around :mod:`pyserial` for IDE traffic.

    The JavaScript implementation inside the repository uses a 500 ms timeout
    and a configurable post-read sleep.  This class mirrors that behaviour so
    that host tooling written in Python can re-use the exact transport logic.
    """

    TIMEOUT_S = 0.5  # 500 ms

    def __init__(self) -> None:
        self._serial: Optional[Serial] = None
        self._timeout: float = self.TIMEOUT_S

    @property
    def is_open(self) -> bool:
        """Return ``True`` when the underlying serial connection is active."""

        return bool(self._serial and self._serial.is_open)

    def open(self, port: str, baudrate: int = 57_600, timeout: float | None = None) -> None:
        """Open a serial connection to *port*.

        Parameters
        ----------
        port:
            The name of the serial device, e.g. ``"/dev/ttyACM0"`` or ``"COM4"``.
        baudrate:
            Target baud rate.  The firmware defaults to ``57600``.
        timeout:
            Optional timeout in seconds.  When omitted the default of 500 ms is
            used.  ``pyserial`` is configured for non-blocking reads and the
            timeout is enforced in user-space to mimic the TypeScript code.
        """

        if timeout is None:
            timeout = self.TIMEOUT_S

        if self.is_open:
            self.close()

        # ``timeout=0`` creates a non-blocking port; we handle the deadline
        # ourselves so that behaviour matches the JS implementation.
        self._serial = serial.Serial(
            port=port,
            baudrate=baudrate,
            timeout=0,
            write_timeout=timeout,
        )
        self._timeout = timeout

    def write(self, data: Sequence[int] | bytes | bytearray | Iterable[int]) -> None:
        """Write *data* to the serial line.

        The JavaScript client passes integer lists, so we accept any iterable of
        ints in addition to byte-like objects.
        """

        if not self.is_open:
            raise RuntimeError("Serial port not initialised. Call 'open' first.")

        if isinstance(data, (bytes, bytearray)):
            payload = bytes(data)
        else:
            payload = bytes(byte & 0xFF for byte in data)

        assert self._serial is not None  # for type checkers
        self._serial.write(payload)
        self._serial.flush()

    def read(self, min_size: int, sleep_ms: int = 0) -> List[int]:
        """Read at least ``min_size`` bytes.

        The method mirrors :ts:func:`SerialPort.read` and returns a list of
        integers.  When the timeout window expires before enough data is
        collected an empty list is returned.
        """

        if not self.is_open:
            raise RuntimeError("Serial port not initialised. Call 'open' first.")
        if min_size <= 0:
            return []

        assert self._serial is not None
        deadline = time.monotonic() + self._timeout
        buffer = bytearray()

        while len(buffer) < min_size:
            chunk = self._serial.read(min_size - len(buffer))
            if chunk:
                buffer.extend(chunk)
                # Reset the deadline whenever progress is made.
                deadline = time.monotonic() + self._timeout
            else:
                if time.monotonic() >= deadline:
                    return []
                time.sleep(0.01)

        if sleep_ms > 0:
            time.sleep(sleep_ms / 1000)

        return list(buffer)

    def close(self) -> None:
        """Close the serial connection."""

        if self._serial:
            try:
                self._serial.close()
            finally:
                self._serial = None

    @staticmethod
    def available_ports() -> List[str]:
        """Return a list of available serial device identifiers."""

        return [port.device for port in list_ports.comports()]

    # Context manager helpers -------------------------------------------------
    def __enter__(self) -> "SerialTransport":
        if not self.is_open:
            raise RuntimeError("Serial port not initialised. Call 'open' first.")
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()


__all__ = ["SerialTransport"]
