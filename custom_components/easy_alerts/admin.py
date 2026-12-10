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
    for cmd in (ws_state, ws_popup_save, ws_popup_delete, ws_unsnooze, ws_settings, ws_yaml, ws_activity_clear,
                ws_profile_save, ws_profile_delete, ws_library_save, ws_device_ack, ws_banner_save, ws_banner_delete, ws_import_scan, ws_import_apply, ws_import_backups, ws_import_restore):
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
        # for the profile editor: its own alerts (and includes), with the libraries; screens get them with includes
        "profiles": {k: hub.effective(k, includes=False) for k in hub.profiles},
        "rule_sets": hub.rule_sets, "themes": hub.themes,
        "uses": {"rule_sets": {str(r["id"]): hub._uses("rule_set", str(r["id"])) for r in hub.rule_sets},  # noqa: SLF001
                 "themes": {k: hub._uses("theme", k) for k in hub.themes}},  # noqa: SLF001
        "banners": hub.banners,
        "acks": [{k: v for k, v in m.items() if k != "_to"} for m in hub.acks.values()],
        "devices": hub.device_list(),
        "open_screens": len(hub.screens),
        "activity": list(hub.activity),
        "snoozes": hub.snooze_list(),
        "settings": {"sidebar": hub.sidebar, "defaults": hub.defaults(),
                     "ack_cycle": hub.settings.get("ack_cycle"), "ack_cue": hub.settings.get("ack_cue")},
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
        vol.Optional("ack_cycle"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=1, max=60))),
        vol.Optional("ack_cue"): vol.Any(None, vol.In(["glow_pulse", "glow", "pulse", "off"])),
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
    hub.set_settings({k: msg[k] for k in ("sidebar", "defaults", "ack_cycle", "ack_cue") if k in msg})
    if "ack_cycle" in msg or "ack_cue" in msg:
        hub.push_ack_settings()
    if hub.sidebar != sidebar_before:
        from .panel import async_register_panel  # noqa: PLC0415

        await async_register_panel(hass)
    connection.send_result(msg["id"], {"sidebar": hub.sidebar, "defaults": hub.defaults(), "ack": hub.ack_settings()})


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


_PROFILE_MAX = 1_000_000  # bytes of JSON: far more than any card's settings


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/admin/profile_save",
        vol.Required("name"): str,
        vol.Optional("old_name"): vol.Any(str, None),
        vol.Required("config"): dict,
    }
)
@websocket_api.require_admin
@callback
def ws_profile_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Save a profile: an Easy Alert Card's settings, shown by every card with profile: <name>."""
    import json  # noqa: PLC0415

    hub = _hub(hass)
    name = msg["name"].strip().lower()
    old = (msg.get("old_name") or "").strip().lower() or None
    if not _NAME_RE.match(name):
        connection.send_error(msg["id"], "bad_name", "Use lower case letters, numbers, _ or - (e.g. wall).")
        return
    if name != old and name in hub.profiles:
        connection.send_error(msg["id"], "name_taken", f'A profile named "{name}" exists.')
        return
    try:
        size = len(json.dumps(msg["config"]))
    except (TypeError, ValueError):
        connection.send_error(msg["id"], "invalid", "The settings can't be saved (not plain data).")
        return
    if size > _PROFILE_MAX:
        connection.send_error(msg["id"], "too_big", "These settings are too large to save.")
        return
    inc = msg["config"].get("includes")
    if inc is not None:
        if not isinstance(inc, list) or name in [str(i) for i in inc]:
            connection.send_error(msg["id"], "bad_includes", "A profile can't include itself.")
            return
        msg["config"]["includes"] = [str(i) for i in dict.fromkeys(inc) if str(i) in hub.profiles] or None
        if not msg["config"]["includes"]:
            msg["config"].pop("includes")
    if old and old != name:
        hub.profiles.pop(old, None)
        for p in hub.profiles.values():  # renamed: profiles that included it follow
            if old in (p.get("includes") or []):
                p["includes"] = [name if i == old else i for i in p["includes"]]
    hub.set_profile(name, msg["config"], clash="update")  # the editor shows the libraries: its edits are theirs
    connection.send_result(msg["id"], {"name": name})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/profile_delete", vol.Required("name"): str})
@websocket_api.require_admin
@callback
def ws_profile_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    _hub(hass).set_profile(msg["name"], None)
    connection.send_result(msg["id"])


