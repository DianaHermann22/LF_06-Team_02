# LF_06-Team_02 - Terminal RPG

# THIS IS A PROTOTYPE DEMO


```bash
python .\src\test_dodge_mini_game.py
```

```bash
cd ./src
pytest ./tests/
```

Run the whole test suite from the repo root and start the game (needs a real terminal for arrow keys):

```bash
python -m pytest -q
python -m src.main
```



## Overview

### Tech

- just in Terminan; mainly/only just text-based
- in Python
- backend & tests first, GUI is optional
- Run from the repo root with `python -m src.main` (needs a real terminal for arrow keys), driven by JSON data files and a `GameState` state machine.

### Story

- Character driven dungeon diving, rouge like
- different classes - optional
- many random encounters / events
- we (the group) are npcs
- 3 Regions with each 10 Lvl's -- 30 lvl total
- 1 encounter or event per lvl
- Steps through levels one by one, running either a combat encounter or a random event (plus optional level dialogue).


## The Game and Loop

- Start
- Choosing a name
- Choosing a class (optional, later implementation)
- Intro text
- The Loop:
- Description of the Situation
- you are given options
- your standard options like menu, and checking your team
- At the hub, you can talk to your team, continue the journey, view your team, open inventory, or quit.
- situation specific options
- In combat, pick `attack` (`Strike`) or `guard` (halves hero damage) while NPCs and enemies take turns; in events, pick situational options (some needing a living Furkan).
- after your choice the outcome is described
- Outcomes move you to the next level, trigger victory/sacrifice/game-over endings, or end the run if your HP hits `0`.

```