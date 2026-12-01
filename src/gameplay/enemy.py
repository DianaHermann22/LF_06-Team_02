import copy
import json
from pathlib import Path

ENEMIES_FILE = Path(__file__).parent.parent / "data" / "enemies.json"


class Enemy:
    def __init__(self, name, boss, hp, exp, attacks):
        self.name = name
        self.boss = boss
        self.hp = hp
        self.max_hp = hp
        self.exp = exp
        self.attacks = attacks

    @property
    def is_alive(self):
        return self.hp > 0

    def take_damage(self, amount):
        dealt = min(amount, self.hp)
        self.hp -= dealt
        return dealt


def load_enemies():
    data = json.loads(ENEMIES_FILE.read_text(encoding="utf-8"))
    return {
        enemy_id: Enemy(
            entry["name"], entry["boss"], entry["hp"], entry["exp"], entry["attacks"]
        )
        for enemy_id, entry in data.items()
    }


def create_enemy(enemy_id):
    return copy.deepcopy(load_enemies()[enemy_id])
