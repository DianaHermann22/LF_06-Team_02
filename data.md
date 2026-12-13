# Data Layer & Content Architecture

## Why JSON + Python
* Game content lives in `data/*.json` while Python modules in `gameplay/` load, validate, and run it.

* Content can be edited or expanded without rewriting core game loops or state logic.

* `levels.py` validates level data on load, and `create_enemy()` deep-copies enemies so fight HP changes don't mutate templates.

* Passing `rng` (`random.Random`) into functions keeps rolls predictable and testable.


## Data Files & Shapes

* `levels.json` — Ordered list of levels (`number`, `region`, `type` as a string or `100%` weight map, optional `enemies`, optional post-level `dialogue`).

* `enemies.json` — ID-keyed enemies (`name`, `boss`, `hp`, `exp`, and `attacks` with `min`/`max` `damage` and optional `aoe`).

* `npc_actions.json` — Role-keyed profiles (`Mage`, `Cleric`, `Warrior`, `Thief`) with `mishaps`, `periodic` effects, and `actions` (`min`/`max` `amount`, optional `miss_chance`).

* `items.json` — ID-keyed items with display info (`name`, `category`, `rarity`, `description`, `effect`) and a `use_effect` (`heal`, `random_brew`, `ward`, `equip`, `flag`, plus `consume`).

* `events.json` — ID-keyed events (`title`, `description`, `choices` with optional `requires_furkan` and an `effect` object).

* `dialogues.json` — Character/group conversations (`start` + `nodes` with `speaker`, `text`, optional `effect`, and `choices` with `next`) plus standalone `random_dialogues`.

* `introductions.json` — Ordered `parts` list with optional `speaker` and `{name}` placeholders.

* `endings.json` — ID-keyed endings (`title`, `condition`, `description`) selected by outcome and living NPC count.


## How Code Connects to Data

* Typed `effect` / `use_effect` fields: Modules dispatch on `"type"` instead of hardcoding separate code for every event, item, or dialogue line.

* Item flags: Items with `"type": "flag"` (like `old_dungeon_map` -> `"map_read"` or `furkans_lockpick` -> `"lockpick_ready"`) are collected by `item_flags()` for checks like `wrong_path` and `disarm`.

* Consistent RNG formats: Damage uses `{"min": ..., "max": ...}`, loot uses rarity weights (`common`: 60, `uncommon`: 30, `rare`: 10), and chances use probabilities.