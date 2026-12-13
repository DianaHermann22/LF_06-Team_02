## Data Files & Shapes

* **`levels.json`** — Ordered list of levels with `number`, `region`, `type` (single string or 100% weight map), optional `enemies`, and optional post-level `dialogue`


* **`enemies.json`** — ID-keyed enemies with `name`, `boss`, `hp`, `exp`, and `attacks` (`min`/`max` `damage` and optional `aoe`)


* **`npc_actions.json`** — Role-keyed profiles (`Mage`, `Cleric`, `Warrior`, `Thief`) with `mishaps`, `periodic` effects, and `actions` (`min`/`max` `amount`, optional `miss_chance`)


* **`items.json`** — ID-keyed items with display info (`name`, `category`, `rarity`, `description`, `effect`) and a `use_effect` (`heal`, `random_brew`, `ward`, `equip`, `flag`, plus `consume`)


* **`events.json`** — ID-keyed events with `title`, `description`, and `choices` (optional `requires_furkan` and an `effect` object)


* **`dialogues.json`** — Character/group conversations (`start` + `nodes` with `speaker`, `text`, optional `effect`, and `choices` with `next`) plus standalone `random_dialogues`


* **`introductions.json`** — Ordered `parts` list with optional `speaker` and `{name}` placeholders


* **`endings.json`** — ID-keyed endings (`title`, `condition`, `description`) selected by outcome and living NPC count