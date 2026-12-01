import json
from types import SimpleNamespace

import pytest

from src.gameplay import dialogue_manager
from src.gameplay.npc import NPC
from src.gameplay.player import Player
from src.ui import keys, screens
from test_dialogue_manager import TEST_DIALOGUES


@pytest.fixture(autouse=True)
def dialogue_file(tmp_path, monkeypatch):
    path = tmp_path / "dialogues.json"
    path.write_text(json.dumps(TEST_DIALOGUES), encoding="utf-8")
    monkeypatch.setattr(dialogue_manager, "DIALOGUES_FILE", path)


def key_source(*pressed):
    presses = iter(pressed)
    return lambda: next(presses)


class FakeCombat:
    def __init__(self, results, boss=False, team=None):
        self.hero = Player("Hero", 40, 1, 0)
        self.team = team if team is not None else [
            NPC("Max", "Mage", 20, 20),
            NPC("Luca", "Cleric", 30, 30),
        ]
        self.enemy = SimpleNamespace(
            name="Goblin", boss=boss, hp=5, max_hp=10, is_alive=True
        )
        self.round_number = 1
        self.result = None
        self.actions = []
        self._results = list(results)

    def play_round(self, action):
        self.actions.append(action)
        self.round_number += 1
        self.result = self._results.pop(0)
        return ["Hero hits Goblin for 5 damage. " * 3, "Goblin growls."]


def test_render_combat_shows_names_bars_and_round():
    box = screens.render_combat(FakeCombat([None]))
    text = "\n".join(box)
    for part in ["Goblin", "5/10", "■■■■■□□□□□", "Hero", "Max (Mage)", "Luca (Cleric)", "Round 1"]:
        assert part in text
    assert "BOSS" not in text
    assert len({len(line) for line in box}) == 1


def test_render_combat_marks_boss_and_ko():
    combat = FakeCombat([None], boss=True)
    combat.team[0].hp = 0
    box = screens.render_combat(combat)
    text = "\n".join(box)
    assert "Goblin [BOSS]" in text
    assert " KO" in next(line for line in box if "Max" in line)
    assert "KO" not in next(line for line in box if "Luca" in line)
    assert len({len(line) for line in box}) == 1


def test_run_combat_with_arrow_keys_loops_until_result():
    combat = FakeCombat([None, "won"])
    out = []
    keys_fn = key_source(keys.ENTER, keys.DOWN, keys.ENTER)
    waits = []

    def input_fn(prompt):
        waits.append(prompt)
        return ""

    result = screens.run_combat(combat, input_fn, out.append, keys_fn)
    assert result == "won"
    assert combat.actions == ["attack", "guard"]
    assert out.count("[Press Enter to continue]") == 2
    assert any("Goblin growls." in line for line in out)
    assert all(len(line) <= 60 for line in out if line.startswith("██ Hero hits"))


def test_run_combat_with_typed_numbers():
    combat = FakeCombat(["lost"])
    answers = iter(["2", ""])
    result = screens.run_combat(combat, lambda _: next(answers), lambda _: None)
    assert result == "lost"
    assert combat.actions == ["guard"]


def test_run_combat_returns_immediately_when_already_decided():
    combat = FakeCombat([])
    combat.result = "won"
    assert screens.run_combat(combat, lambda _: "", lambda _: None) == "won"
    assert combat.actions == []


def test_show_ending_shows_title_and_wrapped_description():
    out = []
    waits = []
    description = 'He said "run" ' + "word " * 30
    screens.show_ending({"title": "Big Title", "description": description},
                        lambda _: waits.append(1) or "", out.append)
    text = "\n".join(out)
    assert "Big Title" in text
    assert '"run"' in text
    assert len(waits) == 1
    assert all(len(line) <= 50 for line in out if "word" in line)


def test_talk_to_team_back_exits():
    out = []
    result = screens.talk_to_team(
        [NPC("Max", "Mage", 20, 20)], Player("Hero", 10, 1, 0),
        lambda _: "", out.append, key_source(keys.DOWN, keys.ENTER),
    )
    assert result is None
    assert any("Max" in line for line in out)


def test_talk_to_team_npc_without_dialogue_shows_placeholder():
    out = []
    answers = iter(["1", "", "2"])
    screens.talk_to_team(
        [NPC("Zed", "Thief", 20, 20)], Player("Hero", 10, 1, 0),
        lambda _: next(answers), out.append,
    )
    assert any("Zed has nothing to say yet." in line for line in out)


def test_talk_to_team_runs_dialogue_for_npc_with_one():
    class FirstChoice:
        def choice(self, options):
            return options[0]

    out = []
    answers = iter(["1", "2", "", "2"])
    screens.talk_to_team(
        [NPC("Max", "Mage", 20, 20)], Player("Hero", 10, 1, 0),
        lambda _: next(answers), out.append, rng=FirstChoice(),
    )
    assert any("Too bad." in line for line in out)


