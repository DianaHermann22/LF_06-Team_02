import json
import random

import pytest

from src.gameplay import dialogue_manager
from src.gameplay import gamestate_manager as gsm
from src.gameplay.enemy import Enemy
from src.gameplay.events import load_events
from src.gameplay.gamestate_manager import GameState, GameStateManager
from src.gameplay.npc import NPC, create_team
from src.gameplay.player import Player
from src.ui import keys

ENDINGS = {
    key: {"title": key, "description": f"{key} text"}
    for key in [
        "happy_ending", "bittersweet_ending", "mid_ending", "neutral_ending",
        "true_ending", "game_over",
    ]
}
CONTINUE = {
    "text": "Go on",
    "outcome": "You go on.",
    "effect": {"type": "continue", "message": "Onward."},
}
EVENTS = {
    "e1": {"title": "Event One", "description": "Something happens.", "choices": [CONTINUE]}
}
NPC_ACTIONS = {"Mage": {"actions": [{"name": "Fireball", "type": "damage", "amount": {"min": 5, "max": 5}}]}}


def level(number, level_type="combat", enemies=("dummy",), dialogue=None):
    result = {
        "number": number,
        "region": (number - 1) // 10 + 1,
        "type": level_type,
    }
    names = {level_type} if isinstance(level_type, str) else set(level_type)
    if names - {"random_event"}:
        result["enemies"] = list(enemies)
    if dialogue:
        result["dialogue"] = {"npc": dialogue[0], "conversation": dialogue[1]}
    return result


def weak_enemy(_):
    return Enemy("Dummy", False, 1, 10, [{"name": "Poke", "damage": {"min": 1, "max": 1}}])


def strong_enemy(_):
    return Enemy("Brute", False, 1000, 10, [{"name": "Smash", "damage": {"min": 99, "max": 99}}])


def make(levels, script, enemy_factory=weak_enemy, team=None, player=None, seed=1):
    out = []
    presses = iter(script)
    manager = GameStateManager(
        player or Player("Hero", 50, 1, 0),
        team if team is not None else [NPC("Max", "Mage", 10, 50)],
        rng=random.Random(seed),
        input_fn=lambda _: "",
        output_fn=out.append,
        key_fn=lambda: next(presses),
        levels=levels,
        events=EVENTS,
        endings=ENDINGS,
        npc_actions=NPC_ACTIONS,
        enemy_factory=enemy_factory,
        dodge_fn=lambda *_: 1,
    )
    return manager, out


def hub_choice(index):
    return [keys.DOWN] * index + [keys.ENTER]


HUB_TALK, HUB_JOURNEY, HUB_TEAM, HUB_INVENTORY, HUB_QUIT = (
    hub_choice(i) for i in range(5)
)
ATTACK = [keys.ENTER]


def test_starts_in_hub_at_level_one():
    manager, _ = make([level(1)], [])
    assert (manager.state, manager.current_level) == (GameState.HUB, 1)


@pytest.mark.parametrize(
    "script, expected",
    [
        (HUB_TALK, GameState.TALK),
        (HUB_JOURNEY, GameState.JOURNEY),
        (HUB_TEAM, GameState.TEAM),
        (HUB_INVENTORY, GameState.INVENTORY),
        (HUB_QUIT, GameState.QUIT),
    ],
)
def test_hub_choices_lead_to_states(script, expected):
    manager, _ = make([level(1)], script)
    manager.step()
    assert manager.state is expected


def test_hub_title_shows_region_and_level():
    manager, out = make([level(1), level(2)], HUB_QUIT)
    manager.step()
    assert any("Region 1 - Level 1" in line for line in out)


def test_team_state_shows_team_and_returns_to_hub():
    manager, out = make([level(1)], [])
    manager.state = GameState.TEAM
    manager.step()
    assert manager.state is GameState.HUB
    assert any("Max (Mage)" in line for line in out)


def test_talk_state_returns_to_hub_on_back():
    manager, _ = make([level(1)], [keys.UP, keys.ENTER])
    manager.state = GameState.TALK
    manager.step()
    assert manager.state is GameState.HUB


def test_talk_state_uses_game_rng_for_random_team_dialogue(monkeypatch):
    dialogues = {
        "max": {},
        "random_dialogues": [
            {"speaker": "Max", "text": "A random team line."}
        ],
    }
    monkeypatch.setattr(dialogue_manager, "load_dialogues", lambda: dialogues)

    class LastChoice:
        def choice(self, options):
            return options[-1]

    manager, out = make(
        [level(1)],
        [keys.ENTER, keys.DOWN, keys.ENTER],
    )
    manager.rng = LastChoice()
    manager.state = GameState.TALK
    manager.step()

    assert manager.state is GameState.HUB
    assert any("A random team line." in line for line in out)


