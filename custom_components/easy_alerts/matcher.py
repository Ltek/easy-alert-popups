"""Checks the profiles' alert rules in Home Assistant (engine.py) and sends the results to every screen.

Re-checked when a state changes (gathered into one pass every half second), once a minute (time and age rules,
registry changes) and when a profile changes. Screens get only what changed: {profile: {alert index: [entity ids]}},
None for an alert the screen checks itself (notification rule sets, templates, on_change).
"""

from __future__ import annotations

from datetime import timedelta
import logging
from typing import Any

from homeassistant.const import EVENT_STATE_CHANGED
from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback
from homeassistant.helpers.event import async_call_later, async_track_time_interval

from . import engine

_LOGGER = logging.getLogger(__name__)
DELAY = 0.5


class Matcher:
    def __init__(self, hass: HomeAssistant, hub: Any) -> None:
        self.hass, self.hub = hass, hub
        self.results: dict[str, dict[str, list[str] | None]] = {}
        self._unsubs: list[CALLBACK_TYPE] = []
        self._later: CALLBACK_TYPE | None = None

    @callback
    def start(self) -> None:
        self._unsubs.append(self.hass.bus.async_listen(EVENT_STATE_CHANGED, self._on_state))
        self._unsubs.append(async_track_time_interval(self.hass, lambda _now: self.check(), timedelta(minutes=1)))
        self.check()

    @callback
    def stop(self) -> None:
        for u in self._unsubs:
            u()
        self._unsubs.clear()
        if self._later:
            self._later()
            self._later = None

    @callback
    def _on_state(self, _event: Event) -> None:
        if self._later is None and self.hub.profiles:
            self._later = async_call_later(self.hass, DELAY, self._run_later)

    @callback
    def _run_later(self, _now: Any) -> None:
        self._later = None
        self.check()

    @callback
    def check(self) -> None:
        """Check every profile; tell the screens what changed."""
        if not self.hub.profiles:
            if self.results:
                self.results = {}
                self.hub.send({"type": "matches", "matches": {}, "full": True}, [], [])
            return
        try:
            world = engine.world_from_hass(self.hass)
        except Exception:  # noqa: BLE001 - the screens keep checking themselves
            _LOGGER.exception("Easy Alerts & Popups: couldn't read the states to check the alerts")
            return
        new: dict[str, dict[str, list[str] | None]] = {}
        for name, conf in self.hub.profiles.items():
            try:
                new[name] = engine.profile_matches(world, conf)
            except Exception:  # noqa: BLE001 - that profile: the screens check it themselves
                _LOGGER.exception("Easy Alerts & Popups: couldn't check profile %s", name)
        changed = {k: v for k, v in new.items() if self.results.get(k) != v}
        gone = [k for k in self.results if k not in new]
        self.results = new
        if changed or gone:
            self.hub.send({"type": "matches", "matches": changed, "gone": gone}, [], [])
