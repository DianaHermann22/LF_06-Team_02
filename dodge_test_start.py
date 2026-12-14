from src.minigames.dodge import play_attack_minigame, Attack

player_hp = 100
hits = play_attack_minigame(
    room=(15, 30),
    attack_pattern=[
        Attack("left", frequency=3, speed=1, lane="random"),
        Attack("down", frequency=5, speed=2, lane="random"),
    ],
    shield=False, # player_has_shield,
    duration=30,
)

player_hp -= hits