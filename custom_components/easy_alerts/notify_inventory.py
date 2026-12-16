"""Every notification that *can* be sent: found in every automation's and script's actions (the Notifications tab).

Read inside Home Assistant from the automation and script entities (`raw_config`, the same config HA's own editors
show). For a blueprint automation or script that config already has the blueprint's actions with the inputs filled in,
so its notifications are found too. UI-made ones (with an `id`, in automations.yaml / scripts.yaml) are marked "ui";
the rest "yaml"; blueprint ones "blueprint". Nothing here writes anything.

A notification is a call to notify.*, persistent_notification.create, a spoken one (tts.*, an announcement through
media_player.play_media) or easy_alerts.show. Phone commands (clear_notification, …) are not. A call to another script
links the two, so a script's notifications are listed under it and the automations that use it say so.
"""

from __future__ import annotations

from collections.abc import Callable
import logging
import re
import time
from typing import Any

from homeassistant.core import CALLBACK_TYPE, Event, HomeAssistant, callback

from .notify_tracker import is_companion_command

_LOGGER = logging.getLogger(__name__)
_TPL = re.compile(r"\{\{.*?\}\}|\{%.*?%\}|\{#.*?#\}", re.S)
_SPEECH_SERVICES = ("speak", "say")
MAX_DEPTH = 40


def _has_tpl(v: Any) -> bool:
    if isinstance(v, str):
        return "{{" in v or "{%" in v
    if isinstance(v, list):
        return any(_has_tpl(x) for x in v)
    if isinstance(v, dict):
        return any(_has_tpl(x) for x in v.values())
    return False


def _list(v: Any) -> list[str]:
    if v is None or v == "":
        return []
    if isinstance(v, (list, tuple, set)):
        return [str(x) for x in v if x not in (None, "")]
    return [str(v)]


def _text(v: Any) -> str:
    return "" if v is None else v if isinstance(v, str) else str(v)


def _service(step: dict) -> str:
    return _text(step.get("action") or step.get("service") or step.get("service_template"))


def classify(service: str, data: dict, target: dict) -> dict[str, Any] | None:
    """One action call → what kind of notification it is and who it reaches, or None (not a notification)."""
    s = service.strip().lower()
    if "." not in s:
        return None
    dom, svc = s.split(".", 1)
    msg = data.get("message")
    if dom == "notify":
        if is_companion_command(msg):
            return None
        if svc == "persistent_notification":
            return {"type": "persistent", "to": ["the bell"]}
        if svc == "send_message":
            return {"type": "notify", "to": _list(target.get("entity_id") or data.get("entity_id"))}
        speech = isinstance(data.get("data"), dict) and str(data["data"].get("type") or "").lower() in ("tts", "announce")
        return {"type": "speech" if speech else "phone" if svc.startswith("mobile_app_") else "notify", "to": [s]}
    if s == "persistent_notification.create":
        return {"type": "persistent", "to": ["the bell"]}
    if dom == "tts" and (svc in _SPEECH_SERVICES or svc.endswith("_say")):
        return {"type": "speech", "to": _list(data.get("media_player_entity_id") or target.get("entity_id") or data.get("entity_id"))}
    if s == "media_player.play_media":
        extra = data.get("extra") if isinstance(data.get("extra"), dict) else {}
        if data.get("announce") or extra.get("announce"):
            return {"type": "speech", "to": _list(target.get("entity_id") or data.get("entity_id"))}
        return None
    if dom == "easy_alerts" and svc in ("show", "announce"):
        to = [*_list(data.get("targets")), *_list(data.get("users")), *_list(data.get("devices")),
              *(f"notify.{p.removeprefix('notify.')}" for p in _list(data.get("phones")))]
        return {"type": "easy_alerts", "to": to or ["every screen"]}
    return None


def _scripts_called(service: str, data: dict, target: dict) -> list[str]:
    s = service.strip().lower()
    if s in ("script.turn_on", "script.toggle"):
        return [x for x in _list(target.get("entity_id") or data.get("entity_id")) if x.startswith("script.")]
    if s.startswith("script.") and s not in ("script.reload", "script.turn_off"):
        return [s]
    return []


