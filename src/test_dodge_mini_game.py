
import curses
import random
import time

WIDTH = 16
HEIGHT = 5

PLAYER = "o"
ATTACK = "<"

def draw(stdscr, player_y, attacks, shield=None, message=""):
    stdscr.clear()

    # Top border
    stdscr.addstr(0, 0, "█" * WIDTH)

    # Playfield
    for y in range(1, HEIGHT - 1):
        row = [" "] * (WIDTH - 4)

        # Player
        if y == player_y:
            row[2] = PLAYER

            if shield:
                row[3] = shield

        # Attacks
        for attack_y, attack_x in attacks:
            if attack_y == y and 0 <= attack_x < len(row):
                row[attack_x] = ATTACK

        stdscr.addstr(y, 0, "██")
        stdscr.addstr(y, 2, "".join(row))
        stdscr.addstr(y, WIDTH - 2, "██")

    stdscr.addstr(HEIGHT - 1, 0, "█" * WIDTH)
    stdscr.addstr(HEIGHT + 1, 0, message)
    stdscr.refresh()


def game(stdscr):
    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.keypad(True)

    player_y = 2
    attacks = []
    shield = None
    health = 3

    while health > 0:
        key = stdscr.getch()

        # Movement
        if key == curses.KEY_UP:
            player_y = max(1, player_y - 1)
        elif key == curses.KEY_DOWN:
            player_y = min(HEIGHT - 2, player_y + 1)

        # Shield directions
        if key == ord("a"):
            shield = "﹝"
        elif key == ord("d"):
            shield = "﹞"
        elif key == ord("w"):
            shield = "︹"
        elif key == ord("s"):
            shield = "︺"

        # Spawn attacks
        if random.random() < 0.08:
            attacks.append([
                random.randint(1, HEIGHT - 2),
                WIDTH - 5
            ])

        # Move attacks
        for attack in attacks:
            attack[1] -= 1

        # Collision
        for attack in attacks[:]:
            if attack[1] <= 4:
                if attack[0] == player_y:
                    health -= 1
                attacks.remove(attack)

        draw(
            stdscr,
            player_y,
            attacks,
            shield,
            f"HP: {health} | Arrows: Dodge | WASD: Shield"
        )

        shield = None
        time.sleep(0.08)

    stdscr.nodelay(False)
    stdscr.clear()
    stdscr.addstr(0, 0, "YOU LOST!")
    stdscr.getch()


curses.wrapper(game)

