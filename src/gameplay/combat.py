import json
import random
from pathlib import Path

HERO_ATTACK_NAME = "Strike"
HERO_ATTACK_RANGE = {"min": 3, "max": 6}
NPC_ACTIONS_FILE = Path(__file__).parent.parent / "data" / "npc_actions.json"
DODGE_CHANCE = 15


def load_npc_actions():
    return json.loads(NPC_ACTIONS_FILE.read_text(encoding="utf-8"))


def roll_damage(range_dict, rng):
    return rng.randint(range_dict["min"], range_dict["max"])


def chance_dodge(rng, chance=DODGE_CHANCE):
    """Dodge stand-in for terminals without the minigame; returns hits taken (0 or 1).

    A dodge protects the whole party from the attack.
    """

    def dodge(enemy_name, attack_name):
        return 0 if rng.randint(1, 100) <= chance else 1

    return dodge


class Combat:
    def __init__(self, hero, team, enemy, npc_actions, rng=None, dodge_fn=None):
        self.hero = hero
        self.team = team
        self.enemy = enemy
        self.npc_actions = npc_actions
        self.rng = rng if rng is not None else random.Random()
        self.dodge_fn = dodge_fn
        self.round_number = 1
        self.result = None

    def _party(self):
        return [self.hero] + [npc for npc in self.team if npc.is_alive]

    def _percent(self, chance):
        return chance > 0 and self.rng.randint(1, 100) <= chance

    def play_round(self, hero_action):
        if hero_action not in ("attack", "guard"):
            raise ValueError(f"Unknown hero action: {hero_action}")
        if self.result is not None:
            raise RuntimeError("Combat is already finished.")
        log = self._run_round(hero_action)
        if self.result is None:
            self.round_number += 1
        return log

    def _run_round(self, hero_action):
        log = []
        guarding = hero_action == "guard"

        if guarding:
            log.append(f"{self.hero.name} guards.")
        else:
            dealt = self.enemy.take_damage(roll_damage(HERO_ATTACK_RANGE, self.rng))
            log.append(
                f"{self.hero.name} uses {HERO_ATTACK_NAME} on {self.enemy.name} "
                f"for {dealt} damage."
            )
        if self._check_end(log):
            return log

        for npc in self.team:
            if not npc.is_alive:
                log.append(f"{npc.name} is knocked out and cannot act.")
                continue
            self._npc_turn(npc, log)
            if self._check_end(log):
                return log

        self._enemy_turn(guarding, log)
        return log

    def _check_end(self, log):
        if self.result == "lost":
            return True
        if self.enemy.is_alive:
            return False
        self.result = "won"
        log.append(f"{self.enemy.name} is defeated!")
        level_before = self.hero.lvl
        max_hp_before = self.hero.max_hp
        self.hero.gain_exp(self.enemy.exp)
        log.append(f"You gain {self.enemy.exp} EXP.")
        if self.hero.lvl > level_before:
            log.append(f"Level up! You are now level {self.hero.lvl}.")
            log.append(
                f"Max HP increased from {max_hp_before} to {self.hero.max_hp}."
            )
        return True

    def _check_knockout(self, target, log):
        if target.is_alive:
            return
        if target is self.hero:
            log.append(f"{self.hero.name} is knocked out...")
            self.result = "lost"
        else:
            log.append(f"{target.name} is knocked out!")

    def _npc_turn(self, npc, log):
        profile = self.npc_actions.get(npc.role)
        if not profile:
            log.append(f"{npc.name} does nothing.")
            return
        mishaps = profile.get("mishaps", {})
        if self._percent(mishaps.get("trip", 0)):
            log.append(f"{npc.name} trips over their own feet and does nothing!")
            return

        for effect in profile.get("periodic", []):
            if self.round_number % effect["every"] == 0:
                self._periodic_effect(npc, effect, log)

        actions = profile.get("actions", [])
        if not actions:
            return
        action = self.rng.choice(actions)
        amount = roll_damage(action["amount"], self.rng)

        if self._percent(mishaps.get("friendly_fire", 0)):
            target = self.rng.choice([m for m in self._party() if m is not npc])
            dealt = target.take_damage(amount)
            log.append(
                f"{npc.name} uses {action['name']}, but it goes wrong and hits "
                f"{target.name} for {dealt} damage!"
            )
            self._check_knockout(target, log)
            return

        if self._percent(action.get("miss_chance", 0)):
            log.append(f"{npc.name} uses {action['name']} on {self.enemy.name} but misses!")
            return

        dealt = self.enemy.take_damage(amount)
        log.append(
            f"{npc.name} uses {action['name']} on {self.enemy.name} "
            f"for {dealt} damage."
        )

    def _periodic_effect(self, npc, effect, log):
        if effect["type"] != "heal":
            return
        wounded = [m for m in self._party() if m.hp < m.max_hp]
        if not wounded:
            log.append(f"{npc.name} uses {effect['name']}, but nobody needs healing.")
            return
        target = self.rng.choice(wounded)
        restored = target.heal(roll_damage(effect["amount"], self.rng))
        log.append(
            f"{npc.name} uses {effect['name']} on {target.name} "
            f"and restores {restored} HP."
        )

    def _enemy_turn(self, guarding, log):
        attack = self.rng.choice(self.enemy.attacks)
        if self.dodge_fn is not None:
            if self.dodge_fn(self.enemy.name, attack["name"]) <= 0:
                log.append(
                    f"{self.enemy.name} uses {attack['name']}, but the party dodges it!"
                )
                return

        npcs = [npc for npc in self.team if npc.is_alive]
        if attack.get("aoe"):
            targets = [self.hero] + npcs
            log.append(f"{self.enemy.name} uses {attack['name']} on the whole party!")
        else:
            targets = [self.hero] + ([self.rng.choice(npcs)] if npcs else [])
            log.append(f"{self.enemy.name} uses {attack['name']}!")

        for target in targets:
            damage = roll_damage(attack["damage"], self.rng)
            if target is self.hero and guarding:
                damage = (damage + 1) // 2
            dealt = target.take_damage(damage)
            log.append(f"{target.name} takes {dealt} damage.")
            self._check_knockout(target, log)
