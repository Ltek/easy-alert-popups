"""Settings → Devices & services → Easy Alerts & Popups → Download diagnostics."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant

from .const import DOMAIN


async def async_get_config_entry_diagnostics(hass: HomeAssistant, entry: ConfigEntry) -> dict[str, Any]:
    hub = hass.data.get(DOMAIN)
    return hub.diagnostics() if hub else {"error": "Easy Alerts & Popups isn't running"}
