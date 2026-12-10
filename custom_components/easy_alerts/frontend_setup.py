"""Serve the bundled card (and its editor) and a small loader on every page, the way Plex Center does.

- The card and its editor are served by a view with ``Cache-Control: no-cache`` and an ETag, so every device asks
  for a newer copy on each load (a quick 304 when nothing changed).
- A copy goes to ``<config>/www/easy_alerts/`` so ``/local`` serves it from Home Assistant's start, before
  integrations load (a dashboard opened while HA starts still gets the card).
- The card is a Dashboard resource whose URL carries the build, so an update changes the URL and devices load it.
  After a HACS update without a restart, the next page that connects notices the new files and refreshes all this.
- A separately installed Easy Alert Card (HACS) is used when it's the same or newer. When it's older, ours is used
  instead and a Repairs notice says to update or remove it: the newer copy always wins.
- The loader (an extra module, under 1 KB) runs on every page, dashboards or not, and loads the card's code where no
  dashboard did.
"""

from __future__ import annotations

import asyncio
import hashlib
import logging
from pathlib import Path
import re
import shutil
from urllib.parse import quote

from aiohttp import web

from homeassistant.components.http import HomeAssistantView
from homeassistant.core import HomeAssistant
from homeassistant.helpers import issue_registry as ir

from .const import (
    OLD_DOMAIN,
    PANEL_FILE,
    CARD_FILE,
    CARD_URL,
    DOMAIN,
    ISSUE_STALE_CARD,
    LOADER_FILE,
    LOADER_URL,
    LOCAL_URL_BASE,
    URL_BASE,
    VERSION,
    WWW_DIR,
)

_LOGGER = logging.getLogger(__name__)
FRONTEND = Path(__file__).parent / "frontend"
EDITOR_FILE = "easy-alert-card-editor.js"
BODY_FILE = "easy-alert-card-body.js"  # the alert-list card, loaded by the card file only where it's used
DESIGNS_FILE = "easy-alert-designs.js"  # the animated banner designs, loaded the first time one is shown
SERVED = (CARD_FILE, BODY_FILE, DESIGNS_FILE, EDITOR_FILE, LOADER_FILE, PANEL_FILE)
_VERSION_RE = re.compile(rb"^// Version: v([0-9.]+)", re.M)
_CACHE: dict[str, tuple[float, bytes, str, str]] = {}


def file_info(path: Path) -> tuple[bytes, str, str]:
    """A file's bytes, ETag and version (its ``// Version:`` line), re-read when it changes."""
    mtime = path.stat().st_mtime
    hit = _CACHE.get(str(path))
    if hit and hit[0] == mtime:
        return hit[1], hit[2], hit[3]
    body = path.read_bytes()
    m = _VERSION_RE.search(body[:600])
    etag = '"' + hashlib.sha1(body).hexdigest()[:16] + '"'  # noqa: S324 - a cache tag, not security
    version = m.group(1).decode() if m else ""
    _CACHE[str(path)] = (mtime, body, etag, version)
    return body, etag, version


def card_version() -> str:
    try:
        return file_info(FRONTEND / CARD_FILE)[2]
    except OSError:
        return ""


def _vtuple(v: str) -> tuple[int, ...]:
    try:
        return tuple(int(x) for x in v.split("."))
    except ValueError:
        return ()


class FileView(HomeAssistantView):
    """GET one of the bundled files (no login needed, like any Dashboard resource)."""

    requires_auth = False

    def __init__(self, name: str) -> None:
        self.url = f"{URL_BASE}/{name}"
        self.name = f"{DOMAIN}:{name}"
        self._path = FRONTEND / name

    async def get(self, request: web.Request) -> web.Response:
        hass = request.app["hass"]
        try:
            body, etag, _ = await hass.async_add_executor_job(file_info, self._path)
        except OSError:
            return web.Response(status=404)
        headers = {"Cache-Control": "no-cache", "ETag": etag}
        if request.headers.get("If-None-Match") == etag:
            return web.Response(status=304, headers=headers)
        return web.Response(body=body, content_type="application/javascript", charset="utf-8", headers=headers)


def _serves_local(hass: HomeAssistant) -> bool:
    try:
        for res in hass.http.app.router.resources():
            if str(getattr(res, "canonical", "")).rstrip("/") == "/local":
                return True
    except Exception:  # noqa: BLE001 - unknown: use our own URL, which always works
        return False
    return False


def copy_to_www(www: str) -> bool:
    """Copy the card and editor to <config>/www/easy_alerts/ (only what changed). True when /local serves them
    now: HA serves www only if the folder was there when it started."""
    import os  # noqa: PLC0415

    served = os.path.isdir(www)
    dst_dir = os.path.join(www, WWW_DIR)
    os.makedirs(dst_dir, exist_ok=True)
    for name in (CARD_FILE, BODY_FILE, DESIGNS_FILE, EDITOR_FILE):
        src = FRONTEND / name
        dst = os.path.join(dst_dir, name)
        if not src.is_file():
            continue
        if not os.path.isfile(dst) or Path(dst).read_bytes() != src.read_bytes():
            tmp = dst + ".tmp"
            shutil.copyfile(src, tmp)
            os.replace(tmp, dst)
    return served


