
■, U+25A0
█, U+2588
• Bash / Zsh: printf '\u25A0\n' or printf '\u2588\n'
• Python: print("\u25A0") or print("\u2588")

## dodge

```python
from src.minigames.dodge import play_attack_minigame, Attack

player_hp = 100
hits = play_attack_minigame(
    room=(5, 14),
    attack_pattern=[
        Attack("left", frequency=3, speed=1),
        Attack("down", frequency=7, speed=2),
    ],
    shield=False, # player_has_shield,
    duration=30,
)

player_hp -= hits
```


```
▲ ▼ ◀ ▶ Dodje attack minigame
████████████████
██          < ██
██  o    <    ██
██         <  ██
████████████████


with shield ︹︺﹞﹝
████████████████
██          < ██
██  o﹝  <    ██
██         <  ██
████████████████
```

input:
- room dimensions
- attack pattern (modular types)
  - speed, freqency, direction
- e.g. if you have a shield 
- 

output:
- number of hits
-

##