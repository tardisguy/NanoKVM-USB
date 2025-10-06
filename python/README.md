# NanoKVM Python Helpers

This directory contains Python utilities that mirror the behaviour of the
browser and desktop clients.  The initial module implements the serial
transport used by the IDE so that host-side tooling can communicate with the
NanoKVM firmware in the same way as the TypeScript applications.

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Serial transport usage

```python
from serial_transport import SerialTransport

transport = SerialTransport()
transport.open("/dev/ttyACM0")
transport.write([0x01, 0x02, 0x03])
response = transport.read(14)
transport.close()
```

The helper also exposes :py:meth:`SerialTransport.available_ports` for listing
reachable serial devices.

## Keyboard capture utility

The :mod:`keyboard_capture` script is designed for Windows testing where you
want to forward local keyboard events to the NanoKVM over the serial link.  It
grabs the keyboard globally using the ``keyboard`` package and prevents input
from reaching other applications until you press the configured stop key
(``F19`` by default).

```bash
python keyboard_capture.py --list-ports  # optional helper
python keyboard_capture.py COM4          # replace with the actual port name
```

When running, all key events are sent as JSON structures over the serial port.
Press ``F19`` (or the key provided via ``--stop-key``) to release the keyboard
and terminate the script.

## Suggested next steps

If you are just getting started with the tooling, the following workflow helps
validate the pieces end-to-end:

1. **Verify serial connectivity.** Use ``python -m serial.tools.list_ports`` or
   the ``--list-ports`` flag in :mod:`keyboard_capture` to confirm that your
   NanoKVM exposes a port and that you can open it via
   :class:`SerialTransport`.
2. **Dry-run the keyboard capture.** Launch the capture script without the
   NanoKVM connected to observe the JSON events that are emitted.  This lets
   you confirm that your chosen stop key (``F19`` by default) reliably releases
   the keyboard on your Windows host.
3. **Connect a second test machine.** With the NanoKVM inline, start the
   capture script and verify that key presses are forwarded across the serial
   link.  Keep the second computer ready to ensure you still have control while
   testing the capture behaviour.
4. **Iterate on higher-level features.** Once the transport layer feels solid,
   you can begin scripting end-to-end IDE commands—parsing the JSON payloads on
   the firmware side or building a richer Python client that understands the
   NanoKVM protocol.

These steps give you confidence that the serial transport and keyboard capture
are functioning correctly before you expand the Python tooling further.

## Sharing your changes

When you are happy with local modifications to the Python helpers, commit and
push them so that they appear in your GitHub fork:

1. **Check the repository status.** ``git status`` shows new or modified
   files.
2. **Stage files for commit.** Use ``git add <path>`` for the updates you want
   to include.
3. **Create a commit.** ``git commit -m "Describe your change"`` records the
   snapshot.
4. **Publish to GitHub.** ``git push`` uploads the commit to your fork so that
   the ``python`` directory becomes visible online.

After pushing, refresh GitHub and the new folder will show up in the branch you
pushed to.
