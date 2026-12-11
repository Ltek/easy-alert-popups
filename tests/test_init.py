"""Tests for Easy Alerts & Popups: setup, the channel, targets, the actions, the device list."""

from __future__ import annotations

from pathlib import Path
from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.setup import async_setup_component

from custom_components.easy_alerts.const import DOMAIN
from custom_components.easy_alerts.hub import Hub, Screen


async def _setup(hass: HomeAssistant, entry: bool = True) -> MockConfigEntry | None:
    assert await async_setup_component(hass, DOMAIN, {})
    if not entry:
        return None
    e = MockConfigEntry(domain=DOMAIN, title="Easy Alerts & Popups", data={})
    e.add_to_hass(hass)
    assert await hass.config_entries.async_setup(e.entry_id)
    await hass.async_block_till_done()
    return e


async def _ws(hass, hass_ws_client, user=None, **msg):
    client = await hass_ws_client(hass, access_token=user) if user else await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/subscribe", **msg})
    res = await client.receive_json()
    assert res["success"], res
    hello = await client.receive_json()
    return client, hello["event"]


async def test_config_flow_once(hass: HomeAssistant) -> None:
    await _setup(hass, entry=False)
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert r["type"] == "form"
    r = await hass.config_entries.flow.async_configure(r["flow_id"], {})
    assert r["type"] == "create_entry" and r["title"] == "Easy Alerts & Popups"
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert r["type"] == "abort" and r["reason"] == "single_instance_allowed"


