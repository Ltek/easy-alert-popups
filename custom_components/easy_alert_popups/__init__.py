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
    from . import services, websocket  # noqa: PLC0415

    hub = hass.data.setdefault(DOMAIN, Hub(hass))
    await hub.async_load()
    websocket.async_register(hass)
    services.async_register(hass)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Serve the card and the page loader."""
    from .frontend_setup import async_register_frontend  # noqa: PLC0415

    hass.data[DOMAIN].enabled = True
    await async_register_frontend(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Stop sending; the loader stays registered until HA restarts (it does nothing without the entry)."""
    hub: Hub | None = hass.data.get(DOMAIN)
    if hub:
        hub.enabled = False
    return True
