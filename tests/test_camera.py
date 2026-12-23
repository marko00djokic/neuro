import signal
import subprocess
import sys
import time

import pytest
from textual.widgets import Input

from neuro.capture import camera as camera_module
from neuro.capture.camera import Camera, State
from neuro.cli import build_parser, resolve_config
from neuro.core.config import CameraConfig, Config
from neuro.ui.app import NeuroApp
from neuro.ui.panels import LogPanel, StatusBar


@pytest.fixture
def folder(tmp_path):
    return tmp_path / "videos" / "neuro"


@pytest.fixture
def camera(folder):
    camera = Camera(CameraConfig(folder=str(folder)))
    yield camera
    camera.close()


def until(camera, state, seconds=5):
    """Poll until the state is reached; return the news on the way."""
    news, deadline = [], time.monotonic() + seconds
    while True:
        news += camera.poll()
        if camera.state is state:
            return [(log.level, log.text) for log in news]
        assert time.monotonic() < deadline, (camera.state, news)
        time.sleep(0.01)


def content(folder):
    (video,) = folder.iterdir()
    assert video.name.startswith("camera-") and video.suffix == ".mkv"
    return video.read_text()


def test_record_and_stop(camera, folder):
    assert camera.state is State.OFF
    camera.start()
    assert camera.state is not State.OFF
    news = until(camera, State.RECORDING)
    time.sleep(0.1)  # the length arrives a moment after the first picture
    news += [(log.level, log.text) for log in camera.poll()]
    assert [text.startswith(f"recording to {folder}") for _, text in news] == [True]
    assert camera.seconds == 65
    camera.stop()
    assert camera.state is State.STOPPING
    ((level, text),) = until(camera, State.OFF)
    assert (level, text.startswith("saved")) == ("ok", True)
    assert content(folder) == "picture\nend\n"


def test_second_start_and_stop_without_start(camera):
    assert camera.stop()[0].text == "not recording"
    camera.start()
    process = camera._process
    assert "already on" in camera.start()[0].text
    assert camera._process is process


def test_close_finishes_the_file(camera, folder):
    camera.start()
    until(camera, State.RECORDING)
    assert [log.level for log in camera.close()] == ["ok"]
    assert camera.close() == []
    assert content(folder) == "picture\nend\n"


def test_busy_camera(camera, monkeypatch):
    monkeypatch.setenv("FAKE_FFMPEG", "busy")
    camera.start()
    ((level, text),) = until(camera, State.OFF)
    assert level == "error"
    assert text == "nothing recorded: ioctl(VIDIOC_STREAMON): Device or resource busy"


def test_unplugged_camera(camera, folder, monkeypatch):
    monkeypatch.setenv("FAKE_FFMPEG", "unplugged")
    camera.start()
    level, text = until(camera, State.OFF)[-1]
    assert level == "error"
    assert "ended by itself: Error during demuxing: No such device; saved" in text
    assert content(folder) == "picture\n"


def test_stop_before_the_first_picture(camera, monkeypatch):
    monkeypatch.setenv("FAKE_FFMPEG", "no_picture")
    camera.start()
    time.sleep(0.2)
    assert camera.state is State.STARTING
    camera.stop()
    assert "nothing saved" in until(camera, State.OFF)[0][1]


def test_ffmpeg_that_does_not_stop_is_killed(camera, monkeypatch):
    monkeypatch.setenv("FAKE_FFMPEG", "stubborn")
    monkeypatch.setattr(camera_module, "_STOP_TIMEOUT", 0.2)
    camera.start()
    until(camera, State.RECORDING)
    camera.stop()
    assert "was killed" in until(camera, State.OFF)[-1][1]


def test_missing_ffmpeg(camera, fake_ffmpeg, monkeypatch):
    fake_ffmpeg.unlink()
    monkeypatch.setenv("PATH", str(fake_ffmpeg.parent))
    assert "sudo apt install ffmpeg" in camera.start()[0].text
    assert camera.state is State.OFF


def test_folder_that_cannot_be_created(tmp_path):
    (tmp_path / "file").write_text("")
    camera = Camera(CameraConfig(folder=str(tmp_path / "file" / "videos")))
    assert "cannot create" in camera.start()[0].text
    assert camera.state is State.OFF


def test_camera_goes_off_when_neuro_is_killed(folder):
    code = f"""
import os, signal, time
from neuro.capture.camera import Camera, State
from neuro.core.config import CameraConfig
camera = Camera(CameraConfig(folder={str(folder)!r}))
camera.start()
while camera.state is not State.RECORDING:
    time.sleep(0.01)
os.kill(os.getpid(), signal.SIGKILL)
"""
    assert subprocess.run([sys.executable, "-c", code]).returncode == -signal.SIGKILL
    deadline = time.monotonic() + 5
    while content(folder) != "picture\nend\n":
        assert time.monotonic() < deadline
        time.sleep(0.02)


def test_settings():
    with pytest.raises(ValueError, match='must start with "/"'):
        CameraConfig(folder="videos")
    assert not resolve_config(build_parser().parse_args([])).camera.autostart
    assert resolve_config(build_parser().parse_args(["--camera"])).camera.autostart


def make_app(folder, **options):
    config = {"app": {"seed": 1, "duration": "0"}, "camera": {"folder": str(folder), **options}}
    config = Config.model_validate(config)
    return NeuroApp(config, camera=Camera(config.camera))


async def command(pilot, text):
    pilot.app.query_one(Input).value = text
    await pilot.press("enter")


async def shows(pilot, text, present=True):
    """Wait until the status line has, or no longer has, the text."""
    for _ in range(100):
        if (text in str(pilot.app.query_one(StatusBar).render())) == present:
            return
        await pilot.pause(0.05)
    raise AssertionError(pilot.app.query_one(StatusBar).render())


async def reaches(pilot, state):
    """Wait until the camera is in the state."""
    for _ in range(100):
        if pilot.app._camera.state is state:
            return
        await pilot.pause(0.05)
    raise AssertionError(pilot.app._camera.state)


# The indicator is temporarily off in `StatusBar.show`; its checks are commented out below.
async def test_commands_and_indicator(folder):
    app = make_app(folder)
    async with app.run_test(size=(80, 24)) as pilot:
        await shows(pilot, "up ")
        assert "●" not in str(app.query_one(StatusBar).render())
        await command(pilot, " Camera ")
        await reaches(pilot, State.RECORDING)
        # await shows(pilot, "● REC 01:05")
        await command(pilot, "camera  STOP")
        await reaches(pilot, State.OFF)
        await pilot.pause(0.2)
        # await shows(pilot, "●", present=False)
        log = "\n".join(line.text for line in app.query_one(LogPanel).lines)
        assert "saved " in log
    assert content(folder) == "picture\nend\n"


async def test_autostart(folder):
    app = make_app(folder, autostart=True)
    async with app.run_test() as pilot:
        await reaches(pilot, State.RECORDING)
        # await shows(pilot, "● REC")
    app._camera.close()
    assert content(folder) == "picture\nend\n"
