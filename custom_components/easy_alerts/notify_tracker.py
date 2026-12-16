"""Home Assistant notifications, tracked in Home Assistant (a port of Easy Alert Card's _ATC_NOTIFY).

Rule sets with `watch: notifications` match these instead of entities. In the browser only admin logins see the
service calls behind them (Home Assistant restricts those events), so a wall tablet's login missed every phone
notification; here every notification counts, for every screen.

Each notification is an entry like the card's own (`notification.<id>`, attributes title, message, tag,
notification_type persistent / notify, sent_by, sent_to, created_at…): notify calls (one notification per run of an
automation, merged across a notify group's members, by context, text and tag within 10 s), and persistent
notifications (until dismissed). notify ones expire after the profile's notifications_retention (default 3600 s).
The integration's own sends (its pushes and announcements) are ignored, so an alert can't set itself off.
"""

from __future__ import annotations

from collections import deque
from collections.abc import Callable
from datetime import datetime
import logging
import re
import time
from typing import Any

from homeassistant.core import CALLBACK_TYPE, Context, Event, HomeAssistant, callback

_LOGGER = logging.getLogger(__name__)
MAX_ITEMS = 50
MERGE_WINDOW_S = 10
CTX_TTL_S = 3600
DEFAULT_RETENTION_S = 3600
COMPANION_COMMANDS = {"clear_notification", "remove_channel", "request_location_update", "clear_badge",
                      "update_complications", "TTS"}


def _slug(v: Any) -> str:
    return re.sub(r"^_+|_+$", "", re.sub(r"[^a-z0-9_]+", "_", str(v or "").lower())) or "x"


def _s(v: Any) -> str:
    return "" if v is None else str(v)


def is_companion_command(message: Any) -> bool:
    m = _s(message).strip()
    return m in COMPANION_COMMANDS or bool(re.fullmatch(r"command_[a-z_]+", m))


def _iso(t: float) -> str:
    return datetime.fromtimestamp(t).astimezone().isoformat()


