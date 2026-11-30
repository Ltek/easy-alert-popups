"""Tests for Easy Alert Popups: setup, the channel, targets, the actions, the device list."""

from __future__ import annotations

from typing import Any

import pytest
from pytest_homeassistant_custom_component.common import MockConfigEntry

from homeassistant.core import HomeAssistant
from homeassistant.exceptions import ServiceValidationError
from homeassistant.setup import async_setup_component

from custom_components.easy_alert_popups.const import DOMAIN
from custom_components.easy_alert_popups.hub import Hub, Screen


async def _setup(hass: HomeAssistant, entry: bool = True) -> MockConfigEntry | None:
    assert await async_setup_component(hass, DOMAIN, {})
    if not entry:
        return None
    e = MockConfigEntry(domain=DOMAIN, title="Easy Alert Popups", data={})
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
    assert r["type"] == "create_entry" and r["title"] == "Easy Alert Popups"
    r = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
    assert r["type"] == "abort" and r["reason"] == "single_instance_allowed"


async def test_subscribe_says_hello_and_show_reaches_it(hass: HomeAssistant, hass_ws_client) -> None:
    await _setup(hass)
    client, hello = await _ws(hass, hass_ws_client, device_id="dev-1", device_name="kitchen-tablet")
    assert hello["type"] == "hello" and hello["enabled"] is True
    res = await hass.services.async_call(DOMAIN, "show", {"view": "eac-popups/doorbell", "title": "Door"},
                                         blocking=True, return_response=True)
    assert res == {"screens": 1}
    ev = (await client.receive_json())["event"]
    assert ev == {"type": "show", "view": "eac-popups/doorbell", "title": "Door"}
    await hass.services.async_call(DOMAIN, "close", {}, blocking=True)
    assert (await client.receive_json())["event"] == {"type": "close"}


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

    from custom_components.easy_alert_popups import frontend_setup  # noqa: PLC0415

    added: list[str] = []
    monkeypatch.setattr(frontend, "add_extra_js_url", lambda h, url, es5=False: added.append(url))
    monkeypatch.setattr(frontend, "remove_extra_js_url", lambda h, url, es5=False: added.remove(url))
    hass.http = type("H", (), {"async_register_static_paths": staticmethod(lambda paths: _done())})()
    await _setup(hass)
    loader = [u for u in added if "easy-alert-popups-loader.js" in u]
    assert len(loader) == 1, added
    assert "card=/easy_alert_popups/easy-alert-card.js%3Fv%3D" in loader[0], loader[0]
    # set up again (a reload): still one loader
    await frontend_setup.async_register_frontend(hass)
    assert len([u for u in added if "loader" in u]) == 1


async def _done() -> None:
    return None


async def test_resource_kept_single(hass: HomeAssistant) -> None:
    """The card becomes one Dashboard resource; a separately installed card is used instead (ours removed)."""
    from custom_components.easy_alert_popups.frontend_setup import _ensure_resource  # noqa: PLC0415
    from homeassistant.components.lovelace.resources import ResourceStorageCollection  # noqa: PLC0415

    class Res(ResourceStorageCollection):
        def __init__(self):  # no storage: a list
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

    res = Res()
    from homeassistant.components.lovelace.const import LOVELACE_DATA  # noqa: PLC0415

    hass.data[LOVELACE_DATA] = type("L", (), {"resources": res})()
    assert await _ensure_resource(hass, "/easy_alert_popups/easy-alert-card.js?v=1") is False
    assert [i["url"] for i in res.items] == ["/easy_alert_popups/easy-alert-card.js?v=1"]
    assert await _ensure_resource(hass, "/easy_alert_popups/easy-alert-card.js?v=2") is False
    assert [i["url"] for i in res.items] == ["/easy_alert_popups/easy-alert-card.js?v=2"], "updated, not added"
    res.items.append({"id": "hacs", "type": "module", "url": "/hacsfiles/easy-alert-card/easy-alert-card.js?hacstag=1"})
    assert await _ensure_resource(hass, "/easy_alert_popups/easy-alert-card.js?v=3") is True
    assert [i["id"] for i in res.items] == ["hacs"], "the separate card is used; ours removed"


def test_frontend_files_bundled() -> None:
    """The card loads its editor from the file next to it: both must ship (and the loader)."""
    from pathlib import Path  # noqa: PLC0415

    fe = Path(__file__).parent.parent / "custom_components" / "easy_alert_popups" / "frontend"
    for name in ("easy-alert-card.js", "easy-alert-card-editor.js", "easy-alert-popups-loader.js"):
        assert (fe / name).is_file(), f"{name} missing from frontend/"
    card = (fe / "easy-alert-card.js").read_text(encoding="utf-8")
    assert "./easy-alert-card-editor.js" in card, "the card still loads its editor from the file next to it"
