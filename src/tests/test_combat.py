import random

import pytest

from src.gameplay import combat as combat_module
from src.gameplay.combat import (
    Combat,
    chance_dodge,
    load_npc_actions,
    roll_damage,
)
from src.gameplay.enemy import Enemy, create_enemy
from src.gameplay.npc import NPC, create_team
from src.gameplay.player import Player


class FixedRng:
    """Scripted rng; unscripted randint calls return the upper bound (so percent rolls miss)."""

    def __init__(self, ints=(), choices=()):
        self.ints = list(ints)
        self.choices = list(choices)

    def randint(self, a, b):
        value = self.ints.pop(0) if self.ints else b
        assert a <= value <= b
        return value

    def choice(self, seq):
        index = self.choices.pop(0) if self.choices else 0
        return seq[index]


ACTIONS = {
    "Warrior": {"actions": [{"name": "Slash", "type": "damage", "amount": {"min": 2, "max": 2}}]},
    "Mage": {
        "mishaps": {"trip": 10, "friendly_fire": 5},
        "actions": [
            {"name": "Fireball", "type": "damage", "amount": {"min": 5, "max": 5}, "miss_chance": 20}
        ],
    },
    "Cleric": {
        "periodic": [
            {"name": "Healing Light", "type": "heal", "amount": {"min": 1, "max": 1}, "every": 3}
        ],
        "actions": [{"name": "Staff Strike", "type": "damage", "amount": {"min": 1, "max": 2}}],
    },
}


def make_enemy(hp=20, exp=10, low=5, high=5):
    return Enemy("Orc", False, hp, exp, [{"name": "Club", "damage": {"min": low, "max": high}}])


def make_hero(hp=20):
    return Player("Hero", hp, 1, 0, max_hp=20)


def mage(hp=15):
    return NPC("Max", "Mage", hp, 50)


def test_roll_damage_bounds():
    rng = random.Random(1)
    values = {roll_damage({"min": 2, "max": 4}, rng) for _ in range(200)}
    assert values == {2, 3, 4}
    assert roll_damage({"min": 7, "max": 7}, rng) == 7


def test_load_npc_actions_real_file():
    actions = load_npc_actions()
    assert set(actions) == {"Mage", "Cleric", "Warrior", "Thief"}
    assert actions["Mage"]["mishaps"]["trip"] > 0
    assert len(actions["Mage"]["actions"]) > 1


def test_npc_actions_file_monkeypatchable(tmp_path, monkeypatch):
    path = tmp_path / "a.json"
    path.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(combat_module, "NPC_ACTIONS_FILE", path)
    assert load_npc_actions() == {}


def test_turn_order_and_log_formats():
    hero = make_hero()
    diana = NPC("Diana", "Warrior", 30, 50)
    combat = Combat(hero, [diana], make_enemy(low=3, high=5), ACTIONS, FixedRng(ints=[4, 2, 5, 3]))
    log = combat.play_round("attack")
    assert log == [
        "Hero uses Strike on Orc for 4 damage.",
        "Diana uses Slash on Orc for 2 damage.",
        "Orc uses Club!",
        "Hero takes 5 damage.",
        "Diana takes 3 damage.",
    ]
    assert (hero.hp, diana.hp, combat.enemy.hp) == (15, 27, 14)


def test_every_living_party_member_is_reported_each_round():
    hero = make_hero()
    team = [NPC("Diana", "Warrior", 30, 50), NPC("Max", "Mage", 0, 50)]
    log = Combat(hero, team, make_enemy(hp=100), ACTIONS, FixedRng()).play_round("guard")
    assert log[0] == "Hero guards."
    assert any(line.startswith("Diana ") for line in log)
    assert "Max is knocked out and cannot act." in log


def test_guard_halves_rounded_up():
    hero = make_hero()
    combat = Combat(hero, [], make_enemy(), ACTIONS, FixedRng(ints=[5]))
    assert combat.play_round("guard") == [
        "Hero guards.",
        "Orc uses Club!",
        "Hero takes 3 damage.",
    ]
    assert hero.hp == 17


def test_guard_does_not_affect_next_round():
    hero = make_hero()
    combat = Combat(hero, [], make_enemy(low=3, high=5), ACTIONS, FixedRng(ints=[5, 4, 4]))
    combat.play_round("guard")
    combat.play_round("attack")
    assert hero.hp == 20 - 3 - 4