@pytest.mark.parametrize(
    "level_type, expected",
    [
        ("combat", GameState.COMBAT),
        ("mini_boss", GameState.COMBAT),
        ("boss", GameState.COMBAT),
        ("random_event", GameState.EVENT),
    ],
)
def test_journey_routes_by_resolved_level_type(level_type, expected):
    manager, _ = make([level(1, level_type)], [])
    manager.state = GameState.JOURNEY
    manager.step()
    assert manager.state is expected
    assert manager.level_type == level_type


def test_journey_rolls_chance_type_with_rng():
    chance = {"combat": 50, "random_event": 50}
    seen = set()
    for seed in range(40):
        manager, _ = make([level(1, chance)], [], seed=seed)
        manager.state = GameState.JOURNEY
        manager.step()
        seen.add(manager.state)
    assert seen == {GameState.COMBAT, GameState.EVENT}


def test_won_combat_advances_level_and_returns_to_hub():
    manager, _ = make([level(1), level(2)], ATTACK)
    manager.state = GameState.COMBAT
    manager.step()
    assert (manager.state, manager.current_level) == (GameState.HUB, 2)
    assert manager.player.exp == 10


def test_won_combat_on_last_level_leads_to_victory():
    manager, _ = make([level(1)], ATTACK)
    manager.state = GameState.COMBAT
    manager.step()
    assert manager.state is GameState.VICTORY


def test_lost_combat_leads_to_game_over_without_advancing():
    manager, _ = make([level(1), level(2)], ATTACK, enemy_factory=strong_enemy, team=[])
    manager.state = GameState.COMBAT
    manager.step()
    assert (manager.state, manager.current_level) == (GameState.GAME_OVER, 1)


def test_event_advances_level_after_the_choice():
    manager, out = make([level(1), level(2)], [keys.ENTER])
    manager.state = GameState.EVENT
    manager.step()
    assert (manager.state, manager.current_level) == (GameState.HUB, 2)
    assert any("Event One" in line for line in out)


def test_event_on_last_level_leads_to_victory():
    manager, _ = make([level(1)], [keys.ENTER])
    manager.state = GameState.EVENT
    manager.step()
    assert manager.state is GameState.VICTORY


def test_game_over_shows_ending_and_quits():
    manager, out = make([level(1)], [])
    manager.state = GameState.GAME_OVER
    manager.step()
    assert manager.state is GameState.QUIT
    assert any("game_over text" in line for line in out)


def test_victory_shows_ending_and_quits():
    manager, out = make([level(1)], [])
    manager.state = GameState.VICTORY
    manager.step()
    assert manager.state is GameState.QUIT
    assert any("happy_ending text" in line for line in out)


@pytest.mark.parametrize(
    "alive, expected",
    [(4, "happy_ending"), (3, "bittersweet_ending"), (2, "bittersweet_ending"),
     (1, "mid_ending"), (0, "neutral_ending")],
)
def test_choose_ending_by_living_npcs(alive, expected):
    team = create_team()
    for npc in team[alive:]:
        npc.take_damage(npc.max_hp)
    assert gsm.choose_ending(team, ENDINGS) is ENDINGS[expected]


def test_run_plays_through_all_levels_to_victory():
    levels = [level(1), level(2, "random_event"), level(3)]
    script = HUB_JOURNEY + ATTACK + HUB_JOURNEY + [keys.ENTER] + HUB_JOURNEY + ATTACK
    manager, out = make(levels, script)
    manager.run()
    assert manager.state is GameState.QUIT
    assert manager.current_level == 4
    assert any("happy_ending text" in line for line in out)


def test_run_ends_in_game_over_when_hero_dies():
    manager, out = make([level(1)], HUB_JOURNEY + ATTACK, enemy_factory=strong_enemy, team=[])
    manager.run()
    assert any("game_over text" in line for line in out)


def test_run_quits_from_hub():
    manager, _ = make([level(1)], HUB_QUIT)
    manager.run()
    assert manager.state is GameState.QUIT


def test_load_endings_contains_required_keys():
    assert set(ENDINGS) <= set(gsm.load_endings())


def test_combat_without_real_minigame_uses_chance_dodge(monkeypatch):
    manager, _ = make([level(1)], ATTACK)
    manager.dodge_fn = None
    captured = []

    def fake_run_combat(combat, **_):
        captured.append(combat)
        return "won"

    monkeypatch.setattr(gsm.screens, "run_combat", fake_run_combat)
    manager.state = GameState.COMBAT
    manager.step()
    assert callable(captured[0].dodge_fn)


