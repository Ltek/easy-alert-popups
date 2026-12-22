"""Websocket commands for the admin page (admins only)."""

from __future__ import annotations

import re
from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers import issue_registry as ir

from .const import ADDONS, DOMAIN, ISSUE_STALE_CARD, VERSION
from .hub import Hub

_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_\-]{0,40}$")
_POPUP_KEYS = ("view", "card", "title", "message", "theme", "priority", "duration", "snooze", "close_all", "users", "targets",
               "devices", "phones", "phone_image", "width", "height", "dismissible", "wake", "position", "hide_title",
               "margin", "modal", "section", "image", "icon", "tap")


@callback
def async_register(hass: HomeAssistant) -> None:
    for cmd in (ws_state, ws_popup_save, ws_popup_delete, ws_unsnooze, ws_settings, ws_yaml, ws_activity_clear,
                ws_alerts_save, ws_target_save, ws_target_delete, ws_library_save, ws_device_ack, ws_banner_save, ws_banner_delete, ws_style_save, ws_style_delete, ws_import_scan, ws_import_apply, ws_import_backups, ws_import_restore,
                ws_backup, ws_restore, ws_file_plan, ws_file_import, ws_diagnostics, ws_logs_clear,
                ws_notify_sources, ws_notify_history, ws_notify_history_clear, ws_notify_render, ws_notify_test, ws_status, ws_status_export):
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
        "alerts": [{**a, "id": k} for k, a in hub.alerts.items()],
        "targets": {n: {**t, "ids": hub.target_ids(t)} for n, t in hub.targets.items()},
        "groups": hub.groups(),
        "history_settings": {k: hub.settings.get(k) for k in ("history_keep", "history_keep_mode", "notifications_retention")},
        "rule_sets": hub.rule_sets, "themes": hub.themes,
        "uses": {"rule_sets": {str(r["id"]): hub._uses("rule_set", str(r["id"])) for r in hub.rule_sets},  # noqa: SLF001
                 "themes": {k: hub._uses("theme", k) for k in hub.themes},  # noqa: SLF001
                 "styles": {k: hub._uses("style", k) for k in hub.styles}},  # noqa: SLF001
        "banners": hub.banners,
        "styles": hub.styles,
        "acks": [{k: v for k, v in m.items() if k != "_to"} for m in hub.acks.values()],
        "devices": hub.device_list(),
        "open_screens": len(hub.screens),
        "activity": list(hub.activity),
        "notify_log": list(hub.matcher.notify.log) if hub.matcher else [],
        "banner_log": list(hub.banner_log),
        "snoozes": hub.snooze_list(),
        "status": _status_counts(hass, hub),
        "addons": [{"id": k, "tab": str(v.get("tab") or k), "title": str(v.get("title") or k), "icon": str(v.get("icon") or ""),
                    "module": str(v.get("module") or "")} for k, v in (hass.data.get(ADDONS) or {}).items() if v.get("module")],
        "settings": {"sidebar": hub.sidebar, "defaults": hub.defaults(),
                     "ack_cycle": hub.settings.get("ack_cycle"), "ack_cue": hub.settings.get("ack_cue"),
                     "history_days": hub.notify_history.days, "history_max": hub.notify_history.max_items,
                     "history_text": hub.notify_history.keep_text},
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
        vol.Optional("history_days"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=1, max=365))),
        vol.Optional("history_max"): vol.Any(None, vol.All(vol.Coerce(int), vol.Range(min=100, max=50000))),
        vol.Optional("history_text"): bool,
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
    hub.set_settings({k: msg[k] for k in ("sidebar", "defaults", "ack_cycle", "ack_cue", "history_days", "history_max",
                                          "history_text") if k in msg})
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


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/alerts_save", vol.Required("alerts"): [dict]})
@websocket_api.require_admin
@callback
def ws_alerts_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The whole alerts list, as edited on the Alerts tab (each keeps its id; new ones get one)."""
    import json  # noqa: PLC0415

    try:
        size = len(json.dumps(msg["alerts"]))
    except (TypeError, ValueError):
        connection.send_error(msg["id"], "invalid", "The alerts can't be saved (not plain data).")
        return
    if size > _PROFILE_MAX:
        connection.send_error(msg["id"], "too_big", "These alerts are too large to save.")
        return
    hub = _hub(hass)
    hub.set_alerts(msg["alerts"])
    connection.send_result(msg["id"], {"alerts": [{**a, "id": k} for k, a in hub.alerts.items()]})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/admin/target_save",
        vol.Required("name"): str,
        vol.Optional("old_name"): vol.Any(str, None),
        vol.Required("target"): dict,
    }
)
@websocket_api.require_admin
@callback
def ws_target_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Save a target: who, which alerts, banners or not, and its cards' settings."""
    hub = _hub(hass)
    name = msg["name"].strip().lower()
    old = (msg.get("old_name") or "").strip().lower() or None
    if not _NAME_RE.match(name):
        connection.send_error(msg["id"], "bad_name", "Use lower case letters, numbers, _ or - (e.g. kitchen-tablet).")
        return
    if name != old and name in hub.targets:
        connection.send_error(msg["id"], "name_taken", f'A target named "{name}" exists.')
        return
    hub.set_target(name, msg["target"], old)
    connection.send_result(msg["id"], {"name": name})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/target_delete", vol.Required("name"): str})
