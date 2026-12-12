"""The channel every open page subscribes to (any login, admin or not), and what pages report back."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN, EVENT_CLOSED, OLD_DOMAIN, OLD_EVENT_CLOSED, VERSION, WS_CLOSED, WS_DEVICES, WS_SHAPE, WS_SNOOZE, WS_SUBSCRIBE
from .hub import Hub, Screen

_HOW = ["button", "tap_outside", "escape", "timer", "replaced", "action", "snooze", "acknowledged", "other"]


@callback
def async_register(hass: HomeAssistant) -> None:
    for cmd in (ws_subscribe, ws_devices, ws_device_label, ws_closed, ws_shape, ws_snooze, ws_sync, ws_notification_dismiss,
                ws_history_clear, ws_banner_log):
        websocket_api.async_register_command(hass, cmd)
    # Pages still running a card from before the rename send the old command names: they keep working (and the
    # hello tells them a newer card is there, so they reload once)
    for cmd in (ws_subscribe, ws_closed, ws_shape, ws_snooze, ws_sync):
        old = cmd._ws_command.replace(f"{DOMAIN}/", f"{OLD_DOMAIN}/", 1)  # noqa: SLF001
        schema = cmd._ws_schema.extend({vol.Required("type"): old})  # noqa: SLF001
        websocket_api.async_register_command(hass, old, cmd, schema)


def _hub(hass: HomeAssistant) -> Hub:
    return hass.data[DOMAIN]


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_SUBSCRIBE,
        vol.Optional("device_id", default=""): vol.All(str, vol.Length(max=64)),
        vol.Optional("device_name", default=""): vol.All(str, vol.Length(max=64)),
        vol.Optional("card_version", default=""): vol.All(str, vol.Length(max=32)),
    }
)
@callback
def ws_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Start receiving popups for this page. The first message says whether the integration is on, the card
    version it ships (an older page reloads once to get it), and the camera shapes learned so far."""
    hub = _hub(hass)
    user = connection.user
    msg_id = msg["id"]

    @callback
    def send(message: dict[str, Any]) -> None:
        connection.send_message(websocket_api.event_message(msg_id, message))

    screen = Screen(user_id=user.id if user else "", user_name=user.name if user else "",
                    device_id=msg["device_id"], device_name=msg["device_name"], send=send,
                    card_version=msg["card_version"])
    remove = hub.add(screen)
    connection.subscriptions[msg_id] = remove
    connection.send_result(msg_id)
    send({"type": "hello", "enabled": hub.enabled, "version": VERSION, "card_version": hub.card_version,
          "device_label": hub.label(msg["device_id"]), "shapes": hub.shapes, "sync": hub.sync, "library": hub.library(),
          "here": hub.here(screen),
          "acks": hub.acks_for(screen), "ack": hub.ack_settings(msg["device_id"]),
          "named": hub.named_for_screens(), "matches": hub.matcher.results if hub.matcher else {},
          "notifications": hub.matcher.notifications if hub.matcher else {}, "actions": bool(hub.matcher),
          "history": hub.history, "latched": hub.latched, "triggers": hub.triggers})
    if hub.enabled:  # an update without a restart: the first page after it refreshes the card's copy and resource
        from .frontend_setup import async_refresh_frontend  # noqa: PLC0415

        hass.async_create_task(async_refresh_frontend(hass), eager_start=False)


