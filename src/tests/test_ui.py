import pytest

from src.gameplay import dialogue_manager
from src.gameplay.npc import NPC, create_team
from src.gameplay.player import Player
from src.ui import keys, ui
from test_dialogue_manager import TEST_DIALOGUES
import json


@pytest.fixture(autouse=True)
def dialogue_file(tmp_path, monkeypatch):
    path = tmp_path / "dialogues.json"
    path.write_text(json.dumps(TEST_DIALOGUES), encoding="utf-8")
    monkeypatch.setattr(dialogue_manager, "DIALOGUES_FILE", path)


def test_render_bar_scales_and_clamps():
    assert ui.render_bar(5, 10, 10) == "■■■■■□□□□□"
    assert ui.render_bar(-3, 10, 4) == "□□□□"
    assert ui.render_bar(99, 10, 4) == "■■■■"


def test_render_box_lines_have_equal_width():
    box = ui.render_box(["short", "a much longer line " * 4])
    assert len({len(line) for line in box}) == 1


def test_render_status_shows_player_values():
    text = "\n".join(ui.render_status(Player("Max", 25, 3, 120)))
    assert "Max" in text
    assert "HP" in text and "25/30" in text
    assert "Lvl 3" in text and "EXP" in text and "120/300" in text


def test_show_menu_returns_chosen_text():
    out = []
    assert ui.show_menu("Menu", ["Fight", "Run"], lambda _: "2", out.append) == "Run"
    assert any("1. Fight" in line for line in out)


def test_run_dialogue_follows_choice_with_status():
    out = []
    answers = iter(["2", ""])
    ui.run_dialogue(
        "max", "first_meeting", Player("Max", 10, 1, 0),
        lambda _: next(answers), out.append,
    )
    assert any("Too bad." in line for line in out)
    assert any("HP" in line for line in out)
    assert out[-1] == "[Press Enter to continue]"
    assert next(answers, None) is None


def test_create_team_has_four_members_with_roles():
    team = create_team()
    assert [(n.name, n.role) for n in team] == [
        ("Max", "Mage"),
        ("Luca", "Cleric"),
        ("Diana", "Warrior"),
        ("Furkan", "Thief"),
    ]


def test_render_team_shows_every_member_in_equal_width_box():
    box = ui.render_team([NPC("Max", "Mage", 80, 20), *create_team()[1:]])
    text = "\n".join(box)
    for label in ["Max (Mage)", "Luca (Cleric)", "Diana (Warrior)", "Furkan (Thief)"]:
        assert label in text
    assert len({len(line) for line in box}) == 1


def test_run_dialogue_clears_screen_before_each_node(monkeypatch):
    monkeypatch.setattr(ui, "supports_ansi", lambda: True)
    out = []
    answers = iter(["1", ""])
    ui.run_dialogue("max", "first_meeting", None, lambda _: next(answers), out.append)
    assert out.count(ui.CLEAR) == 2
    assert out[0] == ui.CLEAR


def test_clear_screen_falls_back_to_blank_lines_without_a_terminal(monkeypatch):
    monkeypatch.setattr(ui, "supports_ansi", lambda: False)
    out = []
    ui.clear_screen(out.append)
    assert out == [ui.FALLBACK_CLEAR]


def test_stack_shares_one_border_between_boxes():
    top, bottom = ui.render_box(["a"]), ui.render_box(["b"])
    stacked = ui.stack(top, bottom)
    assert len(stacked) == len(top) + len(bottom) - 1
    assert stacked.count(top[0]) == 3


def test_show_menu_draws_above_box_without_double_border():
    out = []
    ui.show_menu("Menu", ["Fight"], lambda _: "1", out.append, above=ui.render_box(["Hero"]))
    border = ui.render_box([""])[0]
    assert all(not (a == border and b == border) for a, b in zip(out, out[1:]))


def key_source(*pressed):
    presses = iter(pressed)
    return lambda: next(presses)


def test_show_menu_arrow_keys_select_option():
    out = []
    key_fn = key_source(keys.DOWN, keys.DOWN, keys.ENTER)
    result = ui.show_menu("Menu", ["A", "B", "C"], output_fn=out.append, key_fn=key_fn)
    assert result == "C"
    assert ui.HINT in out


def test_show_menu_arrow_keys_wrap_around():
    up = ui.show_menu("M", ["A", "B", "C"], output_fn=lambda _: None,
                      key_fn=key_source(keys.UP, keys.ENTER))
    down = ui.show_menu("M", ["A", "B"], output_fn=lambda _: None,
                        key_fn=key_source(keys.DOWN, keys.DOWN, keys.ENTER))
    assert (up, down) == ("C", "A")


def test_show_menu_enter_alone_selects_first_option():
    assert ui.show_menu("M", ["A", "B"], output_fn=lambda _: None,
                        key_fn=key_source(keys.ENTER)) == "A"


