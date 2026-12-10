"""The Python rule engine gives the same answers as Easy Alert Card's own (tests/fixtures/parity.json is written by
the card's engine: /shared/user/code/_tests/easyalert-parity.mjs)."""

from __future__ import annotations

from datetime import datetime, timezone
import json
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import pytest

from custom_components.easy_alerts import engine

FIX = json.loads((Path(__file__).parent / "fixtures" / "parity.json").read_text(encoding="utf-8"))


def _world(fx: dict) -> engine.World:
    def st(s: dict) -> Any:
        lc = datetime.fromisoformat(s["last_changed"].replace("Z", "+00:00"))
        return SimpleNamespace(entity_id=s["entity_id"], state=s["state"], attributes=s["attributes"], last_changed=lc)

    ents, devs, areas, floors = fx["entities"], fx["devices"], fx["areas"], fx["floors"]
    return engine.World(
        {k: st(v) for k, v in fx["states"].items()},
        datetime.fromtimestamp(fx["now_ms"] / 1000, tz=timezone.utc),
        lambda e: ents.get(e),
        lambda d: (devs.get(d) or {}).get("area_id"),
        lambda a: areas.get(a),
        lambda f: (floors.get(f) or {}).get("name"),
    )


W = _world(FIX)


@pytest.mark.parametrize("case", FIX["cases"], ids=[c["name"] for c in FIX["cases"]])
def test_same_as_the_card(case: dict) -> None:
    got = engine.profile_matches(W, case["conf"])
    assert [got[str(i)] for i in range(len(case["expect"]))] == case["expect"]


def test_left_to_the_screen() -> None:
    """Notification rule sets, templates and on_change alerts aren't checked here (None: the screen checks them)."""
    conf = {"alerts": [{"rule_set": "n"}, {"entity": "lock.front_door", "state": "{{ 'unlocked' }}"}, {"entity": "lock.front_door", "on_change": True},
                       {"entity": "lock.front_door", "state": "unlocked"}],
            "rule_sets": [{"id": "n", "watch": "notifications", "groups": []}]}
    assert engine.profile_matches(W, conf) == {"0": None, "1": None, "2": None, "3": ["lock.front_door"]}


def test_js_conversions() -> None:
    assert engine.num("12abc") == 12 and engine.num("abc") is None and engine.num(" -3.5e2x") == -350
    assert engine.js_str(18.0) == "18" and engine.js_str(0.1) == "0.1" and engine.js_str(True) == "true"
    assert engine.parse_timestamp("1700000000") == 1700000000000 and engine.parse_timestamp("unknown") is None