async def test_subscribe_says_hello_and_show_reaches_it(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    client, hello = await _ws(hass, hass_ws_client, device_id="dev-1", device_name="kitchen-tablet")
    assert hello["type"] == "hello" and hello["enabled"] is True
    res = await hass.services.async_call(DOMAIN, "show", {"view": "eac-popups/doorbell", "title": "Door"},
                                         blocking=True, return_response=True)
    assert res["screens"] == 1 and res["id"]
    ev = (await client.receive_json())["event"]
    assert ev == {"type": "show", "popup_id": res["id"], "view": "eac-popups/doorbell", "title": "Door",
                  "snooze": {"key": "view:eac-popups/doorbell", "minutes": 30}}
    await hass.services.async_call(DOMAIN, "close", {}, blocking=True)
    assert (await client.receive_json())["event"] == {"type": "close"}
    await hass.services.async_call(DOMAIN, "close", {"id": "door"}, blocking=True)
    assert (await client.receive_json())["event"] == {"type": "close", "popup_id": "door"}


async def test_non_admin_login_gets_popups(hass: HomeAssistant, hass_ws_client, hass_admin_user, hass_read_only_access_token) -> None:
    """The point of the integration: a non-admin login (the wall tablet's) receives them."""
    await _setup(hass)
    client, hello = await _ws(hass, hass_ws_client, user=hass_read_only_access_token, device_id="t", device_name="tablet")
    assert hello["enabled"] is True
    await hass.services.async_call(DOMAIN, "show", {"message": "Hi"}, blocking=True)
    assert (await client.receive_json())["event"]["message"] == "Hi"


async def test_targets(hass: HomeAssistant) -> None:
    """users and devices, by name or id, case-insensitive; either one matching is enough."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    got: dict[str, list[dict[str, Any]]] = {"phone": [], "tablet": [], "pc": []}
    hub.add(Screen("u-aaron", "Aaron", "d-phone", "aaron-phone", got["phone"].append))
    hub.add(Screen("u-kitchen", "Kitchen", "d-tab", "kitchen-tablet", got["tablet"].append))
    hub.add(Screen("u-aaron", "Aaron", "d-pc", "office-pc", got["pc"].append))

    async def show(**targets) -> int:
        for v in got.values():
            v.clear()
        r = await hass.services.async_call(DOMAIN, "show", {"message": "x", **targets}, blocking=True, return_response=True)
        return r["screens"]

    assert await show() == 3
    assert await show(users=["kitchen"]) == 1 and got["tablet"] and not got["phone"]
    assert await show(users=["u-aaron"]) == 2 and got["phone"] and got["pc"]
    assert await show(devices=["Kitchen-Tablet"]) == 1 and got["tablet"]
    assert await show(devices=["d-pc"]) == 1 and got["pc"]
    assert await show(users=["Kitchen"], devices=["aaron-phone"]) == 2 and not got["pc"]
    assert await show(users="Kitchen, Aaron") == 3, "a comma list from a text field"
    assert await show(users=["nobody"]) == 0


async def test_validation(hass: HomeAssistant) -> None:
    await _setup(hass)
    with pytest.raises(ServiceValidationError, match="view, a card or a message"):
        await hass.services.async_call(DOMAIN, "show", {"title": "only a title"}, blocking=True)
    with pytest.raises(ServiceValidationError, match="needs a type"):
        await hass.services.async_call(DOMAIN, "show", {"card": {"entity": "camera.x"}}, blocking=True)


async def test_not_set_up(hass: HomeAssistant, hass_ws_client) -> None:
    """Without the entry the actions explain, and the channel says it's off (the card then uses events)."""
    await _setup(hass, entry=False)
    with pytest.raises(ServiceValidationError, match="isn't set up"):
        await hass.services.async_call(DOMAIN, "show", {"message": "x"}, blocking=True)
    _, hello = await _ws(hass, hass_ws_client)
    assert hello["enabled"] is False


async def test_unsubscribe_and_unload(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    client, _ = await _ws(hass, hass_ws_client, device_id="d1", device_name="one")
    assert len(hub.screens) == 1
    await client.close()
    await hass.async_block_till_done()
    assert len(hub.screens) == 0, "a closed page is dropped"
    assert await hass.config_entries.async_unload(entry.entry_id)
    with pytest.raises(ServiceValidationError):
        await hass.services.async_call(DOMAIN, "show", {"message": "x"}, blocking=True)


async def test_device_list_admin_only(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token) -> None:
    await _setup(hass)
    await _ws(hass, hass_ws_client, device_id="d-tab", device_name="kitchen-tablet")
    admin = await hass_ws_client(hass)
    await admin.send_json_auto_id({"type": f"{DOMAIN}/devices"})
    res = await admin.receive_json()
    assert res["success"]
    devs = res["result"]["devices"]
    assert devs[0]["id"] == "d-tab" and devs[0]["name"] == "kitchen-tablet" and devs[0]["open"] is True
    ro = await hass_ws_client(hass, access_token=hass_read_only_access_token)
    await ro.send_json_auto_id({"type": f"{DOMAIN}/devices"})
    assert (await ro.receive_json())["success"] is False


async def test_card_and_loader_registered(hass: HomeAssistant, monkeypatch) -> None:
    """The page loader is an extra module (every page); it carries the card's URL to load when no dashboard did."""
    from homeassistant.components import frontend  # noqa: PLC0415

    from custom_components.easy_alerts import frontend_setup  # noqa: PLC0415

    added: list[str] = []
    views: list[str] = []
    monkeypatch.setattr(frontend, "add_extra_js_url", lambda h, url, es5=False: added.append(url))
    monkeypatch.setattr(frontend, "remove_extra_js_url", lambda h, url, es5=False: added.remove(url))
    await _setup(hass)
    hass.data[f"{DOMAIN}_frontend"].pop("views", None)
    hass.http = type("H", (), {"register_view": staticmethod(lambda v: views.append(v.url))})()
    await frontend_setup.async_register_frontend(hass)
    assert set(views) == {"/easy_alerts/easy-alert-card.js", "/easy_alerts/easy-alert-card-body.js", "/easy_alerts/easy-alert-designs.js", "/easy_alerts/easy-alert-card-editor.js",
                          "/easy_alerts/easy-alerts-loader.js", "/easy_alerts/easy-alerts-panel.js"}, "editor and page served too"
    loader = [u for u in added if "easy-alerts-loader.js" in u]
    assert len(loader) == 1, added
    assert "card=/easy_alerts/easy-alert-card.js" in loader[0], ("no /local in tests: our own URL", loader[0])
    await frontend_setup.async_register_frontend(hass)
    assert len([u for u in added if "loader" in u]) == 1, "a reload keeps one loader"
    for f in ("easy-alert-card-editor.js", "easy-alert-card-body.js", "easy-alert-designs.js"):
        assert (Path(hass.config.path("www")) / "easy_alerts" / f).is_file(), f"{f} copied to www"


class _Res:
    """A Dashboard resource list without storage."""

    def __init__(self):
        self.items: list[dict] = []
        self.loaded = True
        self.n = 0

    def async_items(self):
        return list(self.items)

    async def async_create_item(self, data):
        self.n += 1
        self.items.append({"id": str(self.n), "type": data["res_type"], "url": data["url"]})

    async def async_update_item(self, item_id, data):
        for i in self.items:
            if i["id"] == item_id:
                i.update(url=data["url"], type=data["res_type"])

    async def async_delete_item(self, item_id):
        self.items = [i for i in self.items if i["id"] != item_id]


async def test_newer_card_wins(hass: HomeAssistant, monkeypatch) -> None:
    """One Dashboard resource; a separately installed card is used when it's the same or newer, and when it's older
    ours wins (its resource taken out) with a Repairs notice."""
    from homeassistant.components.lovelace import resources  # noqa: PLC0415
    from homeassistant.components.lovelace.const import LOVELACE_DATA  # noqa: PLC0415
    from homeassistant.helpers import issue_registry as ir  # noqa: PLC0415

    from custom_components.easy_alerts.frontend_setup import _ensure_resource  # noqa: PLC0415

    monkeypatch.setattr(resources, "ResourceStorageCollection", _Res)
    from custom_components.easy_alerts import frontend_setup  # noqa: PLC0415

    res = _Res()
    hass.data[LOVELACE_DATA] = type("L", (), {"resources": res})()
    ours = "/easy_alerts/easy-alert-card.js"
    assert await _ensure_resource(hass, f"{ours}?v=1", "2026.11.30.68") is False
    assert [i["url"] for i in res.items] == [f"{ours}?v=1"]
    assert await _ensure_resource(hass, f"{ours}?v=2", "2026.11.30.68") is False
    assert [i["url"] for i in res.items] == [f"{ours}?v=2"], "updated, not added"
    # a separate card, newer: it's used, ours goes
    community = Path(hass.config.path("www/community/easy-alert-card"))
    community.mkdir(parents=True, exist_ok=True)
    (community / "easy-alert-card.js").write_text("// Easy Alert Card\n// Version: v2026.12.01.70\n")
    frontend_setup._CACHE.clear()
    res.items.append({"id": "hacs", "type": "module", "url": "/hacsfiles/easy-alert-card/easy-alert-card.js?hacstag=1"})
    assert await _ensure_resource(hass, f"{ours}?v=3", "2026.11.30.68") is True
    assert [i["id"] for i in res.items] == ["hacs"]
    assert ir.async_get(hass).async_get_issue(DOMAIN, "stale_card") is None
    # older: ours wins, theirs goes, Repairs says so
    (community / "easy-alert-card.js").write_text("// Easy Alert Card\n// Version: v2026.11.29.60\n")
    frontend_setup._CACHE.clear()
    assert await _ensure_resource(hass, f"{ours}?v=4", "2026.11.30.68") is False
    assert [i["url"] for i in res.items] == [f"{ours}?v=4"]
    issue = ir.async_get(hass).async_get_issue(DOMAIN, "stale_card")
    assert issue and issue.translation_placeholders["theirs"] == "2026.11.29.60"


def test_frontend_files_bundled() -> None:
    """The card loads its editor from the file next to it: both must ship (and the loader)."""
    from pathlib import Path  # noqa: PLC0415

    fe = Path(__file__).parent.parent / "custom_components" / "easy_alerts" / "frontend"
    names = ("easy-alert-card.js", "easy-alert-card-body.js", "easy-alert-designs.js", "easy-alert-card-editor.js",
             "easy-alerts-loader.js", "easy-alerts-panel.js")
    for name in names:
        assert (fe / name).is_file(), f"{name} missing from frontend/"
    card = (fe / "easy-alert-card.js").read_text(encoding="utf-8")
    body = (fe / "easy-alert-card-body.js").read_text(encoding="utf-8")
    assert "./easy-alert-card-body.js" in card, "the card file loads the card's body from the file next to it"
    assert "./easy-alert-card-editor.js" in body, "the body loads the editor from the file next to it"

    from custom_components.easy_alerts.frontend_setup import SERVED  # noqa: PLC0415

    assert "easy-alert-card-body.js" in SERVED, "the body is served"


async def test_why_none_and_device_labels(hass: HomeAssistant, hass_ws_client) -> None:
    """A name set in Settings is a devices: target; a send that reaches nobody says why."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    r = await hass.services.async_call(DOMAIN, "show", {"message": "x", "users": ["Kitchen"]}, blocking=True, return_response=True)
    assert r["screens"] == 0 and "No screen has Home Assistant open" in r["reason"]
    client, hello = await _ws(hass, hass_ws_client, device_id="d-tab", device_name="Kiosk Satellite Android")
    admin = await hass_ws_client(hass)
    await admin.send_json_auto_id({"type": f"{DOMAIN}/device_label", "device_id": "d-tab", "label": "kitchen-tablet"})
    assert (await admin.receive_json())["success"]
    r = await hass.services.async_call(DOMAIN, "show", {"message": "x", "devices": ["kitchen-tablet"]}, blocking=True, return_response=True)
    assert r["screens"] == 1
    r = await hass.services.async_call(DOMAIN, "show", {"message": "x", "devices": ["hall-tablet"]}, blocking=True, return_response=True)
    assert r["screens"] == 0 and "no device by this name" in r["reason"]
    await client.close()
    await hass.async_block_till_done()
    r = await hass.services.async_call(DOMAIN, "show", {"message": "x", "devices": ["kitchen-tablet"]}, blocking=True, return_response=True)
    assert r["screens"] == 0
    assert hub.devices["d-tab"]["label"] == "kitchen-tablet"


async def test_options_flow_names_devices(hass: HomeAssistant, hass_ws_client) -> None:
    entry = await _setup(hass)
    await _ws(hass, hass_ws_client, device_id="d-tab", device_name="Kiosk Satellite Android")
    r = await hass.config_entries.options.async_init(entry.entry_id)
    assert r["type"] == "menu"
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"next_step_id": "devices"})
    assert r["type"] == "form"
    field = next(str(k) for k in r["data_schema"].schema if "Kiosk Satellite Android" in str(k))
    r = await hass.config_entries.options.async_configure(r["flow_id"], {field: "kitchen-tablet"})
    assert r["type"] == "create_entry"
    assert hass.data[DOMAIN].devices["d-tab"]["label"] == "kitchen-tablet"


async def test_snooze_closed_event_close_all(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    a, _ = await _ws(hass, hass_ws_client, device_id="d1", device_name="one")
    b, _ = await _ws(hass, hass_ws_client, device_id="d2", device_name="two")
    from homeassistant.core import callback  # noqa: PLC0415

    events = []
    hass.bus.async_listen("easy_alerts_closed", callback(lambda e: events.append(e.data)))
    r = await hass.services.async_call(DOMAIN, "show", {"view": "eac-popups/doorbell", "id": "door", "close_all": True,
                                                         "priority": "warning"}, blocking=True, return_response=True)
    assert r == {"screens": 2, "id": "door"}
    ev = (await a.receive_json())["event"]
    assert ev["priority"] == "warning" and ev["popup_id"] == "door" and ev["snooze"] == {"key": "id:door", "minutes": 30}
    await b.receive_json()
    # closed on screen a by its ✕: the event fires and b is closed too
    await a.send_json_auto_id({"type": f"{DOMAIN}/closed", "popup_id": "door", "how": "button", "device_id": "d1"})
    got_a = [await a.receive_json(), await a.receive_json()]   # the close (close_all) and the result, either order
    assert any(m.get("type") == "result" and m["success"] for m in got_a)
    await hass.async_block_till_done()
    assert events[-1]["how"] == "button" and events[-1]["view"] == "eac-popups/doorbell" and events[-1]["device"] == "one"
    assert (await b.receive_json())["event"] == {"type": "close", "popup_id": "door"}, "closed on the other screen too"
    # snooze from screen b: muted for everyone, the action says so
    await b.send_json_auto_id({"type": f"{DOMAIN}/snooze", "key": "id:door", "minutes": 30, "popup_id": "door", "device_id": "d2"})
    got_b = [await b.receive_json(), await b.receive_json()]
    assert any(m.get("type") == "result" and m["success"] for m in got_b)
    await hass.async_block_till_done()
    assert events[-1]["how"] == "snooze"
    r = await hass.services.async_call(DOMAIN, "show", {"view": "eac-popups/doorbell", "id": "door"}, blocking=True, return_response=True)
    assert r["screens"] == 0 and "snoozed_until" in r
    r = await hass.services.async_call(DOMAIN, "show", {"view": "eac-popups/other"}, blocking=True, return_response=True)
    assert r["screens"] == 2, "another popup isn't muted"


async def test_shapes_shared(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    a, _ = await _ws(hass, hass_ws_client, device_id="d1")
    await a.send_json_auto_id({"type": f"{DOMAIN}/shape", "entity_id": "camera.front", "ratio": 1.0})
    msgs = [await a.receive_json(), await a.receive_json()]
    assert any((m.get("event") or {}).get("type") == "shapes" for m in msgs)
    b, hello = await _ws(hass, hass_ws_client, device_id="d2")
    assert hello["shapes"] == {"camera.front": 1.0}, "a new page gets the shapes learned on another device"


async def test_phones(hass: HomeAssistant) -> None:
    await _setup(hass)
    calls = []

    async def fake(call):
        calls.append(call.data)

    hass.services.async_register("notify", "mobile_app_s23", fake)
    r = await hass.services.async_call(DOMAIN, "show", {"title": "Front door", "phones": ["mobile_app_s23", "notify.nope"],
                                                         "card": {"type": "picture-entity", "entity": "camera.front_door"}},
                                       blocking=True, return_response=True)
    await hass.async_block_till_done()
    assert r["phones"] == ["mobile_app_s23"]
    assert calls[0]["title"] == "Front door" and calls[0]["data"]["image"] == "/api/camera_proxy/camera.front_door"


async def test_named_popups(hass: HomeAssistant, hass_ws_client) -> None:
    """A popup defined in Configure → Popups is sent by name; the action's own fields override it."""
    entry = await _setup(hass)
    client, _ = await _ws(hass, hass_ws_client, device_id="d1", device_name="one")
    r = await hass.config_entries.options.async_init(entry.entry_id)
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"next_step_id": "popups"})
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"popup": "__new__"})
    assert r["step_id"] == "popup"
    bad = await hass.config_entries.options.async_configure(r["flow_id"], {"name": "Door Bell!", "view": "x/y"})
    assert bad["errors"] == {"name": "bad_name"}
    bad = await hass.config_entries.options.async_configure(bad["flow_id"], {"name": "doorbell"})
    assert bad["errors"] == {"base": "nothing_to_show"}
    done = await hass.config_entries.options.async_configure(bad["flow_id"], {
        "name": "doorbell", "view": "eac-popups/doorbell", "priority": "warning", "snooze": 15, "close_all": True,
        "devices": ["kitchen-tablet"], "title": "Front door"})
    assert done["type"] == "create_entry"
    assert hass.data[DOMAIN].named["doorbell"]["view"] == "eac-popups/doorbell"
    with pytest.raises(ServiceValidationError, match='No popup named "garage" .defined: doorbell'):
        await hass.services.async_call(DOMAIN, "show", {"popup": "garage"}, blocking=True)
    # saved targets: device kitchen-tablet isn't open → nobody; the action overrides with its own users
    r = await hass.services.async_call(DOMAIN, "show", {"popup": "Doorbell"}, blocking=True, return_response=True)
    assert r["screens"] == 0 and "kitchen-tablet" in r["reason"] and r["id"] == "doorbell"
    r = await hass.services.async_call(DOMAIN, "show", {"popup": "doorbell", "devices": [], "title": "Override"},
                                       blocking=True, return_response=True)
    assert r["screens"] == 1
    ev = (await client.receive_json())["event"]
    while ev["type"] == "named":  # saving a popup tells the screens (for profiles' Show as)
        ev = (await client.receive_json())["event"]
    assert ev["view"] == "eac-popups/doorbell" and ev["title"] == "Override" and ev["priority"] == "warning"
    assert ev["snooze"] == {"key": "id:doorbell", "minutes": 15.0}
    # edit: rename; delete
    r = await hass.config_entries.options.async_init(entry.entry_id)
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"next_step_id": "popups"})
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"popup": "doorbell"})
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"name": "front", "view": "eac-popups/doorbell"})
    assert set(hass.data[DOMAIN].named) == {"front"}
    r = await hass.config_entries.options.async_init(entry.entry_id)
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"next_step_id": "popups"})
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"popup": "front"})
    r = await hass.config_entries.options.async_configure(r["flow_id"], {"name": "front", "view": "x/y", "delete": True})
    assert hass.data[DOMAIN].named == {}


