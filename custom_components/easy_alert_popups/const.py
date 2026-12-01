"""Constants for Easy Alert Popups."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "easy_alert_popups"
VERSION: Final = "2026.12.01.8"

# The bundled card and the small loader on every page
CARD_FILE: Final = "easy-alert-card.js"
LOADER_FILE: Final = "easy-alert-popups-loader.js"
PANEL_FILE: Final = "easy-alert-popups-panel.js"
PANEL_URL_PATH: Final = "easy-alert-popups"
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
MAX_SHAPES: Final = 300

# More websocket commands (any login: a page reports back)
WS_CLOSED: Final = f"{DOMAIN}/closed"
WS_SHAPE: Final = f"{DOMAIN}/shape"
WS_SNOOZE: Final = f"{DOMAIN}/snooze"

# Fired when a popup is closed on a screen
EVENT_CLOSED: Final = f"{DOMAIN}_closed"

# The separately installed Easy Alert Card, if any (HACS): its version is compared with the bundled one
WWW_DIR: Final = DOMAIN   # <config>/www/easy_alert_popups: a copy served at /local from HA's start
LOCAL_URL_BASE: Final = f"/local/{WWW_DIR}"
ISSUE_STALE_CARD: Final = "stale_card"
