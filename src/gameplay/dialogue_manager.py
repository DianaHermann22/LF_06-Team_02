import json
from pathlib import Path

DIALOGUES_FILE = Path(__file__).parent.parent / "data" / "dialogues.json"


def load_dialogues():
    return json.loads(DIALOGUES_FILE.read_text(encoding="utf-8"))


def get_node(dialogue, node_id):
    return dialogue["nodes"][node_id]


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
):
    dialogue = load_dialogues()[npc_id][conversation_id]
    node = get_node(dialogue, dialogue["start"])

    while True:
        show_fn(node, output_fn)
        if not node["choices"]:
            break
        choice = ask_fn(node, input_fn, output_fn)
        node = get_node(dialogue, choice["next"])
