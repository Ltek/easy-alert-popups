"""Import Easy Alert Cards from the dashboards into the alerts library and targets.

Scan (a dry run, changes nothing) lists every ``custom:easy-alert-card`` with its own alerts on the dashboards kept
by Home Assistant (YAML dashboards are listed but can't be changed), with a suggested name; cards with the same
settings get the same name, so they share one target. Apply backs up every dashboard it changes to
``<config>/easy_alerts_backups/<time>/``, puts each card's alerts into the library (a group with that name) and makes
a target with that name whose card ID is the name, and replaces each card's settings with ``target: <name>``,
keeping where it sits on the dashboard. Restore puts a backup's dashboards back.
"""

from __future__ import annotations

import copy
import hashlib
import json
import logging
import os
import re
import time
from typing import Any

from homeassistant.core import HomeAssistant

_LOGGER = logging.getLogger(__name__)
CARD_TYPE = "custom:easy-alert-card"
# Where the card sits on its dashboard: stays on the card, not in the profile
LAYOUT_KEYS = ("type", "view_layout", "grid_options", "layout_options", "visibility")
BACKUP_DIR = "easy_alerts_backups"


def _dashboards(hass: HomeAssistant) -> dict[str | None, Any]:
    from homeassistant.components.lovelace.const import LOVELACE_DATA  # noqa: PLC0415

    ll = hass.data.get(LOVELACE_DATA)
    return dict(ll.dashboards) if ll else {}


def _sig(cfg: dict[str, Any]) -> str:
    body = {k: v for k, v in cfg.items() if k not in LAYOUT_KEYS}
    return hashlib.sha1(json.dumps(body, sort_keys=True, default=str).encode()).hexdigest()[:16]  # noqa: S324


def _walk(node: Any, path: list[Any], out: list[tuple[list[Any], dict[str, Any]]]) -> None:
    """Every Easy Alert Card in a dashboard config (also inside stacks, grids and conditional cards)."""
    if isinstance(node, list):
        for i, n in enumerate(node):
            _walk(n, [*path, i], out)
        return
    if not isinstance(node, dict):
        return
    if node.get("type") == CARD_TYPE:
        out.append((path, node))
        return
    for k in ("views", "sections", "cards", "card", "badges"):
        if k in node:
            _walk(node[k], [*path, k], out)


def _at(conf: Any, path: list[Any]) -> Any:
    for p in path:
        conf = conf[p]
    return conf


def _where(conf: dict[str, Any], path: list[Any]) -> str:
    """The card's place in words: View “Home” › section 2 › card 3."""
    parts, node = [], conf
    for i, p in enumerate(path):
        node = node[p]
        if isinstance(p, int):
            kind = path[i - 1] if i else ""
            if kind == "views":
                parts.append(f"view “{node.get('title') or node.get('path') or p + 1}”")
            elif kind == "sections":
                head = next((c.get("heading") for c in node.get("cards") or [] if c.get("type") == "heading"), None)
                parts.append(f"section “{head}”" if head else f"section {p + 1}")
            else:
                parts.append(f"card {p + 1}")
    return " › ".join(parts)


def _slug(v: str) -> str:
    return re.sub(r"[^a-z0-9_\-]+", "-", str(v or "").lower()).strip("-_")[:30] or "cards"


async def async_scan(hass: HomeAssistant, taken: set[str]) -> dict[str, Any]:
    """The dry run: what an import would do. Changes nothing."""
    found: list[dict[str, Any]] = []
    names: dict[str, str] = {}  # settings → suggested name
    used = set(taken)
    for url, dash in _dashboards(hass).items():
        key = url or "lovelace"
        title = getattr(dash, "config", None) or {}
        title = title.get("title") if isinstance(title, dict) else None
        mode = getattr(dash, "mode", "storage")
        try:
            conf = await dash.async_load(False)
        except Exception as err:  # noqa: BLE001 - an empty or broken dashboard: nothing to import
            _LOGGER.debug("Easy Alerts & Popups: dashboard %s not read: %s", key, err)
            continue
        cards: list[tuple[list[Any], dict[str, Any]]] = []
        _walk(conf, [], cards)
        for path, card in cards:
            if card.get("profile") or card.get("target") or not card.get("alerts"):
                continue
            sig = _sig(card)
            if sig not in names:
                view = path[1] if len(path) > 1 and path[0] == "views" else 0
                v = (conf.get("views") or [{}])[view] if isinstance(view, int) else {}
                dname = "home" if key == "lovelace" else re.sub(r"^dashboard-", "", key)
                base = _slug(f"{dname}-{v.get('path') or view}")
                n, i = base, 2
                while n in used:
                    n, i = f"{base}-{i}", i + 1
                used.add(n)
                names[sig] = n
            found.append({
                "dashboard": key, "dashboard_title": title or key, "path": path, "where": _where(conf, path),
                "sig": sig, "name": names[sig], "can_change": mode == "storage",
                "alerts": len(card.get("alerts") or []), "rule_sets": len(card.get("rule_sets") or []),
                "overlay": ("popups" if card.get("overlay_content") == "card" else "banners") if card.get("overlay_mode") else "",
                "config": card,
            })
    return {"cards": found, "same": sum(1 for _ in found) - len({c["sig"] for c in found})}


