"""Add Easy Alerts & Popups (one entry, no settings). Configure: name devices, and define popups."""

from __future__ import annotations

import re
import time
from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, ConfigFlowResult, OptionsFlow
from homeassistant.core import callback
from homeassistant.helpers import selector

from .const import DOMAIN

_MAX_LISTED = 40
_NEW = "__new__"
_NAME_RE = re.compile(r"^[a-z0-9][a-z0-9_\-]{0,40}$")


class EasyAlertPopupsConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        if user_input is not None:
            return self.async_create_entry(title="Easy Alerts & Popups", data={})
        return self.async_show_form(step_id="user")

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> OptionsFlow:
        return EasyAlertPopupsOptionsFlow()


def _field(d: dict[str, Any]) -> str:
    """A device's field label: what the browser calls itself, its login, when it was last seen, a short id."""
    seen = time.strftime("%b %d %H:%M", time.localtime(d.get("last_seen", 0)))
    state = "open now" if d.get("open") else f"last seen {seen}"
    return f"{d.get('name') or 'Unknown device'} · {d.get('user') or '?'} · {state} · {d['id'][:6]}"


def _text(multiline: bool = False) -> selector.TextSelector:
    return selector.TextSelector(selector.TextSelectorConfig(multiline=multiline))


def _list() -> selector.TextSelector:
    return selector.TextSelector(selector.TextSelectorConfig(multiple=True))


def _num(lo: float, hi: float, unit: str | None = None) -> selector.NumberSelector:
    return selector.NumberSelector(selector.NumberSelectorConfig(min=lo, max=hi, step=1, unit_of_measurement=unit,
                                                                 mode=selector.NumberSelectorMode.BOX))


class EasyAlertPopupsOptionsFlow(OptionsFlow):
    """Configure: Devices (names for devices:) and Popups (popups defined once, sent with popup: <name>)."""

    def __init__(self) -> None:
        self._editing: str | None = None

    @property
    def _hub(self):
        return self.hass.data[DOMAIN]

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        return self.async_show_menu(step_id="init", menu_options=["devices", "popups"])

    # ── Devices ───────────────────────────────────────────────────────────────
    async def async_step_devices(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        hub = self._hub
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
        return self.async_show_form(step_id="devices", data_schema=vol.Schema(schema),
                                    description_placeholders={"count": str(len(devices))})

    # ── Popups ────────────────────────────────────────────────────────────────
    async def async_step_popups(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        hub = self._hub
        if user_input is not None:
            self._editing = None if user_input["popup"] == _NEW else user_input["popup"]
            return await self.async_step_popup()
        options = [selector.SelectOptionDict(value=_NEW, label="➕ New popup")]
        for name, p in sorted(hub.named.items()):
            what = p.get("view") or ("cards" if p.get("card") else "banner")
            options.append(selector.SelectOptionDict(value=name, label=f"{name} · {what}"))
        return self.async_show_form(
            step_id="popups",
            data_schema=vol.Schema({vol.Required("popup", default=_NEW): selector.SelectSelector(
                selector.SelectSelectorConfig(options=options, mode=selector.SelectSelectorMode.LIST))}),
            description_placeholders={"count": str(len(hub.named))},
        )

    async def async_step_popup(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        hub = self._hub
        cur = dict(hub.named.get(self._editing or "", {}))
        errors: dict[str, str] = {}
        if user_input is not None:
            name = str(user_input.get("name") or "").strip().lower()
            if user_input.get("delete") and self._editing:
                hub.set_named(self._editing, None)
                return self.async_create_entry(title="", data={})
            if not _NAME_RE.match(name):
                errors["name"] = "bad_name"
            elif name != self._editing and name in hub.named:
                errors["name"] = "name_taken"
            elif not (user_input.get("view") or user_input.get("card") or user_input.get("message")):
                errors["base"] = "nothing_to_show"
            elif user_input.get("card") and not isinstance(user_input["card"], dict) or (
                    isinstance(user_input.get("card"), dict) and user_input["card"] and not user_input["card"].get("type")):
                errors["card"] = "card_type"
            if not errors:
                conf = {k: user_input.get(k) for k in _POPUP_FIELDS}
                for k in ("duration", "snooze"):
                    if conf.get(k) is not None:
                        conf[k] = float(conf[k])
                if self._editing and self._editing != name:
                    hub.set_named(self._editing, None)
                hub.set_named(name, conf)
                if user_input.get("test"):
                    await self.hass.services.async_call(DOMAIN, "show", {"popup": name}, blocking=False)
                return self.async_create_entry(title="", data={})
            cur = {**cur, **user_input}
        sv = lambda k: {"suggested_value": cur.get(k)}  # noqa: E731
        schema = {
            vol.Required("name", default=self._editing or cur.get("name") or ""): _text(),
            vol.Optional("view", description=sv("view")): _text(),
            vol.Optional("card", description=sv("card")): selector.ObjectSelector(),
            vol.Optional("title", description=sv("title")): _text(),
            vol.Optional("message", description=sv("message")): _text(),
            vol.Optional("priority", description=sv("priority")): selector.SelectSelector(selector.SelectSelectorConfig(
                options=["critical", "warning", "info", "low"], translation_key="priority")),
            vol.Optional("duration", description=sv("duration")): _num(0, 3600, "s"),
            vol.Optional("snooze", description=sv("snooze")): _num(0, 1440, "min"),
            vol.Optional("close_all", default=bool(cur.get("close_all"))): bool,
            vol.Optional("users", description=sv("users")): _list(),
            vol.Optional("devices", description=sv("devices")): _list(),
            vol.Optional("phones", description=sv("phones")): _list(),
            vol.Optional("phone_image", description=sv("phone_image")): selector.EntitySelector(
                selector.EntitySelectorConfig(domain="camera")),
            vol.Optional("width", description=sv("width")): _text(),
            vol.Optional("height", description=sv("height")): _text(),
            vol.Optional("test", default=False): bool,
        }
        if self._editing:
            schema[vol.Optional("delete", default=False)] = bool
        return self.async_show_form(step_id="popup", data_schema=vol.Schema(schema), errors=errors,
                                    description_placeholders={"name": self._editing or "a new popup"})


_POPUP_FIELDS = ("view", "card", "title", "message", "priority", "duration", "snooze", "close_all", "users",
                 "devices", "phones", "phone_image", "width", "height")
