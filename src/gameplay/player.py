EXP_PER_LEVEL = 100


class Player:
    def __init__(self, name, hp, lvl, exp):
        self.name = name
        self.hp = hp
        self.max_hp = hp
        self.lvl = lvl
        self.exp = exp
        self.inventory = {}

    def take_damage(self, amount):
        self.hp = max(0, self.hp - amount)

    def heal(self, amount):
        self.hp = min(self.max_hp, self.hp + amount)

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
        """Add EXP, levelling up (and keeping the surplus) as the bar fills."""
        self.exp += amount
        while self.exp >= self.exp_to_next:
            self.exp -= self.exp_to_next
            self.lvl += 1