@websocket_api.require_admin
@callback
def ws_target_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    _hub(hass).set_target(msg["name"], None)
    connection.send_result(msg["id"])


# ── Import Easy Alert Cards from the dashboards into profiles (importer.py) ────────────────────────────────
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/import_scan"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_import_scan(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The dry run: every Easy Alert Card that has its own settings, and what it would become. Changes nothing."""
    from . import importer  # noqa: PLC0415

    res = await importer.async_scan(hass, set(_hub(hass).targets))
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


# ── Styles (the banner library and the themes, as one) ───────────────────────────────────────────────────────
BANNER_KEYS = ("message", "title", "theme", "icon", "badge", "image", "priority", "duration", "position", "margin",
               "width", "scale", "dismissible", "tap", "design", "animate", "flow", "acknowledge", "timebar", "timebar_glow")
# A style's card look (what a custom theme could set) and its own
LOOK_KEYS = ("message_size", "message_color", "entity_size", "entity_color", "flash_background", "pulse", "disable_animation",
             "color", "show_badge", "badge_label", "icon_color", "icon_size", "icon_image", "use_ha_icon", "use_entity_picture",
             "card_height", "card_height_fill", "compact", "font_scale", "text_align", "card_border", "severity_border", "card_background")
STYLE_KEYS = ("look", "design", "name", *BANNER_KEYS, *LOOK_KEYS)