async def test_card_snoozes_shared(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token) -> None:
    """A card's snooze / dismiss is kept and sent to every screen, any login; a new page gets the state."""
    import time as _t  # noqa: PLC0415

    await _setup(hass)
    a, _ = await _ws(hass, hass_ws_client, device_id="d1")
    b, _ = await _ws(hass, hass_ws_client, user=hass_read_only_access_token, device_id="d2")
    exp = (_t.time() + 3600) * 1000
    await b.send_json_auto_id({"type": f"{DOMAIN}/sync", "data": {"action": "snooze", "key": "light.k||||=||\"on\"", "expiry": exp, "deviceId": "x"}})
    got = [await a.receive_json()]
    assert got[0]["event"] == {"type": "sync", "data": {"action": "snooze", "key": 'light.k||||=||"on"', "expiry": exp, "deviceId": "x"}}
    await b.send_json_auto_id({"type": f"{DOMAIN}/sync", "data": {"action": "dismiss", "key": "lock.front", "lsc": "2026-11-30T10:00:00"}})
    await a.receive_json()
    c, hello = await _ws(hass, hass_ws_client, device_id="d3")
    assert hello["sync"]["snooze"] == {'light.k||||=||"on"': exp} and hello["sync"]["dismiss"] == {"lock.front": "2026-11-30T10:00:00"}
    await b.send_json_auto_id({"type": f"{DOMAIN}/sync", "data": {"action": "undismiss_all"}})
    await a.receive_json()
    await hass.async_block_till_done()
    assert hass.data[DOMAIN].sync["dismiss"] == {}


async def test_admin_page(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token, monkeypatch) -> None:
    """The admin page: registered behind Configure (config_panel_domain), in the sidebar unless hidden; its commands
    are admins only; popups saved and checked; defaults apply; activity; unsnooze."""
    from homeassistant.components import panel_custom  # noqa: PLC0415

    regs = []

    async def fake_register(hass_, **kw):
        regs.append(kw)

    monkeypatch.setattr(panel_custom, "async_register_panel", fake_register)
    await _setup(hass)
    assert regs[-1]["config_panel_domain"] == DOMAIN and regs[-1]["require_admin"] is True
    assert regs[-1]["sidebar_title"] == "Easy Alerts & Popups" and regs[-1]["frontend_url_path"] == "easy-alerts"
    admin = await hass_ws_client(hass)

    async def call(**m):
        await admin.send_json_auto_id(m)
        return await admin.receive_json()

    r = await call(type=f"{DOMAIN}/admin/settings", sidebar=False)
    assert r["success"] and regs[-1]["sidebar_title"] is None, "hidden from the sidebar, still registered"
    ro = await hass_ws_client(hass, access_token=hass_read_only_access_token)
    await ro.send_json_auto_id({"type": f"{DOMAIN}/admin/state"})
    assert (await ro.receive_json())["success"] is False, "admins only"
    # save: checks
    r = await call(type=f"{DOMAIN}/admin/popup_save", name="Bad Name", popup={"view": "x/y"})
    assert r["error"]["code"] == "bad_name"
    r = await call(type=f"{DOMAIN}/admin/popup_save", name="door", popup={"title": "x"})
    assert r["error"]["code"] == "nothing_to_show"
    r = await call(type=f"{DOMAIN}/admin/popup_save", name="door", popup={"card": {"entity": "camera.x"}})
    assert r["error"]["code"] == "card_type"
    r = await call(type=f"{DOMAIN}/admin/popup_save", name="door", popup={"view": "eac-popups/doorbell", "priority": "urgent"})
    assert r["error"]["code"] == "invalid"
    r = await call(type=f"{DOMAIN}/admin/popup_save", name="door", popup={"view": "eac-popups/doorbell", "snooze": 10, "junk": 1})
    assert r["success"] and hass.data[DOMAIN].named["door"] == {"view": "eac-popups/doorbell", "snooze": 10}
    r = await call(type=f"{DOMAIN}/admin/popup_save", name="front", old_name="door", popup={"view": "eac-popups/doorbell"})
    assert r["success"] and set(hass.data[DOMAIN].named) == {"front"}, "renamed"
    # defaults apply to sends that don't set their own
    r = await call(type=f"{DOMAIN}/admin/settings", defaults={"duration": 45, "priority": "warning"})
    client, _ = await _ws(hass, hass_ws_client, device_id="d1")
    await hass.services.async_call(DOMAIN, "show", {"popup": "front"}, blocking=True)
    ev = (await client.receive_json())["event"]
    assert ev["duration"] == 45 and ev["priority"] == "warning"
    await hass.services.async_call(DOMAIN, "show", {"popup": "front", "priority": "low"}, blocking=True)
    assert (await client.receive_json())["event"]["priority"] == "low", "its own wins"
    # yaml helper
    r = await call(type=f"{DOMAIN}/admin/yaml", text="type: picture-entity\nentity: camera.x\n")
    assert r["result"]["value"] == {"type": "picture-entity", "entity": "camera.x"}
    r = await call(type=f"{DOMAIN}/admin/yaml", text="type: [unclosed")
    assert r["success"] is False
    # state: popups, devices, activity, snoozes
    hass.data[DOMAIN].snooze("id:front", 30)
    r = await call(type=f"{DOMAIN}/admin/state")
    st = r["result"]
    assert "front" in st["popups"] and st["devices"][0]["id"] == "d1" and st["settings"]["sidebar"] is False
    assert st["activity"][0]["kind"] == "show" and st["activity"][0]["screens"] == 1
    assert st["snoozes"][0]["key"] == "id:front"
    r = await call(type=f"{DOMAIN}/admin/unsnooze", kind="popup", key="id:front")
    assert r["result"]["removed"] is True and hass.data[DOMAIN].snooze_list() == []
    r = await call(type=f"{DOMAIN}/admin/popup_delete", name="front")
    assert hass.data[DOMAIN].named == {}


