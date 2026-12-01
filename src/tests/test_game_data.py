import json
from pathlib import Path

DATA = Path(__file__).parent.parent / "data"
TYPES = {"combat", "mini_boss", "boss", "random_event"}


def load(name):
    return json.loads((DATA / name).read_text(encoding="utf-8"))


def is_int(v):
    return isinstance(v, int) and not isinstance(v, bool)


def check_range(r):
    assert is_int(r["min"]) and is_int(r["max"])
    assert 1 <= r["min"] <= r["max"]


def test_levels_contiguous_and_regions():
    levels = load("levels.json")["levels"]
    assert [lv["number"] for lv in levels] == list(range(1, 11))
    for lv in levels:
        assert lv["region"] == (lv["number"] - 1) // 10 + 1


def test_level_types():
    for lv in load("levels.json")["levels"]:
        t = lv["type"]
        if isinstance(t, str):
            assert t in TYPES
        else:
            assert t and set(t) <= TYPES
            assert all(is_int(v) and v > 0 for v in t.values())
            assert sum(t.values()) == 100


def test_game_has_ten_levels_with_events_on_even_levels_and_boss_at_ten():
    by_num = {lv["number"]: lv["type"] for lv in load("levels.json")["levels"]}
    assert len(by_num) == 10
    for n in (2, 4, 6, 8):
        assert by_num[n] == "random_event"
    for n in (1, 3, 5, 7, 9):
        assert by_num[n] == "combat"
    assert by_num[10] == "boss"


def test_level_enemy_pools_exist_and_match_level_type():
    enemies = load("enemies.json")
    for lv in load("levels.json")["levels"]:
        if lv["type"] == "random_event":
            assert "enemies" not in lv
            continue
        assert lv["enemies"]
        for enemy_id in lv["enemies"]:
            assert enemy_id in enemies
            assert enemies[enemy_id]["boss"] == (lv["type"] == "boss")


def test_combat_levels_share_the_full_regular_enemy_pool():
    levels = load("levels.json")["levels"]
    regular = {key for key, enemy in load("enemies.json").items() if not enemy["boss"]}
    assert regular == {"cave_goblin", "potatork", "kobold"}
    for lv in levels:
        if lv["type"] == "combat":
            assert set(lv["enemies"]) == regular


def test_boss_level_is_followed_by_a_party_dialogue_that_exists():
    levels = load("levels.json")["levels"]
    dialogues = load("dialogues.json")
    assert [lv["number"] for lv in levels if "dialogue" in lv] == [10]
    ref = levels[-1]["dialogue"]
    conversation = dialogues[ref["npc"]][ref["conversation"]]
    nodes = conversation["nodes"]
    assert conversation["start"] in nodes
    speakers = set()
    for node in nodes.values():
        speakers.add(node["speaker"])
        for choice in node["choices"]:
            assert choice["next"] in nodes
    assert speakers == {"Max", "Luca", "Diana", "Furkan"}
    assert any(not node["choices"] for node in nodes.values())


def test_event_levels_can_draw_from_events_json():
    assert len(load("events.json")) >= 4


def test_new_enemies_use_the_standard_format():
    enemies = load("enemies.json")
    expected = {"potatork": ("Potatork", 18), "kobold": ("Croc Kobold", 24)}
    for key, (name, hp) in expected.items():
        enemy = enemies[key]
        assert (enemy["name"], enemy["hp"], enemy["boss"]) == (name, hp, False)
        assert set(enemy) == {"name", "boss", "hp", "exp", "attacks"}
    assert enemies["cave_tyrant"]["boss"] is True


def test_enemy_schema():
    for enemy in load("enemies.json").values():
        assert isinstance(enemy["name"], str)
        assert isinstance(enemy["boss"], bool)
        assert is_int(enemy["hp"]) and enemy["hp"] > 0
        assert is_int(enemy["exp"]) and enemy["exp"] >= 0
        assert enemy["attacks"]
        for atk in enemy["attacks"]:
            check_range(atk["damage"])
            assert isinstance(atk.get("aoe", False), bool)


def test_npc_actions():
    actions = load("npc_actions.json")
    for role in ("Mage", "Cleric", "Warrior", "Thief"):
        assert role in actions
        profile = actions[role]
        assert profile["actions"]
        for act in profile["actions"]:
            assert act["type"] == "damage"
            check_range(act["amount"])
            assert 0 <= act.get("miss_chance", 0) <= 100
        for effect in profile.get("periodic", []):
            assert effect["type"] == "heal"
            check_range(effect["amount"])
            assert is_int(effect["every"]) and effect["every"] >= 1
        for chance in profile.get("mishaps", {}).values():
            assert is_int(chance) and 0 <= chance <= 100


def test_npc_roles_match_their_fighting_style():
    actions = load("npc_actions.json")
    assert set(actions["Mage"]["mishaps"]) == {"trip", "friendly_fire"}
    assert len(actions["Mage"]["actions"]) > 1
    assert all(a.get("miss_chance", 0) > 0 for a in actions["Mage"]["actions"])
    assert actions["Cleric"]["periodic"][0]["amount"] == {"min": 1, "max": 1}
    assert actions["Cleric"]["periodic"][0]["every"] == 3
    assert "mishaps" not in actions["Warrior"] and "mishaps" not in actions["Thief"]
    def average(action):
        return (action["amount"]["min"] + action["amount"]["max"]) / 2

    thief_best = max(average(a) for a in actions["Thief"]["actions"])
    warrior_worst = min(average(a) for a in actions["Warrior"]["actions"])
    assert thief_best < warrior_worst


def test_endings_keys():
    endings = load("endings.json")
    for key in ("happy_ending", "bittersweet_ending", "mid_ending",
                "neutral_ending", "game_over"):
        assert key in endings


def test_goblin_has_single_target_and_group_attacks():
    attacks = load("enemies.json")["cave_goblin"]["attacks"]
    assert any(a.get("aoe") for a in attacks)
    assert any(not a.get("aoe") for a in attacks)