def find_calls(actions: Any, path: str = "actions") -> tuple[list[dict[str, Any]], list[str]]:
    """Walk an action list (to any depth) → (the notification calls, the scripts it calls)."""
    calls: list[dict[str, Any]] = []
    scripts: list[str] = []

    def walk(node: Any, p: str, enabled: bool, depth: int) -> None:
        if depth > MAX_DEPTH:
            return
        if isinstance(node, list):
            for i, x in enumerate(node):
                walk(x, f"{p}.{i}", enabled, depth + 1)
            return
        if not isinstance(node, dict):
            return
        on = enabled and node.get("enabled") is not False
        svc = _service(node)
        if svc:
            data = node.get("data") if isinstance(node.get("data"), dict) else {}
            if not data and isinstance(node.get("data_template"), dict):
                data = node["data_template"]
            target = node.get("target") if isinstance(node.get("target"), dict) else {}
            if node.get("entity_id") and "entity_id" not in target:
                target = {**target, "entity_id": node["entity_id"]}
            templated = _has_tpl(svc)
            kind = classify(svc, data, target) if not templated else {"type": "notify", "to": []}
            if templated and "notify" not in svc:
                kind = None  # a templated action that isn't plainly a notify one: not counted
            if kind:
                calls.append({"path": p, "action": svc, **kind, "title": _text(data.get("title")),
                              "message": _text(data.get("message") if "message" in data else data.get("media_content_id", "")),
                              "data": data.get("data") if isinstance(data.get("data"), dict) else None,
                              "templated": templated or _has_tpl(target) or _has_tpl(data.get("target")),
                              "enabled": on, "_raw": {"data": data, "target": target},
                              **({k: _text(data[k]) for k in ("popup", "style", "banner") if data.get(k)} if kind["type"] == "easy_alerts" else {})})
            for sc in _scripts_called(svc, data, target):
                if sc not in scripts:
                    scripts.append(sc)
        for key in ("sequence", "then", "else", "default", "parallel"):
            if key in node:
                walk(node[key], f"{p}.{key}", on, depth + 1)
        if isinstance(node.get("choose"), list):
            for i, opt in enumerate(node["choose"]):
                if isinstance(opt, dict):
                    walk(opt.get("sequence"), f"{p}.choose.{i}.sequence", on, depth + 1)
        elif isinstance(node.get("choose"), dict):
            walk(node["choose"].get("sequence"), f"{p}.choose.0.sequence", on, depth + 1)
        if isinstance(node.get("repeat"), dict):
            walk(node["repeat"].get("sequence"), f"{p}.repeat.sequence", on, depth + 1)

    walk(actions, path, True, 0)
    return calls, scripts


def _component(hass: HomeAssistant, domain: str) -> Any:
    """The automation / script EntityComponent (HA keeps it in hass.data under its domain)."""
    comp = hass.data.get(domain)
    if comp is not None and hasattr(comp, "entities"):
        return comp
    return None


def read_sources(hass: HomeAssistant, ui_ids: dict[str, set[str]] | None = None) -> list[dict[str, Any]]:
    """Every automation and script with its notification calls (and the scripts it calls)."""
    out: list[dict[str, Any]] = []
    ui_ids = ui_ids or {}
    for domain, key in (("automation", "actions"), ("script", "sequence")):
        comp = _component(hass, domain)
        if comp is None:
            continue
        for ent in list(comp.entities):
            raw = getattr(ent, "raw_config", None)
            if not isinstance(raw, dict):
                continue
            acts = raw.get(key) if key in raw else raw.get("action" if domain == "automation" else "sequence")
            calls, scripts = find_calls(acts, key)
            if domain == "automation":
                bp = getattr(ent, "referenced_blueprint", None)
                cid = _text(raw.get("id"))
            else:
                bp = getattr(ent, "referenced_blueprint", None)
                cid = ent.entity_id.split(".", 1)[1]
            known = ui_ids.get(domain)
            ui = (cid in known) if known is not None else bool(raw.get("id") if domain == "automation" else getattr(ent, "unique_id", None))
            st = hass.states.get(ent.entity_id)
            out.append({
                "entity_id": ent.entity_id, "domain": domain,
                "name": _text(raw.get("alias")) or (st.attributes.get("friendly_name") if st else None) or ent.entity_id,
                "kind": "blueprint" if bp else "ui" if ui and cid else "yaml",
                "blueprint": bp, "id": cid or None,
                "on": (st.state == "on") if (st and domain == "automation") else True,
                "calls": calls, "scripts": scripts,
            })
    return out