async def test_migration_from_easy_alert_popups(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    """The rename: Easy Alert Popups' saved data is imported, its entry removed, its action and page commands still
    work (with a Repairs notice for the action), and its closed event still fires."""
    from homeassistant.core import callback  # noqa: PLC0415
    from homeassistant.helpers import issue_registry as ir  # noqa: PLC0415

    hass_storage["easy_alert_popups.devices"] = {"version": 1, "minor_version": 1, "key": "easy_alert_popups.devices",
        "data": {"devices": {"d-tab": {"name": "Kiosk", "label": "kitchen-tablet", "user": "Kitchen", "last_seen": 1}},
                 "named": {"doorbell": {"view": "eac-popups/doorbell", "priority": "warning"}},
                 "settings": {"sidebar": False}, "shapes": {"camera.front": 1.0}}}
    old = MockConfigEntry(domain="easy_alert_popups", title="Easy Alert Popups", data={})
    old.add_to_hass(hass)
    await _setup(hass)
    hub = hass.data[DOMAIN]
    assert hub.named["doorbell"]["priority"] == "warning" and hub.devices["d-tab"]["label"] == "kitchen-tablet"
    assert hub.sidebar is False and hub.shapes == {"camera.front": 1.0}
    assert hass.config_entries.async_entries("easy_alert_popups") == [], "the old entry is removed"
    assert ir.async_get(hass).async_get_issue(DOMAIN, "migrated_from_easy_alert_popups")
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": "easy_alert_popups/subscribe", "device_id": "d-tab", "device_name": "Kiosk"})
    assert (await client.receive_json())["success"]
    assert (await client.receive_json())["event"]["type"] == "hello"
    r = await hass.services.async_call("easy_alert_popups", "show", {"popup": "doorbell", "devices": []},
                                       blocking=True, return_response=True)
    assert r["screens"] == 1
    assert ir.async_get(hass).async_get_issue(DOMAIN, "old_action_name")
    ev = (await client.receive_json())["event"]
    assert ev["view"] == "eac-popups/doorbell"
    events = []
    hass.bus.async_listen("easy_alert_popups_closed", callback(lambda e: events.append(e.data)))
    await client.send_json_auto_id({"type": "easy_alert_popups/closed", "popup_id": ev["popup_id"], "how": "button", "device_id": "d-tab"})
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    assert events and events[0]["how"] == "button", "the old closed event still fires"


async def test_no_migration_without_old(hass: HomeAssistant) -> None:
    from homeassistant.helpers import issue_registry as ir  # noqa: PLC0415

    await _setup(hass)
    assert ir.async_get(hass).async_get_issue(DOMAIN, "migrated_from_easy_alert_popups") is None


async def test_phase_4b_fields(hass: HomeAssistant) -> None:
    """Corners, margin, no backdrop, a section, an image, tap: passed to the screens; a section has its own snooze."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "Kitchen", "d-tab", "kitchen-tablet", got.append))
    await hass.services.async_call(DOMAIN, "show", {"view": "eac-popups/all", "section": "Doorbell", "position": "Top-Right",
                                                   "margin": 12, "modal": False, "tap": "/lovelace/0"}, blocking=True)
    m = got[-1]
    assert (m["position"], m["margin"], m["modal"], m["section"], m["tap"]) == ("top-right", 12, False, "Doorbell", "/lovelace/0")
    assert m["snooze"]["key"] == "view:eac-popups/all#doorbell", "each section is snoozed on its own"
    await hass.services.async_call(DOMAIN, "show", {"message": "Movie added", "image": "media_player.tv", "width": 410,
                                                   "position": "bottom-left"}, blocking=True)
    assert (got[-1]["image"], got[-1]["width"], got[-1]["position"]) == ("media_player.tv", 410, "bottom-left")
    with pytest.raises(Exception):  # noqa: B017 - voluptuous' Invalid, wrapped by HA
        await hass.services.async_call(DOMAIN, "show", {"message": "x", "position": "middle"}, blocking=True)


async def test_popup_history_saved_and_cleared(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    """Phase 4: the Activity tab's history survives a restart; admins can clear it."""
    hass_storage["easy_alerts.devices"] = {"version": 1, "minor_version": 1, "key": "easy_alerts.devices",
        "data": {"activity": [{"t": 1, "kind": "show", "popup_id": "doorbell", "screens": 1}]}}
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    assert list(hub.activity)[0]["popup_id"] == "doorbell", "loaded from before the restart"
    await hass.services.async_call(DOMAIN, "show", {"message": "x", "id": "wash"}, blocking=True)
    assert [a.get("popup_id") for a in hub.activity] == ["wash", "doorbell"]
    from datetime import timedelta  # noqa: PLC0415

    from homeassistant.util import dt as dt_util  # noqa: PLC0415
    from pytest_homeassistant_custom_component.common import async_fire_time_changed  # noqa: PLC0415

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=40))
    await hass.async_block_till_done()
    saved = hass_storage["easy_alerts.devices"]["data"]["activity"]
    assert [a.get("popup_id") for a in saved] == ["wash", "doorbell"], "saved"
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/activity_clear"})
    assert (await client.receive_json())["success"]
    assert list(hub.activity) == []


async def test_profiles(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token, hass_storage) -> None:
    """Phase 5: profiles are saved by admins, sent to every screen (any login) in hello and on each change."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "Kitchen", "d-tab", "kitchen-tablet", got.append))
    admin = await hass_ws_client(hass)
    cfg = {"type": "custom:easy-alert-card", "profile": "x", "alerts": [{"entity": "light.k", "state": "on", "message": "On"}]}
    await admin.send_json_auto_id({"type": f"{DOMAIN}/admin/profile_save", "name": "Wall", "config": cfg})
    r = await admin.receive_json()
    assert r["success"] and r["result"] == {"name": "wall"}
    assert hub.profiles == {"wall": {"alerts": cfg["alerts"], "show_on": {"screens": "none"}}}, "type and profile aren't kept"
    assert {"type": "profiles", "profiles": hub.effective_profiles(), "shown_here": []} in got, "open screens get it at once"
    await admin.send_json_auto_id({"type": f"{DOMAIN}/admin/profile_save", "name": "bad name!", "config": {}})
    assert (await admin.receive_json())["error"]["code"] == "bad_name"
    await admin.send_json_auto_id({"type": f"{DOMAIN}/admin/profile_save", "name": "wall", "config": {}})
    assert (await admin.receive_json())["error"]["code"] == "name_taken", "a new profile can't take a used name"
    # a non-admin page (the tablet) gets profiles in its hello, but can't change them
    client, hello = await _ws(hass, hass_ws_client, user=hass_read_only_access_token, device_id="d2", device_name="tab")
    assert hello["profiles"] == {"wall": {"alerts": cfg["alerts"], "rule_sets": [], "custom_themes": {}, "show_on": {"screens": "none"}}}
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/profile_save", "name": "x", "config": {}})
    assert (await client.receive_json())["error"]["code"] == "unauthorized"
    # rename keeps it; delete removes it; both reach the screens
    await admin.send_json_auto_id({"type": f"{DOMAIN}/admin/profile_save", "name": "kitchen", "old_name": "wall", "config": {"alerts": []}})
    assert (await admin.receive_json())["success"] and set(hub.profiles) == {"kitchen"}
    await admin.send_json_auto_id({"type": f"{DOMAIN}/admin/profile_delete", "name": "kitchen"})
    assert (await admin.receive_json())["success"] and hub.profiles == {}
    assert [x for x in got if x["type"] == "profiles"][-1]["profiles"] == {}
    await admin.send_json_auto_id({"type": f"{DOMAIN}/admin/state"})
    assert (await admin.receive_json())["result"]["profiles"] == {}


async def test_already_shown_shared(hass: HomeAssistant, hass_ws_client) -> None:
    """Phase 5 step 2: a notification shown as a banner on one screen is remembered for every screen, once."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "Kitchen", "d-tab", "kitchen-tablet", got.append))
    client = await hass_ws_client(hass)
    data = {"action": "shown", "key": "persistent_notification.x@2026-12-06T01:00:00", "deviceId": "pc"}
    await client.send_json_auto_id({"type": f"{DOMAIN}/sync", "data": data})
    assert (await client.receive_json())["success"]
    assert got[-1] == {"type": "sync", "data": data}, "the other screens hear of it"
    n = len(got)
    await client.send_json_auto_id({"type": f"{DOMAIN}/sync", "data": data})
    assert (await client.receive_json())["success"]
    assert len(got) == n, "a second report isn't sent again"
    _, hello = await _ws(hass, hass_ws_client, device_id="d2", device_name="later")
    assert list(hello["sync"]["shown"]) == [data["key"]], "a page opened later gets it in its hello"


