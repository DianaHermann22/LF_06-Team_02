# Events

## Enemies

- potatork
  - takes double dmg if bitten
- kobold (croc version)
  - adoptable but eats furkan early and doubles
- **Enemy Mechanics (Codebase)**
  - Enemy definitions (`name`, `boss`, `hp`, `exp`, `attacks`) are loaded from `data/enemies.json` (`load_enemies` / `create_enemy`).
  - Damage taken is capped at remaining HP via `min(amount, self.hp)` in `Enemy.take_damage`.
  - Custom per-enemy traits (such as double bite damage or eating Furkan early) are not yet implemented in `combat.py` or `enemy.py`.
  - Each enemy turn picks an attack at random from `enemy.attacks`, hitting either the whole party (`aoe: true`) or the hero plus one random living NPC unless the party dodges.[cite: 1, 3, 6]

## Random Events & Outcomes

- **Selection & Availability**
  - Loaded from `data/events.json` and picked without repeats until all events have been seen (`used_events` resets when exhausted).
  - Event choices with `requires_furkan` are only shown when Furkan is in the team and alive (`is_alive`).[cite: 4, 5, 6]
- **Event Effects (`event_engine.py`)**
  - `continue`: displays `message` and advances (`outcome = "continue"`).
  - `drink_brew`: adds `item` to the player's inventory and displays `message`.
  - `damage`: damages the player and optionally awards `exp` (with level-up and max HP increases if the player survives).
  - `chance_damage`: avoids harm if `rng.random() < avoid_chance`, otherwise deals `amount` damage to the player.
  - `loot`: rolls `count` weighted items (`common`: 60, `uncommon`: 30, `rare`: 10) and adds them to inventory.
  - `disarm`: adds `+0.2` per matching tool flag (capped at `0.95`) to `success_chance`, rewarding `reward` on success or dealing `damage` on failure.
  - `mimic`: damages the player (`player_damage`) and one random living teammate (`ally_damage`), logging a knockout if their HP hits `0`.
  - `escape`: ends the run with `outcome = "escape"`, triggering a victory ending based on living NPC count (`happy_ending`, `bittersweet_ending`, `mid_ending`, or `neutral_ending`).
  - `wrong_path`: succeeds if the player owns an item with the `"map_read"` flag, otherwise triggers `outcome = "game_over"`.
  - `sacrifice_escape`: knocks out a living Furkan (`furkan.take_damage(furkan.hp)`) and sets `outcome = "sacrifice"`, leading to `true_ending`.
  - **Knockout Check**: if any event reduces the player to `0` HP, it appends `"You collapse and cannot go on."` and overrides the outcome to `"game_over"`.[cite: 4, 6, 8]