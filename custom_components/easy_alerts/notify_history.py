"""Every notification sent, of every kind, kept across restarts (the Notifications tab's Sent view).

Entries come from:
- notify_tracker: every notify call, bell (persistent) notification and spoken one Home Assistant saw, with the
  automations and scripts its run went through (`sent_by`) and what became of it (`result`). Easy Alerts' own sends
  are kept too, marked `by_us` (they still never count toward rule sets).
- the hub: popups and banners sent with easy_alerts.show, closed, acknowledged, snoozed; and setup changes.
- the matcher: each alert that started (its banner went to the screens).

Each send is matched to the automation or script call that made it when it's added (notify_inventory.match), so the
Sources view can say when each call last sent and how often, and which sends came from somewhere unknown.

Kept in .storage/easy_alerts_history: the last `history_days` days (30) and at most `history_max` entries (5,000),
saved at most every 30 s. `history_text: false` keeps titles only.
"""

from __future__ import annotations

from collections.abc import Callable
import time
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

STORE_KEY = "easy_alerts_history"
STORE_VERSION = 1
DEFAULT_DAYS = 30
DEFAULT_MAX = 5000
SAVE_DELAY = 30
SENDS = ("notify", "persistent", "speech", "show", "alert", "test")


class NotifyHistory:
    def __init__(self, hass: HomeAssistant, settings: Callable[[], dict[str, Any]]) -> None:
        self.hass = hass
        self._settings = settings
        self.items: list[dict[str, Any]] = []  # newest first
        self._seq = 0
        self._store: Store | None = None
        self.matcher: Callable[[dict[str, Any]], dict[str, str] | None] | None = None  # set by the hub

    async def async_load(self, seed: list[dict[str, Any]] | None = None) -> None:
        self._store = Store(self.hass, STORE_VERSION, STORE_KEY)
        early = self.items  # added while loading (a migration's line): kept, newest first
        data = await self._store.async_load()
        if isinstance(data, dict) and isinstance(data.get("items"), list):
            loaded = [e for e in data["items"] if isinstance(e, dict)]
            self._seq = max(int(data.get("seq") or 0), len(loaded))
            for e in reversed(early):
                self._seq += 1
                e["n"] = self._seq
            self.items = early + loaded
        elif seed:  # the first start with this history: the popups' history so far
            self.items = []
            for e in reversed(seed):
                self._seq += 1
                h = {**e, "n": self._seq, "t": float(e.get("t") or 0)}
                if h.get("kind") == "show":
                    h["to"] = [*(h.get("targets") or []), *(f"notify.{p}" for p in h.get("phones") or [])] or ["every screen"]
                self.items.insert(0, h)
            self._save(1)
        self._prune()

    # ── Settings ──────────────────────────────────────────────────────────────────────────────────────────
    def _num(self, key: str, default: int, lo: int, hi: int) -> int:
        try:
            return min(hi, max(lo, int(float(self._settings().get(key) or default))))
        except (TypeError, ValueError):
            return default

    @property
    def days(self) -> int:
        return self._num("history_days", DEFAULT_DAYS, 1, 365)

    @property
    def max_items(self) -> int:
        return self._num("history_max", DEFAULT_MAX, 100, 50000)

    @property
    def keep_text(self) -> bool:
        return self._settings().get("history_text") is not False

    # ── Adding ────────────────────────────────────────────────────────────────────────────────────────────
    @callback
    def add(self, entry: dict[str, Any]) -> dict[str, Any]:
        e = {k: v for k, v in entry.items() if v not in (None, "", [], {})}
        e.setdefault("t", round(time.time(), 1))
        self._seq += 1
        e["n"] = self._seq
        if not self.keep_text:
            e.pop("message", None)
        if self.matcher and e.get("kind") in ("notify", "persistent", "speech", "show") and not e.get("by_us") and "source" not in e:
            try:
                src = self.matcher(e)
            except Exception:  # noqa: BLE001 - kept without its source
                src = None
            if src:
                e["source"] = src
        self.items.insert(0, e)
        self._prune()
        self._save()
        return e

    @callback
    def _prune(self) -> None:
        cutoff = time.time() - self.days * 86400
        if self.items and (len(self.items) > self.max_items or (self.items[-1].get("t") or 0) < cutoff):
            self.items = [e for e in self.items[: self.max_items] if (e.get("t") or 0) >= cutoff]

    @callback
    def clear(self) -> None:
        self.items.clear()
        self._save(1)

    @callback
    def _save(self, delay: float = SAVE_DELAY) -> None:
        if self._store:
            self._store.async_delay_save(lambda: {"seq": self._seq, "items": self.items}, delay)

    # ── Reading ───────────────────────────────────────────────────────────────────────────────────────────
    @callback
    def query(self, *, kinds: list[str] | None = None, recipient: str | list[str] | None = None, source: str | None = None,
              unknown: bool = False, since: float | None = None, search: str | None = None, sends_only: bool = False,
              offset: int = 0, limit: int = 50) -> dict[str, Any]:
        q = (search or "").strip().lower()
        want = set([recipient] if isinstance(recipient, str) else recipient or [])

        def ok(e: dict[str, Any]) -> bool:
            k = e.get("kind")
            if sends_only and k not in SENDS:
                return False
            if kinds and k not in kinds and not ("own" in kinds and e.get("by_us")) \
                    and not ("test" in kinds and e.get("by_us") == "test send"):
                return False
            if since and (e.get("t") or 0) < since:
                return False
            if want and not want & {*(e.get("to") or []), *(e.get("targets") or []), *(f"notify.{p}" for p in e.get("phones") or [])}:
                return False
            if source and source not in (e.get("sent_by") or []) and (e.get("source") or {}).get("entity_id") != source:
                return False
            if unknown and (e.get("source") or e.get("by_us") or k not in ("notify", "persistent", "speech")):
                return False
            if q and q not in " ".join(str(e.get(f) or "") for f in ("title", "message", "popup_id", "alert", "by_us")).lower() \
                    and not any(q in str(x).lower() for x in [*(e.get("to") or []), *(e.get("sent_by") or [])]):
                return False
            return True

        hits = [e for e in self.items if ok(e)]
        return {"total": len(hits), "items": hits[offset: offset + limit], "kept": len(self.items),
                "days": self.days, "max": self.max_items, "text": self.keep_text}

    @callback
    def stats(self) -> dict[tuple[str, str], dict[str, Any]]:
        """Per call (source entity, path): when it last sent and how often in the last 24 h / 7 d / 30 d."""
        now = time.time()
        out: dict[tuple[str, str], dict[str, Any]] = {}
        for e in self.items:
            s = e.get("source")
            if not s:
                continue
            k = (s.get("entity_id") or "", s.get("path") or "")
            st = out.setdefault(k, {"last": 0, "d1": 0, "d7": 0, "d30": 0})
            t = e.get("t") or 0
            st["last"] = max(st["last"], t)
            for key, days in (("d1", 1), ("d7", 7), ("d30", 30)):
                if t >= now - days * 86400:
                    st[key] += 1
        return out

    @callback
    def summary(self) -> dict[str, Any]:
        day = time.time() - 86400
        sent_today = sum(1 for e in self.items if (e.get("t") or 0) >= day and e.get("kind") in SENDS)
        unknown = sum(1 for e in self.items if e.get("kind") in ("notify", "persistent", "speech")
                      and not e.get("source") and not e.get("by_us"))
        return {"sent_today": sent_today, "unknown": unknown, "kept": len(self.items)}