class NotifyTracker:
    def __init__(self, hass: HomeAssistant, on_change: Callable[[], None]) -> None:
        self.hass, self._on_change = hass, on_change
        self.retention_s = DEFAULT_RETENTION_S
        self._persistent: dict[str, dict[str, Any]] = {}
        self._items: list[dict[str, Any]] = []
        self._pending_persistent: list[dict[str, Any]] = []
        self._ctx: dict[str, dict[str, Any]] = {}
        self._own: set[str] = set()  # context ids of this integration's own sends
        self._own_text: list[tuple[str, float, str]] = []  # and their messages (a notify group passes them on in new contexts)
        self._own_by: dict[str, str] = {}  # own context id → what sent it ("alert Leak", "popup doorbell", "test send")
        self.sink: Callable[[dict[str, Any]], Any] | None = None  # the kept history (notify_history.add)
        self._replaying = False
        self._seq = 0
        self._own_ids: set[str] = set()  # persistent notifications the integration itself made
        self._unsubs: list[CALLBACK_TYPE] = []
        # every notify call and bell notification seen, newest first, with what became of it (Activity, diagnostics)
        self.log: deque = deque(maxlen=200)

    # ── Life ──────────────────────────────────────────────────────────────────────────────────────────────
    @callback
    def start(self) -> None:
        for t in ("automation_triggered", "script_started", "call_service"):
            self._unsubs.append(self.hass.bus.async_listen(t, self._on_event))
        try:
            from homeassistant.components import persistent_notification as pn  # noqa: PLC0415

            self._unsubs.append(pn.async_register_callback(self.hass, self._on_persistent))
            self._on_persistent("current", pn._async_get_or_create_notifications(self.hass))  # noqa: SLF001
        except Exception as err:  # noqa: BLE001 - persistent notifications not loaded: notify ones still count
            _LOGGER.debug("Easy Alerts & Popups: persistent notifications not followed: %s", err)

    @callback
    def stop(self) -> None:
        for u in self._unsubs:
            u()
        self._unsubs.clear()

    def own_context(self, message: str | None = None, by: str | None = None) -> Context:
        """A context for the integration's own notify / TTS calls: those (and copies of their message for 15 s) are
        never notifications. `by` says what sent it, for the history."""
        c = Context()
        self._own.add(c.id)
        if len(self._own) > 200:
            self._own.pop()
        label = by or "Easy Alerts & Popups"
        self._own_by[c.id] = label
        while len(self._own_by) > 200:
            self._own_by.pop(next(iter(self._own_by)))
        if message:
            now = time.time()
            self._own_text = [x for x in self._own_text if now - x[1] < 15] + [(str(message), now, label)]
        return c

    def _own_message(self, message: str) -> bool:
        now = time.time()
        return any(m == message and now - t < 15 for m, t, _b in self._own_text)

    def _own_label(self, ctx: Context | None, message: Any = None) -> str:
        if ctx:
            for k in (ctx.id, ctx.parent_id):
                if k and k in self._own_by:
                    return self._own_by[k]
        now = time.time()
        return next((b for m, t, b in self._own_text if m == _s(message) and now - t < 15), "Easy Alerts & Popups")

    def _log(self, ctx: Context | None, *, command: bool = False, **e: Any) -> None:
        cid, pid = (ctx.id, ctx.parent_id) if ctx else (None, None)
        entry = {"t": round(time.time(), 1), "run": (cid or "")[-8:], "sent_by": self._senders(cid, pid),
                 **{k: v for k, v in e.items() if v not in (None, "", [])}}
        self.log.appendleft(entry)
        if self.sink and not command and not self._replaying:
            h = {k: v for k, v in entry.items() if k != "id"}
            if e.get("id"):
                h["notification"] = e["id"]
            if str(e.get("result") or "").startswith("ignored: sent by Easy Alerts"):
                h["by_us"] = self._own_label(ctx, e.get("message"))
                h["result"] = "sent by Easy Alerts & Popups"
            try:
                self.sink(h)
            except Exception:  # noqa: BLE001 - the history is a record; the notification still counts
                _LOGGER.exception("Easy Alerts & Popups: couldn't add to the notification history")

    # ── Events ────────────────────────────────────────────────────────────────────────────────────────────
    def _note_context(self, ctx: Context | None, entity_id: str | None) -> None:
        if not ctx or not ctx.id:
            return
        c = self._ctx.setdefault(ctx.id, {"senders": set(), "parent": ctx.parent_id, "at": time.time()})
        if entity_id:
            c["senders"].add(entity_id)

    def _senders(self, ctx_id: str | None, parent_id: str | None) -> list[str]:
        out: list[str] = []
        cur, hops, seen = ctx_id, 0, set()
        while cur and hops < 6 and cur not in seen:
            hops += 1
            seen.add(cur)
            c = self._ctx.get(cur)
            if not c:
                cur = parent_id if hops == 1 else None
                continue
            for s in sorted(c["senders"]):
                if s not in out:
                    out.append(s)
            cur = c["parent"] or (parent_id if hops == 1 else None)
        return out

    def _mine(self, ctx: Context | None, message: str | None = None) -> bool:
        if message is not None and self._own_message(_s(message)):
            return True
        return bool(ctx and (ctx.id in self._own or (ctx.parent_id and ctx.parent_id in self._own)))

    @callback
    def _on_persistent(self, update_type: Any, notifications: dict[str, Any]) -> None:
        kind = str(getattr(update_type, "value", update_type))
        self._replaying = kind == "current"  # what's in the bell at start: not new sends
        if kind == "current":
            self._persistent = {}
        for nid, n in (notifications or {}).items():
            if kind == "removed":
                self._persistent.pop(nid, None)
                continue
            if nid in self._own_ids or "msg:" + _s(n.get("message")) in self._own_ids or self._own_message(_s(n.get("message"))):
                continue  # one of our own pushes, ended up in the bell
            prev = self._persistent.get(nid)
            ctx = prev.get("ctx") if prev else None
            if not ctx:
                for i, p in enumerate(self._pending_persistent):
                    if (p["nid"] and p["nid"] == nid) or (not p["nid"] and p["message"] == _s(n.get("message"))):
                        ctx = p["ctx"]
                        del self._pending_persistent[i]
                        break
            created = n.get("created_at")
            if prev is None:
                cid = ctx.id if ctx else None
                run = next((x for x in self._items if cid and (x["ctx"] == cid or x["parent"] == cid or (ctx.parent_id and x["ctx"] == ctx.parent_id))), None)
                self._log(ctx, kind="persistent", id=f"notification.persistent_{_slug(nid)}", title=_s(n.get("title")),
                          message=_s(n.get("message")), result=(
                              f"new (the bell), though the same run sent notification.{run['id']} to a phone: shown "
                              "separately unless the rule set has 'One alert per automation run'") if run else "new (the bell)")
            self._persistent[nid] = {"title": _s(n.get("title")), "message": _s(n.get("message")), "ctx": ctx,
                                     "created_at": created.isoformat() if hasattr(created, "isoformat") else (created or _iso(time.time()))}
        self._replaying = False
        self._on_change()

    @callback
    def _on_event(self, ev: Event) -> None:
        t = ev.event_type
        if t in ("automation_triggered", "script_started"):
            self._note_context(ev.context, ev.data.get("entity_id"))
            return
        d = ev.data or {}
        data = d.get("service_data") or {}
        ctx = ev.context
        dom, svc = d.get("domain"), _s(d.get("service"))
        if dom == "persistent_notification" and svc == "create":
            if self._mine(ctx, data.get("message")):
                self._own_ids.add(_s(data.get("notification_id")) or "msg:" + _s(data.get("message")))
                self._log(ctx, kind="persistent", title=_s(data.get("title")), message=_s(data.get("message")),
                          result="ignored: sent by Easy Alerts & Popups itself")
            else:
                self._pending_persistent.append({"ctx": ctx, "nid": _s(data["notification_id"]) if data.get("notification_id") else None,
                                                 "message": _s(data.get("message")), "at": time.time()})
            return
        if dom in ("tts", "media_player"):
            self._on_speech(ctx, dom, svc, data, d.get("target") or {})
            return
        if dom != "notify":
            return
        speech = isinstance(data.get("data"), dict) and _s(data["data"].get("type")).lower() in ("tts", "announce")
        if self._mine(ctx, data.get("message")):
            self._log(ctx, kind="speech" if speech else "notify", to=[f"notify.{svc}"], title=_s(data.get("title")),
                      message=_s(data.get("message")), result="ignored: sent by Easy Alerts & Popups itself")
            return
        if speech:  # an announcement through a notify action (Alexa Media, …): spoken, not a notification
            self._log(ctx, kind="speech", to=[f"notify.{svc}"], message=_s(data.get("message")), result="spoken")
            return
        if svc == "persistent_notification":
            self._pending_persistent.append({"ctx": ctx, "nid": None, "message": _s(data.get("message")), "at": time.time()})
            return
        if svc == "send_message":
            target = data.get("entity_id") or (d.get("target") or {}).get("entity_id")
            dest = [str(x) for x in (target if isinstance(target, list) else [target]) if x]
            if not dest:
                return
        else:
            dest = [f"notify.{svc}"]
        title, message = _s(data.get("title")), _s(data.get("message"))
        now = ev.time_fired.timestamp() if ev.time_fired else time.time()
        tag = _s((data.get("data") or {}).get("tag")) if isinstance(data.get("data"), dict) and (data.get("data") or {}).get("tag") is not None else ""
        if is_companion_command(message):
            self._log(ctx, command=True, kind="notify", to=dest, message=message, tag=tag, result="a phone command, not a notification")
            if message.strip() == "clear_notification" and tag:
                keep = []
                for n in self._items:
                    if n["tag"] != tag:
                        keep.append(n)
                        continue
                    left = [x for x in n["dest"] if x not in dest]
                    if left and len(left) < len(n["dest"]):
                        n["dest"] = left
                        keep.append(n)
                self._items = keep
                self._on_change()
            return
        cid, pid = ctx.id if ctx else None, ctx.parent_id if ctx else None
        replaced: list[str] = []
        if tag:  # the same tag to the same phone replaces it (as the phone does)
            replaced = [n["id"] for n in self._items if n["tag"] == tag and n["ctx"] != cid and any(x in dest for x in n["dest"])]
            self._items = [n for n in self._items if n["id"] not in replaced]

        def related(n: dict) -> bool:
            return bool(cid) and (n["ctx"] == cid or (pid and (n["ctx"] == pid or n["parent"] == pid)) or (n["parent"] and n["parent"] == cid))

        def same_text(n: dict) -> bool:
            return n["title"] == title and n["message"] == message and n["tag"] == tag and abs(now - n["at"]) < MERGE_WINDOW_S

        same = next((n for n in self._items if same_text(n) and related(n)), None)
        base = {"kind": "notify", "to": dest, "title": title, "message": message, "tag": tag}
        if same:
            for x in dest:
                if x not in same["dest"]:
                    same["dest"].append(x)
            self._log(ctx, **base, id=f"notification.{same['id']}", result="merged: the same text in the same run (one alert)")
        else:
            self._seq += 1
            item = {"id": f"{_slug(dest[0].removeprefix('notify.'))}_{self._seq}", "ctx": cid, "parent": pid,
                    "title": title, "message": message, "tag": tag, "dest": dest, "at": now, "dups": [], "dup_of": None}
            first = next((n for n in self._items if not n["dup_of"] and same_text(n)), None)
            if first:
                item["dup_of"] = first["id"]
                first["dups"].append(item["id"])
            self._items.append(item)
            run = next((n for n in self._items if n is not item and related(n)), None)
            why = (f"a copy of notification.{first['id']} (same text from another run, within {MERGE_WINDOW_S} s): rule sets "
                   "show it once unless 'One alert per notification' is off") if first else (
                f"new, though the same run sent notification.{run['id']} with other text: shown separately unless the "
                "rule set has 'One alert per automation run'") if run else "new"
            if replaced:
                why += f"; replaced {', '.join('notification.' + r for r in replaced)} (same tag, same phone)"
            self._log(ctx, **base, id=f"notification.{item['id']}", result=why)
        self._prune()
        self._on_change()

    def _on_speech(self, ctx: Context | None, dom: str, svc: str, data: dict, target: dict) -> None:
        """A spoken notification (tts.*, an announcement): kept in the log and history; never a notification."""
        def ids(v: Any) -> list[str]:
            return [str(x) for x in (v if isinstance(v, list) else [v]) if x]

        if dom == "tts" and (svc in ("speak", "say") or svc.endswith("_say")):
            to, msg = ids(data.get("media_player_entity_id") or target.get("entity_id") or data.get("entity_id")), data.get("message")
        elif dom == "media_player" and svc == "play_media" and (data.get("announce") or (data.get("extra") or {}).get("announce")
                                                                 if isinstance(data.get("extra") or {}, dict) else False):
            to, msg = ids(target.get("entity_id") or data.get("entity_id")), data.get("media_content_id")
        else:
            return
        own = self._mine(ctx, msg)
        self._log(ctx, kind="speech", to=to, message=_s(msg),
                  result="ignored: sent by Easy Alerts & Popups itself" if own else "spoken")

    @callback
    def _prune(self) -> bool:
        now = time.time()
        before = len(self._items)
        self._items = [n for n in self._items if n["at"] >= now - self.retention_s][-MAX_ITEMS:]
        self._pending_persistent = [p for p in self._pending_persistent if now - p["at"] < MERGE_WINDOW_S]
        for k in [k for k, c in self._ctx.items() if now - c["at"] > CTX_TTL_S]:
            self._ctx.pop(k, None)
        return len(self._items) != before

    @callback
    def dismiss(self, entity_id: str) -> None:
        """A notify notification dismissed on a screen: gone (with its duplicates). Persistent ones the screen
        dismisses in Home Assistant itself."""
        es = self.entries().get(entity_id)
        if not es:
            return
        gone = {entity_id, *(es["attributes"].get("duplicates") or [])}
        self._items = [n for n in self._items if f"notification.{n['id']}" not in gone]
        self._on_change()

    # ── The entries ───────────────────────────────────────────────────────────────────────────────────────
    def entries(self, names: Callable[[str], str] | None = None) -> dict[str, dict[str, Any]]:
        """{notification.<id>: {entity_id, state, attributes, last_changed}} as the card builds them, with the
        all_sent_* lists and display names (names: entity / destination id → its name)."""
        self._prune()
        out: dict[str, dict[str, Any]] = {}
        for nid, n in self._persistent.items():
            eid = f"notification.persistent_{_slug(nid)}"
            ctx = n.get("ctx")
            out[eid] = {"entity_id": eid, "state": "active", "last_changed": n["created_at"], "last_updated": n["created_at"],
                        "attributes": {"friendly_name": n["title"] or n["message"] or "Notification", "title": n["title"],
                                       "message": n["message"], "notification_type": "persistent", "tag": "",
                                       "sent_by": self._senders(ctx.id, ctx.parent_id) if ctx else [], "sent_to": ["persistent"],
                                       "context_id": ctx.id if ctx else None, "notification_id": nid,
                                       "created_at": n["created_at"], "icon": "mdi:bell"}}
        ids = {n["id"] for n in self._items}
        for n in self._items:
            eid = f"notification.{n['id']}"
            at = _iso(n["at"])
            out[eid] = {"entity_id": eid, "state": "active", "last_changed": at, "last_updated": at,
                        "attributes": {"friendly_name": n["title"] or n["message"] or n["dest"][0], "title": n["title"],
                                       "message": n["message"], "notification_type": "notify", "tag": n["tag"],
                                       "sent_by": self._senders(n["ctx"], n["parent"]), "sent_to": list(n["dest"]),
                                       "context_id": n["ctx"], "created_at": at, "icon": "mdi:message-badge",
                                       "duplicate_of": f"notification.{n['dup_of']}" if n["dup_of"] in ids else None,
                                       "duplicates": [f"notification.{d}" for d in n["dups"] if d in ids]}}
        # run_earlier: the notifications the same automation / script run sent before this one (One alert per run)
        runs = []
        for eid, es in out.items():
            cid = es["attributes"].get("context_id")
            par = next((n["parent"] for n in self._items if f"notification.{n['id']}" == eid), None)
            if par is None and eid.startswith("notification.persistent_"):
                c = (self._persistent.get(es["attributes"].get("notification_id") or "") or {}).get("ctx")
                par = c.parent_id if c else None
            runs.append((es["last_changed"], eid, cid, par))
        runs.sort()
        for i, (_t, eid, cid, par) in enumerate(runs):
            if not cid:
                continue
            before = [e2 for (_t2, e2, c2, p2) in runs[:i]
                      if c2 and (c2 == cid or (par and (c2 == par or p2 == par)) or (p2 and p2 == cid))]
            if before:
                out[eid]["attributes"]["run_earlier"] = before
        nm = names or (lambda x: x)
        for es in out.values():
            a = es["attributes"]
            dups = [out[d] for d in a.get("duplicates") or [] if d in out]
            a["all_sent_to"] = list(dict.fromkeys([*a["sent_to"], *[x for d in dups for x in d["attributes"]["sent_to"]]]))
            a["all_sent_by"] = list(dict.fromkeys([*a["sent_by"], *[x for d in dups for x in d["attributes"]["sent_by"]]]))
            for k in ("sent_by", "sent_to", "all_sent_by", "all_sent_to"):
                a[f"{k}_names"] = [nm(x) for x in a[k]]
        return out
