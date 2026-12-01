"""The admin page (a panel): popups, devices, activity, settings. Shown in the sidebar unless switched off; always
behind the integration's Configure (config_panel_domain) and at /easy-alert-popups. Admins only."""

from __future__ import annotations

import logging

from homeassistant.core import HomeAssistant

from .const import DOMAIN, PANEL_FILE, PANEL_URL_PATH, URL_BASE, VERSION

_LOGGER = logging.getLogger(__name__)


async def async_register_panel(hass: HomeAssistant) -> None:
    """Register (or register again, after the sidebar setting changed) the admin page."""
    try:
        from homeassistant.components import frontend, panel_custom  # noqa: PLC0415
    except ImportError:
        return
    hub = hass.data[DOMAIN]
    try:
        bust = int((__import__("pathlib").Path(__file__).parent / "frontend" / PANEL_FILE).stat().st_mtime)
    except OSError:
        bust = 0
    try:
        if PANEL_URL_PATH in hass.data.get(frontend.DATA_PANELS, {}):
            frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
        await panel_custom.async_register_panel(
            hass,
            frontend_url_path=PANEL_URL_PATH,
            webcomponent_name="easy-alert-popups-panel",
            sidebar_title="Easy Alert Popups" if hub.sidebar else None,
            sidebar_icon="mdi:message-alert-outline" if hub.sidebar else None,
            module_url=f"{URL_BASE}/{PANEL_FILE}?v={VERSION}&m={bust}",
            require_admin=True,
            config_panel_domain=DOMAIN,
        )
    except Exception as err:  # noqa: BLE001 - no frontend (tests, safe mode): the actions still work
        _LOGGER.warning("Easy Alert Popups: admin page not registered: %s", err)


def async_remove_panel(hass: HomeAssistant) -> None:
    try:
        from homeassistant.components import frontend  # noqa: PLC0415

        frontend.async_remove_panel(hass, PANEL_URL_PATH, warn_if_unknown=False)
    except Exception:  # noqa: BLE001
        pass
