import json
from pathlib import Path

INTRODUCTIONS_FILE = Path(__file__).parent.parent / "data" / "introductions.json"


def load_introduction():
    return json.loads(INTRODUCTIONS_FILE.read_text(encoding="utf-8"))["parts"]


def personalize(part, name):
    return {**part, "text": part["text"].replace("{name}", name)}
