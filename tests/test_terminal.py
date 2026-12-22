"""Runs the real program in a pseudo terminal and checks what it leaves behind."""

import fcntl
import os
import pty
import signal
import struct
import subprocess
import sys
import termios
import threading
import time

import pytest

ALTERNATE_SCREEN_ON = b"\x1b[?1049h"
ALTERNATE_SCREEN_OFF = b"\x1b[?1049l"
CURSOR_ON = b"\x1b[?25h"


class Terminal:
    def __init__(self, *args, cwd):
        self.master, self.slave = pty.openpty()
        fcntl.ioctl(self.slave, termios.TIOCSWINSZ, struct.pack("HHHH", 35, 120, 0, 0))
        self.before = termios.tcgetattr(self.slave)
        self.output = b""
        self.process = subprocess.Popen(
            [sys.executable, "-m", "neuro.cli", "--seed", "1", *args],
            stdin=self.slave,
            stdout=self.slave,
            stderr=self.slave,
            cwd=cwd,
            env={**os.environ, "TERM": "xterm-256color"},
            start_new_session=True,
            preexec_fn=lambda: fcntl.ioctl(0, termios.TIOCSCTTY, 0),
        )
        self.reader = threading.Thread(target=self._read, daemon=True)
        self.reader.start()

    def _read(self):
        while True:
            try:
                self.output += os.read(self.master, 65536)
            except OSError:
                return

    def wait_until_running(self):
        deadline = time.monotonic() + 15
        while b"NEURO" not in self.output:
            assert self.process.poll() is None, self.output[-2000:]
            assert time.monotonic() < deadline, self.output[-2000:]
            time.sleep(0.05)
        time.sleep(0.3)

    def assert_clean_exit(self):
        assert self.process.wait(timeout=10) == 0, self.output[-2000:]
        time.sleep(0.1)
        assert termios.tcgetattr(self.slave) == self.before
        assert self.output.count(ALTERNATE_SCREEN_ON) == 1
        after = self.output[self.output.rindex(ALTERNATE_SCREEN_OFF) :]
        assert CURSOR_ON in self.output[self.output.rindex(ALTERNATE_SCREEN_ON) :]
        assert b"Traceback" not in after


@pytest.fixture
def start(tmp_path):
    terminals = []

    def _start(*args):
        terminals.append(Terminal(*args, cwd=tmp_path))
        return terminals[-1]

    yield _start
    for terminal in terminals:
        if terminal.process.poll() is None:
            terminal.process.kill()
            terminal.process.wait()


@pytest.mark.parametrize("number", [signal.SIGTERM, signal.SIGHUP, signal.SIGINT])
def test_signal(start, number):
    terminal = start("--duration", "0")
    terminal.wait_until_running()
    terminal.process.send_signal(number)
    terminal.assert_clean_exit()


def test_keyboard(start):
    terminal = start("--duration", "0")
    terminal.wait_until_running()
    os.write(terminal.master, b"\x03")
    time.sleep(0.5)
    assert terminal.process.poll() is None
    os.write(terminal.master, b"y")
    terminal.assert_clean_exit()


def test_timer(start):
    start("--duration", "1s").assert_clean_exit()


def test_closed_terminal_window(start):
    terminal = start("--duration", "0")
    terminal.wait_until_running()
    os.close(terminal.slave)
    os.close(terminal.master)
    assert terminal.process.wait(timeout=10) == 0


@pytest.mark.parametrize("way", ["timer", "signal", "keyboard", "closed window"])
def test_every_exit_finishes_the_recording(start, tmp_path, way):
    config = tmp_path / "camera.toml"
    config.write_text(f"[camera]\nautostart = true\nfolder = '{tmp_path}/videos'")
    terminal = start("--config", str(config), "--duration", "3s" if way == "timer" else "0")
    terminal.wait_until_running()
    match way:
        case "signal":
            terminal.process.send_signal(signal.SIGTERM)
        case "keyboard":
            os.write(terminal.master, b"\x03")
            time.sleep(0.5)
            os.write(terminal.master, b"y")
        case "closed window":
            os.close(terminal.slave)
            os.close(terminal.master)
    if way == "closed window":
        assert terminal.process.wait(timeout=10) == 0
    else:
        terminal.assert_clean_exit()
        assert b"neuro: camera: saved" in terminal.output
    (video,) = (tmp_path / "videos").iterdir()
    assert video.read_text() == "picture\nend\n"