async def test_import_from_dashboards(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    """Phase 5 step 3: scan (changes nothing), apply (backup, profiles, cards become profile: <name>), restore."""
    assert await async_setup_component(hass, "lovelace", {})
    await _setup(hass)
    client = await hass_ws_client(hass)

    async def ws(**m):
        await client.send_json_auto_id(m)
        return await client.receive_json()

    card = {"type": "custom:easy-alert-card", "alerts": [{"entity": "light.k", "state": "on", "message": "K"}],
            "grid_options": {"columns": 6}}
    other = {"type": "custom:easy-alert-card", "alerts": [{"entity": "lock.front", "state": "unlocked", "message": "L"}]}
    assert (await ws(type="lovelace/dashboards/create", url_path="dash-wall", title="Wall", mode="storage"))["success"]
    wall = {"views": [{"title": "Main", "path": "main", "sections": [{"type": "grid", "cards": [
        {"type": "heading", "heading": "Alerts"}, card, {"type": "vertical-stack", "cards": [other]}]}]}]}
    home = {"views": [{"title": "Home", "cards": [card, {"type": "custom:easy-alert-card", "profile": "x"}]}]}
    assert (await ws(type="lovelace/config/save", url_path="dash-wall", config=wall))["success"]
    assert (await ws(type="lovelace/config/save", url_path=None, config=home))["success"]

    scan = (await ws(type=f"{DOMAIN}/admin/import_scan"))["result"]
    cards = scan["cards"]
    assert len(cards) == 3, "the card already using a profile isn't listed"
    by = {(c["dashboard"], c["where"]): c for c in cards}
    w1 = by[("dash-wall", "view “Main” › section “Alerts” › card 2")]
    w2 = by[("dash-wall", "view “Main” › section “Alerts” › card 3 › card 1")]
    h1 = by[("lovelace", "view “Home” › card 1")]
    assert w1["name"] == h1["name"] != w2["name"], "the same settings get the same name"
    assert scan["same"] == 1
    assert (await ws(type="lovelace/config", url_path="dash-wall"))["result"] == wall, "the scan changed nothing"

    items = [{k: c[k] for k in ("dashboard", "path", "sig", "name")} for c in cards]
    items[[c["where"] for c in cards].index(w2["where"])]["name"] = "locks"
    res = (await ws(type=f"{DOMAIN}/admin/import_apply", items=items))["result"]
    assert sorted(res["profiles"]) == sorted({w1["name"], "locks"}) and res["cards"] == 3
    hub = hass.data[DOMAIN]
    assert hub.profiles[w1["name"]] == {"alerts": card["alerts"], "show_on": {"screens": "none"}}, "settings into the profile; layout stays on the card"
    new_wall = (await ws(type="lovelace/config", url_path="dash-wall"))["result"]
    sec = new_wall["views"][0]["sections"][0]["cards"]
    assert sec[1] == {"type": "custom:easy-alert-card", "profile": w1["name"], "grid_options": {"columns": 6}}
    assert sec[2]["cards"][0] == {"type": "custom:easy-alert-card", "profile": "locks"}
    assert (await ws(type="lovelace/config", url_path=None))["result"]["views"][0]["cards"][1]["profile"] == "x"
    backup = Path(hass.config.path("easy_alerts_backups", res["backup"]))
    assert (backup / "dash-wall.json").is_file() and (backup / "lovelace.json").is_file()

    # a second apply of the old scan is refused: the cards changed
    r = await ws(type=f"{DOMAIN}/admin/import_apply", items=items)
    assert r["error"]["code"] == "import_failed" and "changed since the scan" in r["error"]["message"]
    # undo
    r = (await ws(type=f"{DOMAIN}/admin/import_restore", backup=res["backup"]))["result"]
    assert sorted(r["dashboards"]) == ["dash-wall", "lovelace"]
    assert (await ws(type="lovelace/config", url_path="dash-wall"))["result"] == wall
    assert (await ws(type=f"{DOMAIN}/admin/import_restore", backup="../x"))["error"]["code"] == "restore_failed"


async def test_banner_library(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    """The banner library: saved by admins, used with banner: <name>; banner-only named popups move into it."""
    hass_storage["easy_alerts.devices"] = {"version": 1, "minor_version": 1, "key": "easy_alerts.devices",
        "data": {"named": {"washer": {"message": "Washer done", "theme": "success"},
                           "doorbell": {"view": "eac-popups/doorbell"}}}}
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    assert set(hub.named) == {"doorbell"} and hub.banners == {"washer": {"message": "Washer done", "theme": "success"}}
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "Kitchen", "d-tab", "kitchen-tablet", got.append))
    await hass.services.async_call(DOMAIN, "show", {"popup": "washer"}, blocking=True)
    assert got[-1]["message"] == "Washer done", "popup: <name> still finds a moved banner"
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/banner_save", "name": "Mail", "banner": {
        "theme": "info", "position": "top-right", "width": 410, "scale": 1.5, "nope": 1, "message": ""}})
    r = await client.receive_json()
    assert r["success"] and hub.banners["mail"] == {"theme": "info", "position": "top-right", "width": 410, "scale": 1.5}
    await hass.services.async_call(DOMAIN, "show", {"banner": "mail", "message": "Post is here"}, blocking=True)
    m = got[-1]
    assert (m["message"], m["theme"], m["position"], m["width"], m["scale"]) == ("Post is here", "info", "top-right", 410, 1.5)
    await hass.services.async_call(DOMAIN, "show", {"banner": "MAIL", "message": "x", "position": "bottom"}, blocking=True)
    assert got[-1]["position"] == "bottom", "the action's own settings win; names ignore case"
    with pytest.raises(ServiceValidationError, match="No banner named"):
        await hass.services.async_call(DOMAIN, "show", {"banner": "nope", "message": "x"}, blocking=True)
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/banner_save", "name": "bad", "banner": {"position": "middle"}})
    assert (await client.receive_json())["error"]["code"] == "invalid"
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/banner_delete", "name": "mail"})
    assert (await client.receive_json())["success"] and "mail" not in hub.banners
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/state"})
    assert set((await client.receive_json())["result"]["banners"]) == {"washer"}


async def test_profiles_banner_look_moves_to_library(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    """Step 2: a profile's own banner look becomes a library banner it uses; screens get the library."""
    hass_storage["easy_alerts.devices"] = {"version": 1, "minor_version": 1, "key": "easy_alerts.devices",
        "data": {"banners_moved": True, "banners": {"wall": {"theme": "info"}},
                 "profiles": {"wall": {"overlay_mode": True, "overlay_position": "bottom", "overlay_scale": 2,
                                       "overlay_dismissible": True, "alerts": []},
                              "pops": {"overlay_mode": True, "overlay_content": "card", "overlay_position": "top"}}}}
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    assert hub.profiles["wall"] == {"overlay_mode": True, "alerts": [], "overlay_banner": "wall-2", "show_on": {"screens": "all"}}
    assert hub.banners["wall-2"] == {"position": "bottom", "scale": 2}, "a name already used gets a number"
    assert hub.profiles["pops"]["overlay_position"] == "top", "popup profiles are left alone"
    _, hello = await _ws(hass, hass_ws_client, device_id="d", device_name="tab")
    assert set(hello["banners"]) == {"wall", "wall-2"}
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "K", "d2", "x", got.append))
    hub.set_profile("new", {"overlay_mode": True, "overlay_duration": 0})
    assert hub.profiles["new"]["overlay_banner"] == "new" and hub.banners["new"] == {"duration": 0}
    assert got[0]["type"] == "banners" and "new" in got[0]["banners"], "screens hear of the new banner"
    hub.set_banner("mail", {"theme": "info"})
    assert got[-1] == {"type": "banners", "banners": hub.banners}


