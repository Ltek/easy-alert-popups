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


def _alerts(hub: Hub, alerts: list[dict], rule_sets: list[dict] | None = None, everyone: bool = True) -> list[str]:
    """Put alerts into the library (ids a0, a1, …) and, by default, in a target for every screen."""
    if rule_sets is not None:
        hub.set_library(rule_sets=rule_sets)
    ids = [f"a{i}" for i in range(len(alerts))]
    hub.set_alerts([{"id": i, **a} for i, a in zip(ids, alerts)])
    if everyone:
        hub.set_target("all", {"everyone": True, "alerts": ids})
    return ids


async def test_targets(hass: HomeAssistant, hass_ws_client, hass_read_only_access_token, hass_storage) -> None:
    """Alerts and targets are saved by admins; every screen (any login) gets them in hello and on each change, with
    which targets are its own (most specific first) and which alerts it shows as banners."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "Kitchen", "d-tab", "kitchen-tablet", got.append))
    admin = await hass_ws_client(hass)

    async def ws(**m):
        await admin.send_json_auto_id(m)
        return await admin.receive_json()

    r = await ws(type=f"{DOMAIN}/admin/alerts_save", alerts=[
        {"name": "Kitchen light", "entity": "light.k", "state": "on", "message": "On", "groups": ["home", " home", ""]},
        {"id": "front", "entity": "lock.front", "state": "unlocked", "message": "Unlocked", "groups": ["doors"]},
        {"id": "front", "entity": "lock.back", "state": "unlocked", "message": "Back"}])
    assert r["success"] and [a["id"] for a in r["result"]["alerts"]] == ["kitchen_light", "front", "back"], "new ones get an id; a repeated id too"
    assert hub.alerts["kitchen_light"]["groups"] == ["home"]
    assert (await ws(type=f"{DOMAIN}/admin/target_save", name="Everyone", target={"everyone": True, "groups": ["home"], "banners": False}))["success"]
    assert (await ws(type=f"{DOMAIN}/admin/target_save", name="tablet", target={"devices": ["kitchen-tablet"], "groups": ["doors"],
                                                                               "alerts": ["back", "nope"], "cards": ["Wall Left"], "card": {"cycle_interval": 9, "alerts": [1]}}))["success"]
    assert hub.targets["tablet"]["alerts"] == ["back"] and hub.targets["tablet"]["cards"] == ["wall left"] and hub.targets["tablet"]["card"] == {"cycle_interval": 9}
    assert (await ws(type=f"{DOMAIN}/admin/target_save", name="bad name!", target={}))["error"]["code"] == "bad_name"
    assert (await ws(type=f"{DOMAIN}/admin/target_save", name="tablet", target={}))["error"]["code"] == "name_taken"
    last = [x for x in got if x["type"] == "library"][-1]
    assert last["here"] == {"targets": ["tablet", "everyone"], "banners": ["front", "back"]}, "device first; banners only from targets that show them"
    assert last["targets"]["tablet"]["ids"] == ["front", "back"] and [a["id"] for a in last["alerts"]] == ["kitchen_light", "front", "back"]
    # a non-admin page (another screen) gets them in its hello, but can't change them
    client, hello = await _ws(hass, hass_ws_client, user=hass_read_only_access_token, device_id="d2", device_name="tab")
    assert hello["here"] == {"targets": ["everyone"], "banners": []} and set(hello["library"]["targets"]) == {"everyone", "tablet"}
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/target_save", "name": "x", "target": {}})
    assert (await client.receive_json())["error"]["code"] == "unauthorized"
    # an alert deleted: gone from the targets that named it; rename and delete a target
    assert (await ws(type=f"{DOMAIN}/admin/alerts_save", alerts=[{**hub.alerts["front"], "id": "front"}]))["success"]
    assert hub.targets["tablet"]["alerts"] == [] and hub.target_ids(hub.targets["tablet"]) == ["front"]
    assert (await ws(type=f"{DOMAIN}/admin/target_save", name="kitchen", old_name="tablet", target=hub.targets["tablet"]))["success"]
    assert set(hub.targets) == {"everyone", "kitchen"}
    assert (await ws(type=f"{DOMAIN}/admin/target_delete", name="kitchen"))["success"] and set(hub.targets) == {"everyone"}
    st = (await ws(type=f"{DOMAIN}/admin/state"))["result"]
    assert st["groups"] == ["doors"] and [a["id"] for a in st["alerts"]] == ["front"] and st["targets"]["everyone"]["ids"] == []


async def test_targets_in_actions(hass: HomeAssistant) -> None:
    """easy_alerts.show / close with targets: their logins and devices (everyone: every screen; nobody: none)."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    tab: list[dict[str, Any]] = []
    pc: list[dict[str, Any]] = []
    hub.add(Screen("u1", "Kitchen", "d-tab", "kitchen-tablet", tab.append))
    hub.add(Screen("u2", "Alex", "d-pc", "office-pc", pc.append))
    hub.set_target("tablet", {"devices": ["kitchen-tablet"]})
    hub.set_target("all", {"everyone": True})
    hub.set_target("cards-only", {"cards": ["wall"]})
    r = await hass.services.async_call(DOMAIN, "show", {"message": "Hi", "targets": ["tablet"]}, blocking=True, return_response=True)
    assert r["screens"] == 1 and tab[-1]["message"] == "Hi" and not any(m.get("type") == "show" for m in pc)
    r = await hass.services.async_call(DOMAIN, "show", {"message": "Both", "targets": ["tablet"], "users": ["Alex"]}, blocking=True, return_response=True)
    assert r["screens"] == 2, "added to users"
    r = await hass.services.async_call(DOMAIN, "show", {"message": "All", "targets": ["all"], "users": ["nobody"]}, blocking=True, return_response=True)
    assert r["screens"] == 2, "everyone: every screen"
    r = await hass.services.async_call(DOMAIN, "show", {"message": "None", "targets": ["cards-only"]}, blocking=True, return_response=True)
    assert r["screens"] == 0 and "name no logins or devices" in r["reason"]
    hub.set_named("door", {"view": "eac-popups/doorbell", "targets": ["tablet"]})
    r = await hass.services.async_call(DOMAIN, "show", {"popup": "door"}, blocking=True, return_response=True)
    assert r["screens"] == 1, "a saved popup's targets"
    assert "targets" not in hub.named_for_screens()["door"]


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
    """Scan (changes nothing), apply (backup, alerts and targets, cards become target: <name>), restore."""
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
    home = {"views": [{"title": "Home", "cards": [card, {"type": "custom:easy-alert-card", "profile": "x"}, {"type": "custom:easy-alert-card"}]}]}
    assert (await ws(type="lovelace/config/save", url_path="dash-wall", config=wall))["success"]
    assert (await ws(type="lovelace/config/save", url_path=None, config=home))["success"]

    scan = (await ws(type=f"{DOMAIN}/admin/import_scan"))["result"]
    cards = scan["cards"]
    assert len(cards) == 3, "cards already showing targets (or an old profile) aren't listed"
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
    assert sorted(res["targets"]) == sorted({w1["name"], "locks"}) and res["cards"] == 3
    hub = hass.data[DOMAIN]
    t = hub.targets[w1["name"]]
    assert t["cards"] == [w1["name"]] and t["groups"] == [] and not t["everyone"] and t["card"] == {}, "layout stays on the card"
    assert [hub.alerts[i] for i in t["alerts"]] == [card["alerts"][0]], "the target lists its alerts (no group named after it)"
    assert not any(a.get("groups") for a in hub.alerts.values())
    new_wall = (await ws(type="lovelace/config", url_path="dash-wall"))["result"]
    sec = new_wall["views"][0]["sections"][0]["cards"]
    assert sec[1] == {"type": "custom:easy-alert-card", "target": w1["name"], "grid_options": {"columns": 6}}
    assert sec[2]["cards"][0] == {"type": "custom:easy-alert-card", "target": "locks"}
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
    assert hub.styles["washer"] == {"message": "Washer done", "look": "success"}, "and into styles"
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "Kitchen", "d-tab", "kitchen-tablet", got.append))
    await hass.services.async_call(DOMAIN, "show", {"popup": "washer"}, blocking=True)
    assert got[-1]["message"] == "Washer done", "popup: <name> still finds a moved banner"
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/banner_save", "name": "Mail", "banner": {
        "theme": "info", "position": "top-right", "width": 410, "scale": 1.5, "nope": 1, "message": ""}})
    r = await client.receive_json()
    assert r["success"] and hub.styles["mail"] == {"look": "info", "position": "top-right", "width": 410, "scale": 1.5}, "saved as a style"
    await hass.services.async_call(DOMAIN, "show", {"banner": "mail", "message": "Post is here"}, blocking=True)
    m = got[-1]
    assert (m["message"], m["theme"], m["position"], m["width"], m["scale"]) == ("Post is here", "info", "top-right", 410, 1.5)
    await hass.services.async_call(DOMAIN, "show", {"banner": "MAIL", "message": "x", "position": "bottom"}, blocking=True)
    assert got[-1]["position"] == "bottom", "the action's own settings win; names ignore case"
    with pytest.raises(ServiceValidationError, match="No style named"):
        await hass.services.async_call(DOMAIN, "show", {"banner": "nope", "message": "x"}, blocking=True)
    await hass.services.async_call(DOMAIN, "show", {"style": "flood", "message": "x"}, blocking=True)
    assert got[-1]["theme"] == "flood", "a preset (a classic theme or a design): screens draw it"
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/banner_save", "name": "bad", "banner": {"position": "middle"}})
    assert (await client.receive_json())["error"]["code"] == "invalid"
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/banner_delete", "name": "mail"})
    assert (await client.receive_json())["success"] and "mail" not in hub.styles
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/state"})
    assert set((await client.receive_json())["result"]["styles"]) == {"washer"}


