import contextlib
import os
import select
import sys

try:
    import termios
    import tty
except ImportError:  # Windows
    termios = tty = None

UP = "up"
DOWN = "down"
ENTER = "enter"
ESCAPE_TIMEOUT = 0.05


def arrows_supported():
    return termios is not None and sys.stdin.isatty() and sys.stdout.isatty()


@contextlib.contextmanager
def key_mode(fd=None):
    """Read single keypresses without echo; always restores the terminal."""
    fd = sys.stdin.fileno() if fd is None else fd
    saved = termios.tcgetattr(fd)
    try:
        tty.setcbreak(fd)
        termios.tcflush(fd, termios.TCIFLUSH)
        yield
    finally:
        termios.tcsetattr(fd, termios.TCSADRAIN, saved)


def flush_input(fd=None):
    """Drop keypresses still waiting in the terminal's input buffer."""
    if termios is None:
        return
    fd = sys.stdin.fileno() if fd is None else fd
    try:
        termios.tcflush(fd, termios.TCIFLUSH)
    except termios.error:
        pass


def _read_byte(fd, timeout=None):
    if timeout is not None and not select.select([fd], [], [], timeout)[0]:
        return None
    data = os.read(fd, 1)
    if not data:
        raise EOFError
    return data


def _read_escape(fd):
    first = _read_byte(fd, ESCAPE_TIMEOUT)
    if first not in (b"[", b"O"):
        return None
    while True:
        byte = _read_byte(fd, ESCAPE_TIMEOUT)
        if byte is None:
            return None
        if 0x40 <= byte[0] <= 0x7E:
            return {b"A": UP, b"B": DOWN}.get(byte)


def read_key(fd=None):
    """Return UP, DOWN, ENTER, a digit string, or None for any other key.

    Must be called inside `key_mode`.
    """
    fd = sys.stdin.fileno() if fd is None else fd
    byte = _read_byte(fd)
    if byte in (b"\r", b"\n"):
        return ENTER
    if byte == b"\x1b":
        return _read_escape(fd)
    if byte.isdigit():
        return byte.decode()
    return None
