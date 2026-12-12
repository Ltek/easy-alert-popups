"""The alert rules, checked in Home Assistant (roadmap Phase 5 step 4).

A Python port of Easy Alert Card's matching (frontend/easy-alert-card.js: _atcRuleFieldValues, _atcCompileRule,
_atcCompileRuleSet, _atcLegacyFilterDef, _atcFilterPredicate, _atcConditionTest, _atcConditionsPass,
_atcAlertMatches): which entities each alert of a profile matches now. Screens get the result and draw it instead of
scanning every entity themselves. The card stays the reference: tests/test_engine.py checks both give the same
answers on the same cases (tests/fixtures/parity.json, written by the card's own engine).

Not checked here (None for that alert: the screen checks it, as before): alerts with templates ({{ }} / {% %})
when there's no template renderer, and notification rule sets when there are no notifications to look at.
visible_to is per login, so the screen applies it.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
import json
import math
import re
from typing import Any

RULE_FIELDS = {"entity_id", "name", "domain", "device_class", "area", "floor", "label", "integration", "state",
               "attribute", "last_changed_ago", "other_entity", "time", "weekday", "visibility", "sun"}
NOTIFICATION_FIELDS = {"notification_text", "notification_title", "notification_message", "notification_tag",
                       "notification_sent_to"}
RULE_OPS = {"eq", "ne", "in", "not_in", "contains", "not_contains", "regex", "gt", "lt", "ge", "le", "between",
            "older", "newer"}
NEGATED = {"ne": "eq", "not_in": "in", "not_contains": "contains"}
WEEKDAYS = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"]
COND_OPS = {"=": "eq", "==": "eq", "!=": "ne", ">": "gt", "<": "lt", ">=": "ge", "<=": "le", "contains": "contains",
            "not_contains": "not_contains", "older": "older", "newer": "newer"}
_NUM_RE = re.compile(r"^\s*([+-]?(?:Infinity|\d+(?:\.\d*)?(?:[eE][+-]?\d+)?|\.\d+(?:[eE][+-]?\d+)?))")


class World:
    """What the rules look at: states, the registries and the clock. Built from Home Assistant (world_from_hass)
    or from the card's test data (tests)."""

    def __init__(self, states: dict[str, Any], now: datetime, meta: Callable[[str], dict | None],
                 device_area: Callable[[str], str | None], area: Callable[[str], dict | None],
                 floor_name: Callable[[str], str | None], notifications: dict[str, Any] | None = None,
                 dest_index: dict | None = None, render: Callable[[str], str | None] | None = None) -> None:
        self.states, self.now, self.meta = states, now, meta
        self.device_area, self.area, self.floor_name = device_area, area, floor_name
        self.notifications = notifications  # notification.* entries (notify_tracker), None = not known here
        self.dest_index = dest_index or {"alias": {}, "mobile": set()}
        self.render = render  # renders a template text (Home Assistant's), None = not here

    def now_ms(self) -> float:
        return self.now.timestamp() * 1000


# ── JavaScript's own conversions, so both engines read values alike ──────────────────────────────────────────
def js_str(v: Any) -> str:
    if v is None:
        return "null"
    if v is True:
        return "true"
    if v is False:
        return "false"
    if isinstance(v, float):
        if math.isnan(v):
            return "NaN"
        if math.isinf(v):
            return "Infinity" if v > 0 else "-Infinity"
        if v.is_integer() and abs(v) < 1e21:
            return str(int(v))
        return repr(v)
    if isinstance(v, (dict, list)):
        return "[object Object]" if isinstance(v, dict) else ",".join(js_str(x) for x in v)
    return str(v)


def js_json(v: Any) -> str:
    return json.dumps(v, separators=(",", ":"), ensure_ascii=False)


def num(v: Any) -> float | None:
    """parseFloat: the leading number of a text, else None (NaN)."""
    if isinstance(v, bool):
        return None
    if isinstance(v, (int, float)):
        return None if isinstance(v, float) and math.isnan(v) else float(v)
    m = _NUM_RE.match(str(v))
    if not m:
        return None
    s = m.group(1)
    return float(s.replace("Infinity", "inf"))


def parse_hm(v: Any) -> int | None:
    m = re.match(r"^(\d{1,2}):(\d{2})", str("" if v is None else v).strip())
    if not m:
        return None
    h, mi = int(m.group(1)), int(m.group(2))
    return h * 60 + mi if h < 24 and mi < 60 else None


