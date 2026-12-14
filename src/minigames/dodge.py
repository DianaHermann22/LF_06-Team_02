import curses
import random
import time
from dataclasses import dataclass


@dataclass
class Attack:
    # Direction the attack travels: "left", "right", "up", or "down"
    direction: str
    # Turns between attacks
    frequency: int
    # Cells an attack travels per turn
    speed: int = 1
    # Starting edge: "auto", "left", "right", "top", or "bottom"
    origin: str = "auto"
    # Row (left/right attacks) or column (up/down attacks): "center" or "random"
    lane: str = "center"


DIRECTIONS = {
    "left": (0, -1),
    "right": (0, 1),
    "up": (-1, 0),
    "down": (1, 0),
}

ARROW_KEYS = {
    curses.KEY_LEFT: "left",
    curses.KEY_RIGHT: "right",
    curses.KEY_UP: "up",
    curses.KEY_DOWN: "down",
}

# Shield glyphs facing left, right, up, and down.
SHIELD_GLYPHS = {
    "left": "﹝",
    "right": "﹞",
    "up": "︹",
    "down": "︺",
}


def _attack_spawn_position(rows, cols, direction, origin, lane="center", rng=random):
    """Return the starting cell for an attack."""
    if lane not in ("center", "random"):
        raise ValueError(f"Invalid attack lane: {lane!r}")
    if origin == "auto":
        if direction == "left":
            origin = "right"
        elif direction == "right":
            origin = "left"
        elif direction == "up":
            origin = "bottom"
        else:
            origin = "top"

    row = rng.randrange(rows) if lane == "random" else rows // 2
    col = rng.randrange(cols) if lane == "random" else cols // 2

    if origin == "left":
        return row, 0
    if origin == "right":
        return row, cols - 1
    if origin == "top":
        return 0, col
    if origin == "bottom":
        return rows - 1, col

    raise ValueError(f"Invalid attack origin: {origin!r}")


def _inside(row, col, rows, cols):
    return 0 <= row < rows and 0 <= col < cols


def _draw(stdscr, rows, cols, player, attacks, shield, turn, hits, allow_quit=True):
    stdscr.erase()
    height, width = stdscr.getmaxyx()

    # Leave room for the border and status text.
    if height < rows + 4 or width < cols + 2:
        stdscr.addstr(0, 0, f"Resize terminal to at least {cols + 2} x {rows + 4}.")
        stdscr.refresh()
        return

    # Border
    stdscr.addstr(0, 0, "█" * (cols + 2))
    for r in range(rows):
        stdscr.addstr(r + 1, 0, "█")
        stdscr.addstr(r + 1, cols + 1, "█")
    stdscr.addstr(rows + 1, 0, "█" * (cols + 2))

    # Attacks
    for attack in attacks:
        r, c = attack["position"]
        if _inside(r, c, rows, cols):
            stdscr.addstr(r + 1, c + 1, "<" if attack["direction"] == "left"
                          else ">" if attack["direction"] == "right"
                          else "^" if attack["direction"] == "up"
                          else "v")

    # Player and shield
    pr, pc = player
    player_glyph = "o"
    if shield:
        player_glyph += SHIELD_GLYPHS[shield]

    stdscr.addstr(pr + 1, pc + 1, player_glyph[:max(1, cols)])

    stdscr.addstr(rows + 2, 0, f"Turn: {turn}  Hits: {hits}")
    hint = "Move with arrow keys. Press Q to finish." if allow_quit else "Move with arrow keys."
    stdscr.addstr(rows + 3, 0, hint)
    stdscr.refresh()


def _play(stdscr, room, attack_pattern, shield=True, duration=30, allow_quit=True):
    rows, cols = room
    if rows < 3 or cols < 3:
        raise ValueError("Room dimensions must be at least 3 x 3.")
    if duration < 1:
        raise ValueError("Duration must be at least 1 turn.")

    for pattern in attack_pattern:
        if pattern.direction not in DIRECTIONS:
            raise ValueError(f"Invalid direction: {pattern.direction!r}")
        if pattern.frequency < 1 or pattern.speed < 1:
            raise ValueError("Attack frequency and speed must be at least 1.")
        if pattern.lane not in ("center", "random"):
            raise ValueError(f"Invalid attack lane: {pattern.lane!r}")

    stdscr.keypad(True)
    stdscr.nodelay(True)
    curses.curs_set(0)

    player = [rows // 2, cols // 2]
    shield_facing = "right"
    attacks = []
    hits = 0

    for turn in range(1, duration + 1):
        key = stdscr.getch()

        if key in ARROW_KEYS:
            direction = ARROW_KEYS[key]
            dr, dc = DIRECTIONS[direction]
            nr, nc = player[0] + dr, player[1] + dc
            if _inside(nr, nc, rows, cols):
                player[:] = [nr, nc]
            shield_facing = direction
        elif allow_quit and key in (ord("q"), ord("Q")):
            break

        # Spawn attacks according to each pattern's frequency.
        for pattern in attack_pattern:
            if turn % pattern.frequency == 0:
                position = _attack_spawn_position(
                    rows, cols, pattern.direction, pattern.origin, pattern.lane
                )
                attacks.append({
                    "position": list(position),
                    "direction": pattern.direction,
                    "speed": pattern.speed,
                })

        # Move each attack. An attack is blocked only if it reaches the player
        # while moving toward the side the shield faces.
        remaining = []
        for attack in attacks:
            dr, dc = DIRECTIONS[attack["direction"]]
            blocked = False

            for _ in range(attack["speed"]):
                r, c = attack["position"]
                nr, nc = r + dr, c + dc

                if not _inside(nr, nc, rows, cols):
                    break

                attack["position"] = [nr, nc]

                if attack["position"] == player:
                    coming_from = {
                        "left": "right",
                        "right": "left",
                        "up": "down",
                        "down": "up",
                    }[attack["direction"]]

                    if shield and shield_facing == coming_from:
                        blocked = True
                    else:
                        hits += 1
                    break

            else:
                # Keep an attack if it has not left the room or hit the player.
                remaining.append(attack)
                continue

            # The attack was blocked, hit the player, or left the room.
            # In each case, it is removed.

        attacks = remaining
        _draw(stdscr, rows, cols, player, attacks, shield_facing if shield else None,
              turn, hits, allow_quit)
        time.sleep(0.15)

    return hits


def play_attack_minigame(
    room=(5, 14),
    attack_pattern=None,
    shield=True,
    duration=30,
    allow_quit=True,
):
    """
    Run the minigame and return the number of hits taken.

    With allow_quit=False the player cannot end the minigame early.

    Example attack pattern:
        [
            Attack(direction="left", frequency=3, speed=1),
            Attack(direction="down", frequency=6, speed=2),
        ]
    """
    if attack_pattern is None:
        attack_pattern = [
            Attack(direction="left", frequency=3, speed=1),
        ]

    return curses.wrapper(
        _play, room, attack_pattern, shield, duration, allow_quit
    )


if __name__ == "__main__":
    hits = play_attack_minigame(
        room=(5, 14),
        attack_pattern=[
            Attack(direction="left", frequency=3, speed=1, lane="random"),
            Attack(direction="down", frequency=7, speed=2, lane="random"),
        ],
        shield=True,
        duration=30,
    )
    print(f"You took {hits} hit(s).")