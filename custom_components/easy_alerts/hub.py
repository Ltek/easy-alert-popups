"""The open screens (subscriptions), the devices seen, learned camera shapes and snoozes."""

from __future__ import annotations

from collections.abc import Callable
from collections import deque
import json
import re
from dataclasses import dataclass, field
import time
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

from .design_meta import DESIGN_PRIORITY

from .const import SHOWN_KEEP_DAYS, SHOWN_MAX, ACTIVITY_KEPT, DEVICE_KEEP_DAYS, MAX_DEVICES, MAX_SHAPES, OLD_STORE_KEY, STORE_KEY, STORE_VERSION

# Until 2026.12.12.34 only alarm and motion were both a classic look and a design; the modern twins added since
# (window, fire, neon…) share a classic id too. Older saved looks keep meaning what they meant then.
_BOTH_OLD = ("alarm", "motion")


def _old_design(look: Any) -> bool:
    from .matcher import THEME_CATEGORY  # noqa: PLC0415
    return look in DESIGN_PRIORITY and (look not in THEME_CATEGORY or look in _BOTH_OLD)


def _iso_now() -> str:
    from datetime import datetime  # noqa: PLC0415

    return datetime.now().astimezone().isoformat(timespec="seconds")


@dataclass
class Screen:
    """One open page: its login and device, and how to send to it."""

    user_id: str
    user_name: str
    device_id: str
    device_name: str
    send: Callable[[dict[str, Any]], None]
    card_version: str = ""


# A card's own banner look (before the banner library) → the library banner's setting
LOOK_KEYS = {"overlay_position": "position", "overlay_edge_offset": "margin", "overlay_banner_width": "width",
             "overlay_scale": "scale", "overlay_duration": "duration", "overlay_dismissible": "dismissible"}


# What a library alert no longer has: who sees it, and where it speaks and pushes, are its targets'
ALERT_NOT_KEPT = {"id", "visible_to", "push_notify_service", "tts_entity", "tts_engine", "tts_notify_service",
                  "tts_notify_type", "tts_language", "tts", "push_notify"}
# A style's banner settings (an action's fields)
STYLE_BANNER_KEYS = ("message", "title", "icon", "badge", "image", "priority", "duration", "position", "margin", "width",
                     "scale", "dismissible", "tap", "animate", "flow", "acknowledge", "timebar", "timebar_glow")
# A profile's / card's settings that aren't the card's own look: they move onto its alerts or into the libraries
VOICE_KEYS = ("tts_entity", "tts_engine", "tts_notify_service", "tts_notify_type", "tts_language")
CARD_NOT_KEPT = {"alerts", "includes", "show_on", "rule_sets", "custom_themes", "overlay_banner", "overlay_mode", "type",
                 "profile", "target", "tts_enabled", "push_notify_enabled", "notifications_retention", *VOICE_KEYS}


def _show_on_from(conf: dict[str, Any]) -> dict[str, Any]:
    """A profile's show_on: as given (cleaned), else from its card's old overlay_mode."""
    so = conf.get("show_on")
    if not isinstance(so, dict):
        return {"screens": "all" if conf.get("overlay_mode") else "none"}
    mode = so.get("screens") if so.get("screens") in ("all", "some", "none") else "all"
    out: dict[str, Any] = {"screens": mode}
    if mode == "some":
        out["users"] = [str(u) for u in so.get("users") or [] if str(u).strip()]
        out["devices"] = [str(d) for d in so.get("devices") or [] if str(d).strip()]
    return out


def _norm(value: str) -> str:
    return str(value or "").strip().casefold()


