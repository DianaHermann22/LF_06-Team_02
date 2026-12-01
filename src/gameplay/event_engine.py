from src.gameplay.items import item_flags, roll_loot

OUTCOMES = ("continue", "escape", "sacrifice", "game_over")
FLAG_MAP = "map_read"
TOOL_BONUS = 0.2
MAX_DISARM_CHANCE = 0.95


class EventResult:
    def __init__(self, lines, outcome="continue"):
        self.lines = lines
        self.outcome = outcome


def _furkan(team):
    return next((npc for npc in team if npc.name == "Furkan"), None)


def available_choices(event, team):
    furkan = _furkan(team)
    return [
        choice
        for choice in event["choices"]
        if not choice.get("requires_furkan") or (furkan and furkan.is_alive)
    ]


def _hurt_hero(player, amount, lines):
    dealt = player.take_damage(amount)
    lines.append(f"You lose {dealt} HP.")


def _item_names(items, item_ids):
    counts = {}
    for item_id in item_ids:
        counts[item_id] = counts.get(item_id, 0) + 1
    parts = []
    for item_id, count in counts.items():
        name = items[item_id]["name"]
        parts.append(f"{name} x{count}" if count > 1 else name)
    return ", ".join(parts)


def _continue(effect, ctx):
    return EventResult([effect["message"]])


def _drink_brew(effect, ctx):
    ctx["player"].add_item(effect["item"])
    return EventResult([effect["message"]])


def _damage(effect, ctx):
    player = ctx["player"]
    lines = [effect["message"]]
    dealt = player.take_damage(effect["amount"])
    if effect.get("exp") and player.is_alive:
        level_before = player.lvl
        max_hp_before = player.max_hp
        player.gain_exp(effect["exp"])
        lines.append(f"You lose {dealt} HP and gain {effect['exp']} EXP.")
        if player.lvl > level_before:
            lines.append(f"Level up! You are now level {player.lvl}.")
            lines.append(f"Max HP increased from {max_hp_before} to {player.max_hp}.")
    else:
        lines.append(f"You lose {dealt} HP.")
    return EventResult(lines)


def _chance_damage(effect, ctx):
    if ctx["rng"].random() < effect["avoid_chance"]:
        return EventResult([effect["success"]])
    lines = [effect["failure"]]
    _hurt_hero(ctx["player"], effect["amount"], lines)
    return EventResult(lines)


def _loot(effect, ctx):
    found = roll_loot(ctx["items"], effect["count"], ctx["rng"])
    for item_id in found:
        ctx["player"].add_item(item_id)
    return EventResult([f"You find: {_item_names(ctx['items'], found)}."])


def _disarm(effect, ctx):
    flags = item_flags(ctx["player"], ctx["items"])
    helpers = sum(1 for tool in effect["tools"] if tool in flags)
    chance = min(MAX_DISARM_CHANCE, effect["success_chance"] + TOOL_BONUS * helpers)
    lines = ["Your tools improve your chances."] if helpers else []
    if ctx["rng"].random() < chance:
        ctx["player"].add_item(effect["reward"])
        reward = ctx["items"][effect["reward"]]["name"]
        lines += [effect["success"], f"Added to inventory: {reward}."]
        return EventResult(lines)
    lines.append(effect["failure"])
    _hurt_hero(ctx["player"], effect["damage"], lines)
    return EventResult(lines)


def _mimic(effect, ctx):
    lines = [effect["message"]]
    _hurt_hero(ctx["player"], effect["player_damage"], lines)
    living = [npc for npc in ctx["team"] if npc.is_alive]
    if living:
        target = ctx["rng"].choice(living)
        dealt = target.take_damage(effect["ally_damage"])
        lines.append(f"{target.name} loses {dealt} HP.")
        if not target.is_alive:
            lines.append(f"{target.name} is knocked out!")
    return EventResult(lines)


def _escape(effect, ctx):
    return EventResult([effect["message"]], "escape")


def _wrong_path(effect, ctx):
    if FLAG_MAP in item_flags(ctx["player"], ctx["items"]):
        return EventResult([effect["map_success"]])
    return EventResult([effect["failure"]], "game_over")


def _sacrifice_escape(effect, ctx):
    furkan = _furkan(ctx["team"])
    if furkan is None or not furkan.is_alive:
        raise ValueError("Furkan is not available to hold the passage.")
    furkan.take_damage(furkan.hp)
    return EventResult([effect["message"]], "sacrifice")


HANDLERS = {
    "continue": _continue,
    "drink_brew": _drink_brew,
    "damage": _damage,
    "chance_damage": _chance_damage,
    "loot": _loot,
    "disarm": _disarm,
    "mimic": _mimic,
    "escape": _escape,
    "wrong_path": _wrong_path,
    "sacrifice_escape": _sacrifice_escape,
}


def apply_choice(choice, player, team, items, rng):
    """Apply a chosen event option and return its EventResult."""
    effect = choice["effect"]
    handler = HANDLERS.get(effect["type"])
    if handler is None:
        raise ValueError(f"Unknown event effect: {effect['type']!r}")
    result = handler(effect, {"player": player, "team": team, "items": items, "rng": rng})
    if not player.is_alive and result.outcome != "game_over":
        result.lines.append("You collapse and cannot go on.")
        result.outcome = "game_over"
    return result