def test_guard_does_not_halve_damage_to_npc():
    hero = make_hero()
    npc = NPC("Diana", "Warrior", 30, 50)
    combat = Combat(hero, [npc], make_enemy(), ACTIONS, FixedRng(ints=[2, 5, 5]))
    combat.play_round("guard")
    assert (hero.hp, npc.hp) == (17, 25)


def test_ko_npc_never_targeted():
    hero = make_hero()
    ko = NPC("Max", "Mage", 0, 50)
    combat = Combat(hero, [ko], make_enemy(), ACTIONS, FixedRng(ints=[3, 5]))
    combat.play_round("attack")
    assert hero.hp == 15
    assert ko.hp == 0


def test_unknown_role_does_nothing():
    hero = make_hero()
    npc = NPC("Bob", "Bard", 10, 50)
    log = Combat(hero, [npc], make_enemy(), ACTIONS, FixedRng()).play_round("attack")
    assert "Bob does nothing." in log


def test_mage_normal_cast_hits_enemy():
    hero = make_hero()
    combat = Combat(hero, [mage()], make_enemy(), ACTIONS, FixedRng(ints=[3, 100, 5, 100, 100, 5]))
    log = combat.play_round("attack")
    assert "Max uses Fireball on Orc for 5 damage." in log
    assert combat.enemy.hp == 20 - 3 - 5


def test_mage_trips_and_does_nothing():
    hero = make_hero()
    combat = Combat(hero, [mage()], make_enemy(), ACTIONS, FixedRng(ints=[3, 10, 5]))
    log = combat.play_round("attack")
    assert "Max trips over their own feet and does nothing!" in log
    assert combat.enemy.hp == 20 - 3


def test_mage_trip_boundary_just_above_chance_does_not_trip():
    combat = Combat(make_hero(), [mage()], make_enemy(), ACTIONS, FixedRng(ints=[3, 11, 5, 100, 100]))
    log = combat.play_round("attack")
    assert not any("trips" in line for line in log)


def test_mage_misses_spell():
    combat = Combat(make_hero(), [mage()], make_enemy(), ACTIONS, FixedRng(ints=[3, 100, 5, 100, 20, 5]))
    log = combat.play_round("attack")
    assert "Max uses Fireball on Orc but misses!" in log
    assert combat.enemy.hp == 20 - 3


def test_mage_friendly_fire_hits_random_other_party_member():
    hero = make_hero()
    diana = NPC("Diana", "Warrior", 30, 50)
    combat = Combat(
        hero,
        [mage(), diana],
        make_enemy(hp=100),
        ACTIONS,
        FixedRng(ints=[3, 100, 5, 5, 2, 5], choices=[0, 1, 0, 0]),
    )
    log = combat.play_round("attack")
    assert "Max uses Fireball, but it goes wrong and hits Diana for 5 damage!" in log
    assert diana.hp == 25
    assert combat.enemy.hp == 100 - 3 - 2


def test_mage_friendly_fire_never_targets_himself():
    for index in range(2):
        hero = make_hero()
        max_, diana = mage(), NPC("Diana", "Warrior", 30, 50)
        combat = Combat(hero, [max_, diana], make_enemy(hp=100), ACTIONS,
                        FixedRng(ints=[3, 100, 5, 5], choices=[0, index, 0, 0, 1]))
        combat.play_round("attack")
        assert max_.hp == 15


def test_friendly_fire_can_knock_out_hero_and_loses():
    hero = make_hero(hp=4)
    combat = Combat(hero, [mage()], make_enemy(hp=100), ACTIONS, FixedRng(ints=[3, 100, 5, 5], choices=[0, 0]))
    log = combat.play_round("attack")
    assert "Hero is knocked out..." in log
    assert combat.result == "lost"
    assert not any(line.startswith("Orc uses") for line in log)


def test_friendly_fire_can_knock_out_npc():
    hero = make_hero()
    weak = NPC("Diana", "Warrior", 3, 50)
    combat = Combat(hero, [mage(), weak], make_enemy(hp=100), ACTIONS,
                    FixedRng(ints=[3, 100, 5, 5], choices=[0, 1]))
    log = combat.play_round("attack")
    assert "Diana is knocked out!" in log
    assert combat.result is None