async def async_apply(hass: HomeAssistant, items: list[dict[str, Any]], hub: Any) -> dict[str, Any]:
    """Import the chosen cards: backup, alerts and targets, then each card becomes target: <name>."""
    from .admin import _NAME_RE  # noqa: PLC0415

    dashes = _dashboards(hass)
    by_dash: dict[str, list[dict[str, Any]]] = {}
    for it in items:
        if not _NAME_RE.match(str(it.get("name") or "")):
            raise ValueError(f"“{it.get('name')}” isn't a usable name: lower case letters, numbers, _ or -.")
        by_dash.setdefault(it["dashboard"], []).append(it)
    # Load and check everything first: nothing is changed unless every card is still as it was scanned
    loaded: dict[str, tuple[Any, dict[str, Any]]] = {}
    profiles: dict[str, dict[str, Any]] = {}
    for key, its in by_dash.items():
        dash = dashes.get(None if key == "lovelace" else key)
        if dash is None or getattr(dash, "mode", "storage") != "storage":
            raise ValueError(f"Dashboard “{key}” can't be changed here (YAML, or gone).")
        conf = await dash.async_load(False)
        for it in its:
            try:
                card = _at(conf, it["path"])
            except (KeyError, IndexError, TypeError):
                card = None
            if not isinstance(card, dict) or card.get("type") != CARD_TYPE or card.get("profile") or card.get("target") or _sig(card) != it["sig"]:
                raise ValueError(f"A card on “{key}” changed since the scan ({it.get('where')}): scan again.")
            body = {k: copy.deepcopy(v) for k, v in card.items() if k not in LAYOUT_KEYS}
            name = it["name"]
            if name in profiles and _sig(profiles[name]) != _sig(body):
                raise ValueError(f"Two different cards were given the same name “{name}”.")
            if name in hub.targets:
                raise ValueError(f"A target named “{name}” exists: choose another name.")
            profiles[name] = body
        loaded[key] = (dash, conf)
    # Backups
    stamp = time.strftime("%Y%m%d-%H%M%S")
    folder = hass.config.path(BACKUP_DIR, stamp)

    def _write() -> None:
        os.makedirs(folder, exist_ok=True)
        for key, (_, conf) in loaded.items():
            with open(os.path.join(folder, f"{key}.json"), "w", encoding="utf-8") as f:
                json.dump({"dashboard": key, "config": conf}, f, indent=2, ensure_ascii=False)

    await hass.async_add_executor_job(_write)
    for name, body in profiles.items():
        hub.import_profile(name, body)
    hub._changed()  # noqa: SLF001
    for key, its in by_dash.items():
        dash, conf = loaded[key]
        new = copy.deepcopy(conf)
        for it in its:
            card = _at(new, it["path"])
            keep = {k: card[k] for k in LAYOUT_KEYS if k in card}
            card.clear()
            card.update({**keep, "type": CARD_TYPE, "target": it["name"]})
        await dash.async_save(new)
    hub.log(kind="import", title=f"{len(items)} card(s) → {len(profiles)} target(s)", backup=stamp)
    return {"targets": sorted(profiles), "cards": len(items), "backup": stamp,
            "backup_path": os.path.join(BACKUP_DIR, stamp), "dashboards": sorted(loaded)}


async def async_backups(hass: HomeAssistant) -> list[dict[str, Any]]:
    root = hass.config.path(BACKUP_DIR)

    def _list() -> list[dict[str, Any]]:
        if not os.path.isdir(root):
            return []
        return [{"id": d, "dashboards": sorted(f[:-5] for f in os.listdir(os.path.join(root, d)) if f.endswith(".json"))}
                for d in sorted(os.listdir(root), reverse=True) if os.path.isdir(os.path.join(root, d))]

    return await hass.async_add_executor_job(_list)


async def async_restore(hass: HomeAssistant, backup: str) -> list[str]:
    """Put a backup's dashboards back as they were before that import (profiles are left as they are)."""
    if not re.fullmatch(r"\d{8}-\d{6}", backup):
        raise ValueError("No such backup.")
    folder = hass.config.path(BACKUP_DIR, backup)

    def _read() -> list[dict[str, Any]]:
        if not os.path.isdir(folder):
            raise ValueError("No such backup.")
        out = []
        for f in sorted(os.listdir(folder)):
            if f.endswith(".json"):
                with open(os.path.join(folder, f), encoding="utf-8") as fh:
                    out.append(json.load(fh))
        return out

    dashes = _dashboards(hass)
    done = []
    for b in await hass.async_add_executor_job(_read):
        dash = dashes.get(None if b["dashboard"] == "lovelace" else b["dashboard"])
        if dash is None or getattr(dash, "mode", "storage") != "storage":
            continue
        await dash.async_save(b["config"])
        done.append(b["dashboard"])
    return done
