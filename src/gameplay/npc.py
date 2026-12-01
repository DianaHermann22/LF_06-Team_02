class NPC:
    def __init__(self, name, role, hp, affection):
        self.name = name
        self.role = role
        self.hp = hp
        self.max_hp = hp
        self.affection = affection

    @property
    def is_alive(self):
        return self.hp > 0

    def take_damage(self, amount):
        dealt = min(amount, self.hp)
        self.hp -= dealt
        return dealt

    def heal(self, amount):
        restored = min(amount, self.max_hp - self.hp)
        self.hp += restored
        return restored


def create_team():
    return [
        NPC("Max", "Mage", 15, 60),
        NPC("Luca", "Cleric", 10, 50),
        NPC("Diana", "Warrior", 30, 50),
        NPC("Furkan", "Thief", 20, 50),
    ]
