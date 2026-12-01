import json
from pathlib import Path

EVENTS_FILE = Path(__file__).parent.parent / "data" / "events.json"


def load_events():
    return json.loads(EVENTS_FILE.read_text(encoding="utf-8"))


def pick_event(events, rng):
    event_id = rng.choice(sorted(events))
    return event_id, events[event_id]