def test_cleric_heals_one_random_wounded_member_by_one_hp():
    hero = make_hero(hp=10)
    diana = NPC("Diana", "Warrior", 30, 50)
    diana.take_damage(10)
    luca = NPC("Luca", "Cleric", 10, 50)
    combat = Combat(hero, [diana, luca], make_enemy(hp=100), ACTIONS,
                    FixedRng(ints=[3, 2, 1, 1, 5], choices=[0, 1, 0, 0, 1]))
    combat.round_number = 3
    log = combat.play_round("attack")
    assert "Luca uses Healing Light on Diana and restores 1 HP." in log
    assert any(line.startswith("Luca uses Staff Strike on Orc for") for line in log)
    assert diana.hp == 21


def test_cleric_skips_healing_when_nobody_is_wounded_and_never_overheals():
    hero = make_hero()
    luca = NPC("Luca", "Cleric", 10, 50)
    combat = Combat(hero, [luca], make_enemy(hp=100), ACTIONS, FixedRng(ints=[3, 1, 5]))
    combat.round_number = 3
    log = combat.play_round("attack")
    assert "Luca uses Healing Light, but nobody needs healing." in log
    assert luca.hp <= luca.max_hp


def run_cleric_rounds(rounds):
    hero = make_hero(hp=1)
    hero.max_hp = 20
    luca = NPC("Luca", "Cleric", 10, 50)
    combat = Combat(hero, [luca], make_enemy(hp=1000, low=1, high=1), ACTIONS, FixedRng())
    combat.hero.hp = 20
    healed_rounds = []
    for _ in range(rounds):
        round_played = combat.round_number
        log = combat.play_round("guard")
        if any("Healing Light" in line for line in log):
            healed_rounds.append(round_played)
    return healed_rounds, combat


def test_cleric_only_uses_healing_light_every_three_rounds():
    healed, _ = run_cleric_rounds(7)
    assert healed == [3, 6]


def test_cleric_still_attacks_with_staff_every_round():
    hero = make_hero()
    luca = NPC("Luca", "Cleric", 10, 50)
    combat = Combat(hero, [luca], make_enemy(hp=1000, low=1, high=1), ACTIONS, FixedRng())
    for expected_round in (1, 2, 3, 4):
        assert combat.round_number == expected_round
        log = combat.play_round("guard")
        assert any(line.startswith("Luca uses Staff Strike") for line in log)


def test_cleric_heals_and_attacks_in_same_turn_with_low_damage():
    hero = make_hero(hp=10)
    luca = NPC("Luca", "Cleric", 10, 50)
    combat = Combat(hero, [luca], make_enemy(hp=100), ACTIONS, FixedRng(ints=[3, 1, 2]))
    combat.round_number = 3
    log = combat.play_round("attack")
    heal_index = next(i for i, line in enumerate(log) if "Healing Light" in line)
    strike_index = next(i for i, line in enumerate(log) if "Staff Strike" in line)
    assert heal_index < strike_index
    assert combat.enemy.hp == 100 - 3 - 2


def test_combat_ends_mid_round_when_enemy_dies():
    hero = make_hero()
    team = [NPC("Diana", "Warrior", 30, 50), NPC("Luca", "Cleric", 10, 50)]
    combat = Combat(hero, team, make_enemy(hp=6), ACTIONS, FixedRng(ints=[4, 2]))
    log = combat.play_round("attack")
    assert combat.result == "won"
    assert "Orc is defeated!" in log
    assert not any("Luca" in line or line.startswith("Orc uses") for line in log)


def test_hero_kills_enemy_skips_everything():
    hero = make_hero()
    team = [NPC("Diana", "Warrior", 30, 50)]
    log = Combat(hero, team, make_enemy(hp=3), ACTIONS, FixedRng(ints=[4])).play_round("attack")
    assert log[-2:] == ["Orc is defeated!", "You gain 10 EXP."]
    assert len(log) == 3


def test_level_up_line():
    hero = make_hero()
    log = Combat(hero, [], make_enemy(hp=3, exp=100), ACTIONS, FixedRng(ints=[4])).play_round("attack")
    assert "Level up! You are now level 2." in log


def test_level_up_reports_max_hp_increase():
    hero = make_hero()
    hero.max_hp = 20
    log = Combat(hero, [], make_enemy(hp=3, exp=100), ACTIONS, FixedRng(ints=[4])).play_round("attack")
    assert "Max HP increased from 20 to 25." in log
    assert hero.max_hp == 25


