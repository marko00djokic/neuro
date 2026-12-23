import re
from typing import get_args

import pytest
from textual.color import Color

from neuro.core.config import AppConfig, Config, ConfigError, load_config
from neuro.ui.app import NeuroApp
from neuro.ui.stop_dialog import StopDialog
from neuro.ui.theme import PALETTES

NAMES = list(PALETTES)


def luminance(color):
    channels = [
        value / 12.92 if value <= 0.04045 else ((value + 0.055) / 1.055) ** 2.4
        for value in Color.parse(color).normalized
    ]
    return sum(w * c for w, c in zip((0.2126, 0.7152, 0.0722), channels, strict=True))


def contrast(one, other):
    """WCAG ratio, from 1 to 21; 4.5 is the minimum for normal text."""
    low, high = sorted((luminance(one), luminance(other)))
    return (high + 0.05) / (low + 0.05)


def colors(palette):
    values = [value for key, value in vars(palette).items() if key not in ("name", "heat")]
    return {value.lower() for value in (*values, *palette.heat)}


def make_app(theme, segment="training"):
    app = {"seed": 1, "duration": "0", "chart_fps": 10, "theme": theme, "sequence": [segment]}
    return NeuroApp(Config.model_validate({"app": app}))


def test_config_and_ui_have_the_same_themes():
    assert list(get_args(AppConfig.model_fields["theme"].annotation)) == NAMES
    assert len(NAMES) >= 3


def test_unknown_theme_lists_the_valid_ones(tmp_path):
    path = tmp_path / "test.toml"
    path.write_text('[app]\ntheme = "pink"')
    with pytest.raises(ConfigError) as error:
        load_config(path)
    assert "app.theme" in str(error.value)
    assert all(name in str(error.value) for name in NAMES)


@pytest.mark.parametrize("name", NAMES)
def test_text_is_readable(name):
    palette = PALETTES[name]
    for background in (palette.background, palette.panel):
        for role in ("text", "dim", "primary", "secondary", "warning", "error"):
            assert contrast(getattr(palette, role), background) >= 4.5, role
        assert contrast(palette.muted, background) >= 3
    # The heatmap gets brighter all the way.
    light = [Color.parse(color).brightness for color in palette.heat]
    assert light == sorted(light)


@pytest.mark.parametrize("segment", ["model_load", "training", "inference"])
@pytest.mark.parametrize("name", NAMES)
async def test_screen_has_no_color_of_another_theme(name, segment):
    own = colors(PALETTES[name])
    foreign = set().union(*(colors(PALETTES[other]) for other in NAMES if other != name)) - own
    app = make_app(name, segment)
    async with app.run_test(size=(140, 40)) as pilot:
        await pilot.pause(1.2)
        assert app.theme == name
        shown = set(re.findall(r"#[0-9a-f]{6}", app.export_screenshot().lower()))
        app.push_screen(StopDialog())
        await pilot.pause(0.2)
        shown |= set(re.findall(r"#[0-9a-f]{6}", app.export_screenshot().lower()))
    assert not shown & foreign
    palette = PALETTES[name]
    assert {palette.primary, palette.text, palette.muted, palette.line} <= shown
