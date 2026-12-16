"""The Notifications tab's backend: every notification the automations and scripts can send (notify_inventory), every
one sent (notify_history), and the two joined."""

from __future__ import annotations

from pathlib import Path
import time
from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.core import Context, HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.easy_alerts import notify_inventory as inv
from custom_components.easy_alerts.const import DOMAIN
from custom_components.easy_alerts.hub import Hub

LEAK = {
    "id": "leak1", "alias": "Leak",
    "triggers": [{"trigger": "event", "event_type": "leak"}],
    "actions": [{
        "choose": [{"conditions": [{"condition": "template", "value_template": "{{ trigger.event.data.where == 'k' }}"}],
                    "sequence": [{"action": "notify.mobile_app_s23",
                                  "data": {"title": "Leak", "message": "Kitchen: {{ trigger.event.data.where }}"}}]}],
        "default": [{"if": [{"condition": "template", "value_template": "{{ true }}"}],
                     "then": [{"repeat": {"count": 1, "sequence": [{"parallel": [
                         {"action": "persistent_notification.create", "data": {"message": "Water!"}},
                         {"action": "script.tell_parents"}]}]}}]}],
    }, {"action": "notify.mobile_app_old", "enabled": False, "data": {"message": "never"}}],
}
DOOR = {  # YAML, no id: shown, can't be edited
    "alias": "Doorbell", "triggers": [{"trigger": "event", "event_type": "door"}],
    "actions": [{"action": "tts.speak", "target": {"entity_id": "tts.google"},
                 "data": {"media_player_entity_id": "media_player.kitchen", "message": "Someone is at the door"}},
                {"action": "notify.mobile_app_s23", "data": {"message": "clear_notification", "data": {"tag": "x"}}}],
}
QUIET = {"id": "quiet", "alias": "Lights", "triggers": [{"trigger": "event", "event_type": "q"}],
         "actions": [{"action": "light.turn_on", "target": {"entity_id": "light.x"}}]}
SCRIPTS = {"tell_parents": {"alias": "Tell parents", "sequence": [
    {"action": "notify.mobile_app_pixel", "data": {"message": "Parents: water"}},
    {"action": "notify.mobile_app_s23", "data": {"message": "Kim: water"}}]}}


def test_find_calls_nested() -> None:
    calls, scripts = inv.find_calls(LEAK["actions"])
    got = {c["path"]: (c["type"], c["to"], c["enabled"]) for c in calls}
    assert got == {
        "actions.0.choose.0.sequence.0": ("phone", ["notify.mobile_app_s23"], True),
        "actions.0.default.0.then.0.repeat.sequence.0.parallel.0": ("persistent", ["the bell"], True),
        "actions.1": ("phone", ["notify.mobile_app_old"], False),
    }
    assert scripts == ["script.tell_parents"]
    calls, _ = inv.find_calls(DOOR["actions"])
    assert [(c["type"], c["to"]) for c in calls] == [("speech", ["media_player.kitchen"])], "a phone command isn't one"
    calls, _ = inv.find_calls([{"action": "notify.{{ who }}", "data": {"message": "hi"}},
                               {"action": "notify.send_message", "target": {"entity_id": ["notify.a", "notify.b"]}, "data": {"message": "m"}},
                               {"action": "easy_alerts.show", "data": {"targets": ["kitchen"], "phones": ["mobile_app_s23"], "message": "x"}},
                               {"action": "media_player.play_media", "target": {"entity_id": "media_player.echo"},
                                "data": {"media_content_id": "Dinner", "media_content_type": "music", "extra": {"announce": True}}},
                               {"action": "media_player.play_media", "data": {"media_content_id": "song"}},
                               {"action": "notify.alexa_media_echo", "data": {"message": "Hi", "data": {"type": "announce"}}}])
    assert [(c["type"], c["to"], c["templated"]) for c in calls] == [
        ("notify", [], True), ("notify", ["notify.a", "notify.b"], False),
        ("easy_alerts", ["kitchen", "notify.mobile_app_s23"], False), ("speech", ["media_player.echo"], False),
        ("speech", ["notify.alexa_media_echo"], False)]