def parse_timestamp(v: Any) -> float | None:
    """ms since the epoch from an ISO text or a unix time (s, or ms above 1e12), else None."""
    if v is None or v in ("", "unknown", "unavailable"):
        return None
    n = num(v) if re.fullmatch(r"\s*[+-]?(\d+\.?\d*|\.\d+)([eE][+-]?\d+)?\s*", str(v)) else None
    if n is not None and n > 0:
        return n if n > 1e12 else n * 1000
    try:
        d = datetime.fromisoformat(str(v).replace("Z", "+00:00"))
    except ValueError:
        return None
    if d.tzinfo is None:
        return None
    return d.timestamp() * 1000


def is_notification(eid: str, es: Any) -> bool:
    return isinstance(eid, str) and eid.startswith("notification.") and bool(_attrs(es).get("notification_type"))


def _attrs(es: Any) -> dict:
    return getattr(es, "attributes", None) or {}


def _present(v: Any) -> bool:
    return v is not None and v != ""


def _is_tpl(v: Any) -> bool:
    return isinstance(v, str) and ("{{" in v or "{%" in v)


# ── Rules ────────────────────────────────────────────────────────────────────────────────────────────────────
def field_values(w: World, eid: str, es: Any, rule: dict) -> list[str] | None:
    """The values a rule's field gives for one entity (always a list; None = the rule fails, e.g. a missing
    other entity)."""
    f = rule.get("field")
    at = _attrs(es)
    if f == "state":
        return [es.state]
    if f == "device_class":
        dc = at.get("device_class")
        return [js_str(dc)] if _present(dc) else []
    if f == "entity_id":
        return [eid]
    if f == "domain":
        return [eid.split(".")[0]]
    if f == "name":
        return [js_str(at.get("friendly_name") or "")]
    meta = w.meta(eid) or {}
    if f == "label":
        return list(meta.get("labels") or [])
    if f == "visibility":
        return ["hidden" if meta.get("hidden") else "shown"]
    if f == "other_entity":
        oid = eid if rule.get("entity") in ("{entity}", "this.entity_id") else rule.get("entity")
        other = w.states.get(oid) if oid else None
        if other is None:
            return None
        return field_values(w, oid, other, {**rule, "field": "attribute" if rule.get("attribute") else "state"})
    if f == "time":
        return [str(w.now.hour * 60 + w.now.minute)]
    if f == "sun":
        sun = w.states.get("sun.sun")
        return [sun.state] if sun is not None else None
    if f == "weekday":
        day = (w.now.weekday() + 1) % 7  # JavaScript's getDay(): Sunday = 0
        return [WEEKDAYS[day], str(7 if day == 0 else day)]

    def area_of() -> str | None:
        return meta.get("area_id") or (w.device_area(meta["device_id"]) if meta.get("device_id") else None) or None

    if f == "area":
        if rule.get("include_device_area"):
            dev = w.device_area(meta["device_id"]) if meta.get("device_id") else None
            return [x for x in (meta.get("area_id"), dev) if _present(x)]
        aid = area_of()
        return [x for x in (aid, (w.area(aid) or {}).get("name")) if _present(x)] if aid else []
    if f == "floor":
        aid = area_of()
        fid = (w.area(aid) or {}).get("floor_id") if aid else None
        return [x for x in (fid, w.floor_name(fid)) if _present(x)] if fid else []
    if f == "integration":
        return [meta["platform"]] if _present(meta.get("platform")) else []
    if f == "attribute":
        if not rule.get("attribute"):
            return []
        if rule.get("as_text"):
            return [cond_value(es, rule["attribute"])]
        v: Any = at
        for p in re.sub(r"\[(\d+)\]", r".\1", str(rule["attribute"])).split("."):
            v = _step(v, p)
        if v is None:
            return []
        if isinstance(v, list):
            return [js_json(x) if isinstance(x, (dict, list)) else js_str(x) for x in v]
        return [js_json(v) if isinstance(v, dict) else js_str(v)]
    if f == "last_changed_ago":
        lc = getattr(es, "last_changed", None)
        if lc is None:
            return []
        return [js_str(max(0.0, (w.now_ms() - lc.timestamp() * 1000) / 1000))]
    if f == "notification_title":
        return [js_str(at.get("title") if at.get("title") is not None else "")]
    if f == "notification_message":
        return [js_str(at.get("message") if at.get("message") is not None else "")]
    if f == "notification_text":
        return [js_str(at.get("title") if at.get("title") is not None else ""),
                js_str(at.get("message") if at.get("message") is not None else "")]
    if f == "notification_tag":
        return [js_str(at["tag"])] if _present(at.get("tag")) else []
    if f == "notification_sent_to":
        return [js_str(x) for x in at["sent_to"]] if isinstance(at.get("sent_to"), list) else []
    return []