async def test_profiles_become_alerts_and_targets(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    """Profiles (before 2026.12.11) become alerts and targets listing them (card ID = the profile, Shows on → who,
    includes → their alerts, card settings kept), once. Their banner look goes to the library and onto their alerts,
    with their voice and push defaults; history, latches and snapshots are kept; the profiles are kept unused."""
    leak = {"entity": "binary_sensor.leak", "state": "on", "message": "Leak", "tts": True}
    door = {"entity": "binary_sensor.door", "state": "on", "message": "Door", "push_notify": True}
    hass_storage["easy_alerts.devices"] = {"version": 1, "minor_version": 1, "key": "easy_alerts.devices", "data": {
        "banners_moved": True, "banners": {"wall": {"theme": "info"}},
        "profiles": {
            "wall": {"overlay_mode": True, "overlay_position": "bottom", "overlay_scale": 2, "alerts": [leak], "tts_entity": "media_player.k",
                     "cycle_interval": 7, "show_on": {"screens": "all"}, "notifications_retention": 7200},
            "doors": {"alerts": [door, leak], "push_notify_enabled": False, "show_on": {"screens": "some", "devices": ["kitchen-tablet"]}},
            "tablet": {"alerts": [], "includes": ["doors"], "show_on": {"screens": "none"}}},
        "history": {"wall": [{"ts": 1, "message": "old"}], "doors": [{"ts": 2, "message": "newer"}]},
        "latched": {"wall": ["k1"], "doors": ["k1", "k2"]}, "triggers": {"wall": {"k1": {"state": "on"}}}}}
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    assert hub.banners["wall-2"] == {"position": "bottom", "scale": 2}, "the look into the library (a used name gets a number)"
    by_msg = {a["message"]: (k, a) for k, a in hub.alerts.items()}
    lk, la = by_msg["Leak"]
    assert "groups" not in la and lk in hub.targets["wall"]["alerts"] and lk in hub.targets["doors"]["alerts"], \
        "the same alert in two profiles: one alert, in both targets (no groups named after targets)"
    assert la["style"] == "wall-2" and "tts_entity" not in la, "its banner look: a style; its speaker: its target's"
    assert hub.targets["wall"]["speakers"] == [{"entity": "media_player.k"}]
    dk, da = by_msg["Door"]
    assert "push_notify" not in da, "push_notify_enabled: false"
    w, d, t = hub.targets["wall"], hub.targets["doors"], hub.targets["tablet"]
    assert w["everyone"] and w["cards"] == ["wall"] and w["groups"] == [] and w["card"] == {"cycle_interval": 7}
    assert d["devices"] == ["kitchen-tablet"] and not d["everyone"] and d["banners"]
    assert t["groups"] == [] and t["banners"] is False and sorted(hub.target_ids(t)) == sorted([lk, dk]), "includes: their alerts"
    assert hub.settings["notifications_retention"] == 7200
    assert hub.styles["wall-2"] == {"look": "info", "position": "bottom", "scale": 2}
    assert [e["message"] for e in hub.history] == ["newer", "old"] and hub.latched == ["k1", "k2"] and hub.triggers == {"k1": {"state": "on"}}
    assert set(hub.legacy_profiles) == {"wall", "doors", "tablet"}
    _, hello = await _ws(hass, hass_ws_client, device_id="d", device_name="tab")
    assert hello["here"]["targets"] == ["wall"] and set(hello["library"]["styles"]) == {"wall", "wall-2"}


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
    assert hub.styles["tank"] == {"look": "water-tank", "animate": "always", "flow": "right_to_left"}, "a style sets no priority"
    await hass.services.async_call(DOMAIN, "show", {"banner": "tank", "message": "Rain tank low", "value": 18}, blocking=True)
    m = got[-1]
    assert (m["theme"], m["animate"], m["flow"], m["value"]) == ("water-tank", "always", "right_to_left", 18), "the look: screens draw its design"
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
    _alerts(hub, [{"rule_set": "leak"}, {"rule_set": "n"}], [leak, {"id": "n", "watch": "notifications", "groups": []}])
    m = [x for x in got if x["type"] == "matches"][-1]
    assert m["matches"] == {"a0": ["binary_sensor.basement_leak"], "a1": []}, "notifications: checked here too"
    n = len(got)
    hass.states.async_set("binary_sensor.kitchen_leak", "on", {"device_class": "moisture"})
    await hass.async_block_till_done()
    from datetime import timedelta  # noqa: PLC0415

    from homeassistant.util import dt as dt_util  # noqa: PLC0415
    from pytest_homeassistant_custom_component.common import async_fire_time_changed  # noqa: PLC0415

    async_fire_time_changed(hass, dt_util.utcnow() + timedelta(seconds=1))
    await hass.async_block_till_done()
    m = [x for x in got[n:] if x["type"] == "matches"]
    assert m and sorted(m[-1]["matches"]["a0"]) == ["binary_sensor.basement_leak", "binary_sensor.kitchen_leak"]
    # a screen opening later gets them in its hello; nothing new = nothing sent
    _, hello = await _ws(hass, hass_ws_client, device_id="d2", device_name="x")
    assert sorted(hello["matches"]["a0"]) == ["binary_sensor.basement_leak", "binary_sensor.kitchen_leak"]
    n = len(got)
    hub.matcher.check()
    assert not [x for x in got[n:] if x["type"] == "matches"], "no change: nothing sent"
    hub.set_alerts([])
    assert [x for x in got if x["type"] == "matches"][-1].get("full")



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
    _alerts(hub, [{"rule_set": "all", "message": "{title}"}, {"rule_set": "s23"}], [
        {"id": "all", "watch": "notifications", "groups": [{"mode": "exclude", "match": "any", "rules": [
            {"field": "notification_text", "op": "contains", "value": "clear_notification"}]}]},
        {"id": "s23", "watch": "notifications", "notification_destination": ["notify.mobile_app_s23"], "groups": []}])
    ctx = Context()
    hass.bus.async_fire("automation_triggered", {"entity_id": "automation.garage"}, context=ctx)
    await hass.services.async_call("notify", "mobile_app_pixel", {"title": "Garage", "message": "Open"}, blocking=True, context=ctx)
    await hass.services.async_call("notify", "mobile_app_s23", {"title": "Garage", "message": "Open"}, blocking=True, context=ctx)
    await _tick(hass)
    m = [x for x in got if x["type"] == "matches"][-1]
    ids = m["matches"]["a0"]
    assert len(ids) == 1, "a group's copies are one notification"
    n = m["notifications"][ids[0]]["attributes"]
    assert n["title"] == "Garage" and n["sent_by"] == ["automation.garage"]
    assert sorted(n["sent_to"]) == ["notify.mobile_app_pixel", "notify.mobile_app_s23"]
    assert m["matches"]["a1"] == ids, "to the S23 (one of the copies)"
    # a companion command isn't a notification; a dismissed one is gone for every screen
    await hass.services.async_call("notify", "mobile_app_s23", {"message": "clear_notification"}, blocking=True)
    hub.matcher.dismiss_notification(ids[0])
    await _tick(hass)
    assert [x for x in got if x["type"] == "matches"][-1]["matches"]["a0"] == []
    # persistent notifications too
    hass.services.async_call  # noqa: B018
    await hass.services.async_call("persistent_notification", "create", {"message": "Backup failed", "notification_id": "bk"}, blocking=True)
    await _tick(hass)
    assert [x for x in got if x["type"] == "matches"][-1]["matches"]["a0"] == ["notification.persistent_bk"]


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
    _alerts(hub, [
        {"entity": "binary_sensor.door", "state": "on", "message": "{name} is {state}", "push_notify": True,
         "push_notify_service": "notify.mobile_app_s23", "name": "Door"},
        {"entity": "sensor.mode", "on_change": True, "auto_dismiss_after": 30},
        {"rule_set": "all"}], [{"id": "all", "watch": "notifications", "groups": []}])
    hub.set_target("all", {**hub.targets["all"], "phones": ["notify.mobile_app_s23"]})  # where it pushes: its target's
    assert hub.matcher.results["a0"] == [] and hub.matcher.results["a1"] == []
    hass.states.async_set("binary_sensor.door", "on", {"friendly_name": "Front Door"})
    hass.states.async_set("sensor.mode", "away")
    await _tick(hass)
    assert hub.matcher.results["a0"] == ["binary_sensor.door"]
    assert hub.matcher.results["a1"] == ["sensor.mode"], "on_change: active after a change"
    await hass.async_block_till_done()
    assert len(pushes) == 1 and pushes[0].data == {"message": "Front Door is on", "title": "Door"}
    assert hub.matcher.results["a2"] == [], "our own push isn't a notification"
    freezer.tick(31)
    await _tick(hass, 31)
    assert hub.matcher.results["a1"] == [], "on_change: gone after auto_dismiss_after"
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
    _alerts(hub, [
        {"entity": "lock.front", "state": "{{ states('input_text.want') }}"},
        {"rule_set": {"groups": [{"mode": "include", "match": "all", "rules": [
            {"field": "state", "op": "gt", "value": "{{ 20 + 5 }}"}, {"field": "domain", "op": "eq", "value": "sensor"}]}]}},
        {"entity": "lock.front", "state": "{{ broken("}])
    assert hub.matcher.results == {"a0": ["lock.front"], "a1": ["sensor.temp"], "a2": []}


async def test_history_latches_snapshots_on_server(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    """History (each entry with its alert's id), persistent latches and trigger snapshots are kept here, for every screen."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    hass.states.async_set("binary_sensor.leak", "off", {"device_class": "moisture", "friendly_name": "Basement Leak"})
    await hass.async_block_till_done()
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "K", "d", "tab", got.append))
    hub.settings["history_keep"] = 2
    _alerts(hub, [{"rule_set": "m", "persistent": True, "message": "Leak: {name}", "theme": "water"}],
            [{"id": "m", "groups": [{"mode": "include", "match": "all", "rules": [
                {"field": "device_class", "op": "eq", "value": "moisture"}, {"field": "state", "op": "eq", "value": "on"}]}]}])
    hass.states.async_set("binary_sensor.leak", "on", {"device_class": "moisture", "friendly_name": "Basement Leak"})
    await _tick(hass)
    h = hub.history
    assert len(h) == 1 and h[0]["message"] == "Leak: Basement Leak" and h[0]["entity"] == "binary_sensor.leak" and h[0]["alert"] == "a0"
    assert [x for x in got if x["type"] == "history"][-1]["add"][0]["message"] == "Leak: Basement Leak"
    key = 'binary_sensor.leak||||=||undefined'
    assert hub.latched == [key] and hub.triggers[key]["state"] == "on"
    # the sensor clears: the persistent alert stays (latched), until it's dismissed
    hass.states.async_set("binary_sensor.leak", "off", {"device_class": "moisture", "friendly_name": "Basement Leak"})
    await _tick(hass)
    assert hub.matcher.results["a0"] == ["binary_sensor.leak"], "latched"
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/sync", "data": {"action": "persistent_dismiss", "key": key}})
    assert (await client.receive_json())["success"]
    await hass.async_block_till_done()
    assert hub.matcher.results["a0"] == [] and hub.latched == []
    assert {"type": "latched", "keys": []} in got
    # history keeps its limit; a screen opening later gets it all; Clear clears a card's alerts' history everywhere
    for _ in range(2):
        hass.states.async_set("binary_sensor.leak", "on", {"device_class": "moisture"})
        await _tick(hass)
        await client.send_json_auto_id({"type": f"{DOMAIN}/sync", "data": {"action": "persistent_dismiss", "key": key}})
        assert (await client.receive_json())["success"]
        hass.states.async_set("binary_sensor.leak", "off", {"device_class": "moisture"})
        await _tick(hass)
    assert len(hub.history) == 2, "history_keep: 2"
    hub.history.append({"ts": 0, "message": "other", "alert": "zz"})
    _, hello = await _ws(hass, hass_ws_client, device_id="d2", device_name="x")
    assert len(hello["history"]) == 3 and "latched" in hello and "triggers" in hello
    await client.send_json_auto_id({"type": f"{DOMAIN}/history_clear", "ids": ["a0"]})
    assert (await client.receive_json())["success"]
    assert [e["alert"] for e in hub.history] == ["zz"] and {"type": "history", "all": hub.history} in got


async def test_rule_set_and_theme_libraries(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    """Rule sets and themes are shared libraries. Profiles' own moved in (a clash gets a new id and the alerts
    follow); every screen sees the whole library; the page saves it."""
    leak = {"id": "leak", "groups": [{"mode": "include", "match": "all", "rules": [{"field": "state", "op": "eq", "value": "on"}]}]}
    leak2 = {"id": "leak", "groups": [{"mode": "include", "match": "all", "rules": [{"field": "state", "op": "eq", "value": "wet"}]}]}
    hass_storage["easy_alerts.devices"] = {"version": 1, "minor_version": 1, "key": "easy_alerts.devices", "data": {
        "banners_moved": True, "profiles": {
            "home": {"alerts": [{"rule_set": "leak", "theme": "w"}], "rule_sets": [leak], "custom_themes": {"w": {"base": "water"}}},
            "wall": {"alerts": [{"rule_set": "leak", "theme": "w"}], "rule_sets": [leak2], "custom_themes": {"w": {"base": "water"}}}}}}
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    assert {r["id"] for r in hub.rule_sets} == {"leak", "leak_wall"}, "the second one with the same id but other rules"
    assert sorted(a["rule_set"] for a in hub.alerts.values()) == ["leak", "leak_wall"]
    assert hub.themes == {"w": {"base": "water"}}, "the same theme: one"
    _, hello = await _ws(hass, hass_ws_client, device_id="d", device_name="tab")
    assert {r["id"] for r in hello["library"]["rule_sets"]} == {"leak", "leak_wall"} and hello["library"]["themes"] == {"w": {"base": "water"}}
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/state"})
    st = (await client.receive_json())["result"]
    assert len(st["uses"]["rule_sets"]["leak"]) == 1 and len(st["uses"]["styles"]["w"]) == 2, "the theme: a style"
    assert all(a["style"] == "w" and "theme" not in a for a in hub.alerts.values())
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/library_save", "rule_sets": [leak, leak]})
    assert (await client.receive_json())["error"]["code"] == "bad_ids"
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/library_save", "rule_sets": [leak], "themes": {}})
    assert (await client.receive_json())["success"] and [r["id"] for r in hub.rule_sets] == ["leak"] and hub.themes == {}


async def test_targets_add_up(hass: HomeAssistant, hass_ws_client) -> None:
    """A screen gets the alerts of every target it matches, each once; its push goes once; a device renamed to a
    target's device is told at once."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    hass.states.async_set("binary_sensor.leak", "off")
    await hass.async_block_till_done()
    pushes: list[Any] = []
    hass.services.async_register("notify", "mobile_app_s23", lambda c: pushes.append(c))
    ids = _alerts(hub, [{"entity": "binary_sensor.leak", "state": "on", "message": "Leak", "push_notify": True,
                         "push_notify_service": "mobile_app_s23", "groups": ["safety"]}], everyone=False)
    hub.set_target("everyone", {"everyone": True, "groups": ["safety"], "phones": ["mobile_app_s23"]})
    hub.set_target("tablet", {"devices": ["wall-tablet"], "alerts": ids, "phones": ["notify.mobile_app_s23"]})
    assert hub.alerts[ids[0]].get("push_notify_service") is None, "a library alert has no phone of its own"
    scr, hello = await _ws(hass, hass_ws_client, device_id="d1", device_name="Chrome Linux")
    assert hello["here"] == {"targets": ["everyone"], "banners": ids}
    client = await hass_ws_client(hass)
    await client.send_json_auto_id({"type": f"{DOMAIN}/device_label", "device_id": "d1", "label": "wall-tablet"})
    assert (await client.receive_json())["success"]
    msg = (await scr.receive_json())["event"]
    assert msg["type"] == "library" and msg["here"] == {"targets": ["tablet", "everyone"], "banners": ids}, "once, though two targets have it"
    hass.states.async_set("binary_sensor.leak", "on")
    await _tick(hass)
    await hass.async_block_till_done()
    assert len(pushes) == 1, "one push for the alert, whatever the targets"


async def test_styles(hass: HomeAssistant, hass_ws_client, hass_storage) -> None:
    """Custom themes and banner styles become styles, once: an alert's theme + banner style is one style (a pair
    that differs gets one of its own: the theme for the card, the banner's design and settings for the banner).
    Saved and renamed on the page (alerts follow); automations send style: <name>."""
    hass_storage["easy_alerts.devices"] = {"version": 1, "minor_version": 1, "key": "easy_alerts.devices", "data": {
        "banners_moved": True,
        "themes": {"red": {"base": "fire", "name": "Red", "color": "#f00"}},
        "banners": {"leak": {"design": "water-leak", "acknowledge": True}, "corner": {"theme": "info", "position": "top-right"}},
        "alerts": {"a": {"entity": "x.a", "theme": "red", "banner": "leak"}, "b": {"entity": "x.b", "theme": "flood"},
                   "c": {"entity": "x.c", "banner": "corner"}, "d": {"entity": "x.d", "theme": "warning", "popup": "door", "banner": "leak"},
                   "e": {"entity": "x.e", "theme": "info", "banner": "corner"}},
        "targets": {"all": {"everyone": True, "alerts": ["a", "b", "c", "d", "e"]}}}}
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    assert hub.styles["red"] == {"look": "fire", "name": "Red", "color": "#f00"}
    assert hub.styles["leak"] == {"look": "water-leak", "acknowledge": True}
    assert hub.styles["leak-red"] == {"look": "fire", "design": "water-leak", "acknowledge": True, "color": "#f00"}, "a pair"
    assert [hub.alerts[k].get("style") for k in "abcde"] == ["leak-red", "flood", "corner", "warning", "corner"]
    assert all("theme" not in a and "banner" not in a for a in hub.alerts.values())
    assert hub.alerts["d"]["popup"] == "door", "a popup alert keeps its popup; its style is its look in the card"
    client = await hass_ws_client(hass)

    async def ws(**m):
        await client.send_json_auto_id(m)
        return await client.receive_json()

    assert (await ws(type=f"{DOMAIN}/admin/style_save", name="corner-2", old_name="corner",
                     style={"look": "doorbell", "position": "top-left", "bogus": 1}))["success"]
    assert "corner" not in hub.styles and hub.styles["corner-2"] == {"look": "doorbell", "position": "top-left"}
    assert hub.alerts["c"]["style"] == "corner-2" and hub.alerts["e"]["style"] == "corner-2", "renamed: its alerts follow"
    assert (await ws(type=f"{DOMAIN}/admin/style_save", name="x", style={"position": "middle"}))["error"]["code"] == "invalid"
    assert (await ws(type=f"{DOMAIN}/admin/style_save", name="red", style={}))["error"]["code"] == "name_taken"
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "K", "d", "tab", got.append))
    await hass.services.async_call(DOMAIN, "show", {"style": "corner-2", "message": "Hi"}, blocking=True)
    assert (got[-1]["theme"], got[-1]["position"]) == ("doorbell", "top-left")
    assert (await ws(type=f"{DOMAIN}/admin/style_delete", name="corner-2"))["success"] and "corner-2" not in hub.styles


