"""The open screens (subscriptions) and the devices seen."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
import time
from typing import Any

from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.storage import Store

from .const import DEVICE_KEEP_DAYS, MAX_DEVICES, STORE_KEY, STORE_VERSION


@dataclass
class Screen:
    """One open page: its login and device, and how to send to it."""

    user_id: str
    user_name: str
    device_id: str
    device_name: str
    send: Callable[[dict[str, Any]], None]


def _norm(value: str) -> str:
    return str(value or "").strip().casefold()


@dataclass
class Hub:
    """Holds the open screens and routes messages to them."""

    hass: HomeAssistant
    enabled: bool = False
    screens: dict[int, Screen] = field(default_factory=dict)
    devices: dict[str, dict[str, Any]] = field(default_factory=dict)
    _next: int = 0
    _store: Store | None = None

    async def async_load(self) -> None:
        self._store = Store(self.hass, STORE_VERSION, STORE_KEY)
        data = await self._store.async_load() or {}
        cutoff = time.time() - DEVICE_KEEP_DAYS * 86400
        self.devices = {k: v for k, v in (data.get("devices") or {}).items() if v.get("last_seen", 0) >= cutoff}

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

        return remove

    @callback
    def _seen(self, s: Screen) -> None:
        if not s.device_id:
            return
        self.devices[s.device_id] = {"name": s.device_name, "user_id": s.user_id, "user": s.user_name,
                                     "last_seen": int(time.time())}
        if len(self.devices) > MAX_DEVICES:  # the oldest go first
            for k, _ in sorted(self.devices.items(), key=lambda kv: kv[1].get("last_seen", 0))[: len(self.devices) - MAX_DEVICES]:
                self.devices.pop(k, None)
        if self._store:
            self._store.async_delay_save(lambda: {"devices": self.devices}, 30)

    @staticmethod
    def matches(s: Screen, users: list[str], devices: list[str]) -> bool:
        """No targets: every screen. Otherwise a screen whose login or device is named (either matches)."""
        if not users and not devices:
            return True
        us = {_norm(u) for u in users}
        ds = {_norm(d) for d in devices}
        return bool((us & {_norm(s.user_id), _norm(s.user_name)}) or (ds & {_norm(s.device_id), _norm(s.device_name)}))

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

    def device_list(self) -> list[dict[str, Any]]:
        """Devices seen, newest first, with whether they're open now."""
        open_ids = {s.device_id for s in self.screens.values()}
        return sorted(({"id": k, **v, "open": k in open_ids} for k, v in self.devices.items()),
                      key=lambda d: -d.get("last_seen", 0))
