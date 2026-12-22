# Analysis

Checked on the user's machine on 2026-12-22.

## Environment
- Zorin OS 18.1, X11, GNOME, truecolor terminal, Ryzen 7 4700U, 8 GB RAM
- Python 3.12.3, uv, git and gh are installed; gh is logged in and git identity is set
- `~/.local/bin` is in PATH, and no other `neuro` command exists
- `https://github.com/marko00djokic/neuro.git` is reachable and empty
- The local clone is `/home/kameleon/Documents/Github/neuro`

## Tested versions
These install together and ran in a prototype: textual 8.2.8, textual-plotext 1.0.1, plotext 5.3.2, pydantic 2.14.4, pytest 9.2.0, pytest-asyncio 1.5.0, ruff 0.17.8.

## Confirmed in the prototype
- Textual binds Ctrl+Q to an immediate quit. Override both keys on the App: `Binding("ctrl+c", ..., priority=True)` and `Binding("ctrl+q", ..., priority=True)`. This works even while an `Input` has focus.
- Those bindings stay active while the dialog is open. Check for an open dialog first, or a second one stacks on top.
- `ModalScreen[bool]` with `dismiss(True)` and a callback calling `exit(return_code=0)` works.
- `App.run_test()` with `pilot.press(...)` covers these flows without a real terminal.

## Expected pitfalls, not tested
- The command palette may offer another way to quit. Set `ENABLE_COMMAND_PALETTE = False`.
- `RichLog` grows without a limit unless `max_lines` is set. Use 1000.
- Chart history needs a limit too: `deque(maxlen=...)`.
- Log text containing `[` can be parsed as markup. Build `rich.text.Text` objects instead.
- Signals need `loop.add_signal_handler` that calls `app.exit()`, so the terminal is restored.
