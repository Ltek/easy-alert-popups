"""The Status tab: gaps and problems in what's set up, worked out from the hub, Home Assistant's states and actions,
and the automations' and scripts' easy_alerts calls (notify_inventory).

Each finding: {level, kind, key, name, text, tab}. level "problem": something points at what isn't there (a popup, a
style, a rule set, an entity, a phone), so it can't work. "gap": set up but not reaching anything (an alert in no
target, a popup nothing opens, a target with no alerts or nobody).
"""

from __future__ import annotations

from typing import Any

from homeassistant.core import HomeAssistant

from .design_meta import DESIGN_PRIORITY
from .matcher import THEME_CATEGORY


def _style_ok(hub: Any, name: str) -> bool:
    n = name.strip().casefold()
    if any(k.casefold() == n for k in (*hub.styles, *hub.banners)):
        return True
    return n in THEME_CATEGORY or n in DESIGN_PRIORITY or n.removeprefix("d:") in DESIGN_PRIORITY


def _service_ok(hass: HomeAssistant, svc: str) -> bool:
    s = str(svc).removeprefix("notify.")
    return hass.services.has_service("notify", s)


def _tpl(v: Any) -> bool:
    return isinstance(v, str) and ("{{" in v or "{%" in v)


def check(hass: HomeAssistant, hub: Any) -> list[dict[str, Any]]:
    out: list[dict[str, Any]] = []

    def add(level: str, kind: str, key: str, name: str, text: str, tab: str) -> None:
        out.append({"level": level, "kind": kind, "key": key, "name": name, "text": text, "tab": tab})

    in_target: set[str] = set()
    for t in hub.targets.values():
        in_target.update(hub.target_ids(t))
    rule_sets = {str(r.get("id")) for r in hub.rule_sets}
    named = {k.casefold(): k for k in hub.named}
    used_popups: set[str] = set()
    # ── Alerts
    for aid, a in hub.alerts.items():
        nm = str(a.get("name") or a.get("message") or aid)
        off = a.get("enabled") is False
        if a.get("popup"):
            p = str(a["popup"]).strip().casefold()
            if p in named:
                used_popups.add(named[p])
            else:
                add("problem", "alert", aid, nm, f"Shows the popup “{a['popup']}”, which doesn't exist (any more).", "alerts")
        if a.get("style") and not _style_ok(hub, str(a["style"])):
            add("problem", "alert", aid, nm, f"Uses the style “{a['style']}”, which doesn't exist: it gets the default look.", "alerts")
        if a.get("rule_set") and str(a["rule_set"]) not in rule_sets:
            add("problem", "alert", aid, nm, f"Uses the rule set “{a['rule_set']}”, which doesn't exist, so it never matches.", "alerts")
        ent = a.get("entity")
        if ent and not a.get("rule_set") and not _tpl(ent) and not str(ent).startswith("notification.") \
                and hass.states.get(str(ent)) is None:
            add("problem", "alert", aid, nm, f"Watches {ent}, which Home Assistant doesn't have.", "alerts")
        if not ent and not a.get("rule_set"):
            add("problem", "alert", aid, nm, "Watches nothing: give it an entity or a rule set.", "alerts")
        if aid not in in_target and not off:
            add("gap", "alert", aid, nm, "Isn't in any target, so no screen shows it and it pushes and speaks nowhere.", "targets")
    # ── Targets
    for tn, t in hub.targets.items():
        if not hub.target_ids(t):
            add("gap", "target", tn, tn, "Has no alerts (none picked, and its collections are empty).", "targets")
        if not (t.get("everyone") or t.get("users") or t.get("devices") or t.get("cards")):
            add("gap", "target", tn, tn, "Names nobody: no logins, devices or card IDs, and not Everyone.", "targets")
        for ph in t.get("phones") or []:
            if not _service_ok(hass, ph):
                add("problem", "target", tn, tn, f"Pushes to notify.{str(ph).removeprefix('notify.')}, which doesn't exist.", "targets")
        for sp in t.get("speakers") or []:
            if sp.get("entity") and hass.states.get(sp["entity"]) is None:
                add("problem", "target", tn, tn, f"Speaks on {sp['entity']}, which Home Assistant doesn't have.", "targets")
            if sp.get("notify_service") and not _service_ok(hass, sp["notify_service"]):
                add("problem", "target", tn, tn, f"Speaks through notify.{str(sp['notify_service']).removeprefix('notify.')}, which doesn't exist.", "targets")
    # ── Automations and scripts that send popups or styles
    sources = hub.inventory.sources() if hub.inventory else []
    for s in sources:
        for c in s.get("calls") or []:
            if c.get("type") != "easy_alerts" or not c.get("enabled", True):
                continue
            p = c.get("popup")
            if p and not _tpl(p):
                if p.strip().casefold() in named:
                    used_popups.add(named[p.strip().casefold()])
                else:
                    add("problem", "automation", s["entity_id"], s["name"], f"Shows the popup “{p}”, which doesn't exist: the action fails.", "notifications")
            elif p:
                used_popups.update(named.values())  # a templated name: any of them may be meant
            st = c.get("style") or c.get("banner")
            if st and not _tpl(st) and not _style_ok(hub, st):
                add("problem", "automation", s["entity_id"], s["name"], f"Uses the style “{st}”, which doesn't exist: the action fails.", "notifications")
    # ── Popups
    for pn, p in hub.named.items():
        for ph in p.get("phones") or []:
            if not _service_ok(hass, ph):
                add("problem", "popup", pn, pn, f"Pushes to notify.{str(ph).removeprefix('notify.')}, which doesn't exist.", "popups")
        for tn in p.get("targets") or []:
            if str(tn) not in hub.targets:
                add("problem", "popup", pn, pn, f"Goes to the target “{tn}”, which doesn't exist.", "popups")
        if pn not in used_popups:
            add("gap", "popup", pn, pn, "No alert, automation or script opens it.", "popups")
    # ── Add-ons (Easy Alerts TV, …): their own findings, on their tab
    from .const import ADDONS  # noqa: PLC0415

    for aid, ad in (hass.data.get(ADDONS) or {}).items():
        try:
            for f in (ad.get("status") or (lambda _h: []))(hass) or []:
                add(f.get("level") or "problem", "addon", f"{aid}|{f.get('key') or f.get('name') or ''}", str(f.get("name") or ad.get("title") or aid),
                    str(f.get("text") or ""), str(ad.get("tab") or aid))
        except Exception:  # noqa: BLE001 - an add-on's check failing doesn't stop the rest
            add("problem", "addon", aid, str(ad.get("title") or aid), "Its check failed: see Home Assistant's log.", str(ad.get("tab") or aid))
    out.sort(key=lambda x: (x["level"] != "problem", x["kind"], x["name"].casefold()))
    return out


