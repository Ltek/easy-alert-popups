"""Checks the alerts library in Home Assistant (engine.py) and sends the results to every screen.

Re-checked when a state changes or a notification comes or goes (gathered into one pass every half second), once a
minute (time and age rules, templates with now(), registry changes) and when the alerts change. Screens get only
what changed: {alert id: [entity ids]}, None for an alert a screen checks itself (visible_to is a screen's own);
plus the notifications those alerts matched (screens of any login show them).

When an alert starts matching an entity, Home Assistant also sends its announcement (tts) and phone push
(push_notify) itself, once, unless it's snoozed or dismissed: screens no longer send them, so it doesn't matter how
many are open, or whether any is. "on change" alerts are followed here too: active from a change of the entity (or
its attribute) until auto_dismiss_after (or until dismissed on a screen, without it).
"""

from __future__ import annotations

from datetime import timedelta
import json
import re
import logging
import time
from typing import Any

from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_time_interval

from . import engine
from .const import EVENT_ALERT
from .notify_tracker import NotifyTracker

_LOGGER = logging.getLogger(__name__)
DELAY = 0.5

# From Easy Alert Card (frontend/easy-alert-card.js): TTS_PREFIXES and the themes' categories (THEME_META)
TTS_PREFIXES = {"it":{"critical":"Allarme critico: {name}","warning":"Attenzione: {name}","info":"Notifica: {name}","ok":"{name}: tornato alla normalità","timer":"Timer: {name}","_default":"Avviso: {name}"},"en":{"critical":"Critical alert: {name}","warning":"Warning: {name}","info":"Notification: {name}","ok":"{name}: back to normal","timer":"Timer: {name}","_default":"Alert: {name}"},"fr":{"critical":"Alerte critique: {name}","warning":"Attention: {name}","info":"Notification: {name}","ok":"{name}: retour à la normale","timer":"Minuterie: {name}","_default":"Alerte: {name}"},"de":{"critical":"Kritischer Alarm: {name}","warning":"Achtung: {name}","info":"Hinweis: {name}","ok":"{name}: wieder normal","timer":"Timer: {name}","_default":"Warnung: {name}"},"nl":{"critical":"Kritieke melding: {name}","warning":"Let op: {name}","info":"Melding: {name}","ok":"{name}: weer normaal","timer":"Timer: {name}","_default":"Waarschuwing: {name}"},"vi":{"critical":"Cảnh báo nghiêm trọng: {name}","warning":"Chú ý: {name}","info":"Thông báo: {name}","ok":"{name}: đã trở lại bình thường","timer":"Hẹn giờ: {name}","_default":"Cảnh báo: {name}"},"ru":{"critical":"Критическая тревога: {name}","warning":"Внимание: {name}","info":"Уведомление: {name}","ok":"{name}: вернулось в норму","timer":"Таймер: {name}","_default":"Оповещение: {name}"},"no":{"critical":"Kritisk alarm: {name}","warning":"Advarsel: {name}","info":"Varsling: {name}","ok":"{name}: tilbake til normalt","timer":"Timer: {name}","_default":"Advarsel: {name}"},"cs":{"critical":"Kritické varování: {name}","warning":"Pozor: {name}","info":"Oznámení: {name}","ok":"{name}: zpět na normální stav","timer":"Časovač: {name}","_default":"Varování: {name}"},"pt":{"critical":"Alerta crítico: {name}","warning":"Aviso: {name}","info":"Notificação: {name}","ok":"{name}: voltou ao normal","timer":"Temporizador: {name}","_default":"Alerta: {name}"},"es":{"critical":"Alerta crítica: {name}","warning":"Atención: {name}","info":"Notificación: {name}","ok":"{name}: vuelto a la normalidad","timer":"Temporizador: {name}","_default":"Alerta: {name}"},"tr":{"critical":"Kritik uyarı: {name}","warning":"Dikkat: {name}","info":"Bildirim: {name}","ok":"{name}: normale döndü","timer":"Zamanlayıcı: {name}","_default":"Uyarı: {name}"}}
THEME_CATEGORY = {"emergency":"critical","fire":"critical","alarm":"critical","lightning":"critical","nuclear":"critical","flood":"critical","water":"critical","motion":"critical","intruder":"critical","toxic":"critical","warning":"warning","caution":"warning","radar":"warning","temperature":"warning","battery":"warning","battery3d":"warning","door":"warning","window":"warning","smoke":"warning","wind":"warning","leak":"warning","info":"info","notification":"info","aurora":"info","hologram":"info","presence":"info","update":"info","cloud":"info","satellite":"info","tips":"info","light":"info","success":"ok","check":"ok","confetti":"ok","heartbeat":"ok","shield":"ok","power":"ok","sunrise":"ok","plant":"ok","lock":"ok","portal":"critical","void":"critical","volt":"warning","nebula":"warning","prism":"info","arcade":"info","diamond":"ok","quantum":"ok","storm":"warning","frost":"info","ticker":"style","neon":"style","glass":"style","matrix":"style","minimal":"style","retro":"style","cyberpunk":"style","vapor":"style","lava":"style","countdown":"timer","hourglass":"timer","timer_pulse":"timer","timer_ring":"timer","music":"info"}
_PRIO = {"critical": "critical", "warning": "warning", "info": "info", "low": "low"}
_THEME_CAT = THEME_CATEGORY


