from src.ui import keys, ui
from src.gameplay.npc import create_team
from src.gameplay.player import Player


def main():
    if not keys.arrows_supported():
        print("Arrow keys need a real terminal (in PyCharm: enable 'Emulate terminal")
        print("in output console' in the run configuration). Type numbers instead.")
        input("[Press Enter to continue]")
    player = Player(ui.ask_name(), 20, 1, 0)
    ui.run_introduction(player.name)
    team = create_team()
    while True:
        action = ui.show_menu(
            "Main menu",
            ["Talk to Max", "Team", "Quit"],
            above=ui.render_status(player),
        )
        if action == "Talk to Max":
            ui.run_dialogue("max", "first_meeting", player)
        elif action == "Team":
            ui.clear_screen()
            ui.show_team(team)
            ui.wait_for_enter()
        else:
            break


if __name__ == "__main__":
    try:
        main()
    except (KeyboardInterrupt, EOFError):
        print()