def test_injected_dodge_function_is_given_to_combat(monkeypatch):
    manager, _ = make([level(1)], [])
    marker = lambda *_: 0
    manager.dodge_fn = marker
    captured = []
    monkeypatch.setattr(gsm.screens, "run_combat",
                        lambda combat, **_: captured.append(combat) or "won")
    manager.state = GameState.COMBAT
    manager.step()
    assert captured[0].dodge_fn is marker


def test_new_hero_in_main_starts_with_20_hp():
    import src.main as main
    from src.gameplay.player import BASE_MAX_HP

    assert BASE_MAX_HP == 20
    assert main.BASE_MAX_HP == 20


PARTY_DIALOGUE = {
    "party": {
        "outro": {
            "start": "a",
            "nodes": {
                "a": {"speaker": "Luca", "text": "We made it.", "choices": [{"text": "Yes.", "next": "b"}]},
                "b": {"speaker": "Max", "text": "Cheers!", "choices": []},
            },
        }
    }
}


@pytest.fixture
def party_dialogue(tmp_path, monkeypatch):
    path = tmp_path / "dialogues.json"
    path.write_text(json.dumps(PARTY_DIALOGUE), encoding="utf-8")
    monkeypatch.setattr(dialogue_manager, "DIALOGUES_FILE", path)


def test_combat_picks_enemy_from_the_levels_pool():
    seen = set()
    for seed in range(40):
        picked = []
        manager, _ = make(
            [level(1, enemies=("a", "b", "c"))], ATTACK,
            enemy_factory=lambda enemy_id: picked.append(enemy_id) or weak_enemy(enemy_id),
            seed=seed,
        )
        manager.state = GameState.COMBAT
        manager.step()
        seen.update(picked)
        assert len(picked) == 1
    assert seen == {"a", "b", "c"}


def test_winning_a_level_with_dialogue_goes_to_dialogue_before_advancing():
    manager, _ = make([level(1, dialogue=("party", "outro")), level(2)], ATTACK)
    manager.state = GameState.COMBAT
    manager.step()
    assert (manager.state, manager.current_level) == (GameState.DIALOGUE, 1)


def test_event_level_with_dialogue_also_goes_to_dialogue():
    manager, _ = make([level(1, "random_event", dialogue=("party", "outro")), level(2)], [keys.ENTER])
    manager.state = GameState.EVENT
    manager.step()
    assert (manager.state, manager.current_level) == (GameState.DIALOGUE, 1)


def test_dialogue_runs_then_advances_to_next_level(party_dialogue):
    manager, out = make([level(1, dialogue=("party", "outro")), level(2)], [keys.ENTER])
    manager.state = GameState.DIALOGUE
    manager.step()
    assert (manager.state, manager.current_level) == (GameState.HUB, 2)
    text = "\n".join(out)
    assert "We made it." in text and "Cheers!" in text


def test_dialogue_after_the_last_level_leads_to_victory(party_dialogue):
    manager, _ = make([level(1, dialogue=("party", "outro"))], [keys.ENTER])
    manager.state = GameState.DIALOGUE
    manager.step()
    assert manager.state is GameState.VICTORY


def test_lost_boss_fight_skips_the_dialogue():
    manager, _ = make([level(1, dialogue=("party", "outro"))], ATTACK,
                      enemy_factory=strong_enemy, team=[])
    manager.state = GameState.COMBAT
    manager.step()
    assert manager.state is GameState.GAME_OVER


def test_events_do_not_repeat_until_all_were_seen():
    events = {
        f"e{i}": {"title": f"Event {i}", "description": "d", "choices": [CONTINUE]}
        for i in range(3)
    }
    manager, out = make([level(i, "random_event") for i in range(1, 8)], [keys.ENTER] * 7)
    manager.events = events
    titles = []
    for _ in range(7):
        manager.state = GameState.EVENT
        before = len(out)
        manager.step()
        shown = [line for line in out[before:] if "Event " in line]
        titles.append(next(t for t in ("Event 0", "Event 1", "Event 2") if any(t in l for l in shown)))
        manager.current_level = 1
    assert sorted(titles[:3]) == ["Event 0", "Event 1", "Event 2"]
    assert sorted(titles[3:6]) == ["Event 0", "Event 1", "Event 2"]