def _step(v: Any, p: str) -> Any:
    if isinstance(v, dict):
        return v.get(p)
    if isinstance(v, list) and p.isdigit():
        i = int(p)
        return v[i] if i < len(v) else None
    return None


def compile_rule(rule: dict, w: World) -> Callable[[list[str]], bool]:
    """A rule as values → bool. Unknown fields or operators never match."""
    if not isinstance(rule, dict) or not (rule.get("field") in RULE_FIELDS or rule.get("field") in NOTIFICATION_FIELDS) \
            or rule.get("op") not in RULE_OPS:
        return lambda _v: False
    values = rule.get("values")
    raw = values if isinstance(values, list) and values else [rule.get("value")]
    if any(_is_tpl(v) for v in raw) or _is_tpl(rule.get("value2")):
        # Template values: rendered by Home Assistant on each check, compiled once per rendered result
        memo: dict[str, Callable[[list[str]], bool]] = {}

        def run_tpl(vals: list[str]) -> bool:
            def res(v: Any) -> Any:
                return (w.render(v) if w.render else None) if _is_tpl(v) else v
            r = {**rule, "values": [res(v) for v in values] if isinstance(values, list) else None,
                 "value": res(rule.get("value")), "value2": res(rule.get("value2"))}
            if any(v is None and _is_tpl(o) for v, o in zip([*(r["values"] or []), r["value"], r["value2"]],
                                                              [*(values if isinstance(values, list) else []), rule.get("value"), rule.get("value2")], strict=False)):
                return False  # not renderable
            key = js_json([r["values"], r["value"], r["value2"]])
            if key not in memo:
                if len(memo) > 20:
                    memo.clear()
                memo[key] = compile_rule(r, w)
            return memo[key](vals)
        return run_tpl
    op0 = rule["op"]
    negated = op0 in NEGATED
    op = NEGATED.get(op0, op0)
    is_time = rule.get("field") == "time"

    def conv(v: Any) -> Any:
        if not is_time:
            return v
        hm = parse_hm(v)
        return float("nan") if hm is None else hm

    targets = [js_str(conv(t)) for t in raw if t is not None and t != ""]
    cs = rule.get("case_sensitive") is True

    def norm(v: str) -> str:
        return v if cs else v.lower()

    lower = [norm(t) for t in targets]
    test: Callable[[str], bool]
    if op in ("eq", "in"):
        if rule.get("exact") or (cs and all(num(t) is None for t in targets)):
            tset = set(targets)
            test = lambda v: v in tset  # noqa: E731
        else:
            tnum = [num(t) for t in targets]

            def test(v: str) -> bool:
                lv, nv = norm(v), num(v)
                return any(t == lv or (nv is not None and tnum[i] == nv) for i, t in enumerate(lower))
    elif op == "contains":
        test = lambda v: any(t.lower() in v.lower() for t in lower)  # noqa: E731
    elif op == "regex":
        res = []
        for t in targets:
            try:
                res.append(re.compile(t, 0 if cs else re.IGNORECASE))
            except re.error:
                pass
        test = lambda v: any(r.search(v) for r in res)  # noqa: E731
    elif op in ("gt", "lt", "ge", "le"):
        t0 = num(targets[0]) if targets else None

        def test(v: str) -> bool:
            n = num(v)
            if n is None or t0 is None:
                return False
            return n > t0 if op == "gt" else n < t0 if op == "lt" else n >= t0 if op == "ge" else n <= t0
    elif op == "between":
        lo, hi = num(conv(rule.get("value"))), num(conv(rule.get("value2")))
        if is_time:
            def test(v: str) -> bool:
                n = num(v)
                if n is None or lo is None or hi is None:
                    return False
                return lo <= n < hi if lo <= hi else (n >= lo or n < hi)
        else:
            def test(v: str) -> bool:
                n = num(v)
                return n is not None and lo is not None and hi is not None and lo <= n <= hi
    elif op in ("older", "newer"):
        thr = num(targets[0]) if targets else None

        def test(v: str) -> bool:
            if thr is None:
                return False
            ms = parse_timestamp(v)
            if ms is None:
                return False
            age = (w.now_ms() - ms) / 1000
            return age > thr if op == "older" else age < thr
    else:
        test = lambda _v: False  # noqa: E731
    if not targets and op != "between":
        test = lambda _v: False  # noqa: E731
    if negated:
        return lambda values: not any(test(v) for v in values)
    return lambda values: any(test(v) for v in values)


