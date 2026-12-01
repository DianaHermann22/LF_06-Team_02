import random

import pytest

from src.gameplay import items as items_module
from src.gameplay.items import (
    describe_use,
    is_usable,
    item_flags,
    load_items,
    roll_loot,
    use_item,
)
from src.gameplay.player import Player


class FixedRandom:
    def __init__(self, value):
        self.value = value

    def random(self):
        return self.value


@pytest.fixture
def items():
    return load_items()


def hero(hp=10):
    return Player("Hero", hp, 1, 0, max_hp=20)


def test_real_items_are_well_formed(items):
    for item in items.values():
        assert item["rarity"] in items_module.RARITY_WEIGHTS
        assert item["use_effect"]["type"] in {"heal", "ward", "equip", "flag", "random_brew"}
        assert item["name"] and item["description"] and item["effect"]


def test_items_file_is_monkeypatchable(tmp_path, monkeypatch):
    path = tmp_path / "items.json"
    path.write_text("{}", encoding="utf-8")
    monkeypatch.setattr(items_module, "ITEMS_FILE", path)
    assert load_items() == {}


def test_roll_loot_returns_requested_amount_of_known_items(items):
    found = roll_loot(items, 3, random.Random(1))
    assert len(found) == 3 and all(item_id in items for item_id in found)
    assert roll_loot(items, 0, random.Random(1)) == []


def test_roll_loot_is_deterministic_for_a_seed(items):
    assert roll_loot(items, 5, random.Random(7)) == roll_loot(items, 5, random.Random(7))


def test_roll_loot_favours_common_items_over_rare_ones(items):
    found = roll_loot(items, 6000, random.Random(3))
    by_rarity = {"common": 0, "uncommon": 0, "rare": 0}
    for item_id in found:
        by_rarity[items[item_id]["rarity"]] += 1
    common_ids = sum(1 for i in items.values() if i["rarity"] == "common")
    rare_ids = sum(1 for i in items.values() if i["rarity"] == "rare")
    assert by_rarity["common"] / common_ids > by_rarity["rare"] / rare_ids


def test_item_flags_come_from_owned_items(items):
    player = hero()
    assert item_flags(player, items) == set()
    player.add_item("old_dungeon_map")
    player.add_item("furkans_lockpick")
    player.add_item("healing_potion")
    player.inventory["mystery_item"] = 1
    assert item_flags(player, items) == {"map_read", "lockpick_ready"}


def test_usable_and_notes(items):
    assert is_usable(items["healing_potion"]) and is_usable(items["maxs_dizzying_brew"])
    assert not is_usable(items["old_dungeon_map"]) and not is_usable(items["smoke_bomb"])
    assert "automatically" in describe_use(items["old_dungeon_map"])
    assert "Cannot be used yet" in describe_use(items["smoke_bomb"])
    assert describe_use(items["healing_potion"]) == ""


def test_healing_potion_heals_and_is_consumed(items):
    player = hero(hp=5)
    player.add_item("healing_potion", 2)
    used, lines = use_item(player, "healing_potion", items, random.Random(1))
    assert used and player.hp == 15 and player.inventory == {"healing_potion": 1}
    assert "recover 10 HP" in lines[0]


def test_heal_is_capped_at_max_hp_and_reports_real_amount(items):
    player = hero(hp=18)
    player.add_item("healing_potion")
    _, lines = use_item(player, "healing_potion", items, random.Random(1))
    assert player.hp == 20 and "recover 2 HP" in lines[0]


def test_healing_at_full_health_keeps_the_item(items):
    player = hero(hp=20)
    player.add_item("bandage_roll")
    used, lines = use_item(player, "bandage_roll", items, random.Random(1))
    assert not used and player.inventory == {"bandage_roll": 1}
    assert "full health" in lines[0]


def test_brew_good_roll_heals(items):
    player = hero(hp=10)
    player.add_item("maxs_dizzying_brew")
    used, lines = use_item(player, "maxs_dizzying_brew", items, FixedRandom(0.1))
    assert used and player.hp == 15 and not player.inventory
    assert "recover 5 HP" in lines[0]


def test_brew_bad_roll_hurts(items):
    player = hero(hp=10)
    player.add_item("maxs_dizzying_brew")
    _, lines = use_item(player, "maxs_dizzying_brew", items, FixedRandom(0.9))
    assert player.hp == 8 and "lose 2 HP" in lines[0] and not player.inventory


def test_fire_brew_good_roll_does_nothing_and_bad_roll_burns(items):
    good, bad = hero(hp=10), hero(hp=10)
    good.add_item("maxs_fire_brew")
    bad.add_item("maxs_fire_brew")
    _, good_lines = use_item(good, "maxs_fire_brew", items, FixedRandom(0.1))
    use_item(bad, "maxs_fire_brew", items, FixedRandom(0.9))
    assert good.hp == 10 and "nothing bad happens" in good_lines[0]
    assert bad.hp == 5


@pytest.mark.parametrize("hp, expected", [(1, 1), (2, 1), (3, 1), (4, 2)])
def test_brew_damage_never_kills_the_hero(items, hp, expected):
    player = hero(hp=hp)
    player.add_item("maxs_dizzying_brew")
    use_item(player, "maxs_dizzying_brew", items, FixedRandom(0.99))
    assert player.hp == expected
    assert player.is_alive


def test_unusable_or_missing_items_raise(items):
    player = hero()
    player.add_item("old_dungeon_map")
    with pytest.raises(ValueError):
        use_item(player, "old_dungeon_map", items, random.Random(1))
    with pytest.raises(ValueError):
        use_item(player, "healing_potion", items, random.Random(1))