def test_read_ui_ids(tmp_path: Path) -> None:
    (tmp_path / "automations.yaml").write_text("- id: a1\n  alias: A\n- alias: no id\n")
    (tmp_path / "scripts.yaml").write_text("s1:\n  sequence: []\n")
    got = inv._read_ui_ids(str(tmp_path / "automations.yaml"), str(tmp_path / "scripts.yaml"))  # noqa: SLF001
    assert got == {"automation": {"a1"}, "script": {"s1"}}
    assert inv._read_ui_ids(str(tmp_path / "x.yaml"), str(tmp_path / "y.yaml")) == {"automation": set(), "script": set()}  # noqa: SLF001


async def _setup(hass: HomeAssistant, monkeypatch, automations: list[dict] | None = None) -> Hub:
    monkeypatch.setattr(inv, "_read_ui_ids", lambda *_: {"automation": {"leak1", "quiet"}, "script": {"tell_parents"}})
    for p in ("mobile_app_s23", "mobile_app_pixel"):
        hass.services.async_register("notify", p, lambda c: None)
    hass.services.async_register("tts", "speak", lambda c: None)
    assert await async_setup_component(hass, "persistent_notification", {})
    assert await async_setup_component(hass, "script", {"script": SCRIPTS})
    assert await async_setup_component(hass, "automation", {"automation": automations or [LEAK, DOOR, QUIET]})
    assert await async_setup_component(hass, DOMAIN, {})
    e = MockConfigEntry(domain=DOMAIN, title="Easy Alerts & Popups", data={})
    e.add_to_hass(hass)
    assert await hass.config_entries.async_setup(e.entry_id)
    await hass.async_block_till_done()
    return hass.data[DOMAIN]


async def _ws(hass, hass_ws_client):
    client = await hass_ws_client(hass)

    async def ws(**m: Any) -> dict[str, Any]:
        await client.send_json_auto_id(m)
        return await client.receive_json()
    return ws


