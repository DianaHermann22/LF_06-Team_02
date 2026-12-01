from src.gameplay.player import Player


def test_exp_needed_grows_with_level():
    assert [Player("H", 10, lvl, 0).exp_to_next for lvl in (1, 2, 3)] == [100, 200, 300]


def test_gain_exp_below_requirement_keeps_level():
    player = Player("H", 10, 1, 0)
    player.gain_exp(60)
    assert (player.lvl, player.exp) == (1, 60)


def test_gain_exp_levels_up_and_keeps_surplus():
    player = Player("H", 10, 1, 90)
    player.gain_exp(30)
    assert (player.lvl, player.exp) == (2, 20)


def test_gain_exp_can_level_up_multiple_times():
    player = Player("H", 10, 1, 0)
    player.gain_exp(350)
    assert (player.lvl, player.exp) == (3, 50)


def test_exact_requirement_levels_up_with_empty_bar():
    player = Player("H", 10, 1, 0)
    player.gain_exp(100)
    assert (player.lvl, player.exp) == (2, 0)


def test_take_damage_returns_dealt_and_clamps_at_zero():
    player = Player("H", 10, 1, 0)
    assert player.take_damage(4) == 4
    assert player.hp == 6
    assert player.take_damage(50) == 6
    assert player.hp == 0


def test_heal_returns_restored_and_clamps_at_max_hp():
    player = Player("H", 10, 1, 0, max_hp=20)
    assert player.heal(5) == 5
    assert player.hp == 15
    assert player.heal(50) == 5
    assert player.hp == 20


def test_is_alive_flips_at_zero():
    player = Player("H", 10, 1, 0)
    player.take_damage(9)
    assert player.is_alive
    player.take_damage(1)
    assert not player.is_alive


def test_new_player_starts_with_20_max_hp():
    assert Player("H", 20, 1, 0).max_hp == 20


def test_default_max_hp_scales_with_starting_level():
    assert [Player("H", 1, lvl, 0).max_hp for lvl in (1, 2, 5)] == [20, 25, 40]


def test_explicit_max_hp_overrides_default():
    assert Player("H", 10, 3, 0, max_hp=100).max_hp == 100


def test_level_up_raises_max_hp_and_heals_the_same_amount():
    player = Player("H", 12, 1, 0)
    player.gain_exp(100)
    assert (player.lvl, player.max_hp, player.hp) == (2, 25, 17)


def test_level_up_does_not_fully_heal():
    player = Player("H", 1, 1, 0)
    player.gain_exp(100)
    assert player.hp == 6 and player.max_hp == 25


def test_multiple_level_ups_stack_max_hp():
    player = Player("H", 20, 1, 0)
    player.gain_exp(350)
    assert (player.lvl, player.max_hp, player.hp) == (3, 30, 30)


def test_no_level_up_keeps_max_hp():
    player = Player("H", 20, 1, 0)
    player.gain_exp(99)
    assert (player.max_hp, player.hp) == (20, 20)


def test_knocked_out_player_gets_more_max_hp_but_is_not_revived():
    player = Player("H", 0, 1, 0)
    player.gain_exp(100)
    assert (player.max_hp, player.hp) == (25, 0)


def test_heal_never_lowers_hp_above_max():
    player = Player("H", 50, 1, 0)
    assert player.heal(5) == 0
    assert player.hp == 50