class Matcher:
    def __init__(self, hass: HomeAssistant, hub: Any) -> None:
        self.hass, self.hub = hass, hub
        self.results: dict[str, list[str] | None] = {}
        self.notifications: dict[str, dict[str, Any]] = {}  # the matched ones, as sent to the screens
        self.notify = NotifyTracker(hass, self._soon)
        if getattr(hub, "notify_history", None) is not None:
            self.notify.sink = hub.notify_history.add
        self._unsubs: list[CALLBACK_TYPE] = []
        self._later: CALLBACK_TYPE | None = None
        self._expire: CALLBACK_TYPE | None = None
        self._started = False  # the first check after a start fires nothing (as a card's first load)
        self._prev: dict[tuple[str, str], str] = {}     # on_change: (alert id, entity) → its value
        self._changed: dict[tuple[str, str], float] = {}  # on_change: → when it changed

    @callback
    def start(self) -> None:
        self._unsubs.append(self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state))
        self._unsubs.append(async_track_time_interval(self.hass, self._every_minute, timedelta(minutes=1)))
        self.notify.start()
        if getattr(self.hub, "inventory", None) is not None:
            self.hub.inventory.start()
            self.hass.async_create_task(self.hub.inventory.async_refresh_files())
        self.check()
        self._started = True

    @callback
    def stop(self) -> None:
        for u in self._unsubs:
            u()
        self._unsubs.clear()
        self.notify.stop()
        if getattr(self.hub, "inventory", None) is not None:
            self.hub.inventory.stop()
        for t in (self._later, self._expire):
            if t:
                t()
        self._later = self._expire = None

    @callback
    def _on_state(self, _event: Event) -> None:
        self._soon()

    @callback
    def _every_minute(self, _now: Any) -> None:
        self.check()

    @callback
    def _soon(self) -> None:
        if self._later is None and self.hub.alerts:
            self._later = async_call_later(self.hass, DELAY, self._run_later)

    @callback
    def _run_later(self, _now: Any) -> None:
        self._later = None
        self.check()

    # ── on_change ─────────────────────────────────────────────────────────────────────────────────────────
    def _on_change_matches(self, w: engine.World, aid: str, a: dict) -> list[str]:
        eid = a.get("entity")
        es = w.states.get(eid) if eid else None
        if es is None or a.get("enabled") is False or not engine.time_range_ok(a, w):
            return []
        key = (aid, eid)
        cur = engine.cond_value(es, a.get("attribute")) if a.get("attribute") else es.state
        prev = self._prev.get(key)
        self._prev[key] = cur
        now = w.now.timestamp()
        if prev is not None and prev != cur:
            self._changed[key] = now
        at = self._changed.get(key)
        if at is None:
            return []
        ttl = float(a["auto_dismiss_after"]) if engine.num(a.get("auto_dismiss_after")) and float(a["auto_dismiss_after"]) > 0 else None
        if ttl is not None and now - at >= ttl:
            self._changed.pop(key, None)
            return []
        if ttl is not None:
            self._expire_at(at + ttl)
        # its state (if set) and extra conditions still apply, to the current value
        if not engine.conditions_pass(w, {**a, "rule_set": None}, es, {}):
            return []
        return [eid]

    def _expire_at(self, t: float) -> None:
        if self._expire:
            self._expire()
        from homeassistant.util import dt as dt_util  # noqa: PLC0415

        self._expire = async_call_later(self.hass, max(0.2, t - dt_util.utcnow().timestamp() + 0.05), self._expired)

    @callback
    def _expired(self, _now: Any = None) -> None:
        self._expire = None
        self.check()

    # ── The check ─────────────────────────────────────────────────────────────────────────────────────────
    @callback
    def world(self) -> tuple[engine.World, dict[str, Any]]:
        """The states as the alerts see them, with the notifications (as entries), and those notifications."""
        idx = engine.dest_index_from_hass(self.hass)
        notes = self.notify.entries(lambda d: engine.destination_name(self.hass, idx, d)
                                    if d.startswith("notify.") or d in ("persistent", "mobile_app")
                                    else (getattr(self.hass.states.get(d), "attributes", {}) or {}).get("friendly_name", d))
        return engine.world_from_hass(self.hass, {k: _Entry(v) for k, v in notes.items()}, idx), notes

    def check(self) -> None:
        """Check every alert; tell the screens what changed; send the new alerts' announcements and pushes."""
        lib = self.hub.alerts
        if not lib:
            if self.results:
                self.results, self.notifications = {}, {}
                self.hub.send({"type": "matches", "matches": {}, "notifications": {}, "full": True}, [], [])
            return
        try:
            world, notes = self.world()
        except Exception:  # noqa: BLE001 - the screens keep checking themselves
            _LOGGER.exception("Easy Alerts & Popups: couldn't read the states to check the alerts")
            return
        ids = list(lib)
        new: dict[str, list[str] | None] = {}
        try:
            self.notify.retention_s = float(self.hub.settings.get("notifications_retention") or 3600)
            res = engine.profile_matches(world, {"alerts": [lib[i] for i in ids], "rule_sets": self.hub.rule_sets})
            new = {ids[int(k)]: v for k, v in res.items()}
            for aid in ids:
                a = lib[aid]
                if a.get("on_change") and a.get("entity"):
                    new[aid] = self._on_change_matches(world, aid, a)
            self._latch(new)
        except Exception:  # noqa: BLE001 - the screens check them themselves
            _LOGGER.exception("Easy Alerts & Popups: couldn't check the alerts")
            new = {aid: None for aid in ids}
        if self._started:
            self._fire_actions(world, new)
            self._record(world, new)
            self._events(world, new)
        used = {e for v in new.values() if v for e in v if e.startswith("notification.")}
        notifs = {k: v for k, v in notes.items() if k in used}
        changed = {k: v for k, v in new.items() if k not in self.results or self.results.get(k) != v}
        gone = [k for k in self.results if k not in new]
        notif_changed = notifs != self.notifications
        self.results, self.notifications = new, notifs
        if changed or gone or notif_changed:
            msg: dict[str, Any] = {"type": "matches", "matches": changed, "gone": gone}
            if notif_changed:
                msg["notifications"] = notifs
            self.hub.send(msg, [], [])

    # ── Persistent latches, history, trigger snapshots (for every screen) ──────────────────────────────────
    @staticmethod
    def key(a: dict, eid: str) -> str:
        """An alert's snooze key on one entity, as the card's _snoozeKey."""
        state = "undefined" if "state" not in a else json.dumps(a.get("state"), separators=(",", ":"), ensure_ascii=False)
        return f"{eid}||{a.get('attribute') or ''}||{a.get('operator') or '='}||{state}"

    def _latch(self, res: dict[str, list[str] | None]) -> None:
        """Persistent alerts: once on, an entity stays (in the results, and latched) until it's dismissed."""
        keys = self.hub.latched
        before = list(keys)
        for aid, ids in res.items():
            a = self.hub.alerts.get(aid)
            if not isinstance(a, dict) or not a.get("persistent") or ids is None:
                continue
            for eid in ids:
                kk = self.key({**a, "entity": eid}, eid)
                if kk not in keys:
                    keys.append(kk)
            for kk in keys:  # still latched, though the condition cleared: kept in the results
                eid = kk.split("||", 1)[0]
                if eid not in ids and self.key({**a, "entity": eid}, eid) == kk and (self.hass.states.get(eid) or eid.startswith("notification.")):
                    ids.append(eid)
        if keys != before:
            self.hub._save(5)  # noqa: SLF001
            self.hub.send({"type": "latched", "keys": list(keys)}, [], [])

    def _record(self, w: engine.World, new: dict[str, list[str] | None]) -> None:
        """A new match: into the history (with its alert's id), and its entity's state as it started ({trigger_state})."""
        added: list[dict[str, Any]] = []
        trig = self.hub.triggers
        trig_before = dict(trig)
        live: set[str] = set()
        for aid, ids in new.items():
            a = self.hub.alerts.get(aid)
            if not isinstance(a, dict) or ids is None:
                continue
            unknown = aid in self.results and self.results[aid] is None
            for eid in ids:
                kk = self.key({**a, "entity": eid}, eid)
                live.add(kk)
                es = w.states.get(eid) or (w.notifications or {}).get(eid)
                st = engine.cond_value(es, a.get("attribute")) if es is not None and a.get("attribute") else (es.state if es is not None else None)
                # when it started: also for one already on when Home Assistant started (screens show each start once)
                if kk not in trig:
                    trig[kk] = {"state": es.state if es is not None else "", "attribute_state": st if a.get("attribute") else None,
                                "ts": int(w.now.timestamp() * 1000)}
                if unknown or eid in (self.results.get(aid) or []):
                    continue
                one = {**a, "entity": eid}
                at = getattr(es, "attributes", {}) or {}
                sec = None, None
                if a.get("secondary_entity") and (ses := w.states.get(a["secondary_entity"])):
                    sec = (ses.attributes.get("friendly_name") or a["secondary_entity"],
                           engine.cond_value(ses, a.get("secondary_attribute")) if a.get("secondary_attribute") else ses.state)
                if a.get("history") is False:
                    continue
                added.append({"ts": int(w.now.timestamp() * 1000), "alert": aid,
                              "message": self._resolve(one, a.get("history_message") or a.get("message") or "", w),
                              "theme": self._look(a) or "emergency", "entity": eid,
                              "entityName": at.get("friendly_name") or eid, "entityState": st,
                              "secondaryName": sec[0], "secondaryState": sec[1]})
        for kk in [kk for kk in trig if kk not in live]:
            trig.pop(kk, None)  # no longer active: its snapshot goes (as the card did)
        if added:
            for h in added:
                a = self.hub.alerts.get(h["alert"]) or {}
                self.hub.notify_history.add({"kind": "alert", "alert": h["alert"], "title": a.get("name") or h["alert"],
                                             "message": h.get("message"), "entity": h.get("entity"),
                                             "to": [f"target {t}" for t, tc in self.hub.targets.items()
                                                    if h["alert"] in self.hub.target_ids(tc)],
                                             "by_us": "Easy Alerts & Popups", "t": h["ts"] / 1000})
            self.hub.history[:0] = added[::-1]
            self.hub.history[:] = _prune_history(self.hub.history, self.hub.settings)
            self.hub.send({"type": "history", "add": added[::-1]}, [], [])
        if trig != trig_before:
            self.hub.send({"type": "triggers", "triggers": trig}, [], [])
        if added or trig != trig_before:
            self.hub._save(5)  # noqa: SLF001

    # ── easy_alerts_alert: an alert starts or clears on an entity ────────────────────────────────────────────
    def _events(self, w: engine.World, new: dict[str, list[str] | None]) -> None:
        for aid in {*new, *self.results}:
            ids, old = new.get(aid), self.results.get(aid)
            a = self.hub.alerts.get(aid)
            if ids is None or not isinstance(a, dict) or (aid in self.results and old is None):
                continue  # a screen checks it itself, or the last check couldn't tell: nothing is new
            for eid in [e for e in old or [] if e not in ids]:
                self._fire("cleared", aid, a, eid)
            if a.get("enabled") is False:
                continue
            for eid in [e for e in ids if e not in (old or [])]:
                one = {**a, "entity": eid, "_id": aid}
                if not self._muted(one, w):
                    data = self.started_data(one, w)
                    if data["popup"]:  # its popup's camera first (a dashboard view is read)
                        self.hass.async_create_task(self._fire_with_camera(aid, a, eid, data))
                    else:
                        self._fire("started", aid, a, eid, data)

    async def popup_camera(self, name: str) -> str:
        """The first camera in a popup from the library (its card, or its view's cards), or ""."""
        from .services import _cameras, _view_cameras  # noqa: PLC0415

        p = self.hub.named.get(name) or next((v for k, v in self.hub.named.items() if k.casefold() == name.casefold()), None)
        if not isinstance(p, dict):
            return ""
        cams = _cameras(p["card"], []) if p.get("card") else await _view_cameras(self.hass, p["view"], p.get("section")) if p.get("view") else []
        return cams[0] if cams else ""

    async def _fire_with_camera(self, aid: str, a: dict, eid: str, data: dict[str, Any]) -> None:
        try:
            data["camera"] = await self.popup_camera(str(data["popup"]))
        except Exception:  # noqa: BLE001 - only the camera is lost
            data["camera"] = ""
        self._fire("started", aid, a, eid, data)

    async def active(self) -> list[dict[str, Any]]:
        """Every alert on now, for each entity, with what a start says (for add-ons catching up after a restart)."""
        w, _ = self.world()
        out = []
        for aid, ids in self.results.items():
            a = self.hub.alerts.get(aid)
            if not isinstance(a, dict) or a.get("enabled") is False:
                continue
            for eid in ids or []:
                one = {**a, "entity": eid, "_id": aid}
                if self._muted(one, w):
                    continue
                d = self.started_data(one, w)
                d["camera"] = await self.popup_camera(d["popup"]) if d["popup"] else ""
                out.append({"state": "active", "alert": aid, "name": a.get("name") or aid, "entity": eid,
                            "key": self.key(one, eid), **d})
        return out

    def started_data(self, a: dict, w: engine.World) -> dict[str, Any]:
        """What a started alert says, filled in for its entity (as its banner): label, message, the line under it."""
        eid = a["entity"]
        es = w.states.get(eid) or (w.notifications or {}).get(eid)
        at = getattr(es, "attributes", {}) or {}
        note = engine.is_notification(eid, es) if es is not None else False
        msg = " ".join(self._resolve(a, a.get("message") or "", w).split()) or str(at.get("friendly_name") or eid)
        lines: list[str] = []
        if a.get("show_filter_name") is not False and (note or a.get("entity_filter") or a.get("rule_set") or a.get("device_class")):
            lines.append(str(at.get("message") or "") if note else str(at.get("friendly_name") or eid))
        if a.get("secondary_text"):
            lines.append(" ".join(self._resolve(a, a["secondary_text"], w).split()))
        lines = [x for i, x in enumerate(lines) if x and x != msg and x not in lines[:i]]
        st = self.hub.styles.get(a.get("style") or "") or {}
        own = st.get("badge") if isinstance(st.get("badge"), str) else ""
        label = "" if a.get("badge_hide") or st.get("badge") is False and not a.get("badge_text") else str(a.get("badge_text") or own).strip()
        return {"label": label, "message": msg, "secondary": "\n".join(lines), "priority": self._cat(a),
                "color": str(st.get("color") or a.get("color") or ""), "camera": "",
                # the whole look, as a screen draws its banner (a user style's settings, else its preset or theme)
                "style_def": dict(st) if st else ({"look": self._look(a)} if self._look(a) else {}),
                "icon": str(a.get("icon") or ""), "label_hidden": bool(a.get("badge_hide")),
                "accent": self.accent(a, st),
                "style": a.get("style") or "", "look": self._look(a), "popup": a.get("popup") or "",
                "targets": [t for t, tc in self.hub.targets.items() if a.get("_id") in self.hub.target_ids(tc)],
                "notification": note}

    def accent(self, a: dict, st: dict) -> str:
        """The alert's colour as its banner shows it (#rrggbb): its style's colour, else its design's, else its classic
        theme's; "" when none (a level design takes its colour from the value)."""
        from .design_meta import DESIGN_COLOR, THEME_COLOR  # noqa: PLC0415

        c = str(st.get("color") or a.get("color") or "").strip()
        if re.fullmatch(r"#[0-9a-fA-F]{6}", c):
            return c.lower()
        look = str(st.get("look") or self._look(a) or "")
        d = str(st.get("design") or "") or (look[2:] if look.startswith("d:") else look if look in DESIGN_COLOR and look not in THEME_COLOR else "")
        return DESIGN_COLOR.get(d) or ("" if d else THEME_COLOR.get(look, ""))

    def _fire(self, state: str, aid: str, a: dict, eid: str, more: dict[str, Any] | None = None) -> None:
        self.hass.bus.async_fire(EVENT_ALERT, {"state": state, "alert": aid, "name": a.get("name") or aid, "entity": eid,
                                               "key": self.key({**a, "entity": eid}, eid), **(more or {})})

    def active_for(self, key: str) -> list[tuple[str, str]]:
        """The (alert, entity) pairs active now with this snooze key."""
        out = []
        for aid, ids in self.results.items():
            a = self.hub.alerts.get(aid)
            for eid in ids or []:
                if isinstance(a, dict) and self.key({**a, "entity": eid}, eid) == key:
                    out.append((aid, eid))
        return out

    def muted_now(self, key: str, state: str) -> None:
        """A snooze or dismissal on any screen (or by an action): easy_alerts_alert for each alert it mutes."""
        for aid, eid in self.active_for(key):
            self._fire(state, aid, self.hub.alerts[aid], eid)

    @callback
    def dismiss_notification(self, entity_id: str) -> None:
        self.notify.dismiss(entity_id)

    # ── Announcements and pushes ──────────────────────────────────────────────────────────────────────────
    def _fire_actions(self, w: engine.World, new: dict[str, list[str] | None]) -> None:
        conf: dict = {}
        for aid, ids in new.items():
            if not ids:
                continue
            a = self.hub.alerts.get(aid)
            if not isinstance(a, dict) or a.get("enabled") is False or not any(self.hub.outputs(aid)):
                continue  # a target speaks and pushes every alert in it: none with speakers or phones, nothing
            if aid in self.results and self.results[aid] is None:
                continue  # the last check couldn't tell (an error): what's on now isn't new, so nothing repeats
            old = self.results.get(aid)
            for eid in ids:
                if eid in (old or []):
                    continue
                one = {**a, "entity": eid, "_id": aid}
                if self._muted(one, w):
                    continue
                try:
                    self._send(conf, one, w)
                except Exception:  # noqa: BLE001 - one alert's announcement or push
                    _LOGGER.exception("Easy Alerts & Popups: couldn't send the alert's announcement or push")

    def _muted(self, a: dict, w: engine.World) -> bool:
        state = "undefined" if "state" not in a else json.dumps(a.get("state"), separators=(",", ":"), ensure_ascii=False)
        key = f"{a['entity']}||{a.get('attribute') or ''}||{a.get('operator') or '='}||{state}"
        sync = self.hub.sync
        if float((sync.get("snooze") or {}).get(key, 0)) > w.now.timestamp() * 1000:
            return True
        lsc = (sync.get("dismiss") or {}).get(key)
        es = w.states.get(a["entity"]) or (w.notifications or {}).get(a["entity"])
        return bool(lsc) and es is not None and _iso_eq(lsc, getattr(es, "last_changed", None))

    def _resolve(self, a: dict, text: str, w: engine.World) -> str:
        eid = a.get("entity")
        es = w.states.get(eid) or (w.notifications or {}).get(eid) if eid else None
        if es is not None and "{" in text:
            at = getattr(es, "attributes", {}) or {}
            st = engine.cond_value(es, a.get("attribute")) if a.get("attribute") else es.state
            unit = at.get("unit_of_measurement")
            shown = f"{st} {unit}" if unit and not a.get("attribute") else st
            meta = w.meta(eid) or {}
            dev = _device(self.hass, meta.get("device_id"))
            aid = meta.get("area_id") or (w.device_area(meta["device_id"]) if meta.get("device_id") else None)
            text = (text.replace("{state}", shown).replace("{name}", str(at.get("friendly_name") or eid)).replace("{entity}", eid)
                    .replace("{device}", dev or eid).replace("{area}", (w.area(aid) or {}).get("name", "") if aid else "")
                    .replace("{trigger_state}", st))
            if engine.is_notification(eid, es):
                lst = lambda v: ", ".join(v) if isinstance(v, list) else ""  # noqa: E731
                text = (text.replace("{title}", at.get("title") or "").replace("{message}", at.get("message") or "")
                        .replace("{sent_by}", lst(at.get("all_sent_by_names") or at.get("sent_by_names") or at.get("sent_by")))
                        .replace("{sent_to}", lst(at.get("all_sent_to_names") or at.get("sent_to_names") or at.get("sent_to"))))
        if ("{{" in text or "{%" in text) and w.render:
            r = w.render(text)
            text = text if r is None else r
        return text

    def _look(self, a: dict) -> str:
        """The theme or design an alert looks like (its style's)."""
        if a.get("style"):
            return str((self.hub.styles.get(a["style"]) or {}).get("look") or a["style"])
        return str(a.get("theme") or "")

    def _cat(self, a: dict) -> str:
        p = a.get("priority")
        if isinstance(p, str) and p.strip().lower() in _PRIO:
            return p.strip().lower()
        if a.get("style") or not a.get("theme"):  # a style is only a look: no priority of its own
            return "info"
        return _THEME_CAT.get(str(a["theme"])) or "warning"

    def _send(self, conf: dict, a: dict, w: engine.World) -> None:
        """An alert's announcement and push, to the speakers and phones of its targets (each once)."""
        speakers, phones = self.hub.outputs(a.get("_id") or "")
        if speakers:
            if a.get("tts_message"):
                msg = self._resolve(a, a["tts_message"], w)
            else:
                lang = (self.hass.config.language or "en").split("-")[0].lower()
                d = TTS_PREFIXES.get(lang) or TTS_PREFIXES["en"]
                es = w.states.get(a["entity"])
                name = (getattr(es, "attributes", {}) or {}).get("friendly_name") or a["entity"]
                msg = (d.get(self._cat(a)) or d["_default"]).replace("{name}", str(name))
            by = f"alert {a.get('name') or a.get('_id') or ''}".strip()
            for spk in speakers if msg else []:
                ctx = self.notify.own_context(msg, by)
                if spk.get("notify_service"):
                    self.hass.async_create_task(self.hass.services.async_call(
                        "notify", str(spk["notify_service"]).removeprefix("notify."),
                        {"message": msg, "data": {"type": spk.get("notify_type") or "tts"}}, context=ctx))
                    continue
                eng = spk.get("engine") or next((s.entity_id for s in self.hass.states.async_all("tts")), None)
                if spk.get("entity") and eng:
                    data = {"entity_id": eng, "media_player_entity_id": spk["entity"], "message": msg}
                    if spk.get("language"):
                        data["language"] = spk["language"]
                    self.hass.async_create_task(self.hass.services.async_call("tts", "speak", data, context=ctx))
        if phones:
            title = self._resolve(a, a["push_notify_title"], w) if a.get("push_notify_title") else (a.get("badge_text") or a.get("badge_label") or a.get("name"))
            msg = self._resolve(a, a.get("push_notify_message") or a.get("message") or "", w)
            if msg:
                data: dict[str, Any] = {"message": msg}
                if title:
                    data["title"] = title
                if isinstance(a.get("push_notify_data"), dict):
                    data["data"] = _walk(a["push_notify_data"], lambda s: self._resolve(a, s, w) if "{" in s else s)
                for ph in phones:
                    ctx = self.notify.own_context(msg, f"alert {a.get('name') or a.get('_id') or ''}".strip())
                    self.hass.async_create_task(self.hass.services.async_call("notify", ph, data, context=ctx))

