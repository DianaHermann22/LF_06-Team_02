import json
from pathlib import Path

ITEMS_FILE = Path(__file__).parent.parent / "data" / "items.json"
RARITY_WEIGHTS = {"common": 60, "uncommon": 30, "rare": 10}
USABLE_TYPES = ("heal", "random_brew")


def load_items():
    return json.loads(ITEMS_FILE.read_text(encoding="utf-8"))


def roll_loot(items, count, rng):
    """Pick `count` random item ids; rarer items are less likely."""
    ids = sorted(items)
    weights = [RARITY_WEIGHTS[items[item_id]["rarity"]] for item_id in ids]
    return rng.choices(ids, weights=weights, k=count)


def item_flags(player, items):
    """Flags granted by owned items (e.g. owning the map sets "map_read")."""
    flags = set()
    for item_id in player.inventory:
        flag = items.get(item_id, {}).get("use_effect", {}).get("flag")
        if flag:
            flags.add(flag)
    return flags


def is_usable(item):
    return item["use_effect"]["type"] in USABLE_TYPES


def describe_use(item):
    """Short note about how an item works when it can't be used from the menu."""
    kind = item["use_effect"]["type"]
    if kind in ("flag", "equip"):
        return "Works automatically when it is needed."
    if kind == "ward":
        return "Cannot be used yet."
    return ""


def use_item(player, item_id, items, rng):
    """Use a consumable on the hero. Returns (used, message lines)."""
    item = items[item_id]
    effect = item["use_effect"]
    if not is_usable(item):
        raise ValueError(f"{item['name']} cannot be used.")
    if player.inventory.get(item_id, 0) < 1:
        raise ValueError(f"You do not have {item['name']}.")

    name = item["name"]
    if effect["type"] == "heal":
        if player.hp >= player.max_hp:
            return False, [f"You are already at full health, so you keep the {name}."]
        restored = player.heal(effect["amount"])
        lines = [f"You use the {name} and recover {restored} HP."]
    elif rng.random() < effect["chance"]:
        restored = player.heal(effect["heal"])
        if restored:
            lines = [f"You drink the {name} and recover {restored} HP."]
        else:
            lines = [f"You drink the {name}, and luckily nothing bad happens."]
    else:
        harm = min(effect["damage"], max(player.hp - 1, 0))
        player.take_damage(harm)
        lines = [f"You drink the {name} and feel dizzy. You lose {harm} HP."]

    if effect.get("consume"):
        player.remove_item(item_id)
    return True, lines
