"""Add Easy Alert Popups (one entry, no settings); name devices under Configure."""

from __future__ import annotations

import time
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback

from .const import DOMAIN

_MAX_LISTED = 40


class EasyAlertPopupsConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            return self.async_create_entry(title="Easy Alert Popups", data={})
        return self.async_show_form(step_id="user")

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return DevicesOptionsFlow()


def _field(d: dict[str, Any]) -> str:
    """The field's label: what the browser calls itself, its login, when it was last seen, a short id."""
    seen = time.strftime("%b %d %H:%M", time.localtime(d.get("last_seen", 0)))
    state = "open now" if d.get("open") else f"last seen {seen}"
    return f"{d.get('name') or 'Unknown device'} · {d.get('user') or '?'} · {state} · {d['id'][:6]}"


class DevicesOptionsFlow(OptionsFlow):
    """One text field per device seen: its name for the devices: target (empty = the name it gives itself)."""

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        hub = self.hass.data[DOMAIN]
        devices = hub.device_list()[:_MAX_LISTED]
        keys = {_field(d): d for d in devices}
        if user_input is not None:
            for k, d in keys.items():
                if k in user_input or d.get("label"):
                    hub.set_label(d["id"], str(user_input.get(k, "") or ""))
            if user_input.get("forget_old"):
                cutoff = time.time() - 30 * 86400
                for d in hub.device_list():
                    if not d.get("open") and d.get("last_seen", 0) < cutoff:
                        hub.forget(d["id"])
            return self.async_create_entry(title="", data={})
        schema: dict[Any, Any] = {}
        for k, d in keys.items():
            schema[vol.Optional(k, description={"suggested_value": d.get("label") or ""})] = str
        schema[vol.Optional("forget_old", default=False)] = bool
        return self.async_show_form(
            step_id="init", data_schema=vol.Schema(schema),
            description_placeholders={"count": str(len(devices))},
        )
