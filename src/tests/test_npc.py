from src.gameplay.npc import NPC


def test_max_hp_equals_initial_hp():
    assert NPC("Max", "Mage", 15, 60).max_hp == 15


def test_take_damage_returns_dealt_and_clamps_at_zero():
    npc = NPC("Max", "Mage", 15, 60)
    assert npc.take_damage(5) == 5
    assert npc.hp == 10
    assert npc.take_damage(50) == 10
    assert npc.hp == 0


def test_heal_returns_restored_and_clamps_at_max_hp():
    npc = NPC("Max", "Mage", 15, 60)
    npc.take_damage(10)
    assert npc.heal(3) == 3
    assert npc.heal(50) == 7
    assert npc.hp == 15


def test_is_alive_flips_at_zero():
    npc = NPC("Max", "Mage", 15, 60)
    npc.take_damage(14)
    assert npc.is_alive
    npc.take_damage(1)
    assert not npc.is_alive
