import pytest
from textual.widgets import Button, Input

from neuro.core.config import Config
from neuro.ui.app import NeuroApp
from neuro.ui.panels import LogPanel, clock
from neuro.ui.stop_dialog import StopDialog


def make_app(**app):
    return NeuroApp(Config.model_validate({"app": {"seed": 1, "duration": "0", **app}}))


async def command(pilot, text):
    pilot.app.screen_stack[0].query_one(Input).value = text
    await pilot.press("enter")
    await pilot.pause()


def log_text(app):
    return "\n".join(line.text for line in app.screen_stack[0].query_one(LogPanel).lines)


def dialogs(app):
    return sum(isinstance(screen, StopDialog) for screen in app.screen_stack)


async def test_input_has_focus_on_start():
    async with make_app().run_test() as pilot:
        await pilot.press("h", "i")
        assert pilot.app.query_one(Input).value == "hi"


@pytest.mark.parametrize("way", ["stop", "  StOp ", "ctrl+c", "ctrl+q"])
async def test_every_way_out_asks_first(way):
    app = make_app()
    async with app.run_test() as pilot:
        await (pilot.press(way) if way.startswith("ctrl") else command(pilot, way))
        assert dialogs(app) == 1
        assert app.is_running
        await pilot.press("y")
        await pilot.pause()
    assert app.return_code == 0
    assert not app.is_running


@pytest.mark.parametrize("keys", [["n"], ["escape"], ["enter"]])
async def test_no_returns_to_the_simulation(keys):
    app = make_app()
    async with app.run_test() as pilot:
        await pilot.press("ctrl+c")
        assert isinstance(app.focused, Button) and app.focused.id == "no"
        await pilot.press(*keys)
        await pilot.pause()
        assert dialogs(app) == 0
        assert app.is_running
        assert app.focused is app.query_one(Input)


@pytest.mark.parametrize("keys", [["left", "enter"], ["tab", "enter"]])
async def test_yes_button_by_keyboard(keys):
    app = make_app()
    async with app.run_test() as pilot:
        await pilot.press("ctrl+q", *keys)
        await pilot.pause()
    assert app.return_code == 0


async def test_yes_button_by_mouse():
    app = make_app()
    async with app.run_test() as pilot:
        await pilot.press("ctrl+q")
        await pilot.click("#yes")
        await pilot.pause()
    assert app.return_code == 0


async def test_dialog_does_not_stack():
    app = make_app()
    async with app.run_test() as pilot:
        await pilot.press("ctrl+c", "ctrl+c", "ctrl+q")
        assert dialogs(app) == 1


@pytest.mark.parametrize("dialog_open", [False, True])
async def test_timer_exits_without_asking(dialog_open):
    app = make_app(duration="1s")
    async with app.run_test() as pilot:
        if dialog_open:
            await pilot.press("ctrl+c")
        assert dialogs(app) == dialog_open
        await pilot.pause(1.3)
        assert not app.is_running
    assert app.return_code == 0


async def test_simulation_runs_behind_the_dialog():
    app = make_app()
    async with app.run_test() as pilot:
        await pilot.press("ctrl+c")
        before = app._countdown.elapsed
        await pilot.pause(0.3)
        assert app._countdown.elapsed > before + 0.2


async def test_help_and_unknown_commands():
    app = make_app()
    async with app.run_test() as pilot:
        await command(pilot, "help")
        assert "stop" in log_text(app)
        await command(pilot, "[b]dance[/b]")
        assert "unknown command: [b]dance[/b]" in log_text(app)
        assert app.query_one(Input).value == ""


def test_clock():
    assert [clock(s) for s in (0, 65.9, 3725)] == ["00:00", "01:05", "1:02:05"]