def test_render_combat_round_override_wins_over_combat_value():
    text = "\n".join(screens.render_combat(FakeCombat([None]), round_number=7))
    assert "Round 7" in text and "Round 1" not in text


def test_run_combat_menu_shows_upcoming_round_and_log_shows_played_round():
    combat = FakeCombat([None, "won"])
    out = []
    screens.run_combat(
        combat,
        input_fn=lambda _: "",
        output_fn=out.append,
        key_fn=key_source(keys.ENTER, keys.ENTER),
    )
    rounds = [line for line in out if "Round" in line]
    assert [r.split("(")[1].split(")")[0] for r in rounds] == [
        "Round 1", "Round 1", "Round 2", "Round 2",
    ]


def test_make_dodge_fn_is_none_without_a_real_terminal():
    assert screens.make_dodge_fn(input_fn=lambda _: "", output_fn=lambda _: None) is None
    assert screens.make_dodge_fn() is None


def test_make_dodge_fn_announces_attack_waits_for_enter_and_returns_hits():
    out, waits = [], []
    dodge = screens.make_dodge_fn(
        input_fn=lambda prompt: waits.append(prompt) or "",
        output_fn=out.append,
        minigame=lambda: 2,
    )
    assert dodge("Goblin", "Bite") == 2
    text = "\n".join(out)
    assert "Goblin uses Bite!" in text and "protect your whole party" in text and "[Press Enter to continue]" in text
    assert len(waits) == 1


def test_real_minigame_unavailable_in_tiny_terminal(monkeypatch):
    monkeypatch.setattr(screens.shutil, "get_terminal_size", lambda: SimpleNamespace(columns=10, lines=5))
    assert screens.real_minigame() is None


def test_render_combat_shows_level_next_to_round():
    text = "\n".join(screens.render_combat(FakeCombat([None]), round_number=2, level_number=5))
    assert "Level 5 - Round 2" in text


def test_run_combat_passes_level_number_to_every_screen():
    combat = FakeCombat([None, "won"])
    out = []
    screens.run_combat(combat, input_fn=lambda _: "", output_fn=out.append,
                       key_fn=key_source(keys.ENTER, keys.ENTER), level_number=4)
    titles = [line for line in out if "Round" in line]
    assert titles and all("Level 4 - Round" in line for line in titles)


def test_dodge_cannot_be_ended_early_and_prompt_does_not_offer_it(monkeypatch):
    from src.minigames import dodge

    calls = {}
    monkeypatch.setattr(dodge, "play_attack_minigame", lambda **kwargs: calls.update(kwargs) or 0)
    monkeypatch.setattr(screens.keys, "flush_input", lambda: None)
    monkeypatch.setattr(screens.shutil, "get_terminal_size",
                        lambda: SimpleNamespace(columns=200, lines=60))
    assert screens.real_minigame()() == 0
    assert calls["allow_quit"] is False
    out = []
    screens.make_dodge_fn(input_fn=lambda _: "", output_fn=out.append, minigame=lambda: 0)("G", "B")
    assert "Q ends" not in "\n".join(out)


def test_dodge_pattern_attacks_from_every_side_on_random_lanes():
    assert {direction for direction, _, _ in screens.DODGE_ATTACKS} == {"left", "right", "up", "down"}
    assert all(frequency >= 1 and speed >= 1 for _, frequency, speed in screens.DODGE_ATTACKS)


EVENT = {
    "title": "Odd Door",
    "description": "A door stands here. " + "word " * 30,
    "choices": [
        {"text": "Open it", "outcome": "SECRET-OUTCOME", "effect": {"type": "continue", "message": "ok"}},
        {"text": "Ask Furkan", "outcome": "o", "requires_furkan": True,
         "effect": {"type": "sacrifice_escape", "message": "m"}},
        {"text": "Leave", "outcome": "o2", "effect": {"type": "continue", "message": "left"}},
    ],
}


def run_event(keys_pressed, team):
    out = []
    choice = screens.run_event(EVENT, Player("Hero", 10, 1, 0), team, lambda _: "", out.append,
                               key_source(*keys_pressed))
    return choice, "\n".join(out)


def test_run_event_returns_the_chosen_option_and_shows_the_scene():
    furkan_team = [NPC("Furkan", "Thief", 20, 50)]
    choice, text = run_event([keys.DOWN, keys.DOWN, keys.ENTER], furkan_team)
    assert choice["text"] == "Leave"
    assert "Odd Door" in text and "A door stands here." in text and "Hero" in text
    assert "Ask Furkan" in text