def test_no_level_up_line_without_level_up():
    hero = make_hero()
    log = Combat(hero, [], make_enemy(hp=3, exp=10), ACTIONS, FixedRng(ints=[4])).play_round("attack")
    assert not any("Level up" in line for line in log)


def test_hero_ko_loses():
    hero = make_hero(hp=5)
    combat = Combat(hero, [], make_enemy(), ACTIONS, FixedRng(ints=[4, 5]))
    log = combat.play_round("attack")
    assert combat.result == "lost"
    assert log[-1] == "Hero is knocked out..."


def test_npc_knocked_out_log():
    hero = make_hero()
    npc = NPC("Diana", "Warrior", 5, 50)
    combat = Combat(hero, [npc], make_enemy(hp=100), ACTIONS, FixedRng(ints=[3, 2, 5, 5]))
    log = combat.play_round("attack")
    assert log[-1] == "Diana is knocked out!"
    assert combat.result is None


def aoe_enemy(low=2, high=4):
    return Enemy("Dragon", True, 100, 10,
                 [{"name": "Roar", "aoe": True, "damage": {"min": low, "max": high}}])


def test_enemy_always_hurts_hero_plus_one_random_party_member():
    hero = make_hero()
    team = [NPC("Diana", "Warrior", 30, 50), NPC("Furkan", "Thief", 20, 50)]
    for index, hurt, spared in [(0, team[0], team[1]), (1, team[1], team[0])]:
        hero.hp = 20
        hurt.hp = hurt.max_hp
        spared.hp = spared.max_hp
        combat = Combat(hero, team, make_enemy(hp=100), ACTIONS,
                        FixedRng(ints=[3, 2, 5, 5], choices=[0, 0, index]))
        combat.play_round("attack")
        assert hero.hp == 15
        assert hurt.hp == hurt.max_hp - 5
        assert spared.hp == spared.max_hp


def test_single_target_attack_with_no_living_npcs_only_hits_hero():
    hero = make_hero()
    ko = NPC("Diana", "Warrior", 0, 50)
    log = Combat(hero, [ko], make_enemy(hp=100), ACTIONS, FixedRng(ints=[3, 5])).play_round("attack")
    assert [line for line in log if "takes" in line] == ["Hero takes 5 damage."]


def test_aoe_attack_hurts_hero_and_every_living_npc():
    hero = make_hero()
    team = [NPC("Diana", "Warrior", 30, 50), NPC("Furkan", "Thief", 20, 50), NPC("Max", "Mage", 0, 50)]
    log = Combat(hero, team, aoe_enemy(), ACTIONS, FixedRng(ints=[3, 2, 3, 4, 2])).play_round("attack")
    assert "Dragon uses Roar on the whole party!" in log
    takes = [line for line in log if "takes" in line]
    assert takes == ["Hero takes 3 damage.", "Diana takes 4 damage.", "Furkan takes 2 damage."]
    assert team[2].hp == 0


def test_aoe_attack_guard_only_halves_the_heros_damage():
    hero = make_hero()
    npc = NPC("Diana", "Warrior", 30, 50)
    Combat(hero, [npc], aoe_enemy(low=4, high=4), ACTIONS, FixedRng(ints=[2, 4, 4])).play_round("guard")
    assert (hero.hp, npc.hp) == (18, 26)


def test_aoe_attack_can_knock_out_hero_and_npcs():
    hero = make_hero(hp=2)
    npc = NPC("Diana", "Warrior", 3, 50)
    combat = Combat(hero, [npc], aoe_enemy(low=5, high=5), ACTIONS, FixedRng(ints=[2, 5, 5]))
    log = combat.play_round("guard")
    assert "Diana is knocked out!" in log or "Hero is knocked out..." in log
    assert combat.result == "lost"


def test_dodge_success_avoids_all_damage_for_the_whole_party():
    hero = make_hero()
    diana = NPC("Diana", "Warrior", 30, 50)
    seen = []
    combat = Combat(hero, [diana], make_enemy(), ACTIONS, FixedRng(ints=[3, 2]),
                    dodge_fn=lambda enemy, attack: seen.append((enemy, attack)) or 0)
    log = combat.play_round("attack")
    assert log[-1] == "Orc uses Club, but the party dodges it!"
    assert (hero.hp, diana.hp) == (20, 30)
    assert seen == [("Orc", "Club")]