def _save_style(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any], st: dict[str, Any]) -> None:
    hub = _hub(hass)
    name = msg["name"].strip().lower()
    old = (msg.get("old_name") or "").strip().lower() or None
    st = {k: v for k, v in st.items() if k in STYLE_KEYS and k not in ("theme", "priority") and v not in (None, "", [], {})}
    st.setdefault("look", "info")
    if not _NAME_RE.match(name):
        connection.send_error(msg["id"], "bad_name", "Use lower case letters, numbers, _ or - (e.g. washer-done).")
        return
    if name != old and name in hub.styles:
        connection.send_error(msg["id"], "name_taken", f'A style named "{name}" exists.')
        return
    from .services import SHOW_SCHEMA  # noqa: PLC0415

    try:
        SHOW_SCHEMA({"message": "x", **{k: v for k, v in st.items() if k in BANNER_KEYS}, "theme": st["look"]})
    except vol.Invalid as err:
        connection.send_error(msg["id"], "invalid", f"{err}")
        return
    hub.set_style(name, st, old)
    connection.send_result(msg["id"], {"name": name})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/admin/style_save",
        vol.Required("name"): str,
        vol.Optional("old_name"): vol.Any(str, None),
        vol.Required("style"): dict,
    }
)
@websocket_api.require_admin
@callback
def ws_style_save(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Save a style: its look (a classic theme or a design, with colours and sizes) and its banner settings."""
    _save_style(hass, connection, msg, dict(msg["style"]))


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
    """A banner style from before styles (an older page or editor): saved as a style."""
    b = dict(msg["banner"])
    if b.get("design") and b.get("theme"):
        b["look"] = b.pop("theme")
    elif b.get("design"):
        b["look"] = b.pop("design")
    else:
        b["look"] = b.pop("theme", None) or "info"
    _save_style(hass, connection, msg, b)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/style_delete", vol.Required("name"): str})
@websocket_api.require_admin
@callback
def ws_style_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    _hub(hass).set_style(msg["name"].strip().lower(), None)
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/banner_delete", vol.Required("name"): str})
@websocket_api.require_admin
@callback
def ws_banner_delete(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    _hub(hass).set_style(msg["name"].strip().lower(), None)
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


# ── Export / import / backup / diagnostics ────────────────────────────────────────────────────────────────────
@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/backup"})
@websocket_api.require_admin
@callback
def ws_backup(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    connection.send_result(msg["id"], _hub(hass).backup())


def _file_ok(connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> bool:
    import json  # noqa: PLC0415

    try:
        if len(json.dumps(msg["data"])) > 4 * _PROFILE_MAX:
            connection.send_error(msg["id"], "too_big", "This file is too large.")
            return False
    except (TypeError, ValueError):
        connection.send_error(msg["id"], "invalid", "This file isn't plain data.")
        return False
    if msg["data"].get("easy_alerts_export") != 1:
        connection.send_error(msg["id"], "not_ours", "This isn't an Easy Alerts & Popups export or backup file.")
        return False
    return True


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/restore", vol.Required("data"): dict})
@websocket_api.require_admin
@callback
def ws_restore(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    if not _file_ok(connection, msg):
        return
    if msg["data"].get("kind") != "backup":
        connection.send_error(msg["id"], "not_backup", "This is an export, not a backup: use Import instead.")
        return
    connection.send_result(msg["id"], _hub(hass).restore(msg["data"]))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/file_plan", vol.Required("data"): dict})
@websocket_api.require_admin
@callback
def ws_file_plan(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    if _file_ok(connection, msg):
        connection.send_result(msg["id"], {"items": _hub(hass).import_plan(msg["data"])})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/file_import", vol.Required("data"): dict,
                                  vol.Optional("choices", default={}): {str: vol.In(["add", "copy", "replace", "skip"])}})
@websocket_api.require_admin
@callback
def ws_file_import(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    if _file_ok(connection, msg):
        connection.send_result(msg["id"], _hub(hass).import_items(msg["data"], msg["choices"]))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/diagnostics"})
@websocket_api.require_admin
@callback
def ws_diagnostics(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    connection.send_result(msg["id"], _hub(hass).diagnostics())


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/logs_clear"})
@websocket_api.require_admin
@callback
def ws_logs_clear(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    hub = _hub(hass)
    hub.banner_log.clear()
    if hub.matcher:
        hub.matcher.notify.log.clear()
    connection.send_result(msg["id"])


# ── Notifications tab ─────────────────────────────────────────────────────────────────────────────────────
def _public_call(c: dict[str, Any], st: dict[str, Any] | None) -> dict[str, Any]:
    out = {k: v for k, v in c.items() if not k.startswith("_")}
    out["stats"] = st or {"last": 0, "d1": 0, "d7": 0, "d30": 0}
    return out


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/notify_sources"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_notify_sources(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Every automation and script that can send a notification, each call with when it last sent and how often;
    the senders that aren't any of them; and the counts for the summary."""
    import time  # noqa: PLC0415

    hub = _hub(hass)
    await hub.inventory.async_refresh_files()
    srcs = hub.inventory.sources()
    stats = hub.notify_history.stats()
    month = time.time() - 30 * 86400
    shown = [s for s in srcs if s["calls"] or s["via"]]
    out, calls, never = [], 0, 0
    for s in shown:
        cs = [_public_call(c, stats.get((s["entity_id"], c["path"]))) for c in s["calls"]]
        for c in cs:
            calls += 1
            c["never"] = c["enabled"] and s["on"] and c["stats"]["last"] < month
            never += bool(c["never"])
        out.append({k: v for k, v in s.items() if k not in ("calls", "scripts")} | {"calls": cs})
    unknown: dict[str, dict[str, Any]] = {}
    for e in hub.notify_history.items:
        if e.get("kind") in ("notify", "persistent", "speech") and not e.get("source") and not e.get("by_us"):
            for to in e.get("to") or ["the bell"]:
                u = unknown.setdefault(to, {"to": to, "count": 0, "last": 0})
                u["count"] += 1
                u["last"] = max(u["last"], e.get("t") or 0)
    connection.send_result(msg["id"], {
        "sources": out, "unknown": sorted(unknown.values(), key=lambda u: -u["last"]), "read_at": hub.inventory.read_at,
        "summary": {**hub.notify_history.summary(), "sources": len(shown), "calls": calls, "never": never}})


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/admin/notify_history",
    vol.Optional("kinds"): [str], vol.Optional("recipient"): vol.Any(str, [str], None), vol.Optional("source"): vol.Any(str, None),
    vol.Optional("unknown", default=False): bool, vol.Optional("since"): vol.Any(None, vol.Coerce(float)),
    vol.Optional("search"): vol.Any(str, None), vol.Optional("sends_only", default=False): bool,
    vol.Optional("offset", default=0): vol.All(int, vol.Range(min=0)),
    vol.Optional("limit", default=50): vol.All(int, vol.Range(min=1, max=500)),
})
@websocket_api.require_admin
@callback
def ws_notify_history(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    h = _hub(hass).notify_history
    connection.send_result(msg["id"], h.query(**{k: msg.get(k) for k in (
        "kinds", "recipient", "source", "unknown", "since", "search", "sends_only", "offset", "limit") if k in msg}))


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/notify_history_clear"})
@websocket_api.require_admin
@callback
def ws_notify_history_clear(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    hub = _hub(hass)
    hub.notify_history.clear()
    hub.clear_activity()
    if hub.matcher:
        hub.matcher.notify.log.clear()
    connection.send_result(msg["id"])


def _render(hass: HomeAssistant, value: Any) -> tuple[Any, list[str]]:
    """Templates in a value, rendered now (strings, lists, dicts). What can't be (it needs its run's trigger or
    variables) is left as written, and said."""
    from homeassistant.helpers.template import Template  # noqa: PLC0415

    errors: list[str] = []

    def one(v: Any) -> Any:
        if isinstance(v, str):
            if "{{" not in v and "{%" not in v:
                return v
            try:
                return Template(v, hass).async_render(parse_result=False, strict=True)
            except Exception as err:  # noqa: BLE001 - shown, not raised
                errors.append(f"{v[:60]}: {err}")
                return v
        if isinstance(v, list):
            return [one(x) for x in v]
        if isinstance(v, dict):
            return {k: one(x) for k, x in v.items()}
        return v

    return one(value), errors


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/notify_render", vol.Required("texts"): [str]})
@websocket_api.require_admin
@callback
def ws_notify_render(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Titles and messages with their current values (None: it needs its automation's run)."""
    out = []
    for t in msg["texts"][:500]:
        v, errs = _render(hass, t)
        out.append(None if errs else v)
    connection.send_result(msg["id"], {"texts": out})


@websocket_api.websocket_command({
    vol.Required("type"): f"{DOMAIN}/admin/notify_test", vol.Required("entity_id"): str, vol.Required("path"): str,
    vol.Optional("confirm", default=False): bool,
})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_notify_test(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Test send one call: without confirm, what would be sent (templates rendered now); with it, sent for real."""
    hub = _hub(hass)
    call = hub.inventory.find(msg["entity_id"], msg["path"])
    if not call:
        connection.send_error(msg["id"], "not_found", "That notification isn't in the automation or script any more.")
        return
    action = str(call["action"])
    if "{{" in action or "{%" in action or "." not in action:
        connection.send_error(msg["id"], "templated", "Its action is a template, so it can only be sent by its automation.")
        return
    raw = call.get("_raw") or {}
    data, errs = _render(hass, raw.get("data") or {})
    target, errs2 = _render(hass, raw.get("target") or {})
    preview = {"action": action, "data": data, "target": target, "errors": errs + errs2}
    if not msg["confirm"]:
        connection.send_result(msg["id"], {"preview": preview})
        return
    dom, svc = action.split(".", 1)
    if not hass.services.has_service(dom, svc):
        connection.send_error(msg["id"], "no_action", f"There is no action {action}.")
        return
    ctx = hub.matcher.notify.own_context(str(data.get("message") or ""), "test send") if hub.matcher else None
    try:
        await hass.services.async_call(dom, svc, data, target=target or None, blocking=True, context=ctx)
    except Exception as err:  # noqa: BLE001 - said on the page
        connection.send_error(msg["id"], "failed", f"{action} failed: {err}")
        return
    connection.send_result(msg["id"], {"preview": preview, "sent": True})


def _status_counts(hass: HomeAssistant, hub: Hub) -> dict[str, int]:
    from . import status  # noqa: PLC0415

    try:
        return status.counts(status.check(hass, hub))
    except Exception:  # noqa: BLE001 - the page still opens; the Status tab says what failed
        return {"problems": 0, "gaps": 0}


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/status"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_status(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The gaps and problems in what's set up (the Status tab)."""
    from . import status  # noqa: PLC0415

    hub = _hub(hass)
    if hub.inventory:
        await hub.inventory.async_refresh_files()
    found = status.check(hass, hub)
    connection.send_result(msg["id"], {"found": found, **status.counts(found)})


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/admin/status_export"})
@websocket_api.require_admin
@websocket_api.async_response
async def ws_status_export(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The Status tab's findings with what's needed to review them, as one file."""
    from . import status  # noqa: PLC0415

    hub = _hub(hass)
    if hub.inventory:
        await hub.inventory.async_refresh_files()
    connection.send_result(msg["id"], status.report(hass, hub))