def link(sources: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Fill each script's used_by, and each source's via: the notifying scripts it calls (to any depth)."""
    by = {s["entity_id"]: s for s in sources}
    for s in sources:
        s["used_by"] = []
    for s in sources:
        for sc in s["scripts"]:
            if sc in by and s["entity_id"] not in by[sc]["used_by"]:
                by[sc]["used_by"].append(s["entity_id"])

    def notifying(sid: str, seen: set[str]) -> list[str]:
        res: list[str] = []
        for sc in (by.get(sid) or {}).get("scripts") or []:
            if sc in seen or sc not in by:
                continue
            seen.add(sc)
            if by[sc]["calls"]:
                res.append(sc)
            res += [x for x in notifying(sc, seen) if x not in res]
        return res

    for s in sources:
        s["via"] = notifying(s["entity_id"], {s["entity_id"]})
    return sources


def _tpl_regex(text: str) -> re.Pattern[str] | None:
    """A call's text as a pattern: templates match anything."""
    if not text:
        return None
    parts = _TPL.split(text)
    try:
        return re.compile("^" + ".*".join(re.escape(p.strip()) for p in parts) + "$", re.S)
    except re.error:
        return None


def _call_fits(call: dict[str, Any], entry: dict[str, Any]) -> bool:
    kind, to = entry.get("kind"), entry.get("to") or []
    t = call["type"]
    if kind == "persistent":
        return t == "persistent"
    if kind == "speech":
        return t == "speech" and (call["templated"] or not to or not call["to"] or bool(set(call["to"]) & set(to)))
    if kind == "show":
        return t == "easy_alerts"
    if kind == "notify":
        if t not in ("notify", "phone", "speech"):
            return False
        if call["templated"] or not call["to"]:
            return True
        return bool(set(call["to"]) & set(to))
    return False


def match(sources: list[dict[str, Any]], entry: dict[str, Any]) -> dict[str, str] | None:
    """The call that sent a logged notification: the sources its run went through, then the action and recipients,
    then (if two still fit) the text. None: from somewhere else (Node-RED, an integration, Developer tools…)."""
    sent_by = entry.get("sent_by") or []
    if not sent_by:
        return None
    by = {s["entity_id"]: s for s in sources}
    cands = [(sid, c) for sid in sent_by if sid in by for c in by[sid]["calls"] if c["enabled"] and _call_fits(c, entry)]
    if not cands:
        return None
    if len(cands) > 1:
        def score(sc: tuple[str, dict]) -> int:
            c = sc[1]
            n = 0
            for field in ("message", "title"):
                rx = _tpl_regex(c.get(field) or "")
                got = _text(entry.get(field))
                if rx is not None and rx.match(got.strip()):
                    n += 2 if not _has_tpl(c.get(field)) else 1
            return n
        cands.sort(key=score, reverse=True)
    sid, c = cands[0]
    return {"entity_id": sid, "path": c["path"]}


def _read_ui_ids(automations_path: str, scripts_path: str) -> dict[str, set[str]]:
    """The ids in automations.yaml and the keys of scripts.yaml: what HA's editors can save (not packages / other
    YAML files). Read in the executor; a file that can't be read just leaves the guess from the id."""
    from homeassistant.util.yaml import loader  # noqa: PLC0415

    res: dict[str, set[str]] = {}
    for domain, p in (("automation", automations_path), ("script", scripts_path)):
        try:
            data = loader.load_yaml(p)
        except FileNotFoundError:
            res[domain] = set()
            continue
        except Exception:  # noqa: BLE001 - !secret etc.: fall back to the id
            continue
        if domain == "automation" and isinstance(data, list):
            res[domain] = {str(a.get("id")) for a in data if isinstance(a, dict) and a.get("id") is not None}
        elif domain == "script" and isinstance(data, dict):
            res[domain] = {str(k) for k in data}
        else:
            res[domain] = set()
    return res


class Inventory:
    """The sources, read when asked and kept until automations or scripts reload."""

    def __init__(self, hass: HomeAssistant, on_change: Callable[[], None] | None = None) -> None:
        self.hass = hass
        self._on_change = on_change
        self._sources: list[dict[str, Any]] | None = None
        self._ui_ids: dict[str, set[str]] | None = None
        self.read_at = 0.0
        self._unsubs: list[CALLBACK_TYPE] = []

    @callback
    def start(self) -> None:
        for ev in ("automation_reloaded", "script_reloaded", "homeassistant_started"):
            self._unsubs.append(self.hass.bus.async_listen(ev, self._stale))

    @callback
    def stop(self) -> None:
        for u in self._unsubs:
            u()
        self._unsubs.clear()

    @callback
    def _stale(self, _ev: Event | None = None) -> None:
        self._sources, self._ui_ids = None, None
        self.hass.async_create_task(self.async_refresh_files())
        if self._on_change:
            self._on_change()

    async def async_refresh_files(self) -> None:
        """Which ones the UI made (read from the files once per reload)."""
        if self._ui_ids is None:
            from homeassistant.config import AUTOMATION_CONFIG_PATH, SCRIPT_CONFIG_PATH  # noqa: PLC0415

            self._ui_ids = await self.hass.async_add_executor_job(
                _read_ui_ids, self.hass.config.path(AUTOMATION_CONFIG_PATH), self.hass.config.path(SCRIPT_CONFIG_PATH))
            self._sources = None

    @callback
    def sources(self) -> list[dict[str, Any]]:
        if self._sources is None:
            try:
                self._sources = link(read_sources(self.hass, self._ui_ids))
            except Exception:  # noqa: BLE001 - HA changed how it keeps configs: the tab says so, nothing else breaks
                _LOGGER.exception("Easy Alerts & Popups: couldn't read the automations' and scripts' notifications")
                self._sources = []
            self.read_at = time.time()
        return self._sources

    @callback
    def find(self, entity_id: str, path: str) -> dict[str, Any] | None:
        s = next((x for x in self.sources() if x["entity_id"] == entity_id), None)
        return next((c for c in (s or {}).get("calls") or [] if c["path"] == path), None)
