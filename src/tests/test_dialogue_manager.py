import json

import pytest

from src.gameplay import dialogue_manager
from src.gameplay.npc import NPC
from src.gameplay.player import Player

TEST_DIALOGUES = {
    "max": {
        "first_meeting": {
            "start": "greeting",
            "nodes": {
                "greeting": {
                    "speaker": "Max",
                    "text": "We have to hurry.",
                    "choices": [
                        {"text": "ok", "next": "ok"},
                        {"text": "nuh uh", "next": "no"},
                    ],
                },
                "ok": {"speaker": "Max", "text": "Let's go.", "choices": []},
                "no": {"speaker": "Max", "text": "Too bad.", "choices": []},
            },
        },
        "second_meeting": {
            "start": "hello",
            "nodes": {
                "hello": {"speaker": "Max", "text": "Back again?", "choices": []},
            },
        },
    }
}


class TestDialogueManager:
    @pytest.fixture(autouse=True)
    def dialogue_file(self, tmp_path, monkeypatch):
        path = tmp_path / "dialogues.json"
        path.write_text(json.dumps(TEST_DIALOGUES), encoding="utf-8")
        monkeypatch.setattr(dialogue_manager, "DIALOGUES_FILE", path)

    @pytest.fixture
    def greeting_node(self):
        return TEST_DIALOGUES["max"]["first_meeting"]["nodes"]["greeting"]

    def run(self, npc_id, conversation_id, inputs):
        answers = iter(inputs)
        output = []
        dialogue_manager.run_dialogue(
            npc_id,
            conversation_id,
            input_fn=lambda prompt: next(answers),
            output_fn=output.append,
        )
        return output

    def test_load_dialogues_returns_file_content(self):
        assert dialogue_manager.load_dialogues() == TEST_DIALOGUES

    def test_get_random_dialogue_filters_by_npc(self):
        dialogues = {
            "random_dialogues": [
                {"speaker": "Max", "text": "A spell."},
                {"speaker": "Luca", "text": "A prayer."},
                {"speaker": "Max", "text": "Another spell."},
            ]
        }

        class LastChoice:
            def choice(self, options):
                return options[-1]

        selected = dialogue_manager.get_random_dialogue("max", LastChoice(), dialogues)
        assert selected == ("line", {"speaker": "Max", "text": "Another spell."})

    def test_get_random_dialogue_without_matching_npc_returns_none(self):
        assert dialogue_manager.get_random_dialogue(
            "Diana", dialogues={"random_dialogues": []}
        ) is None

    def test_get_random_dialogue_includes_specific_conversations(self):
        dialogues = {
            "luca": {
                "apprentice_help": {
                    "start": "offer",
                    "nodes": {"offer": {"speaker": "Luca", "text": "Help?", "choices": []}},
                }
            },
            "random_dialogues": [{"speaker": "Luca", "text": "A prayer."}],
        }

        class FirstChoice:
            def choice(self, options):
                return options[0]

        assert dialogue_manager.get_random_dialogue(
            "luca", FirstChoice(), dialogues
        ) == ("conversation", "apprentice_help")

    def test_run_dialogue_applies_effect_on_reached_node(self, tmp_path, monkeypatch):
        dialogues = {
            "max": {
                "first_meeting": {
                    "start": "greeting",
                    "nodes": {
                        "greeting": {
                            "speaker": "Max",
                            "text": "Would you like my brew?",
                            "choices": [{"text": "Yes", "next": "brew"}],
                        },
                        "brew": {
                            "speaker": "Max",
                            "text": "Take it.",
                            "effect": {
                                "type": "give_item",
                                "item": "maxs_dizzying_brew",
                                "message": "Brew added.",
                            },
                            "choices": [],
                        },
                    },
                }
            }
        }
        path = tmp_path / "dialogues.json"
        path.write_text(json.dumps(dialogues), encoding="utf-8")
        monkeypatch.setattr(dialogue_manager, "DIALOGUES_FILE", path)
        player = Player("Hero", 20, 1, 0)
        answers = iter(["1"])
        output = []

        dialogue_manager.run_dialogue(
            "max",
            "first_meeting",
            input_fn=lambda _: next(answers),
            output_fn=output.append,
            player=player,
        )

        assert player.inventory == {"maxs_dizzying_brew": 1}
        assert "Brew added." in output

    def test_heal_dialogue_effect_targets_a_random_injured_teammate(self):
        class LastChoice:
            def choice(self, options):
                return options[-1]

        max_npc = NPC("Max", "Mage", 10, 50)
        max_npc.take_damage(2)
        diana = NPC("Diana", "Warrior", 10, 50)
        furkan = NPC("Furkan", "Thief", 10, 50)
        furkan.take_damage(3)

        result = dialogue_manager.apply_dialogue_effect(
            {"type": "heal_random_teammate", "amount": 1},
            Player("Hero", 20, 1, 0),
            [max_npc, diana, furkan],
            LastChoice(),
        )

        assert furkan.hp == 8
        assert max_npc.hp == 8
        assert diana.hp == 10
        assert result == ["Luca heals Furkan for 1 HP."]

    def test_furkan_dialogue_effect_steals_one_random_inventory_item(self):
        class SuccessfulLastChoice:
            def random(self):
                return 0.1

            def choice(self, options):
                return options[-1]

        player = Player("Hero", 20, 1, 0)
        player.add_item("healing_potion")
        player.add_item("bandage_roll", 2)

        result = dialogue_manager.apply_dialogue_effect(
            {"type": "steal_item", "chance": 0.25},
            player,
            [],
            SuccessfulLastChoice(),
            {"bandage_roll": {"name": "Bandage Roll"}},
        )

        assert player.inventory == {"healing_potion": 1, "bandage_roll": 1}
        assert result == ["Furkan steals Bandage Roll from your inventory."]

    def test_get_node_returns_requested_node(self):
        dialogue = TEST_DIALOGUES["max"]["first_meeting"]
        assert dialogue_manager.get_node(dialogue, "ok")["text"] == "Let's go."

    def test_get_node_unknown_node_raises(self):
        dialogue = TEST_DIALOGUES["max"]["first_meeting"]
        with pytest.raises(KeyError):
            dialogue_manager.get_node(dialogue, "missing")

    def test_show_node_prints_text_and_numbered_choices(self, greeting_node):
        output = []
        dialogue_manager.show_node(greeting_node, output.append)
        assert output == [
            "Max: We have to hurry.",
            "  1. ok",
            "  2. nuh uh",
        ]

    def test_show_node_without_choices_prints_only_text(self):
        node = TEST_DIALOGUES["max"]["first_meeting"]["nodes"]["ok"]
        output = []
        dialogue_manager.show_node(node, output.append)
        assert output == ["Max: Let's go."]

    @pytest.mark.parametrize("answer, expected", [("1", "ok"), ("2", "no")])
    def test_ask_choice_returns_selected_choice(self, greeting_node, answer, expected):
        choice = dialogue_manager.ask_choice(greeting_node, lambda _: answer, print)
        assert choice["next"] == expected

    def test_ask_choice_repeats_until_valid(self, greeting_node):
        answers = iter(["", "abc", "0", "3", "-1", " 2 "])
        output = []
        choice = dialogue_manager.ask_choice(
            greeting_node, lambda _: next(answers), output.append
        )
        assert choice["next"] == "no"
        assert output == ["Invalid choice."] * 5

    def test_run_dialogue_follows_first_choice(self):
        output = self.run("max", "first_meeting", ["1"])
        assert output[-1] == "Max: Let's go."

    def test_run_dialogue_follows_second_choice(self):
        output = self.run("max", "first_meeting", ["2"])
        assert output[-1] == "Max: Too bad."

    def test_run_dialogue_with_invalid_input_asks_again(self):
        output = self.run("max", "first_meeting", ["x", "1"])
        assert "Invalid choice." in output
        assert output[-1] == "Max: Let's go."

    def test_run_dialogue_selects_conversation_by_name(self):
        output = self.run("max", "second_meeting", [])
        assert output == ["Max: Back again?"]

    def test_run_dialogue_unknown_npc_raises(self):
        with pytest.raises(KeyError):
            self.run("nobody", "first_meeting", [])

    def test_run_dialogue_unknown_conversation_raises(self):
        with pytest.raises(KeyError):
            self.run("max", "nope", [])
