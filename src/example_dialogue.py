from src.gameplay.dialogue_manager import run_dialogue
from src.gameplay.player import Player

if __name__ == "__main__":
    run_dialogue("max", "first_meeting", player=Player("Hero", 20, 1, 0))