async def test_banner_design_fields(hass: HomeAssistant, hass_ws_client) -> None:
    """Designs: a library banner keeps its design, animate and flow; a push passes them (and a value) on."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "K", "d", "tab", got.append))
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/banner_save", "name": "tank", "banner": {
        "design": "water-tank", "animate": "always", "flow": "right_to_left", "priority": "warning"}})
    assert (await client.receive_json())["success"]
    assert hub.banners["tank"] == {"design": "water-tank", "animate": "always", "flow": "right_to_left", "priority": "warning"}
    await hass.services.async_call(DOMAIN, "show", {"banner": "tank", "message": "Rain tank low", "value": 18}, blocking=True)
    m = got[-1]
    assert (m["design"], m["animate"], m["flow"], m["value"]) == ("water-tank", "always", "right_to_left", 18)
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/banner_save", "name": "x", "banner": {"animate": "sometimes"}})
    assert (await client.receive_json())["error"]["code"] == "invalid"


async def test_acknowledge_banners(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    """Banners until acknowledged: kept for every (matching) screen, cleared everywhere when acknowledged or closed."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "Kitchen", "d-tab", "kitchen-tablet", got.append))
    r = await hass.services.async_call(DOMAIN, "show", {"message": "Smoke in the kitchen", "priority": "critical",
                                                       "acknowledge": True, "id": "smoke"}, blocking=True, return_response=True)
    assert r["id"] == "smoke" and got[-1]["acknowledge"] is True and got[-1]["t"] > 0
    assert set(hub.acks) == {"smoke"}
    await hass.services.async_call(DOMAIN, "show", {"message": "Garage open", "acknowledge": True, "id": "garage",
                                                   "devices": ["office-pc"]}, blocking=True)
    await hass.services.async_call(DOMAIN, "show", {"view": "eac-popups/doorbell", "acknowledge": True}, blocking=True)
    assert set(hub.acks) == {"smoke", "garage"}, "a popup isn't kept: acknowledge is for banners"
    # a screen opening later gets the ones meant for it, with its settings
    client, hello = await _ws(hass, hass_ws_client, device_id="d-tab", device_name="kitchen-tablet")
    assert [m["popup_id"] for m in hello["acks"]] == ["smoke"], "only the ones meant for this screen"
    assert "_to" not in hello["acks"][0] and hello["ack"] == {"cycle": 3, "cue": "glow_pulse"}
    # acknowledged on one screen: gone from all
    await client.send_json_auto_id({"type": f"{DOMAIN}/closed", "popup_id": "smoke", "how": "acknowledged", "device_id": "d-tab"})
    seen = [await client.receive_json(), await client.receive_json()]
    assert any(m.get("type") == "result" and m["success"] for m in seen)
    assert any(m.get("event") == {"type": "ack_clear", "popup_id": "smoke"} for m in seen), "this screen hears of it too"
    assert "smoke" not in hub.acks and {"type": "ack_clear", "popup_id": "smoke"} in got
    assert hub.activity[0]["how"] == "acknowledged"
    # closed by an action: gone too (to every screen, whatever the targets)
    n = len(got)
    await hass.services.async_call(DOMAIN, "close", {"id": "garage", "devices": ["nobody"]}, blocking=True)
    assert hub.acks == {} and {"type": "ack_clear", "popup_id": "garage"} in got[n:]
    # settings: default, then a device's own; open screens get them
    admin = await hass_ws_client(hass)
    await admin.send_json_auto_id({"type": f"{DOMAIN}/admin/settings", "ack_cycle": 5, "ack_cue": "glow"})
    assert (await admin.receive_json())["result"]["ack"] == {"cycle": 5, "cue": "glow"}
    assert got[-1] == {"type": "ack_settings", "cycle": 5, "cue": "glow"}
    await admin.send_json_auto_id({"type": f"{DOMAIN}/admin/device_ack", "device_id": "d-tab", "ack_cycle": 2, "ack_cue": "off"})
    assert (await admin.receive_json())["result"] == {"cycle": 2, "cue": "off"}
    assert hub.ack_settings("other") == {"cycle": 5, "cue": "glow"}, "other devices keep the default"
    await admin.send_json_auto_id({"type": f"{DOMAIN}/admin/device_ack", "device_id": "d-tab", "ack_cycle": None})
    assert (await admin.receive_json())["result"] == {"cycle": 5, "cue": "off"}


async def test_named_popups_reach_screens(hass: HomeAssistant, hass_ws_client) -> None:
    """Profiles' "Show as" a popup: screens get what each named popup shows (not who it's sent to), and changes."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "K", "d", "tab", got.append))
    hub.set_named("door", {"view": "eac-popups/doorbell", "users": ["Kitchen"], "phones": ["mobile_app_x"], "title": "Door"})
    assert got[-1] == {"type": "named", "named": {"door": {"view": "eac-popups/doorbell", "title": "Door"}}}
    _, hello = await _ws(hass, hass_ws_client, device_id="d2", device_name="x")
    assert hello["named"] == {"door": {"view": "eac-popups/doorbell", "title": "Door"}}


async def test_alerts_checked_in_home_assistant(hass: HomeAssistant, hass_ws_client) -> None:
    """Phase 5 step 4: a profile's alerts are matched here; screens get the results, and changes as states change."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    hass.states.async_set("binary_sensor.kitchen_leak", "off", {"device_class": "moisture"})
    hass.states.async_set("binary_sensor.basement_leak", "on", {"device_class": "moisture"})
    hass.states.async_set("binary_sensor.rain", "on", {"device_class": "moisture"})
    await hass.async_block_till_done()
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "K", "d", "tab", got.append))
    leak = {"id": "leak", "groups": [
        {"mode": "include", "match": "all", "rules": [{"field": "device_class", "op": "in", "values": ["moisture"], "case_sensitive": True}]},
        {"mode": "include", "match": "all", "rules": [{"field": "state", "op": "in", "values": ["on", "wet"], "exact": True}]},
        {"mode": "exclude", "match": "any", "rules": [{"field": "entity_id", "op": "in", "values": ["binary_sensor.rain"]}]}]}
    hub.set_profile("wall", {"alerts": [{"rule_set": "leak"}, {"rule_set": "n"}],
                             "rule_sets": [leak, {"id": "n", "watch": "notifications", "groups": []}]})
    m = [x for x in got if x["type"] == "matches"][-1]
    assert m["matches"] == {"wall": {"0": ["binary_sensor.basement_leak"], "1": []}}, "notifications: checked here too"
    n = len(got)
    hass.states.async_set("binary_sensor.kitchen_leak", "on", {"device_class": "moisture"})
    await hass.async_block_till_done()
    from datetime import timedelta  # noqa: PLC0415

    from homeassistant.util import dt as dt_util  # noqa: PLC0415
    from pytest_homeassistant_custom_component.common import async_fire_time_changed  # noqa: PLC0415

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=1))
    await hass.async_block_till_done()
    m = [x for x in got[n:] if x["type"] == "matches"]
    assert m and sorted(m[-1]["matches"]["wall"]["0"]) == ["binary_sensor.basement_leak", "binary_sensor.kitchen_leak"]
    # a screen opening later gets them in its hello; nothing new = nothing sent
    _, hello = await _ws(hass, hass_ws_client, device_id="d2", device_name="x")
    assert sorted(hello["matches"]["wall"]["0"]) == ["binary_sensor.basement_leak", "binary_sensor.kitchen_leak"]
    n = len(got)
    hub.matcher.check()
    assert not [x for x in got[n:] if x["type"] == "matches"], "no change: nothing sent"
    hub.set_profile("wall", None)
    assert [x for x in got if x["type"] == "matches"][-1]["matches"] == {} or [x for x in got if x["type"] == "matches"][-1].get("full")



async def _tick(hass: HomeAssistant, seconds: float = 1) -> None:
    from datetime import timedelta  # noqa: PLC0415

    from homeassistant.util import dt as dt_util  # noqa: PLC0415
    from pytest_homeassistant_custom_component.common import async_fire_time_changed  # noqa: PLC0415

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=seconds))
    await hass.async_block_till_done()


