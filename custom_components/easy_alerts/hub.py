"""The open screens (subscriptions), the devices seen, learned camera shapes and snoozes."""

from __future__ import annotations

from collections.abc import Callable
from collections import deque
import json
from dataclasses import dataclass, field
import time
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

from .const import SHOWN_KEEP_DAYS, SHOWN_MAX, ACTIVITY_KEPT, DEVICE_KEEP_DAYS, MAX_DEVICES, MAX_SHAPES, OLD_STORE_KEY, STORE_KEY, STORE_VERSION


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
    profiles: dict[str, dict[str, Any]] = field(default_factory=dict)  # Easy Alert Card settings: name → card config
    banners: dict[str, dict[str, Any]] = field(default_factory=dict)  # the banner library: name → banner settings
    acks: dict[str, dict[str, Any]] = field(default_factory=dict)  # banners waiting to be acknowledged: id → message
    matcher: Any = None  # matcher.Matcher: the profiles' alert rules, checked here
    # Kept here for every screen (they were each browser's own): per profile, the alert history (newest first), the
    # persistent alerts still latched (their snooze keys) and what each alert's entity was when it started
    # The libraries every profile shares: rule sets (a list, each with its id) and custom themes (id → theme)
    rule_sets: list[dict[str, Any]] = field(default_factory=list)
    themes: dict[str, dict[str, Any]] = field(default_factory=dict)
    history: dict[str, list[dict[str, Any]]] = field(default_factory=dict)
    latched: dict[str, list[str]] = field(default_factory=dict)
    triggers: dict[str, dict[str, dict[str, Any]]] = field(default_factory=dict)
    # card snoozes, dismissals and the notifications already shown as banners (key → when, ms)
    sync: dict[str, dict[str, Any]] = field(default_factory=lambda: {"snooze": {}, "dismiss": {}, "shown": {}})
    card_version: str = ""
    imported: bool = False
    settings: dict[str, Any] = field(default_factory=dict)  # sidebar, defaults {duration, snooze, priority}
    activity: deque = field(default_factory=lambda: deque(maxlen=ACTIVITY_KEPT))  # popup history, newest first (saved)
    _next: int = 0
    _store: Store | None = None

    async def async_load(self) -> None:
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
        self.profiles = {str(k): dict(v) for k, v in (data.get("profiles") or {}).items() if isinstance(v, dict)}
        self.banners = {str(k): dict(v) for k, v in (data.get("banners") or {}).items() if isinstance(v, dict)}
        self.acks = {str(k): dict(v) for k, v in (data.get("acks") or {}).items() if isinstance(v, dict)}
        self.rule_sets = [r for r in data.get("rule_sets") or [] if isinstance(r, dict) and r.get("id")]
        self.themes = {str(k): dict(v) for k, v in (data.get("themes") or {}).items() if isinstance(v, dict)}
        self.history = {str(k): list(v) for k, v in (data.get("history") or {}).items() if isinstance(v, list)}
        self.latched = {str(k): list(v) for k, v in (data.get("latched") or {}).items() if isinstance(v, list)}
        self.triggers = {str(k): dict(v) for k, v in (data.get("triggers") or {}).items() if isinstance(v, dict)}
        # Named popups that were only a banner (a message, no view or cards) move to the banner library, once.
        # popup: <name> still finds them there, so automations keep working.
        if not data.get("banners_moved"):
            moved = [k for k, v in self.named.items() if v.get("message") and not (v.get("view") or v.get("card"))]
            for k in moved:
                self.banners.setdefault(k, self.named.pop(k))
            if moved:
                self._save(1)
        # Profiles that still carry their own banner look get a library banner for it (once per profile)
        for k in list(self.profiles):
            new = self._look_to_library(k, self.profiles[k])
            if new is not self.profiles[k]:
                self.profiles[k] = new
                self._save(1)
        # Where each profile's banners and popups show, on any view (no card needed): a profile from before says it by
        # its card's overlay_mode (on = every screen, off = only in its cards), once
        for k, p in self.profiles.items():
            if "show_on" not in p:
                p["show_on"] = _show_on_from(p)
                self._save(1)
        # ... and their own rule sets and custom themes move into the shared libraries (once)
        for k in list(self.profiles):
            if self.profiles[k].get("rule_sets") or self.profiles[k].get("custom_themes"):
                self.profiles[k] = self._to_libraries(k, self.profiles[k], clash="rename")
                self._save(1)
        self.settings = dict(data.get("settings") or {})
        self.activity = deque((a for a in data.get("activity") or [] if isinstance(a, dict)), maxlen=ACTIVITY_KEPT)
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
                         "profiles": self.profiles, "banners": self.banners, "banners_moved": True,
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
            self.send_profiles()  # a profile may show on this device by its name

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
        for k in ("ack_cycle", "ack_cue"):
            if k in changes:
                if changes[k] in (None, ""):
                    self.settings.pop(k, None)
                else:
                    self.settings[k] = changes[k]
        if "defaults" in changes:
            self.settings["defaults"] = {k: v for k, v in (changes["defaults"] or {}).items() if v not in (None, "")}
        self._save(1)

    @callback
    def log(self, **entry: Any) -> None:
        """Remember a send or a close for the admin page's Activity (newest first there)."""
        self.activity.appendleft({"t": int(time.time()), **{k: v for k, v in entry.items() if v not in (None, "", [])}})
        self._save(30)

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
        """The popups defined here, as an alert in a profile shows them (on its own screen): what, not to whom."""
        drop = {"users", "devices", "phones", "phone_image", "close_all"}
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

    # ── Profiles: an Easy Alert Card's settings, kept here; a card with profile: <name> shows them ──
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
        self.send({"type": "banners", "banners": self.banners}, [], [])
        return {**{k: v for k, v in conf.items() if k not in LOOK_KEYS}, "overlay_banner": bname}

    # ── The rule set and theme libraries ──────────────────────────────────────────────────────────────────
    def _alerts_with_includes(self, name: str, seen: set[str]) -> list[dict[str, Any]]:
        """A profile's own alerts, then each included profile's (in order, theirs included too); one that's the same
        as an earlier one shows once. A profile can't include itself, however deep."""
        if name in seen or name not in self.profiles:
            return []
        seen = seen | {name}
        p = self.profiles[name]
        out = [a for a in p.get("alerts") or [] if isinstance(a, dict)]
        for inc in p.get("includes") or []:
            out += self._alerts_with_includes(str(inc), seen)
        uniq, sigs = [], set()
        for a in out:
            sig = json.dumps(a, sort_keys=True, default=str)
            if sig not in sigs:
                sigs.add(sig)
                uniq.append(a)
        return uniq

    def effective(self, name: str, includes: bool = True) -> dict[str, Any]:
        """A profile as the screens and the checks see it: with every library rule set and theme, and (includes) the
        alerts of the profiles it includes. Its own settings win; what it doesn't set comes from the first included
        profile (its look, a stack of other profiles takes the first's)."""
        p = self.profiles.get(name) or {}
        base: dict[str, Any] = {}
        if includes:
            first = next((str(i) for i in p.get("includes") or [] if str(i) in self.profiles and str(i) != name), None)
            if first:
                base = {k: v for k, v in self.effective(first, includes=False).items()
                        if k not in ("alerts", "includes", "show_on")}
        out = {**base, **p, "rule_sets": [dict(r) for r in self.rule_sets], "custom_themes": dict(self.themes)}
        if includes:
            out["alerts"] = self._alerts_with_includes(name, set())
        return out

    def effective_profiles(self) -> dict[str, dict[str, Any]]:
        return {k: self.effective(k) for k in self.profiles}

    def shown_here(self, s: Screen) -> list[str]:
        """The profiles whose banners and popups this screen shows (on any view)."""
        out = []
        for k, p in self.profiles.items():
            so = p.get("show_on") or {}
            mode = so.get("screens")
            if mode == "all" or (mode == "some" and (so.get("users") or so.get("devices"))
                                 and self.matches(s, so.get("users") or [], so.get("devices") or [])):
                out.append(k)
        return out

    @callback
    def send_profiles(self) -> None:
        """Every open screen gets the profiles, and which of them it shows banners for."""
        prof = self.effective_profiles()
        for s in list(self.screens.values()):
            try:
                s.send({"type": "profiles", "profiles": prof, "shown_here": self.shown_here(s)})
            except Exception:  # noqa: BLE001 - a closed connection; its removal follows
                pass

    def _uses(self, kind: str, rid: str, but: str | None = None) -> list[str]:
        """The profiles that use a rule set / theme (one aside)."""
        out = []
        for n, p in self.profiles.items():
            if n == but:
                continue
            alerts = [a for a in p.get("alerts") or [] if isinstance(a, dict)]  # its own (an included one counts there)
            if kind == "rule_set" and any(str(a.get("rule_set")) == rid for a in alerts):
                out.append(n)
            if kind == "theme" and (any(a.get("theme") == rid for a in alerts) or rid in (p.get("theme_associations") or {})):
                out.append(n)
        return out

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

    @callback
    def set_library(self, rule_sets: list[dict[str, Any]] | None = None, themes: dict[str, dict[str, Any]] | None = None) -> None:
        """The libraries edited on the page: replaced as given."""
        if rule_sets is not None:
            self.rule_sets = [r for r in rule_sets if isinstance(r, dict) and r.get("id")]
        if themes is not None:
            self.themes = {str(k): dict(v) for k, v in themes.items() if isinstance(v, dict)}
        self._save(1)
        self.send_profiles()
        if self.matcher:
            self.matcher.check()

    @callback
    def set_profile(self, name: str, conf: dict[str, Any] | None, clash: str = "rename") -> None:
        """Add, change (conf) or delete (None) a profile; every open screen gets the new list at once."""
        if conf is None:
            self.profiles.pop(name, None)
            for kept in (self.history, self.latched, self.triggers):
                kept.pop(name, None)
            for p in self.profiles.values():  # no longer included anywhere
                if name in (p.get("includes") or []):
                    p["includes"] = [i for i in p["includes"] if i != name]
        else:
            body = {k: v for k, v in conf.items() if k not in ("type", "profile")}
            body["show_on"] = _show_on_from(body)
            self.profiles[name] = self._look_to_library(name, self._to_libraries(name, body, clash))
        self._save(1)
        self.send_profiles()
        if self.matcher:
            self.matcher.check()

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
            for p, keys in self.latched.items():
                if key in keys:
                    keys.remove(key)
                    self.send({"type": "latched", "profile": p, "keys": list(keys)}, [], [])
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