async def test_v30_who_and_where_are_targets(hass: HomeAssistant, hass_storage, hass_admin_user, hass_read_only_user) -> None:
    """Once: a style's priority moves onto its alerts (styles keep none); User Visibility → targets; each alert's
    speaker and phone → its targets'; what widens is logged."""
    hass_storage["easy_alerts.devices"] = {"version": 1, "minor_version": 1, "key": "easy_alerts.devices", "data": {
        "banners_moved": True, "styles_moved": True,
        "styles": {"big": {"look": "fire", "priority": "critical"}},
        "alerts": {
            "a": {"entity": "x.a", "style": "big"}, "b": {"entity": "x.b", "style": "flood"}, "c": {"entity": "x.c", "style": "info"},
            "d": {"entity": "x.d", "visible_to": "admin", "groups": ["g"]}, "e": {"entity": "x.e", "visible_to": ["Kim", "Lee"]},
            "f": {"entity": "x.f", "groups": ["g"], "push_notify": True, "push_notify_service": "notify.mobile_app_s23",
                  "tts": True, "tts_entity": "media_player.k"},
            "h": {"entity": "x.h", "groups": ["g"], "push_notify": True, "push_notify_service": "mobile_app_pixel"}},
        "targets": {"all": {"everyone": True, "groups": ["g"], "alerts": ["e"]}}}}
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    assert [hub.alerts[k].get("priority") for k in "abc"] == ["critical", "critical", None], "the style's; a preset's look"
    assert hub.styles["big"] == {"look": "fire"}
    assert "visible_to" not in hub.alerts["d"] and "groups" not in hub.alerts["d"]
    assert hub.targets["admins"]["users"] == [hass_admin_user.name] and hub.targets["admins"]["alerts"] == ["d"]
    assert hub.targets["only-kim-lee"]["users"] == ["Kim", "Lee"] and "e" not in hub.targets["all"]["alerts"]
    assert hub.target_ids(hub.targets["all"]) == ["f", "h"]
    assert hub.targets["all"]["phones"] == ["mobile_app_s23", "mobile_app_pixel"], "both of its alerts push: its phones stay"
    assert hub.targets["all"]["speakers"] == [] and hub.targets["all-speakers"]["speakers"] == [{"entity": "media_player.k"}]
    assert hub.target_ids(hub.targets["all-speakers"]) == ["f"], "only f spoke: the speaker moved to a target with just f"
    assert all("tts" not in a and "push_notify" not in a for a in hub.alerts.values()), "no per-alert switches"
    assert all("push_notify_service" not in a and "tts_entity" not in a for a in hub.alerts.values())
    log = [a["title"] for a in hub.activity if a.get("kind") == "migration"]
    assert any("mobile_app_pixel" in x and "x.f" not in x for x in log) and any("mobile_app_s23" in x for x in log), log
    assert hub.outputs("f") == ([{"entity": "media_player.k"}], ["mobile_app_s23", "mobile_app_pixel"])
    assert hub.outputs("h") == ([], ["mobile_app_s23", "mobile_app_pixel"])