async def test_notifications_checked_in_home_assistant(hass: HomeAssistant) -> None:
    """Notification rule sets: Home Assistant sees every notify call (any login's screens get them), by sender and
    destination; a notify group's copies are one; the integration's own pushes never count."""
    from homeassistant.core import Context  # noqa: PLC0415

    assert await async_setup_component(hass, "persistent_notification", {})
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "Kitchen", "d", "tab", got.append))
    calls: list[Any] = []
    hass.services.async_register("notify", "mobile_app_s23", lambda c: calls.append(c))
    hass.services.async_register("notify", "mobile_app_pixel", lambda c: calls.append(c))
    hub.set_profile("wall", {"alerts": [{"rule_set": "all", "message": "{title}"}, {"rule_set": "s23"}], "rule_sets": [
        {"id": "all", "watch": "notifications", "groups": [{"mode": "exclude", "match": "any", "rules": [
            {"field": "notification_text", "op": "contains", "value": "clear_notification"}]}]},
        {"id": "s23", "watch": "notifications", "notification_destination": ["notify.mobile_app_s23"], "groups": []}]})
    ctx = Context()
    hass.bus.async_fire("automation_triggered", {"entity_id": "automation.garage"}, context=ctx)
    await hass.services.async_call("notify", "mobile_app_pixel", {"title": "Garage", "message": "Open"}, blocking=True, context=ctx)
    await hass.services.async_call("notify", "mobile_app_s23", {"title": "Garage", "message": "Open"}, blocking=True, context=ctx)
    await _tick(hass)
    m = [x for x in got if x["type"] == "matches"][-1]
    ids = m["matches"]["wall"]["0"]
    assert len(ids) == 1, "a group's copies are one notification"
    n = m["notifications"][ids[0]]["attributes"]
    assert n["title"] == "Garage" and n["sent_by"] == ["automation.garage"]
    assert sorted(n["sent_to"]) == ["notify.mobile_app_pixel", "notify.mobile_app_s23"]
    assert m["matches"]["wall"]["1"] == ids, "to the S23 (one of the copies)"
    # a companion command isn't a notification; a dismissed one is gone for every screen
    await hass.services.async_call("notify", "mobile_app_s23", {"message": "clear_notification"}, blocking=True)
    hub.matcher.dismiss_notification(ids[0])
    await _tick(hass)
    assert [x for x in got if x["type"] == "matches"][-1]["matches"]["wall"]["0"] == []
    # persistent notifications too
    hass.services.async_call  # noqa: B018
    await hass.services.async_call("persistent_notification", "create", {"message": "Backup failed", "notification_id": "bk"}, blocking=True)
    await _tick(hass)
    assert [x for x in got if x["type"] == "matches"][-1]["matches"]["wall"]["0"] == ["notification.persistent_bk"]


async def test_on_change_and_actions_in_home_assistant(hass: HomeAssistant, freezer) -> None:
    """on_change alerts are followed here; a new match sends its announcement and push once (not when snoozed),
    and the integration's own push isn't a notification for another alert."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    hass.states.async_set("binary_sensor.door", "off", {"friendly_name": "Front Door"})
    hass.states.async_set("media_player.kitchen", "idle")
    hass.states.async_set("sensor.mode", "home")
    await hass.async_block_till_done()
    pushes: list[Any] = []
    hass.services.async_register("notify", "mobile_app_s23", lambda c: pushes.append(c))
    hub.set_profile("wall", {"alerts": [
        {"entity": "binary_sensor.door", "state": "on", "message": "{name} is {state}", "push_notify": True,
         "push_notify_service": "notify.mobile_app_s23", "name": "Door"},
        {"entity": "sensor.mode", "on_change": True, "auto_dismiss_after": 30},
        {"rule_set": "all"}], "rule_sets": [{"id": "all", "watch": "notifications", "groups": []}]})
    assert hub.matcher.results["wall"]["0"] == [] and hub.matcher.results["wall"]["1"] == []
    hass.states.async_set("binary_sensor.door", "on", {"friendly_name": "Front Door"})
    hass.states.async_set("sensor.mode", "away")
    await _tick(hass)
    assert hub.matcher.results["wall"]["0"] == ["binary_sensor.door"]
    assert hub.matcher.results["wall"]["1"] == ["sensor.mode"], "on_change: active after a change"
    await hass.async_block_till_done()
    assert len(pushes) == 1 and pushes[0].data == {"message": "Front Door is on", "title": "Door"}
    assert hub.matcher.results["wall"]["2"] == [], "our own push isn't a notification"
    freezer.tick(31)
    await _tick(hass, 31)
    assert hub.matcher.results["wall"]["1"] == [], "on_change: gone after auto_dismiss_after"
    # snoozed: no push the next time
    hass.states.async_set("binary_sensor.door", "off", {"friendly_name": "Front Door"})
    await _tick(hass)
    import time as _t  # noqa: PLC0415

    from homeassistant.util import dt as dt_util  # noqa: PLC0415

    hub.sync["snooze"]['binary_sensor.door||||=||"on"'] = (dt_util.utcnow().timestamp() + 600) * 1000
    hass.states.async_set("binary_sensor.door", "on", {"friendly_name": "Front Door"})
    await _tick(hass)
    await hass.async_block_till_done()
    assert len(pushes) == 1, "snoozed: no push"


async def test_templates_checked_in_home_assistant(hass: HomeAssistant) -> None:
    """Alerts with templates are matched here too, with Home Assistant's own template engine."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    hass.states.async_set("lock.front", "unlocked")
    hass.states.async_set("input_text.want", "unlocked")
    hass.states.async_set("sensor.temp", "26")
    await hass.async_block_till_done()
    hub.set_profile("t", {"alerts": [
        {"entity": "lock.front", "state": "{{ states('input_text.want') }}"},
        {"rule_set": {"groups": [{"mode": "include", "match": "all", "rules": [
            {"field": "state", "op": "gt", "value": "{{ 20 + 5 }}"}, {"field": "domain", "op": "eq", "value": "sensor"}]}]}},
        {"entity": "lock.front", "state": "{{ broken("}]})
    assert hub.matcher.results["t"] == {"0": ["lock.front"], "1": ["sensor.temp"], "2": []}