def test_full_ten_level_run_with_the_real_game_data():
    from src.gameplay.npc import create_team

    hero = Player("Hero", 10**6, 1, 0, max_hp=10**6)
    out = []
    hub_keys = iter([])

    def key_fn():
        nonlocal hub_keys
        if manager.state is GameState.HUB:
            try:
                return next(hub_keys)
            except StopIteration:
                hub_keys = iter([keys.DOWN, keys.ENTER])
                return next(hub_keys)
        return keys.ENTER

    events = {k: v for k, v in load_events().items() if k != "choose_the_path"}
    manager = GameStateManager(
        hero, create_team(), rng=random.Random(5), input_fn=lambda _: "",
        output_fn=out.append, key_fn=key_fn, dodge_fn=lambda *_: 1, events=events,
    )
    steps = 0
    while manager.state is not GameState.QUIT:
        manager.step()
        steps += 1
        assert steps < 2000
    text = "\n".join(out)
    assert manager.current_level == 11
    assert manager.state is GameState.QUIT
    assert "Cave Tyrant [BOSS]" in text
    assert "Then let us go home. Together." in text
    assert any(ending in text for ending in ("Happy Ending", "Bittersweet Ending", "Mid Ending", "Neutral Ending"))
    assert len(manager.used_events) == 4
    fights = [line for line in out if "(Level" in line and "Round 1)" in line]
    assert {line.split("(Level")[1].split(" - ")[0].strip() for line in fights} == {"1", "3", "5", "7", "9", "10"}
    assert hero.lvl > 1
    assert text.count("[Press Enter to continue]") > 10


def event_manager(effect, team=None, player=None, extra_choices=(), levels=None):
    choice = {"text": "Pick me", "outcome": "You choose.", "effect": effect}
    manager, out = make(
        levels or [level(1, "random_event"), level(2)],
        [keys.ENTER],
        team=team,
        player=player,
    )
    manager.events = {"ev": {"title": "Test Event", "description": "Desc.",
                             "choices": [choice, *extra_choices]}}
    manager.state = GameState.EVENT
    return manager, out


def test_inventory_state_returns_to_hub_and_reports_empty_inventory():
    manager, out = make([level(1)], [])
    manager.state = GameState.INVENTORY
    manager.step()
    assert manager.state is GameState.HUB
    assert any("Your inventory is empty." in line for line in out)


def test_event_choice_result_is_shown_with_outcome_text():
    manager, out = event_manager({"type": "continue", "message": "All good."})
    manager.step()
    text = "\n".join(out)
    assert "You choose." in text and "All good." in text
    assert manager.state is GameState.HUB and manager.current_level == 2


def test_escape_choice_ends_the_run_with_a_survivor_ending():
    manager, out = event_manager({"type": "escape", "message": "Free!"})
    manager.step()
    assert manager.state is GameState.VICTORY
    manager.step()
    assert manager.state is GameState.QUIT
    assert any("happy_ending text" in line for line in out)


def test_escape_ending_depends_on_living_party_members():
    team = [NPC("Max", "Mage", 10, 50), NPC("Luca", "Cleric", 10, 50)]
    team[1].take_damage(10)
    manager, out = event_manager({"type": "escape", "message": "Free!"}, team=team)
    manager.step()
    manager.step()
    assert any("mid_ending text" in line for line in out)


def test_sacrifice_choice_gives_the_true_ending_and_knocks_out_furkan():
    furkan = NPC("Furkan", "Thief", 20, 50)
    manager, out = event_manager({"type": "sacrifice_escape", "message": "Go!"}, team=[furkan])
    manager.step()
    assert manager.state is GameState.VICTORY and not furkan.is_alive
    manager.step()
    assert any("true_ending text" in line for line in out)


def test_wrong_path_without_map_is_game_over():
    manager, out = event_manager({"type": "wrong_path", "failure": "Trap!", "map_success": "Safe."})
    manager.step()
    assert manager.state is GameState.GAME_OVER
    manager.step()
    assert any("game_over text" in line for line in out)


def test_wrong_path_with_map_continues_the_journey():
    player = Player("Hero", 50, 1, 0)
    player.add_item("old_dungeon_map")
    manager, out = event_manager(
        {"type": "wrong_path", "failure": "Trap!", "map_success": "Safe."}, player=player
    )
    manager.items = gsm.load_items()
    manager.step()
    assert manager.state is GameState.HUB
    assert any("Safe." in line for line in out)


def test_deadly_event_damage_is_game_over():
    player = Player("Hero", 2, 1, 0)
    manager, _ = event_manager(
        {"type": "damage", "amount": 9, "message": "Ouch."}, player=player
    )
    manager.step()
    assert manager.state is GameState.GAME_OVER


def test_furkan_only_choice_is_hidden_when_furkan_is_not_in_the_party():
    sacrifice = {"text": "Ask Furkan", "outcome": "x", "requires_furkan": True,
                 "effect": {"type": "sacrifice_escape", "message": "m"}}
    manager, out = event_manager(
        {"type": "continue", "message": "ok"}, extra_choices=[sacrifice]
    )
    manager.step()
    assert not any("Ask Furkan" in line for line in out)


def test_level_dialogue_still_follows_an_event_choice(party_dialogue):
    manager, _ = event_manager(
        {"type": "continue", "message": "ok"},
        levels=[level(1, "random_event", dialogue=("party", "outro")), level(2)],
    )
    manager.step()
    assert manager.state is GameState.DIALOGUE
