"""Serve the bundled card and a small loader on every page.

The loader (under 2 KB) is an extra frontend module, so it runs on every Home Assistant page, dashboards or not.
It subscribes to the channel and loads the card's code when a popup arrives (or at once, if no dashboard has
loaded it). The card itself is added as a Dashboard resource, as cards normally load, unless one is already
there (the card installed on its own through HACS): then that one is used and ours isn't added, so the card never
loads twice.
"""

from __future__ import annotations

import logging
from pathlib import Path

from homeassistant.core import HomeAssistant

from .const import CARD_FILE, CARD_URL, DOMAIN, LOADER_FILE, LOADER_URL, URL_BASE, VERSION

_LOGGER = logging.getLogger(__name__)
_FRONTEND = Path(__file__).parent / "frontend"


def _bust(path: Path) -> str:
    try:
        return f"{VERSION}-{int(path.stat().st_mtime)}"
    except OSError:
        return VERSION


async def async_register_frontend(hass: HomeAssistant) -> None:
    data = hass.data.setdefault(f"{DOMAIN}_frontend", {})
    if not data.get("static"):
        try:
            from homeassistant.components.http import StaticPathConfig  # noqa: PLC0415

            await hass.http.async_register_static_paths([StaticPathConfig(URL_BASE, str(_FRONTEND), False)])
            data["static"] = True
        except Exception as err:  # noqa: BLE001 - no http (tests without it): the actions still work
            _LOGGER.warning("Easy Alert Popups: frontend files not served: %s", err)
            return
    card_bust = await hass.async_add_executor_job(_bust, _FRONTEND / CARD_FILE)
    loader_bust = await hass.async_add_executor_job(_bust, _FRONTEND / LOADER_FILE)
    card_url = f"{CARD_URL}?v={card_bust}"
    try:
        separate = await _ensure_resource(hass, card_url)
    except Exception as err:  # noqa: BLE001
        _LOGGER.debug("Easy Alert Popups: card resource not added: %s", err)
        separate = None
    # The loader gets the card's URL to load when no dashboard did (pages outside dashboards)
    from urllib.parse import quote  # noqa: PLC0415

    loader_url = f"{LOADER_URL}?v={loader_bust}&card={'' if separate else quote(card_url, safe='/')}"
    try:
        from homeassistant.components import frontend  # noqa: PLC0415

        if data.get("loader") and data["loader"] != loader_url:
            frontend.remove_extra_js_url(hass, data["loader"])
        if data.get("loader") != loader_url:
            frontend.add_extra_js_url(hass, loader_url)
            data["loader"] = loader_url
    except Exception as err:  # noqa: BLE001 - no frontend (tests, safe mode)
        _LOGGER.warning("Easy Alert Popups: page loader not added: %s", err)


async def _ensure_resource(hass: HomeAssistant, card_url: str) -> bool | None:
    """Add or update our card resource. True when the card is already a resource from elsewhere (its own HACS
    install, or /local): then ours is removed. None when resources can't be edited (YAML mode)."""
    try:
        from homeassistant.components.lovelace.const import LOVELACE_DATA  # noqa: PLC0415
        from homeassistant.components.lovelace.resources import ResourceStorageCollection  # noqa: PLC0415
    except ImportError:
        return None
    res = getattr(hass.data.get(LOVELACE_DATA), "resources", None)
    if not isinstance(res, ResourceStorageCollection):
        return None
    if not res.loaded:
        await res.async_load()
        res.loaded = True
    items = list(res.async_items())
    path = lambda i: str(i.get("url", "")).split("?", 1)[0]  # noqa: E731
    ours = [i for i in items if path(i) == CARD_URL]
    other = [i for i in items if path(i) != CARD_URL and path(i).rsplit("/", 1)[-1] == CARD_FILE]
    if other:
        for i in ours:
            await res.async_delete_item(i["id"])
        _LOGGER.info("Easy Alert Popups: using the separately installed Easy Alert Card (%s)", path(other[0]))
        return True
    if not ours:
        await res.async_create_item({"res_type": "module", "url": card_url})
    else:
        first, *extra = ours
        if first.get("url") != card_url:
            await res.async_update_item(first["id"], {"res_type": "module", "url": card_url})
        for i in extra:
            await res.async_delete_item(i["id"])
    return False
