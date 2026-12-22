"""The actions: easy_alerts.show and easy_alerts.close."""

from __future__ import annotations

import hashlib
import json
import logging
import time
from typing import Any
import uuid

import voluptuous as vol

from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse, callback
from homeassistant.exceptions import ServiceValidationError
from homeassistant.helpers import config_validation as cv

from .const import DOMAIN, ISSUE_OLD_ACTION, OLD_DOMAIN
from .design_meta import DESIGN_PRIORITY
from .hub import Hub
from .matcher import THEME_CATEGORY

_LOGGER = logging.getLogger(__name__)
_PRIORITIES = ["critical", "warning", "info", "low"]
_POPUPS_KEPT = 50  # recent popup ids, for close_all and the closed event's view


def _str_list(value: Any) -> list[str]:
    if value is None or value == "":
        return []
    if isinstance(value, str):
        return [p.strip() for p in value.split(",") if p.strip()]
    return [str(v).strip() for v in cv.ensure_list(value) if str(v).strip()]


_TARGETS = {
    vol.Optional("users"): _str_list,
    vol.Optional("devices"): _str_list,
    vol.Optional("targets"): _str_list,  # targets made on the Targets tab: their logins and devices
}
_SIZE = vol.Any(vol.Coerce(float), cv.string)

SHOW_SCHEMA = vol.Schema(
    {
        vol.Optional("popup"): cv.string,
        vol.Optional("banner"): cv.string,
        vol.Optional("style"): cv.string,  # a style (Easy Alerts & Popups page → Styles), or a preset's id
        vol.Optional("acknowledge"): cv.boolean,
        vol.Optional("design"): vol.All(cv.string, vol.Length(max=40)),
        vol.Optional("animate"): vol.In(["first", "always", "off"]),
        vol.Optional("flow"): vol.In(["left_to_right", "right_to_left"]),
        vol.Optional("timebar"): vol.In(["shrink", "grow", "off"]),
        vol.Optional("timebar_glow"): cv.boolean,
        vol.Optional("value"): vol.Coerce(float),
        vol.Optional("scale"): vol.All(vol.Coerce(float), vol.Range(min=0.5, max=4)),
        vol.Optional("view"): cv.string,
        vol.Optional("card"): dict,
        vol.Optional("title"): cv.string,
        vol.Optional("message"): cv.string,
        vol.Optional("theme"): cv.string,
        vol.Optional("icon"): cv.string,
        vol.Optional("badge"): vol.Any(cv.string, bool),
        vol.Optional("priority"): vol.All(cv.string, vol.Lower, vol.In(_PRIORITIES)),
        vol.Optional("duration"): vol.All(vol.Coerce(float), vol.Range(min=0, max=86400)),
        vol.Optional("position"): vol.All(cv.string, vol.Lower, vol.In(["top-left", "top", "top-right", "center", "bottom-left", "bottom", "bottom-right"])),
        vol.Optional("margin"): vol.All(vol.Coerce(float), vol.Range(min=0, max=300)),
        vol.Optional("modal"): cv.boolean,
        vol.Optional("section"): cv.string,
        vol.Optional("image"): cv.string,
        vol.Optional("tap"): cv.string,
        vol.Optional("width"): _SIZE,
        vol.Optional("height"): _SIZE,
        vol.Optional("dismissible"): cv.boolean,
        vol.Optional("hide_title"): cv.boolean,
        vol.Optional("wake"): cv.boolean,
        vol.Optional("id"): vol.All(cv.string, vol.Length(max=64)),
        vol.Optional("close_all"): cv.boolean,
        vol.Optional("snooze"): vol.All(vol.Coerce(float), vol.Range(min=0, max=1440)),
        vol.Optional("phones"): _str_list,
        vol.Optional("phone_image"): cv.entity_id,
        **_TARGETS,
    }
)
CLOSE_SCHEMA = vol.Schema({vol.Optional("id"): vol.All(cv.string, vol.Length(max=64)), **_TARGETS})
MUTE_SCHEMA = vol.Schema({vol.Required("alert"): cv.string, vol.Optional("entity"): cv.string,
                          vol.Optional("minutes"): vol.All(vol.Coerce(float), vol.Range(min=1, max=10080))})