@dataclass
class Hub:
    """Holds the open screens and routes messages to them."""

    hass: HomeAssistant
    enabled: bool = False
    screens: dict[int, Screen] = field(default_factory=dict)
    devices: dict[str, dict[str, Any]] = field(default_factory=dict)
    shapes: dict[str, float] = field(default_factory=dict)
    snoozed: dict[str, float] = field(default_factory=dict)
    popups: dict[str, dict[str, Any]] = field(default_factory=dict)  # recent sends: id → {close_all, view}
    named: dict[str, dict[str, Any]] = field(default_factory=dict)   # popups defined in Settings: name → defaults
    alerts: dict[str, dict[str, Any]] = field(default_factory=dict)  # the alerts library: id → alert (with its groups)
    targets: dict[str, dict[str, Any]] = field(default_factory=dict)  # name → who, which alerts, banners, card settings
    legacy_profiles: dict[str, dict[str, Any]] = field(default_factory=dict)  # profiles before they became targets
    own_sigs: dict[str, str] = field(default_factory=dict, repr=False)  # while importing: a card's alert → its id
    styles: dict[str, dict[str, Any]] = field(default_factory=dict)  # name → style: its look and its banner settings
    styles_on: bool = False  # themes and banners have moved into styles (what an import brings moves too)
    banners: dict[str, dict[str, Any]] = field(default_factory=dict)  # the banner library: name → banner settings
    acks: dict[str, dict[str, Any]] = field(default_factory=dict)  # banners waiting to be acknowledged: id → message
    matcher: Any = None  # matcher.Matcher: the profiles' alert rules, checked here
    # Kept here for every screen (they were each browser's own): per profile, the alert history (newest first), the
    # persistent alerts still latched (their snooze keys) and what each alert's entity was when it started
    # The libraries every profile shares: rule sets (a list, each with its id) and custom themes (id → theme)
    rule_sets: list[dict[str, Any]] = field(default_factory=list)
    themes: dict[str, dict[str, Any]] = field(default_factory=dict)
    history: list[dict[str, Any]] = field(default_factory=list)  # newest first; each entry has its alert's id
    latched: list[str] = field(default_factory=list)
    triggers: dict[str, dict[str, Any]] = field(default_factory=dict)
    # card snoozes, dismissals and the notifications already shown as banners (key → when, ms)
    sync: dict[str, dict[str, Any]] = field(default_factory=lambda: {"snooze": {}, "dismiss": {}, "shown": {}})
    card_version: str = ""
    imported: bool = False
    settings: dict[str, Any] = field(default_factory=dict)  # sidebar, defaults {duration, snooze, priority}
    activity: deque = field(default_factory=lambda: deque(maxlen=ACTIVITY_KEPT))  # popup history, newest first (saved)
    banner_log: deque = field(default_factory=lambda: deque(maxlen=300))  # banners screens showed, newest first (not saved)
    notify_history: Any = None  # notify_history.NotifyHistory: every notification sent, kept (the Notifications tab)
    inventory: Any = None  # notify_inventory.Inventory: every notification the automations and scripts can send
    _next: int = 0
    _store: Store | None = None

    async def async_load(self) -> None:
        from .notify_history import NotifyHistory  # noqa: PLC0415
        from .notify_inventory import Inventory, match  # noqa: PLC0415

        self.inventory = Inventory(self.hass)
        self.notify_history = NotifyHistory(self.hass, lambda: self.settings)
        self.notify_history.matcher = lambda e: match(self.inventory.sources(), e)
        self._store = Store(self.hass, STORE_VERSION, STORE_KEY)
        data = await self._store.async_load()
        if data is None:  # first start under the new name: take Easy Alert Popups' saved data (once)
            data = await Store(self.hass, STORE_VERSION, OLD_STORE_KEY).async_load()
            self.imported = bool(data)
            if data:
                await self._store.async_save(data)
        data = data or {}
        cutoff = time.time() - DEVICE_KEEP_DAYS * 86400
        self.devices = {k: v for k, v in (data.get("devices") or {}).items()
                        if v.get("last_seen", 0) >= cutoff or v.get("label")}
        self.shapes = {k: float(v) for k, v in (data.get("shapes") or {}).items() if _ratio_ok(v)}
        now = time.time()
        self.snoozed = {k: float(v) for k, v in (data.get("snoozed") or {}).items() if float(v) > now}
        self.named = {str(k): dict(v) for k, v in (data.get("named") or {}).items() if isinstance(v, dict)}
        self.banners = {str(k): dict(v) for k, v in (data.get("banners") or {}).items() if isinstance(v, dict)}
        self.acks = {str(k): dict(v) for k, v in (data.get("acks") or {}).items() if isinstance(v, dict)}
        self.rule_sets = [r for r in data.get("rule_sets") or [] if isinstance(r, dict) and r.get("id")]
        self.themes = {str(k): dict(v) for k, v in (data.get("themes") or {}).items() if isinstance(v, dict)}
        self.settings = dict(data.get("settings") or {})
        self.alerts = {str(k): dict(v) for k, v in (data.get("alerts") or {}).items() if isinstance(v, dict)}
        self.targets = {str(k): dict(v) for k, v in (data.get("targets") or {}).items() if isinstance(v, dict)}
        self.legacy_profiles = {str(k): dict(v) for k, v in (data.get("legacy_profiles") or {}).items() if isinstance(v, dict)}
        self.styles = {str(k): dict(v) for k, v in (data.get("styles") or {}).items() if isinstance(v, dict)}
        # history, latches and snapshots: kept per profile before (all of them now, entries with their alert's id)
        h, la, tr = data.get("history"), data.get("latched"), data.get("triggers")
        self.history = sorted((e for v in h.values() if isinstance(v, list) for e in v if isinstance(e, dict)),
                              key=lambda e: -float(e.get("ts") or 0)) if isinstance(h, dict) else [e for e in h or [] if isinstance(e, dict)]
        self.latched = list(dict.fromkeys(k for v in la.values() if isinstance(v, list) for k in v)) if isinstance(la, dict) else [str(k) for k in la or []]
        self.triggers = {k: v for d in tr.values() if isinstance(d, dict) for k, v in d.items()} \
            if isinstance(tr, dict) and all(isinstance(v, dict) and "state" not in v for v in tr.values()) else dict(tr or {})
        # Named popups that were only a banner (a message, no view or cards) move to the banner library, once.
        # popup: <name> still finds them there, so automations keep working.
        if not data.get("banners_moved"):
            moved = [k for k, v in self.named.items() if v.get("message") and not (v.get("view") or v.get("card"))]
            for k in moved:
                self.banners.setdefault(k, self.named.pop(k))
            if moved:
                self._save(1)
        # Profiles (2026.12.06 – 12.11) become alerts and targets, once; the profiles are kept, unused, for a way back
        profiles = {str(k): dict(v) for k, v in (data.get("profiles") or {}).items() if isinstance(v, dict)}
        if profiles and not self.targets and not self.alerts:
            def incs(n: str, seen: set[str]) -> list[str]:
                out: list[str] = []
                for i in profiles.get(n, {}).get("includes") or []:
                    if str(i) in profiles and str(i) not in seen:
                        out += [str(i), *incs(str(i), seen | {n, str(i)})]
                return list(dict.fromkeys(out))
            order: list[str] = []  # included profiles first: a target lists the alerts of those it includes
            def visit(n: str, seen: set[str]) -> None:
                for i in incs(n, {n}):
                    if i not in order and i not in seen:
                        visit(i, seen | {n})
                if n not in order:
                    order.append(n)
            for k in profiles:
                visit(k, set())
            for k in order:
                self.import_profile(k, profiles[k], [i for i in incs(k, {k}) if i != k])
            self.legacy_profiles = profiles
            self._save(1)
        # Custom themes and banner styles become styles (one look per alert, in the card and as a banner), once
        if not data.get("styles_moved"):
            self._to_styles()
        self.activity = deque((a for a in data.get("activity") or [] if isinstance(a, dict)), maxlen=ACTIVITY_KEPT)
        self.styles_on = True
        # 2026.12.11.30: who sees an alert, and where it speaks and pushes, are its targets'; a style is only a look
        if not data.get("v30"):
            users = [u for u in await self.hass.auth.async_get_users() if not u.system_generated and u.is_active]
            self._migrate_v30(users)
        if not data.get("v31"):  # a target speaks and pushes every alert in it: the alerts' on / off switches go
            self._migrate_v31()
        if not data.get("v34"):  # imported alerts were put in a group named after their target: picked directly now
            self._migrate_v34()
        await self.notify_history.async_load(seed=[e for e in self.activity if isinstance(e, dict)])
        sy = data.get("sync") or {}
        self.sync = {"snooze": {k: v for k, v in (sy.get("snooze") or {}).items() if float(v) > now * 1000},
                     "dismiss": dict(sy.get("dismiss") or {}),
                     "shown": {k: float(v) for k, v in (sy.get("shown") or {}).items()
                               if float(v) > (now - SHOWN_KEEP_DAYS * 86400) * 1000}}

    @callback
    def _save(self, delay: float = 10) -> None:
        if self._store:
            self._store.async_delay_save(
                lambda: {"devices": self.devices, "shapes": self.shapes, "snoozed": self.snoozed, "named": self.named,
                         "sync": self.sync, "settings": self.settings, "activity": list(self.activity),
                         "alerts": self.alerts, "targets": self.targets, "legacy_profiles": self.legacy_profiles,
                         "styles": self.styles, "styles_moved": True, "v30": True, "v31": True, "v34": True,
                         "banners": self.banners, "banners_moved": True,
                         "acks": self.acks, "rule_sets": self.rule_sets, "themes": self.themes,
                         "history": self.history, "latched": self.latched,
                         "triggers": self.triggers}, delay)

    # ── Screens ───────────────────────────────────────────────────────────────
    @callback
    def add(self, screen: Screen) -> Callable[[], None]:
        """Register an open page; returns its removal."""
        self._next += 1
        key = self._next
        self.screens[key] = screen
        self._seen(screen)

        @callback
        def remove() -> None:
            self.screens.pop(key, None)
            if screen.device_id in self.devices:
                self.devices[screen.device_id]["last_seen"] = int(time.time())
                self._save(30)

        return remove

    @callback
    def _seen(self, s: Screen) -> None:
        if not s.device_id:
            return
        old = self.devices.get(s.device_id, {})
        self.devices[s.device_id] = {**old, "name": s.device_name, "user_id": s.user_id, "user": s.user_name,
                                     "last_seen": int(time.time()), "card_version": s.card_version}
        if len(self.devices) > MAX_DEVICES:  # the oldest unnamed ones go first
            for k, _ in sorted(((k, v) for k, v in self.devices.items() if not v.get("label")),
                               key=lambda kv: kv[1].get("last_seen", 0))[: len(self.devices) - MAX_DEVICES]:
                self.devices.pop(k, None)
        self._save(30)

    def label(self, device_id: str) -> str:
        """The name set in Settings, else the name the browser gave."""
        d = self.devices.get(device_id) or {}
        return d.get("label") or d.get("name") or ""

    @callback
    def set_label(self, device_id: str, label: str) -> None:
        if device_id in self.devices:
            self.devices[device_id]["label"] = label.strip()[:64]
            if not self.devices[device_id]["label"]:
                self.devices[device_id].pop("label")
            self._save(1)
            self.send_library()  # a target may name this device

    @callback
    def forget(self, device_id: str) -> None:
        self.devices.pop(device_id, None)
        self._save(1)

    def matches(self, s: Screen, users: list[str], devices: list[str]) -> bool:
        """No targets: every screen. Otherwise a screen whose login or device is named (either matches)."""
        if not users and not devices:
            return True
        us = {_norm(u) for u in users}
        ds = {_norm(d) for d in devices}
        names = {_norm(s.device_id), _norm(s.device_name), _norm(self.label(s.device_id))} - {""}
        return bool((us & {_norm(s.user_id), _norm(s.user_name)}) or (ds & names))

    @callback
    def send(self, message: dict[str, Any], users: list[str], devices: list[str]) -> int:
        """Send to the matching screens; returns how many got it."""
        sent = 0
        for s in list(self.screens.values()):
            if self.matches(s, users, devices):
                try:
                    s.send(message)
                    sent += 1
                except Exception:  # noqa: BLE001 - a closed connection; its removal follows
                    pass
        return sent

    def why_none(self, users: list[str], devices: list[str]) -> str:
        """Why a send reached no screen, in words."""
        if not self.screens:
            return ("No screen has Home Assistant open with Easy Alerts & Popups loaded. Open Home Assistant on a "
                    "device, or reload it after installing or updating.")
        parts = []
        for u in users:
            seen = [d for d in self.devices.values() if _norm(u) in (_norm(d.get("user")), _norm(d.get("user_id")))]
            if seen:
                last = max(seen, key=lambda d: d.get("last_seen", 0))
                parts.append(f'{u}: no screen open now (last on "{last.get("label") or last.get("name")}" '
                             f'{time.strftime("%Y-%m-%d %H:%M", time.localtime(last.get("last_seen", 0)))})')
            else:
                parts.append(f"{u}: no device with this login has connected yet")
        for dname in devices:
            hit = [(k, d) for k, d in self.devices.items()
                   if _norm(dname) in (_norm(k), _norm(d.get("name")), _norm(d.get("label")))]
            if hit:
                k, d = max(hit, key=lambda kv: kv[1].get("last_seen", 0))
                parts.append(f'{dname}: not open now (last seen '
                             f'{time.strftime("%Y-%m-%d %H:%M", time.localtime(d.get("last_seen", 0)))})')
            else:
                parts.append(f"{dname}: no device by this name (name devices in Settings → Devices & services → "
                             "Easy Alerts & Popups → Configure)")
        return "; ".join(parts) or "No screen matched."

    def device_list(self) -> list[dict[str, Any]]:
        """Devices seen, newest first, with whether they're open now."""
        open_ids = {s.device_id for s in self.screens.values()}
        return sorted(({"id": k, **v, "open": k in open_ids} for k, v in self.devices.items()),
                      key=lambda d: -d.get("last_seen", 0))

    # ── Admin page: settings, activity ────────────────────────────────────────
    @property
    def sidebar(self) -> bool:
        return bool(self.settings.get("sidebar", True))

    def ack_settings(self, device_id: str = "") -> dict[str, Any]:
        """How a screen shows banners waiting to be acknowledged: seconds per banner when several wait, and the cue
        while a critical one waits. A device's own setting wins over the default."""
        d = self.devices.get(device_id) or {}
        return {"cycle": d.get("ack_cycle") or self.settings.get("ack_cycle") or 3,
                "cue": d.get("ack_cue") or self.settings.get("ack_cue") or "glow_pulse"}

    @callback
    def push_ack_settings(self) -> None:
        for s in list(self.screens.values()):
            try:
                s.send({"type": "ack_settings", **self.ack_settings(s.device_id)})
            except Exception:  # noqa: BLE001 - a closed connection; its removal follows
                pass

    @callback
    def ack_add(self, message: dict[str, Any], users: list[str], devices: list[str]) -> None:
        self.acks[message["popup_id"]] = {**message, "_to": {"users": list(users), "devices": list(devices)}}
        while len(self.acks) > 50:
            self.acks.pop(next(iter(self.acks)))
        self._save(1)

    def acks_for(self, screen: Screen) -> list[dict[str, Any]]:
        """The banners waiting to be acknowledged that this screen is meant to show (as they were sent)."""
        out = []
        for m in self.acks.values():
            to = m.get("_to") or {}
            if self.matches(screen, to.get("users") or [], to.get("devices") or []):
                out.append({k: v for k, v in m.items() if k != "_to"})
        return out

    @callback
    def ack_clear(self, popup_id: str) -> bool:
        """Acknowledged (or closed by an action): gone from every screen. True when it was waiting."""
        if self.acks.pop(popup_id, None) is None:
            return False
        self._save(1)
        self.send({"type": "ack_clear", "popup_id": popup_id}, [], [])
        return True

    def defaults(self) -> dict[str, Any]:
        return {k: v for k, v in (self.settings.get("defaults") or {}).items() if v not in (None, "")}

    @callback
    def set_settings(self, changes: dict[str, Any]) -> None:
        if "sidebar" in changes:
            self.settings["sidebar"] = bool(changes["sidebar"])
        for k in ("ack_cycle", "ack_cue", "history_days", "history_max", "history_text"):
            if k in changes:
                if changes[k] in (None, ""):
                    self.settings.pop(k, None)
                else:
                    self.settings[k] = changes[k]
        if "defaults" in changes:
            self.settings["defaults"] = {k: v for k, v in (changes["defaults"] or {}).items() if v not in (None, "")}
        self._save(1)

    @callback
    def log(self, sent_by: list[str] | None = None, **entry: Any) -> None:
        """Remember a send or a close: the popups' activity (kept), and the notification history."""
        e = {"t": int(time.time()), **{k: v for k, v in entry.items() if v not in (None, "", [])}}
        self.activity.appendleft(e)
        self._save(30)
        if self.notify_history is not None:
            h = {**e, "t": round(time.time(), 1)}
            if sent_by:
                h["sent_by"] = sent_by
            if h.get("kind") == "show":
                h["to"] = [*(h.get("targets") or []), *(f"notify.{p}" for p in h.get("phones") or [])] or ["every screen"]
            self.notify_history.add(h)

    @callback
    def clear_activity(self) -> None:
        self.activity.clear()
        self._save(1)

    @callback
    def unsnooze(self, kind: str, key: str) -> bool:
        if kind == "popup":
            return self.snoozed.pop(key, None) is not None and (self._save(1) or True)
        if kind == "card":
            gone = self.sync["snooze"].pop(key, None) is not None
            if gone:
                self._save(1)
            return gone
        return False

    def snooze_list(self) -> list[dict[str, Any]]:
        now = time.time()
        out = [{"kind": "popup", "key": k, "until": int(v)} for k, v in self.snoozed.items() if v > now]
        out += [{"kind": "card", "key": k, "until": int(float(v) / 1000)} for k, v in self.sync["snooze"].items()
                if float(v) / 1000 > now]
        return sorted(out, key=lambda x: x["until"])

    # ── Popups defined in Settings ─────────────────────────────────────────────
    def named_for_screens(self) -> dict[str, dict[str, Any]]:
        """The popups defined here, as an alert shows them (on its targets' screens): what, not to whom."""
        drop = {"users", "devices", "targets", "phones", "phone_image", "close_all"}
        return {k: {f: v for f, v in p.items() if f not in drop} for k, p in self.named.items()}

    @callback
    def set_named(self, name: str, conf: dict[str, Any] | None) -> None:
        """Add, change (conf) or delete (None) a popup defined in Settings."""
        if conf is None:
            self.named.pop(name, None)
        else:
            self.named[name] = {k: v for k, v in conf.items() if v not in (None, "", [], {})}
        self._save(1)
        self.send({"type": "named", "named": self.named_for_screens()}, [], [])

    # ── The alerts library and the targets (they replace profiles, 2026.12.11) ───────────────────────────────────
    # An alert: an Easy Alert Card alert (condition, message, Show as, …) with its groups; kept by id, so a screen
    # gets a set of alerts (one reached by two targets shows once). A target: who (everyone, logins, devices, card
    # IDs), which alerts (groups and / or single ones), whether they show as banners and popups on those screens,
    # and the settings of its cards.
    def _look_to_library(self, name: str, conf: dict[str, Any]) -> dict[str, Any]:
        """A profile's own banner look (from before the library) becomes a library banner it uses. The same
        dict comes back when there's nothing to move."""
        if not conf.get("overlay_mode") or conf.get("overlay_content") == "card" or conf.get("overlay_banner"):
            return conf
        look = {to: conf[k] for k, to in LOOK_KEYS.items() if conf.get(k) is not None}
        if look.get("dismissible") is not False:
            look.pop("dismissible", None)
        if not look:
            return conf
        bname, n = name, 2
        while bname in self.banners:
            bname, n = f"{name}-{n}", n + 1
        self.banners[bname] = look
        return {**{k: v for k, v in conf.items() if k not in LOOK_KEYS}, "overlay_banner": bname}

    def _to_libraries(self, name: str, conf: dict[str, Any], clash: str) -> dict[str, Any]:
        """A profile's own rule sets and custom themes into the libraries; the profile keeps neither.
        clash="rename": one with an id the library already has for something else gets a new id (and the profile's
        alerts follow), as when moving cards over. clash="update": it replaces the library's (the profile editor shows
        the library, so an edit there is an edit of the library); library ones missing from the list, and used by
        no other profile, are deleted."""
        conf = dict(conf)
        rs = [r for r in conf.pop("rule_sets", None) or [] if isinstance(r, dict) and r.get("id")]
        th = {str(k): v for k, v in (conf.pop("custom_themes", None) or {}).items() if isinstance(v, dict)}
        lib = {str(r["id"]): r for r in self.rule_sets}
        ren: dict[str, str] = {}
        for r in rs:
            rid = str(r["id"])
            if clash == "rename" and rid in lib and lib[rid] != r:
                n, i = f"{rid}_{name}", 2
                while n in lib:
                    n, i = f"{rid}_{name}_{i}", i + 1
                ren[rid] = n
                r = {**r, "id": n}
                rid = n
            lib[rid] = r
        if clash == "update":
            given = {str(r["id"]) for r in rs}
            for rid in [k for k in lib if k not in given and not self._uses("rule_set", k, but=name)]:
                lib.pop(rid)
        self.rule_sets = list(lib.values())
        tren: dict[str, str] = {}
        for tid, t in th.items():
            if clash == "rename" and tid in self.themes and self.themes[tid] != t:
                n, i = f"{tid}_{name}", 2
                while n in self.themes:
                    n, i = f"{tid}_{name}_{i}", i + 1
                tren[tid] = n
                tid = n
            self.themes[tid] = t
        if clash == "update":
            for tid in [k for k in self.themes if k not in th and not self._uses("theme", k, but=name)]:
                self.themes.pop(tid)
        if ren or tren:
            conf["alerts"] = [({**a, **({"rule_set": ren[str(a.get("rule_set"))]} if str(a.get("rule_set")) in ren else {}),
                                **({"theme": tren[a.get("theme")]} if a.get("theme") in tren else {})} if isinstance(a, dict) else a)
                              for a in conf.get("alerts") or []]
            if isinstance(conf.get("theme_associations"), dict):
                conf["theme_associations"] = {tren.get(k, k): v for k, v in conf["theme_associations"].items()}
        return conf

    def _uses(self, kind: str, rid: str, but: str | None = None) -> list[str]:
        """The alerts (their names) that use a rule set / theme / style."""
        out = []
        for aid, a in self.alerts.items():
            if (kind == "rule_set" and str(a.get("rule_set")) == rid) or (kind == "theme" and a.get("theme") == rid) \
                    or (kind == "style" and a.get("style") == rid):
                out.append(str(a.get("name") or aid))
        return out

    # ── Styles ────────────────────────────────────────────────────────────────────────────────────────────────────
    def _to_styles(self, themes: set[str] | None = None, banners: set[str] | None = None, alerts: set[str] | None = None) -> None:
        """Custom themes → styles (their look); banner styles → styles (look: their design, or their theme with the
        design kept); each alert's theme + banner style → one style (a pair that differs gets a style of its own,
        named banner-theme: the theme for the card, the banner's design and settings for the banner), so nothing
        looks different. Themes and banners are kept as they were (old cards and automations still name them)."""
        st = self.styles
        before, changed = json.dumps(st, sort_keys=True), False
        for tid, t in self.themes.items():
            if themes is None or tid in themes:
                st.setdefault(tid, {"look": t.get("base") or "info", **{k: v for k, v in t.items() if k != "base"}})
        bmap: dict[str, str] = {bn: bn for bn in self.banners if bn in st}
        for bn, b in self.banners.items():
            if banners is not None and bn not in banners:
                continue
            s = {k: v for k, v in b.items() if k not in ("design", "theme")}
            if b.get("design") and b.get("theme"):
                s.update(look=b["theme"], design=b["design"])
            else:
                s["look"] = b.get("design") or b.get("theme") or "info"
            name, n = bn, 2
            while name in st and st[name] != s:
                name, n = f"{bn}-banner{'' if n == 2 else n}", n + 1
            st[name] = s
            bmap[bn] = name
        for aid, a in self.alerts.items():
            if (alerts is not None and aid not in alerts) or a.get("style"):
                continue
            t, b = a.get("theme"), a.get("banner")
            style = None
            if b in bmap and not a.get("popup") and a.get("overlay") is not False:
                sb = st[bmap[b]]
                look_t = (self.themes.get(t) or {}).get("base") or t if t else None
                if not t or t == bmap[b] or look_t == sb.get("look"):
                    style = bmap[b]
                else:
                    style = f"{bmap[b]}-{t}"
                    if style not in st:
                        design = sb.get("design") or (sb.get("look") if _old_design(sb.get("look")) else None)
                        st[style] = {**sb, "look": look_t, **({"design": design} if design else {}),
                                     **{k: v for k, v in (self.themes.get(t) or {}).items() if k not in ("base", "name")}}
            elif t:
                style = t
            if style:
                a["style"] = style
                a.pop("theme", None)
                a.pop("banner", None)
                changed = True
        if changed or json.dumps(st, sort_keys=True) != before:
            self._save(1)

    def _migrate_v30(self, users: list[Any]) -> None:
        """Once: (1) a style's priority moves onto the alerts that use it (a preset's: critical and warning looks
        too), styles keep none; (2) User Visibility → targets (specific logins, or the admins / the others as they
        are now), the alert leaving its other groups and targets; (3) each alert's speaker and phone → the targets
        that hold it. What changes is logged on the Activity tab."""
        from .matcher import THEME_CATEGORY  # noqa: PLC0415

        notes: list[str] = []
        was = json.dumps([self.alerts, self.styles, self.targets], sort_keys=True, default=str)
        for aid, a in self.alerts.items():  # (1)
            if a.get("priority") or not a.get("style"):
                continue
            st = self.styles.get(a["style"])
            look = (st or {}).get("look") or a["style"]
            p = (st or {}).get("priority") or THEME_CATEGORY.get(look) or DESIGN_PRIORITY.get(look)
            if p in ("critical", "warning", "low") or (p == "info" and st and st.get("priority")):
                a["priority"] = p
        for st in self.styles.values():
            st.pop("priority", None)
            # alarm and motion are a classic look and a design: until now their banners drew the design; they keep it
            if st.get("look") in _BOTH_OLD and not st.get("design"):
                st["design"] = st["look"]
        for aid, a in list(self.alerts.items()):  # (2)
            vt = a.pop("visible_to", None)
            if vt in (None, "", "all", []):
                continue
            if vt == "admin":
                who, name = [u.name for u in users if u.is_admin], "admins"
            elif vt == "non_admin":
                who, name = [u.name for u in users if not u.is_admin], "non-admins"
            else:
                who = [str(n) for n in (vt if isinstance(vt, list) else [vt]) if str(n).strip()]
                name = "only-" + re.sub(r"[^a-z0-9]+", "-", "-".join(who).lower()).strip("-")[:36]
            t = self.targets.setdefault(name[:40] or "only", self._clean_target({"users": who, "banners": True}))
            if aid not in t["alerts"]:
                t["alerts"].append(aid)
            a.pop("groups", None)
            for n, other in self.targets.items():
                if other is not t:
                    other["alerts"] = [x for x in other.get("alerts") or [] if x != aid]
            notes.append(f"“{a.get('name') or aid}”: User Visibility → target “{name}” ({', '.join(who) or 'nobody'})")
        before = {n: (set(map(json.dumps, t.get("speakers") or [])), set(t.get("phones") or [])) for n, t in self.targets.items()}
        own: dict[str, tuple[str | None, str | None]] = {}
        for aid, a in self.alerts.items():  # (3)
            spk = {k: a.pop(f"tts_{k}") for k in ("entity", "engine", "notify_service", "notify_type", "language") if a.get(f"tts_{k}")}
            for k in ("tts_entity", "tts_engine", "tts_notify_service", "tts_notify_type", "tts_language"):
                a.pop(k, None)
            phone = a.pop("push_notify_service", None)
            phone = str(phone).removeprefix("notify.") if phone else None
            sj = json.dumps(spk, sort_keys=True) if spk and (spk.get("entity") or spk.get("notify_service")) else None
            own[aid] = (sj, phone)
            holders = [t for t in self.targets.values() if aid in self.target_ids(t)]
            if (sj or phone) and not holders:
                notes.append(f"“{a.get('name') or aid}” is in no target: its speaker / phone was dropped")
            for t in holders:
                if sj and a.get("tts") and sj not in [json.dumps(x, sort_keys=True) for x in t.setdefault("speakers", [])]:
                    t["speakers"].append(json.loads(sj))
                if phone and a.get("push_notify") and phone not in t.setdefault("phones", []):
                    t["phones"].append(phone)
        for n, t in self.targets.items():  # the widenings: an alert now reaching a speaker / phone it didn't
            for aid in self.target_ids(t):
                a, (sj, phone) = self.alerts[aid], own.get(aid, (None, None))
                extra = [p for p in t.get("phones") or [] if a.get("push_notify") and p != phone and p not in before.get(n, (set(), set()))[1]]
                extra += [x.get("entity") or x.get("notify_service") for x in t.get("speakers") or []
                          if a.get("tts") and json.dumps(x, sort_keys=True) != sj]
                if extra:
                    notes.append(f"“{a.get('name') or aid}” now also goes to {', '.join(map(str, extra))} (target “{n}”)")
        for line in notes:
            self.log(kind="migration", title=line)
        if notes or json.dumps([self.alerts, self.styles, self.targets], sort_keys=True, default=str) != was:
            self._save(1)

    def _split_outputs(self, names: list[str] | None = None) -> list[str]:
        """Each alert's Speak / Push switch leaves it: a target now speaks and pushes every alert in it. A target with
        phones (speakers) holding alerts whose Push (Speak) was off: its phones (speakers) move to a new target
        "<name>-phones" ("<name>-speakers") with no one in Who and only the alerts that had it on, so nothing starts
        pushing or speaking that didn't. Returns what changed, in words."""
        notes: list[str] = []
        for n in list(names if names is not None else self.targets):
            t = self.targets.get(n)
            if not t:
                continue
            ids = self.target_ids(t)
            for key, flag, suffix, what in (("phones", "push_notify", "phones", "push"), ("speakers", "tts", "speakers", "speak")):
                if not t.get(key):
                    continue
                on = [a for a in ids if self.alerts.get(a, {}).get(flag)]
                if len(on) == len(ids):
                    continue
                out = t.pop(key)
                t[key] = []
                if on:
                    nn, i = f"{n}-{suffix}"[:40], 2
                    while nn in self.targets:
                        nn, i = f"{n}-{suffix}-{i}"[:40], i + 1
                    self.targets[nn] = self._clean_target({"alerts": on, "banners": False, key: out})
                    notes.append(f"Target “{n}”: only {len(on)} of its {len(ids)} alerts had {what} on, so its {key} "
                                 f"moved to the new target “{nn}” with just those alerts")
                else:
                    notes.append(f"Target “{n}”: none of its alerts had {what} on, so its {key} were removed")
        for a in self.alerts.values():
            a.pop("tts", None)
            a.pop("push_notify", None)
        return notes

    def _migrate_v31(self) -> None:
        had = any("tts" in a or "push_notify" in a for a in self.alerts.values())
        notes = self._split_outputs()
        for line in notes:
            self.log(kind="migration", title=line)
        if had or notes:
            self._save(1)

    def _migrate_v34(self) -> None:
        """Until 2026.12.12.34 importing a card or a profile put its alerts in a group with its target's name, so
        groups looked like targets. Those groups go: each target that took one lists its alerts itself."""
        names = set(self.targets) | set(self.legacy_profiles)
        gs = {g for a in self.alerts.values() for g in a.get("groups") or [] if g in names}
        if not gs:
            return
        for tn, t in self.targets.items():
            mine = [g for g in t.get("groups") or [] if g in gs]
            if not mine:
                continue
            took = [aid for aid, a in self.alerts.items() if any(g in (a.get("groups") or []) for g in mine)]
            t["groups"] = [g for g in t["groups"] if g not in gs]
            t["alerts"] = list(dict.fromkeys([*(t.get("alerts") or []), *took]))
            self.log(kind="migration", title=f"target {tn}: its alerts are listed in it now, not in the group(s) "
                     f"{', '.join(mine)} named after targets")
        for a in self.alerts.values():
            if a.get("groups"):
                a["groups"] = [g for g in a["groups"] if g not in gs]
                if not a["groups"]:
                    a.pop("groups")
        self._save(1)

    def outputs(self, aid: str) -> tuple[list[dict[str, Any]], list[str]]:
        """Where an alert speaks and pushes: the speakers and phones of every target it is in, each once."""
        spk: list[dict[str, Any]] = []
        phones: list[str] = []
        for t in self.targets.values():
            if aid not in self.target_ids(t):
                continue
            for x in t.get("speakers") or []:
                if x not in spk:
                    spk.append(x)
            phones += [p for p in t.get("phones") or [] if p not in phones]
        return spk, phones

    def style_banner(self, name: str) -> dict[str, Any] | None:
        """A user style as an action's banner settings (screens draw its look), or None."""
        s = self.styles.get(name)
        if s is None:
            return None
        out = {k: v for k, v in s.items() if k in STYLE_BANNER_KEYS and k != "priority"}
        out["theme"] = s.get("look") or "info"
        if s.get("design"):
            out["design"] = s["design"]
        return out

    @callback
    def set_style(self, name: str, conf: dict[str, Any] | None, old_name: str | None = None) -> None:
        """Add, change (conf) or delete (None) a style; renamed: the alerts using it follow."""
        if old_name and old_name != name:
            self.styles.pop(old_name, None)
            for a in self.alerts.values():
                if a.get("style") == old_name:
                    a["style"] = name
        if conf is None:
            self.styles.pop(name, None)
        else:
            self.styles[name] = {k: v for k, v in conf.items() if v not in (None, "", [], {})}
        self._changed()

    def _new_id(self, a: dict[str, Any], taken: set[str] | None = None) -> str:
        """A readable id for a new alert, from its name (or message, or entity): kitchen_leak, kitchen_leak_2…"""
        base = re.sub(r"[^a-z0-9]+", "_", str(a.get("name") or a.get("message") or a.get("entity") or "alert").lower()).strip("_")[:32] or "alert"
        taken = (taken or set()) | set(self.alerts)
        aid, n = base, 2
        while aid in taken:
            aid, n = f"{base}_{n}", n + 1
        return aid

    @staticmethod
    def _alert_sig(a: dict[str, Any]) -> str:
        return json.dumps({k: v for k, v in a.items() if k not in ("id", "groups")}, sort_keys=True, default=str)

    def _add_alert(self, a: dict[str, Any], group: str | None, own: dict[str, Any] | None = None) -> str:
        """Into the library, in a group; an alert that's the same as one already there gets the group too. own: the
        alert as its card had it, before its card's defaults were added (the same alert in two cards is one alert,
        with the first card's defaults)."""
        a = {k: v for k, v in a.items() if k != "id"}
        sig = self._alert_sig(a)
        osig = self._alert_sig(own) if own is not None else None
        seen = self.own_sigs
        for aid, old in self.alerts.items():
            if self._alert_sig(old) == sig or (osig is not None and seen.get(osig) == aid):
                if group and group not in (old.get("groups") or []):
                    old["groups"] = [*(old.get("groups") or []), group]
                return aid
        aid = self._new_id(a)
        if group:
            a["groups"] = list(dict.fromkeys([*(a.get("groups") or []), group]))
        self.alerts[aid] = a
        if osig is not None:
            seen[osig] = aid
        return aid

    def import_profile(self, name: str, conf: dict[str, Any], includes: list[str] | None = None) -> str:
        """An Easy Alert Card's settings (a profile, or a card imported from a dashboard) → its alerts into the
        library and a target named after it (listing them), whose card ID is the name, so `profile: <name>` and
        `target: <name>` cards show it. Its banner, voice and push defaults move onto its alerts. The target's name."""
        conf = {k: v for k, v in conf.items() if k not in ("type", "profile", "target")}
        themes0, banners0, alerts0 = set(self.themes), set(self.banners), set(self.alerts)
        conf = self._look_to_library(name, self._to_libraries(name, conf, "rename"))
        so = _show_on_from(conf)
        ob = conf.get("overlay_banner")
        took: list[str] = []
        for a in conf.get("alerts") or []:
            if not isinstance(a, dict):
                continue
            own, a = a, dict(a)
            if ob and not a.get("banner") and not a.get("popup"):
                a["banner"] = ob
            if a.get("tts"):
                for k in VOICE_KEYS:
                    if conf.get(k) and not a.get(k):
                        a[k] = conf[k]
            if self.styles_on:
                a.pop("visible_to", None)  # who sees it is its target's
            if conf.get("tts_enabled") is False:
                a.pop("tts", None)
            if conf.get("push_notify_enabled") is False:
                a.pop("push_notify", None)
            took.append(self._add_alert(a, None, own))
        st = self.settings
        if conf.get("notifications_retention"):
            st["notifications_retention"] = max(float(st.get("notifications_retention") or 0), float(conf["notifications_retention"]))
        for k in ("history_keep", "history_keep_mode"):
            if conf.get(k) is not None and k not in st:
                st[k] = conf[k]
        tname, n = name, 2
        while tname in self.targets:
            tname, n = f"{name}-{n}", n + 1
        self.targets[tname] = self._clean_target({
            "everyone": so["screens"] == "all", "users": so.get("users") or [], "devices": so.get("devices") or [],
            "cards": [name], "groups": [],
            "alerts": list(dict.fromkeys([*took, *(aid for inc in includes or [] if inc in self.targets
                                                   for aid in self.target_ids(self.targets[inc]))])),
            "banners": so["screens"] != "none",
            "card": {k: v for k, v in conf.items() if k not in CARD_NOT_KEPT}})
        if self.styles_on:  # after styles came in: what this brought becomes styles too
            self._to_styles(set(self.themes) - themes0, set(self.banners) - banners0, set(self.alerts) - alerts0)
            t = self.targets[tname]  # ... and its alerts' speakers and phones its target's
            for aid in set(self.alerts) - alerts0:
                a = self.alerts[aid]
                spk = {k: a.pop(f"tts_{k}") for k in ("entity", "engine", "notify_service", "notify_type", "language") if a.get(f"tts_{k}")}
                phone = a.pop("push_notify_service", None)
                if a.get("tts") and (spk.get("entity") or spk.get("notify_service")) and spk not in t["speakers"]:
                    t["speakers"].append(spk)
                if a.get("push_notify") and phone and str(phone).removeprefix("notify.") not in t["phones"]:
                    t["phones"].append(str(phone).removeprefix("notify."))
                if a.get("style") in self.styles and not a.get("priority") and self.styles[a["style"]].get("priority"):
                    a["priority"] = self.styles[a["style"]]["priority"]
            for st in self.styles.values():
                st.pop("priority", None)
            for line in self._split_outputs([tname]):  # its alerts' Speak / Push switches: its targets' now
                self.log(kind="import", title=line)
        return tname

    def _clean_target(self, t: dict[str, Any]) -> dict[str, Any]:
        lst = lambda v, low=False: list(dict.fromkeys(  # noqa: E731
            (str(x).strip().lower() if low else str(x).strip()) for x in (v or []) if str(x).strip()))
        return {"everyone": bool(t.get("everyone")), "users": lst(t.get("users")), "devices": lst(t.get("devices")),
                "cards": lst(t.get("cards"), True), "groups": lst(t.get("groups")),
                "alerts": [a for a in lst(t.get("alerts")) if a in self.alerts], "banners": t.get("banners") is not False,
                "phones": [p.removeprefix("notify.") for p in lst(t.get("phones"))],
                "speakers": [{k: str(v) for k, v in x.items() if k in ("entity", "engine", "notify_service", "notify_type", "language") and v}
                             for x in t.get("speakers") or [] if isinstance(x, dict) and (x.get("entity") or x.get("notify_service"))],
                "card": {k: v for k, v in (t.get("card") or {}).items() if k not in CARD_NOT_KEPT} if isinstance(t.get("card"), dict) else {}}

    def target_ids(self, t: dict[str, Any]) -> list[str]:
        """A target's alerts, in order: its groups' (each in library order), then its own picks; each once."""
        out: list[str] = []
        for g in t.get("groups") or []:
            out += [aid for aid, a in self.alerts.items() if g in (a.get("groups") or [])]
        out += [a for a in t.get("alerts") or [] if a in self.alerts]
        return list(dict.fromkeys(out))

    def groups(self) -> list[str]:
        return sorted({g for a in self.alerts.values() for g in a.get("groups") or []})

    def here(self, s: Screen) -> dict[str, Any]:
        """What a screen gets: the targets it matches (most specific first: device, then login, then everyone) and the
        alerts it shows as banners and popups (every matched target's, added up)."""
        scored = []
        for n, t in self.targets.items():
            sc = 3 if t.get("devices") and self.matches(s, [], t["devices"]) else 2 if t.get("users") and self.matches(s, t["users"], []) \
                else 1 if t.get("everyone") else 0
            if sc:
                scored.append((-sc, n))
        names = [n for _, n in sorted(scored)]
        banners = list(dict.fromkeys(a for n in names if self.targets[n].get("banners") is not False for a in self.target_ids(self.targets[n])))
        return {"targets": names, "banners": banners}

    def library(self) -> dict[str, Any]:
        """The alerts, targets and libraries, as screens and cards need them."""
        return {"alerts": [{**a, "id": k} for k, a in self.alerts.items()],
                "targets": {n: {**t, "ids": self.target_ids(t)} for n, t in self.targets.items()},
                "rule_sets": [dict(r) for r in self.rule_sets], "themes": dict(self.themes), "styles": dict(self.styles)}

    @callback
    def send_library(self) -> None:
        """Every open screen gets the alerts and targets, and which of them are its own."""
        lib = self.library()
        for s in list(self.screens.values()):
            try:
                s.send({"type": "library", **lib, "here": self.here(s)})
            except Exception:  # noqa: BLE001 - a closed connection; its removal follows
                pass

    def target_who(self, names: list[str]) -> tuple[list[str], list[str], bool]:
        """An action's targets: their logins and devices; True when one of them is everyone."""
        users: list[str] = []
        devices: list[str] = []
        for n in names:
            t = self.targets.get(str(n))
            if not t:
                continue
            if t.get("everyone"):
                return [], [], True
            users += t.get("users") or []
            devices += t.get("devices") or []
        return list(dict.fromkeys(users)), list(dict.fromkeys(devices)), False

    # ── Export, import, backup and diagnostics (2026.12.12.39) ─────────────────────────────────────────────────
    BACKUP_SETTINGS = ("history_keep", "history_keep_mode", "notifications_retention", "ack_cycle", "ack_cue", "defaults")

    def backup(self) -> dict[str, Any]:
        """Everything a user sets up, as one file (Settings → Back up): alerts, styles, popups, rule sets, targets,
        settings. Not devices, history or logs."""
        from .const import VERSION  # noqa: PLC0415

        return {"easy_alerts_export": 1, "kind": "backup", "version": VERSION, "exported": _iso_now(),
                "alerts": [{**a, "id": k} for k, a in self.alerts.items()], "styles": dict(self.styles),
                "popups": dict(self.named), "rule_sets": list(self.rule_sets), "themes": dict(self.themes),
                "targets": dict(self.targets),
                "settings": {k: self.settings[k] for k in self.BACKUP_SETTINGS if k in self.settings}}

    @callback
    def restore(self, data: dict[str, Any]) -> dict[str, int]:
        """A backup, in place of what's here (alerts, styles, popups, rule sets, targets, those settings)."""
        if not isinstance(data, dict) or data.get("easy_alerts_export") != 1:
            raise ValueError("This isn't an Easy Alerts & Popups file.")
        self.rule_sets = [r for r in data.get("rule_sets") or [] if isinstance(r, dict) and r.get("id")]
        self.themes = {str(k): dict(v) for k, v in (data.get("themes") or {}).items() if isinstance(v, dict)}
        self.styles = {str(k): dict(v) for k, v in (data.get("styles") or {}).items() if isinstance(v, dict)}
        self.named = {str(k): dict(v) for k, v in (data.get("popups") or {}).items() if isinstance(v, dict)}
        self.alerts = {}
        self.set_alerts([a for a in data.get("alerts") or [] if isinstance(a, dict)])
        self.targets = {str(k): self._clean_target(v) for k, v in (data.get("targets") or {}).items() if isinstance(v, dict)}
        for k in self.BACKUP_SETTINGS:
            if k in (data.get("settings") or {}):
                self.settings[k] = data["settings"][k]
        self.send({"type": "named", "named": self.named_for_screens()}, [], [])
        self.log(kind="restore", title=f"restored a backup from {data.get('exported') or 'a file'} (version {data.get('version') or '?'})")
        self._changed()
        return {"alerts": len(self.alerts), "styles": len(self.styles), "popups": len(self.named),
                "rule_sets": len(self.rule_sets), "targets": len(self.targets)}

    def import_plan(self, data: dict[str, Any]) -> list[dict[str, Any]]:
        """What an export file holds, item by item, and which ones have a name (or id) already in use here."""
        if not isinstance(data, dict) or data.get("easy_alerts_export") != 1:
            raise ValueError("This isn't an Easy Alerts & Popups file.")
        out: list[dict[str, Any]] = []
        for a in data.get("alerts") or []:
            if isinstance(a, dict):
                aid = str(a.get("id") or "")
                out.append({"kind": "alerts", "key": aid, "name": a.get("name") or a.get("message") or aid,
                            "exists": aid in self.alerts})
        for kind, here in (("styles", self.styles), ("popups", self.named)):
            for k, v in (data.get(kind) or {}).items():
                if isinstance(v, dict):
                    out.append({"kind": kind, "key": str(k), "name": str(k), "exists": str(k) in here})
        ids = {str(r.get("id")) for r in self.rule_sets}
        for r in data.get("rule_sets") or []:
            if isinstance(r, dict) and r.get("id"):
                out.append({"kind": "rule_sets", "key": str(r["id"]), "name": r.get("name") or str(r["id"]), "exists": str(r["id"]) in ids})
        return out

    @callback
    def import_items(self, data: dict[str, Any], choices: dict[str, str]) -> dict[str, int]:
        """Adds what an export file holds. choices: "<kind>:<key>" → add | copy | replace | skip (default: add when
        the name is free, else skip). A copy gets a new name; alerts follow their rule set's, style's and popup's."""
        plan = self.import_plan(data)
        pick = {f"{p['kind']}:{p['key']}": choices.get(f"{p['kind']}:{p['key']}") or ("skip" if p["exists"] else "add") for p in plan}
        ren: dict[str, dict[str, str]] = {"rule_sets": {}, "styles": {}, "popups": {}}
        done = {"alerts": 0, "styles": 0, "popups": 0, "rule_sets": 0}

        def free(base: str, taken: Any) -> str:
            n, name = 2, f"{base}-copy"
            while name in taken:
                name, n = f"{base}-copy-{n}", n + 1
            return name

        rs = list(self.rule_sets)
        for r in data.get("rule_sets") or []:
            if not isinstance(r, dict) or not r.get("id"):
                continue
            k, how = str(r["id"]), pick.get(f"rule_sets:{r['id']}")
            if how == "skip":
                continue
            ids = {str(x.get("id")) for x in rs}
            if how == "copy":
                nk = free(k, ids)
                ren["rule_sets"][k] = nk
                rs.append({**r, "id": nk, **({"name": f"{r['name']} (copy)"} if r.get("name") else {})})
            else:
                rs = [x for x in rs if str(x.get("id")) != k] + [dict(r)]
            done["rule_sets"] += 1
        self.rule_sets = rs
        for kind, here in (("styles", self.styles), ("popups", self.named)):
            for k, v in (data.get(kind) or {}).items():
                how = pick.get(f"{kind}:{k}")
                if not isinstance(v, dict) or how == "skip":
                    continue
                nk = free(str(k), here) if how == "copy" else str(k)
                if nk != k:
                    ren[kind][str(k)] = nk
                here[nk] = dict(v)
                done[kind] += 1
        alerts = [{**a, "id": k} for k, a in self.alerts.items()]
        for a in data.get("alerts") or []:
            if not isinstance(a, dict):
                continue
            k = str(a.get("id") or "")
            how = pick.get(f"alerts:{k}")
            if how == "skip":
                continue
            a = dict(a)
            if isinstance(a.get("rule_set"), str) and a["rule_set"] in ren["rule_sets"]:
                a["rule_set"] = ren["rule_sets"][a["rule_set"]]
            for f, kind in (("style", "styles"), ("popup", "popups")):
                if isinstance(a.get(f), str) and a[f] in ren[kind]:
                    a[f] = ren[kind][a[f]]
            if how == "replace":
                alerts = [x for x in alerts if x["id"] != k]
            elif how == "copy" or k in self.alerts:
                a.pop("id", None)
                if a.get("name"):
                    a["name"] = f"{a['name']} (copy)"
            alerts.append(a)
            done["alerts"] += 1
        self.set_alerts(alerts)  # saves, tells the screens and checks again
        self.send({"type": "named", "named": self.named_for_screens()}, [], [])
        self.log(kind="import", title="imported " + ", ".join(f"{n} {k.replace('_', ' ')}" for k, n in done.items() if n))
        return done

    def diagnostics(self) -> dict[str, Any]:
        """Everything that helps find a problem: the setup, the screens, what the matcher sees, and the logs."""
        from .const import VERSION  # noqa: PLC0415

        m = self.matcher
        return {"version": VERSION, "card_version": self.card_version, "made": _iso_now(), "setup": self.backup(),
                "devices": self.device_list(), "open_screens": len(self.screens),
                "matches": dict(m.results) if m else None,
                "notifications_now": m.notify.entries() if m else None,
                "notification_log": list(m.notify.log) if m else [], "banner_log": list(self.banner_log),
                "notification_history": self.notify_history.items[:200] if self.notify_history else [],
                "notification_sources": len(self.inventory.sources()) if self.inventory else 0,
                "activity": list(self.activity)[:100], "history": list(self.history)[:50], "latched": list(self.latched),
                "snoozed": {k: len(v) for k, v in self.sync.items()}}

    def _changed(self) -> None:
        self._save(1)
        self.send_library()
        if self.matcher:
            self.matcher.check()

    @callback
    def set_library(self, rule_sets: list[dict[str, Any]] | None = None, themes: dict[str, dict[str, Any]] | None = None) -> None:
        """The libraries edited on the page: replaced as given."""
        if rule_sets is not None:
            self.rule_sets = [r for r in rule_sets if isinstance(r, dict) and r.get("id")]
        if themes is not None:
            self.themes = {str(k): dict(v) for k, v in themes.items() if isinstance(v, dict)}
        self._changed()

    @callback
    def set_alerts(self, alerts: list[dict[str, Any]]) -> None:
        """The whole alerts list, as edited on the page: each keeps its id; new ones get one. Targets drop the ones gone."""
        new: dict[str, dict[str, Any]] = {}
        for a in alerts:
            if not isinstance(a, dict):
                continue
            aid = str(a.get("id") or "")
            body = {k: v for k, v in a.items() if k not in ALERT_NOT_KEPT}
            if body.get("groups") is not None:
                body["groups"] = list(dict.fromkeys(str(g).strip() for g in body.get("groups") or [] if str(g).strip())) or None
                if not body["groups"]:
                    body.pop("groups")
            if not re.fullmatch(r"[a-z0-9_]{1,40}", aid) or aid in new:
                aid = self._new_id(body, set(new))
            new[aid] = body
        self.alerts = new
        for t in self.targets.values():
            t["alerts"] = [a for a in t.get("alerts") or [] if a in new]
        self._changed()

    @callback
    def set_target(self, name: str, conf: dict[str, Any] | None, old_name: str | None = None) -> None:
        if old_name and old_name != name:
            self.targets.pop(old_name, None)
        if conf is None:
            self.targets.pop(name, None)
        else:
            self.targets[name] = self._clean_target(conf)
        self._changed()

    @callback
    def set_banner(self, name: str, conf: dict[str, Any] | None) -> None:
        """Add, change (conf) or delete (None) a banner in the library."""
        if conf is None:
            self.banners.pop(name, None)
        else:
            self.banners[name] = {k: v for k, v in conf.items() if v not in (None, "", [], {})}
        self._save(1)
        self.send({"type": "banners", "banners": self.banners}, [], [])

    # ── Card snoozes and dismissals, the same on every screen ─────────────────
    @callback
    def apply_sync(self, d: dict[str, Any]) -> bool:
        """Apply one card's snooze / dismiss (the card's easy_alert_sync actions). True when it was valid."""
        action, key = d.get("action"), str(d.get("key") or "")
        now_ms = time.time() * 1000
        sn, dm = self.sync["snooze"], self.sync["dismiss"]
        if action == "snooze" and key and float(d.get("expiry") or 0) > now_ms:
            sn[key] = float(d["expiry"])
        elif action == "unsnooze" and key:
            sn.pop(key, None)
        elif action == "dismiss" and key and d.get("lsc"):
            dm[key] = str(d["lsc"])
        elif action == "undismiss_all":
            dm.clear()
        elif action == "persistent_dismiss" and key:
            # a persistent alert dismissed: unlatched for every screen (profiles' latches are kept here)
            if key in self.latched:
                self.latched.remove(key)
                self.send({"type": "latched", "keys": list(self.latched)}, [], [])
            if self.matcher:
                self.matcher.check()
        elif action == "shown" and key:  # a notification shown as a banner: not again on a screen opened later
            sh = self.sync.setdefault("shown", {})
            if key in sh:
                return False  # already known: nothing to tell the other screens
            sh[key] = now_ms
            while len(sh) > SHOWN_MAX:
                sh.pop(next(iter(sh)))
        else:
            return False
        if action in ("snooze", "dismiss", "persistent_dismiss") and self.matcher:
            self.matcher.muted_now(key, "snoozed" if action == "snooze" else "acknowledged")
        for k in [k for k, v in sn.items() if float(v) <= now_ms]:
            sn.pop(k, None)
        while len(dm) > 1000:
            dm.pop(next(iter(dm)))
        self._save(2)
        return True

    # ── Camera shapes, shared by every device ──────────────────────────────────
    @callback
    def set_shape(self, entity_id: str, ratio: float) -> bool:
        if not _ratio_ok(ratio) or not entity_id.startswith("camera."):
            return False
        ratio = round(float(ratio), 3)
        if abs(self.shapes.get(entity_id, 0) - ratio) < 0.02:
            return False
        self.shapes[entity_id] = ratio
        if len(self.shapes) > MAX_SHAPES:
            self.shapes.pop(next(iter(self.shapes)))
        self._save(30)
        return True

    # ── Snooze ────────────────────────────────────────────────────────────────
    def snoozed_until(self, key: str) -> float:
        until = self.snoozed.get(key, 0)
        return until if until > time.time() else 0

    @callback
    def snooze(self, key: str, minutes: float) -> float:
        until = time.time() + max(1.0, min(minutes, 24 * 60)) * 60
        self.snoozed[key] = until
        self.snoozed = {k: v for k, v in self.snoozed.items() if v > time.time()}
        self._save(1)
        return until


def _ratio_ok(v: Any) -> bool:
    try:
        return 0.2 <= float(v) <= 5
    except (TypeError, ValueError):
        return False
