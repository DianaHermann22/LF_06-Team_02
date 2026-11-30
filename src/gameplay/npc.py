class NPC:
    def __init__(self, name, role, hp, affection):
        self.name = name
        self.role = role
        self.hp = hp
        self.affection = affection


def create_team():
    return [
        NPC("Max", "Mage", 15, 60),
        NPC("Luca", "Cleric", 10, 50),
        NPC("Diana", "Warrior", 30, 50),
        NPC("Furkan", "Thief", 20, 50),
    ]
