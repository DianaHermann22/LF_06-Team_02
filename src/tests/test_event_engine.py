import random

import pytest

from src.gameplay import event_engine as ee
from src.gameplay.event_engine import apply_choice, available_choices
from src.gameplay.events import load_events
from src.gameplay.items import load_items
from src.gameplay.npc import NPC, create_team
from src.gameplay.player import Player


class ScriptedRandom:
    """random()/choice() return scripted values; `choices` delegates to a real rng."""

    def __init__(self, randoms=(), picks=(), seed=1):
        self.randoms = list(randoms)
        self.picks = list(picks)
        self.real = random.Random(seed)

    def random(self):
        return self.randoms.pop(0)

    def choice(self, seq):
        return seq[self.picks.pop(0)] if self.picks else seq[0]

    def choices(self, population, weights=None, k=1):
        return self.real.choices(population, weights=weights, k=k)


@pytest.fixture(scope="module")
def items():
    return load_items()


def hero(hp=20):
    return Player("Hero", hp, 1, 0, max_hp=20)


def run(effect, player=None, team=None, items_=None, rng=None, text="x"):
    player = player or hero()
    team = create_team() if team is None else team
    choice = {"text": text, "outcome": "o", "effect": effect}
    return apply_choice(choice, player, team, items_ or load_items(), rng or ScriptedRandom()), player, team


def test_continue_shows_message_and_goes_on():
    result, _, _ = run({"type": "continue", "message": "Fine."})
    assert (result.lines, result.outcome) == (["Fine."], "continue")


def test_drink_brew_adds_item_to_inventory():
    result, player, _ = run({"type": "drink_brew", "item": "maxs_dizzying_brew", "message": "Added."})
    assert player.inventory == {"maxs_dizzying_brew": 1}
    assert result.lines == ["Added."]


def test_damage_hurts_hero_and_grants_exp():
    result, player, _ = run({"type": "damage", "amount": 3, "exp": 25, "message": "Boo."})
    assert (player.hp, player.exp) == (17, 25)
    assert result.lines == ["Boo.", "You lose 3 HP and gain 25 EXP."]


def test_damage_exp_can_level_up_the_hero():
    player = hero()
    player.exp = 90
    result, _, _ = run({"type": "damage", "amount": 1, "exp": 25, "message": "Boo."}, player=player)
    assert player.lvl == 2
    assert any("Level up! You are now level 2." in line for line in result.lines)
    assert any("Max HP increased" in line for line in result.lines)


def test_damage_without_exp_only_reports_hp_loss():
    result, player, _ = run({"type": "damage", "amount": 2, "message": "Hm."})
    assert result.lines == ["Hm.", "You lose 2 HP."] and player.hp == 18


def test_fatal_damage_is_game_over_and_gives_no_exp():
    player = hero(hp=2)
    result, _, _ = run({"type": "damage", "amount": 9, "exp": 50, "message": "Hm."}, player=player)
    assert result.outcome == "game_over"
    assert player.hp == 0 and player.exp == 0
    assert "You collapse and cannot go on." in result.lines


CHANCE = {"type": "chance_damage", "amount": 5, "avoid_chance": 0.6, "success": "Safe.", "failure": "Hit."}


def test_chance_damage_success_avoids_damage():
    result, player, _ = run(CHANCE, rng=ScriptedRandom(randoms=[0.59]))
    assert result.lines == ["Safe."] and player.hp == 20


def test_chance_damage_failure_hurts():
    result, player, _ = run(CHANCE, rng=ScriptedRandom(randoms=[0.6]))
    assert result.lines == ["Hit.", "You lose 5 HP."] and player.hp == 15


def test_loot_adds_the_requested_number_of_items_and_lists_them():
    result, player, _ = run({"type": "loot", "count": 3}, rng=ScriptedRandom(seed=4))
    assert sum(player.inventory.values()) == 3
    assert result.lines[0].startswith("You find: ") and result.lines[0].endswith(".")


def test_loot_groups_duplicate_items(items):
    class Always:
        def choices(self, population, weights=None, k=1):
            return ["bandage_roll"] * k

    result, player, _ = run({"type": "loot", "count": 2}, rng=Always())
    assert player.inventory == {"bandage_roll": 2}
    assert result.lines == ["You find: Bandage Roll x2."]


DISARM = {"type": "disarm", "tools": ["trapmaker_wire_ready", "lockpick_ready"],
          "success_chance": 0.55, "damage": 4, "reward": "old_dungeon_map",
          "success": "Done.", "failure": "Boom."}


def test_disarm_success_gives_reward_without_damage():
    result, player, _ = run(DISARM, rng=ScriptedRandom(randoms=[0.5]))
    assert player.inventory == {"old_dungeon_map": 1} and player.hp == 20
    assert result.lines == ["Done.", "Added to inventory: Old Dungeon Map."]


def test_disarm_failure_hurts_and_gives_nothing():
    result, player, _ = run(DISARM, rng=ScriptedRandom(randoms=[0.9]))
    assert player.inventory == {} and player.hp == 16
    assert result.lines == ["Boom.", "You lose 4 HP."]


