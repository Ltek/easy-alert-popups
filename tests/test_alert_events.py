"""easy_alerts_alert (an alert started, cleared, acknowledged, snoozed) and the acknowledge / snooze actions:
what add-ons such as Easy Alerts TV build on."""

from __future__ import annotations

from typing import Any

from homeassistant.core import Context, HomeAssistant
from homeassistant.exceptions import ServiceValidationError
import pytest

from custom_components.easy_alerts.const import DOMAIN, EVENT_ALERT
from custom_components.easy_alerts.hub import Hub, Screen

from .test_init import _alerts, _setup, _tick


async def _ready(hass: HomeAssistant) -> tuple[Hub, list[dict[str, Any]], list[dict[str, Any]]]:
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "Kitchen", "d", "tab", got.append))
    ev: list[dict[str, Any]] = []
    hass.bus.async_listen(EVENT_ALERT, lambda e: ev.append(dict(e.data)))
    return hub, got, ev


async def test_started_and_cleared_with_the_banner_words(hass: HomeAssistant) -> None:
    hub, _, ev = await _ready(hass)
    hass.states.async_set("binary_sensor.sink_leak", "off", {"friendly_name": "Sink leak"})
    _alerts(hub, [{"name": "Leak", "entity": "binary_sensor.sink_leak", "state": "on", "message": "{name}: water!",
                   "badge_text": "Leak", "priority": "critical", "secondary_text": "Check under the sink"}])
    await _tick(hass)
    await _tick(hass)
    assert ev == [], "nothing at the start"
    hass.states.async_set("binary_sensor.sink_leak", "on", {"friendly_name": "Sink leak"})
    await _tick(hass)
    assert len(ev) == 1
    e = ev[0]
    assert (e["state"], e["alert"], e["name"], e["entity"]) == ("started", "a0", "Leak", "binary_sensor.sink_leak")
    assert (e["label"], e["message"], e["secondary"], e["priority"]) == ("Leak", "Sink leak: water!", "Check under the sink", "critical")
    assert e["targets"] == ["all"] and e["notification"] is False and e["key"].startswith("binary_sensor.sink_leak||")
    await _tick(hass)
    assert len(ev) == 1, "once per start"
    hass.states.async_set("binary_sensor.sink_leak", "off", {"friendly_name": "Sink leak"})
    await _tick(hass)
    assert [x["state"] for x in ev] == ["started", "cleared"] and ev[1]["entity"] == "binary_sensor.sink_leak"


async def test_a_notification_says_its_title_then_its_message(hass: HomeAssistant) -> None:
    hub, _, ev = await _ready(hass)
    hass.services.async_register("notify", "mobile_app_s23", lambda c: None)
    _alerts(hub, [{"name": "All", "rule_set": "all", "message": "{title}", "badge_hide": True, "badge_text": "x"}],
            [{"id": "all", "watch": "notifications", "groups": []}])
    await _tick(hass)
    await _tick(hass)
    ctx = Context()
    hass.bus.async_fire("automation_triggered", {"entity_id": "automation.bypass"}, context=ctx)
    await hass.services.async_call("notify", "mobile_app_s23", {"title": "Bypasses - All Off", "message": "All bypasses are now off."},
                                   blocking=True, context=ctx)
    await _tick(hass)
    e = [x for x in ev if x["state"] == "started"][-1]
    assert (e["message"], e["secondary"], e["label"], e["notification"]) == ("Bypasses - All Off", "All bypasses are now off.", "", True)
    hass.bus.async_fire("automation_triggered", {"entity_id": "automation.x"}, context=(c2 := Context()))
    await hass.services.async_call("notify", "mobile_app_s23", {"message": "Only a message"}, blocking=True, context=c2)
    await _tick(hass)
    e = [x for x in ev if x["state"] == "started"][-1]
    assert (e["message"], e["secondary"]) == ("Only a message", ""), "no title: the message once"


async def test_acknowledge_and_snooze_actions_reach_every_screen_and_fire_the_event(hass: HomeAssistant) -> None:
    hub, got, ev = await _ready(hass)
    hass.states.async_set("binary_sensor.door", "off")
    _alerts(hub, [{"name": "Front door", "entity": "binary_sensor.door", "state": "on", "message": "Door open"}])
    await _tick(hass)
    await _tick(hass)
    hass.states.async_set("binary_sensor.door", "on")
    await _tick(hass)
    res = await hass.services.async_call(DOMAIN, "acknowledge", {"alert": "front door"}, blocking=True, return_response=True)
    assert res == {"entities": ["binary_sensor.door"]}
    await hass.async_block_till_done()
    sync = [x for x in got if x["type"] == "sync"][-1]["data"]
    assert sync["action"] == "dismiss" and sync["key"] == 'binary_sensor.door||||=||"on"' and sync["lsc"].endswith("Z")
    assert ev[-1]["state"] == "acknowledged" and ev[-1]["alert"] == "a0"
    from custom_components.easy_alerts.matcher import _iso_eq  # noqa: PLC0415

    assert _iso_eq(hub.sync["dismiss"][sync["key"]], hass.states.get("binary_sensor.door").last_changed), "muted here too"
    res = await hass.services.async_call(DOMAIN, "snooze", {"alert": "a0", "minutes": 30}, blocking=True, return_response=True)
    await hass.async_block_till_done()
    assert res == {"entities": ["binary_sensor.door"]} and ev[-1]["state"] == "snoozed"
    assert [x for x in got if x["type"] == "sync"][-1]["data"]["action"] == "snooze"
    with pytest.raises(ServiceValidationError, match="No alert"):
        await hass.services.async_call(DOMAIN, "snooze", {"alert": "nope"}, blocking=True)
    with pytest.raises(ServiceValidationError, match="is not on"):
        await hass.services.async_call(DOMAIN, "acknowledge", {"alert": "a0", "entity": "light.x"}, blocking=True)


