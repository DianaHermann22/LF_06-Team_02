import contextlib
import sys
import textwrap

from src.gameplay import dialogue_manager, introduction
from src.ui import keys

FILLED = "■"
EMPTY = "□"
MIN_WIDTH = 40


CLEAR = "\033[2J\033[3J\033[H"


FALLBACK_CLEAR = "\n" * 60


def supports_ansi():
    return sys.stdout.isatty()


def clear_screen(output_fn=print):
    # IDE consoles (e.g. PyCharm's Run window) are not terminals and ignore
    # ANSI codes, so push the old content out of view with blank lines instead.
    output_fn(CLEAR if supports_ansi() else FALLBACK_CLEAR)


def render_bar(value, maximum, width=10):
    maximum = max(maximum, 1)
    value = min(max(value, 0), maximum)
    filled = round(width * value / maximum)
    return FILLED * filled + EMPTY * (width - filled)


def render_box(lines, width=MIN_WIDTH):
    width = max([width] + [len(line) + 6 for line in lines])
    border = "█" * width
    body = [f"██ {line.ljust(width - 6)} ██" for line in lines]
    return [border, *body, border]


def widen(box, width):
    if len(box[0]) >= width:
        return box
    border = "█" * width
    widened = []
    for line in box:
        if line == box[0]:
            widened.append(border)
            continue
        plain = line.replace(REVERSE, "").replace(RESET, "")
        wide = plain[:-3].ljust(width - 3) + plain[-3:]
        widened.append(highlight(wide) if REVERSE in line else wide)
    return widened


def stack(*boxes):
    """Stack boxes vertically at equal width, sharing one border line."""
    width = max(len(box[0]) for box in boxes)
    boxes = [widen(box, width) for box in boxes]
    lines = list(boxes[0])
    for box in boxes[1:]:
        lines += box[1:]
    return lines


def render_status(player):
    return render_box(
        [
            player.name,
            f"Lvl {player.lvl}",
            f"HP  {render_bar(player.hp, player.max_hp)} {player.hp}/{player.max_hp}",
            f"EXP {render_bar(player.exp, player.exp_to_next)} {player.exp}/{player.exp_to_next}",
        ]
    )


def show_status(player, output_fn=print):
    for line in render_status(player):
        output_fn(line)


def render_team(team, max_affection=100):
    name_width = max(len(f"{npc.name} ({npc.role})") for npc in team)
    lines = ["Team", ""]
    for npc in team:
        label = f"{npc.name} ({npc.role})".ljust(name_width)
        hp_text = " KO" if npc.hp == 0 else f"{npc.hp:>3}"
        lines.append(
            f"{label}  HP {render_bar(npc.hp, npc.max_hp, 5)} {hp_text}"
            f"  Aff {render_bar(npc.affection, max_affection, 5)} {npc.affection:>3}"
        )
    return render_box(lines)


def show_team(team, output_fn=print, **maximums):
    for line in render_team(team, **maximums):
        output_fn(line)


REVERSE = "\033[7m"
RESET = "\033[0m"


def highlight(line):
    """Reverse-video the text inside a box line, leaving the frame untouched."""
    return f"{line[:3]}{REVERSE}{line[3:-3]}{RESET}{line[-3:]}"


def render_node(node, selected=None):
    """Render a node; with `selected`, choices are unnumbered and one is highlighted."""
    lines = [f'{node["speaker"]}: {node["text"]}']
    if node["choices"]:
        lines.append("")
        for n, choice in enumerate(node["choices"], start=1):
            lines.append(choice["text"] if selected is not None else f'{n}. {choice["text"]}')
    box = render_box(lines)
    if selected is not None and node["choices"]:
        index = len(lines) - len(node["choices"]) + selected + 1
        box[index] = highlight(box[index])
    return box


def show_node(node, output_fn=print):
    for line in render_node(node):
        output_fn(line)


HINT = "[Up/Down: move   Enter: select]"


def is_interactive(input_fn, key_fn):
    """Arrow-key selection needs a real terminal, or an injected key source."""
    return key_fn is not None or (input_fn is input and keys.arrows_supported())


