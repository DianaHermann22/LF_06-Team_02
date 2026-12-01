EXP_PER_LEVEL = 100
BASE_MAX_HP = 20
HP_PER_LEVEL = 5


class Player:
    def __init__(self, name, hp, lvl, exp, max_hp=None):
        self.name = name
        self.hp = hp
        self.max_hp = (
            max_hp if max_hp is not None else BASE_MAX_HP + HP_PER_LEVEL * (lvl - 1)
        )
        self.lvl = lvl
        self.exp = exp
        self.inventory = {}

    @property
    def is_alive(self):
        return self.hp > 0

    def take_damage(self, amount):
        dealt = min(amount, self.hp)
        self.hp -= dealt
        return dealt

    def heal(self, amount):
        restored = max(0, min(amount, self.max_hp - self.hp))
        self.hp += restored
        return restored

    def add_item(self, item_id, amount=1):
        self.inventory[item_id] = self.inventory.get(item_id, 0) + amount

    def remove_item(self, item_id, amount=1):
        if self.inventory.get(item_id, 0) < amount:
            raise ValueError(f"Not enough {item_id} in inventory.")
        remaining = self.inventory[item_id] - amount
        if remaining:
            self.inventory[item_id] = remaining
        else:
            del self.inventory[item_id]

    @property
    def exp_to_next(self):
        """EXP needed to fill the bar at the current level (grows linearly)."""
        return EXP_PER_LEVEL * self.lvl

    def gain_exp(self, amount):
        """Add EXP, levelling up (and keeping the surplus) as the bar fills.

        Every level raises max HP by HP_PER_LEVEL and heals that much if alive.
        """
        self.exp += amount
        while self.exp >= self.exp_to_next:
            self.exp -= self.exp_to_next
            self.lvl += 1
            self.max_hp += HP_PER_LEVEL
            if self.is_alive:
                self.heal(HP_PER_LEVEL)
