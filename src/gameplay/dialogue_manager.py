import json
import random
from pathlib import Path

from src.gameplay.items import load_items

DIALOGUES_FILE = Path(__file__).parent.parent / "data" / "dialogues.json"


def load_dialogues():
    return json.loads(DIALOGUES_FILE.read_text(encoding="utf-8"))


def get_node(dialogue, node_id):
    return dialogue["nodes"][node_id]


def apply_dialogue_effect(effect, player, team, rng=None, items=None):
    if player is None:
        raise ValueError("Dialogue effects require a player.")

    chooser = random if rng is None else rng
    effect_type = effect["type"]

    if effect_type == "give_item":
        player.add_item(effect["item"])
        return [effect["message"]]

    if effect_type == "heal_random_teammate":
        injured = [
            npc for npc in team
            if npc.is_alive and npc.hp < npc.max_hp
        ]
        if not injured:
            return ["No teammate needs healing."]
        target = chooser.choice(injured)
        healed = target.heal(effect["amount"])
        return [f"Luca heals {target.name} for {healed} HP."]

    if effect_type == "steal_item":
        if not player.inventory:
            return ["Furkan finds nothing to steal."]
        if chooser.random() >= effect["chance"]:
            return ["Furkan fails to steal anything."]
        item_id = chooser.choice(list(player.inventory))
        player.remove_item(item_id)
        item_data = (load_items() if items is None else items).get(item_id, {})
        item_name = item_data.get("name", item_id.replace("_", " ").title())
        return [f"Furkan steals {item_name} from your inventory."]

    raise ValueError(f"Unknown dialogue effect: {effect_type!r}")


def get_random_dialogue(npc_id, rng=None, dialogues=None):
    dialogues = load_dialogues() if dialogues is None else dialogues
    npc_dialogues = dialogues.get(npc_id.casefold(), {})
    options = [
        ("conversation", conversation_id)
        for conversation_id, conversation in npc_dialogues.items()
        if isinstance(conversation, dict)
        and "start" in conversation
        and "nodes" in conversation
    ]
    options.extend(
        ("line", line)
        for line in dialogues.get("random_dialogues", [])
        if line["speaker"].casefold() == npc_id.casefold()
    )
    if not options:
        return None
    chooser = random if rng is None else rng
    return chooser.choice(options)


def show_node(node, output_fn):
    output_fn(f'{node["speaker"]}: {node["text"]}')
    for number, choice in enumerate(node["choices"], start=1):
        output_fn(f'  {number}. {choice["text"]}')


def ask_choice(node, input_fn, output_fn):
    choices = node["choices"]
    while True:
        answer = input_fn("> ").strip()
        if answer.isdigit() and 1 <= int(answer) <= len(choices):
            return choices[int(answer) - 1]
        output_fn("Invalid choice.")


def run_dialogue(
    npc_id,
    conversation_id,
    input_fn=input,
    output_fn=print,
    show_fn=show_node,
    ask_fn=ask_choice,
    player=None,
    team=None,
    rng=None,
    items=None,
):
    dialogue = load_dialogues()[npc_id][conversation_id]
    node = get_node(dialogue, dialogue["start"])

    while True:
        show_fn(node, output_fn)
        if node.get("effect"):
            for line in apply_dialogue_effect(
                node["effect"], player, team or [], rng, items
            ):
                output_fn(line)
        if not node["choices"]:
            break
        choice = ask_fn(node, input_fn, output_fn)
        node = get_node(dialogue, choice["next"])