async def test_groups_named_after_targets_go(hass: HomeAssistant, hass_storage) -> None:
    """2026.12.12.34: groups the importer named after targets go; each target lists those alerts itself. Other groups stay."""
    hass_storage["easy_alerts.devices"] = {"version": 1, "minor_version": 1, "key": "easy_alerts.devices", "data": {
        "banners_moved": True, "styles_moved": True, "v30": True, "v31": True,
        "alerts": {"a": {"entity": "x.a", "groups": ["wall", "safety"]}, "b": {"entity": "x.b", "groups": ["wall"]},
                   "c": {"entity": "x.c", "groups": ["safety"]}},
        "targets": {"wall": {"everyone": True, "groups": ["wall"], "alerts": ["c"]},
                    "phones": {"groups": ["safety", "wall"], "phones": ["mobile_app_s23"]}}}}
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    assert hub.alerts["a"]["groups"] == ["safety"] and "groups" not in hub.alerts["b"]
    assert hub.targets["wall"]["groups"] == [] and hub.targets["wall"]["alerts"] == ["c", "a", "b"]
    assert hub.targets["phones"]["groups"] == ["safety"] and sorted(hub.target_ids(hub.targets["phones"])) == ["a", "b", "c"]


async def test_one_alert_per_run_and_the_notification_log(hass: HomeAssistant) -> None:
    """2026.12.12.39: an automation run sending different words to two phones and a bell notification is three
    notifications (each logged, with why); a rule set with one_per_run shows it once."""
    from homeassistant.core import Context  # noqa: PLC0415

    assert await async_setup_component(hass, "persistent_notification", {})
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    got: list[dict[str, Any]] = []
    hub.add(Screen("u", "Kitchen", "d", "tab", got.append))
    for p in ("mobile_app_s23", "mobile_app_pixel"):
        hass.services.async_register("notify", p, lambda c: None)
    _alerts(hub, [{"rule_set": "all"}, {"rule_set": "one"}], [
        {"id": "all", "watch": "notifications", "groups": []},
        {"id": "one", "watch": "notifications", "groups": [], "one_per_run": True}])
    ctx = Context()
    hass.bus.async_fire("automation_triggered", {"entity_id": "automation.leak"}, context=ctx)
    await hass.services.async_call("notify", "mobile_app_s23", {"title": "Leak", "message": "Kim: water!"}, blocking=True, context=ctx)
    await hass.services.async_call("notify", "mobile_app_pixel", {"title": "Leak", "message": "Lee: water!"}, blocking=True, context=ctx)
    await hass.services.async_call("persistent_notification", "create", {"message": "Water!", "notification_id": "lk"}, blocking=True, context=ctx)
    await _tick(hass)
    m = [x for x in got if x["type"] == "matches"][-1]["matches"]
    assert len(m["a0"]) == 3, "without the option: one per notification"
    assert len(m["a1"]) == 1, "one_per_run: the run's first"
    log = list(hub.matcher.notify.log)
    assert [e["kind"] for e in log] == ["persistent", "notify", "notify"] and all(e["sent_by"] == ["automation.leak"] for e in log)
    assert "One alert per automation run" in log[0]["result"] and "One alert per automation run" in log[1]["result"]
    assert log[2]["result"] == "new"


