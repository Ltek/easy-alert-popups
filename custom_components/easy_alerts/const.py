"""Constants for Easy Alerts & Popups."""

from __future__ import annotations

from typing import Final

DOMAIN: Final = "easy_alerts"
# The name before 2026.12.05 (Easy Alert Popups): its actions, page commands and storage still work / are imported
OLD_DOMAIN: Final = "easy_alert_popups"
OLD_STORE_KEY: Final = f"{OLD_DOMAIN}.devices"
ISSUE_OLD_ACTION: Final = "old_action_name"
ISSUE_MIGRATED: Final = "migrated_from_easy_alert_popups"
VERSION: Final = "2026.12.22.71"

# The bundled card and the small loader on every page
CARD_FILE: Final = "easy-alert-card.js"
LOADER_FILE: Final = "easy-alerts-loader.js"
PANEL_FILE: Final = "easy-alerts-panel.js"
PANEL_URL_PATH: Final = "easy-alerts"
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
SHOWN_MAX: Final = 500  # notifications already shown, kept for every screen
SHOWN_KEEP_DAYS: Final = 7
ACTIVITY_KEPT: Final = 300  # popup history kept (sends, closes, snoozes)
MAX_SHAPES: Final = 300

# More websocket commands (any login: a page reports back)
WS_CLOSED: Final = f"{DOMAIN}/closed"
WS_SHAPE: Final = f"{DOMAIN}/shape"
WS_SNOOZE: Final = f"{DOMAIN}/snooze"

# Fired when a popup is closed on a screen
EVENT_CLOSED: Final = f"{DOMAIN}_closed"
OLD_EVENT_CLOSED: Final = f"{OLD_DOMAIN}_closed"  # fired too, for automations written before the rename
# Fired when an alert starts or clears on an entity, or is acknowledged or snoozed (for automations and add-ons such
# as Easy Alerts TV). data: state (started, cleared, acknowledged, snoozed), alert, name, entity, key, and for started
# label, message, secondary, priority, style, look, popup, targets, notification.
EVENT_ALERT: Final = f"{DOMAIN}_alert"
# Add-ons (separate integrations such as Easy Alerts TV) put themselves here: hass.data[ADDONS][<id>] =
# {"tab": "tvs", "title": "TVs", "module": "<url of an ES module exporting createTab(ctx)>",
#  "status": callable(hass) -> [{"level": "problem"|"gap", "name", "text"}]}. The page shows each as a tab, and the
# Status tab lists their findings. Easy Alerts imports nothing from them.
ADDONS: Final = f"{DOMAIN}_addons"

# The separately installed Easy Alert Card, if any (HACS): its version is compared with the bundled one
WWW_DIR: Final = DOMAIN   # <config>/www/easy_alerts: a copy served at /local from HA's start
LOCAL_URL_BASE: Final = f"/local/{WWW_DIR}"
ISSUE_STALE_CARD: Final = "stale_card"