async def async_register_frontend(hass: HomeAssistant) -> None:
    data = hass.data.setdefault(f"{DOMAIN}_frontend", {})
    if not data.get("views"):
        try:
            for name in SERVED:
                hass.http.register_view(FileView(name))
            data["views"] = True
        except Exception as err:  # noqa: BLE001 - no http (tests): the actions still work
            _LOGGER.warning("Easy Alerts & Popups: frontend files not served: %s", err)
            return
    try:
        bust = int((FRONTEND / CARD_FILE).stat().st_mtime)
    except OSError:
        bust = 0
    data["bust"] = bust
    try:
        await hass.async_add_executor_job(copy_to_www, hass.config.path("www"))
    except Exception as err:  # noqa: BLE001 - our own URL still works
        _LOGGER.debug("Easy Alerts & Popups: card not copied to www: %s", err)
    # Only use /local when Home Assistant really serves it now (it registers /local only if www existed when it
    # started): a /local URL that 404s means no card on any device.
    local = _serves_local(hass)
    ours = await hass.async_add_executor_job(card_version)
    base = f"{LOCAL_URL_BASE}/{CARD_FILE}" if local else CARD_URL
    card_url = f"{base}?v={ours or VERSION}&m={bust}"
    try:
        separate = await _ensure_resource(hass, card_url, ours)
    except Exception as err:  # noqa: BLE001
        _LOGGER.debug("Easy Alerts & Popups: card resource not set: %s", err)
        separate = None
    data["card_url"] = None if separate else card_url
    loader_url = f"{LOADER_URL}?v={VERSION}&m={bust}&card={'' if separate else quote(card_url, safe='/')}"
    try:
        from homeassistant.components import frontend  # noqa: PLC0415

        if data.get("loader") and data["loader"] != loader_url:
            frontend.remove_extra_js_url(hass, data["loader"])
        if data.get("loader") != loader_url:
            frontend.add_extra_js_url(hass, loader_url)
            data["loader"] = loader_url
    except Exception as err:  # noqa: BLE001 - no frontend (tests, safe mode)
        _LOGGER.warning("Easy Alerts & Popups: page loader not added: %s", err)


async def async_refresh_frontend(hass: HomeAssistant) -> None:
    """After a HACS update without a restart (new files in place): refresh the copy, the resource and the loader."""
    data = hass.data.get(f"{DOMAIN}_frontend")
    if not data or "bust" not in data:
        return
    try:
        mtime = int((await hass.async_add_executor_job((FRONTEND / CARD_FILE).stat)).st_mtime)
    except OSError:
        return
    if mtime == data["bust"]:
        return
    lock = data.setdefault("lock", asyncio.Lock())
    async with lock:
        if mtime != data.get("bust"):
            _LOGGER.info("Easy Alerts & Popups: the bundled card changed; updating its copy and resource")
            await async_register_frontend(hass)


def _separate_version(hass: HomeAssistant, url_path: str) -> str:
    """The version of a separately installed card, read from its file (/hacsfiles → www/community, /local → www)."""
    rel = None
    if url_path.startswith("/hacsfiles/"):
        rel = Path("www/community") / url_path[len("/hacsfiles/"):]
    elif url_path.startswith("/local/"):
        rel = Path("www") / url_path[len("/local/"):]
    if rel is None:
        return ""
    try:
        return file_info(Path(hass.config.path(str(rel))))[2]
    except OSError:
        return ""


async def _ensure_resource(hass: HomeAssistant, card_url: str, ours: str) -> bool | None:
    """Make the right copy the Dashboard resource. True when a separate card is used (same or newer than ours);
    False when ours is; None when resources can't be edited (YAML mode)."""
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
    path = lambda i: str(i.get("url", "")).split("?", 1)[0]  # noqa: E731
    mine = (CARD_URL, f"{LOCAL_URL_BASE}/{CARD_FILE}",
            f"/{OLD_DOMAIN}/{CARD_FILE}", f"/local/{OLD_DOMAIN}/{CARD_FILE}")  # and the ones from before the rename
    items = list(res.async_items())
    ours_items = [i for i in items if path(i) in mine]
    other = [i for i in items if path(i) not in mine and path(i).rsplit("/", 1)[-1] == CARD_FILE]
    if other:
        sep_v = await hass.async_add_executor_job(_separate_version, hass, path(other[0]))
        if not ours or (sep_v and _vtuple(sep_v) >= _vtuple(ours)):
            for i in ours_items:
                await res.async_delete_item(i["id"])
            ir.async_delete_issue(hass, DOMAIN, ISSUE_STALE_CARD)
            _LOGGER.info("Easy Alerts & Popups: using the separately installed Easy Alert Card %s (%s)", sep_v, path(other[0]))
            return True
        # Older (or unreadable): ours wins. Its resource is taken out, so the card never loads twice.
        for i in other:
            await res.async_delete_item(i["id"])
        ir.async_create_issue(
            hass, DOMAIN, ISSUE_STALE_CARD, is_fixable=False, severity=ir.IssueSeverity.WARNING,
            translation_key=ISSUE_STALE_CARD,
            translation_placeholders={"theirs": sep_v or "unknown", "ours": ours, "path": path(other[0])},
        )
        _LOGGER.warning("Easy Alerts & Popups: the separate Easy Alert Card (%s) is older than the bundled %s; using "
                        "the bundled one", sep_v or "unknown version", ours)
    else:
        ir.async_delete_issue(hass, DOMAIN, ISSUE_STALE_CARD)
    if not ours_items:
        await res.async_create_item({"res_type": "module", "url": card_url})
    else:
        first, *extra = ours_items
        if first.get("url") != card_url or first.get("type") != "module":
            await res.async_update_item(first["id"], {"res_type": "module", "url": card_url})
        for i in extra:
            await res.async_delete_item(i["id"])
    return False