def test_run_event_hides_furkan_option_when_furkan_is_down_or_missing():
    ko = NPC("Furkan", "Thief", 20, 50)
    ko.take_damage(20)
    for team in ([], [ko], [NPC("Max", "Mage", 10, 50)]):
        choice, text = run_event([keys.DOWN, keys.ENTER], team)
        assert choice["text"] == "Leave"
        assert "Ask Furkan" not in text


def test_run_event_does_not_reveal_the_outcome_before_choosing():
    _, text = run_event([keys.ENTER], [])
    assert "SECRET-OUTCOME" not in text


def test_run_event_works_with_typed_numbers():
    answers = iter(["9", "2"])
    out = []
    choice = screens.run_event(EVENT, Player("Hero", 10, 1, 0), [], lambda _: next(answers), out.append)
    assert choice["text"] == "Leave"


def test_show_event_result_shows_outcome_then_lines_and_waits_once():
    out, waits = [], []
    result = SimpleNamespace(lines=["You lose 3 HP."], outcome="continue")
    screens.show_event_result(EVENT["choices"][0], result, Player("Hero", 10, 1, 0),
                              lambda _: waits.append(1) or "", out.append)
    text = "\n".join(out)
    assert text.index("SECRET-OUTCOME") < text.index("You lose 3 HP.")
    assert len(waits) == 1


def test_show_message_wraps_long_lines_and_waits():
    out, waits = [], []
    screens.show_message(["word " * 40], None, lambda _: waits.append(1) or "", out.append)
    assert all(len(line) <= 56 for line in out if "word" in line)
    assert len(waits) == 1


ITEMS = {
    "healing_potion": {"name": "Healing Potion", "category": "consumable", "rarity": "common",
                       "description": "Red.", "effect": "Heals.",
                       "use_effect": {"type": "heal", "amount": 10, "consume": True}},
    "old_dungeon_map": {"name": "Old Dungeon Map", "category": "tool", "rarity": "uncommon",
                        "description": "A map.", "effect": "Warns you.",
                        "use_effect": {"type": "flag", "flag": "map_read", "consume": False}},
    "smoke_bomb": {"name": "Smoke Bomb", "category": "consumable", "rarity": "uncommon",
                   "description": "Smoky.", "effect": "Blocks a hit.",
                   "use_effect": {"type": "ward", "consume": True}},
}


def run_inventory(player, keys_pressed):
    out, waits = [], []
    screens.inventory_screen(player, ITEMS, __import__("random").Random(1),
                             lambda _: waits.append(1) or "", out.append, key_source(*keys_pressed))
    return "\n".join(out), len(waits)


def test_inventory_empty_shows_message():
    text, waits = run_inventory(Player("Hero", 10, 1, 0), [])
    assert "Your inventory is empty." in text and waits == 1


def test_inventory_lists_items_with_counts_sorted_by_name_and_back_exits():
    player = Player("Hero", 10, 1, 0)
    player.add_item("old_dungeon_map")
    player.add_item("healing_potion", 2)
    text, _ = run_inventory(player, [keys.DOWN, keys.DOWN, keys.ENTER])
    assert text.index("Healing Potion x2") < text.index("Old Dungeon Map x1")
    assert "Back" in text


def test_inventory_using_a_healing_item_heals_and_consumes_it():
    player = Player("Hero", 5, 1, 0)
    player.add_item("healing_potion")
    text, waits = run_inventory(player, [keys.ENTER, keys.ENTER])
    assert player.hp == 15
    assert "healing_potion" not in player.inventory
    assert "recover 10 HP" in text
    assert "Your inventory is empty." in text


def test_inventory_back_from_use_prompt_keeps_the_item():
    player = Player("Hero", 5, 1, 0)
    player.add_item("healing_potion")
    run_inventory(player, [keys.ENTER, keys.DOWN, keys.ENTER, keys.DOWN, keys.ENTER])
    assert player.inventory == {"healing_potion": 1} and player.hp == 5


def test_inventory_passive_item_shows_description_and_note_without_use_menu():
    player = Player("Hero", 10, 1, 0)
    player.add_item("old_dungeon_map")
    text, waits = run_inventory(player, [keys.ENTER, keys.DOWN, keys.ENTER])
    assert "A map." in text and "Works automatically" in text
    assert "Use it?" not in text
    assert player.inventory == {"old_dungeon_map": 1}


def test_inventory_ward_item_says_it_cannot_be_used_yet():
    player = Player("Hero", 10, 1, 0)
    player.add_item("smoke_bomb")
    text, _ = run_inventory(player, [keys.ENTER, keys.DOWN, keys.ENTER])
    assert "Cannot be used yet." in text and "Use it?" not in text
