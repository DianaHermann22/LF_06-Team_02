import pytest

from src.gameplay import enemy as enemy_module
from src.gameplay.enemy import Enemy, create_enemy, load_enemies


def make_enemy():
    return Enemy("Rat", False, 10, 5, [{"name": "Gnaw", "damage": {"min": 1, "max": 2}}])


def test_enemy_initial_state():
    e = make_enemy()
    assert e.max_hp == 10
    assert e.is_alive


def test_take_damage_clamps_and_returns_dealt():
    e = make_enemy()
    assert e.take_damage(4) == 4
    assert e.hp == 6
    assert e.take_damage(100) == 6
    assert e.hp == 0
    assert not e.is_alive


def test_load_enemies_real_file():
    enemies = load_enemies()
    goblin = enemies["cave_goblin"]
    assert goblin.name == "Cave Goblin"
    assert goblin.hp == goblin.max_hp == 30
    assert goblin.attacks


def test_create_enemy_independent_copies():
    a = create_enemy("cave_goblin")
    b = create_enemy("cave_goblin")
    a.take_damage(10)
    a.attacks[0]["name"] = "changed"
    assert b.hp == 30
    assert b.attacks[0]["name"] != "changed"
    assert create_enemy("cave_goblin").hp == 30


def test_create_enemy_unknown_id():
    with pytest.raises(KeyError):
        create_enemy("nope")


def test_enemies_file_monkeypatchable(tmp_path, monkeypatch):
    path = tmp_path / "e.json"
    path.write_text(
        '{"rat": {"name": "Rat", "boss": true, "hp": 3, "exp": 1, "attacks": []}}',
        encoding="utf-8",
    )
    monkeypatch.setattr(enemy_module, "ENEMIES_FILE", path)
    rat = create_enemy("rat")
    assert rat.boss and rat.hp == 3
