"""Constants for Easy Alert Popups."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "easy_alert_popups"
VERSION: Final = "2026.11.30.1"

# The bundled card and the small loader on every page
CARD_FILE: Final = "easy-alert-card.js"
LOADER_FILE: Final = "easy-alert-popups-loader.js"
URL_BASE: Final = f"/{DOMAIN}"
CARD_URL: Final = f"{URL_BASE}/{CARD_FILE}"
LOADER_URL: Final = f"{URL_BASE}/{LOADER_FILE}"

# Websocket commands
WS_SUBSCRIBE: Final = f"{DOMAIN}/subscribe"
WS_DEVICES: Final = f"{DOMAIN}/devices"

# Devices seen: kept for the device list (who can be targeted), not for delivery
STORE_KEY: Final = f"{DOMAIN}.devices"
STORE_VERSION: Final = 1
DEVICE_KEEP_DAYS: Final = 90
MAX_DEVICES: Final = 200
