from src.gameplay.gamestate_manager import GameStateManager
from src.gameplay.npc import create_team
from src.gameplay.player import BASE_MAX_HP, Player
from src.ui import keys, ui


def main():
    if not keys.arrows_supported():
        print("Arrow keys need a real terminal (in PyCharm: enable 'Emulate terminal")
        print("in output console' in the run configuration). Type numbers instead.")
        input("[Press Enter to continue]")
    player = Player(ui.ask_name(), BASE_MAX_HP, 1, 0)
    ui.run_introduction(player.name)
    GameStateManager(player, create_team()).run()


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
