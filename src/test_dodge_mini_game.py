
import curses
import random
import time

# ==========================================
# CONFIGURATION
# ==========================================

ROOM_WIDTH = 30
ROOM_HEIGHT = 12

PLAYER_START_X = ROOM_WIDTH // 2
PLAYER_START_Y = ROOM_HEIGHT // 2

PLAYER = "o"
ATTACK = "<"

BORDER_HORIZONTAL = "#"
BORDER_VERTICAL = "|"

ATTACK_SPAWN_CHANCE = 0.08
GAME_SPEED = 0.08

STARTING_HEALTH = 3

# ==========================================
# DRAWING
# ==========================================

def draw(stdscr, player_x, player_y, attacks, health):
    stdscr.clear()

    max_y, max_x = stdscr.getmaxyx()

    # Check terminal dimensions
    required_width = ROOM_WIDTH + 2
    required_height = ROOM_HEIGHT + 5

    if max_x < required_width or max_y < required_height:
        stdscr.addstr(0, 0, "Terminal too small!")
        stdscr.addstr(1, 0, f"Required: {required_width}x{required_height}")
        stdscr.addstr(2, 0, f"Current: {max_x}x{max_y}")
        stdscr.refresh()
        return False

    # Top border
    stdscr.addstr(
        0, 0,
        BORDER_HORIZONTAL * (ROOM_WIDTH + 2)
    )

    # Room
    for y in range(ROOM_HEIGHT):

        row = [" "] * ROOM_WIDTH

        # Player
        if y == player_y:
            row[player_x] = PLAYER

        # Attacks
        for attack_x, attack_y in attacks:
            if attack_y == y and 0 <= attack_x < ROOM_WIDTH:
                row[attack_x] = ATTACK

        stdscr.addstr(y + 1, 0, BORDER_VERTICAL)
        stdscr.addstr(y + 1, 1, "".join(row))
        stdscr.addstr(y + 1, ROOM_WIDTH + 1, BORDER_VERTICAL)

    # Bottom border
    stdscr.addstr(
        ROOM_HEIGHT + 1,
        0,
        BORDER_HORIZONTAL * (ROOM_WIDTH + 2)
    )

    # Status
    stdscr.addstr(
        ROOM_HEIGHT + 3,
        0,
        f"HP: {health} | Arrows: Move | Q: Quit"
    )

    stdscr.refresh()
    return True


# ==========================================
# GAME LOGIC
# ==========================================

def game(stdscr):

    curses.curs_set(0)
    stdscr.nodelay(True)
    stdscr.keypad(True)

    player_x = PLAYER_START_X
    player_y = PLAYER_START_Y

    attacks = []
    health = STARTING_HEALTH

    while health > 0:

        key = stdscr.getch()

        # ----------------------------------
        # Player movement
        # ----------------------------------

        if key == curses.KEY_UP:
            player_y -= 1

        elif key == curses.KEY_DOWN:
            player_y += 1

        elif key == curses.KEY_LEFT:
            player_x -= 1

        elif key == curses.KEY_RIGHT:
            player_x += 1

        elif key in (ord("q"), ord("Q")):
            break

        # Keep player inside room
        player_x = max(0, min(ROOM_WIDTH - 1, player_x))
        player_y = max(0, min(ROOM_HEIGHT - 1, player_y))

        # ----------------------------------
        # Spawn attacks
        # ----------------------------------

        if random.random() < ATTACK_SPAWN_CHANCE:

            attack_y = random.randint(0, ROOM_HEIGHT - 1)

            attacks.append([
                ROOM_WIDTH - 1,
                attack_y
            ])

        # ----------------------------------
        # Move attacks
        # ----------------------------------

        for attack in attacks:
            attack[0] -= 1

        # ----------------------------------
        # Collision detection
        # ----------------------------------

        for attack in attacks[:]:

            attack_x, attack_y = attack

            if attack_x == player_x and attack_y == player_y:

                health -= 1
                attacks.remove(attack)

            elif attack_x < 0:
                attacks.remove(attack)

        # ----------------------------------
        # Draw
        # ----------------------------------

        if not draw(
            stdscr,
            player_x,
            player_y,
            attacks,
            health
        ):
            time.sleep(0.1)
            continue

        time.sleep(GAME_SPEED)

    # ======================================
    # GAME OVER
    # ======================================

    stdscr.nodelay(False)
    stdscr.clear()

    if health <= 0:
        message = "YOU LOST!"
    else:
        message = "GAME EXITED!"

    stdscr.addstr(0, 0, message)
    stdscr.addstr(2, 0, "Press any key to exit...")
    stdscr.refresh()

    stdscr.getch()


# ==========================================
# MAIN
# ==========================================

if __name__ == "__main__":
    curses.wrapper(game)
