"""Easy Alert Popups: pushes popups and banners onto every open Home Assistant screen.

Every browser with Home Assistant open subscribes to ``easy_alert_popups/subscribe`` over its own websocket
(any login can, admin or not), telling the integration which device it is. ``easy_alert_popups.show`` and
``.close`` send a message to the subscriptions that match their ``users`` / ``devices`` targets; the browser (the
bundled Easy Alert Card's code, loaded on every page) shows it.
"""

from __future__ import annotations

import logging

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.typing import ConfigType

from .const import DOMAIN
from .hub import Hub

_LOGGER = logging.getLogger(__name__)

CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Register the channel and the actions (they answer "not set up" until the entry is added)."""
    from . import admin, services, websocket  # noqa: PLC0415

    hub = hass.data.setdefault(DOMAIN, Hub(hass))
    await hub.async_load()
    websocket.async_register(hass)
    admin.async_register(hass)
    services.async_register(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Serve the card and the page loader."""
    from .frontend_setup import async_register_frontend  # noqa: PLC0415

    from .frontend_setup import card_version  # noqa: PLC0415

    hub: Hub = hass.data[DOMAIN]
    hub.card_version = await hass.async_add_executor_job(card_version)
    hub.enabled = True
    await async_register_frontend(hass)
    from .panel import async_register_panel  # noqa: PLC0415

    await async_register_panel(hass)
    entry.async_on_unload(entry.add_update_listener(_async_options_updated))
    return True


async def _async_options_updated(hass: HomeAssistant, entry: ConfigEntry) -> None:
    """Device names are kept by the hub itself; nothing to reload."""


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Stop sending; the loader stays registered until HA restarts (it does nothing without the entry)."""
    hub: Hub | None = hass.data.get(DOMAIN)
    if hub:
        hub.enabled = False
    from .panel import async_remove_panel  # noqa: PLC0415

    async_remove_panel(hass)
    return True