async def test_sources_and_sent_joined(hass: HomeAssistant, hass_ws_client, monkeypatch) -> None:
    hub = await _setup(hass, monkeypatch)
    ws = await _ws(hass, hass_ws_client)
    r = (await ws(type=f"{DOMAIN}/admin/notify_sources"))["result"]
    by = {s["entity_id"]: s for s in r["sources"]}
    assert set(by) == {"automation.leak", "automation.doorbell", "script.tell_parents"}, "Lights sends nothing"
    assert by["automation.leak"]["kind"] == "ui" and by["automation.leak"]["id"] == "leak1"
    assert by["automation.doorbell"]["kind"] == "yaml" and by["script.tell_parents"]["kind"] == "ui"
    assert by["automation.leak"]["via"] == ["script.tell_parents"] and by["script.tell_parents"]["used_by"] == ["automation.leak"]
    assert all("_raw" not in c for s in r["sources"] for c in s["calls"])
    assert r["summary"]["calls"] == 6 and r["summary"]["never"] == 5, "the switched-off call isn't 'never sent'"

    hass.bus.async_fire("leak", {"where": "k"})
    await hass.async_block_till_done()
    hass.bus.async_fire("leak", {"where": "garden"})  # the default branch: the bell, and the script's two phones
    await hass.async_block_till_done()
    await hass.services.async_call("notify", "mobile_app_pixel", {"message": "From Node-RED"}, blocking=True)  # no run
    hass.bus.async_fire("door", {})
    await hass.async_block_till_done()

    h = (await ws(type=f"{DOMAIN}/admin/notify_history", sends_only=True))["result"]
    got = [(e["kind"], e.get("message"), (e.get("source") or {}).get("entity_id"), (e.get("source") or {}).get("path"))
           for e in h["items"]]
    assert ("notify", "Kitchen: k", "automation.leak", "actions.0.choose.0.sequence.0") in got
    assert ("notify", "Kim: water", "script.tell_parents", "sequence.1") in got, "the text picks the script's call, not the automation's"
    assert ("notify", "Parents: water", "script.tell_parents", "sequence.0") in got
    assert ("persistent", "Water!", "automation.leak", "actions.0.default.0.then.0.repeat.sequence.0.parallel.0") in got
    assert ("speech", "Someone is at the door", "automation.doorbell", "actions.0") in got
    assert ("notify", "From Node-RED", None, None) in got
    assert not any(e.get("message") == "clear_notification" for e in h["items"]), "phone commands aren't kept"

    r = (await ws(type=f"{DOMAIN}/admin/notify_sources"))["result"]
    calls = {(s["entity_id"], c["path"]): c for s in r["sources"] for c in s["calls"]}
    assert calls[("automation.leak", "actions.0.choose.0.sequence.0")]["stats"]["d1"] == 1
    assert calls[("automation.leak", "actions.0.choose.0.sequence.0")]["never"] is False
    assert r["unknown"] == [{"to": "notify.mobile_app_pixel", "count": 1, "last": pytest.approx(time.time(), abs=60)}]
    assert r["summary"]["unknown"] == 1 and r["summary"]["never"] == 0

    only = (await ws(type=f"{DOMAIN}/admin/notify_history", recipient="notify.mobile_app_pixel"))["result"]["items"]
    assert {e["message"] for e in only} == {"Parents: water", "From Node-RED"}
    assert [e["message"] for e in (await ws(type=f"{DOMAIN}/admin/notify_history", unknown=True))["result"]["items"]] == ["From Node-RED"]
    assert len((await ws(type=f"{DOMAIN}/admin/notify_history", source="script.tell_parents"))["result"]["items"]) == 2
    assert hub.diagnostics()["notification_history"]


async def test_easy_alerts_own_sends_kept_and_marked(hass: HomeAssistant, hass_ws_client, monkeypatch) -> None:
    hub = await _setup(hass, monkeypatch)
    ws = await _ws(hass, hass_ws_client)
    ctx = Context()
    hass.bus.async_fire("automation_triggered", {"entity_id": "automation.leak"}, context=ctx)
    await hass.services.async_call(DOMAIN, "show", {"id": "door", "message": "Front door", "phones": ["mobile_app_s23"]},
                                   blocking=True, context=ctx)
    await hass.async_block_till_done()
    items = (await ws(type=f"{DOMAIN}/admin/notify_history"))["result"]["items"]
    show = next(e for e in items if e["kind"] == "show")
    assert show["sent_by"] == ["automation.leak"] and show["what"] == "banner" and "notify.mobile_app_s23" in show["to"]
    push = next(e for e in items if e["kind"] == "notify")
    assert push["by_us"] == "popup door" and "source" not in push
    assert not hub.matcher.notify.entries(), "its own phone push isn't a notification for rule sets"


async def test_test_send(hass: HomeAssistant, hass_ws_client, monkeypatch) -> None:
    await _setup(hass, monkeypatch)
    got: list[dict] = []
    hass.services.async_register("notify", "mobile_app_s23", lambda c: got.append(dict(c.data)))
    ws = await _ws(hass, hass_ws_client)
    path = "actions.0.choose.0.sequence.0"
    p = (await ws(type=f"{DOMAIN}/admin/notify_test", entity_id="automation.leak", path=path))["result"]["preview"]
    assert p["action"] == "notify.mobile_app_s23" and p["data"]["title"] == "Leak"
    assert p["errors"] and "trigger" in p["errors"][0], "needs its run's trigger: left as written, and said"
    assert not got
    r = await ws(type=f"{DOMAIN}/admin/notify_test", entity_id="automation.leak", path=path, confirm=True)
    await hass.async_block_till_done()
    assert r["result"]["sent"] and got and got[0]["title"] == "Leak"
    items = (await ws(type=f"{DOMAIN}/admin/notify_history"))["result"]["items"]
    assert items[0]["by_us"] == "test send"
    assert not (await ws(type=f"{DOMAIN}/admin/notify_test", entity_id="automation.leak", path="nope"))["success"]
    r = (await ws(type=f"{DOMAIN}/admin/notify_render", texts=["{{ 1 + 1 }}", "{{ trigger.x }}", "plain"]))["result"]
    assert r["texts"] == ["2", None, "plain"]