def test_dodge_failure_hurts_hero_and_a_party_member():
    hero = make_hero()
    diana = NPC("Diana", "Warrior", 30, 50)
    combat = Combat(hero, [diana], make_enemy(low=4, high=5), ACTIONS, FixedRng(ints=[3, 2, 5, 4]),
                    dodge_fn=lambda *_: 2)
    log = combat.play_round("attack")
    assert log[-3:] == ["Orc uses Club!", "Hero takes 5 damage.", "Diana takes 4 damage."]


def test_dodge_is_asked_once_per_attack_even_when_hitting_everyone():
    hero = make_hero()
    team = [NPC("Diana", "Warrior", 30, 50), NPC("Furkan", "Thief", 20, 50)]
    calls = []
    combat = Combat(hero, team, aoe_enemy(), ACTIONS, FixedRng(),
                    dodge_fn=lambda *_: calls.append(1) or 1)
    combat.play_round("attack")
    assert calls == [1]


def test_failed_dodge_while_guarding_still_halves():
    hero = make_hero()
    combat = Combat(hero, [], make_enemy(), ACTIONS, FixedRng(ints=[5]), dodge_fn=lambda *_: 1)
    combat.play_round("guard")
    assert hero.hp == 17


def test_no_dodge_function_means_no_dodge_attempt():
    hero = make_hero()
    Combat(hero, [], make_enemy(), ACTIONS, FixedRng(ints=[3, 5])).play_round("attack")
    assert hero.hp == 15


@pytest.mark.parametrize("roll, expected", [(1, 0), (25, 0), (26, 1), (100, 1)])
def test_chance_dodge_thresholds(roll, expected):
    assert chance_dodge(FixedRng(ints=[roll]), 25)("Orc", "Club") == expected


def test_round_number_starts_at_one_and_counts_unfinished_rounds():
    combat = Combat(make_hero(), [], make_enemy(hp=100), ACTIONS, FixedRng())
    assert combat.round_number == 1
    combat.play_round("attack")
    assert combat.round_number == 2
    combat.play_round("guard")
    assert combat.round_number == 3


def test_round_number_stays_when_combat_finishes():
    combat = Combat(make_hero(), [], make_enemy(hp=1), ACTIONS, FixedRng(ints=[3]))
    combat.play_round("attack")
    assert (combat.result, combat.round_number) == ("won", 1)


def test_invalid_action_raises():
    combat = Combat(make_hero(), [], make_enemy(), ACTIONS, FixedRng())
    with pytest.raises(ValueError):
        combat.play_round("dance")
    assert combat.round_number == 1


def test_play_after_finish_raises():
    combat = Combat(make_hero(), [], make_enemy(hp=1), ACTIONS, FixedRng(ints=[3]))
    combat.play_round("attack")
    with pytest.raises(RuntimeError):
        combat.play_round("attack")


def test_default_rng_created():
    combat = Combat(make_hero(), [], make_enemy(), ACTIONS)
    assert isinstance(combat.rng, random.Random)


def test_thief_attacks_always_weaker_than_warrior_attacks():
    actions = load_npc_actions()
    def average(action):
        return (action["amount"]["min"] + action["amount"]["max"]) / 2

    thief_best = max(average(a) for a in actions["Thief"]["actions"])
    warrior_worst = min(average(a) for a in actions["Warrior"]["actions"])
    assert thief_best < warrior_worst


def test_cleric_staff_is_low_damage_and_warrior_has_several_attacks():
    actions = load_npc_actions()
    assert max(a["amount"]["max"] for a in actions["Cleric"]["actions"]) <= 2
    assert len({a["name"] for a in actions["Warrior"]["actions"]}) >= 3
    assert len({a["name"] for a in actions["Thief"]["actions"]}) >= 3


@pytest.mark.parametrize("seed", range(20))
def test_full_simulation_against_cave_goblin_terminates_and_reports_everyone(seed):
    rng = random.Random(seed)
    hero = Player("Hero", 20, 1, 0)
    team = create_team()
    combat = Combat(hero, team, create_enemy("cave_goblin"), load_npc_actions(), rng,
                    dodge_fn=chance_dodge(rng))
    for _ in range(200):
        if combat.result:
            break
        log = combat.play_round(rng.choice(["attack", "guard"]))
        if combat.result is None:
            for npc in team:
                assert any(line.startswith(npc.name) for line in log)
    assert combat.result in ("won", "lost")
    assert combat.round_number <= 200
