import random

import pytest
from helpers import fractions, logs, make, play, values

from neuro.core.config import InferenceConfig
from neuro.core.events import Grid, Token
from neuro.segments import prose
from neuro.segments.inference import Inference


def run(seconds=60, seed=1, **options):
    cfg = InferenceConfig(duration=f"{seconds}s", **options)
    return play(make(Inference, cfg, seed), seconds * cfg.speed)


def output(events):
    return "".join(event.text for event in events if isinstance(event, Token))


def grids(events):
    return [event for event in events if isinstance(event, Grid)]


def test_deterministic():
    assert run() == run()
    assert run() != run(seed=2)


def test_stream_is_prompts_and_answers():
    paragraphs = output(run()).strip().split("\n")
    assert len(paragraphs) >= 10
    for asked, answered in zip(paragraphs[::2], paragraphs[1::2], strict=False):
        assert asked.startswith("> ")
        assert not answered.startswith("> ")


def test_tokens_rebuild_the_text():
    for seed in range(300):
        rng = random.Random(seed)
        text = f"{prose.prompt(rng)} {prose.answer(rng)}"
        assert "".join(prose.tokens(text)) == text
        assert "{" not in text


def test_answers_do_not_repeat():
    rng = random.Random(1)
    assert len({prose.answer(rng) for _ in range(200)}) == 200


def test_ranges():
    events = run(300)
    assert fractions(events)[-1] == 1.0
    assert all(0 <= rate < 60 for rate in values(events, "infer.rate"))
    assert all(10 < latency < 100 for latency in values(events, "infer.latency"))
    total = values(events, "infer.tokens")
    assert total == sorted(total)
    assert all(0 <= cell <= 1 for grid in grids(events) for row in grid.rows for cell in row)


def test_attention_is_causal_and_changes():
    found = grids(run())
    rows = found[-1].rows
    assert (len(rows), len(rows[0])) == (24, 48)
    assert rows[-1][-1] > 0
    assert set(rows[0][-23:]) == {0.0}
    assert len({grid.rows for grid in found}) > len(found) / 2


def test_options():
    slow, fast = (values(run(tokens_per_second=n), "infer.tokens")[-1] for n in (5.0, 80.0))
    assert fast > 4 * slow
    assert max(values(run(context=200), "infer.context")) < 200 * 3 / 4 + 400
    few, many = (len(logs(run(lines_per_second=rate))) for rate in (0.5, 10.0))
    assert many > few + 200


@pytest.mark.parametrize("seconds", [1, 5])
def test_short_segment(seconds):
    assert fractions(run(seconds))[-1] == 1.0
