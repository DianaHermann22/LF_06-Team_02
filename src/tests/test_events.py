import json
import random

from src.gameplay import events

EVENTS = {
    "b": {"title": "B", "description": "d", "choices": []},
    "a": {"title": "A", "description": "d", "choices": []},
    "c": {"title": "C", "description": "d", "choices": []},
}


def test_load_events(tmp_path, monkeypatch):
    path = tmp_path / "events.json"
    path.write_text(json.dumps(EVENTS), encoding="utf-8")
    monkeypatch.setattr(events, "EVENTS_FILE", path)
    assert events.load_events() == EVENTS


def test_pick_event_deterministic_and_valid():
    first = events.pick_event(EVENTS, random.Random(3))
    second = events.pick_event(EVENTS, random.Random(3))
    assert first == second
    event_id, event = first
    assert EVENTS[event_id] is event
