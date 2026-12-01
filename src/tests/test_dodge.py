import random

import pytest

dodge = pytest.importorskip("src.minigames.dodge")


def test_center_lane_is_default_and_unchanged():
    assert dodge.Attack("left", 3).lane == "center"
    assert dodge._attack_spawn_position(7, 18, "left", "auto") == (3, 17)
    assert dodge._attack_spawn_position(7, 18, "down", "auto") == (0, 9)


@pytest.mark.parametrize("direction", ["left", "right"])
def test_random_lane_varies_the_row_for_horizontal_attacks(direction):
    rng = random.Random(1)
    positions = {dodge._attack_spawn_position(7, 18, direction, "auto", "random", rng) for _ in range(200)}
    assert {r for r, _ in positions} == set(range(7))
    assert len({c for _, c in positions}) == 1


@pytest.mark.parametrize("direction", ["up", "down"])
def test_random_lane_varies_the_column_for_vertical_attacks(direction):
    rng = random.Random(1)
    positions = {dodge._attack_spawn_position(7, 18, direction, "auto", "random", rng) for _ in range(300)}
    assert {c for _, c in positions} == set(range(18))
    assert len({r for r, _ in positions}) == 1


def test_invalid_lane_is_rejected():
    with pytest.raises(ValueError):
        dodge._attack_spawn_position(7, 18, "left", "auto", "diagonal")
    with pytest.raises(ValueError):
        dodge._play(None, (7, 18), [dodge.Attack("left", 3, lane="diagonal")])


class FakeScreen:
    def __init__(self, keys):
        self.keys = list(keys)
        self.drawn = []

    def keypad(self, *_):
        pass

    def nodelay(self, *_):
        pass

    def getch(self):
        return self.keys.pop(0) if self.keys else -1

    def erase(self):
        pass

    def getmaxyx(self):
        return 50, 200

    def addstr(self, *args):
        self.drawn.append(args[-1])

    def refresh(self):
        pass


def run_play(monkeypatch, keys, allow_quit):
    monkeypatch.setattr(dodge.curses, "curs_set", lambda _: None)
    monkeypatch.setattr(dodge.time, "sleep", lambda _: None)
    screen = FakeScreen(keys)
    pattern = [dodge.Attack("left", 3)]
    dodge._play(screen, (5, 14), pattern, True, 10, allow_quit)
    return screen


def turns_drawn(screen):
    return sum(1 for text in screen.drawn if str(text).startswith("Turn:"))


def test_q_ends_the_minigame_early_by_default(monkeypatch):
    screen = run_play(monkeypatch, [ord("q")], allow_quit=True)
    assert turns_drawn(screen) == 0


def test_q_is_ignored_when_quitting_is_disabled(monkeypatch):
    screen = run_play(monkeypatch, [ord("q"), ord("Q")] * 5, allow_quit=False)
    assert turns_drawn(screen) == 10


def test_quit_hint_is_hidden_when_quitting_is_disabled(monkeypatch):
    shown = run_play(monkeypatch, [], allow_quit=True).drawn
    hidden = run_play(monkeypatch, [], allow_quit=False).drawn
    assert any("Press Q" in str(t) for t in shown)
    assert not any("Press Q" in str(t) for t in hidden)


def idle_hits(monkeypatch, seed):
    from src.ui import screens

    monkeypatch.setattr(dodge.curses, "curs_set", lambda _: None)
    monkeypatch.setattr(dodge.time, "sleep", lambda _: None)
    pattern = [
        dodge.Attack(direction, frequency=frequency, speed=speed, lane="random")
        for direction, frequency, speed in screens.DODGE_ATTACKS
    ]
    state = random.getstate()
    random.seed(seed)
    try:
        return dodge._play(
            FakeScreen([]), screens.DODGE_ROOM, pattern, True, screens.DODGE_DURATION, False
        )
    finally:
        random.setstate(state)


def test_fight_dodge_is_easy_but_not_free(monkeypatch):
    results = [idle_hits(monkeypatch, seed) for seed in range(300)]
    no_hit_share = sum(1 for hits in results if hits == 0) / len(results)
    assert 0.5 <= no_hit_share <= 0.9


def test_fight_dodge_pattern_is_valid_and_slow(monkeypatch):
    from src.ui import screens

    assert all(speed == 1 for _, _, speed in screens.DODGE_ATTACKS)
    assert idle_hits(monkeypatch, 0) >= 0
