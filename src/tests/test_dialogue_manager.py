import json

import pytest

from src.gameplay import dialogue_manager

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