def _js_iso(dt: Any) -> str:
    """A time as a browser's Home Assistant states show it (Date.toISOString): what screens compare a dismissal with."""
    from datetime import UTC  # noqa: PLC0415

    u = dt.astimezone(UTC)
    return u.strftime("%Y-%m-%dT%H:%M:%S.") + f"{u.microsecond // 1000:03d}Z"


def mute(hass: HomeAssistant, hub: Hub, alert: str, entity: str | None, action: str, minutes: float = 60) -> list[str]:
    """Acknowledge (dismissed until its entity changes) or snooze an alert, on every screen. Returns the entities."""
    aid = alert if alert in hub.alerts else next((k for k, a in hub.alerts.items()
                                                 if str(a.get("name") or "").casefold() == alert.strip().casefold()), None)
    if aid is None:
        raise ServiceValidationError(f'No alert "{alert}". Use its id or its name, as on the Alerts tab.')
    m = hub.matcher
    active = list((m.results.get(aid) or []) if m else [])
    ids = [entity] if entity else active
    if entity and entity not in active:
        raise ServiceValidationError(f'The alert "{alert}" is not on for {entity}.')
    from .matcher import Matcher  # noqa: PLC0415

    done = []
    for eid in ids:
        a = {**hub.alerts[aid], "entity": eid}
        key = Matcher.key(a, eid)
        if action == "snooze":
            data: dict[str, Any] = {"action": "snooze", "key": key, "expiry": (time.time() + minutes * 60) * 1000}
        else:
            if eid.startswith("notification."):
                lsc = str(((m.notifications if m else {}).get(eid) or {}).get("last_changed") or "")
            else:
                st = hass.states.get(eid)
                lsc = _js_iso(st.last_changed) if st else ""
            if key in hub.latched:  # a persistent alert: unlatched too
                if hub.apply_sync({"action": "persistent_dismiss", "key": key}):
                    hub.send({"type": "sync", "data": {"action": "persistent_dismiss", "key": key}}, [], [])
            if not lsc:
                continue
            data = {"action": "dismiss", "key": key, "lsc": lsc}
            hub.ack_clear(f"alert:{key}"[:120])  # its banner waiting to be acknowledged: gone everywhere
        if hub.apply_sync(data):
            hub.send({"type": "sync", "data": data}, [], [])
            done.append(eid)
    hub.log(kind="snooze" if action == "snooze" else "acknowledged", title=hub.alerts[aid].get("name") or aid,
            message=", ".join(done) or None, **({"minutes": minutes} if action == "snooze" else {}))
    return done

_SHOW_FIELDS = ("view", "card", "title", "message", "theme", "icon", "badge", "priority", "duration", "position",
                "width", "height", "dismissible", "wake", "hide_title", "margin", "modal", "section", "image", "tap", "scale",
                "design", "animate", "flow", "timebar", "timebar_glow", "value", "acknowledge")


def _hub(hass: HomeAssistant) -> Hub:
    hub: Hub | None = hass.data.get(DOMAIN)
    if not hub or not hub.enabled:
        raise ServiceValidationError("Easy Alerts & Popups isn't set up: add it in Settings → Devices & services.")
    return hub


def snooze_key(d: dict[str, Any]) -> str:
    """What a Snooze button mutes: the popup's id, else its view, else its cards."""
    if d.get("id"):
        return f"id:{d['id']}"
    if d.get("view"):
        return f"view:{d['view']}" + (f"#{d['section'].strip().casefold()}" if d.get("section") else "")
    if d.get("card"):
        return "card:" + hashlib.sha1(json.dumps(d["card"], sort_keys=True).encode()).hexdigest()[:12]  # noqa: S324
    return ""


