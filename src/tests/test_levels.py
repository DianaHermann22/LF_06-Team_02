import json
import random

import pytest

from src.gameplay import levels


def make(number, region=1, type_="combat", enemies=("rat",)):
    level = {"number": number, "region": region, "type": type_}
    names = {type_} if isinstance(type_, str) else set(type_)
    if names - {"random_event"}:
        level["enemies"] = list(enemies)
    return level


def test_valid_levels_pass():
    levels.validate_levels([make(1), make(2, 2, {"combat": 50, "boss": 50})])


def test_event_only_level_needs_no_enemies():
    levels.validate_levels([make(1, type_="random_event")])


def test_level_can_have_an_enemy_pool_and_a_dialogue():
    level = {**make(1, enemies=("a", "b", "c")), "dialogue": {"npc": "party", "conversation": "x"}}
    levels.validate_levels([level])


def test_chance_level_with_event_part_still_needs_enemies():
    with pytest.raises(ValueError):
        levels.validate_levels([{"number": 1, "region": 1, "type": {"combat": 90, "random_event": 10}}])


def test_has_enemies():
    assert levels.has_enemies(make(1))
    assert levels.has_enemies(make(1, type_={"combat": 90, "random_event": 10}))
    assert not levels.has_enemies(make(1, type_="random_event"))


@pytest.mark.parametrize(
    "bad",
    [
        [],
        [make(1), make(3)],
        [make(1), make(1)],
        [make(2), make(3)],
        [make(1, region=0)],
        [make(1, region=4)],
        [make(1, type_="nope")],
        [make(1, type_={"combat": 50, "nope": 50})],
        [make(1, type_={"combat": 60, "boss": 30})],
        [make(1, type_={"combat": 100, "boss": 0})],
        [make(1, type_={"combat": 50.0, "boss": 50})],
        [{"number": 1, "region": 1, "type": "combat"}],
        [make(1, enemies=())],
        [{**make(1), "enemies": "rat"}],
        [{**make(1), "enemies": [""]}],
        [{**make(1), "enemies": [3]}],
        [{**make(2, type_="random_event"), "enemies": ["rat"]}],
        [{**make(1), "dialogue": {"npc": "party"}}],
        [{**make(1), "dialogue": {"npc": "", "conversation": "x"}}],
        [{**make(1), "dialogue": {"npc": "a", "conversation": "b", "extra": "c"}}],
        [{**make(1), "dialogue": "party"}],
    ],
)
def test_validate_rejects(bad):
    with pytest.raises(ValueError):
        levels.validate_levels(bad)


def test_load_levels_sorts(tmp_path, monkeypatch):
    path = tmp_path / "levels.json"
    path.write_text(json.dumps({"levels": [make(2), make(1)]}), encoding="utf-8")
    monkeypatch.setattr(levels, "LEVELS_FILE", path)
    assert [l["number"] for l in levels.load_levels()] == [1, 2]


def test_load_levels_validates(tmp_path, monkeypatch):
    path = tmp_path / "levels.json"
    path.write_text(json.dumps({"levels": [make(2)]}), encoding="utf-8")
    monkeypatch.setattr(levels, "LEVELS_FILE", path)
    with pytest.raises(ValueError):
        levels.load_levels()


def test_get_level():
    data = [make(1), make(2)]
    assert levels.get_level(data, 2) is data[1]
    assert levels.get_level(data, 3) is None
    assert levels.get_level(data, 0) is None


def test_string_type_passthrough():
    assert levels.resolve_level_type(make(1, type_="boss"), random.Random(0)) == "boss"


def test_chance_is_deterministic():
    level = make(1, type_={"combat": 50, "random_event": 50})
    a = [levels.resolve_level_type(level, random.Random(5)) for _ in range(5)]
    b = [levels.resolve_level_type(level, random.Random(5)) for _ in range(5)]
    assert a == b
    assert set(a) <= set(levels.LEVEL_TYPES)


def test_distribution():
    level = make(1, type_={"combat": 90, "random_event": 10})
    rng = random.Random(42)
    results = [levels.resolve_level_type(level, rng) for _ in range(10000)]
    assert 0.87 <= results.count("combat") / 10000 <= 0.93


def test_zero_share_never_yields():
    level = {"number": 1, "region": 1, "enemies": ["x"], "type": {"combat": 100, "boss": 0}}
    rng = random.Random(1)
    assert {levels.resolve_level_type(level, rng) for _ in range(1000)} == {"combat"}