async def test_history_latches_snapshots_on_server(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    """Step 1: a profile's history, persistent latches and trigger snapshots are kept here, for every screen."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    hass.states.async_set("binary_sensor.leak", "off", {"device_class": "moisture", "friendly_name": "Basement Leak"})
    await hass.async_block_till_done()
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "K", "d", "tab", got.append))
    hub.set_profile("home", {"history_keep": 2, "alerts": [{"rule_set": "m", "persistent": True, "message": "Leak: {name}", "theme": "water"}],
                             "rule_sets": [{"id": "m", "groups": [{"mode": "include", "match": "all", "rules": [
                                 {"field": "device_class", "op": "eq", "value": "moisture"}, {"field": "state", "op": "eq", "value": "on"}]}]}]})
    hass.states.async_set("binary_sensor.leak", "on", {"device_class": "moisture", "friendly_name": "Basement Leak"})
    await _tick(hass)
    h = hub.history["home"]
    assert len(h) == 1 and h[0]["message"] == "Leak: Basement Leak" and h[0]["entity"] == "binary_sensor.leak"
    assert [x for x in got if x["type"] == "history"][-1]["add"][0]["message"] == "Leak: Basement Leak"
    key = 'binary_sensor.leak||||=||undefined'
    assert hub.latched["home"] == [key] and hub.triggers["home"][key]["state"] == "on"
    # the sensor clears: the persistent alert stays (latched), until it's dismissed
    hass.states.async_set("binary_sensor.leak", "off", {"device_class": "moisture", "friendly_name": "Basement Leak"})
    await _tick(hass)
    assert hub.matcher.results["home"]["0"] == ["binary_sensor.leak"], "latched"
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/sync", "data": {"action": "persistent_dismiss", "key": key}})
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    assert hub.matcher.results["home"]["0"] == [] and "home" not in hub.latched
    assert {"type": "latched", "profile": "home", "keys": []} in got
    # history keeps its limit; a screen opening later gets it all; Clear clears it everywhere
    for _ in range(2):
        hass.states.async_set("binary_sensor.leak", "on", {"device_class": "moisture"})
        await _tick(hass)
        await client.send_json_auto_id({"type": f"{DOMAIN}/sync", "data": {"action": "persistent_dismiss", "key": key}})
        assert (await client.receive_json())["success"]
        hass.states.async_set("binary_sensor.leak", "off", {"device_class": "moisture"})
        await _tick(hass)
    assert len(hub.history["home"]) == 2, "history_keep: 2"
    _, hello = await _ws(hass, hass_ws_client, device_id="d2", device_name="x")
    assert len(hello["history"]["home"]) == 2 and "latched" in hello and "triggers" in hello
    await client.send_json_auto_id({"type": f"{DOMAIN}/history_clear", "profile": "home"})
    assert (await client.receive_json())["success"]
    assert hub.history["home"] == [] and {"type": "history", "profile": "home", "all": []} in got


async def test_rule_set_and_theme_libraries(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    """Step 3: rule sets and themes are shared libraries. Profiles' own move in (a clash gets a new id and the
    alerts follow); every profile and screen sees the whole library; the editor's edits are the library's."""
    leak = {"id": "leak", "groups": [{"mode": "include", "match": "all", "rules": [{"field": "state", "op": "eq", "value": "on"}]}]}
    leak2 = {"id": "leak", "groups": [{"mode": "include", "match": "all", "rules": [{"field": "state", "op": "eq", "value": "wet"}]}]}
    hass_storage["easy_alerts.devices"] = {"version": 1, "minor_version": 1, "key": "easy_alerts.devices", "data": {
        "banners_moved": True, "profiles": {
            "home": {"alerts": [{"rule_set": "leak", "theme": "w"}], "rule_sets": [leak], "custom_themes": {"w": {"base": "water"}}},
            "wall": {"alerts": [{"rule_set": "leak", "theme": "w"}], "rule_sets": [leak2], "custom_themes": {"w": {"base": "water"}},
                     "theme_associations": {"w": {"items": []}}}}}}
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    assert {r["id"] for r in hub.rule_sets} == {"leak", "leak_wall"}, "the second one with the same id but other rules"
    assert hub.profiles["wall"]["alerts"][0]["rule_set"] == "leak_wall" and "rule_sets" not in hub.profiles["wall"]
    assert hub.themes == {"w": {"base": "water"}}, "the same theme: one"
    eff = hub.effective("home")
    assert {r["id"] for r in eff["rule_sets"]} == {"leak", "leak_wall"} and eff["custom_themes"] == {"w": {"base": "water"}}
    # the profile editor saves the library it shows: an edit is the library's; a deleted one goes if unused elsewhere
    client = await hass_ws_client(hass)
    edited = {**leak, "groups": [{"mode": "include", "match": "all", "rules": [{"field": "state", "op": "eq", "value": "detected"}]}]}
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/profile_save", "name": "home", "old_name": "home",
                                    "config": {"alerts": [{"rule_set": "leak"}], "rule_sets": [edited], "custom_themes": {}}})
    assert (await client.receive_json())["success"]
    assert next(r for r in hub.rule_sets if r["id"] == "leak") == edited
    assert {r["id"] for r in hub.rule_sets} == {"leak", "leak_wall"}, "leak_wall: wall still uses it"
    assert hub.themes == {"w": {"base": "water"}}, "w: wall still uses it"
    # the library page
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/state"})
    st = (await client.receive_json())["result"]
    assert st["uses"]["rule_sets"] == {"leak": ["home"], "leak_wall": ["wall"]} and st["uses"]["themes"] == {"w": ["wall"]}
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/library_save", "rule_sets": [edited, edited]})
    assert (await client.receive_json())["error"]["code"] == "bad_ids"
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/library_save", "rule_sets": [edited], "themes": {}})
    assert (await client.receive_json())["success"] and [r["id"] for r in hub.rule_sets] == ["leak"] and hub.themes == {}


async def test_profile_includes(hass: HomeAssistant, hass_ws_client) -> None:
    """A profile can include other profiles: their alerts after its own (the same alert once), its look or the first
    included one's; checked as one profile; a push for an alert in several goes once; renames and deletes follow."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    hass.states.async_set("binary_sensor.leak", "off")
    hass.states.async_set("binary_sensor.door", "off")
    await hass.async_block_till_done()
    pushes: list[Any] = []
    hass.services.async_register("notify", "mobile_app_s23", lambda c: pushes.append(c))
    leak = {"entity": "binary_sensor.leak", "state": "on", "message": "Leak", "push_notify": True, "push_notify_service": "mobile_app_s23"}
    door = {"entity": "binary_sensor.door", "state": "on", "message": "Door"}
    client = await hass_ws_client(hass)

    async def save(name: str, config: dict, old: str | None = None) -> dict:
        await client.send_json_auto_id({"type": f"{DOMAIN}/admin/profile_save", "name": name, "old_name": old, "config": config})
        return await client.receive_json()

    assert (await save("safety", {"alerts": [leak], "cycle_interval": 7}))["success"]
    assert (await save("doors", {"alerts": [door, leak]}))["success"]
    assert (await save("tablet", {"alerts": [], "includes": ["safety", "doors", "nope"]}))["success"]
    assert hub.profiles["tablet"]["includes"] == ["safety", "doors"], "unknown ones dropped"
    eff = hub.effective("tablet")
    assert [a["message"] for a in eff["alerts"]] == ["Leak", "Door"], "in order; the same alert once"
    assert eff["cycle_interval"] == 7, "the first included one's look"
    assert (await save("tablet", {"alerts": [], "includes": ["tablet"]}, old="tablet"))["error"]["code"] == "bad_includes"
    # the editor gets a profile's own alerts; screens get it with its includes
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/state"})
    assert (await client.receive_json())["result"]["profiles"]["tablet"]["alerts"] == []
    _, hello = await _ws(hass, hass_ws_client, device_id="d", device_name="tab")
    assert [a["message"] for a in hello["profiles"]["tablet"]["alerts"]] == ["Leak", "Door"]
    # checked as one; the leak is in three profiles: one push
    hass.states.async_set("binary_sensor.leak", "on")
    await _tick(hass)
    await hass.async_block_till_done()
    assert hub.matcher.results["tablet"] == {"0": ["binary_sensor.leak"], "1": []}
    assert len(pushes) == 1, "an alert in several profiles: its push goes once"
    # renamed: the ones including it follow; deleted: dropped from them
    assert (await save("safe", {"alerts": [leak]}, old="safety"))["success"]
    assert hub.profiles["tablet"]["includes"] == ["safe", "doors"]
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/profile_delete", "name": "doors"})
    assert (await client.receive_json())["success"] and hub.profiles["tablet"]["includes"] == ["safe"]


async def test_profile_show_on(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    """A profile's banners show on the screens its show_on names, with no card: every screen, chosen logins or
    devices, or none (only in its cards). A profile from before takes it from its card's overlay_mode."""
    hass_storage["easy_alerts.devices"] = {"version": 1, "minor_version": 1, "key": "easy_alerts.devices",
        "data": {"profiles": {"old_on": {"alerts": [], "overlay_mode": True}, "old_off": {"alerts": []}}}}
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    assert hub.profiles["old_on"]["show_on"] == {"screens": "all"}
    assert hub.profiles["old_off"]["show_on"] == {"screens": "none"}
    client = await hass_ws_client(hass)

    async def save(name: str, config: dict) -> None:
        await client.send_json_auto_id({"type": f"{DOMAIN}/admin/profile_save", "name": name,
                                        "old_name": name if name in hub.profiles else None, "config": config})
        assert (await client.receive_json())["success"]

    await save("wall", {"alerts": [], "show_on": {"screens": "some", "devices": ["wall-tablet"], "users": []}})
    await save("bad", {"alerts": [], "show_on": {"screens": "what"}})
    assert hub.profiles["bad"]["show_on"] == {"screens": "all"}
    assert hub.profiles["wall"]["show_on"] == {"screens": "some", "users": [], "devices": ["wall-tablet"]}
    # an including profile doesn't take the first included one's show_on
    await save("stack", {"alerts": [], "includes": ["old_on"], "show_on": {"screens": "none"}})
    assert hub.effective("stack")["show_on"] == {"screens": "none"}
    scr, hello = await _ws(hass, hass_ws_client, device_id="d1", device_name="Chrome Linux")
    assert sorted(hello["shown_here"]) == ["bad", "old_on"]
    # the device is named wall-tablet: it now shows "wall" too, told at once
    await client.send_json_auto_id({"type": f"{DOMAIN}/device_label", "device_id": "d1", "label": "wall-tablet"})
    assert (await client.receive_json())["success"]
    msg = (await scr.receive_json())["event"]
    assert msg["type"] == "profiles" and sorted(msg["shown_here"]) == ["bad", "old_on", "wall"]
    # "some" with nobody ticked: no screen
    await save("wall", {"alerts": [], "show_on": {"screens": "some"}})
    msg = (await scr.receive_json())["event"]
    assert sorted(msg["shown_here"]) == ["bad", "old_on"]
