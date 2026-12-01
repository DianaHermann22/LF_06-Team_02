import shutil
import textwrap

from src.gameplay import dialogue_manager, event_engine
from src.gameplay import items as items_module
from src.ui import keys, ui

TEXT_WIDTH = 50
ACTIONS = {"Attack": "attack", "Guard": "guard"}
DODGE_ROOM = (7, 18)
DODGE_DURATION = 18
DODGE_ATTACKS = (
    ("left", 6, 1),
    ("right", 6, 1),
    ("down", 7, 1),
    ("up", 7, 1),
)


def hp_row(name, hp, max_hp, width=10):
    hp_text = " KO" if hp == 0 else f"{hp:>3}"
    return f"{name}  HP {ui.render_bar(hp, max_hp, width)} {hp_text}"


def render_combat(combat, round_number=None, level_number=None):
    round_number = combat.round_number if round_number is None else round_number
    where = f"Level {level_number} - " if level_number is not None else ""
    enemy = combat.enemy
    title = enemy.name + (" [BOSS]" if enemy.boss else "")
    enemy_box = ui.render_box(
        [
            f"{title}  ({where}Round {round_number})",
            f"HP  {ui.render_bar(enemy.hp, enemy.max_hp)} {enemy.hp}/{enemy.max_hp}",
        ]
    )
    hero = combat.hero
    lines = [
        f"{hero.name}",
        f"HP  {ui.render_bar(hero.hp, hero.max_hp)} {hero.hp}/{hero.max_hp}",
    ]
    if combat.team:
        lines.append("")
        label_width = max(len(f"{n.name} ({n.role})") for n in combat.team)
        for npc in combat.team:
            lines.append(
                hp_row(f"{npc.name} ({npc.role})".ljust(label_width), npc.hp, npc.max_hp, 5)
            )
    return ui.stack(enemy_box, ui.render_box(lines))


def draw(lines, output_fn):
    for line in lines:
        output_fn(line)


def run_combat(combat, input_fn=input, output_fn=print, key_fn=None, level_number=None):
    while combat.result is None:
        choice = ui.show_menu(
            "Your turn",
            list(ACTIONS),
            input_fn,
            output_fn,
            above=render_combat(combat, level_number=level_number),
            key_fn=key_fn,
        )
        played_round = combat.round_number
        log = combat.play_round(ACTIONS[choice])
        wrapped = [w for entry in log for w in textwrap.wrap(entry, TEXT_WIDTH) or [""]]
        ui.clear_screen(output_fn)
        screen = render_combat(combat, played_round, level_number)
        if wrapped:
            screen = ui.stack(screen, ui.render_box(wrapped))
        draw(screen, output_fn)
        ui.wait_for_enter(input_fn, output_fn)
    return combat.result


def real_minigame():
    """Return a function that runs the curses dodge minigame, or None if it can't run."""
    try:
        from src.minigames import dodge
    except ImportError:
        return None
    rows, cols = DODGE_ROOM
    size = shutil.get_terminal_size()
    if size.columns < cols + 2 or size.lines < rows + 4:
        return None

    def run():
        try:
            return dodge.play_attack_minigame(
                room=DODGE_ROOM,
                attack_pattern=[
                    dodge.Attack(direction, frequency=frequency, speed=speed, lane="random")
                    for direction, frequency, speed in DODGE_ATTACKS
                ],
                shield=True,
                duration=DODGE_DURATION,
                allow_quit=False,
            )
        finally:
            keys.flush_input()

    return run


def make_dodge_fn(input_fn=input, output_fn=print, minigame=None):
    """Build the combat dodge function, or None when the minigame is unavailable.

    The function takes (enemy_name, attack_name) and returns the hits taken.
    """
    if minigame is None:
        if input_fn is not input or not keys.arrows_supported():
            return None
        minigame = real_minigame()
        if minigame is None:
            return None

    def dodge(enemy_name, attack_name):
        ui.clear_screen(output_fn)
        draw(
            ui.render_box(
                [
                    f"{enemy_name} uses {attack_name}!",
                    "",
                    "Dodge it to protect your whole party!",
                    "Arrow keys move you and turn your shield.",
                    "Take even one hit and everyone gets hurt.",
                ]
            ),
            output_fn,
        )
        ui.wait_for_enter(input_fn, output_fn)
        return minigame()

    return dodge


def show_text_screen(content, input_fn, output_fn):
    ui.clear_screen(output_fn)
    draw(ui.render_box([content["title"]]), output_fn)
    output_fn("")
    for line in textwrap.wrap(content["description"], TEXT_WIDTH):
        output_fn(line)
    ui.wait_for_enter(input_fn, output_fn)


