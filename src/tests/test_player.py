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