def _cameras(node: Any, out: list[str]) -> list[str]:
    if isinstance(node, list):
        for n in node:
            _cameras(n, out)
    elif isinstance(node, dict):
        for k in ("camera_image", "entity", "live_entity", "camera_entity"):
            v = node.get(k)
            if isinstance(v, str) and v.startswith("camera.") and v not in out:
                out.append(v)
        for k in ("cards", "card", "sections"):
            if k in node:
                _cameras(node[k], out)
    return out


async def _view_cameras(hass: HomeAssistant, ref: str, section: str | None = None) -> list[str]:
    """The cameras on a dashboard view (for the phone notification's picture)."""
    try:
        from homeassistant.components.lovelace.const import LOVELACE_DATA  # noqa: PLC0415

        dash, _, vref = ref.strip("/").partition("/")
        ll = hass.data.get(LOVELACE_DATA)
        d = ll.dashboards.get(None if dash == "lovelace" else dash) if ll else None
        conf = await d.async_load(False) if d else None
        views = (conf or {}).get("views") or []
        view = next((v for v in views if v.get("path") == vref), None)
        if view is None and vref.isdigit() and int(vref) < len(views):
            view = views[int(vref)]
        if section and view:  # only that section (by its heading)
            want = section.strip().casefold()
            for sec in view.get("sections") or []:
                head = next((c.get("heading") for c in sec.get("cards") or [] if c.get("type") == "heading"), None)
                if str(head or "").strip().casefold() == want:
                    return _cameras(sec, [])
        return _cameras(view or {}, [])
    except Exception as err:  # noqa: BLE001 - only the picture is lost
        _LOGGER.debug("Easy Alerts & Popups: view %s not read: %s", ref, err)
        return []


async def _notify_phones(hass: HomeAssistant, d: dict[str, Any], phones: list[str]) -> list[str]:
    """Send a lock-screen notification to each phone; returns the ones sent."""
    image = d.get("phone_image")
    if not image:
        cams = _cameras(d["card"], []) if d.get("card") else await _view_cameras(hass, d["view"], d.get("section")) if d.get("view") else []
        image = cams[0] if cams else None
    title = d.get("title") or ("Popup" if d.get("view") or d.get("card") else "Alert")
    data: dict[str, Any] = {"ttl": 0, "priority": "high", "tag": f"easy_alerts_{d.get('id') or 'popup'}"}
    if image:
        data["image"] = f"/api/camera_proxy/{image}"
    if d.get("view"):
        data["clickAction"] = "/" + d["view"].strip("/")
        data["url"] = data["clickAction"]  # iOS
    sent = []
    for p in phones:
        service = p.split(".", 1)[1] if p.startswith("notify.") else p
        if not hass.services.has_service("notify", service):
            _LOGGER.warning("Easy Alerts & Popups: phone %s: no action notify.%s", p, service)
            continue
        try:
            hub = hass.data.get(DOMAIN)
            ctx = hub.matcher.notify.own_context(d.get("message") or title, f"popup {d.get('id') or ''}".strip()) \
                if hub is not None and hub.matcher else None
            await hass.services.async_call("notify", service, {"title": title, "message": d.get("message") or title,
                                                               "data": data}, blocking=False, context=ctx)
            sent.append(service)
        except Exception as err:  # noqa: BLE001 - the other phones and the screens still get it
            _LOGGER.warning("Easy Alerts & Popups: phone %s: %s", p, err)
    return sent


_NOBODY = "\x00nobody"


def _senders(hub: Hub, call: ServiceCall) -> list[str]:
    """The automations and scripts the action's run went through (for the notification history)."""
    if not hub.matcher or not call.context:
        return []
    return hub.matcher.notify._senders(call.context.id, call.context.parent_id)  # noqa: SLF001


def _who(hub: Any, d: dict[str, Any]) -> tuple[list[str], list[str]]:
    """The logins and devices to send to: users / devices as given, plus the targets'. A target that is everyone
    means every screen; targets that name nobody (and no users / devices) mean no screen."""
    users, devices = list(d.get("users") or []), list(d.get("devices") or [])
    if d.get("targets"):
        tu, td, every = hub.target_who(d["targets"])
        if every:
            return [], []
        users += [u for u in tu if u not in users]
        devices += [x for x in td if x not in devices]
        if not users and not devices:
            return [_NOBODY], []
    return users, devices


