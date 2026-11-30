EXP_PER_LEVEL = 100


class Player:
    def __init__(self, name, hp, lvl, exp):
        self.name = name
        self.hp = hp
        self.lvl = lvl
        self.exp = exp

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
