"""The Status tab: gaps and problems in what's set up."""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.setup import async_setup_component

from custom_components.easy_alerts.const import DOMAIN
from custom_components.easy_alerts.hub import Hub
from tests.test_init import _setup


async def test_status_finds_gaps_and_problems(hass: HomeAssistant, hass_ws_client) -> None:
    hass.services.async_register("notify", "mobile_app_s23", lambda c: None)
    hass.states.async_set("binary_sensor.door", "off")
    hass.states.async_set("media_player.kitchen", "idle")
    assert await async_setup_component(hass, "script", {"script": {
        "ring": {"sequence": [{"action": "easy_alerts.show", "data": {"popup": "doorbel"}},
                              {"action": "easy_alerts.show", "data": {"popup": "chime", "style": "nope"}}]}}})
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    hub.set_named("doorbell", {"message": "Door", "phones": ["mobile_app_gone"]})
    hub.set_named("chime", {"message": "Ding", "targets": ["ghost"]})
    hub.set_named("spare", {"message": "Not used"})
    hub.set_library(rule_sets=[{"id": "doors", "groups": []}])
    hub.set_alerts([
        {"id": "ok", "name": "Door", "entity": "binary_sensor.door", "state": "on", "popup": "doorbell", "style": "warning"},
        {"id": "lost", "name": "Lost", "entity": "binary_sensor.gone", "popup": "missing", "style": "no-such-style"},
        {"id": "rs", "name": "Rule set", "rule_set": "nope"},
        {"id": "alone", "name": "Alone", "entity": "binary_sensor.door"},
        {"id": "off", "name": "Off", "entity": "binary_sensor.door", "enabled": False}])
    hub.set_target("main", {"everyone": True, "alerts": ["ok", "lost", "rs"], "phones": ["mobile_app_s23", "mobile_app_old"],
                            "speakers": [{"entity": "media_player.kitchen"}, {"entity": "media_player.gone"}]})
    hub.set_target("empty", {"users": []})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/status"})
    r = (await client.receive_json())["result"]
    got = {(f["level"], f["kind"], f["key"], f["text"].split(",")[0].split(":")[0]) for f in r["found"]}
    want = {
        ("problem", "alert", "lost", "Shows the popup “missing”"), ("problem", "alert", "lost", "Uses the style “no-such-style”"),
        ("problem", "alert", "lost", "Watches binary_sensor.gone"), ("problem", "alert", "rs", "Uses the rule set “nope”"),
        ("gap", "alert", "alone", "Isn't in any target"),
        ("problem", "target", "main", "Pushes to notify.mobile_app_old"), ("problem", "target", "main", "Speaks on media_player.gone"),
        ("gap", "target", "empty", "Has no alerts (none picked"), ("gap", "target", "empty", "Names nobody"),
        ("problem", "automation", "script.ring", "Shows the popup “doorbel”"), ("problem", "automation", "script.ring", "Uses the style “nope”"),
        ("problem", "popup", "doorbell", "Pushes to notify.mobile_app_gone"), ("problem", "popup", "chime", "Goes to the target “ghost”"),
        ("gap", "popup", "spare", "No alert"),
    }
    assert got == want, sorted(got ^ want)
    assert r["problems"] == 10 and r["gaps"] == 4
    assert r["found"][0]["level"] == "problem", "problems first"
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/state"})
    st = (await client.receive_json())["result"]["status"]
    assert st == {"problems": 10, "gaps": 4}


async def test_status_clean(hass: HomeAssistant, hass_ws_client) -> None:
    hass.states.async_set("binary_sensor.door", "off")
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    hub.set_named("doorbell", {"message": "Door"})
    hub.set_alerts([{"id": "a", "entity": "binary_sensor.door", "state": "on", "popup": "doorbell", "style": "d:doorbell"}])
    hub.set_target("all", {"everyone": True, "alerts": ["a"]})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/status"})
    r: dict[str, Any] = (await client.receive_json())["result"]
    assert r == {"found": [], "problems": 0, "gaps": 0}


async def test_status_export(hass: HomeAssistant, hass_ws_client) -> None:
    hass.services.async_register("notify", "mobile_app_s23", lambda c: None)
    hass.states.async_set("event.front_ding", "2026-12-16T10:00:00+00:00", {"event_type": "ring", "device_class": "doorbell"})
    assert await async_setup_component(hass, "script", {"script": {"ring": {"sequence": [
        {"action": "easy_alerts.show", "data": {"popup": "doorbell", "title": "Door"}}]}}})
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    hub.set_named("doorbell", {"message": "Door"})
    hub.set_alerts([{"id": "a", "entity": "event.front_ding", "popup": "doorbell"}, {"id": "b", "entity": "binary_sensor.gone"}])
    hub.set_target("all", {"everyone": True, "alerts": ["a", "b"]})
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/status_export"})
    r = (await client.receive_json())["result"]
    assert r["easy_alerts_status"] == 1 and r["problems"] == 1 and r["found"][0]["key"] == "b"
    assert r["setup"]["kind"] == "backup" and {a["id"] for a in r["setup"]["alerts"]} == {"a", "b"}
    assert r["watched_entities"] == {"event.front_ding": {"state": "2026-12-16T10:00:00+00:00", "name": None,
                                                          "device_class": "doorbell", "event_type": "ring"},
                                     "binary_sensor.gone": None}
    assert r["automation_calls"] == [{"source": "script.ring", "name": "ring", "kind": "yaml", "on": True,
                                      "path": "sequence.0", "action": "easy_alerts.show", "popup": "doorbell",
                                      "title": "Door", "to": ["every screen"], "enabled": True}]
    assert "mobile_app_s23" in r["notify_services"]


async def test_an_addons_tab_and_findings(hass, hass_ws_client) -> None:
    """An add-on (Easy Alerts TV) adds a tab to the page and its findings to the Status tab."""
    from custom_components.easy_alerts.const import ADDONS, DOMAIN  # noqa: PLC0415

    from .test_init import _setup  # noqa: PLC0415

    await _setup(hass)
    hass.data[ADDONS] = {"tv": {"tab": "tvs", "title": "TVs", "module": "/x/tab.js",
                                "status": lambda h: [{"level": "problem", "name": "Easy Alerts TV", "text": "Den: offline."}]},
                         "bad": {"title": "Bad", "status": lambda h: 1 / 0}}
    c = await hass_ws_client(hass)
    await c.send_json_auto_id({"type": f"{DOMAIN}/admin/state"})
    r = (await c.receive_json())["result"]
    assert r["addons"] == [{"id": "tv", "tab": "tvs", "title": "TVs", "icon": "", "module": "/x/tab.js"}], "only one with a module is a tab"
    await c.send_json_auto_id({"type": f"{DOMAIN}/admin/status"})
    found = (await c.receive_json())["result"]["found"]
    tv = [f for f in found if f["kind"] == "addon"]
    assert {(f["name"], f["tab"]) for f in tv} == {("Easy Alerts TV", "tvs"), ("Bad", "bad")}
    assert any(f["text"] == "Den: offline." for f in tv) and any("check failed" in f["text"] for f in tv)
