"""The channel every open page subscribes to (any login, admin or not)."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.components import websocket_api
from homeassistant.core import HomeAssistant, callback

from .const import DOMAIN, VERSION, WS_DEVICES, WS_SUBSCRIBE
from .hub import Hub, Screen


@callback
def async_register(hass: HomeAssistant) -> None:
    websocket_api.async_register_command(hass, ws_subscribe)
    websocket_api.async_register_command(hass, ws_devices)


@websocket_api.websocket_command(
    {
        vol.Required("type"): WS_SUBSCRIBE,
        vol.Optional("device_id", default=""): vol.All(str, vol.Length(max=64)),
        vol.Optional("device_name", default=""): vol.All(str, vol.Length(max=64)),
    }
)
@callback
def ws_subscribe(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """Start receiving popups for this page. The first message says whether the integration is on."""
    hub: Hub = hass.data[DOMAIN]
    user = connection.user
    msg_id = msg["id"]

    @callback
    def send(message: dict[str, Any]) -> None:
        connection.send_message(websocket_api.event_message(msg_id, message))

    remove = hub.add(Screen(user_id=user.id if user else "", user_name=user.name if user else "",
                            device_id=msg["device_id"], device_name=msg["device_name"], send=send))
    connection.subscriptions[msg_id] = remove
    connection.send_result(msg_id)
    send({"type": "hello", "enabled": hub.enabled, "version": VERSION})


@websocket_api.websocket_command({vol.Required("type"): WS_DEVICES})
@websocket_api.require_admin
@callback
def ws_devices(hass: HomeAssistant, connection: websocket_api.ActiveConnection, msg: dict[str, Any]) -> None:
    """The devices seen (for choosing a target): admins only, as it lists every login's devices."""
    hub: Hub = hass.data[DOMAIN]
    connection.send_result(msg["id"], {"devices": hub.device_list()})
