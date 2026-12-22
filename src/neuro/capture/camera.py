"""Records the camera to a file with FFmpeg, as a separate process.

Nothing here waits for FFmpeg except `close`, which is meant for after the UI has ended.
"""

import ctypes
import signal
import subprocess
import threading
from datetime import datetime
from enum import Enum
from pathlib import Path
from time import monotonic

from neuro.core.config import CameraConfig
from neuro.core.events import Log

# How long FFmpeg gets to finish the file before it is killed.
_STOP_TIMEOUT = 10.0

_PR_SET_PDEATHSIG = 1
_libc = ctypes.CDLL(None)


def _stop_with_parent() -> None:
    """Runs in the child: if neuro is killed, the camera must not stay on."""
    _libc.prctl(_PR_SET_PDEATHSIG, signal.SIGINT)


class State(Enum):
    OFF = "off"
    STARTING = "starting"  # FFmpeg runs, but no picture has been recorded yet
    RECORDING = "recording"
    STOPPING = "stopping"


class Camera:
    """One recording at a time. Call `poll` regularly to learn what happened."""

    def __init__(self, cfg: CameraConfig) -> None:
        self._cfg = cfg
        self._process: subprocess.Popen[str] | None = None
        self._readers: list[threading.Thread] = []
        self._path = Path()
        self._kill_at = 0.0
        self._announced = False
        # Written by the reader threads.
        self._seconds = 0.0
        self._has_picture = False
        self._errors: list[str] = []

    @property
    def state(self) -> State:
        if self._process is None:
            return State.OFF
        if self._kill_at:
            return State.STOPPING
        return State.RECORDING if self._has_picture else State.STARTING

    @property
    def seconds(self) -> float:
        """Length of the recording so far."""
        return self._seconds

    def start(self) -> list[Log]:
        if self._process is not None:
            return [_log("warn", f"already on, {self.state.value}")]
        folder = Path(self._cfg.folder).expanduser()
        self._path = folder / f"camera-{datetime.now():%Y-%m-%d_%H-%M-%S}.mkv"
        self._kill_at = self._seconds = 0.0
        self._announced = self._has_picture = False
        self._errors = []
        try:
            folder.mkdir(parents=True, exist_ok=True)
        except OSError as error:
            return [_log("error", f"cannot create {folder}: {error.strerror}")]
        try:
            self._process = subprocess.Popen(
                self._command(),
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                encoding="utf-8",
                errors="replace",
                # Ctrl+C or a closed terminal reaches neuro only, which then stops FFmpeg.
                start_new_session=True,
                preexec_fn=_stop_with_parent,
            )
        except FileNotFoundError:
            return [_log("error", "FFmpeg is not installed; run: sudo apt install ffmpeg")]
        except OSError as error:
            return [_log("error", f"cannot run FFmpeg: {error.strerror}")]
        self._readers = [
            threading.Thread(target=target, args=(self._process,), daemon=True)
            for target in (self._read_progress, self._read_errors)
        ]
        for reader in self._readers:
            reader.start()
        return [_log("info", f"opening {self._cfg.device}")]

    def stop(self) -> list[Log]:
        if self._process is None:
            return [_log("warn", "not recording")]
        if not self._kill_at:
            self._kill_at = monotonic() + _STOP_TIMEOUT
            self._process.send_signal(signal.SIGINT)
        return []

    def poll(self) -> list[Log]:
        """Return news since the last call. Never blocks."""
        if self._process is None:
            return []
        news = []
        if self._has_picture and not self._announced:
            self._announced = True
            news.append(_log("ok", f"recording to {self._path}"))
        if self._process.poll() is not None:
            news.append(self._finish())
        elif self._kill_at and monotonic() > self._kill_at:
            self._process.kill()
        return news

    def close(self) -> list[Log]:
        """Stop and wait until the file is finished."""
        if self._process is None:
            return []
        self.stop()
        try:
            self._process.wait(_STOP_TIMEOUT)
        except subprocess.TimeoutExpired:
            self._process.kill()
            self._process.wait()
        return [self._finish()]

    def _finish(self) -> Log:
        process, self._process = self._process, None
        for reader in self._readers:
            reader.join(1)
        for pipe in (process.stdout, process.stderr):
            pipe.close()
        reason = f": {self._errors[0]}" if self._errors else ""
        if not self._path.is_file() or not self._path.stat().st_size:
            if self._kill_at and not reason:
                return _log("warn", "stopped before the first picture, nothing saved")
            return _log("error", f"nothing recorded{reason}")
        if not self._kill_at:
            return _log("error", f"recording ended by itself{reason}; saved {self._path}")
        if process.returncode == -signal.SIGKILL:
            return _log("warn", f"FFmpeg did not stop and was killed; check {self._path}")
        return _log("ok", f"saved {self._path}")

    def _command(self) -> list[str]:
        cfg = self._cfg
        return [
            *("ffmpeg", "-hide_banner", "-nostdin", "-loglevel", "error"),
            *("-progress", "pipe:1"),
            *("-f", "v4l2", "-input_format", cfg.input_format),
            *("-video_size", f"{cfg.width}x{cfg.height}", "-framerate", str(cfg.fps)),
            *("-i", cfg.device),
            *("-c:v", "libx264", "-preset", cfg.preset, "-crf", str(cfg.crf)),
            *("-pix_fmt", "yuv420p", "-n", str(self._path)),
        ]

    def _read_progress(self, process: subprocess.Popen[str]) -> None:
        for line in process.stdout:
            key, _, value = line.strip().partition("=")
            if key == "frame" and value.isdecimal() and int(value) > 0:
                self._has_picture = True
            elif key == "out_time_us" and value.isdecimal():
                self._seconds = int(value) / 1e6

    def _read_errors(self, process: subprocess.Popen[str]) -> None:
        # Keep reading, or FFmpeg blocks on a full pipe; keep only the first line, the cause.
        for line in process.stderr:
            text = line.rpartition("] ")[2].strip()
            if text and not self._errors:
                self._errors.append(text)


def _log(level: str, text: str) -> Log:
    return Log("camera", level, text)
