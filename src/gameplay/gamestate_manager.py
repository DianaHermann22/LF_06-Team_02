import json
import random
from enum import Enum
from pathlib import Path

from src.gameplay import event_engine
from src.gameplay import levels as levels_module
from src.gameplay.combat import Combat, chance_dodge, load_npc_actions
from src.gameplay.enemy import create_enemy
from src.gameplay.events import load_events, pick_event
from src.gameplay.items import load_items
from src.ui import screens, ui

ENDINGS_FILE = Path(__file__).parent.parent / "data" / "endings.json"

TALK = "Talk to team"
JOURNEY = "Continue journey"
TEAM = "Team"
INVENTORY = "Inventory"
QUIT = "Quit"


class GameState(Enum):
    HUB = "hub"
    TALK = "talk"
    TEAM = "team"
    INVENTORY = "inventory"
    JOURNEY = "journey"
    COMBAT = "combat"
    EVENT = "event"
    DIALOGUE = "dialogue"
    GAME_OVER = "game_over"
    VICTORY = "victory"
    QUIT = "quit"


def load_endings():
    return json.loads(ENDINGS_FILE.read_text(encoding="utf-8"))


def choose_ending(team, endings):
    """Pick the victory ending by number of living NPCs."""
    alive = sum(1 for npc in team if npc.is_alive)
    if alive == len(team):
        key = "happy_ending"
    elif alive == 0:
        key = "neutral_ending"
    elif alive == 1:
        key = "mid_ending"
    else:
        key = "bittersweet_ending"
    return endings[key]


class GameStateManager:
    def __init__(
        self,
        player,
        team,
        rng=None,
        input_fn=input,
        output_fn=print,
        key_fn=None,
        levels=None,
        events=None,
        items=None,
        endings=None,
        npc_actions=None,
        enemy_factory=create_enemy,
        dodge_fn=None,
    ):
        self.player = player
        self.team = team
        self.rng = rng or random.Random()
        self.input_fn = input_fn
        self.output_fn = output_fn
        self.key_fn = key_fn
        self.levels = levels if levels is not None else levels_module.load_levels()
        self.events = events if events is not None else load_events()
        self.items = items if items is not None else load_items()
        self.endings = endings if endings is not None else load_endings()
        self.npc_actions = npc_actions if npc_actions is not None else load_npc_actions()
        self.enemy_factory = enemy_factory
        self.dodge_fn = dodge_fn
        self.state = GameState.HUB
        self.current_level = 1
        self.level_type = None
        self.used_events = set()
        self.pending_ending = None

    @property
    def level(self):
        return levels_module.get_level(self.levels, self.current_level)

    def run(self):
        while self.state is not GameState.QUIT:
            self.step()

    def step(self):
        handlers = {
            GameState.HUB: self._hub,
            GameState.TALK: self._talk,
            GameState.TEAM: self._team,
            GameState.INVENTORY: self._inventory,
            GameState.JOURNEY: self._journey,
            GameState.COMBAT: self._combat,
            GameState.EVENT: self._event,
            GameState.DIALOGUE: self._dialogue,
            GameState.GAME_OVER: self._game_over,
            GameState.VICTORY: self._victory,
        }
        handlers[self.state]()

    def _io(self):
        return {"input_fn": self.input_fn, "output_fn": self.output_fn}

    def _finish_level(self):
        if self.level.get("dialogue"):
            self.state = GameState.DIALOGUE
        else:
            self._advance()

    def _advance(self):
        self.current_level += 1
        self.state = GameState.VICTORY if self.level is None else GameState.HUB

    def _hub(self):
        level = self.level
        action = ui.show_menu(
            f"Region {level['region']} - Level {level['number']}",
            [TALK, JOURNEY, TEAM, INVENTORY, QUIT],
            above=ui.render_status(self.player),
            key_fn=self.key_fn,
            **self._io(),
        )
        self.state = {
            TALK: GameState.TALK,
            JOURNEY: GameState.JOURNEY,
            TEAM: GameState.TEAM,
            INVENTORY: GameState.INVENTORY,
            QUIT: GameState.QUIT,
        }[action]

    def _talk(self):
        screens.talk_to_team(
            self.team,
            self.player,
            key_fn=self.key_fn,
            rng=self.rng,
            items=self.items,
            **self._io(),
        )
        self.state = GameState.HUB

    def _team(self):
        ui.clear_screen(self.output_fn)
        ui.show_team(self.team, self.output_fn)
        ui.wait_for_enter(self.input_fn, self.output_fn)
        self.state = GameState.HUB

    def _inventory(self):
        screens.inventory_screen(
            self.player, self.items, self.rng, key_fn=self.key_fn, **self._io()
        )
        self.state = GameState.HUB

    def _journey(self):
        self.level_type = levels_module.resolve_level_type(self.level, self.rng)
        if self.level_type == "random_event":
            self.state = GameState.EVENT
        else:
            self.state = GameState.COMBAT

    def _combat(self):
        enemy = self.enemy_factory(self.rng.choice(self.level["enemies"]))
        dodge_fn = (
            self.dodge_fn
            or screens.make_dodge_fn(self.input_fn, self.output_fn)
            or chance_dodge(self.rng)
        )
        combat = Combat(
            self.player, self.team, enemy, self.npc_actions, self.rng, dodge_fn
        )
        result = screens.run_combat(
            combat,
            key_fn=self.key_fn,
            level_number=self.current_level,
            **self._io(),
        )
        if result == "won":
            self._finish_level()
        else:
            self.state = GameState.GAME_OVER

    def _event(self):
        available = {
            key: event for key, event in self.events.items()
            if key not in self.used_events
        }
        if not available:
            self.used_events.clear()
            available = self.events
        event_id, event = pick_event(available, self.rng)
        self.used_events.add(event_id)
        choice = screens.run_event(
            event, self.player, self.team, key_fn=self.key_fn, **self._io()
        )
        result = event_engine.apply_choice(
            choice, self.player, self.team, self.items, self.rng
        )
        screens.show_event_result(choice, result, self.player, **self._io())
        if result.outcome == "continue":
            self._finish_level()
        elif result.outcome == "escape":
            self.pending_ending = choose_ending(self.team, self.endings)
            self.state = GameState.VICTORY
        elif result.outcome == "sacrifice":
            self.pending_ending = self.endings["true_ending"]
            self.state = GameState.VICTORY
        else:
            self.state = GameState.GAME_OVER

    def _dialogue(self):
        dialogue = self.level["dialogue"]
        ui.run_dialogue(
            dialogue["npc"],
            dialogue["conversation"],
            self.player,
            key_fn=self.key_fn,
            team=self.team,
            rng=self.rng,
            items=self.items,
            **self._io(),
        )
        self._advance()

    def _game_over(self):
        screens.show_ending(self.endings["game_over"], **self._io())
        self.state = GameState.QUIT

    def _victory(self):
        ending = self.pending_ending or choose_ending(self.team, self.endings)
        screens.show_ending(ending, **self._io())
        self.state = GameState.QUIT