async def test_blueprint_actions_found(hass: HomeAssistant, hass_ws_client, monkeypatch, tmp_path: Path) -> None:
    bp = tmp_path / "blueprints" / "automation" / "test"
    bp.mkdir(parents=True)
    (bp / "notify.yaml").write_text(
        "blueprint:\n  name: Notify\n  domain: automation\n  input:\n    who: {}\n    text: {}\n"
        "triggers:\n  - trigger: event\n    event_type: bp\nactions:\n  - action: !input who\n    data:\n      message: !input text\n")
    hass.config.config_dir = str(tmp_path)
    await _setup(hass, monkeypatch, [{"id": "b1", "alias": "From blueprint", "use_blueprint": {
        "path": "test/notify.yaml", "input": {"who": "notify.mobile_app_s23", "text": "Hello"}}}])
    ws = await _ws(hass, hass_ws_client)
    s = (await ws(type=f"{DOMAIN}/admin/notify_sources"))["result"]["sources"]
    b = next(x for x in s if x["entity_id"] == "automation.from_blueprint")
    assert b["kind"] == "blueprint" and b["blueprint"] == "test/notify.yaml"
    assert [(c["action"], c["message"]) for c in b["calls"]] == [("notify.mobile_app_s23", "Hello")]


async def test_history_kept_limited_and_settings(hass: HomeAssistant, hass_ws_client, hass_storage, monkeypatch) -> None:
    old = time.time() - 40 * 86400
    hass_storage["easy_alerts_history"] = {"version": 1, "key": "easy_alerts_history", "data": {"seq": 2, "items": [
        {"n": 2, "t": time.time() - 60, "kind": "notify", "to": ["notify.x"], "message": "kept"},
        {"n": 1, "t": old, "kind": "notify", "to": ["notify.x"], "message": "too old"}]}}
    hub = await _setup(hass, monkeypatch)
    assert [e["message"] for e in hub.notify_history.items] == ["kept"], "30 days by default"
    ws = await _ws(hass, hass_ws_client)
    assert (await ws(type=f"{DOMAIN}/admin/settings", history_max=100, history_text=False))["success"]
    st = (await ws(type=f"{DOMAIN}/admin/state"))["result"]["settings"]
    assert st["history_max"] == 100 and st["history_text"] is False and st["history_days"] == 30
    for i in range(150):
        hub.notify_history.add({"kind": "notify", "to": ["notify.x"], "title": f"t{i}", "message": "secret"})
    assert len(hub.notify_history.items) == 100 and "message" not in hub.notify_history.items[0]
    assert hub.notify_history.items[0]["title"] == "t149"
    assert (await ws(type=f"{DOMAIN}/admin/notify_history_clear"))["success"]
    assert hub.notify_history.items == []


async def test_first_start_takes_the_popup_history(hass: HomeAssistant, hass_storage, monkeypatch) -> None:
    hass_storage["easy_alerts.devices"] = {"version": 1, "key": "easy_alerts.devices", "data": {"activity": [
        {"t": int(time.time()) - 30, "kind": "show", "popup_id": "door", "title": "Door", "screens": 1, "targets": ["kitchen"]}]}}
    hub = await _setup(hass, monkeypatch)
    h = [e for e in hub.notify_history.items if e.get("popup_id") == "door"]
    assert h and h[0]["to"] == ["kitchen"]
