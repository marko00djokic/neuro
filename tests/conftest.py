from pathlib import Path

import pytest

from neuro.core import config


@pytest.fixture(autouse=True)
def no_user_config(monkeypatch, tmp_path):
    """Keep tests independent of the developer's own settings file."""
    monkeypatch.setattr(config, "USER_CONFIG", tmp_path / "no-user-config.toml")


@pytest.fixture(autouse=True)
def fake_ffmpeg(monkeypatch, tmp_path):
    """Never touch the developer's real camera or video folder."""
    folder = tmp_path / "bin"
    folder.mkdir()
    (folder / "ffmpeg").symlink_to(Path(__file__).with_name("fake_ffmpeg.sh"))
    monkeypatch.setenv("PATH", f"{folder}:/usr/bin:/bin")
    monkeypatch.setenv("FAKE_FFMPEG", "works")
    return folder / "ffmpeg"