def test_show_menu_ignores_unknown_keys_and_digits():
    result = ui.show_menu("M", ["A", "B", "C"], output_fn=lambda _: None,
                          key_fn=key_source(None, "x", "2", "0", keys.DOWN, keys.ENTER))
    assert result == "B"


def test_show_menu_highlights_only_selected_option():
    out = []
    ui.show_menu("M", ["A", "B"], output_fn=out.append,
                 key_fn=key_source(keys.DOWN, keys.ENTER))
    frames = "\n".join(out)
    assert f"██ {ui.REVERSE}A" in frames
    assert f"██ {ui.REVERSE}B" in frames
    last = [line for line in out if ui.REVERSE in line][-1]
    assert last.startswith(f"██ {ui.REVERSE}B")


def test_arrow_mode_shows_no_numbers_but_typed_mode_does():
    out, typed = [], []
    ui.show_menu("M", ["A"], output_fn=out.append, key_fn=key_source(keys.ENTER))
    ui.show_menu("M", ["A"], lambda _: "1", typed.append)
    assert not any("1. A" in line for line in out)
    assert any("1. A" in line for line in typed)


def test_highlight_keeps_box_frame_and_width():
    box = ui.render_node({"speaker": "S", "text": "t", "choices": [{"text": "A"}]}, 0)
    plain = ui.render_node({"speaker": "S", "text": "t", "choices": [{"text": "A"}]})
    line = [l for l in box if ui.REVERSE in l][0]
    stripped = line.replace(ui.REVERSE, "").replace(ui.RESET, "")
    assert stripped.startswith("██ A") and stripped.endswith(" ██")
    assert len(stripped) == len(box[0])


def test_run_dialogue_with_arrow_keys():
    out = []
    ui.run_dialogue(
        "max", "first_meeting", Player("Max", 10, 1, 0),
        lambda _: "", out.append, key_fn=key_source(keys.DOWN, keys.ENTER),
    )
    assert any("Too bad." in line for line in out)


def test_typed_numbers_still_work_without_key_source():
    answers = iter(["x", "2"])
    assert ui.show_menu("M", ["A", "B"], lambda _: next(answers),
                        lambda _: None) == "B"


def test_stack_widens_narrower_box_to_match():
    narrow, wide = ui.render_box(["a"]), ui.render_box(["b" * 60])
    stacked = ui.stack(narrow, wide)
    assert len({len(line) for line in stacked}) == 1
    assert stacked[1].startswith("██ a") and stacked[1].endswith(" ██")
    assert stacked.count(stacked[0]) == 3


def test_exp_bar_fills_proportionally_to_level_requirement():
    low = "\n".join(ui.render_status(Player("A", 10, 1, 50)))
    high = "\n".join(ui.render_status(Player("A", 10, 3, 50)))
    assert "■■■■■□□□□□ 50/100" in low
    assert "■■□□□□□□□□ 50/300" in high


@pytest.mark.parametrize("typed, expected", [
    ("Furkan", "Furkan"),
    ("  Anna  ", "Anna"),
    ("", "Hero"),
    ("   ", "Hero"),
    ("x" * 50, "x" * ui.MAX_NAME_LENGTH),
])
def test_ask_name_returns_trimmed_name_or_default(typed, expected):
    assert ui.ask_name(lambda _: typed, lambda _: None) == expected


def test_render_status_uses_player_max_hp():
    text = "\n".join(ui.render_status(Player("Max", 10, 1, 0, max_hp=20)))
    assert "10/20" in text
    assert "■■■■■□□□□□" in text


def test_render_team_marks_downed_member_with_ko():
    team = create_team()
    team[0].take_damage(team[0].hp)
    box = ui.render_team(team)
    max_line = next(line for line in box if "Max (Mage)" in line)
    assert " KO  Aff" in max_line
    assert "KO" not in next(line for line in box if "Luca" in line)
    assert len({len(line) for line in box}) == 1


def test_render_team_scales_hp_bar_to_own_max_hp():
    team = create_team()
    team[2].take_damage(15)
    line = next(l for l in ui.render_team(team) if "Diana" in l)
    assert ui.render_bar(15, 30, 5) in line


def visible(line):
    return line.replace(ui.REVERSE, "").replace(ui.RESET, "")


def test_stack_keeps_the_highlight_aligned_when_widening_a_selected_menu():
    wide = ui.render_box(["w" * 60])
    node = {"speaker": "Menu", "text": "", "choices": [{"text": "One"}, {"text": "Two"}]}
    for selected in (0, 1):
        stacked = ui.stack(wide, ui.render_node(node, selected))
        assert {len(visible(line)) for line in stacked} == {len(wide[0])}
        marked = [line for line in stacked if ui.REVERSE in line]
        assert len(marked) == 1
        inner = marked[0][3:-3]
        assert inner.startswith(ui.REVERSE) and inner.endswith(ui.RESET)
        assert len(visible(inner)) == len(wide[0]) - 6