@contextlib.contextmanager
def key_source(input_fn, key_fn):
    """Yield a function returning one key per call, or None to type numbers."""
    if key_fn is not None:
        yield key_fn
    elif is_interactive(input_fn, key_fn):
        with keys.key_mode():
            yield keys.read_key
    else:
        yield None


def choose(node, redraw, key_fn):
    """Pick a choice with Up/Down (wrapping) and Enter."""
    count = len(node["choices"])
    selected = 0
    while True:
        key = key_fn()
        if key == keys.UP:
            selected = (selected - 1) % count
        elif key == keys.DOWN:
            selected = (selected + 1) % count
        elif key == keys.ENTER:
            return node["choices"][selected]
        else:
            continue
        redraw(selected)


def make_asker(draw, key_fn=None):
    """Build an ask function; `draw(node, selected, output_fn)` renders a frame."""

    def ask(node, input_fn, output_fn):
        with key_source(input_fn, key_fn) as read:
            if read is None:
                return dialogue_manager.ask_choice(node, input_fn, output_fn)
            return choose(node, lambda sel: draw(node, sel, output_fn), read)

    return ask


def draw_frame(node, selected, output_fn, above=None):
    clear_screen(output_fn)
    lines = render_node(node, selected)
    for line in stack(above, lines) if above else lines:
        output_fn(line)
    if selected is not None:
        output_fn(HINT)


def show_menu(
    title, options, input_fn=input, output_fn=print, above=None, key_fn=None
):
    """Show a menu and return the chosen option's text.

    Uses arrow keys in a real terminal and typed numbers otherwise. `above` is
    an optional box (list of lines) drawn directly on top of the menu.
    """
    node = {
        "speaker": title,
        "text": "",
        "choices": [{"text": option} for option in options],
    }

    def draw(node, selected, output_fn):
        draw_frame(node, selected, output_fn, above)

    interactive = is_interactive(input_fn, key_fn)
    draw(node, 0 if interactive else None, output_fn)
    ask = make_asker(draw, key_fn)
    return ask(node, input_fn, output_fn)["text"]


DEFAULT_NAME = "Hero"
MAX_NAME_LENGTH = 20


def ask_name(input_fn=input, output_fn=print, default=DEFAULT_NAME):
    """Ask for the player's name; empty input keeps the default."""
    clear_screen(output_fn)
    answer = input_fn(f"Enter your name (Enter for '{default}'): ").strip()
    return answer[:MAX_NAME_LENGTH].strip() or default


def wait_for_enter(input_fn=input, output_fn=print):
    output_fn("[Press Enter to continue]")
    input_fn("")


INTRO_TEXT_WIDTH = 50


def render_intro_part(part, number, total):
    lines = []
    if part.get("speaker"):
        lines += [part["speaker"], ""]
    lines += textwrap.wrap(part["text"], INTRO_TEXT_WIDTH)
    lines += ["", f"{number}/{total}"]
    return render_box(lines, width=INTRO_TEXT_WIDTH + 6)


def run_introduction(name, input_fn=input, output_fn=print):
    """Play every intro part in its own screen; Enter moves to the next one."""
    parts = [introduction.personalize(p, name) for p in introduction.load_introduction()]
    for number, part in enumerate(parts, start=1):
        clear_screen(output_fn)
        for line in render_intro_part(part, number, len(parts)):
            output_fn(line)
        wait_for_enter(input_fn, output_fn)


def run_dialogue(
    npc_id,
    conversation_id,
    player=None,
    input_fn=input,
    output_fn=print,
    key_fn=None,
    team=None,
    rng=None,
    items=None,
):
    """Like dialogue_manager.run_dialogue, but drawn with the boxed UI."""
    above = render_status(player) if player is not None else None
    interactive = is_interactive(input_fn, key_fn)

    def draw(node, selected, output_fn):
        draw_frame(node, selected, output_fn, above)

    def show_fn(node, output_fn):
        draw(node, 0 if interactive and node["choices"] else None, output_fn)

    dialogue_manager.run_dialogue(
        npc_id,
        conversation_id,
        input_fn,
        output_fn,
        show_fn,
        make_asker(draw, key_fn),
        player=player,
        team=team,
        rng=rng,
        items=items,
    )
    wait_for_enter(input_fn, output_fn)
