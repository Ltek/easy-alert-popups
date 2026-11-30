"""The actions: easy_alert_popups.show and easy_alert_popups.close."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN
from .hub import Hub


def _str_list(value: Any) -> list[str]:
    if value is None or value == "":
        return []
    if isinstance(value, str):
        return [p.strip() for p in value.split(",") if p.strip()]
    return [str(v).strip() for v in cv.ensure_list(value) if str(v).strip()]


_TARGETS = {
    vol.Optional("users"): _str_list,
    vol.Optional("devices"): _str_list,
}
_SIZE = vol.Any(vol.Coerce(float), cv.string)

SHOW_SCHEMA = vol.Schema(
    {
        vol.Optional("view"): cv.string,
        vol.Optional("card"): dict,
        vol.Optional("title"): cv.string,
        vol.Optional("message"): cv.string,
        vol.Optional("theme"): cv.string,
        vol.Optional("icon"): cv.string,
        vol.Optional("badge"): vol.Any(cv.string, bool),
        vol.Optional("duration"): vol.All(vol.Coerce(float), vol.Range(min=0, max=86400)),
        vol.Optional("position"): vol.In(["top", "center", "bottom"]),
        vol.Optional("width"): _SIZE,
        vol.Optional("height"): _SIZE,
        vol.Optional("dismissible"): cv.boolean,
        vol.Optional("wake"): cv.boolean,
        **_TARGETS,
    }
)
CLOSE_SCHEMA = vol.Schema(_TARGETS)

_SHOW_FIELDS = ("view", "card", "title", "message", "theme", "icon", "badge", "duration", "position", "width",
                "height", "dismissible", "wake")


def _hub(hass: HomeAssistant) -> Hub:
    hub: Hub | None = hass.data.get(DOMAIN)
    if not hub or not hub.enabled:
        raise ServiceValidationError("Easy Alert Popups isn't set up: add it in Settings → Devices & services.")
    return hub


@callback
def async_register(hass: HomeAssistant) -> None:
    async def show(call: ServiceCall) -> ServiceResponse:
        d = call.data
        if not (d.get("view") or d.get("card") or d.get("message")):
            raise ServiceValidationError("Give a view, a card or a message to show.")
        if d.get("card") is not None and not d["card"].get("type"):
            raise ServiceValidationError("The card needs a type, e.g. type: picture-entity.")
        message = {"type": "show", **{k: d[k] for k in _SHOW_FIELDS if k in d}}
        sent = _hub(hass).send(message, d.get("users", []), d.get("devices", []))
        return {"screens": sent}

    async def close(call: ServiceCall) -> ServiceResponse:
        sent = _hub(hass).send({"type": "close"}, call.data.get("users", []), call.data.get("devices", []))
        return {"screens": sent}

    hass.services.async_register(DOMAIN, "show", show, schema=SHOW_SCHEMA, supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(DOMAIN, "close", close, schema=CLOSE_SCHEMA, supports_response=SupportsResponse.OPTIONAL)