# ── Rule sets ────────────────────────────────────────────────────────────────────────────────────────────────
MISSING = {"groups": [], "_missing": True}


def norm_rule_set(d: Any) -> Any:
    if not isinstance(d, dict) or isinstance(d.get("groups"), list) or not isinstance(d.get("rules"), list):
        return d
    rules = d["rules"]
    blocks = all(isinstance(r, dict) and isinstance(r.get("rules"), list) for r in rules)
    rest = {k: v for k, v in d.items() if k != "rules"}
    return {**rest, "groups": rules if blocks else [{"mode": "include", "match": "all", "rules": rules}]}


def is_notification_set(rs: Any) -> bool:
    return isinstance(rs, dict) and (rs.get("watch") == "notifications" or rs.get("source") == "notifications")


def lookup_rule_set(ref: Any, rule_sets: Any) -> Any:
    if not ref:
        return None
    if isinstance(ref, dict):
        return norm_rule_set(ref)
    for rs in rule_sets if isinstance(rule_sets, list) else []:
        if isinstance(rs, dict) and js_str(rs.get("id")) == js_str(ref):
            return norm_rule_set(rs)
    return MISSING


def destination_matches(w: World, wanted: list[str], sent_to: list[str]) -> bool:
    """A notification that went to sent_to reached one of wanted (a phone by its service or its notify entity, any
    phone with mobile_app, the bell with persistent)."""
    idx = w.dest_index
    for x in wanted:
        if x == "persistent":
            if "persistent" in sent_to:
                return True
            continue
        if x == "mobile_app":
            if any(d in idx["mobile"] or d.startswith("notify.mobile_app_") for d in sent_to):
                return True
            continue
        i = x if "." in x else f"notify.{x}"
        aliases = idx["alias"].get(i) or {i}
        if any(d in aliases for d in sent_to):
            return True
    return False


def compile_rule_set(d: Any, w: World) -> Callable[[str, Any], bool]:
    """A rule set as (entity id, state) → bool. A notification set matches notification entries only."""
    d = norm_rule_set(d)
    notif = is_notification_set(d)
    if not isinstance(d, dict) or d.get("_missing") or (not isinstance(d.get("groups"), list) and not notif):
        return lambda _e, _s: False

    def compile_group(g: dict) -> Callable[[str, Any], bool]:
        rules = [(r, compile_rule(r, w)) for r in (g.get("rules") or []) if isinstance(r, dict) and r.get("enabled") is not False]
        any_ = g.get("match") == "any"

        def run(eid: str, es: Any) -> bool:
            for r, test in rules:
                v = field_values(w, eid, es, r)
                ok = v is not None and test(v)
                if (ok if any_ else not ok):
                    return any_
            return not any_
        return run

    with_rules = [g for g in d["groups"] if isinstance(g, dict) and isinstance(g.get("rules"), list)
                  and any(isinstance(r, dict) and r.get("enabled") is not False for r in g["rules"])]
    inc = [compile_group(g) for g in with_rules if g.get("mode") != "exclude"]
    exc = [compile_group(g) for g in with_rules if g.get("mode") == "exclude"]

    def rules_pass(eid: str, es: Any) -> bool:
        return all(g(eid, es) for g in inc) and not any(g(eid, es) for g in exc)

    if not notif:
        if not inc:
            return lambda _e, _s: False  # never "every entity in Home Assistant"
        return lambda eid, es: not is_notification(eid, es) and rules_pass(eid, es)
    srcs = d.get("notification_source")
    sources = {js_str(x) for x in srcs} if isinstance(srcs, list) and srcs else None
    dsts = d.get("notification_destination")
    dests = [js_str(x) for x in dsts] if isinstance(dsts, list) and dsts else None
    merge = d.get("merge_duplicates") is not False
    one_run = d.get("one_per_run") is True

    def notif_pass(eid: str, es: Any, first_of_run: bool = True) -> bool:
        if not is_notification(eid, es):
            return False
        at = _attrs(es)
        if one_run and first_of_run:  # One alert per automation run: not when an earlier one of its run matches
            for e2 in at.get("run_earlier") or []:
                es2 = (w.notifications or {}).get(e2)
                if es2 is not None and notif_pass(e2, es2, False):
                    return False
        if merge and at.get("duplicate_of") and (w.notifications or {}).get(at["duplicate_of"]) is not None:
            return False
        by = (at.get("all_sent_by") or at.get("sent_by")) if merge else at.get("sent_by")
        to = (at.get("all_sent_to") or at.get("sent_to")) if merge else at.get("sent_to")
        if sources and not any(s in sources for s in by or []):
            return False
        if dests and not destination_matches(w, dests, to or []):
            return False
        return rules_pass(eid, es)
    return notif_pass


