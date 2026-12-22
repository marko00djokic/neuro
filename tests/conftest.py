import pytest

from neuro.core import config


@pytest.fixture(autouse=True)
def no_user_config(monkeypatch, tmp_path):
    """Keep tests independent of the developer's own settings file."""
    monkeypatch.setattr(config, "USER_CONFIG", tmp_path / "no-user-config.toml")