async def test_backup_import_restore_and_diagnostics(hass: HomeAssistant, hass_ws_client) -> None:
    """An export or backup file: imported item by item (a used name: copy, replace or skip; copies keep their links),
    restored as a whole; diagnostics hold the setup and the logs; screens' banners are logged."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    client = await hass_ws_client(hass)

    async def ws(**m):
        await client.send_json_auto_id(m)
        return await client.receive_json()

    _alerts(hub, [{"id": "leak", "name": "Leak", "rule_set": "wet", "style": "blue"}], [{"id": "wet", "groups": []}])
    hub.set_style("blue", {"look": "info"})
    bk = (await ws(type=f"{DOMAIN}/admin/backup"))["result"]
    assert bk["kind"] == "backup" and bk["alerts"][0]["id"] == "leak" and "blue" in bk["styles"] and bk["targets"]
    plan = (await ws(type=f"{DOMAIN}/admin/file_plan", data=bk))["result"]["items"]
    assert all(p["exists"] for p in plan) and {p["kind"] for p in plan} == {"alerts", "styles", "rule_sets"}
    r = await ws(type=f"{DOMAIN}/admin/file_import", data=bk,
                  choices={"alerts:leak": "copy", "rule_sets:wet": "copy", "styles:blue": "skip"})
    assert r["result"] == {"alerts": 1, "styles": 0, "popups": 0, "rule_sets": 1}
    copy = next(a for a in hub.alerts.values() if a.get("name") == "Leak (copy)")
    assert copy["rule_set"] == "wet-copy" and copy["style"] == "blue" and len(hub.alerts) == 2
    assert not (await ws(type=f"{DOMAIN}/admin/restore", data={"easy_alerts_export": 1, "kind": "export"}))["success"]
    res = (await ws(type=f"{DOMAIN}/admin/restore", data=bk))["result"]
    assert res["alerts"] == 1 and list(hub.alerts) == ["leak"] and [r["id"] for r in hub.rule_sets] == ["wet"]
    assert (await ws(type=f"{DOMAIN}/banner_log", device_id="d1", alert="leak", entity="x.y", why="it started"))["success"]
    d = (await ws(type=f"{DOMAIN}/admin/diagnostics"))["result"]
    assert d["setup"]["alerts"][0]["id"] == "leak" and d["banner_log"][0]["alert"] == "leak" and "notification_log" in d
    from custom_components.easy_alerts.diagnostics import async_get_config_entry_diagnostics  # noqa: PLC0415

    assert (await async_get_config_entry_diagnostics(hass, None))["version"]


async def test_doorbell_starter_alerts_fire_on_a_ring(hass: HomeAssistant, hass_ws_client, freezer) -> None:
    """2026.12.16: what Popups → New popup → Doorbell (Easy Ring Styler) saves (tests/ring-starter.test.mjs checks the
    page makes exactly these): the popup with the card's copy, and alerts that match a ring and nothing else."""
    await _setup(hass)
    hub: Hub = hass.data[DOMAIN]
    client = await hass_ws_client(hass)
    card = {"type": "custom:easy-ring-styler-card", "live_entity": "camera.front", "doorbell_entity": "event.front_ding",
            "dashboard_behavior": "interactive", "dashboard_start": "live", "dashboard_live_muted": False}
    await client.send_json_auto_id({"type": f"{DOMAIN}/admin/popup_save", "name": "doorbell",
                                    "popup": {"card": card, "title": "Someone is at the front door", "duration": 60}})
    assert (await client.receive_json())["success"]
    assert hub.named["doorbell"]["card"] == card and hub.named["doorbell"]["duration"] == 60
    t0 = "2026-12-16T10:00:00.000+00:00"
    hass.states.async_set("event.front_ding", t0, {"event_type": "ring", "device_class": "doorbell"})
    hass.states.async_set("binary_sensor.bell", "off")
    await hass.async_block_till_done()
    _alerts(hub, [
        {"name": "Doorbell", "entity": "event.front_ding", "message": "Someone is at the front door", "popup": "doorbell",
         "on_change": True, "auto_dismiss_after": 60,
         "conditions": [{"entity": "{entity}", "attribute": "event_type", "state": ["ring", "press", "single_press", "ding"]}]},
        {"name": "Doorbell", "entity": "binary_sensor.bell", "message": "Someone is at the front door", "popup": "doorbell", "state": "on"}])
    await _tick(hass)
    assert hub.matcher.results["a0"] == [] and hub.matcher.results["a1"] == [], "nothing at the start"
    hass.states.async_set("event.front_ding", "2026-12-16T10:05:00.000+00:00", {"event_type": "motion", "device_class": "doorbell"})
    await _tick(hass)
    assert hub.matcher.results["a0"] == [], "another event type isn't a ring"
    hass.states.async_set("event.front_ding", "2026-12-16T10:06:00.000+00:00", {"event_type": "ring", "device_class": "doorbell"})
    hass.states.async_set("binary_sensor.bell", "on")
    await _tick(hass)
    assert hub.matcher.results["a0"] == ["event.front_ding"], "a ring: a new timestamp with event_type ring"
    assert hub.matcher.results["a1"] == ["binary_sensor.bell"], "off → on"
    freezer.tick(61)
    await _tick(hass, 61)
    assert hub.matcher.results["a0"] == [], "gone after 60 s, so the next ring opens it again"
    hass.states.async_set("event.front_ding", "2026-12-16T10:08:00.000+00:00", {"event_type": "press", "device_class": "doorbell"})
    await _tick(hass)
    assert hub.matcher.results["a0"] == ["event.front_ding"], "press on a doorbell is a ring too"