def test_tools_improve_disarm_chance():
    roll = 0.7
    without, p0, _ = run(DISARM, rng=ScriptedRandom(randoms=[roll]))
    assert "Boom." in without.lines

    one_tool = hero()
    one_tool.add_item("trapmakers_wire")
    result, _, _ = run(DISARM, player=one_tool, rng=ScriptedRandom(randoms=[roll]))
    assert result.lines[0] == "Your tools improve your chances." and "Done." in result.lines

    two_tools = hero()
    two_tools.add_item("trapmakers_wire")
    two_tools.add_item("furkans_lockpick")
    result, _, _ = run(DISARM, player=two_tools, rng=ScriptedRandom(randoms=[0.94]))
    assert "Done." in result.lines


def test_disarm_chance_is_capped_below_certainty():
    player = hero()
    player.add_item("trapmakers_wire")
    player.add_item("furkans_lockpick")
    effect = {**DISARM, "success_chance": 0.9}
    result, _, _ = run(effect, player=player, rng=ScriptedRandom(randoms=[0.96]))
    assert "Boom." in result.lines


def test_mimic_hurts_hero_and_one_living_companion():
    team = create_team()
    result, player, _ = run(
        {"type": "mimic", "player_damage": 3, "ally_damage": 8, "message": "Bite!"},
        team=team, rng=ScriptedRandom(picks=[1]),
    )
    assert player.hp == 17
    assert [n.hp for n in team] == [15, 2, 30, 20]
    assert result.lines == ["Bite!", "You lose 3 HP.", "Luca loses 8 HP."]


def test_mimic_can_knock_out_a_companion():
    team = [NPC("Max", "Mage", 5, 50)]
    result, _, _ = run({"type": "mimic", "player_damage": 1, "ally_damage": 8, "message": "Bite!"}, team=team)
    assert team[0].hp == 0 and "Max is knocked out!" in result.lines


def test_mimic_skips_knocked_out_companions():
    team = [NPC("Max", "Mage", 0, 50), NPC("Luca", "Cleric", 10, 50)]
    run({"type": "mimic", "player_damage": 1, "ally_damage": 3, "message": "Bite!"},
        team=team, rng=ScriptedRandom(picks=[0]))
    assert team[1].hp == 7 and team[0].hp == 0


def test_mimic_with_no_companions_only_hurts_the_hero():
    result, player, _ = run({"type": "mimic", "player_damage": 3, "ally_damage": 8, "message": "Bite!"}, team=[])
    assert player.hp == 17 and result.lines == ["Bite!", "You lose 3 HP."]


def test_escape_outcome():
    result, _, _ = run({"type": "escape", "message": "Out!"})
    assert (result.lines, result.outcome) == (["Out!"], "escape")


WRONG = {"type": "wrong_path", "failure": "Trap!", "map_success": "Map saves you."}


def test_wrong_path_without_map_ends_the_run():
    result, player, _ = run(WRONG)
    assert (result.lines, result.outcome) == (["Trap!"], "game_over")
    assert player.hp == 20


def test_wrong_path_with_map_is_safe():
    player = hero()
    player.add_item("old_dungeon_map")
    result, _, _ = run(WRONG, player=player)
    assert (result.lines, result.outcome) == (["Map saves you."], "continue")


def test_sacrifice_knocks_out_furkan_and_signals_true_ending():
    team = create_team()
    result, _, _ = run({"type": "sacrifice_escape", "message": "Go!"}, team=team)
    assert result.outcome == "sacrifice"
    assert team[3].name == "Furkan" and not team[3].is_alive
    assert all(n.is_alive for n in team[:3])


def test_sacrifice_requires_a_living_furkan():
    for team in ([], [NPC("Furkan", "Thief", 0, 50)]):
        with pytest.raises(ValueError):
            run({"type": "sacrifice_escape", "message": "Go!"}, team=team)


def test_unknown_effect_raises():
    with pytest.raises(ValueError):
        run({"type": "teleport"})


def test_available_choices_filters_furkan_only_options():
    event = {"choices": [{"text": "a"}, {"text": "b", "requires_furkan": True}]}
    alive = create_team()
    down = create_team()
    down[3].take_damage(down[3].hp)
    assert [c["text"] for c in available_choices(event, alive)] == ["a", "b"]
    assert [c["text"] for c in available_choices(event, down)] == ["a"]
    assert [c["text"] for c in available_choices(event, [])] == ["a"]


def test_every_effect_type_used_in_events_json_has_a_handler():
    used = {c["effect"]["type"] for e in load_events().values() for c in e["choices"]}
    assert used <= set(ee.HANDLERS)


@pytest.mark.parametrize("seed", range(10))
def test_every_choice_of_every_real_event_resolves(seed):
    items = load_items()
    for event_id, event in load_events().items():
        for choice in event["choices"]:
            player, team = hero(), create_team()
            result = apply_choice(choice, player, team, items, random.Random(seed))
            assert result.outcome in ee.OUTCOMES, (event_id, choice["text"])
            assert result.lines and all(isinstance(line, str) and line for line in result.lines)
            assert player.hp >= 0 and all(n.hp >= 0 for n in team)


def test_real_fork_event_outcomes():
    fork = load_events()["choose_the_path"]
    by_text = {c["text"]: c for c in fork["choices"]}
    outcomes = {}
    for text, choice in by_text.items():
        result = apply_choice(choice, hero(), create_team(), load_items(), random.Random(1))
        outcomes[text] = result.outcome
    assert outcomes == {
        "Take the lantern-lit door": "escape",
        "Take the cracked stone door": "game_over",
        "Take the magically glowing door": "game_over",
        "Ask Furkan to hold the passage": "sacrifice",
        "Go back and keep exploring": "continue",
    }
