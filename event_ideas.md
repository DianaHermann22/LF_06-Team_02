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

## Random Events

- Loaded from `data/events.json` and picked without repeats until all events have been used (`used_events` resets once exhausted).
- Event choices with `requires_furkan` are only available when Furkan is on the team and alive (`is_alive`).
- Effect handlers (`event_engine.py`):
  - `continue`: shows `message` and keeps the run going.
  - `drink_brew`: adds `item` to the player's inventory and shows `message`.
  - `damage`: damages the player and optionally awards `exp` (with level-up and max HP increase messages if the player survives).
  - `chance_damage`: avoids harm if `rng.random() < avoid_chance`, otherwise deals `amount` damage to the player.
  - `loot`: rolls `count` weighted items (`common`: 60, `uncommon`: 30, `rare`: 10) and adds them to the player's inventory.
  - `disarm`: adds `+0.2` per matching tool flag (capped at `0.95`) to `success_chance`, granting `reward` on success or dealing `damage` on failure.
  - `mimic`: damages the player (`player_damage`) and one random living teammate (`ally_damage`), logging a knockout if their HP reaches `0`.
  - `wrong_path`: succeeds if the player has an item with the `"map_read"` flag, otherwise fails to game over.
  - `sacrifice_escape`: knocks out a living Furkan (`furkan.take_damage(furkan.hp)`) and triggers a sacrifice escape[cite: 4, 5, 6, 8, 10].

## Outcomes

- `continue`: advances progression and continues the run.
- `escape`: ends the run with a victory ending chosen by living NPC count (`happy_ending` when all NPCs are alive, `neutral_ending` when none are alive, `mid_ending` when 1 is alive, or `bittersweet_ending` otherwise).
- `sacrifice`: triggers `true_ending` (used after `sacrifice_escape`).
- `game_over`: ends the run on the `game_over` ending; if any event leaves the player with `0` HP, `"You collapse and cannot go on."` is appended and the outcome becomes `game_over`[cite: 4, 6].