@callback
def async_register(hass: HomeAssistant) -> None:
    async def show(call: ServiceCall) -> ServiceResponse:
        hub = _hub(hass)
        d = dict(call.data)
        find = lambda lib, n: next((k for k in lib if k.casefold() == n.strip().casefold()), None)  # noqa: E731
        if d.get("banner") or d.get("style"):  # a style: its look and banner settings, the action's own on top
            name = d.pop("style", None) or d.pop("banner")
            d.pop("banner", None)
            key = find(hub.styles, name)
            if key is not None:
                d = {**SHOW_SCHEMA(hub.style_banner(key)), **d}
            elif (bk := find(hub.banners, name)) is not None:  # a banner from before styles
                d = {**SHOW_SCHEMA(dict(hub.banners[bk])), **d}
            elif (n := name.strip().lower()) in THEME_CATEGORY or n in DESIGN_PRIORITY or n.removeprefix("d:") in DESIGN_PRIORITY:  # a preset
                d.setdefault("theme", name.strip().lower())
            else:
                names = ", ".join(sorted(hub.styles)) or "none yet"
                raise ServiceValidationError(f'No style named "{name}" (styles: {names}). Make it on the '
                                             "Easy Alerts & Popups page → Styles.")
        if d.get("popup"):  # a popup defined in Settings: its saved settings, with the action's own on top
            name = d.pop("popup")
            key = find(hub.named, name)
            saved = hub.named.get(key) if key else None
            if saved is None and (bk := find(hub.banners, name)):  # a banner-only popup moved to the library
                key, saved = bk, hub.banners[bk]
            if saved is None:
                names = ", ".join(sorted(hub.named)) or "none yet"
                raise ServiceValidationError(f'No popup named "{name}" (defined: {names}). Add it in Settings → '
                                             "Devices & services → Easy Alerts & Popups → Configure → Popups.")
            d = {**SHOW_SCHEMA({k: v for k, v in saved.items() if k != "name"}), **d}
            d.setdefault("id", key)
        d = {**hub.defaults(), **d}  # the admin page's defaults (duration, snooze, priority) for what isn't given
        if not (d.get("view") or d.get("card") or d.get("message")):
            raise ServiceValidationError("Give a view, a card or a message to show.")
        if d.get("card") is not None and not d["card"].get("type"):
            raise ServiceValidationError("The card needs a type, e.g. type: picture-entity.")
        key = snooze_key(d)
        until = hub.snoozed_until(key) if key else 0
        if until:
            hub.log(kind="snoozed", popup_id=d.get("id"), view=d.get("view"), title=d.get("title"), sent_by=_senders(hub, call))
            return {"screens": 0, "snoozed_until": time.strftime("%Y-%m-%d %H:%M:%S", time.localtime(until)),
                    "reason": "Snoozed from the popup's Snooze button."}
        pid = d.get("id") or uuid.uuid4().hex[:12]
        popup = bool(d.get("view") or d.get("card"))
        message = {"type": "show", "popup_id": pid, **{k: d[k] for k in _SHOW_FIELDS if k in d}}
        if d.get("acknowledge") and not popup:  # a banner that stays until acknowledged: kept for every screen
            message["acknowledge"] = True
            message["t"] = int(time.time() * 1000)
            hub.ack_add(message, *_who(hub, d))
        else:
            message.pop("acknowledge", None)
        if popup and key and d.get("snooze", 30) > 0:
            message["snooze"] = {"key": key, "minutes": d.get("snooze", 30)}
        hub.popups[pid] = {"close_all": bool(d.get("close_all")), "view": d.get("view")}
        while len(hub.popups) > _POPUPS_KEPT:
            hub.popups.pop(next(iter(hub.popups)))
        users, devices = _who(hub, d)
        sent = hub.send(message, users, devices)
        res: dict[str, Any] = {"screens": sent, "id": pid}
        phones = list(d.get("phones") or [])
        for tn in d.get("targets") or []:  # the targets' phones too
            phones += [p for p in (hub.targets.get(str(tn)) or {}).get("phones") or [] if p not in phones]
        if phones:
            res["phones"] = await _notify_phones(hass, {**d, "id": pid}, phones)
        if not sent:
            res["reason"] = "Its targets name no logins or devices." if users == [_NOBODY] else hub.why_none(users, devices)
        hub.log(kind="show", popup_id=pid, view=d.get("view"), title=d.get("title") or d.get("message"), sent_by=_senders(hub, call),
                message=d.get("message") if d.get("title") else None, what="popup" if popup else "banner",
                screens=sent, targets=[x for x in [*users, *devices] if x != _NOBODY], phones=res.get("phones"), reason=res.get("reason"))
        return res

    async def close(call: ServiceCall) -> ServiceResponse:
        users, devices = _who(_hub(hass), call.data)
        msg: dict[str, Any] = {"type": "close"}
        if call.data.get("id"):
            msg["popup_id"] = call.data["id"]
            if _hub(hass).ack_clear(call.data["id"]):  # a banner waiting to be acknowledged: gone everywhere
                users, devices = [], []
        sent = _hub(hass).send(msg, users, devices)
        _hub(hass).log(kind="close", popup_id=call.data.get("id"), screens=sent, targets=[*users, *devices],
                       sent_by=_senders(_hub(hass), call))
        res: dict[str, Any] = {"screens": sent}
        if not sent:
            res["reason"] = "Its targets name no logins or devices." if users == [_NOBODY] else _hub(hass).why_none(users, devices)
        return res

    async def acknowledge(call: ServiceCall) -> ServiceResponse:
        return {"entities": mute(hass, _hub(hass), call.data["alert"], call.data.get("entity"), "acknowledge")}

    async def snooze(call: ServiceCall) -> ServiceResponse:
        return {"entities": mute(hass, _hub(hass), call.data["alert"], call.data.get("entity"), "snooze",
                                 float(call.data.get("minutes") or 60))}

    async def list_active(call: ServiceCall) -> ServiceResponse:
        hub = _hub(hass)
        return {"active": await hub.matcher.active() if hub.matcher else []}

    hass.services.async_register(DOMAIN, "list_active", list_active, schema=vol.Schema({}), supports_response=SupportsResponse.ONLY)
    hass.services.async_register(DOMAIN, "acknowledge", acknowledge, schema=MUTE_SCHEMA, supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(DOMAIN, "snooze", snooze, schema=MUTE_SCHEMA, supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(DOMAIN, "show", show, schema=SHOW_SCHEMA, supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(DOMAIN, "close", close, schema=CLOSE_SCHEMA, supports_response=SupportsResponse.OPTIONAL)

    # The names before the rename (easy_alert_popups.show / .close) keep working, and Repairs says to update
    def old(handler):
        async def run(call: ServiceCall) -> ServiceResponse:
            from homeassistant.helpers import issue_registry as ir  # noqa: PLC0415

            ir.async_create_issue(hass, DOMAIN, ISSUE_OLD_ACTION, is_fixable=False, severity=ir.IssueSeverity.WARNING,
                                  translation_key=ISSUE_OLD_ACTION, translation_placeholders={"old": OLD_DOMAIN, "new": DOMAIN})
            return await handler(call)
        return run

    hass.services.async_register(OLD_DOMAIN, "show", old(show), schema=SHOW_SCHEMA, supports_response=SupportsResponse.OPTIONAL)
    hass.services.async_register(OLD_DOMAIN, "close", old(close), schema=CLOSE_SCHEMA, supports_response=SupportsResponse.OPTIONAL)
    # Their descriptions (there's no services.yaml for the old name: without these, HA logs an error)
    from homeassistant.helpers.service import async_set_service_schema  # noqa: PLC0415

    for svc in ("show", "close"):
        async_set_service_schema(hass, OLD_DOMAIN, svc, {
            "name": f"{svc.title()} (old name)",
            "description": f"The old name of {DOMAIN}.{svc}: it still works; use {DOMAIN}.{svc} instead.", "fields": {}})