def wrap_lines(lines):
    return [part for line in lines for part in textwrap.wrap(line, TEXT_WIDTH) or [""]]


def show_message(lines, player=None, input_fn=input, output_fn=print):
    """Show lines in a box (under the hero's status if given) and wait for Enter."""
    ui.clear_screen(output_fn)
    box = ui.render_box(wrap_lines(lines))
    if player is not None:
        box = ui.stack(ui.render_status(player), box)
    draw(box, output_fn)
    ui.wait_for_enter(input_fn, output_fn)


def run_event(event, player, team, input_fn=input, output_fn=print, key_fn=None):
    """Show an event and return the choice the player picks."""
    choices = event_engine.available_choices(event, team)
    event_box = ui.render_box([event["title"], "", *wrap_lines([event["description"]])])
    texts = [choice["text"] for choice in choices]
    picked = ui.show_menu(
        "What do you do?",
        texts,
        input_fn,
        output_fn,
        above=ui.stack(ui.render_status(player), event_box),
        key_fn=key_fn,
    )
    return choices[texts.index(picked)]


def show_event_result(choice, result, player, input_fn=input, output_fn=print):
    lines = list(result.lines)
    if choice.get("outcome"):
        lines = [choice["outcome"], ""] + lines
    show_message(lines, player, input_fn, output_fn)


def item_detail_lines(item, count):
    lines = [f"{item['name']}  x{count}", "", item["description"], "", item["effect"]]
    note = items_module.describe_use(item)
    if note:
        lines += ["", note]
    return lines


def inventory_screen(
    player, items, rng, input_fn=input, output_fn=print, key_fn=None
):
    """Browse the hero's items and use healing items and brews."""
    while True:
        owned = sorted(player.inventory, key=lambda item_id: items[item_id]["name"])
        if not owned:
            show_message(["Your inventory is empty."], player, input_fn, output_fn)
            return
        labels = [f"{items[i]['name']} x{player.inventory[i]}" for i in owned]
        picked = ui.show_menu(
            "Inventory",
            labels + ["Back"],
            input_fn,
            output_fn,
            above=ui.render_status(player),
            key_fn=key_fn,
        )
        if picked == "Back":
            return
        item_id = owned[labels.index(picked)]
        item = items[item_id]
        detail = ui.render_box(item_detail_lines(item, player.inventory[item_id]))
        if not items_module.is_usable(item):
            ui.clear_screen(output_fn)
            draw(ui.stack(ui.render_status(player), detail), output_fn)
            ui.wait_for_enter(input_fn, output_fn)
            continue
        action = ui.show_menu(
            "Use it?",
            ["Use", "Back"],
            input_fn,
            output_fn,
            above=ui.stack(ui.render_status(player), detail),
            key_fn=key_fn,
        )
        if action == "Use":
            _, lines = items_module.use_item(player, item_id, items, rng)
            show_message(lines, player, input_fn, output_fn)


def show_ending(ending, input_fn=input, output_fn=print):
    show_text_screen(ending, input_fn, output_fn)


def talk_to_team(
    team, player, input_fn=input, output_fn=print, key_fn=None, rng=None, items=None
):
    names = [npc.name for npc in team]
    dialogues = dialogue_manager.load_dialogues()
    while True:
        choice = ui.show_menu(
            "Talk to",
            [*names, "Back"],
            input_fn,
            output_fn,
            above=ui.render_status(player),
            key_fn=key_fn,
        )
        if choice == "Back":
            return None
        npc_id = choice.lower()
        selected = dialogue_manager.get_random_dialogue(npc_id, rng, dialogues)
        if selected is None:
            ui.clear_screen(output_fn)
            draw(ui.render_box([f"{choice} has nothing to say yet."]), output_fn)
            ui.wait_for_enter(input_fn, output_fn)
            continue

        dialogue_type, selected_dialogue = selected
        if dialogue_type == "conversation":
            ui.run_dialogue(
                npc_id,
                selected_dialogue,
                player,
                input_fn,
                output_fn,
                key_fn,
                team=team,
                rng=rng,
                items=items,
            )
            continue

        node = {
            **selected_dialogue,
            "choices": [],
        }
        ui.clear_screen(output_fn)
        draw(ui.stack(ui.render_status(player), ui.render_node(node)), output_fn)
        ui.wait_for_enter(input_fn, output_fn)