def legacy_filter_def(a: dict) -> dict | None:
    """The rule-set form of an alert's quick-filter fields (entity_filter, device_class, label_filter, area_filter,
    and their exclusions)."""
    def lst(v: Any) -> list | None:
        return v if isinstance(v, list) else ([v] if v else None)

    all_: list = []
    any_: list = []
    if (classes := lst(a.get("device_class"))):
        all_.append({"field": "device_class", "op": "in", "values": [js_str(x) for x in classes], "case_sensitive": True})
    if (labels := lst(a.get("label_filter"))):
        all_.append({"field": "label", "op": "in", "values": labels, "case_sensitive": True})
    if (areas := lst(a.get("area_filter"))):
        all_.append({"field": "area", "op": "in", "values": areas, "case_sensitive": True, "include_device_area": True})
    if a.get("entity_filter"):
        f = js_str(a["entity_filter"])
        if "*" in f:
            pat = "^" + re.sub(r"[.+?^${}()|[\]\\]", lambda m: "\\" + m.group(0), f.lower()).replace("*", ".*") + "$"
            any_ += [{"field": "entity_id", "op": "regex", "value": pat}, {"field": "name", "op": "regex", "value": pat}]
        else:
            any_ += [{"field": "entity_id", "op": "contains", "value": f}, {"field": "name", "op": "contains", "value": f}]
    if not all_ and not any_:
        return None
    groups = []
    if all_:
        groups.append({"mode": "include", "match": "all", "rules": all_})
    if any_:
        groups.append({"mode": "include", "match": "any", "rules": any_})
    exclude = a.get("entity_filter_exclude") or a.get("device_class_exclude") or []
    if exclude:
        groups.append({"mode": "exclude", "match": "any", "rules": [{"field": "entity_id", "op": "in", "values": [js_str(x) for x in exclude], "case_sensitive": True}]})
    if (ex_labels := lst(a.get("label_filter_exclude"))):
        groups.append({"mode": "exclude", "match": "any", "rules": [{"field": "label", "op": "in", "values": [js_str(x) for x in ex_labels], "case_sensitive": True}]})
    return {"groups": groups}


def is_filter_alert(a: Any) -> bool:
    if not isinstance(a, dict) or a.get("entity") or (isinstance(a.get("entity"), str) and a.get("rule_set") and isinstance(a.get("rule_set"), dict)):
        return False
    return bool(a.get("entity_filter") or a.get("device_class") or a.get("label_filter") or a.get("area_filter") or a.get("rule_set"))


# ── Conditions ───────────────────────────────────────────────────────────────────────────────────────────────
def cond_value(es: Any, attribute: Any) -> str:
    if attribute is None or attribute == "":
        return es.state
    v: Any = _attrs(es)
    for p in re.sub(r"\[(\d+)\]", r".\1", str(attribute)).split("."):
        if v is None:
            break
        v = _step(v, p)
    return "" if v is None else js_str(v)


def condition_test(value: str, cond: dict, w: World) -> bool:
    trigger = cond.get("state")
    if trigger is None or trigger == "":
        trigger = "on"
    if isinstance(trigger, list):
        return value in [js_str(x) for x in trigger]
    if _is_tpl(trigger) and w.render:
        r = w.render(trigger)
        trigger = trigger if r is None else r
    t = js_str(trigger)
    op = COND_OPS.get(cond.get("operator") or "=")
    if not op:
        if num(value) is None or num(t) is None:
            return False
        return value == t
    if t == "":
        if op == "eq":
            return value == ""
        if op == "ne":
            return value != ""
        return op == "contains"
    return compile_rule({"field": "state", "op": op, "value": t, "case_sensitive": True}, w)([value])


