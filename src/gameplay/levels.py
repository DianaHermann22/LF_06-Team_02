import json
from pathlib import Path

LEVELS_FILE = Path(__file__).parent.parent / "data" / "levels.json"
LEVEL_TYPES = ("combat", "mini_boss", "boss", "random_event")


def load_levels():
    data = json.loads(LEVELS_FILE.read_text(encoding="utf-8"))
    levels = sorted(data["levels"], key=lambda level: level["number"])
    validate_levels(levels)
    return levels


def _validate_type(level_type, number):
    if isinstance(level_type, str):
        if level_type not in LEVEL_TYPES:
            raise ValueError(f"Level {number}: invalid type {level_type!r}")
        return
    if not isinstance(level_type, dict) or not level_type:
        raise ValueError(f"Level {number}: invalid type {level_type!r}")
    for name, percent in level_type.items():
        if name not in LEVEL_TYPES:
            raise ValueError(f"Level {number}: invalid type {name!r}")
        if isinstance(percent, bool) or not isinstance(percent, int) or percent <= 0:
            raise ValueError(f"Level {number}: invalid percent for {name!r}")
    if sum(level_type.values()) != 100:
        raise ValueError(f"Level {number}: type percentages must sum to 100")


def level_type_names(level):
    level_type = level["type"]
    return {level_type} if isinstance(level_type, str) else set(level_type)


def has_enemies(level):
    """True when the level can resolve to a fight."""
    return bool(level_type_names(level) - {"random_event"})


def _validate_enemies(level):
    number = level["number"]
    enemies = level.get("enemies")
    if has_enemies(level):
        if (
            not isinstance(enemies, list)
            or not enemies
            or not all(isinstance(e, str) and e for e in enemies)
        ):
            raise ValueError(f"Level {number}: enemies must be a non-empty list of ids")
    elif enemies is not None:
        raise ValueError(f"Level {number}: event levels cannot have enemies")


def _validate_dialogue(level):
    dialogue = level.get("dialogue")
    if dialogue is None:
        return
    if (
        not isinstance(dialogue, dict)
        or set(dialogue) != {"npc", "conversation"}
        or not all(isinstance(v, str) and v for v in dialogue.values())
    ):
        raise ValueError(
            f"Level {level['number']}: dialogue needs a non-empty npc and conversation"
        )


def validate_levels(levels):
    if not levels:
        raise ValueError("No levels defined")
    numbers = [level.get("number") for level in levels]
    if sorted(numbers) != list(range(1, len(levels) + 1)):
        raise ValueError("Level numbers must be contiguous from 1")
    for level in levels:
        number = level["number"]
        if level.get("region") not in (1, 2, 3):
            raise ValueError(f"Level {number}: region must be 1, 2 or 3")
        if "type" not in level:
            raise ValueError(f"Level {number}: missing type")
        _validate_type(level["type"], number)
        _validate_enemies(level)
        _validate_dialogue(level)


def get_level(levels, number):
    for level in levels:
        if level["number"] == number:
            return level
    return None


def resolve_level_type(level, rng):
    level_type = level["type"]
    if isinstance(level_type, str):
        return level_type
    roll = rng.randint(1, 100)
    total = 0
    for name, percent in level_type.items():
        total += percent
        if roll <= total:
            return name
    return name
