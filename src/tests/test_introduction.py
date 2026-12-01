import json

import pytest

from src.gameplay import introduction
from src.ui import ui

PARTS = [
    {"text": "Welcome, {name}."},
    {"speaker": "Narrator", "text": "A long road " * 20},
    {"text": "Go."},
]


@pytest.fixture
def intro_file(tmp_path, monkeypatch):
    path = tmp_path / "introductions.json"
    path.write_text(json.dumps({"parts": PARTS}), encoding="utf-8")
    monkeypatch.setattr(introduction, "INTRODUCTIONS_FILE", path)


def play(name="Anna"):
    out, presses = [], []
    ui.run_introduction(name, lambda _: presses.append(1) or "", out.append)
    return out, presses


def test_real_introduction_file_is_valid():
    parts = introduction.load_introduction()
    assert parts
    assert all(isinstance(p["text"], str) and p["text"].strip() for p in parts)


def test_load_introduction_returns_parts(intro_file):
    assert introduction.load_introduction() == PARTS


def test_personalize_replaces_name_without_touching_original():
    part = {"text": "Hi {name}, {name}!"}
    assert introduction.personalize(part, "Bo")["text"] == "Hi Bo, Bo!"
    assert part["text"] == "Hi {name}, {name}!"


def test_each_part_waits_for_one_enter(intro_file):
    _, presses = play()
    assert len(presses) == len(PARTS)


def test_parts_are_shown_in_order_with_name_and_progress(intro_file):
    out, _ = play("Anna")
    text = "\n".join(out)
    assert "Welcome, Anna." in text and "{name}" not in text
    assert text.index("1/3") < text.index("Narrator") < text.index("3/3")


def test_each_part_clears_the_screen(intro_file):
    out, _ = play()
    assert sum(line in (ui.CLEAR, ui.FALLBACK_CLEAR) for line in out) == len(PARTS)


def test_long_text_is_wrapped_into_a_box_of_even_width(intro_file):
    box = ui.render_intro_part(PARTS[1], 2, 3)
    assert len({len(line) for line in box}) == 1
    assert len(box[0]) == ui.INTRO_TEXT_WIDTH + 6


def test_all_parts_use_the_same_box_width():
    widths = {len(ui.render_intro_part(p, 1, 1)[0]) for p in PARTS}
    assert len(widths) == 1
