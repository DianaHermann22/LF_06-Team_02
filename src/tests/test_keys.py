import os

import pytest

from src.ui import keys

termios = pytest.importorskip("termios")


@pytest.fixture
def pty_fds():
    master, slave = os.openpty()
    yield master, slave
    os.close(master)
    os.close(slave)


@pytest.mark.parametrize(
    "raw, expected",
    [
        (b"\x1b[A", keys.UP),
        (b"\x1b[B", keys.DOWN),
        (b"\x1bOA", keys.UP),
        (b"\x1bOB", keys.DOWN),
        (b"\x1b[1;5A", keys.UP),
        (b"\x1b[C", None),
        (b"\x1b", None),
        (b"\r", keys.ENTER),
        (b"\n", keys.ENTER),
        (b"3", "3"),
        (b"x", None),
    ],
)
def test_read_key_parses_keypresses(pty_fds, raw, expected):
    master, slave = pty_fds
    with keys.key_mode(slave):
        os.write(master, raw)
        assert keys.read_key(slave) == expected


def test_key_mode_restores_terminal_settings(pty_fds):
    _, slave = pty_fds
    before = termios.tcgetattr(slave)
    with keys.key_mode(slave):
        assert termios.tcgetattr(slave) != before
    assert termios.tcgetattr(slave) == before


def test_key_mode_restores_terminal_after_error(pty_fds):
    _, slave = pty_fds
    before = termios.tcgetattr(slave)
    with pytest.raises(RuntimeError):
        with keys.key_mode(slave):
            raise RuntimeError
    assert termios.tcgetattr(slave) == before


def test_flush_input_discards_pending_bytes(pty_fds):
    master, slave = pty_fds
    with keys.key_mode(slave):
        os.write(master, b"abc")
        keys.flush_input(slave)
        os.write(master, b"7")
        assert keys.read_key(slave) == "7"
