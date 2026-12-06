"""Websocket commands for the admin page (admins only)."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir

from .const import DOMAIN, ISSUE_STALE_CARD, VERSION
from .hub import Hub

_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_\-]{0,40}$")
_POPUP_KEYS = ("view", "card", "title", "message", "theme", "priority", "duration", "snooze", "close_all", "users",
               "devices", "phones", "phone_image", "width", "height", "dismissible", "wake", "position", "hide_title",
               "margin", "modal", "section", "image", "icon", "tap")


@callback
def async_register(hass: HomeAssistant) -> None:
    for cmd in (ws_state, ws_popup_save, ws_popup_delete, ws_unsnooze, ws_settings, ws_yaml, ws_activity_clear):
        websocket_api.async_register_command(hass, cmd)


def _hub(hass: HomeAssistant) -> Hub:
    return hass.data[DOMAIN]


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/state"})
@websocket_api.require_admin
@callback
def ws_state(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Everything the admin page shows."""
    hub = _hub(hass)
    fe = hass.data.get(f"{DOMAIN}_frontend", {})
    issue = ir.async_get(hass).async_get_issue(DOMAIN, ISSUE_STALE_CARD)
    connection.send_result(msg["id"], {
        "version": VERSION,
        "enabled": hub.enabled,
        "card_version": hub.card_version,
        "card_source": "bundled" if fe.get("card_url") else "separate",
        "stale_card": dict(issue.translation_placeholders or {}) if issue else None,
        "popups": hub.named,
        "devices": hub.device_list(),
        "open_screens": len(hub.screens),
        "activity": list(hub.activity),
        "snoozes": hub.snooze_list(),
        "settings": {"sidebar": hub.sidebar, "defaults": hub.defaults()},
    })


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/admin/popup_save",
        vol.Required("name"): str,
        vol.Optional("old_name"): vol.Any(str, None),
        vol.Required("popup"): dict,
    }
)
@websocket_api.require_admin
@callback
def ws_popup_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    hub = _hub(hass)
    name = msg["name"].strip().lower()
    old = (msg.get("old_name") or "").strip().lower() or None
    p = {k: v for k, v in msg["popup"].items() if k in _POPUP_KEYS}
    if not _NAME_RE.match(name):
        connection.send_error(msg["id"], "bad_name", "Use lower case letters, numbers, _ or - (e.g. doorbell).")
        return
    if name != old and name in hub.named:
        connection.send_error(msg["id"], "name_taken", f'A popup named "{name}" exists.')
        return
    if not (p.get("view") or p.get("card") or p.get("message")):
        connection.send_error(msg["id"], "nothing_to_show", "Choose a dashboard view, cards or a banner message.")
        return
    if p.get("card") is not None and not (isinstance(p["card"], dict) and p["card"].get("type")):
        connection.send_error(msg["id"], "card_type", "The cards need a type, e.g. type: vertical-stack.")
        return
    from .services import SHOW_SCHEMA  # noqa: PLC0415

    try:
        SHOW_SCHEMA({k: v for k, v in p.items() if v not in (None, "", [], {})})
    except vol.Invalid as err:
        connection.send_error(msg["id"], "invalid", f"{err}")
        return
    if old and old != name:
        hub.set_named(old, None)
    hub.set_named(name, p)
    connection.send_result(msg["id"], {"name": name})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/popup_delete", vol.Required("name"): str})
@websocket_api.require_admin
@callback
def ws_popup_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    _hub(hass).set_named(msg["name"], None)
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/admin/unsnooze", vol.Required("kind"): vol.In(["popup", "card"]),
     vol.Required("key"): str}
)
@websocket_api.require_admin
@callback
def ws_unsnooze(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    hub = _hub(hass)
    gone = hub.unsnooze(msg["kind"], msg["key"])
    if gone and msg["kind"] == "card":  # the cards on every screen follow
        hub.send({"type": "sync", "data": {"action": "unsnooze", "key": msg["key"], "deviceId": "admin"}}, [], [])
    connection.send_result(msg["id"], {"removed": gone})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/admin/settings",
        vol.Optional("sidebar"): bool,
        vol.Optional("defaults"): vol.Schema({
            vol.Optional("duration"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=86400))),
            vol.Optional("snooze"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=0, max=1440))),
            vol.Optional("priority"): vol.Any(None, vol.In(["critical", "warning", "info", "low"])),
        }),
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_settings(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    hub = _hub(hass)
    sidebar_before = hub.sidebar
    hub.set_settings({k: msg[k] for k in ("sidebar", "defaults") if k in msg})
    if hub.sidebar != sidebar_before:
        from .panel import async_register_panel  # noqa: PLC0415

        await async_register_panel(hass)
    connection.send_result(msg["id"], {"sidebar": hub.sidebar, "defaults": hub.defaults()})


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/admin/yaml", vol.Optional("text"): str, vol.Optional("value"): object}
)
@websocket_api.require_admin
@callback
def ws_yaml(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """YAML ↔ data for the page's card editor (text → value, or value → text)."""
    from homeassistant.util.yaml import dump, parse_yaml  # noqa: PLC0415

    if "text" in msg:
        try:
            value = parse_yaml(msg["text"]) if msg["text"].strip() else None
        except HomeAssistantError as err:
            connection.send_error(msg["id"], "yaml", str(err))
            return
        connection.send_result(msg["id"], {"value": value})
    else:
        connection.send_result(msg["id"], {"text": dump(msg.get("value")) if msg.get("value") is not None else ""})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/activity_clear"})
@websocket_api.require_admin
@callback
def ws_activity_clear(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    _hub(hass).clear_activity()
    connection.send_result(msg["id"], {})