class _Entry:
    """A notification entry (notify_tracker) as the engine reads states: entity_id, state, attributes, last_changed."""

    def __init__(self, d: dict) -> None:
        from homeassistant.util import dt as dt_util  # noqa: PLC0415

        self.entity_id, self.state, self.attributes = d["entity_id"], d["state"], d["attributes"]
        self.last_changed = dt_util.parse_datetime(d["last_changed"]) or dt_util.utcnow()


def _walk(v: Any, fn: Any) -> Any:
    if isinstance(v, str):
        return fn(v)
    if isinstance(v, list):
        return [_walk(x, fn) for x in v]
    if isinstance(v, dict):
        return {k: _walk(x, fn) for k, x in v.items()}
    return v


def _device(hass: HomeAssistant, did: str | None) -> str | None:
    if not did:
        return None
    from homeassistant.helpers import device_registry as dr  # noqa: PLC0415

    d = dr.async_get(hass).async_get(did)
    return (d.name_by_user or d.name) if d else None


def _iso_eq(a: Any, b: Any) -> bool:
    if b is None:
        return False
    from homeassistant.util import dt as dt_util  # noqa: PLC0415

    pa = dt_util.parse_datetime(str(a))
    return pa is not None and abs(pa.timestamp() - b.timestamp()) < 0.001


def _prune_history(lst: list[dict[str, Any]], conf: dict) -> list[dict[str, Any]]:
    """As the card's _atcPruneHistory: the last N events, or the last N days (1–5)."""
    if conf.get("history_keep_mode") == "days":
        try:
            days = min(5, max(1, int(float(conf.get("history_keep") or 1))))
        except ValueError:
            days = 1
        cutoff = (time.time() - days * 86400) * 1000
        return [e for e in lst if e.get("ts", 0) >= cutoff][:5000]
    try:
        n = min(5000, max(1, int(float(conf.get("history_keep") or conf.get("history_max_events") or 50))))
    except ValueError:
        n = 50
    return lst[:n]