def _norm_conditions(c: Any) -> list:
    return c if isinstance(c, list) else ([c] if isinstance(c, dict) and c.get("entity") else [])


def conditions_pass(w: World, alert: dict, es: Any, sets: dict) -> bool:
    if alert.get("entity") and alert.get("rule_set") and not alert.get("_expanded"):
        d = alert.get("_rule_set_def")
        if not d or not compile_cached(d, w, sets)(alert["entity"], es):
            return False
    extra = []
    for c in _norm_conditions(alert.get("conditions")):
        eid = alert.get("entity") if c.get("entity") in ("{entity}", "this.entity_id") else c.get("entity")
        ces = w.states.get(eid) if eid else None
        extra.append(ces is not None and condition_test(cond_value(ces, c.get("attribute")), c, w))

    def primary() -> bool:
        if alert.get("state") is None or alert.get("state") == "":
            return True
        return condition_test(cond_value(es, alert.get("attribute")), alert, w)

    if not extra:
        return primary()
    if alert.get("conditions_logic") == "or":
        has_own = alert.get("state") is not None and alert.get("state") != ""
        return (has_own and primary()) or any(extra)
    return primary() and all(extra)


def compile_cached(d: Any, w: World, sets: dict) -> Callable[[str, Any], bool]:
    k = id(d)
    if k not in sets:
        sets[k] = (d, compile_rule_set(d, w))
    return sets[k][1]


def time_range_ok(a: dict, w: World) -> bool:
    tr = a.get("time_range")
    if not isinstance(tr, dict) or not tr.get("from") or not tr.get("to"):
        return True

    def parse(s: Any) -> int | None:
        parts = str(s).split(":")
        try:
            return int(float(parts[0])) * 60 + int(float(parts[1])) if len(parts) > 1 else None
        except ValueError:
            return None

    f, t = parse(tr["from"]), parse(tr["to"])
    if f is None or t is None:
        return True
    cur = w.now.hour * 60 + w.now.minute
    return f <= cur < t if f <= t else (cur >= f or cur < t)


# ── Alerts ───────────────────────────────────────────────────────────────────────────────────────────────────
def supported(alert: dict, rule_set: Any, w: World) -> bool:
    """Checked here, or left to the screen (notification rule sets without notifications, templates without a
    renderer)."""
    if is_notification_set(rule_set) and w.notifications is None:
        return False
    match_keys = {k: v for k, v in alert.items() if k in ("state", "conditions", "entity", "attribute", "entity_filter")}
    tpl = _is_tpl(js_json(match_keys)) or (isinstance(rule_set, dict) and _is_tpl(js_json(rule_set)))
    return not tpl or w.render is not None


def alert_matches(w: World, alert: dict, sets: dict) -> list[str]:
    """The entities an alert matches now (its lifecycle aside: snooze, persistent, delays: the screen's)."""
    if alert.get("enabled") is False or not time_range_ok(alert, w):
        return []
    if is_filter_alert(alert):
        legacy = legacy_filter_def(alert)
        lt = compile_cached(legacy, w, sets) if legacy else None
        d = alert.get("_rule_set_def")
        rs = compile_cached(d, w, sets) if d else None
        wants = is_notification_set(d)
        pool = (w.notifications or {}) if wants else w.states
        out = []
        for eid, es in pool.items():
            if is_notification(eid, es) != wants or _attrs(es).get("_sample"):
                continue
            if lt and not lt(eid, es):
                continue
            if rs and not rs(eid, es):
                continue
            if not (lt or rs):
                continue
            if conditions_pass(w, {**alert, "entity": eid, "_expanded": True}, es, sets):
                out.append(eid)
        return out
    es = w.states.get(alert.get("entity")) if alert.get("entity") else None
    return [alert["entity"]] if es is not None and conditions_pass(w, alert, es, sets) else []