def counts(found: list[dict[str, Any]]) -> dict[str, int]:
    return {"problems": sum(1 for f in found if f["level"] == "problem"), "gaps": sum(1 for f in found if f["level"] == "gap")}


def report(hass: HomeAssistant, hub: Any) -> dict[str, Any]:
    """Everything needed to review the findings and suggest changes, as one file: the findings, the setup (as a
    backup has it), the automations' and scripts' easy_alerts calls, what the alerts watch now, and the phones,
    speakers and devices that exist. No history, logs, or states beyond what the alerts watch."""
    from .const import VERSION  # noqa: PLC0415
    from .hub import _iso_now  # noqa: PLC0415

    found = check(hass, hub)
    watched: dict[str, Any] = {}
    for a in hub.alerts.values():
        e = a.get("entity")
        if e and not _tpl(e) and not str(e).startswith("notification."):
            st = hass.states.get(str(e))
            watched[str(e)] = None if st is None else {
                "state": st.state, "name": st.attributes.get("friendly_name"), "device_class": st.attributes.get("device_class"),
                **({"event_type": st.attributes.get("event_type")} if str(e).startswith("event.") else {})}
    calls = []
    for s in (hub.inventory.sources() if hub.inventory else []):
        for c in s.get("calls") or []:
            if c.get("type") == "easy_alerts":
                calls.append({"source": s["entity_id"], "name": s["name"], "kind": s["kind"], "on": s["on"], "path": c["path"],
                              "action": c["action"], **{k: c[k] for k in ("popup", "style", "banner", "title", "message", "to", "enabled") if c.get(k) not in (None, "")}})
    notify = sorted(hass.services.async_services().get("notify", {}))
    return {"easy_alerts_status": 1, "version": VERSION, "made": _iso_now(), **counts(found), "found": found,
            "setup": hub.backup(), "automation_calls": calls, "watched_entities": watched,
            "notify_services": notify, "media_players": sorted(s.entity_id for s in hass.states.async_all("media_player")),
            "devices": [{k: d.get(k) for k in ("label", "name", "user", "open")} for d in hub.device_list()]}