async def test_a_screens_snooze_fires_the_event_and_a_snoozed_start_does_not(hass: HomeAssistant) -> None:
    hub, _, ev = await _ready(hass)
    hass.states.async_set("light.k", "off")
    _alerts(hub, [{"name": "K", "entity": "light.k", "state": "on", "message": "K"}])
    await _tick(hass)
    await _tick(hass)
    hass.states.async_set("light.k", "on")
    await _tick(hass)
    import time  # noqa: PLC0415

    key = ev[-1]["key"]
    assert hub.apply_sync({"action": "snooze", "key": key, "expiry": (time.time() + 600) * 1000})
    await hass.async_block_till_done()
    assert ev[-1]["state"] == "snoozed"
    hass.states.async_set("light.k", "off")
    await _tick(hass)
    hass.states.async_set("light.k", "on")
    await _tick(hass)
    assert [x["state"] for x in ev] == ["started", "snoozed", "cleared"], "snoozed: it doesn't start again"


async def test_a_popup_alert_carries_its_popups_camera_and_list_active(hass: HomeAssistant) -> None:
    hub, _, ev = await _ready(hass)
    hub.named["front-entry"] = {"card": {"type": "vertical-stack", "cards": [
        {"type": "custom:easy-ring-styler-card", "live_entity": "camera.front_live"}]}}
    hass.states.async_set("binary_sensor.ring", "off")
    hass.states.async_set("binary_sensor.leak", "off")
    _alerts(hub, [{"name": "Ring", "entity": "binary_sensor.ring", "state": "on", "message": "Someone at the door", "popup": "front-entry"},
                  {"name": "Leak", "entity": "binary_sensor.leak", "state": "on", "message": "Leak", "color": "#2196f3"}])
    await _tick(hass)
    await _tick(hass)
    hass.states.async_set("binary_sensor.ring", "on")
    hass.states.async_set("binary_sensor.leak", "on")
    await _tick(hass)
    by = {e["alert"]: e for e in ev if e["state"] == "started"}
    assert by["a0"]["camera"] == "camera.front_live" and by["a0"]["popup"] == "front-entry"
    assert by["a1"]["camera"] == "" and by["a1"]["color"] == "#2196f3"
    assert by["a0"]["style_def"] == {} and by["a0"]["label_hidden"] is False
    hub.styles["blue"] = {"look": "d:toxic", "color": "#123456"}
    hass.states.async_set("binary_sensor.co", "off")
    _alerts(hub, [{"name": "CO", "entity": "binary_sensor.co", "state": "on", "message": "CO!", "style": "blue", "icon": "mdi:molecule-co", "badge_hide": True}])
    await _tick(hass)
    hass.states.async_set("binary_sensor.co", "on")
    await _tick(hass)
    e = [x for x in ev if x["state"] == "started"][-1]
    assert (e["style_def"], e["icon"], e["label_hidden"], e["color"]) == ({"look": "d:toxic", "color": "#123456"}, "mdi:molecule-co", True, "#123456")
    assert e["accent"] == "#123456", "the style's colour first"
    m = hub.matcher
    assert m.accent({"style": "x"}, {"look": "d:doorbell"}) == "#f44336", "a design's colour"
    assert m.accent({"theme": "fire"}, {}) == "#ff6d00", "a classic theme's"
    assert m.accent({"style": "x"}, {"look": "d:humidity"}) == "", "a level design has none"
    _alerts(hub, [{"name": "Ring", "entity": "binary_sensor.ring", "state": "on", "message": "Someone at the door", "popup": "front-entry"},
                  {"name": "Leak", "entity": "binary_sensor.leak", "state": "on", "message": "Leak", "color": "#2196f3"}])
    await _tick(hass)
    res = await hass.services.async_call(DOMAIN, "list_active", {}, blocking=True, return_response=True)
    act = {x["alert"]: x for x in res["active"]}
    assert set(act) == {"a0", "a1"} and act["a0"]["state"] == "active" and act["a0"]["camera"] == "camera.front_live"
    await hass.services.async_call(DOMAIN, "snooze", {"alert": "a1"}, blocking=True)
    res = await hass.services.async_call(DOMAIN, "list_active", {}, blocking=True, return_response=True)
    assert [x["alert"] for x in res["active"]] == ["a0"], "a snoozed alert isn't listed"