def profile_matches(w: World, conf: dict) -> dict[str, list[str] | None]:
    """{alert index: matched entity ids, or None when the screen checks that alert itself}."""
    out: dict[str, list[str] | None] = {}
    sets: dict = {}
    rule_sets = conf.get("rule_sets")
    for i, a in enumerate(conf.get("alerts") or []):
        if not isinstance(a, dict) or a.get("on_change"):
            out[str(i)] = None
            continue
        rs = lookup_rule_set(a.get("rule_set"), rule_sets) if a.get("rule_set") else None
        if not supported(a, rs, w):
            out[str(i)] = None
            continue
        alert = {**a, "_rule_set_def": rs} if rs is not None else a
        try:
            out[str(i)] = alert_matches(w, alert, sets)
        except Exception:  # noqa: BLE001 - one alert's problem: the screen checks that one itself
            out[str(i)] = None
    return out


def world_from_hass(hass: Any, notifications: dict[str, Any] | None = None, dest_index: dict | None = None) -> World:
    from homeassistant.helpers import area_registry as ar  # noqa: PLC0415
    from homeassistant.helpers import device_registry as dr  # noqa: PLC0415
    from homeassistant.helpers import entity_registry as er  # noqa: PLC0415
    from homeassistant.helpers import floor_registry as fr  # noqa: PLC0415
    from homeassistant.util import dt as dt_util  # noqa: PLC0415

    ents, devs, areas, floors = er.async_get(hass), dr.async_get(hass), ar.async_get(hass), fr.async_get(hass)

    def meta(eid: str) -> dict | None:
        e = ents.async_get(eid)
        if e is None:
            return None
        return {"labels": sorted(e.labels), "area_id": e.area_id, "device_id": e.device_id, "platform": e.platform,
                "hidden": e.hidden_by is not None}

    def device_area(did: str) -> str | None:
        d = devs.async_get(did)
        return d.area_id if d else None

    def area(aid: str) -> dict | None:
        a = areas.async_get_area(aid)
        return {"name": a.name, "floor_id": a.floor_id} if a else None

    def floor_name(fid: str) -> str | None:
        f = floors.async_get_floor(fid) if fid else None
        return f.name if f else None

    from homeassistant.helpers.template import Template  # noqa: PLC0415

    cache: dict[str, str | None] = {}

    def render(text: str) -> str | None:
        if text not in cache:
            try:
                cache[text] = str(Template(text, hass).async_render(parse_result=False)).strip()
            except Exception:  # noqa: BLE001 - a broken template: that rule doesn't match
                cache[text] = None
        return cache[text]

    return World({s.entity_id: s for s in hass.states.async_all()}, dt_util.now(), meta, device_area, area, floor_name,
                 notifications=notifications, dest_index=dest_index, render=render)


def dest_index_from_hass(hass: Any) -> dict:
    """Phones' notify services and entities, so a destination matches either name (as the card's _atcDestIndex)."""
    from homeassistant.helpers import device_registry as dr  # noqa: PLC0415
    from homeassistant.helpers import entity_registry as er  # noqa: PLC0415

    alias: dict[str, set[str]] = {}
    mobile: set[str] = set()
    names: dict[str, str] = {}
    devs = dr.async_get(hass)
    for e in er.async_get(hass).entities.values():
        if e.domain != "notify" or e.platform != "mobile_app":
            continue
        dev = devs.async_get(e.device_id) if e.device_id else None
        dn = (dev.name if dev else None) or e.original_name or e.entity_id[7:]
        svc = "notify.mobile_app_" + re.sub(r"^_+|_+$", "", re.sub(r"[^a-z0-9]+", "_", str(dn).lower()))
        group = {e.entity_id, svc}
        for x in group:
            alias[x] = group
            names[x] = (dev.name_by_user if dev and dev.name_by_user else None) or dn
        mobile |= group
    for svc in hass.services.async_services_for_domain("notify"):
        if svc.startswith("mobile_app_"):
            i = f"notify.{svc}"
            mobile.add(i)
            if i not in alias:
                alias[i] = {i}
                names[i] = svc[11:].replace("_", " ").title()
    return {"alias": alias, "mobile": mobile, "names": names}


def destination_name(hass: Any, idx: dict, d: str) -> str:
    if d == "persistent":
        return "Persistent Notification"
    if d == "mobile_app":
        return "All mobile devices"
    if d in idx["names"]:
        return idx["names"][d]
    st = hass.states.get(d)
    if st and st.attributes.get("friendly_name"):
        return st.attributes["friendly_name"]
    return re.sub(r"\b\w", lambda m: m.group(0).upper(), d.removeprefix("notify.").replace("_", " "))