@websocket_api.websocket_command({vol.Required("type"): WS_DEVICES})
@websocket_api.require_admin
@callback
def ws_devices(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The devices seen (for choosing a target): admins only, as it lists every login's devices."""
    connection.send_result(msg["id"], {"devices": _hub(hass).device_list()})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/device_label",
        vol.Required("device_id"): str,
        vol.Optional("label", default=""): vol.All(str, vol.Length(max=64)),
        vol.Optional("forget", default=False): bool,
    }
)
@websocket_api.require_admin
@callback
def ws_device_label(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    hub = _hub(hass)
    if msg["forget"]:
        hub.forget(msg["device_id"])
    else:
        hub.set_label(msg["device_id"], msg["label"])
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_CLOSED,
        vol.Optional("popup_id", default=""): vol.All(str, vol.Length(max=64)),
        vol.Optional("how", default="other"): vol.In(_HOW),
        vol.Optional("device_id", default=""): vol.All(str, vol.Length(max=64)),
    }
)
@callback
def ws_closed(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A page closed a popup: fire easy_alerts_closed, and close it everywhere if it was sent that way."""
    hub = _hub(hass)
    user = connection.user
    pid = msg["popup_id"]
    info = hub.popups.get(pid, {})
    _fire_closed(hass, {
        "popup_id": pid, "how": msg["how"], "view": info.get("view"),
        "user": user.name if user else None, "user_id": user.id if user else None,
        "device": hub.label(msg["device_id"]) or None, "device_id": msg["device_id"] or None,
    })
    if msg["how"] not in ("replaced", "action"):
        hub.log(kind="closed", popup_id=pid, view=info.get("view"), how=msg["how"], user=user.name if user else None,
                device=hub.label(msg["device_id"]) or None)
    if pid and msg["how"] == "acknowledged":  # acknowledged on one screen: gone from all of them
        hub.ack_clear(pid)
    if pid and info.get("close_all") and msg["how"] not in ("replaced", "action", "timer"):
        info["close_all"] = False  # once: the other screens' closed reports don't close it again
        hub.send({"type": "close", "popup_id": pid}, [], [])
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_SHAPE,
        vol.Required("entity_id"): vol.All(str, vol.Length(max=128)),
        vol.Required("ratio"): vol.Coerce(float),
    }
)
@callback
def ws_shape(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A page learned a camera's shape: keep it for every device, and tell the open pages."""
    hub = _hub(hass)
    if hub.set_shape(msg["entity_id"], msg["ratio"]):
        hub.send({"type": "shapes", "shapes": {msg["entity_id"]: hub.shapes[msg["entity_id"]]}}, [], [])
    connection.send_result(msg["id"])


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_SNOOZE,
        vol.Required("key"): vol.All(str, vol.Length(min=1, max=200)),
        vol.Optional("minutes", default=30): vol.All(vol.Coerce(float), vol.Range(min=1, max=1440)),
        vol.Optional("popup_id", default=""): vol.All(str, vol.Length(max=64)),
        vol.Optional("device_id", default=""): vol.All(str, vol.Length(max=64)),
    }
)
@callback
def ws_snooze(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The popup's Snooze button: the same popup isn't shown again for a while (on every screen), and closes."""
    hub = _hub(hass)
    until = hub.snooze(msg["key"], msg["minutes"])
    user = connection.user
    hub.log(kind="snooze", popup_id=msg["popup_id"], key=msg["key"], minutes=msg["minutes"],
            user=user.name if user else None, device=hub.label(msg["device_id"]) or None)
    _fire_closed(hass, {
        "popup_id": msg["popup_id"], "how": "snooze", "snooze_key": msg["key"], "snoozed_minutes": msg["minutes"],
        "user": user.name if user else None, "user_id": user.id if user else None,
        "device": hub.label(msg["device_id"]) or None, "device_id": msg["device_id"] or None,
    })
    hub.send({"type": "close", "popup_id": msg["popup_id"], "snooze_key": msg["key"]}, [], [])
    connection.send_result(msg["id"], {"until": until})


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/sync",
        vol.Required("data"): vol.Schema({
            vol.Required("action"): vol.In(["snooze", "unsnooze", "dismiss", "undismiss_all", "persistent_dismiss", "shown"]),
            vol.Optional("key"): vol.All(str, vol.Length(max=500)),
            vol.Optional("expiry"): vol.Coerce(float),
            vol.Optional("lsc"): vol.All(str, vol.Length(max=64)),
            vol.Optional("deviceId"): vol.All(str, vol.Length(max=64)),
        }, extra=vol.REMOVE_EXTRA),
    }
)
@callback
def ws_sync(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A card snoozed or dismissed an alert: keep it, and tell every screen (any login)."""
    hub = _hub(hass)
    if hub.apply_sync(msg["data"]):
        hub.send({"type": "sync", "data": msg["data"]}, [], [])
    connection.send_result(msg["id"])


@callback
def _fire_closed(hass: HomeAssistant, data: dict[str, Any]) -> None:
    hass.bus.async_fire(EVENT_CLOSED, data)
    hass.bus.async_fire(OLD_EVENT_CLOSED, data)


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/notification_dismiss", vol.Required("entity_id"): vol.All(str, vol.Length(max=128))})
@callback
def ws_notification_dismiss(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A screen dismissed a (notify) notification an alert showed: gone for every screen."""
    hub = _hub(hass)
    if hub.matcher:
        hub.matcher.dismiss_notification(msg["entity_id"])
    connection.send_result(msg["id"])


@websocket_api.websocket_command({vol.Required("type"): f"{DOMAIN}/history_clear", vol.Optional("ids"): [str]})
@callback
def ws_history_clear(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A card's Clear history: its alerts' history (ids), or all of it, for every screen."""
    hub = _hub(hass)
    ids = set(msg.get("ids") or [])
    keep = [e for e in hub.history if ids and e.get("alert") and e.get("alert") not in ids]
    if keep != hub.history:
        hub.history[:] = keep
        hub._save(1)  # noqa: SLF001
        hub.send({"type": "history", "all": hub.history}, [], [])
    connection.send_result(msg["id"])


_BANNER_RATE: dict[str, list[float]] = {}


@websocket_api.websocket_command(
    {
        vol.Required("type"): f"{DOMAIN}/banner_log",
        vol.Optional("device_id", default=""): vol.All(str, vol.Length(max=64)),
        vol.Optional("alert", default=""): vol.All(str, vol.Length(max=80)),
        vol.Optional("entity", default=""): vol.All(str, vol.Length(max=160)),
        vol.Optional("message", default=""): vol.All(str, vol.Length(max=200)),
        vol.Optional("source", default=""): vol.All(str, vol.Length(max=40)),
        vol.Optional("why", default=""): vol.All(str, vol.Length(max=200)),
        vol.Optional("view", default=""): vol.All(str, vol.Length(max=160)),
    }
)
@callback
def ws_banner_log(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """A screen showed a banner: kept for the Activity tab and diagnostics (at most 30 a minute per screen)."""
    import time  # noqa: PLC0415

    hub = _hub(hass)
    now = time.time()
    key = msg["device_id"] or str(id(connection))
    recent = [t for t in _BANNER_RATE.get(key, []) if now - t < 60]
    if len(recent) < 30:
        recent.append(now)
        user = connection.user
        hub.banner_log.appendleft({"t": round(now, 1), "device": hub.label(msg["device_id"]) or msg["device_id"] or None,
                                   "user": user.name if user else None,
                                   **{k: msg[k] for k in ("alert", "entity", "message", "source", "why", "view") if msg[k]}})
    _BANNER_RATE[key] = recent
    if len(_BANNER_RATE) > 500:
        _BANNER_RATE.clear()
    connection.send_result(msg["id"])