# ── Import Easy Alert Cards from the dashboards into profiles (importer.py) ────────────────────────────────
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/import_scan"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_import_scan(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The dry run: every Easy Alert Card that has its own settings, and what it would become. Changes nothing."""
    from . import importer  # noqa: PLC0415

    res = await importer.async_scan(hass, set(_hub(hass).profiles))
    res["backups"] = await importer.async_backups(hass)
    connection.send_result(msg["id"], res)


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/admin/import_apply",
        vol.Required("items"): [vol.Schema({
            vol.Required("dashboard"): str, vol.Required("path"): list, vol.Required("sig"): str,
            vol.Required("name"): vol.All(str, vol.Strip, vol.Lower), vol.Optional("where"): str,
        }, extra=vol.REMOVE_EXTRA)],
    }
)
@websocket_api.require_admin
@websocket_api.async_response
async def ws_import_apply(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    from . import importer  # noqa: PLC0415

    if not msg["items"]:
        connection.send_error(msg["id"], "nothing", "Choose at least one card.")
        return
    try:
        res = await importer.async_apply(hass, msg["items"], _hub(hass))
    except ValueError as err:
        connection.send_error(msg["id"], "import_failed", str(err))
        return
    connection.send_result(msg["id"], res)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/import_backups"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_import_backups(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    from . import importer  # noqa: PLC0415

    connection.send_result(msg["id"], await importer.async_backups(hass))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/import_restore", vol.Required("backup"): str})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_import_restore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    from . import importer  # noqa: PLC0415

    try:
        done = await importer.async_restore(hass, msg["backup"])
    except ValueError as err:
        connection.send_error(msg["id"], "restore_failed", str(err))
        return
    _hub(hass).log(kind="restore", title=f"dashboards restored from {msg['backup']}: {', '.join(done)}")
    connection.send_result(msg["id"], {"dashboards": done})


# ── The banner library ─────────────────────────────────────────────────────────────────────────────────────
BANNER_KEYS = ("message", "title", "theme", "icon", "badge", "image", "priority", "duration", "position", "margin",
               "width", "scale", "dismissible", "tap", "design", "animate", "flow", "acknowledge")


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/admin/banner_save",
        vol.Required("name"): str,
        vol.Optional("old_name"): vol.Any(str, None),
        vol.Required("banner"): dict,
    }
)
@websocket_api.require_admin
@callback
def ws_banner_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    hub = _hub(hass)
    name = msg["name"].strip().lower()
    old = (msg.get("old_name") or "").strip().lower() or None
    b = {k: v for k, v in msg["banner"].items() if k in BANNER_KEYS and v not in (None, "", [], {})}
    if not _NAME_RE.match(name):
        connection.send_error(msg["id"], "bad_name", "Use lower case letters, numbers, _ or - (e.g. washer-done).")
        return
    if name != old and name in hub.banners:
        connection.send_error(msg["id"], "name_taken", f'A banner named "{name}" exists.')
        return
    from .services import SHOW_SCHEMA  # noqa: PLC0415

    try:
        SHOW_SCHEMA({"message": "x", **b})
    except vol.Invalid as err:
        connection.send_error(msg["id"], "invalid", f"{err}")
        return
    if old and old != name:
        hub.banners.pop(old, None)
    hub.set_banner(name, b)
    connection.send_result(msg["id"], {"name": name})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/banner_delete", vol.Required("name"): str})
@websocket_api.require_admin
@callback
def ws_banner_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    _hub(hass).set_banner(msg["name"], None)
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/admin/device_ack",
        vol.Required("device_id"): str,
        vol.Optional("ack_cycle"): vol.Any(None, vol.All(vol.Coerce(float), vol.Range(min=1, max=60))),
        vol.Optional("ack_cue"): vol.Any(None, vol.In(["glow_pulse", "glow", "pulse", "off"])),
    }
)
@websocket_api.require_admin
@callback
def ws_device_ack(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """One device's own cycle time / critical cue for banners waiting to be acknowledged (None = the default)."""
    hub = _hub(hass)
    dev = hub.devices.get(msg["device_id"])
    if dev is None:
        connection.send_error(msg["id"], "not_found", "No such device.")
        return
    for k in ("ack_cycle", "ack_cue"):
        if k in msg:
            if msg[k] in (None, ""):
                dev.pop(k, None)
            else:
                dev[k] = msg[k]
    hub._save(1)  # noqa: SLF001
    hub.push_ack_settings()
    connection.send_result(msg["id"], hub.ack_settings(msg["device_id"]))


@websocket_api.websocket_command(
    {vol.Required("type"): f"{DOMAIN}/admin/library_save", vol.Optional("rule_sets"): list, vol.Optional("themes"): dict}
)
@websocket_api.require_admin
@callback
def ws_library_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The rule set / theme libraries, edited on the page (as a whole)."""
    hub = _hub(hass)
    ids = [str(r.get("id")) for r in msg.get("rule_sets") or [] if isinstance(r, dict)]
    if len(ids) != len(set(ids)) or any(not i or i == "None" for i in ids):
        connection.send_error(msg["id"], "bad_ids", "Every rule set needs its own id.")
        return
    hub.set_library(msg.get("rule_sets"), msg.get("themes"))
    connection.send_result(msg["id"], {"rule_sets": len(hub.rule_sets), "themes": len(hub.themes)})
