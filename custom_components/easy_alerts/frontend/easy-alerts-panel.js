// Easy Alerts & Popups: the admin page (Settings → Devices & services → Easy Alerts & Popups → Configure, the sidebar
// item, or /easy-alerts). Popups, devices, activity, settings. Plain JS, no build step; it draws its own
// searchable pickers so it doesn't depend on Home Assistant's internal elements.
// Version: v2026.12.22.71

const DOMAIN = "easy_alerts";
// A target's card settings, one section each on the Targets tab (the card editor draws each part)
const CARD_PARTS = [["general:look", "Card look", "colours, size and layout"], ["general:cycling", "Cycling", "moving between alerts"],
  ["general:controls", "Card controls", "the card's buttons"], ["general:snooze", "Snooze", "how long, and swipe"],
  ["history", "History", "what's kept and shown"], ["allclear", "All clear", "when nothing is on"]];
const PRIORITIES = ["critical", "warning", "info", "low"];
const CUE_OPTS = [["glow_pulse", "Glow and pulse"], ["glow", "Glow"], ["pulse", "Pulse"], ["off", "Off"]];
const ICON = {
  menu: '<svg viewBox="0 0 24 24" width="24" height="24"><path fill="currentColor" d="M3 6h18v2H3zm0 5h18v2H3zm0 5h18v2H3z"/></svg>',
  plus: '<svg viewBox="0 0 24 24" width="18" height="18"><path fill="currentColor" d="M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6z"/></svg>',
  trash: '<svg viewBox="0 0 24 24" width="16" height="16"><path fill="currentColor" d="M9 3v1H4v2h1v13a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V6h1V4h-5V3H9m-2 3h10v13H7V6m2 2v9h2V8H9m4 0v9h2V8h-2Z"/></svg>',
  back: '<svg viewBox="0 0 24 24" width="18" height="18"><path fill="currentColor" d="M20 11v2H8l5.5 5.5-1.42 1.42L4.16 12l7.92-7.92L13.5 5.5 8 11h12Z"/></svg>',
};
/** A settings row (as Home Assistant's own pages): the title and a one-line description on the left, the control
 *  beside them. wide: the control under them, full width. */
const SROW = (title, desc, ctl, wide = false) => `<div class="srow ${wide ? "wide" : ""}"><div class="sinfo"><div class="stitle">${title}</div>${desc ? `<div class="sdesc">${desc}</div>` : ""}</div><div class="sctl">${ctl}</div></div>`;
/** An on / off switch over a checkbox (its change event is the checkbox's). */
const SWITCH = (attrs, on, label) => `<label class="tgl" title="${label}"><input type="checkbox" ${attrs} ${on ? "checked" : ""} aria-label="${label}"><span></span></label>`;
/** A property chip on a list row (as the Alert Presets'): an icon and a short text. tone: "off" (greyed) or a priority. */
const CHIP = (icon, text, tone = "") => `<span class="pchip ${tone}">${PRIO_DOT[tone] ? `<i class="pdot" style="background:${PRIO_DOT[tone]}"></i>` : icon ? `<ha-icon icon="${icon}"></ha-icon>` : ""}${esc(text)}</span>`;
/** A chip that does something when tapped (filters, opens): the same look as CHIP. */
const CHIPB = (act, v, icon, text, tone = "", title = "") => `<button class="pchip link ${tone}" data-act="${act}" data-v="${esc(v)}"${title ? ` title="${esc(title)}"` : ""}>${icon ? `<ha-icon icon="${icon}"></ha-icon>` : ""}${esc(text)}</button>`;
const PRIO_DOT = { critical: "var(--error-color, #f44336)", warning: "var(--warning-color, #ff9800)", info: "var(--info-color, #2196f3)", low: "var(--disabled-color, #9e9e9e)" };
/** An icon button, the same everywhere on the page (as on the Alerts tab: 24 px icons, 12 px apart in .iacts). */
const IB = (act, v, icon, title, cls = "") => `<button class="ibtn ${cls}" data-act="${act}"${v != null ? ` data-v="${String(v).replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]))}"` : ""} title="${title}" aria-label="${title}"><ha-icon icon="${icon}"></ha-icon></button>`;
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const ago = (t) => {
  if (!t) return "";
  const s = Math.max(0, Math.round(Date.now() / 1000 - t));
  if (s < 60) return `${s} s ago`;
  if (s < 3600) return `${Math.round(s / 60)} min ago`;
  if (s < 86400) return `${Math.round(s / 3600)} h ago`;
  return new Date(t * 1000).toLocaleString();
};
const until = (t) => {
  const s = Math.max(0, Math.round(t - Date.now() / 1000));
  return s < 3600 ? `${Math.ceil(s / 60)} min left` : `${(s / 3600).toFixed(1)} h left`;
};

/** The cards of a dashboard view as one card, like Easy Alert Card's view popups. */
/** A section's heading (its heading card), or "" */
const secHeading = (sec) => String((sec?.cards || []).find((c) => c?.type === "heading")?.heading ?? "").trim();
const HISTORY_KEPT = 300;
function viewToCard(conf, vref, section = "") {
  const views = Array.isArray(conf?.views) ? conf.views : [];
  const view = views.find((v) => v?.path === vref) ?? (/^\d+$/.test(vref) ? views[Number(vref)] : undefined);
  if (!view) return null;
  const want = String(section || "").trim().toLowerCase();
  let cards;
  if (want) { // one section, by its heading (as the card does)
    const sec = (view.sections || []).find((x) => secHeading(x).toLowerCase() === want);
    if (!sec) return { card: { type: "markdown", content: `No section “${section}” in this view (sections: ${(view.sections || []).map(secHeading).filter(Boolean).join(", ") || "none with a heading"}).` } };
    cards = [...sec.cards];
    const shownS = cards.filter((c) => c && c.type && c.type !== "heading");
    if (!shownS.length) return null;
    return { card: shownS.length === 1 ? shownS[0] : { type: "vertical-stack", cards: shownS }, title: secHeading(sec) };
  } else {
    cards = [...(view.cards || [])];
    for (const sec of view.sections || []) cards.push(...(sec?.cards || []));
  }
  const shown = cards.filter((c) => c && c.type && !(view.sections && c.type === "heading"));
  if (!shown.length) return null;
  return { card: shown.length === 1 ? shown[0] : { type: "vertical-stack", cards: shown }, title: view.title };
}

// ── Doorbell starter: a popup (and its alert) from an Easy Ring Styler card already on a dashboard ─────────────────
const RING_TYPE = "custom:easy-ring-styler-card";
const RING_TITLE = "Someone is at the front door";
const RING_DURATION = 60;
const RING_EVENT_TYPES = ["ring"];
const RING_DOORBELL_TYPES = ["press", "single_press", "ding"]; // also a ring, on an event entity of device class doorbell
/** A name not taken yet: base, base-2, base-3… (sep "_" for alert ids). */
function freeName(base, taken, sep = "-", fallback = "item") {
  const t = taken instanceof Set ? taken : new Set(taken || []);
  const re = sep === "_" ? /[^a-z0-9_]+/g : /[^a-z0-9_-]+/g;
  const b = String(base || "").toLowerCase().replace(re, sep).replace(/^[-_]+|[-_]+$/g, "").slice(0, 36) || fallback;
  let n = b, i = 2;
  while (t.has(n)) n = `${b}${sep}${i++}`;
  return n;
}
/** Every Easy Ring Styler card in the dashboards' configs ([{url_path, title, config}]), at any depth (stacks, grids,
 *  conditional cards, sections): [{dash, dashTitle, view, viewTitle, config}]. */
function ringFindCards(dashboards) {
  const out = [];
  const walk = (node, at, depth) => {
    if (depth > 30 || node == null || typeof node !== "object") return;
    if (Array.isArray(node)) { for (const x of node) walk(x, at, depth + 1); return; }
    if (node.type === RING_TYPE) { out.push({ ...at, config: node }); return; }
    for (const v of Object.values(node)) if (v && typeof v === "object") walk(v, at, depth + 1);
  };
  for (const d of dashboards || []) {
    const views = Array.isArray(d?.config?.views) ? d.config.views : [];
    views.forEach((v, i) => walk(v, { dash: d.url_path ?? null, dashTitle: d.title || d.url_path || "Overview",
      view: v?.path || String(i), viewTitle: v?.title || v?.path || `View ${i + 1}` }, 0));
  }
  return out;
}
/** What to call a found card: its name, else its live camera's name. */
function ringLabel(found, states) {
  const c = found?.config || {};
  const live = c.live_entity || c.recording_entity || c.snapshot_entity;
  return String(c.name || c.title || states?.[live]?.attributes?.friendly_name || live || "Easy Ring Styler card");
}
/** The popup's cards: the card as it is, set to stream live, unmuted and tappable, without opening its own viewer. */
function ringPopupCard(config) {
  const c = JSON.parse(JSON.stringify(config || {}));
  delete c.doorbell_open_viewer;
  return { ...c, type: RING_TYPE, dashboard_behavior: "interactive", dashboard_start: "live", dashboard_live_muted: false };
}
/** The alert that shows the popup when the card's doorbell rings: { alert } or { skip: why }. */
function ringAlert(config, states, popupName, id) {
  const eid = String(config?.doorbell_entity || "").trim();
  if (!eid) return { skip: "The card has no doorbell_entity, so no alert was made: show the popup from an automation (popup: " + popupName + ")." };
  const base = { id, name: "Doorbell", entity: eid, message: RING_TITLE, popup: popupName };
  if (eid.startsWith("event.")) {
    const bell = states?.[eid]?.attributes?.device_class === "doorbell";
    // an event entity's state is the time of its last event: each ring is a change to a new one
    return { alert: { ...base, on_change: true, auto_dismiss_after: RING_DURATION,
      conditions: [{ entity: "{entity}", attribute: "event_type", state: [...RING_EVENT_TYPES, ...(bell ? RING_DOORBELL_TYPES : [])] }] } };
  }
  if (eid.startsWith("binary_sensor.")) return { alert: { ...base, state: "on" } }; // off → on
  return { skip: `${eid} is neither an event nor a binary sensor, so no alert was made: show the popup from an automation (popup: ${popupName}).` };
}
/** The dashboards' resources ([{url}]) include Easy Ring Styler Card. */
function ringInResources(list) {
  return (Array.isArray(list) ? list : []).some((r) => /easy-ring-styler-card(\.js)?(\?|$)/.test(String(r?.url || "")));
}
const r_isModule = (res, url) => (res.find((r) => r.url === url)?.res_type || res.find((r) => r.url === url)?.type || "module") === "module";
/** Read every dashboard (the default one too) and find the cards. One that can't be read (YAML, a strategy) is skipped. */
async function ringScan(ws) {
  let list = [];
  try { list = await ws({ type: "lovelace/dashboards/list" }); } catch (_) {}
  const dashes = [{ url_path: null, title: "Overview" }, ...(list || []).filter((d) => d && d.url_path)];
  const read = await Promise.all(dashes.map(async (d) => {
    try { return { url_path: d.url_path, title: d.title, config: await ws({ type: "lovelace/config", url_path: d.url_path }) }; }
    catch (_) { return null; }
  }));
  return ringFindCards(read.filter(Boolean));
}

class EasyAlertPopupsPanel extends HTMLElement {
  constructor() {
    super();
    this._tab = "popups";
    this._state = null;
    this._dash = [];          // [{value: "dash/view", label}]
    this._dashConf = {};      // url_path → config
    this._users = [];         // [{value: name, label}]
    this._edit = null;        // the popup being edited
    this._open = null;        // the open picker: field name
    this._q = {};             // picker search text
    this._msg = null;
    this._pv = null;          // preview element
    this._pvKey = "";
  }

  set hass(h) {
    const first = !this._hass;
    this._hass = h;
    // native controls (dropdowns, checkboxes, scrollbars) follow the user's theme, light or dark
    try { this.style.colorScheme = h?.themes?.darkMode === false ? "light" : h?.themes?.darkMode ? "dark" : ""; } catch (_) {}
    if (this._pv) try { this._pv.hass = h; } catch (_) {}
    for (const x of [...Object.values(this._te?.els || {}), this._te?.pv, this._ae?.el, this._ae?.pv]) try { if (x) x.hass = h; } catch (_) {}
    if (first) this._init();
  }
  get hass() { return this._hass; }
  set narrow(v) { this._narrow = v; if (this._root) this._render(); }
  set panel(_) {}

  connectedCallback() {
    if (this._root) return;
    this._root = this.attachShadow({ mode: "open" });
    this._root.innerHTML = `<style>${STYLE}</style><div id="main"></div>`;
    this._main = this._root.getElementById("main");
    this._root.addEventListener("click", (e) => this._onClick(e));
    this._root.addEventListener("mousedown", (e) => { if (e.target.closest("[data-pick]")) e.preventDefault(); });
    this._root.addEventListener("input", (e) => this._onInput(e));
    this._root.addEventListener("mouseover", (e) => { // a design plays again when you point at it
      const slot = e.target.closest?.(".bpick .bslot, .bcard .bslot, .bpv .bslot");
      if (!slot || Date.now() - (Number(slot.dataset.t) || 0) < 2200) return;
      slot.dataset.t = Date.now();
      try { slot.replaceChildren(this._shared().bannerElement(JSON.parse(slot.dataset.b || "{}"), this._hass)); } catch (_) {}
    });
    this._root.addEventListener("change", (e) => this._onChange(e));
    this._root.addEventListener("keydown", (e) => { // Enter in a search box picks the first match
      if (e.key !== "Enter" || !e.target.classList?.contains("combo-in")) return;
      const o = this._root.querySelector(`[data-list="${e.target.dataset.q}"] .opt[data-pick]`);
      if (o) { e.preventDefault(); o.click(); }
    });
    this._root.addEventListener("focusin", (e) => { const c = e.target.closest(".combo"); if (c) { this._open = c.dataset.field; this._renderCombo(c.dataset.field); } });
    this._root.addEventListener("focusout", (e) => {
      const c = e.target.closest(".combo");
      if (c) setTimeout(() => { if (!this._root.activeElement?.closest?.(`.combo[data-field="${c.dataset.field}"]`)) { this._open = null; this._renderCombo(c.dataset.field); } }, 150);
    });
    this._render();
    if (this._hass) this._init();
  }

  disconnectedCallback() { clearInterval(this._poll); this._poll = null; }

  async _ws(msg) { return this._hass.callWS(msg); }

  async _init() {
    if (this._inited || !this._root) return;
    this._inited = true;
    await this._reload();
    this._loadPickers();
    // A link from a card's editor: ?tab=targets&target=<name> (an old ?tab=profiles link opens Targets)
    try {
      const q = new URLSearchParams(location.search);
      const TAB = { profiles: "targets", themes: "banners", styles: "banners" };
      if (q.get("tab")) { this._tab = TAB[q.get("tab")] || q.get("tab"); this._render(); }
      const tn = q.get("target") || q.get("profile");
      if (this._tab === "targets" && tn && this._state?.targets?.[tn]) this._openTarget(tn, this._state.targets[tn]);
    } catch (_) {}
    this._poll = setInterval(() => { if (this._tab === "activity" || this._tab === "devices") this._reload(); }, 8000);
  }

  async _reload() {
    try { this._state = await this._ws({ type: `${DOMAIN}/admin/state` }); }
    catch (e) { this._state = { error: e?.message || String(e) }; }
    this._render();
  }

  async _loadPickers() {
    try {
      const dashes = await this._ws({ type: "lovelace/dashboards/list" });
      const list = [{ url_path: "lovelace", title: "Overview (default)" }, ...dashes.filter((d) => d.mode !== "yaml" || true)];
      const out = [];
      for (const d of list) {
        try {
          const conf = await this._ws({ type: "lovelace/config", url_path: d.url_path === "lovelace" ? null : d.url_path });
          this._dashConf[d.url_path] = conf;
          (conf?.views || []).forEach((v, i) => {
            const ref = `${d.url_path}/${v.path ?? i}`;
            out.push({ value: ref, label: `${d.title || d.url_path} › ${v.title || v.path || `View ${i + 1}`}`, hint: ref });
          });
        } catch (_) {}
      }
      this._dash = out;
    } catch (_) {}
    try {
      const users = await this._ws({ type: "config/auth/list" });
      this._users = users.filter((u) => !u.system_generated && u.is_active)
        .map((u) => ({ value: u.name, label: u.name, hint: u.is_admin || (u.group_ids || []).includes("system-admin") ? "admin" : "not an admin" }));
    } catch (_) {}
    this._render();
  }

  // ── Options for the pickers ───────────────────────────────────────────────
  _options(field) {
    const h = this._hass;
    if (field === "view") return this._dash;
    if (field === "users") return this._users;
    if (field === "targets") return Object.entries(this._state?.targets || {}).map(([n, t]) => ({ value: n, label: n, hint: this._who(t) }));
    // A named device is targeted by its name; an unnamed one by its id (several can call themselves "Chrome Linux")
    if (field === "devices") return (this._state?.devices || []).map((d) => ({
      value: d.label || d.id, label: d.label || `${d.name || "Unnamed device"} (${d.user || "?"})`,
      hint: `${d.label ? (d.name || "") + " · " + (d.user || "?") + " · " : ""}${d.open ? "open now" : ago(d.last_seen)}${d.label ? "" : " · name it on the Devices tab"}` }));
    if (field === "phones") return Object.keys(h?.services?.notify || {}).filter((s) => s.startsWith("mobile_app_"))
      .map((s) => ({ value: s, label: s.replace(/^mobile_app_/, ""), hint: `notify.${s}` }));
    if (field === "phone_image") return Object.values(h?.states || {}).filter((s) => s.entity_id.startsWith("camera."))
      .map((s) => ({ value: s.entity_id, label: s.attributes.friendly_name || s.entity_id, hint: s.entity_id }));
    return [];
  }
  static MULTI = new Set(["users", "devices", "phones", "targets"]);

  /** A devices: target as people read it: its name, else what it calls itself and its login. */
  _devName(v) {
    const d = (this._state?.devices || []).find((x) => x.id === v || (x.label && x.label.toLowerCase() === String(v).toLowerCase()));
    return d ? (d.label || `${d.name || "device"} (${d.user || "?"})`) : v;
  }

  // ── Render ────────────────────────────────────────────────────────────────
  _render() {
    if (!this._main) return;
    // Keep the cursor where it was: the field being typed in is drawn again, so focus it again
    const a = this._noRefocus ? null : this._root.activeElement;
    const keep = a && (a.dataset?.f || a.dataset?.q || a.dataset?.dev || a.dataset?.def || a.dataset?.nts === "search")
      ? { sel: a.dataset.f ? `[data-f="${a.dataset.f}"]` : a.dataset.q ? `[data-q="${a.dataset.q}"]` : a.dataset.dev ? `[data-dev="${a.dataset.dev}"]` : a.dataset.nts ? `[data-nts="search"]` : `[data-def="${a.dataset.def}"]`,
          start: a.selectionStart, end: a.selectionEnd } : null;
    this._renderNow();
    if (keep) {
      const b = this._root.querySelector(keep.sel);
      if (b) { b.focus(); try { if (keep.start != null) b.setSelectionRange(keep.start, keep.end); } catch (_) {} }
    }
  }

  _renderNow() {
    if (!this._main) return;
    const foot = `<div class="foot"><a class="star" href="https://github.com/Ltek/easy-alert-popups" target="_blank" rel="noopener">⭐ Star on GitHub</a>
      <a class="issue" href="https://github.com/Ltek/easy-alert-popups/issues" target="_blank" rel="noopener">🐛 Report an issue</a>
      ${this._state?.version ? `<span class="ver">v${esc(this._state.version)}</span>` : ""}</div>`;
    const st = this._state;
    const tabs = [["status", "Status"], ["popups", "Popups"], ["banners", "Styles"], ["alerts", "Alerts"], ["targets", "Targets"],
      ...(st?.addons || []).map((a) => [a.tab, a.title]), // add-ons (Easy Alerts TV: TVs), after Targets
      ["rulesets", "Rule Sets"], ["devices", "Devices"], ["notifications", "Notifications"], ["activity", "Activity"], ["settings", "Settings"]];
    this._main.innerHTML = `
      <div class="top">
        <div class="lead">${this._narrow ? `<button class="icon menu" data-act="menu" title="Menu">${ICON.menu}</button>` : ""}
        <div class="title">Easy Alerts & Popups</div></div>
        <div class="tabs">${tabs.map(([k, l]) => { const sc = k === "status" ? st?.status : null, n = sc ? (sc.problems || 0) + (sc.gaps || 0) : 0;
          return `<button class="tab ${this._tab === k ? "on" : ""} ${n ? "needs" : ""}" data-act="tab" data-v="${k}"${n ? ` title="${sc.problems} problem(s), ${sc.gaps} gap(s) in your setup"` : ""}>${l}${n ? `<span class="tabn">${n}</span>` : ""}</button>`; }).join("")}</div>
      </div>
      ${this._msg ? `<div class="msg ${this._msg.err ? "err" : ""}">${esc(this._msg.text)}<button class="icon" data-act="msg-x">✕</button></div>` : ""}
      <div class="body v2">${!st ? `<div class="muted">Loading…</div>` : st.error ? `<div class="msg err">${esc(st.error)}</div>`
        : this._fi ? this._renderFileImport()
        : this._tab === "popups" ? (this._edit ? this._renderEditor() : this._ring ? this._renderRing() : this._renderPopups())
        : this._tab === "banners" ? (this._be ? this._renderBannerEditor() : this._renderBanners())
        : this._tab === "rulesets" || this._tab === "themes" ? this._renderLibrary(this._tab)
        : this._tab === "alerts" ? this._renderAlerts()
        : this._tab === "targets" ? (this._te ? this._renderTargetEditor() : this._imp ? this._renderImport() : this._renderTargets())
        : this._tab === "devices" ? this._renderDevices()
        : this._tab === "notifications" ? this._renderNotifications()
        : this._tab === "status" ? this._renderStatus()
        : this._addonMeta() ? this._renderAddon()
        : this._tab === "activity" ? this._renderActivity() : this._renderSettings()}${foot}</div>`;
    { // the tabs scroll on a narrow screen: keep the open one in view (it's the way back from an editor)
      const tb = this._root.querySelector(".tabs"), on = tb?.querySelector(".tab.on");
      if (tb && on && tb.scrollWidth > tb.clientWidth) tb.scrollLeft = Math.max(0, on.offsetLeft - tb.offsetLeft - (tb.clientWidth - on.offsetWidth) / 2);
    }
    if (this._edit) this._renderPreview();
    if (this._tab === "banners") { this._drawBanners(); this._stylePreview(); }
    if (this._le && (this._tab === "rulesets" || this._tab === "themes")) {
      const ed = this._root.getElementById("le-ed");
      if (ed) ed.replaceChildren(this._le.el || Object.assign(document.createElement("div"), { className: "muted pad", textContent: this._le.err || "Loading the editor…" }));
    } else if (this._tab === "rulesets" || this._tab === "themes") this._openLibrary(this._tab);
    if (this._tab === "alerts") { // the editor lives on across redraws
      if (!this._ae) this._openAlerts();
      const ed = this._root.getElementById("ae-ed");
      if (ed) ed.replaceChildren(this._ae?.el || Object.assign(document.createElement("div"), { className: "muted pad", textContent: this._ae?.err || "Loading the editor…" }));
      try { this._ae?.el?.requestUpdate?.(); } catch (_) {} // the styles may have come after it first drew
    }
    if (this._te && this._tab === "targets") { // the editor and preview elements live on across redraws
      const pv = this._root.getElementById("te-pv");
      for (const ed of this._root.querySelectorAll(".te-ed")) // one editor per part of the card settings
        ed.replaceChildren(this._te.els?.[ed.dataset.part] || Object.assign(document.createElement("div"), { className: "muted pad", textContent: this._te.err || "Loading the editor…" }));
      if (pv && this._te.pv) pv.replaceChildren(this._te.pv);
    }
    if (this._tab === "alerts") this._alertPreview();
    this._subsections();
  }

  /** Every editor's sections (Popups, Styles, Targets), and the Activity and Settings tabs' sections, are
   *  collapsible like the card editor's (Alerts, Rule Sets): all start closed; what's opened stays open on redraws.
   *  A new item opens its first section, where its name is. */
  _subsections() {
    const body = this._root.querySelector(".body");
    if (!body) return;
    const groups = [];
    for (const sec of body.querySelectorAll(".editor .form > section.grp, .editor .form > .hc > section.grp")) {
      const h = sec.querySelector(":scope > h4");
      if (h) groups.push([sec, h]);
    }
    if (this._addonMeta()) for (const sec of body.querySelectorAll(":scope > .hc.fold > section.grp")) { // an add-on's sections
      const h = sec.querySelector(":scope > h4");
      if (h) groups.push([sec, h]);
    }
    if (this._tab === "activity" || this._tab === "settings") { // h3 + what follows it, up to the next h3
      for (const h of [...body.querySelectorAll(":scope > h3, :scope > .hc.fold > h3")]) {
        const sec = document.createElement("section"); sec.className = "grp";
        h.before(sec); sec.appendChild(h);
        while (sec.nextSibling && !(sec.nextSibling.nodeType === 1 && (sec.nextSibling.matches("h3, .foot")))) sec.appendChild(sec.nextSibling);
        if (this._tab === "activity") {
          const n = sec.querySelectorAll(".item").length;
          h.insertAdjacentHTML("beforeend", ` <span class="sub-n">· ${n}</span>`);
        }
        groups.push([sec, h]);
      }
    }
    const fresh = (this._tab === "popups" && this._edit && !this._edit.old_name) || (this._tab === "banners" && this._be && !this._be.old_name)
      || (this._tab === "targets" && this._te && !this._te.old_name);
    if (this._tab === "banners" && !this._be) { // My styles / Preset styles: each card folds (open to start with)
      for (const card of body.querySelectorAll(":scope > .hc.fold")) {
        const h = card.querySelector(":scope > h2.fold-title");
        if (!h) continue;
        const key = `fold:${h.textContent.trim()}`;
        card.classList.add("cfold"); card.classList.toggle("shut", !!this._shutFolds?.has(key));
        h.dataset.act = "fold"; h.dataset.v = key;
      }
    }
    groups.forEach(([sec, h], i) => {
      const key = `${this._tab}:${h.firstChild?.textContent?.trim() || i}`;
      if (fresh && i === 0 && !this._subSeen?.has(key)) { (this._openSubs ||= new Set()).add(key); (this._subSeen ||= new Set()).add(key); }
      sec.classList.add("sub");
      sec.classList.toggle("open", !!this._openSubs?.has(key));
      h.classList.add("sub-h"); h.dataset.act = "sub"; h.dataset.v = key;
    });
  }

  // ── Banners: the banner library ─────────────────────────────────────────────
  _shared() { return globalThis.__easyAlertShared || null; }
  _bannerCssOnce() {
    const sh = this._shared();
    if (!sh?.bannerCss) return false;
    if (!this._dsAsked && sh.loadDesigns) { // the animated designs: load once, then draw again with them
      this._dsAsked = true;
      sh.loadDesigns().then(() => { this._root.getElementById("eac-banner-css")?.remove(); this._bannerCssOnce(); if (this._tab === "banners") this._render(); else if (this._tab === "alerts") this._alertPreview(); });
    }
    if (this._root.getElementById("eac-banner-css")) return true;
    const st = document.createElement("style"); st.id = "eac-banner-css";
    // the banner's own styles, with what the page needs: banners drawn in place, not fixed on the screen
    st.textContent = sh.bannerCss() + `.bslot .eac-ov-toast, .bslot .ead { max-width: 100%; animation: none; } .bslot { pointer-events: none; }`;
    this._root.appendChild(st);
    return true;
  }
  /** Fill every banner slot on the page with the real banner (the card's own drawing). */
  _drawBanners() {
    const sh = this._shared();
    if (!this._bannerCssOnce()) { // the card's code is still loading: try again shortly
      clearTimeout(this._bdT); this._bdT = setTimeout(() => { if (this._tab === "banners") this._drawBanners(); }, 400); return;
    }
    for (const slot of this._root.querySelectorAll(".bslot")) {
      let d;
      try { d = JSON.parse(slot.dataset.b || "{}"); } catch (_) { d = {}; }
      try { slot.replaceChildren(sh.bannerElement(d, this._hass)); } catch (err) { slot.textContent = String(err?.message || err); }
    }
  }
  _bannerSlot(d) { return `<div class="bslot" data-b="${esc(JSON.stringify(d))}"></div>`; }

  _designs() { return this._shared()?.designs?.() || []; }
  _designName(id) { return this._designs().find((d) => d.id === id)?.name || id; }

  _presets() { return this._shared()?.presetStyles?.() || []; }
  _presetName(id) { return this._presets().find((p) => p.id === id)?.name || id; }
  /** What a style looks like as a banner (the card's own drawing), with a message. */
  _styleSlot(st, msg, duration = 0) {
    const sb = this._shared()?.styleBanner?.(st) || {};
    return this._bannerSlot({ ...sb, message: msg || st.message || "Message", ...(st.title ? { title: st.title } : {}), duration });
  }
  /** The editor's preview shows the time-left bar (on a loop) when the style has one. */
  _pvDuration() {
    const b = this._be?.b || {};
    if (b.acknowledge || b.dismissible === false || b.timebar === "off") return 0;
    const n = Number(b.duration ?? 8);
    return Number.isFinite(n) && n > 0 ? n : 0;
  }

  _renderBanners() {
    const lib = Object.entries(this._state.styles || {}).sort(([a], [b]) => a.localeCompare(b));
    const uses = this._state.uses?.styles || {};
    const pre = this._presets();
    const kind = this._bkind === "Classic" ? "Classic" : "Modern";
    const fam = {};
    for (const p of pre.filter((x) => x.kind === kind)) (fam[p.family] ||= []).push(p);
    const order = kind === "Modern" ? ["Info", "Alerts", "Security", "People", "Power and devices", "Appliances", "Levels", "Weather", "Timers", "Style"] : ["Critical", "Warning", "Information", "Success", "Style", "Timer"];
    const fams = [...order.filter((f) => fam[f]), ...Object.keys(fam).filter((f) => !order.includes(f))];
    const cur = fams.includes(this._bfam) ? this._bfam : (fams.find((f) => f === (kind === "Modern" ? "Security" : "Critical")) || fams[0]);
    const pick = (p) => `
      <button class="bpick" data-act="sty-preset" data-v="${esc(p.id)}" title="Copy this style to your styles, then edit it">
        ${this._styleSlot({ look: p.id }, p.kind === "Classic" ? p.name : (this._designs().find((d) => d.id === p.design)?.message || p.name))}
        <div class="bcap"><span>${esc(p.name)}</span><span class="bcopy">${ICON.plus} Copy to my styles</span></div>
      </button>`;
    const presets = pre.length ? `<div class="bgrid small">${(fam[cur] || []).map(pick).join("")}</div>` : `<div class="muted">Loading…</div>`;
    return `
<div class="hc fold"><h2 class="fold-title">My styles</h2>
      <div class="row-head">
        <div class="muted">A style is an alert's look, in Easy Alert Card and as a banner, and how its banner behaves
          (place, size, timing, until acknowledged). It sets no priority: that's the alert's. Each alert picks one (Alerts
          tab); automations use <code>style: &lt;name&gt;</code>. A preset can be used as it is, by its id.</div>
<button class="btn" data-act="io-export" data-v="styles" title="Downloads every style as a file (to share or keep)">Export</button>
        <button class="btn" data-act="io-import" title="Adds styles from an export, as a file or pasted; you choose what to do with a name already in use">Import</button>
        <button class="btn primary" data-act="ban-new">${ICON.plus} New style</button>
      </div>
      ${lib.length ? `<div class="bgrid">${lib.map(([name, st]) => `
        <div class="bcard">
          ${this._styleSlot(st, st.message || st.name || name)}
          <div class="bfoot"><div class="grow"><div class="name">${esc(name)}</div><div class="pchips">${CHIP("mdi:palette-outline", this._presetName(st.look || "info"))}${st.design && st.design !== st.look ? CHIP("mdi:animation-outline", this._presetName(st.design) + " banner") : ""}${st.position ? CHIP("mdi:arrow-expand-all", st.position) : ""}${st.acknowledge ? CHIP("mdi:check-decagram-outline", "until acknowledged") : ""}${CHIP("mdi:alert-outline", (uses[name] || []).length ? `${uses[name].length} alert${uses[name].length === 1 ? "" : "s"}` : "not used", (uses[name] || []).length ? "" : "off")}</div></div>
            <div class="iacts">${IB("ban-here", name, "mdi:play-outline", "Preview: show it as a banner on this screen")}${IB("ban-edit", name, "mdi:pencil-outline", "Edit")}</div></div>
        </div>`).join("")}</div>`
        : `<div class="empty">No styles of your own yet. Copy a preset below, or <button class="btn primary" data-act="ban-new">${ICON.plus} New style</button></div>`}
      </div><div class="hc fold"><h2 class="fold-title">Preset styles</h2>
      <div class="muted">Ready-made, and locked: use one as it is, or copy it to your styles and change the copy. Modern ones are
        animated: they move for the first 2 seconds (each of your styles can change that); point at one to play it again.</div>
      <div class="ftabs">${["Modern", "Classic"].map((k) => `<button class="ftab ${k === kind ? "on" : ""}" data-act="ban-kind" data-v="${k}">${k} (${pre.filter((x) => x.kind === k).length})</button>`).join("")}</div>
      <div class="ftabs">${fams.map((f) => `<button class="ftab sub ${f === cur ? "on" : ""}" data-act="ban-fam" data-v="${esc(f)}">${esc(f)} (${(fam[f] || []).length})</button>`).join("")}</div>
      ${presets}</div>`;
  }

  _openBanner(name, b) {
    const bb = JSON.parse(JSON.stringify(b || { look: "soft" }));
    if (!bb.look) bb.look = bb.design || bb.theme || "info";
    delete bb.theme;
    delete bb.priority; // a style is only a look
    this._be = { old_name: b && name ? name : null, name: name || "", b: bb, dirty: !(b && name) };
    this._render();
  }

  _renderBannerEditor() {
    const e = this._be, b = e.b, saved = !e.dirty && e.old_name;
    const pre = this._presets();
    const row = (label, inner, help = "") => SROW(label, help, inner);
    const input = (k, ph = "", type = "text") => `<input data-bf="${k}" type="${type}" value="${esc(b[k] ?? "")}" placeholder="${esc(ph)}">`;
    const sel = (k, opts, first) => `<select data-bf="${k}"><option value="">${esc(first)}</option>${opts.map(([v, l]) => `<option value="${esc(v)}" ${String(b[k] ?? "") === v ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>`;
    const grouped = (k, cur, list, first) => `<select data-bf="${k}">${first ? `<option value="">${esc(first)}</option>` : ""}${
      Object.entries(list.reduce((g, p) => ((g[`${p.kind} · ${p.family}`] ||= []).push(p), g), {})).map(([fam, ps]) =>
        `<optgroup label="${esc(fam)}">${ps.map((p) => `<option value="${esc(p.id)}" ${cur === p.id ? "selected" : ""}>${esc(p.name)}</option>`).join("")}</optgroup>`).join("")}</select>`;
    const isDesign = !!this._designs().find((d) => d.id === (b.design || b.look)) || !!pre.find((p) => p.id === b.look && p.kind === "Modern");
    const lookP = pre.find((p) => p.id === b.look);
    const designs = pre.filter((p) => p.kind === "Modern");
    const pos = [["top-left", "Top left"], ["top", "Top"], ["top-right", "Top right"], ["center", "Centre"], ["bottom-left", "Bottom left"], ["bottom", "Bottom"], ["bottom-right", "Bottom right"]];
    return `
      <div class="editor ${this._narrow ? "narrow" : ""}">
        <div class="form">
          <div class="hc fold"><div class="fold-head"><h2 class="fold-title">${esc(e.name || "New style")}</h2><div class="tacts">
            <button class="btn ${saved ? "saved" : "accent"}" data-act="ban-save" id="bsavebtn">${saved ? "Saved" : "Save"}</button>
            <div class="iacts">${IB("ban-here-edit", null, "mdi:play-outline", "Preview: saves, then shows it on this screen")}${IB("ban-send-edit", null, "mdi:send-outline", "Test send: saves, then shows it on every open screen")}
            ${e.old_name ? IB("ban-dup", null, "mdi:content-copy", "Duplicate") + IB("ban-del", null, "mdi:delete-outline", "Delete this style", "del") : ""}</div></div></div><div class="fold-intro"><b>An alert's look</b>, in Easy Alert Card and as a banner, and how its banner behaves. Changes apply when you Save.</div>
          <section class="grp">
            <h4>Style</h4>
            ${row("Name", `<input data-bf="__name" value="${esc(e.name)}" placeholder="washer-done">`, `Alerts pick it on the Alerts tab; automations use <code id="bname">style: ${esc(e.name || "washer-done")}</code>. Lower case, numbers, _ or -.`)}
            ${row("Message", input("message", "The washer is done"), "Shown when an action gives none. An alert or automation usually gives its own.")}
            ${row("Second line", input("title", "Laundry"))}
          </section>
          <section class="grp">
            <h4>Look</h4>
            ${row("Look", grouped("look", b.look, pre, ""), "A classic look or an animated design: the alert's look in Easy Alert Card and as a banner.")}
            ${lookP?.kind === "Classic" ? row("Banner design", grouped("design", b.design || "", designs, "None (the classic banner)"), "An animated design for its banners, if you want one. The card keeps the classic look.") : ""}
            ${isDesign && (b.design || b.look) !== "soft" ? row("Animate", sel("animate", [["always", "Always"], ["off", "Off (still)"]], "The first 2 seconds (default)"))
              + row("Flow", sel("flow", [["right_to_left", "Right to left"]], "Left to right (default)"), "For designs whose colour flows across the banner.") : ""}
            ${row("Icon", input("icon", lookP?.icon || "mdi:bell"), "An icon (mdi:…), an emoji, or a picture's address. Empty: the look's own. An alert's own icon wins.")}
            ${row("Colour", `<input data-bf="color" type="text" value="${esc(b.color ?? "")}" placeholder="#ff9800">`, "The accent colour in the card. Empty: the look's own.")}
            ${row("Icon colour", input("icon_color", "#ffffff"))}
            ${row("Text colour", input("message_color", "#ffffff"))}
            ${b.badge === false ? "" : row("Badge", input("badge", "Information"), "The small word above the message. Empty: from the alert's priority.")}
            ${row("Image", input("image", "/local/poster.jpg"), "A banner's picture under the message: an address, or an entity (a camera, a media player's poster).")}
            ${row("Size", sel("scale", [["1.5", "1.5×"], ["2", "2×"], ["3", "3×"]], "1× (normal)"), "A banner's size: larger for a TV or a wall panel.")}
          </section>
          <section class="grp">
            <h4>Banner</h4>
            ${row("Position", sel("position", pos, "Top (default)"))}
            ${row("Edge margin", `${input("margin", "0", "number")}<span class="unit">px</span>`)}
            ${row("Width", `${input("width", "520")}<span class="unit">px</span>`, "At most this wide. A narrow banner in a corner looks like a toast.")}
            <label class="check"><input type="checkbox" data-bf="hide_badge" ${b.badge === false ? "checked" : ""}> Hide the badge (the small word above the message)</label>
            ${row("Closes after", `${input("duration", "8", "number")}<span class="unit">s</span>`, "0 = until closed")}
            ${b.acknowledge || b.dismissible === false || (b.duration !== undefined && b.duration !== "" && Number(b.duration) === 0) ? "" : row("Time-left bar", sel("timebar", [["shrink", "Right to left (the bar shrinks)"], ["off", "None"]], "Left to right (the bar grows, default)"), "The bar along the bottom while the banner counts down to closing.")
              + (b.timebar === "off" ? "" : `<label class="check"><input type="checkbox" data-bf="timebar_glow" ${b.timebar_glow !== false ? "checked" : ""}> Glow and pulse (a soft light and a slow pulse)</label>`)}
            <label class="check"><input type="checkbox" data-bf="acknowledge" ${b.acknowledge ? "checked" : ""}> Stays until acknowledged (an Acknowledge button; acknowledged on one screen, gone from all; several wait in turn, critical first)</label>
            ${b.acknowledge ? "" : `<label class="check"><input type="checkbox" data-bf="dismissible" ${b.dismissible !== false ? "checked" : ""}> Can be closed (✕)</label>`}
            ${row("Tap opens", input("tap", "/lovelace/0"), "Tapping the banner opens this page.")}
          </section>
          <section class="grp">
            <h4>In an automation</h4>
            <pre class="code" id="bcode">${esc(this._bannerYaml())}</pre>
            <button class="btn small" data-act="ban-copy">Copy</button>
          </section>
          </div>
        </div>
        <div class="side">
          <div class="pv-head">Preview</div>
          <div class="hint">As a banner:</div>
          <div class="pv-frame bpv">${this._styleSlot(this._bannerShown(), this._bannerShown().message, this._pvDuration())}</div>
          <div class="hint">In Easy Alert Card:</div>
          <div class="pv-frame"><div id="spv"></div></div>
          <div class="hint">Position, margin and tap are used on the screens only.</div>
        </div>
      </div>`;
  }

  /** The style in Easy Alert Card: a card with one alert, always on. */
  _stylePreview() {
    const e = this._be;
    if (!e) return;
    const host = this._root.getElementById("spv");
    if (!host) return;
    const sh = this._shared();
    const ent = Object.keys(this._hass?.states || {})[0];
    if (!sh?.styleTheme || !ent) return;
    if (!customElements.get("easy-alert-card")) { // the card's code loads when first needed
      if (!this._cardLoading) { this._cardLoading = true; globalThis.__easyAlertCardLoad?.().then(() => { this._cardLoading = false; this._stylePreview(); }).catch(() => { this._cardLoading = false; }); }
      return;
    }
    if (!e.pv) e.pv = document.createElement("easy-alert-card");
    try {
      e.pv.setConfig({ type: "custom:easy-alert-card", custom_themes: { __style: sh.styleTheme(e.b) }, overlay_mode: false,
        alerts: [{ entity: ent, state: this._hass.states[ent].state, message: e.b.message || "The washer is done", theme: "__style",
          ...(e.b.priority ? { priority: e.b.priority } : {}), ...(e.b.icon ? { icon: e.b.icon } : {}) }] });
      e.pv.hass = this._hass;
    } catch (_) {}
    if (e.pv.parentNode !== host) host.replaceChildren(e.pv);
  }

  /** A name for a copy of a preset that isn't taken yet (doorbell, doorbell-2…). */
  _freeName(base, taken = Object.keys(this._state.styles || {})) { return freeName(base, taken, "-", "banner"); }
  _bannerShown() { const b = this._be.b; return { ...b, message: b.message || "The washer is done", duration: b.duration ?? 8 }; }
  _bannerYaml() { return `action: ${DOMAIN}.show\ndata:\n  style: ${this._be.name || "washer-done"}\n  message: ${this._be.b.message || "The washer is done"}`; }
  _bannerRefresh() {
    const slot = this._root.querySelector(".bpv .bslot");
    if (slot) { const sb = this._shared()?.styleBanner?.(this._bannerShown()) || {}; slot.dataset.b = JSON.stringify({ ...sb, message: this._bannerShown().message, duration: this._pvDuration() }); this._drawBanners(); }
    this._stylePreview();
    const c = this._root.getElementById("bcode"); if (c) c.textContent = this._bannerYaml();
    const n = this._root.getElementById("bname"); if (n) n.textContent = `style: ${this._be.name || "washer-done"}`;
    const btn = this._root.getElementById("bsavebtn");
    if (btn) { const saved = !this._be.dirty && this._be.old_name; btn.textContent = saved ? "Saved" : "Save"; btn.classList.toggle("saved", !!saved); btn.classList.toggle("accent", !saved); }
  }
  _bannerClean() {
    const out = {};
    for (const [k, v] of Object.entries(this._be.b)) {
      if (v === "" || v == null) continue;
      if (["duration", "margin", "scale"].includes(k)) { const n = Number(v); if (Number.isFinite(n)) out[k] = n; continue; }
      if (k === "width" && /^\d+(\.\d+)?$/.test(String(v))) { out[k] = Number(v); continue; }
      out[k] = v;
    }
    if (out.dismissible === true) delete out.dismissible;
    if (out.timebar_glow !== false) delete out.timebar_glow; // on is the default
    if (out.acknowledge !== true) delete out.acknowledge; else { delete out.dismissible; delete out.duration; }
    return out;
  }
  async _bannerSave() {
    const e = this._be;
    try {
      const r = await this._ws({ type: `${DOMAIN}/admin/style_save`, name: e.name, old_name: e.old_name, style: this._bannerClean() });
      e.old_name = r.name; e.name = r.name; e.dirty = false;
      await this._reload(); this._toast(`Saved “${r.name}”.`); return true;
    } catch (err) { this._toast(err?.message || String(err), true); return false; }
  }
  async _bannerSend(name, here) {
    let id = "";
    try { id = localStorage.getItem("eac-device-id") || ""; } catch (_) {}
    const b = this._state.styles?.[name] || {};
    const data = { style: name, message: b.message || "Test from Easy Alerts & Popups" };
    if (here) { if (!id) { this._toast("This screen hasn't connected yet: reload the page, then try again.", true); return; } data.devices = [id]; }
    try {
      const r = await this._hass.callWS({ type: "call_service", domain: DOMAIN, service: "show", service_data: data, return_response: true });
      const res = r?.response || {};
      this._toast(res.screens ? `Shown on ${res.screens} screen(s).` : (res.reason || "Reached no screen."), !res.screens);
    } catch (err) { this._toast(err?.message || String(err), true); }
  }

  // ── Rule Sets / Themes: the libraries every alert shares, edited with the card's own editors ──────────────────
  _renderLibrary(kind) {
    const st = this._state, le = this._le?.kind === kind ? this._le : null;
    const uses = st.uses?.[kind === "rulesets" ? "rule_sets" : "themes"] || {};
    const items = kind === "rulesets" ? (st.rule_sets || []).map((r) => [String(r.id), r.name || r.id]) : Object.entries(st.themes || {}).map(([k, t]) => [k, t.name || k]);
    const saved = le && !le.dirty;
    return `
      <div class="hc fold"><div class="fold-head"><h2 class="fold-title">${kind === "rulesets" ? "Rule Sets" : "Themes"}</h2><div class="tacts">
        ${kind === "rulesets" ? `<button class="btn" data-act="io-export" data-v="rule_sets" title="Downloads every rule set as a file (to share or keep)">Export</button>
        <button class="btn" data-act="io-import" title="Adds rule sets from an export, as a file or pasted; you choose what to do with a name already in use">Import</button>` : ""}
        <button class="btn ${saved ? "saved" : "accent"}" data-act="lib-save" id="lsavebtn" ${le ? "" : "disabled"}>${saved ? "Saved" : "Save"}</button>
      </div></div>
      <div class="fold-intro">${kind === "rulesets"
          ? "Rule sets: which entities (or notifications) an alert covers. Every alert can use any of them; a change here changes it for all."
          : "Your themes (copies of the built-in ones with your own look). Every alert can use any of them."}</div>
      ${items.length ? `<div class="libuse">${items.map(([id, n]) => `<span class="chip">${esc(n)} <span class="muted">${(uses[id] || []).length ? "· " + esc(uses[id].join(", ")) : "· not used"}</span></span>`).join("")}</div>` : ""}
      <section class="grp grp-lib"><div id="le-ed"></div></section></div>`;
  }

  async _openLibrary(kind) {
    if (this._le?.kind === kind) return;
    const st = this._state;
    const conf = { type: "custom:easy-alert-card", alerts: [], rule_sets: JSON.parse(JSON.stringify(st.rule_sets || [])), custom_themes: JSON.parse(JSON.stringify(st.themes || {})) };
    const le = this._le = { kind, config: conf, dirty: false, el: null, err: "" };
    try {
      for (let i = 0; i < 40 && !globalThis.__easyAlertCardLoad; i++) await new Promise((r) => setTimeout(r, 250));
      if (!globalThis.__easyAlertCardLoad) throw new Error("Easy Alert Card isn't loaded on this page: reload the page.");
      await globalThis.__easyAlertCardLoad();
      const el = await customElements.get("easy-alert-card").loadEditor();
      if (!el) throw new Error("The card's editor didn't load.");
      if (this._le !== le) return;
      el.hass = this._hass; el.profileMode = true; el.libraryMode = kind === "rulesets" ? "rulesets" : "layout";
      el.libraryUses = st.uses?.[kind === "rulesets" ? "rule_sets" : "themes"] || {};
      el.setConfig(conf);
      el.addEventListener("config-changed", (ev) => {
        ev.stopPropagation();
        const c = ev.detail?.config;
        if (!c || this._le !== le) return;
        le.config = c; le.dirty = true;
        try { el.setConfig(c); } catch (_) {}
        const b = this._root.getElementById("lsavebtn"); if (b) { b.textContent = "Save"; b.classList.remove("saved"); b.classList.add("accent"); }
      });
      le.el = el;
    } catch (err) { le.err = err?.message || String(err); }
    this._render();
  }

  async _saveLibrary() {
    const le = this._le;
    if (!le) return;
    const msg = { type: `${DOMAIN}/admin/library_save` };
    if (le.kind === "rulesets") msg.rule_sets = le.config.rule_sets || []; else msg.themes = le.config.custom_themes || {};
    try { await this._ws(msg); le.dirty = false; await this._reload(); this._toast("Saved: every alert using them follows."); }
    catch (err) { this._toast(err?.message || String(err), true); }
  }

  // ── Alerts: the one alerts library, edited with the card's own editor ──────────────────────────────────────
  _renderAlerts() {
    const st = this._state, ae = this._ae, saved = ae && !ae.dirty;
    const used = {};
    for (const [n, t] of Object.entries(st.targets || {})) for (const id of t.ids || []) (used[id] ||= []).push(n);
    const unused = (st.alerts || []).filter((a) => !used[a.id]);
    return `
      <div class="atop">
        <div class="muted aintro">Every alert: what to watch, what it says, and how it shows (Show as). <b>Collections</b> (optional) bundle them, so a
          target can take many at once. Who sees them is set on the <a href="#" data-act="tab" data-v="targets">Targets</a> tab.</div>
      </div>
      ${(st.groups || []).length ? `<div class="libuse">${st.groups.map((g) => `<span class="chip"><ha-icon class="mi" icon="mdi:folder-outline"></ha-icon>${esc(g)} <span class="muted">· ${(st.alerts || []).filter((a) => (a.groups || []).includes(g)).length}</span></span>`).join("")}</div>` : ""}
      ${unused.length ? `<div class="hint warn">Not in any target yet, so no screen shows them: ${unused.map((a) => esc(a.name || a.id)).join(", ")}.</div>` : ""}
      <div class="editor ${this._narrow ? "narrow" : ""}">
        <div class="form"><section class="grp grp-ed hc"><div id="ae-ed"></div></section></div>
        <div class="side">
          <div class="pv-head">Preview</div>
          <div id="ae-pv-none" class="hint">Open an alert to see it here. ▶ on a row shows it as a banner on this screen.</div>
          <div id="ae-pv" style="display:none">
            <div class="hint" id="ae-pv-name"></div>
            <div id="ae-pv-pop" class="pv-pop" style="display:none"></div>
            <div id="ae-pv-bh" class="hint">As a banner:</div>
            <div class="pv-frame bpv" id="ae-pv-b"></div>
            <div class="hint">In Easy Alert Card:</div>
            <div class="pv-frame"><div id="ae-pv-c"></div></div>
            <div class="hint">With its own words, icon and priority, in its style. Placeholders such as {name} show the first
              entity it would match, or any entity.</div>
          </div>
        </div>
      </div>`;
  }

  async _openAlerts() {
    if (this._ae) return;
    const st = this._state;
    const conf = { type: "custom:easy-alert-card", alerts: JSON.parse(JSON.stringify(st.alerts || [])),
      rule_sets: JSON.parse(JSON.stringify(st.rule_sets || [])), custom_themes: JSON.parse(JSON.stringify(st.themes || {})) };
    const ae = this._ae = { config: conf, dirty: false, el: null, err: "" };
    try {
      const el = await this._cardEditor();
      if (this._ae !== ae) return;
      el.hass = this._hass; el.profileMode = true; el.libraryMode = "alerts"; el._groupNames = st.groups || [];
      // the tab's buttons, in the editor's Configured alerts box
      el.addEventListener("eac-lib-action", (ev) => { const { act, v } = ev.detail || {};
        if (act === "popup-here") this._send(v, true);
        else if (act === "alerts-save") this._saveAlerts().then(() => this._render()); else if (act === "alerts-export") this._exportAlerts(v === "one"); else if (act === "io-import") this._importFile(); });
      el.addEventListener("eac-alert-editing", () => setTimeout(() => this._alertPreview(), 0));
      el.setConfig(conf);
      el.addEventListener("config-changed", (ev) => {
        ev.stopPropagation();
        const c = ev.detail?.config;
        if (!c || this._ae !== ae) return;
        ae.config = c; ae.dirty = true;
        try { el.setConfig(c); } catch (_) {}
        setTimeout(() => this._alertPreview(), 0);
        this._aeButtons();
      });
      ae.el = el; this._aeButtons();
    } catch (err) { ae.err = err?.message || String(err); }
    this._render();
  }

  /** A library alert as a card draws it: its style as its look (and banner), its own priority, else Information. */
  _libView(a) {
    const sh = this._shared(), out = { ...a, priority: a.priority || "info" }, themes = {};
    delete out.id; delete out.groups;
    const st = a.style ? sh?.style?.(a.style) : null;
    if (st) { themes[a.style] = sh.styleTheme(st); out.theme = a.style; if (!a.popup && a.overlay !== false) out.banner = a.style; }
    return { alert: out, themes };
  }

  /** The Alerts tab's preview: the alert being edited, as a banner and in a card. */
  _alertPreview() {
    const ae = this._ae, el = ae?.el, sh = this._shared();
    const none = this._root.getElementById("ae-pv-none"), box = this._root.getElementById("ae-pv");
    if (!none || !box) return;
    const a = el && el._editingIndex >= 0 ? el._config?.alerts?.[el._editingIndex] : null;
    none.style.display = a ? "none" : ""; box.style.display = a ? "" : "none";
    if (!a || !sh?.bannerElement) return;
    const v = this._libView(a);
    const states = this._hass?.states || {};
    const ent = (a.entity && states[a.entity]) ? a.entity : Object.keys(states).find((e) => !e.startsWith("sun.")) || Object.keys(states)[0];
    const name = this._root.getElementById("ae-pv-name");
    if (name) name.textContent = a.name || a.message || "";
    if (!this._bannerCssOnce()) { clearTimeout(this._apT); this._apT = setTimeout(() => this._alertPreview(), 400); return; }
    // shown as a popup: it opens that popup and has no banner
    const pop = this._root.getElementById("ae-pv-pop"), bh = this._root.getElementById("ae-pv-bh"), bb = this._root.getElementById("ae-pv-b");
    const pn = String(a.popup || "").trim();
    if (pop) {
      pop.style.display = pn ? "" : "none";
      if (bh) bh.style.display = pn ? "none" : ""; if (bb) bb.style.display = pn ? "none" : "";
      if (pn) pop.innerHTML = this._state?.popups?.[pn]
        ? `<div class="hint"><b>Shown as the popup “${esc(pn)}”</b>, on the screens of its targets: no banner. ${IB("test-here", pn, "mdi:play-outline", "Show the popup on this screen")}</div>`
        : `<div class="hint warn">Shown as the popup “${esc(pn)}”, which doesn't exist: nothing shows. Pick another in Show as.</div>`;
    }
    // the banner
    const st = a.style ? sh.style?.(a.style) : null;
    const es = states[ent], fname = es?.attributes?.friendly_name || ent || "";
    // a notification's words are made up here: there's no notification to take them from
    const msg = String(a.message || a.name || "Alert").replace(/\{name\}/g, fname).replace(/\{entity\}/g, ent || "").replace(/\{state\}/g, es?.state ?? "")
      .replace(/\{title\}/g, "The notification's title").replace(/\{message\}/g, "The notification's message")
      .replace(/\{sent_by\}/g, "An automation").replace(/\{sent_to\}/g, "A phone");
    const own = String(a.badge_text ?? "").trim();
    const d = { ...(st ? sh.styleBanner(st) : {}), message: msg, priority: v.alert.priority, duration: 0,
      ...(a.icon ? { icon: a.icon } : {}),
      ...(a.badge_hide || a.show_badge === false ? { badge: false } : own ? { badge: own } : a.badge_label ? { badge: a.badge_label } : {}) };
    const b = this._root.getElementById("ae-pv-b");
    if (b) { b.innerHTML = this._bannerSlot(d); this._drawBanners(); } // drawn as the Styles tab draws banners
    // the card
    const host = this._root.getElementById("ae-pv-c");
    if (!host || !ent) return;
    if (!customElements.get("easy-alert-card")) { globalThis.__easyAlertCardLoad?.().then(() => this._alertPreview()); return; }
    ae.pv ||= document.createElement("easy-alert-card");
    try {
      const one = { ...v.alert, entity: ent, state: es?.state };
      for (const k of ["rule_set", "entity_filter", "device_class", "label_filter", "area_filter", "attribute", "operator", "on_change", "trigger_delay", "conditions", "time_range", "popup", "banner", "persistent", "group"]) delete one[k];
      ae.pv.setConfig({ type: "custom:easy-alert-card", alerts: [one], custom_themes: v.themes, overlay_mode: false });
      ae.pv.hass = this._hass;
    } catch (_) {}
    if (ae.pv.parentNode !== host) host.replaceChildren(ae.pv);
  }

  /** A file to download (and the same text copied, when the browser lets us). */
  _download(name, obj, copy = false) {
    const text = JSON.stringify(obj, null, 2);
    try {
      const url = URL.createObjectURL(new Blob([text], { type: "application/json" }));
      const link = document.createElement("a"); link.href = url; link.download = name;
      document.body.appendChild(link); link.click(); link.remove(); setTimeout(() => URL.revokeObjectURL(url), 5000);
    } catch (_) {}
    if (copy) navigator.clipboard?.writeText(text).catch(() => {});
  }
  _stamp() { return new Date().toISOString().slice(0, 16).replace(/[:T]/g, "-"); }

  /** One kind (styles, popups, rule_sets, targets) as an export file. */
  async _exportKind(kind) {
    try {
      const bk = await this._ws({ type: `${DOMAIN}/admin/backup` });
      const out = { easy_alerts_export: 1, kind: "export", version: bk.version, exported: bk.exported, [kind]: bk[kind] };
      const n = Array.isArray(bk[kind]) ? bk[kind].length : Object.keys(bk[kind] || {}).length;
      if (!n) { this._toast("Nothing to export yet.", true); return; }
      this._download(`easy-alerts-${kind.replace("_", "-")}-${this._stamp()}.json`, out);
      this._toast(`Exported ${n}.`);
    } catch (err) { this._toast(err?.message || String(err), true); }
  }

  /** Asks for a JSON file; resolves to its contents (null: none picked). */
  _readFile() {
    return new Promise((resolve, reject) => {
      const inp = document.createElement("input"); inp.type = "file"; inp.accept = ".json,application/json";
      inp.addEventListener("change", () => {
        const f = inp.files?.[0];
        if (!f) { resolve(null); return; }
        f.text().then((t) => { try { resolve(JSON.parse(t)); } catch (_) { reject(new Error("That file isn't JSON.")); } }, reject);
      });
      inp.click();
    });
  }

  async _importFile() {
    this._fi = { step: "source", text: "" }; // open a file, or paste what was exported
    this._render();
  }

  async _importFrom(how) {
    const fi = this._fi;
    let data;
    try {
      if (how === "file") data = await this._readFile();
      else {
        const t = String(fi?.text || "").trim();
        if (!t) { this._toast("Paste what was exported first.", true); return; }
        try { data = JSON.parse(t); } catch (_) { this._toast("That isn't an export: paste the whole file's text, from { to }.", true); return; }
      }
      if (!data) return;
      await this._importPlan(data);
    } catch (err) { this._toast(err?.message || String(err), true); }
  }

  async _importPlan(data) {
    try {
      const r = await this._ws({ type: `${DOMAIN}/admin/file_plan`, data });
      if (!r.items.length) { this._toast("There's nothing in that file to import (targets come back only with a backup).", true); return; }
      this._fi = { data, items: r.items, choices: Object.fromEntries(r.items.map((i) => [`${i.kind}:${i.key}`, i.exists ? "copy" : "add"])) };
      this._render();
    } catch (err) { this._toast(err?.message || String(err), true); }
  }

  _renderFileImport() {
    if (this._fi.step === "source") return `
      <div class="hc fold"><h2 class="fold-title">Import</h2>
        <div class="fold-intro">Alerts, styles, popups and rule sets from an export (Export on any tab), as a file or pasted.
          Nothing changes until you've chosen what to add.</div>
        ${SROW("From a file", "An export file (.json) on this device.", `<button class="btn" data-act="fi-file">Open a file…</button>`)}
        <div class="srow wide"><div class="sinfo"><div class="stitle">Paste it</div><div class="sdesc">The export's text, from { to }: from a
          message, a forum post or another Home Assistant.</div></div>
          <div class="sctl"><textarea data-fipaste rows="10" spellcheck="false" placeholder='{ "easy_alerts_export": 1, "alerts": [ … ] }'>${esc(this._fi.text || "")}</textarea>
          <div class="row-btns"><button class="btn primary" data-act="fi-paste">Continue</button></div></div></div>
      </div>`;
    const fi = this._fi, KIND = { alerts: "Alerts", styles: "Styles", popups: "Popups", rule_sets: "Rule sets" };
    const by = {};
    for (const i of fi.items) (by[i.kind] ||= []).push(i);
    const n = Object.values(fi.choices).filter((c) => c !== "skip").length;
    const row = (i) => {
      const k = `${i.kind}:${i.key}`, c = fi.choices[k];
      return `<div class="item"><div class="grow"><div class="name">${esc(i.name)}</div>
        <div class="muted">${i.exists ? `“${esc(i.key)}” is in use here` : "new here"}</div></div>
        <select data-fic="${esc(k)}" style="width:auto;flex:0 0 200px">${(i.exists ? [["copy", "Add as a copy"], ["replace", "Replace mine"], ["skip", "Skip"]] : [["add", "Add"], ["skip", "Skip"]])
          .map(([v, l]) => `<option value="${v}" ${c === v ? "selected" : ""}>${l}</option>`).join("")}</select></div>`;
    };
    return `
      <div class="hc fold"><div class="fold-head"><h2 class="fold-title">Import</h2><div class="tacts"><button class="btn" data-act="fi-close">Cancel</button>
        <button class="btn accent" data-act="fi-apply" ${n ? "" : "disabled"}>Import ${n}</button></div></div>
      <div class="fold-intro">From ${esc(fi.data.exported || "a file")}${fi.data.version ? ` (version ${esc(fi.data.version)})` : ""}. Nothing changes until you press Import.
        A copy gets a new name; alerts follow their rule set's, style's and popup's new names. Imported alerts aren't in any
        target yet: add them on the Targets tab.</div>
      ${Object.entries(by).map(([k, l]) => `<h3>${KIND[k] || k} <span class="muted">· ${l.length}</span></h3><div class="list">${l.map(row).join("")}</div>`).join("")}</div>`;
  }

  async _restoreFile() {
    try {
      const data = await this._readFile();
      if (!data) return;
      if (data.kind !== "backup") { this._toast("That's an export, not a backup: use Import on its tab.", true); return; }
      if (!confirm(`Replace your alerts, styles, popups, rule sets, targets and settings with the backup from ${data.exported || "this file"}?\n\nA backup of what you have now is downloaded first.`)) return;
      this._download(`easy-alerts-backup-before-restore-${this._stamp()}.json`, await this._ws({ type: `${DOMAIN}/admin/backup` }));
      const r = await this._ws({ type: `${DOMAIN}/admin/restore`, data });
      await this._reload();
      this._toast(`Restored: ${r.alerts} alerts, ${r.styles} styles, ${r.popups} popups, ${r.rule_sets} rule sets, ${r.targets} targets.`);
    } catch (err) { this._toast(err?.message || String(err), true); }
  }

  async _diagnostics() {
    try {
      this._download(`easy-alerts-diagnostics-${this._stamp()}.json`, await this._ws({ type: `${DOMAIN}/admin/diagnostics` }));
      this._toast("Diagnostics downloaded. It holds your logins' and devices' names: check it before sharing it publicly.");
    } catch (err) { this._toast(err?.message || String(err), true); }
  }

  /** Alerts as a JSON file (the one open, or all; unsaved changes included), with the styles, rule sets and targets
   *  they use, so they can be shared or looked at. Copied to the clipboard too. */
  _exportAlerts(one) {
    const st = this._state, ae = this._ae;
    const all = ae?.config?.alerts || st.alerts || [];
    const idx = ae?.el?._editingIndex;
    const alerts = one ? (idx >= 0 && all[idx] ? [all[idx]] : []) : all;
    if (!alerts.length) { this._toast(one ? "Open an alert first (or use Export all)." : "No alerts yet.", true); return; }
    const ids = new Set(alerts.map((a) => a.id).filter(Boolean));
    const styles = {}, rule_sets = [], targets = {};
    for (const a of alerts) if (a.style && st.styles?.[a.style]) styles[a.style] = st.styles[a.style];
    const rsIds = new Set(alerts.map((a) => (typeof a.rule_set === "string" ? a.rule_set : null)).filter(Boolean));
    for (const r of (ae?.config?.rule_sets || st.rule_sets || [])) if (rsIds.has(String(r.id))) rule_sets.push(r);
    for (const [n, t] of Object.entries(st.targets || {})) {
      const has = (t.ids || []).filter((i) => ids.has(i));
      if (has.length) { const { ids: _i, ...rest } = t; targets[n] = { ...rest, its_alerts: has }; }
    }
    // the latest Activity entries too: what was sent and when helps when something repeats
    const out = { easy_alerts_export: 1, version: st.version || "", exported: new Date().toISOString(), alerts, styles, rule_sets, targets,
      activity: (st.activity || []).slice(0, 50) };
    const text = JSON.stringify(out, null, 2);
    const name = one ? `easy-alert-${String(alerts[0].id || alerts[0].name || "alert").replace(/[^a-z0-9_-]+/gi, "-")}.json` : "easy-alerts.json";
    try {
      const url = URL.createObjectURL(new Blob([text], { type: "application/json" }));
      const link = document.createElement("a"); link.href = url; link.download = name;
      document.body.appendChild(link); link.click(); link.remove(); setTimeout(() => URL.revokeObjectURL(url), 5000);
    } catch (_) {}
    navigator.clipboard?.writeText(text).then(() => this._toast(`Exported ${alerts.length} alert(s) to ${name}, and copied.`),
      () => this._toast(`Exported ${alerts.length} alert(s) to ${name}.`));
  }

  /** The Alerts tab's buttons, drawn in the editor's Configured alerts box (Save shows whether there's anything to save). */
  _aeButtons() {
    const ae = this._ae, el = ae?.el;
    if (!el) return;
    const saved = !ae.dirty;
    el.libActions = [
      { act: "alerts-export", v: "one", label: "Export this alert", title: "Downloads the alert you have open, with its style, rule set and targets (to share or keep)" },
      { act: "alerts-export", v: "all", label: "Export all", title: "Downloads every alert, with the styles, rule sets and targets they use" },
      { act: "io-import", label: "Import", title: "Adds alerts (and their styles, rule sets, popups) from an export, as a file or pasted" },
      { act: "alerts-save", label: saved ? "Saved" : "Save", cls: saved ? "saved" : "accent", disabled: saved }];
    try { el.requestUpdate?.(); } catch (_) {}
  }

  async _saveAlerts() {
    const ae = this._ae;
    if (!ae) return;
    try {
      // the library's rule sets and themes can be edited from an alert too: they're saved with it
      await this._ws({ type: `${DOMAIN}/admin/library_save`, rule_sets: ae.config.rule_sets || [], themes: ae.config.custom_themes || {} });
      const alerts = (ae.config.alerts || []).map((a) => {
        if (!a || a.style || !a.theme) return a;
        const { theme, ...rest } = a; return { ...rest, style: theme }; // an alert's look is its style
      });
      const r = await this._ws({ type: `${DOMAIN}/admin/alerts_save`, alerts });
      ae.dirty = false; ae.config = { ...ae.config, alerts: r.alerts }; try { ae.el?.setConfig(ae.config); } catch (_) {} this._aeButtons();
      await this._reload(); this._toast("Saved: every screen and card showing them follows.");
    } catch (err) { this._toast(err?.message || String(err), true); }
  }

  async _cardEditor() {
    for (let i = 0; i < 40 && !globalThis.__easyAlertCardLoad; i++) await new Promise((r) => setTimeout(r, 250));
    if (!globalThis.__easyAlertCardLoad) throw new Error("Easy Alert Card isn't loaded on this page: reload the page.");
    await globalThis.__easyAlertCardLoad();
    const el = await customElements.get("easy-alert-card").loadEditor();
    if (!el) throw new Error("The card's editor didn't load.");
    return el;
  }

  // ── Targets: who sees which alerts, and how their cards look ──────────────────────────────────────────────
  _who(t) {
    const w = [];
    if (t.everyone) w.push("everyone");
    w.push(...(t.users || []), ...(t.devices || []).map((d) => this._devName(d)), ...(t.cards || []).map((c) => `card ${c}`));
    return w.join(", ") || "nobody yet";
  }
  // ── Notifications tab: every notification sent (Sent) and every one the automations and scripts can send (Sources) ──
  _ntState() {
    return (this._nt ||= { view: "sent", f: { kinds: "", since: 7 * 86400, search: "", recipient: null, rlabel: "", source: null, unknown: false },
      hist: null, src: null, live: false, rend: {}, never: false, sq: "", err: null });
  }

  async _ntLoad(which = "both") {
    const n = this._ntState();
    if (n.loading) return;
    n.loading = true; n.err = null;
    try {
      const jobs = [];
      if (which !== "hist") jobs.push(this._ws({ type: `${DOMAIN}/admin/notify_sources` }).then((r) => { n.src = r; }));
      if (which !== "src") jobs.push(this._ntHist(false));
      await Promise.all(jobs);
      if (n.live) await this._ntRenderTexts();
    } catch (err) { n.err = err?.message || String(err); }
    n.loading = false;
    this._render();
  }

  async _ntHist(more) {
    const n = this._ntState(), f = n.f;
    const KINDS = { phone: ["notify"], bell: ["persistent"], speech: ["speech"], popups: ["show"], alerts: ["alert"], own: ["own"],
      tests: ["test"], closed: ["close", "closed", "snooze", "snoozed"], setup: ["migration", "import", "restore"] };
    const r = await this._ws({ type: `${DOMAIN}/admin/notify_history`, offset: more ? n.hist.items.length : 0, limit: 50,
      sends_only: !f.kinds, unknown: !!f.unknown, ...(f.kinds ? { kinds: KINDS[f.kinds] } : {}),
      ...(f.since ? { since: Date.now() / 1000 - f.since } : {}), ...(f.search ? { search: f.search } : {}),
      ...(f.recipient ? { recipient: f.recipient } : {}), ...(f.source ? { source: f.source } : {}) });
    n.hist = more && n.hist ? { ...r, items: [...n.hist.items, ...r.items] } : r;
  }

  async _ntRenderTexts() {
    const n = this._ntState();
    const texts = [...new Set((n.src?.sources || []).flatMap((s) => s.calls.flatMap((c) => [c.title, c.message]))
      .filter((t) => t && (t.includes("{{") || t.includes("{%")) && !(t in n.rend)))];
    if (!texts.length) return;
    const r = await this._ws({ type: `${DOMAIN}/admin/notify_render`, texts });
    texts.forEach((t, i) => { n.rend[t] = r.texts[i]; });
  }

  _rcpName(x) {
    x = String(x || "");
    if (x.startsWith("notify.mobile_app_")) return x.slice(18).replace(/_/g, " ");
    if (x.startsWith("notify.")) return x.slice(7).replace(/_/g, " ");
    if (x.startsWith("target ") || x === "the bell" || x === "every screen") return x;
    return this._hass?.states?.[x]?.attributes?.friendly_name || this._devName(x) || x;
  }

  _rcpIcon(x) {
    x = String(x || "");
    return x.startsWith("notify.mobile_app_") ? "mdi:cellphone" : x.startsWith("notify.") ? "mdi:message-outline"
      : x.startsWith("media_player.") ? "mdi:speaker" : x === "the bell" ? "mdi:bell-outline" : x.startsWith("target ") ? "mdi:target"
      : x === "every screen" ? "mdi:monitor-multiple" : "mdi:monitor-cellphone";
  }

  /** Recipient chips: each one filters both views to it; a phone also names the Easy Alerts targets that use it. */
  _rcpChips(list) {
    const out = [];
    for (const x of list || []) {
      out.push(CHIPB("nt-rcp", x, this._rcpIcon(x), this._rcpName(x), "", `Everything for ${x}`));
      if (String(x).startsWith("notify.")) {
        const ph = String(x).slice(7);
        for (const [tn, t] of Object.entries(this._state?.targets || {})) if ((t.phones || []).includes(ph)) out.push(CHIP("mdi:target", `target ${tn}`));
      }
    }
    return out.join("");
  }

  _srcName(eid) {
    const s = (this._nt?.src?.sources || []).find((x) => x.entity_id === eid);
    return s?.name || this._hass?.states?.[eid]?.attributes?.friendly_name || eid;
  }

  _ntType(e) {
    const k = e.kind, to = e.to || [];
    if (e.by_us === "test send") return ["mdi:flask-outline", "Test send"];
    if (k === "notify") return to.length && to.every((x) => String(x).startsWith("notify.mobile_app_")) ? ["mdi:cellphone-message", "Phone"] : ["mdi:message-outline", "Notify"];
    return ({ persistent: ["mdi:bell-outline", "Bell"], speech: ["mdi:account-voice", "Speech"], alert: ["mdi:alert-circle-outline", "Alert started"],
      show: e.what === "popup" || e.view ? ["mdi:card-outline", "Popup"] : ["mdi:message-alert-outline", "Banner"],
      close: ["mdi:stop-circle-outline", "Closed by an action"], closed: ["mdi:close-circle-outline", e.how === "acknowledged" ? "Acknowledged" : "Closed"],
      snooze: ["mdi:sleep", "Snoozed"], snoozed: ["mdi:sleep", "Not sent: snoozed"] })[k] || ["mdi:cog-outline", "Setup"];
  }

  _renderNotifications() {
    const n = this._ntState(), sm = n.src?.summary;
    const seg = (v, l) => `<button class="${n.view === v ? "on" : ""}" data-act="nt-view" data-v="${v}">${l}</button>`;
    const strip = sm ? `<div class="pchips ntsum">
        ${CHIPB("nt-go", "sources", "mdi:file-tree-outline", `${sm.calls} notification${sm.calls === 1 ? "" : "s"} in ${sm.sources} automation${sm.sources === 1 ? "" : "s"} and scripts`)}
        ${CHIPB("nt-go", "today", "mdi:send-check-outline", `${sm.sent_today} sent today`)}
        ${CHIPB("nt-go", "never", "mdi:timer-sand-empty", `${sm.never} never sent in 30 days`, sm.never ? "" : "off")}
        ${CHIPB("nt-go", "unknown", "mdi:help-circle-outline", `${sm.unknown} from unknown sources`, sm.unknown ? "" : "off")}</div>` : "";
    const f = n.f, active = [
      f.recipient ? CHIPB("nt-unf", "recipient", "mdi:close", `To ${f.rlabel || this._rcpName(f.recipient)}`) : "",
      f.source ? CHIPB("nt-unf", "source", "mdi:close", `From ${this._srcName(f.source)}`) : "",
      f.unknown ? CHIPB("nt-unf", "unknown", "mdi:close", "Unknown source only") : "",
      n.view === "sources" && n.never ? CHIPB("nt-unf", "never", "mdi:close", "Never sent in 30 days") : ""].join("");
    return `<div class="hc fold"><h2 class="fold-title">Notifications</h2>
      <div class="fold-intro">Every notification Home Assistant sends (phones, the bell, speech, Easy Alerts' popups and banners), and every
        one your automations and scripts can send, joined: when each last sent, which never do, and what was sent from somewhere else.</div>
      ${strip}
      <div class="row-head ntbar"><div class="seg">${seg("sent", "Sent")}${seg("sources", "Sources")}</div>
        <input class="ntq" data-nts="search" placeholder="${n.view === "sent" ? "Search titles, messages, senders" : "Search names and messages"}" value="${esc(n.view === "sent" ? f.search : n.sq)}">
        ${IB("nt-refresh", null, "mdi:refresh", "Refresh")}</div>
      ${active ? `<div class="pchips">${active}</div>` : ""}
      ${n.err ? `<div class="msg err">${esc(n.err)}</div>` : ""}
      ${n.view === "sent" ? this._renderSent() : this._renderSources()}</div>`;
  }

  _renderSent() {
    const n = this._ntState(), f = n.f, h = n.hist;
    const opt = (v, l, cur) => `<option value="${v}" ${String(cur) === String(v) ? "selected" : ""}>${l}</option>`;
    const bar = `<div class="ntfil">
      <select data-nts="kinds">${[["", "Every send"], ["phone", "Phones and notify"], ["bell", "The bell"], ["speech", "Speech"],
        ["popups", "Popups and banners"], ["alerts", "Alerts started"], ["own", "Sent by Easy Alerts"], ["tests", "Test sends"],
        ["closed", "Closed and snoozed"], ["setup", "Setup changes"]].map(([v, l]) => opt(v, l, f.kinds)).join("")}</select>
      <select data-nts="since">${[[86400, "Last 24 hours"], [7 * 86400, "Last 7 days"], [30 * 86400, "Last 30 days"], [0, "Everything kept"]].map(([v, l]) => opt(v, l, f.since)).join("")}</select>
      <span class="muted">${h ? `${h.total} of ${h.kept} kept (the last ${h.days} days, up to ${h.max})` : ""}</span>
      ${h?.kept ? `<button class="btn small" data-act="nt-clear">Clear history</button>` : ""}</div>`;
    if (!h) return bar + `<div class="muted pad">Loading…</div>`;
    const from = (e) => {
      if (e.by_us) return e.by_us === "test send" ? "A test send from this page" : `Sent by Easy Alerts & Popups (${e.by_us})`;
      if (e.source) return `From ${this._srcName(e.source.entity_id)}`;
      if ((e.sent_by || []).length) return `From ${e.sent_by.map((x) => this._srcName(x)).join(", ")}`;
      if (["notify", "persistent", "speech"].includes(e.kind)) return "From an unknown source: not an automation or script (Node-RED, an integration, Developer tools…)";
      return e.kind === "show" ? "From an action call outside an automation or script" : "";
    };
    const text = (e) => e.kind === "show" || ["close", "closed", "snooze", "snoozed"].includes(e.kind)
      ? `${e.popup_id ? `<b>${esc(e.popup_id)}</b>` : ""}${e.title ? ` “${esc(e.title)}”` : ""}${e.message ? ` ${esc(e.message)}` : ""}`
      : `${e.title ? `<b>${esc(e.title)}</b>${e.message ? ": " : ""}` : ""}${esc(e.message ?? (h.text ? "" : "(message text not kept)"))}`;
    const plain = (r) => !r || /^(new|spoken|sent by Easy Alerts)/.test(r);
    const rows = h.items.map((e) => {
      const [ic, label] = this._ntType(e);
      return `<div class="item"><div class="ico"><ha-icon icon="${ic}"></ha-icon></div><div class="grow">
        <div class="name">${text(e) || esc(label)}</div>
        ${from(e) ? `<div class="muted">${esc(from(e))}</div>` : ""}
        <div class="pchips">${CHIP(ic, label, e.by_us ? "" : "")}
          ${this._rcpChips(e.to)}
          ${e.source ? CHIPB("nt-src", e.source.entity_id, "mdi:file-tree-outline", this._srcName(e.source.entity_id), "", "Its automation or script, in Sources") : ""}
          ${e.screens != null ? CHIP("mdi:monitor", `${e.screens} screen${e.screens === 1 ? "" : "s"}`, e.screens ? "" : "off") : ""}
          ${plain(e.result) ? "" : CHIP("mdi:information-outline", String(e.result).split(/[:(;]/)[0].trim())}
          ${CHIP("mdi:clock-outline", ago(e.t))}</div>
        ${plain(e.result) || !e.result ? "" : `<div class="muted small">${esc(e.result)}</div>`}
        ${e.reason ? `<div class="muted small">${esc(e.reason)}</div>` : ""}</div></div>`;
    }).join("");
    return bar + (rows ? `<div class="list">${rows}</div>${h.items.length < h.total ? `<button class="btn" data-act="nt-more">Show more (${h.total - h.items.length} left)</button>` : ""}`
      : `<div class="empty">Nothing ${f.kinds || f.recipient || f.source || f.unknown || f.search ? "matches these filters" : "sent in this time"} yet.</div>`);
  }

  _renderSources() {
    const n = this._ntState(), d = n.src;
    if (!d) return `<div class="muted pad">Loading…</div>`;
    const q = n.sq.trim().toLowerCase(), f = n.f;
    const txt = (t) => {
      if (!t) return "";
      if (!n.live || !(t.includes("{{") || t.includes("{%"))) return esc(t);
      const r = n.rend[t];
      return r == null ? `${esc(t)} <span class="pchip off">needs its run</span>` : esc(r);
    };
    const fits = (s, c) => (!n.never || c.never) && (!f.recipient || [].concat(f.recipient).some((x) => c.to.includes(x)))
      && (!q || `${s.name} ${s.entity_id} ${c.title} ${c.message} ${c.to.join(" ")}`.toLowerCase().includes(q));
    const groups = d.sources.map((s) => ({ s, calls: s.calls.filter((c) => fits(s, c)) }))
      .filter((g) => g.calls.length || (!n.never && !f.recipient && !q && g.s.via.length))
      .sort((a, b) => a.s.name.localeCompare(b.s.name));
    const kindChip = (s) => s.kind === "blueprint" ? CHIP("mdi:file-document-outline", "Blueprint") : s.kind === "ui" ? CHIP("mdi:pencil-ruler", "Made in the UI") : CHIP("mdi:code-braces", "YAML", "off");
    const call = (s, c) => {
      const st = c.stats || {};
      return `<div class="item"><div class="ico"><ha-icon icon="${this._ntType({ kind: c.type === "phone" || c.type === "notify" ? "notify" : c.type === "easy_alerts" ? "show" : c.type, to: c.to })[0]}"></ha-icon></div><div class="grow">
        <div class="name">${c.title ? `<b>${txt(c.title)}</b>${c.message ? ": " : ""}` : ""}${txt(c.message) || `<span class="muted">(no message)</span>`}</div>
        <div class="muted">${esc(c.action)}</div>
        <div class="pchips">${this._rcpChips(c.to)}
          ${c.templated ? CHIP("mdi:code-braces", "Recipient from a template") : ""}
          ${!c.enabled ? CHIP("mdi:power-off", "Switched off", "off")
            : c.never ? CHIP("mdi:timer-sand-empty", "Never sent in 30 days", "off")
            : st.last ? CHIPB("nt-src", s.entity_id, "mdi:clock-outline", `Last sent ${ago(st.last)}`, "", "Its sends, in Sent") : ""}
          ${st.d7 ? CHIP("mdi:counter", `${st.d7} in 7 days`) : ""}</div></div>
        <div class="iacts">${IB("nt-test", `${s.entity_id}|${c.path}`, "mdi:send-outline", "Test send: send it now, for real")}</div></div>`;
    };
    const body = groups.map(({ s, calls }) => `<section class="ntsrc">
      <div class="item ntsh"><div class="ico"><ha-icon icon="${s.domain === "script" ? "mdi:script-text-outline" : "mdi:robot-outline"}"></ha-icon></div>
        <div class="grow"><div class="name">${esc(s.name)}</div>
          <div class="muted">${esc(s.entity_id)}${s.used_by?.length ? ` · used by ${esc(s.used_by.map((x) => this._srcName(x)).join(", "))}` : ""}${s.via?.length ? ` · also notifies through ${esc(s.via.map((x) => this._srcName(x)).join(", "))}` : ""}</div>
          <div class="pchips">${CHIP(s.domain === "script" ? "mdi:script-text-outline" : "mdi:robot-outline", s.domain === "script" ? "Script" : "Automation")}
            ${kindChip(s)}${s.domain === "automation" ? CHIP("mdi:power", s.on ? "On" : "Off", s.on ? "" : "off") : ""}
            ${CHIPB("nt-src", s.entity_id, "mdi:history", "Its sends")}</div></div>
        <div class="iacts">${IB("nt-open", s.entity_id, "mdi:open-in-new", "Open in Home Assistant's editor")}</div></div>
      ${calls.length ? `<div class="list ntcalls">${calls.map((c) => call(s, c)).join("")}</div>` : ""}</section>`).join("");
    const unk = (d.unknown || []).filter((u) => !f.recipient || [].concat(f.recipient).includes(u.to));
    return `<div class="ntfil">${SWITCH('data-nts="live"', n.live, "Current values")}<span>Show titles and messages with their current values</span>
        <span class="muted">${d.read_at ? `Read ${esc(ago(d.read_at))}; read again when automations or scripts reload.` : ""}</span></div>
      ${body || `<div class="empty">${n.never ? "Every notification has been sent in the last 30 days." : "No automation or script sends a notification."}</div>`}
      ${unk.length && !n.never ? `<h3>Sent from somewhere else</h3><div class="muted">Sent, but not by any automation or script (Node-RED, an integration, Developer tools…).</div>
        <div class="list">${unk.map((u) => `<div class="item"><div class="ico"><ha-icon icon="${this._rcpIcon(u.to)}"></ha-icon></div><div class="grow">
          <div class="name">${esc(this._rcpName(u.to))}</div><div class="pchips">${CHIP("mdi:counter", `${u.count} sent`)}${CHIP("mdi:clock-outline", `last ${ago(u.last)}`)}
          ${CHIPB("nt-unk", u.to, "mdi:history", "Show them")}</div></div></div>`).join("")}</div>` : ""}`;
  }

  async _ntClick(act, v) {
    const n = this._ntState();
    if (act === "nt-view") { n.view = v; this._render(); return; }
    if (act === "nt-target") { // from the Targets tab: what reaches that target's phones
      const t = this._state?.targets?.[v];
      this._tab = "notifications"; n.view = "sources"; n.never = false;
      Object.assign(n.f, { recipient: (t?.phones || []).map((x) => `notify.${x}`), rlabel: `target ${v}'s phones`, source: null, unknown: false });
      await this._ntLoad(); return;
    }
    if (act === "nt-refresh") { n.rend = {}; await this._ntLoad(); return; }
    if (act === "nt-go") {
      if (v === "sources") { n.view = "sources"; n.never = false; }
      if (v === "never") { n.view = "sources"; n.never = true; }
      if (v === "today") { n.view = "sent"; Object.assign(n.f, { since: 86400, kinds: "", unknown: false, source: null, recipient: null }); await this._ntLoad("hist"); return; }
      if (v === "unknown") { n.view = "sent"; Object.assign(n.f, { unknown: true, since: 0, kinds: "", source: null }); await this._ntLoad("hist"); return; }
      this._render(); return;
    }
    if (act === "nt-rcp" || act === "nt-unk") {
      Object.assign(n.f, { recipient: v, rlabel: "", ...(act === "nt-unk" ? { unknown: true, since: 0, source: null } : {}) });
      if (act === "nt-unk") n.view = "sent";
      await this._ntLoad("hist"); return;
    }
    if (act === "nt-src") { n.view = "sent"; Object.assign(n.f, { source: v, unknown: false, since: 30 * 86400 }); await this._ntLoad("hist"); return; }
    if (act === "nt-unf") { if (v === "never") n.never = false; else n.f[v] = v === "unknown" ? false : null; await this._ntLoad("hist"); return; }
    if (act === "nt-more") { try { await this._ntHist(true); } catch (err) { this._toast(err?.message || String(err), true); } this._render(); return; }
    if (act === "nt-clear") {
      if (!confirm("Clear the whole notification history (and the popups' history)? It can't be undone.")) return;
      try { await this._ws({ type: `${DOMAIN}/admin/notify_history_clear` }); await this._ntLoad(); this._toast("History cleared."); }
      catch (err) { this._toast(err?.message || String(err), true); }
      return;
    }
    if (act === "nt-open") {
      const s = (n.src?.sources || []).find((x) => x.entity_id === v);
      const url = !s ? null : s.domain === "script" ? `/config/script/edit/${encodeURIComponent(s.entity_id.split(".")[1])}`
        : s.id ? `/config/automation/edit/${encodeURIComponent(s.id)}` : null;
      if (!url) { this._toast("It has no id (it's in a YAML file), so Home Assistant's editor can't open it.", true); return; }
      history.pushState(null, "", url); window.dispatchEvent(new CustomEvent("location-changed")); return;
    }
    if (act === "nt-test") {
      const i = v.indexOf("|"), eid = v.slice(0, i), path = v.slice(i + 1);
      try {
        const { preview: p } = await this._ws({ type: `${DOMAIN}/admin/notify_test`, entity_id: eid, path });
        const to = [].concat(p.target?.entity_id || [], p.data?.media_player_entity_id || []).join(", ");
        const lines = [`Send this now, for real, from ${this._srcName(eid)}?`, "", `${p.action}${to ? ` → ${to}` : ""}`,
          ...(p.data?.title ? [`Title: ${p.data.title}`] : []), `Message: ${p.data?.message ?? p.data?.media_content_id ?? ""}`,
          ...(p.errors?.length ? ["", "Can't be filled in now (it needs its automation's run), so sent as written:", ...p.errors] : [])];
        if (!confirm(lines.join("\n"))) return;
        await this._ws({ type: `${DOMAIN}/admin/notify_test`, entity_id: eid, path, confirm: true });
        this._toast("Sent. It's in Sent, marked as a test.");
        await this._ntLoad("hist");
      } catch (err) { this._toast(err?.message || String(err), true); }
    }
  }

  async _ntChange(t) {
    const n = this._ntState(), k = t.dataset.nts;
    if (k === "live") { n.live = t.checked; if (n.live) { try { await this._ntRenderTexts(); } catch (err) { this._toast(err?.message || String(err), true); } } this._render(); return; }
    if (k === "kinds" || k === "since") { n.f[k] = k === "since" ? Number(t.value) : t.value; await this._ntLoad("hist"); }
  }

  _ntInput(t) {
    const n = this._ntState();
    if (n.view === "sources") { n.sq = t.value; this._render(); return; }
    n.f.search = t.value;
    clearTimeout(this._ntTimer);
    this._ntTimer = setTimeout(() => this._ntLoad("hist"), 300);
  }

  /** How many of the automations' and scripts' notifications reach a target's phones (Targets tab). */
  _ntReach(t) {
    const src = this._nt?.src;
    if (!src || !(t.phones || []).length) return 0;
    const want = new Set(t.phones.map((p) => `notify.${p}`));
    return src.sources.reduce((a, s) => a + s.calls.filter((c) => c.to.some((x) => want.has(x))).length, 0);
  }

  _renderTargets() {
    const tg = Object.entries(this._state.targets || {}).sort(([a], [b]) => a.localeCompare(b));
    return `<div class="hc fold"><h2 class="fold-title">Targets</h2>
      <div class="row-head">
        <div class="muted">A target says who sees which alerts: everyone, some logins, some devices, or cards with a card ID.
          A screen gets the alerts of every target it matches (each alert once); a card shows its screen's alerts, or
          <code>target: &lt;card id&gt;</code> for a card of its own.</div>
        <button class="btn" data-act="io-export" data-v="targets" title="Downloads every target as a file, to look at or keep. Targets aren't imported one by one (their logins and devices are this house's): a backup (Settings) brings them back">Export</button>
        <button class="btn" data-act="imp-scan" title="See what an import would do; nothing changes until you apply it">Import from dashboards</button>
        <button class="btn primary" data-act="tgt-new">${ICON.plus} New target</button>
      </div>
      ${tg.length ? `<div class="list hc">${tg.map(([name, t]) => `
        <div class="item">
          <div class="grow"><div class="name">${esc(name)}</div>
            <div class="muted">${esc(this._who(t))}</div>
            <div class="pchips">${CHIP("mdi:alert-outline", `${(t.ids || []).length} alert${(t.ids || []).length === 1 ? "" : "s"}`)}
              ${(t.groups || []).map((g) => CHIP("mdi:folder-outline", g)).join("")}
              ${CHIP(t.banners === false ? "mdi:card-outline" : "mdi:message-alert-outline", t.banners === false ? "only in cards" : "banners and popups")}
              ${(t.phones || []).length ? CHIP("mdi:cellphone-message", `${t.phones.length} phone${t.phones.length === 1 ? "" : "s"}`) : ""}
              ${(t.speakers || []).length ? CHIP("mdi:speaker", `${t.speakers.length} speaker${t.speakers.length === 1 ? "" : "s"}`) : ""}
              ${this._ntReach(t) ? CHIPB("nt-target", name, "mdi:bell-ring-outline", `${this._ntReach(t)} automation notification${this._ntReach(t) === 1 ? "" : "s"} reach its phones`, "", "Show them on the Notifications tab") : ""}</div></div>
          <div class="iacts">${IB("tgt-edit", name, "mdi:pencil-outline", "Edit")}</div>
        </div>`).join("")}</div>`
        : `<div class="empty">No targets yet, so no screen shows any alert. <button class="btn primary" data-act="tgt-new">${ICON.plus} New target</button></div>`}</div>`;
  }

  _renderTargetEditor() {
    const e = this._te, t = e.t, saved = !e.dirty && e.old_name, st = this._state;
    const alerts = st.alerts || [];
    const inGroups = new Set(alerts.filter((a) => (a.groups || []).some((g) => (t.groups || []).includes(g))).map((a) => a.id));
    const count = new Set([...inGroups, ...(t.alerts || [])]).size;
    const tgl = (kind, on, label) => SWITCH(`data-tw="${kind}" data-v="1"`, on, label);
    return `
      <div class="editor ${this._narrow ? "narrow" : ""}">
        <div class="form">
          <div class="hc fold">
            <div class="fold-head"><h2 class="fold-title">${esc(e.name || "New target")}</h2><div class="tacts">
            <button class="btn ${saved ? "saved" : "accent"}" data-act="tgt-save" id="tsavebtn">${saved ? "Saved" : "Save"}</button>
            ${e.old_name ? `<div class="iacts">${IB("tgt-dup", null, "mdi:content-copy", "Duplicate")}${IB("tgt-del", null, "mdi:delete-outline", "Delete this target", "del")}</div>` : ""}</div></div>
            <div class="fold-intro"><b>Who sees which alerts.</b> Pick the screens (or card IDs) and the alerts; its phones and
              speakers get every alert in it. Changes apply when you Save.</div>
            ${SROW("Name", `Automations can send to it too: <code>targets: [${esc(e.name || "kitchen-tablet")}]</code>`,
              `<input data-tf="name" value="${esc(e.name)}" placeholder="kitchen-tablet">`)}
          <section class="grp">
            <h4>Devices &amp; Logins <span class="sub-n">${esc(t.everyone ? "every screen" : `${(t.users || []).length + (t.devices || []).length} screen(s)`)}${(t.cards || []).length ? ` · ${(t.cards || []).length} card ID(s)` : ""}${t.banners === false ? " · only in cards" : ""}</span></h4>
            ${SROW("Every screen", "Any login, on any device", tgl("everyone", t.everyone, "Every screen"))}
            ${t.everyone ? "" : SROW("Screens", "These logins (any device) and these devices (any login). Name devices on the Devices tab.", this._combo("t:who", "Search logins and devices…"))}
            ${SROW("Card IDs", "A card with <code>target: wall-left</code> shows the targets that list <code>wall-left</code>, on any screen.", this._combo("t:cards", "Type a card ID, e.g. wall-left"))}
            ${SROW("Banners and popups", "Also show these alerts over the page on these screens (each alert's Show as). Off: only in cards.", tgl("banners", t.banners !== false, "Banners and popups"))}
          </section>
          <section class="grp">
            <h4>Alerts <span class="sub-n">${count} alert${count === 1 ? "" : "s"}</span></h4>
            ${SROW("Alerts", (st.groups || []).length ? "Single alerts, or a whole collection: every alert in it, now and later." : "The alerts this target shows.",
              this._combo("t:alerts", (st.groups || []).length ? "Search alerts and collections…" : "Search alerts…"), true)}
          </section>
          <section class="grp">
            <h4>Speakers and phones <span class="sub-n">${(t.phones || []).length} phone(s) · ${(t.speakers || []).length} speaker(s)</span></h4>
            ${this._outputsHtml(t)}
          </section>
          </div>
          <div class="hc fold">
            <h2 class="fold-title">Its cards</h2>
            <div class="fold-intro">How the cards showing this target look and behave. When a screen has several targets, the most
              specific one's settings apply (card ID, then device, then login, then every screen).</div>
          ${CARD_PARTS.map(([k, title, sum]) => `<section class="grp"><h4>${title} <span class="sub-n">${sum}</span></h4><div class="te-ed" data-part="${k}"></div></section>`).join("")}
          </div>
        </div>
        <div class="side">
          <div class="pv-head">Preview</div>
          <div class="pv-frame"><div id="te-pv"></div></div>
          <div class="hint">A card showing this target, as it looks now.</div>
        </div>
      </div>`;
  }

  _outputsHtml(t) {
    const h = this._hass;
    const engines = Object.values(h?.states || {}).filter((x) => x.entity_id.startsWith("tts.")).map((x) => [x.entity_id, x.attributes.friendly_name || x.entity_id]);
    const spk = t.speakers || [];
    const eng = spk.find((x) => x.entity)?.engine || "", ntype = spk.find((x) => x.notify_service)?.notify_type || "";
    return `
      ${SROW("Phones", "Each alert in this target pushes to these phones (Companion app) when it starts.", this._combo("t:phones", "Search phones…"))}
      ${SROW("Speakers", "Each alert is spoken here when it starts: media players, or notify services such as Alexa.", this._combo("t:speakers", "Search media players and notify services…"))}
      ${spk.some((x) => x.entity) ? SROW("Voice", "The text-to-speech engine for the media players.", `<select data-to="engine"><option value="">The first text-to-speech engine</option>${engines.map(([v, l]) => `<option value="${esc(v)}" ${eng === v ? "selected" : ""}>${esc(l)}</option>`).join("")}</select>`) : ""}
      ${spk.some((x) => x.notify_service) ? SROW("Announce as", "How notify services speak (Alexa: announce plays a chime first).", `<select data-to="ntype"><option value="">tts</option><option value="announce" ${ntype === "announce" ? "selected" : ""}>announce</option></select>`) : ""}`;
  }

  /** The target editor's chip pickers (fields "t:…"): what's chosen, as option values. */
  _tGet(f) {
    const t = this._te?.t || {};
    switch (f) {
      case "t:who": return [...(t.users || []).map((u) => "u:" + u), ...(t.devices || []).map((d) => "d:" + d)];
      case "t:cards": return t.cards || [];
      case "t:alerts": return [...(t.groups || []).map((g) => "g:" + g), ...(t.alerts || []).map((a) => "a:" + a)];
      case "t:phones": return t.phones || [];
      case "t:speakers": return (t.speakers || []).map((x) => (x.entity ? "e:" + x.entity : "n:" + x.notify_service));
      default: return [];
    }
  }
  _tSet(f, vals) {
    const t = this._te.t, of = (p) => vals.filter((v) => v.startsWith(p)).map((v) => v.slice(2));
    if (f === "t:who") { t.users = of("u:"); t.devices = of("d:"); }
    else if (f === "t:cards") t.cards = [...new Set(vals.map((x) => x.trim().toLowerCase().replace(/[^a-z0-9_-]+/g, "-")).filter(Boolean))];
    else if (f === "t:alerts") { t.groups = of("g:"); t.alerts = of("a:"); }
    else if (f === "t:phones") t.phones = vals.map((x) => x.replace(/^notify\./, ""));
    else if (f === "t:speakers") {
      const old = t.speakers || [], eng = old.find((x) => x.entity)?.engine, nt = old.find((x) => x.notify_service)?.notify_type;
      t.speakers = vals.map((v) => old.find((x) => (x.entity ? "e:" + x.entity : "n:" + x.notify_service) === v)
        || (v.startsWith("e:") ? { entity: v.slice(2), ...(eng ? { engine: eng } : {}) } : { notify_service: v.slice(2), ...(nt ? { notify_type: nt } : {}) }));
    }
  }
  _tOptions(f) {
    const h = this._hass, st = this._state;
    if (f === "t:who") {
      const users = (this._users || []).map((u) => ({ value: "u:" + u.value, icon: "mdi:account-outline", label: u.label, hint: `login · ${u.hint || ""}` }));
      const devs = (st.devices || []).map((d) => ({ value: "d:" + (d.label || d.id), icon: "mdi:tablet-cellphone", label: (d.label || d.name || "Unnamed device"),
        hint: `device${d.label ? "" : " (unnamed)"} · ${d.user || "?"} · ${d.open ? "open now" : ago(d.last_seen)}` }));
      return [...users, ...devs.filter((d) => !d.hint.includes("unnamed")), ...devs.filter((d) => d.hint.includes("unnamed"))];
    }
    if (f === "t:cards") {
      const by = {};
      for (const [n, t] of Object.entries(st.targets || {})) for (const c of t.cards || []) (by[c] ||= []).push(n);
      return Object.keys(by).sort().map((c) => ({ value: c, label: c, hint: `in ${by[c].join(", ")}` }));
    }
    if (f === "t:alerts") {
      const al = st.alerts || [];
      const groups = (st.groups || []).map((g) => ({ value: "g:" + g, icon: "mdi:folder-outline", label: g, hint: `collection · ${al.filter((a) => (a.groups || []).includes(g)).length} alert(s)` }));
      const inG = new Set(al.filter((a) => (a.groups || []).some((g) => (this._te?.t?.groups || []).includes(g))).map((a) => a.id));
      return [...groups, ...al.map((a) => ({ value: "a:" + a.id, label: a.name || a.message || a.id,
        hint: [a.priority || "info", inG.has(a.id) ? "already in a collection you picked" : ""].filter(Boolean).join(" · ") }))];
    }
    const notify = Object.keys(h?.services?.notify || {}).sort();
    if (f === "t:phones") return notify.filter((x) => x.startsWith("mobile_app_")).map((x) => ({ value: x, icon: "mdi:cellphone", label: x.replace(/^mobile_app_/, ""), hint: `notify.${x}` }));
    if (f === "t:speakers") {
      const players = Object.values(h?.states || {}).filter((x) => x.entity_id.startsWith("media_player."))
        .map((x) => ({ value: "e:" + x.entity_id, icon: "mdi:speaker", label: (x.attributes.friendly_name || x.entity_id), hint: x.entity_id }))
        .sort((a, b) => a.label.localeCompare(b.label));
      const others = notify.filter((x) => !x.startsWith("mobile_app_") && !["notify", "persistent_notification", "send_message"].includes(x))
        .map((x) => ({ value: "n:" + x, icon: "mdi:bullhorn-outline", label: "notify." + x, hint: "a notify service (Alexa Media Player…)" }));
      return [...players, ...others];
    }
    return [];
  }

  async _openTarget(name, t) {
    const tt = JSON.parse(JSON.stringify(t || { everyone: false, users: [], devices: [], cards: [], groups: [], alerts: [], banners: true, phones: [], speakers: [], card: {} }));
    const conf = { type: "custom:easy-alert-card", ...(tt.card || {}), alerts: [] };
    const te = this._te = { old_name: t ? name : null, name: name || "", t: tt, config: conf, dirty: !t, el: null, pv: null, err: "" };
    this._render();
    try {
      const first = await this._cardEditor();
      if (this._te !== te) return;
      te.els = {};
      for (const [k] of CARD_PARTS) {
        const el = te.els[k] = Object.keys(te.els).length ? document.createElement(first.localName) : first;
        el.hass = this._hass; el.profileMode = true; el.targetMode = true; el.onlySection = k;
        el.setConfig(te.config);
        el.addEventListener("config-changed", (ev) => {
          ev.stopPropagation();
          const c = ev.detail?.config;
          if (!c || this._te !== te) return;
          te.config = c; te.dirty = true;
          for (const x of Object.values(te.els)) try { x.setConfig(c); } catch (_) {}
          this._targetSaveState(); this._targetPreview();
        });
      }
      te.el = first;
      te.pv = document.createElement("easy-alert-card");
      this._targetPreview();
    } catch (err) { te.err = err?.message || String(err); }
    this._render();
  }

  _targetPreview() {
    const te = this._te;
    if (!te?.pv) return;
    const st = this._state, t = te.t;
    const ids = new Set([...(st.alerts || []).filter((a) => (a.groups || []).some((g) => (t.groups || []).includes(g))).map((a) => a.id), ...(t.alerts || [])]);
    const themes = { ...(st.themes || {}) };
    const alerts = (st.alerts || []).filter((a) => ids.has(a.id)).map((a) => { const v = this._libView(a); Object.assign(themes, v.themes); return v.alert; });
    try { te.pv.setConfig({ ...te.config, type: "custom:easy-alert-card", alerts, rule_sets: st.rule_sets || [], custom_themes: themes, overlay_mode: false }); te.pv.hass = this._hass; } catch (_) {}
  }

  _targetSaveState() {
    const b = this._root.getElementById("tsavebtn");
    if (!b || !this._te) return;
    const saved = !this._te.dirty && this._te.old_name;
    b.textContent = saved ? "Saved" : "Save";
    b.classList.toggle("saved", !!saved); b.classList.toggle("accent", !saved);
  }

  async _targetSave() {
    const te = this._te;
    const card = { ...te.config }; delete card.type; delete card.alerts; delete card.rule_sets; delete card.custom_themes;
    try {
      const r = await this._ws({ type: `${DOMAIN}/admin/target_save`, name: te.name, old_name: te.old_name, target: { ...te.t, card } });
      te.old_name = r.name; te.name = r.name; te.dirty = false;
      await this._reload();
      this._toast(`Saved “${r.name}”. Its screens and cards show it now.`);
      return true;
    } catch (err) { this._toast(err?.message || String(err), true); return false; }
  }

  // ── Import: the dashboards' Easy Alert Cards into alerts and targets (a dry run first) ──
  _renderImport() {
    const im = this._imp;
    if (im.loading) return `<div class="muted">Looking through the dashboards…</div>`;
    if (im.done) {
      const d = im.done;
      return `
        <div class="hc fold"><div class="fold-head"><h2 class="fold-title">Imported</h2><div class="tacts"><button class="btn" data-act="imp-close">Done</button></div></div>
        <div class="fold-intro">${d.cards} card(s) now show ${d.targets.length} target(s): <b>${d.targets.map(esc).join(", ")}</b>, on ${d.dashboards.map(esc).join(", ")}. Their alerts are on the Alerts tab, each target listing its own.</div>
        <div class="muted">The dashboards as they were are saved in <code>${esc(d.backup_path)}</code> in your configuration folder.
          Reload your screens (a wall tablet too) to see the change.</div>
        <div class="row-btns"><button class="btn" data-act="imp-restore" data-v="${esc(d.backup)}">Undo: put the dashboards back</button></div></div>`;
    }
    const cards = im.cards || [];
    const can = cards.filter((c) => c.can_change);
    const row = (c, i) => `
      <div class="item imp">
        <input type="checkbox" data-imp="${i}" ${c.can_change && im.pick[i] ? "checked" : ""} ${c.can_change ? "" : "disabled"}>
        <div class="grow">
          <div class="name">${esc(c.dashboard_title)} <span class="muted">› ${esc(c.where)}</span></div>
          <div class="muted">${c.alerts} alert(s)${c.rule_sets ? ` · ${c.rule_sets} rule set(s)` : ""}${c.overlay ? ` · ${c.overlay}` : ""}${c.can_change ? "" : " · a YAML dashboard: change it by hand"}</div>
        </div>
        <label class="impname muted">Target <input data-impname="${i}" value="${esc(im.names[i])}" ${c.can_change ? "" : "disabled"}></label>
      </div>`;
    const picked = cards.filter((c, i) => c.can_change && im.pick[i]);
    const nProf = new Set(picked.map((c) => im.names[cards.indexOf(c)])).size;
    return `
      <div class="hc fold"><div class="fold-head"><h2 class="fold-title">Import from dashboards</h2><div class="tacts"><button class="btn" data-act="imp-close">Cancel</button>
        <button class="btn accent" data-act="imp-apply" ${picked.length ? "" : "disabled"}>Import ${picked.length} card(s)</button></div></div>
      <div class="fold-intro">A dry run: nothing has changed yet. Each card below has its own alerts. Importing puts them on the
        Alerts tab, makes a target with that name listing them, and leaves the card with just
        <code>target: &lt;name&gt;</code>, in the same place on its dashboard. Cards with the same settings get the same name,
        so they share one target. Every dashboard that changes is backed up first, and you can put it back afterwards.</div>
      ${cards.length ? `<div class="list" style="margin-top:12px">${cards.map(row).join("")}</div>
        <div class="muted" style="margin-top:8px">${picked.length} card(s) chosen → ${nProf} target(s).${cards.length - can.length ? ` ${cards.length - can.length} on YAML dashboards can't be changed here.` : ""}</div>`
        : `<div class="empty">No Easy Alert Card with its own alerts on your dashboards.</div>`}
      ${(im.backups || []).length ? `<h3>Earlier imports</h3><div class="list">${im.backups.map((b) => `<div class="item"><div class="grow">${esc(b.id.replace(/^(\d{4})(\d\d)(\d\d)-(\d\d)(\d\d)(\d\d)$/, "$1-$2-$3 $4:$5"))}<div class="muted">${esc(b.dashboards.join(", "))}</div></div>
        <button class="btn small" data-act="imp-restore" data-v="${esc(b.id)}">Put these dashboards back</button></div>`).join("")}</div>` : ""}</div>`;
  }

  async _importScan() {
    this._imp = { loading: true }; this._render();
    try {
      const r = await this._ws({ type: `${DOMAIN}/admin/import_scan` });
      this._imp = { cards: r.cards, backups: r.backups, pick: r.cards.map((c) => c.can_change), names: r.cards.map((c) => c.name) };
    } catch (err) { this._imp = null; this._toast(err?.message || String(err), true); }
    this._render();
  }

  async _importApply() {
    const im = this._imp, cards = im.cards;
    const items = cards.map((c, i) => ({ c, i })).filter(({ c, i }) => c.can_change && im.pick[i])
      .map(({ c, i }) => ({ dashboard: c.dashboard, path: c.path, sig: c.sig, name: im.names[i], where: c.where }));
    const names = [...new Set(items.map((x) => x.name))];
    if (!confirm(`Import ${items.length} card(s) into ${names.length} target(s) (${names.join(", ")})? The dashboards are backed up first.`)) return;
    try { const r = await this._ws({ type: `${DOMAIN}/admin/import_apply`, items }); this._imp = { done: r }; await this._reload(); }
    catch (err) { this._toast(err?.message || String(err), true); }
    this._render();
  }
  // ── New popup: blank, or a doorbell from an Easy Ring Styler card on a dashboard ─────────────────────────────
  _renderRing() {
    const r = this._ring;
    if (r.step === "choose") return `<div class="hc fold"><h2 class="fold-title">New popup</h2>
      <div class="fold-intro">Start from nothing, or from a doorbell card you already have.</div>
      <div class="list">
        <div class="item"><div class="ico"><ha-icon icon="mdi:card-plus-outline"></ha-icon></div><div class="grow">
          <div class="name">Blank popup</div><div class="muted">A dashboard view, cards or a banner, set up by hand.</div></div>
          <button class="btn" data-act="ring-blank">Choose</button></div>
        <div class="item"><div class="ico"><ha-icon icon="mdi:doorbell-video"></ha-icon></div><div class="grow">
          <div class="name">Doorbell (Easy Ring Styler)</div>
          <div class="muted">The live camera from one of your Easy Ring Styler cards, opened when the doorbell rings. No YAML.</div></div>
          <button class="btn primary" data-act="ring-start">Choose</button></div>
      </div></div>`;
    const states = this._hass?.states || {};
    const pick = r.cards?.[r.pick];
    const bell = pick?.config?.doorbell_entity;
    const body = r.loading ? `<div class="muted pad">Looking through your dashboards…</div>`
      : r.err ? `<div class="msg err">${esc(r.err)}</div>`
      : !r.cards.length ? `<div class="empty">No Easy Ring Styler card on any dashboard this page can read. Add one to a dashboard
          (dashboards in YAML or made by a strategy can't be read here), or start from a blank popup.</div>`
      : `<div class="list">${r.cards.map((f, i) => `<label class="item ringpick">
          <input type="radio" name="ringpick" data-ring="pick" value="${i}" ${i === r.pick ? "checked" : ""}>
          <div class="grow"><div class="name">${esc(ringLabel(f, states))}</div>
            <div class="muted">${esc(f.dashTitle)} › ${esc(f.viewTitle)}</div>
            <div class="pchips">${f.config.live_entity ? CHIP("mdi:cctv", f.config.live_entity) : ""}
              ${f.config.doorbell_entity ? CHIP("mdi:doorbell", f.config.doorbell_entity) : CHIP("mdi:doorbell", "no doorbell_entity", "off")}</div></div></label>`).join("")}</div>
        ${SROW("Also make the alert", bell ? `Opens this popup when ${esc(states[bell]?.attributes?.friendly_name || bell)} rings, on the screens of every target that shows banners.`
          : "This card has no doorbell_entity, so there's nothing to watch: send the popup from an automation instead.",
          SWITCH(`data-ring="alert" ${bell ? "" : "disabled"}`, r.alert && !!bell, "Also make the alert"))}
        <div class="row-btns"><button class="btn primary" data-act="ring-create" ${pick ? "" : "disabled"}>Create the doorbell popup</button></div>`;
    return `<div class="hc fold"><div class="fold-head"><h2 class="fold-title">Doorbell (Easy Ring Styler)</h2><div class="tacts"><button class="btn" data-act="ring-back">Cancel</button></div></div>
      <div class="fold-intro">Pick the card. The popup is a copy of it, set to start live with sound, titled “${RING_TITLE}”, closing after
        ${RING_DURATION} s. You can change everything in the popup's editor next.</div>${body}</div>`;
  }

  /** Easy Ring Styler is installed: its card is loaded here, or it's one of the dashboards' resources (this page
   *  doesn't load those: they load with a dashboard). */
  async _ringInstalled() {
    if (customElements.get("easy-ring-styler-card")) return true;
    if (this._ringRes === undefined) {
      try {
        const res = await this._ws({ type: "lovelace/resources" });
        this._ringRes = ringInResources(res);
        // load it here too, so the popup editor's preview can draw the card
        const url = this._ringRes && res.find((r) => ringInResources([r]))?.url;
        if (url && r_isModule(res, url)) import(url).catch(() => {});
      } catch (_) { this._ringRes = false; }
    }
    return this._ringRes;
  }

  async _ringClick(act, v) {
    if (act === "ring-back") { this._ring = null; this._render(); return; }
    if (act === "ring-blank") { this._ring = null; this._newEdit(null, {}); return; }
    if (act === "ring-start") {
      this._ring = { step: "pick", loading: true, cards: [], pick: -1, alert: true };
      this._render();
      try { this._ring.cards = await ringScan((m) => this._ws(m)); } catch (err) { this._ring.err = err?.message || String(err); }
      if (!this._ring) return;
      this._ring.loading = false;
      if (this._ring.cards.length === 1) this._ring.pick = 0;
      this._render(); return;
    }
    if (act === "ring-create") await this._ringCreate();
  }

  async _ringCreate() {
    const r = this._ring, f = r?.cards?.[r.pick];
    if (!f) return;
    const st = this._state, states = this._hass?.states || {};
    const name = freeName("doorbell", Object.keys(st.popups || {}), "-", "doorbell");
    const notes = [];
    try {
      await this._ws({ type: `${DOMAIN}/admin/popup_save`, name, popup: { card: ringPopupCard(f.config), title: RING_TITLE, duration: RING_DURATION } });
      if (r.alert) {
        const id = freeName("doorbell_ring", (st.alerts || []).map((a) => a.id), "_", "doorbell");
        const res = ringAlert(f.config, states, name, id);
        if (res.skip) notes.push(res.skip);
        else {
          await this._ws({ type: `${DOMAIN}/admin/alerts_save`, alerts: [...(st.alerts || []), res.alert] });
          const tg = Object.entries(st.targets || {}).filter(([, t]) => t.banners !== false);
          for (const [tn, t] of tg) {
            const { ids, ...keep } = t;
            await this._ws({ type: `${DOMAIN}/admin/target_save`, name: tn, old_name: tn, target: { ...keep, alerts: [...(t.alerts || []), id] } });
          }
          notes.push(tg.length ? `The alert “Doorbell” opens it on the screens of ${tg.map(([tn]) => tn).join(", ")}.`
            : "The alert “Doorbell” is made, but no target shows banners yet: add it to one on the Targets tab.");
        }
      }
      await this._reload();
      this._ring = null;
      this._newEdit(name, this._state.popups?.[name] || {});
      this._toast(`Made the popup “${name}”. ${notes.join(" ")} Check it, then ▶ to show it on this screen.`);
    } catch (err) { this._toast(err?.message || String(err), true); }
  }

  // ── Status: gaps and problems in what's set up ──────────────────────────────────────────────────────────────
  async _stLoad() {
    try { this._st = await this._ws({ type: `${DOMAIN}/admin/status` }); }
    catch (err) { this._st = { err: err?.message || String(err), found: [] }; }
    if (this._state) this._state.status = { problems: this._st.problems || 0, gaps: this._st.gaps || 0 };
    this._render();
  }

  // ── Add-ons: a separate integration's tab (Easy Alerts TV's TVs), drawn by its own module with this page's
  // helpers and classes, so it looks the same. The module exports createTab(ctx) → { render(), click(act, v, el),
  // change(el), load(), css? }. Its buttons use data-act="ao:<what>", its fields data-ao.
  _addonMeta(tab = this._tab) { return (this._state?.addons || []).find((a) => a.tab === tab) || null; }
  _addonInst(tab = this._tab) { return this._addons?.[tab]?.inst || null; }
  _renderAddon() {
    const meta = this._addonMeta(), box = (this._addons ||= {})[meta.tab] ||= {};
    if (box.inst) { try { return box.inst.render(); } catch (e) { return `<div class="hc fold"><h2 class="fold-title">${esc(meta.title)}</h2><div class="msg err">${esc(e?.message || e)}</div></div>`; } }
    if (box.err) return `<div class="hc fold"><h2 class="fold-title">${esc(meta.title)}</h2><div class="msg err">${esc(meta.title)} couldn't load: ${esc(box.err)}. Restart Home Assistant after updating it.</div></div>`;
    if (!box.loading) {
      box.loading = import(meta.module).then((m) => {
        const page = this, h = { SROW, SWITCH, CHIP, CHIPB, IB, esc, ago };
        box.inst = m.createTab({
          get hass() { return page._hass; }, get narrow() { return !!page._narrow; },
          active: () => page.isConnected && page._tab === meta.tab, ws: (msg) => page._ws(msg), h,
          render: () => { if (page._tab === meta.tab) page._render(); }, toast: (t, bad) => page._toast(t, !!bad),
        });
        if (box.inst.css && !this._root.getElementById(`ao-css-${meta.tab}`)) {
          const st = document.createElement("style"); st.id = `ao-css-${meta.tab}`; st.textContent = box.inst.css; this._root.appendChild(st);
        }
        box.inst.load?.();
      }).catch((e) => { box.err = e?.message || String(e); }).finally(() => this._render());
    }
    return `<div class="hc fold"><h2 class="fold-title">${esc(meta.title)}</h2><div class="muted pad">Loading…</div></div>`;
  }

  _renderStatus() {
    const s = this._st;
    const KIND = { alert: ["mdi:alert-outline", "Alert"], target: ["mdi:target", "Target"], popup: ["mdi:card-outline", "Popup"],
      automation: ["mdi:robot-outline", "Automation or script"], addon: ["mdi:puzzle-outline", "Add-on"] };
    const row = (f) => `<div class="item"><div class="ico"><ha-icon icon="${f.level === "problem" ? "mdi:alert-circle-outline" : "mdi:information-outline"}"></ha-icon></div>
      <div class="grow"><div class="name">${esc(f.name)}</div><div class="muted">${esc(f.text)}</div>
        <div class="pchips">${CHIP(KIND[f.kind]?.[0] || "", KIND[f.kind]?.[1] || f.kind)}${CHIP("", f.level === "problem" ? "Problem" : "Gap", f.level === "problem" ? "critical" : "warning")}</div></div>
      <div class="iacts">${IB("st-open", `${f.kind}|${f.key}`, "mdi:arrow-right", "Open it")}</div></div>`;
    const part = (lvl, title, intro) => {
      const l = (s?.found || []).filter((f) => f.level === lvl);
      return l.length ? `<h3>${title} <span class="muted">· ${l.length}</span></h3><div class="muted">${intro}</div><div class="list">${l.map(row).join("")}</div>` : "";
    };
    return `<div class="hc fold"><h2 class="fold-title">Status</h2>
      <div class="row-head"><div class="muted">What in your setup can't work, or doesn't reach anything yet. The Status tab is marked when
        there's something here. <b>Export</b> saves the findings with your setup as one file, to review or to ask for advice;
        <b>Copy</b> puts the same on the clipboard, to paste into a message.</div>
        <button class="btn" data-act="st-export" title="Downloads the findings, your setup and what they refer to, as one file">Export</button>
        <button class="btn" data-act="st-copy" title="Copies the same to the clipboard">Copy</button>
        ${IB("st-refresh", null, "mdi:refresh", "Check again")}</div>
      ${!s ? `<div class="muted pad">Checking…</div>` : s.err ? `<div class="msg err">${esc(s.err)}</div>`
        : !(s.found || []).length ? `<div class="empty"><ha-icon icon="mdi:check-circle-outline"></ha-icon> Everything is set up: no gaps or problems found.</div>`
        : part("problem", "Problems", "Something points at what isn't there (a popup, a style, a rule set, an entity, a phone), so it can't work.")
          + part("gap", "Gaps", "Set up, but not reaching anything yet.")}</div>`;
  }

  async _stOpen(v) {
    const i = v.indexOf("|"), kind = v.slice(0, i), key = v.slice(i + 1);
    const go = (tab) => { this._tab = tab; this._edit = null; this._te = null; this._ae = null; this._be = null; this._ring = null; };
    if (kind === "addon") { go(this._state?.addons?.find((a) => key.startsWith(`${a.id}|`) || key === a.id)?.tab || "status"); this._render(); this._addonInst()?.load?.(); return; }
    if (kind === "popup") { go("popups"); this._newEdit(key, this._state.popups?.[key] || {}); return; }
    if (kind === "target") { go("targets"); this._render(); this._openTarget(key, this._state.targets?.[key]); return; }
    if (kind === "automation") { go("notifications"); this._ntState().view = "sources"; this._ntState().sq = this._srcName(key) === key ? key : this._srcName(key); await this._ntLoad(); return; }
    if (kind === "alert") {
      go("alerts"); this._render();
      const idx = (this._state.alerts || []).findIndex((a) => a.id === key);
      const open = () => { const el = this._ae?.el; if (!el) return false; el._editingIndex = idx; el.requestUpdate?.(); return true; };
      if (idx >= 0 && !open()) { let n = 0; const t = setInterval(() => { if (open() || ++n > 40) clearInterval(t); }, 100); }
    }
  }

  _renderPopups() {
    const pops = Object.entries(this._state.popups || {}).sort(([a], [b]) => a.localeCompare(b));
    const what = (p) => p.view ? (this._dash.find((o) => o.value === p.view)?.label || p.view) : p.card ? "Cards" : `Banner: ${p.message || ""}`;
    const who = (p) => [...(p.targets || []).map((t) => `target ${t}`), ...(p.users || []), ...(p.devices || []).map((d) => this._devName(d))].join(", ") || "every open screen";
    return `<div class="hc fold"><h2 class="fold-title">Popups</h2>
      <div class="row-head">
        <div class="muted">Popups you define here are sent from any automation with <code>popup: &lt;name&gt;</code>.
          Anything else in the action overrides their settings.</div>
<button class="btn" data-act="io-export" data-v="popups" title="Downloads every popup as a file (to share or keep)">Export</button>
        <button class="btn" data-act="io-import" title="Adds popups from an export, as a file or pasted; you choose what to do with a name already in use">Import</button>
        <button class="btn primary" data-act="new">${ICON.plus} New popup</button>
      </div>
      ${pops.length ? `<div class="list">${pops.map(([name, p]) => `
        <div class="item">
          <div class="grow">
            <div class="name">${esc(name)}</div>
            <div class="muted">${esc(what(p))}</div>
            <div class="pchips">${CHIP("", p.priority || this._state.settings?.defaults?.priority || "info", p.priority || "info")}
              ${CHIP(p.view ? "mdi:view-dashboard-outline" : p.card ? "mdi:card-outline" : "mdi:message-alert-outline", p.view ? "Dashboard view" : p.card ? "Cards" : "Banner")}
              ${CHIP("mdi:monitor-cellphone", who(p))}
              ${(p.phones || []).length ? CHIP("mdi:cellphone-message", `${p.phones.length} phone${p.phones.length === 1 ? "" : "s"}`) : ""}
              ${p.duration != null ? CHIP("mdi:timer-outline", Number(p.duration) ? `${p.duration} s` : "until closed") : ""}</div>
          </div>
          <div class="iacts">${IB("test-here", name, "mdi:play-outline", "Preview: show it on this screen")}${IB("send", name, "mdi:send-outline", "Test send: send it now, to its own targets")}${IB("edit", name, "mdi:pencil-outline", "Edit")}</div>
        </div>`).join("")}</div>`
        : `<div class="empty">No popups yet. <button class="btn primary" data-act="new">${ICON.plus} New popup</button></div>`}</div>`;
  }

  _renderEditor() {
    const e = this._edit, p = e.popup;
    // A field row: the label beside its control (content width), help underneath
    const row = (label, inner, help = "") => SROW(label, help, inner);
    const input = (k, ph = "", type = "text") => `<input data-f="${k}" type="${type}" value="${esc(p[k] ?? "")}" placeholder="${esc(ph)}">`;
    const check = (k, label, def = false) => `<label class="check"><input type="checkbox" data-f="${k}" ${(p[k] ?? def) ? "checked" : ""}> ${label}</label>`;
    const mode = e.mode;
    const viewOpt = this._dash.find((o) => o.value === p.view);
    const D = this._state.settings?.defaults || {};
    const saved = !e.dirty && e.old_name;
    return `
      <div class="editor ${this._narrow ? "narrow" : ""}">
        <div class="form">
          <div class="hc fold"><div class="fold-head"><h2 class="fold-title">${esc(e.name || "New popup")}</h2><div class="tacts">
            <button class="btn ${saved ? "saved" : "accent"}" data-act="save" id="savebtn">${saved ? "Saved" : "Save"}</button>
            <div class="iacts">${IB("test-edit", null, "mdi:play-outline", "Preview: saves, then shows it on this screen")}${IB("send-edit", null, "mdi:send-outline", "Test send: saves, then sends it to its own targets")}
            ${e.old_name ? IB("duplicate", null, "mdi:content-copy", "Duplicate") + IB("delete", null, "mdi:delete-outline", "Delete this popup", "del") : ""}</div></div></div><div class="fold-intro"><b>A popup or banner automations send by name.</b> What it shows, how long, to whom and where. Changes apply when you Save.</div>
          <section class="grp">
            <h4>What it shows</h4>
            ${row("Name", `<input data-f="__name" value="${esc(e.name)}" placeholder="doorbell">`, `What automations use: <code>popup: ${esc(e.name || "doorbell")}</code>. Lower case, numbers, _ or -.`)}
            ${row("Shows", `<div class="seg">${[["view", "Dashboard view"], ["card", "Cards (YAML)"], ...(mode === "banner" ? [["banner", "Banner"]] : [])].map(([k, l]) =>
              `<button class="${mode === k ? "on" : ""}" data-act="mode" data-v="${k}">${l}</button>`).join("")}</div>`)}
            ${mode === "view" ? row("Dashboard view", this._combo("view", "Search your dashboards…"),
              p.view ? `<a href="/${esc(p.view)}" target="_top">Open it</a> · <a href="/${esc(p.view)}?edit=1" target="_top">Edit its cards</a> in the dashboard editor; the popup follows.`
                : "Build the popup as a dashboard view (a dashboard for popups can be hidden from the sidebar), then pick it here.")
              + row("Section", input("section", "all of the view"), "In a sections view: only the section with this heading, so one view can hold every popup. Empty = the whole view.") : ""}
            ${mode === "card" ? `<div class="frow col"><label>Cards</label><textarea data-f="__cardtext" rows="10" spellcheck="false" placeholder="type: picture-entity&#10;entity: camera.front_door&#10;camera_view: live">${esc(e.cardText)}</textarea></div>
              <div class="hint ${e.cardErr ? "errtxt" : ""}" id="carderr">${esc(e.cardErr || "Any card YAML, like a dashboard card's code editor.")}</div>` : ""}
            ${mode === "banner" ? row("Message", input("message", "Someone is at the front door")) + row("Theme", input("theme", "warning"), "An Easy Alert Card theme for the banner's look: info, warning, emergency, motion…") + row("Title", input("title"), "A second line under the message.")
              + row("Icon", input("icon", "mdi:bell"), "An icon (mdi:…), an emoji, or a picture's address (a source's logo).")
              + row("Image", input("image", "/local/poster.jpg"), "A picture under the message: an address, or an entity (a camera, a media player's poster).") : ""}
            ${mode !== "banner" ? `
              ${check("hide_title", "Hide the header (no title bar; the ✕ floats in the corner)")}
              ${p.hide_title ? "" : row("Title", input("title", mode === "view" ? (viewOpt ? "the view's title" : "") : ""), "Empty: the view's title. An automation can give the time.")}` : ""}
          </section>

          <section class="grp">
            <h4>Behaviour</h4>
            ${row("Priority", `<select data-f="priority"><option value="">Default (${esc(D.priority || "info")})</option>${PRIORITIES.map((x) => `<option value="${x}" ${p.priority === x ? "selected" : ""}>${x[0].toUpperCase() + x.slice(1)}</option>`).join("")}</select>`,
              "A higher open popup isn't replaced by a lower one; the lower one waits.")}
            ${row("Closes after", `${input("duration", String(D.duration ?? 30), "number")}<span class="unit">s</span>`, "0 = until closed")}
            ${mode !== "banner" ? row("Snooze button", `${input("snooze", String(D.snooze ?? 30), "number")}<span class="unit">min</span>`, "0 = no button") : ""}
            ${check("dismissible", "Can be closed (✕, tap outside, Escape)", true)}
            ${check("close_all", "Closed on one screen = closed on every screen")}
          </section>

          <section class="grp">
            <h4>Who gets it</h4>
            ${row("Targets", this._combo("targets", "Search targets…"), "Their logins and devices (a target that is everyone: every screen). Alerts that show this popup use their targets instead.")}
            ${row("Logins", this._combo("users", "Search users…"))}
            ${row("Devices", this._combo("devices", "Search devices…"), "No logins and no devices = every open screen. Name devices on the Devices tab.")}
            ${mode !== "banner" ? row("Phones", this._combo("phones", "Search phones…"), "Also a lock-screen notification with a camera snapshot; tapping it opens the view. Its targets' phones get it too.") : ""}
            ${mode !== "banner" && (p.phones || []).length ? row("Phones' picture", this._combo("phone_image", "Default: the first camera in it")) : ""}
          </section>

          <section class="grp">
            <h4>Placement</h4>
            ${row("Position", `<select data-f="position"><option value="">${mode === "banner" ? "Top (default)" : "Centre (default)"}</option>${[["top-left", "Top left"], ["top", "Top"], ["top-right", "Top right"], ["center", "Centre"], ["bottom-left", "Bottom left"], ["bottom", "Bottom"], ["bottom-right", "Bottom right"]].map(([v, l]) => `<option value="${v}" ${p.position === v ? "selected" : ""}>${l}</option>`).join("")}</select>`)}
            ${row("Edge margin", `${input("margin", mode === "banner" ? "0" : "16", "number")}<span class="unit">px</span>`, "Space from the screen edge, in a corner or against an edge.")}
            ${mode === "banner" ? row("Width", `${input("width", "520", "text")}<span class="unit">px</span>`, "At most this wide. A narrow banner in a corner looks like a toast.") : ""}
            ${mode !== "banner" ? check("modal", "Dim the page behind it (off: a toast, the page stays usable)", true) : ""}
            ${row("Tap opens", input("tap", "/lovelace/media"), mode === "banner" ? "Tapping the banner opens this page." : "Tapping the title bar opens this page.")}
          </section>

          ${mode !== "banner" ? `<section class="grp">
            <h4>Size and screen</h4>
            ${row("Width", input("width", "100"), "A share of the screen, or e.g. 600px")}
            ${row("Height", input("height", "auto"), "Empty = as tall as its cards")}
            ${check("wake", "Wake Kiosk Satellite tablets first", true)}
          </section>` : ""}

          <section class="grp">
            <h4>In an automation</h4>
            <pre class="code">action: ${DOMAIN}.show
data:
  popup: ${esc(e.name || "doorbell")}</pre>
            <button class="btn small" data-act="copy">Copy</button>
          </section>
          </div>
        </div>
        <div class="side">
          <div class="pv-head">Preview</div>
          <div class="pv-frame">${p.hide_title ? "" : `<div class="pv-title">${esc(p.title || (mode === "view" ? (p.section || viewOpt?.label?.split(" › ").pop()) : "") || "")}</div>`}<div id="pv"></div></div>
          <div class="hint">Close to how it looks; on a screen it's sized to fit, and cameras keep their shape.</div>
        </div>
      </div>`;
  }

  /** The Save button: accent while there's something to save, green "Saved" after. */
  _saveState() {
    const b = this._root.getElementById("savebtn");
    if (!b || !this._edit) return;
    const saved = !this._edit.dirty && this._edit.old_name;
    b.textContent = saved ? "Saved" : "Save";
    b.classList.toggle("saved", !!saved);
    b.classList.toggle("accent", !saved);
  }

  _combo(field, ph) {
    const tf = field.startsWith("t:");
    const multi = tf || EasyAlertPopupsPanel.MULTI.has(field);
    const v = tf ? this._tGet(field) : this._edit.popup[field];
    const chosen = multi ? (v || []) : (v ? [v] : []);
    const opts = tf ? this._tOptions(field) : this._options(field);
    const plain = (val) => opts.find((x) => x.value === val)?.label || (tf ? String(val).replace(/^[a-z]:/, "") : val);
    const label = (val) => { const o = opts.find((x) => x.value === val); return `${o?.icon ? `<ha-icon class="mi" icon="${o.icon}"></ha-icon>` : ""}${esc(o?.label || (tf ? String(val).replace(/^[a-z]:/, "") : val))}`; };
    return `<div class="combo" data-field="${field}">
      ${multi ? `<div class="chips">${chosen.map((c) => `<span class="chip">${label(c)}<button data-act="unpick" data-field="${field}" data-v="${esc(c)}">✕</button></span>`).join("")}</div>` : ""}
      <input class="combo-in" data-q="${field}" value="${esc(multi ? (this._q[field] || "") : (this._q[field] ?? (v ? plain(v) : "")))}" placeholder="${esc(ph)}" autocomplete="off">
      <div class="combo-list" data-list="${field}"></div>
    </div>`;
  }

  _renderCombo(field) {
    const list = this._root.querySelector(`[data-list="${field}"]`);
    if (!list) return;
    if (this._open !== field) { list.innerHTML = ""; list.classList.remove("open"); return; }
    const tf = field.startsWith("t:");
    const multi = tf || EasyAlertPopupsPanel.MULTI.has(field);
    const q = (this._q[field] || "").trim().toLowerCase();
    const have = new Set(tf ? this._tGet(field) : multi ? (this._edit.popup[field] || []) : []);
    let opts = (tf ? this._tOptions(field) : this._options(field)).filter((o) => !have.has(o.value));
    if (q && !(field === "view" && this._edit.popup.view && q === (this._options(field).find((o) => o.value === this._edit.popup.view)?.label || "").toLowerCase())) {
      opts = opts.filter((o) => `${o.label} ${o.hint || ""} ${o.value}`.toLowerCase().includes(q));
    }
    const custom = q && !opts.some((o) => o.value.toLowerCase() === q) && ["view", "users", "devices", "phones", "t:cards", "t:phones"].includes(field);
    list.innerHTML = opts.slice(0, 60).map((o) => `<div class="opt" data-pick="${esc(o.value)}" data-field="${field}"><b>${o.icon ? `<ha-icon class="mi" icon="${o.icon}"></ha-icon>` : ""}${esc(o.label)}</b>${o.hint ? `<small>${esc(o.hint)}</small>` : ""}</div>`).join("")
      + (custom ? `<div class="opt" data-pick="${esc(this._q[field].trim())}" data-field="${field}"><b>Use “${esc(this._q[field].trim())}”</b><small>not in the list</small></div>` : "")
      + (!opts.length && !custom ? `<div class="opt none">${q ? "Nothing matches" : "Nothing to choose"}</div>` : "");
    list.classList.add("open");
  }

  _renderDevices() {
    const ds = this._state.devices || [];
    return `<div class="hc fold"><h2 class="fold-title">Devices</h2>
      <div class="fold-intro">Every device that has opened Home Assistant with Easy Alerts & Popups. Name one to send popups
        to it alone (<code>devices: [kitchen-tablet]</code>), even when others use the same login. ${this._state.open_screens} screen(s) open now.</div>
      ${ds.length ? `<table class="tbl"><thead><tr><th>Name</th><th>Calls itself</th><th>Login</th><th>Card</th><th>Seen</th><th title="Banners until acknowledged: seconds each, and the critical cue">Acknowledge banners</th><th></th></tr></thead><tbody>
        ${ds.map((d) => `<tr>
          <td><input class="small-in" data-dev="${esc(d.id)}" value="${esc(d.label || "")}" placeholder="${esc(d.name || "")}"></td>
          <td>${esc(d.name || "")}</td><td>${esc(d.user || "?")}</td><td>${esc(d.card_version || "")}</td>
          <td>${d.open ? `<span class="badge on">open now</span>` : esc(ago(d.last_seen))}</td>
          <td class="nowrap"><input class="small-in tiny" type="number" min="1" max="60" data-devack="ack_cycle" data-v="${esc(d.id)}" value="${esc(d.ack_cycle ?? "")}" placeholder="${esc(this._state.settings?.ack_cycle ?? 3)} s" title="Seconds each (empty: the default)">
            <select class="small-in" data-devack="ack_cue" data-v="${esc(d.id)}" title="Critical cue"><option value="">Default cue</option>${CUE_OPTS.map(([v, l]) => `<option value="${v}" ${d.ack_cue === v ? "selected" : ""}>${l}</option>`).join("")}</select></td>
          <td class="nowrap"><button class="btn small" data-act="dev-test" data-v="${esc(d.id)}" ${d.open ? "" : "disabled"}>Test</button>
            <button class="btn icon-btn del" data-act="dev-forget" data-v="${esc(d.id)}" title="Forget this device">${ICON.trash}</button></td></tr>`).join("")}
      </tbody></table>` : `<div class="empty">No device has connected yet. Open Home Assistant on a device (after updating), and it appears here.</div>`}</div>`;
  }

  _renderActivity() {
    const st0 = this._state, act = st0.activity || [], sn = st0.snoozes || [];
    const icon = { show: "mdi:send-outline", close: "mdi:stop-circle-outline", closed: "mdi:close-circle-outline", snooze: "mdi:sleep", snoozed: "mdi:sleep",
      migration: "mdi:swap-horizontal", import: "mdi:import", restore: "mdi:backup-restore" };
    const line = (a) => {
      if (a.kind === "show") return `Sent <b>${esc(a.popup_id || "")}</b> ${a.title ? `“${esc(a.title)}” ` : ""}to ${a.screens ?? 0} screen(s)${(a.targets || []).length ? ` (${esc(a.targets.map((x) => this._devName(x)).join(", "))})` : ""}${(a.phones || []).length ? `, phones: ${esc(a.phones.join(", "))}` : ""}${a.reason ? `<div class="muted">${esc(a.reason)}</div>` : ""}`;
      if (a.kind === "close") return `Closed by an action${a.popup_id ? ` (<b>${esc(a.popup_id)}</b>)` : ""} on ${a.screens ?? 0} screen(s)`;
      if (a.kind === "closed" && a.how === "acknowledged") return `<b>${esc(a.popup_id || "banner")}</b> acknowledged on ${esc(a.device || "?")} (${esc(a.user || "?")})`;
      if (a.kind === "closed") return `<b>${esc(a.popup_id || "popup")}</b> closed by ${esc(a.how || "")} on ${esc(a.device || "?")} (${esc(a.user || "?")})`;
      if (a.kind === "snooze") return `<b>${esc(a.popup_id || a.key || "")}</b> snoozed ${a.minutes} min on ${esc(a.device || "?")} (${esc(a.user || "?")})`;
      if (a.kind === "snoozed") return `<b>${esc(a.popup_id || "")}</b> not sent: snoozed`;
      if (a.title) return `${esc(a.kind || "")}: ${esc(a.title)}`;
      return esc(JSON.stringify(a));
    };
    const ak = [...(this._state.acks || [])].sort((x, y) => ({ critical: 4, warning: 3, info: 2, low: 1 }[y.priority] || 2) - ({ critical: 4, warning: 3, info: 2, low: 1 }[x.priority] || 2) || (y.t || 0) - (x.t || 0));
    return `<div class="hc fold"><h2 class="fold-title">Activity</h2><div class="fold-intro">What is waiting, snoozed and shown on each screen now, the latest first. What was sent, and by
        what, is on the <button class="linkbtn" data-act="tab" data-v="notifications">Notifications</button> tab.</div>
      <h3>Waiting to be acknowledged</h3>
      ${ak.length ? `<div class="list">${ak.map((m) => `<div class="item"><div class="grow"><div class="name">${esc(m.message || m.title || m.popup_id)}
          ${m.priority ? `<span class="badge ${esc(m.priority)}">${esc(m.priority)}</span>` : ""}</div>
        <div class="muted">${esc(m.popup_id)} · sent ${esc(ago(Math.round((m.t || 0) / 1000)))}</div></div>
        <button class="btn small" data-act="ack-remove" data-v="${esc(m.popup_id)}" title="Take it off every screen (as easy_alerts.close does)">Remove</button></div>`).join("")}</div>`
        : `<div class="muted">Nothing is waiting.</div>`}
      <h3>Snoozed now</h3>
      ${sn.length ? `<div class="list">${sn.map((s) => `<div class="item"><div class="grow"><div class="name">${esc(s.kind === "popup" ? s.key.replace(/^(id|view):/, "") : s.key.split("||")[0])}</div>
        <div class="muted">${s.kind === "popup" ? "Popup" : "Card alert"} · ${esc(until(s.until))}</div></div>
        <button class="btn small" data-act="unsnooze" data-kind="${s.kind}" data-v="${esc(s.key)}">Unsnooze</button></div>`).join("")}</div>`
        : `<div class="muted">Nothing is snoozed.</div>`}
      <h3>Banners shown on screens <button class="btn small" data-act="reload">Refresh</button>${(st0.banner_log || []).length ? ` <button class="btn small" data-act="logs-clear">Clear log</button>` : ""} <button class="btn small" data-act="diag" title="Your setup, the logs and what Home Assistant sees now, as one file">Download diagnostics</button></h3>
      <div class="muted">Each alert banner a screen showed (the last 300, since Home Assistant started): the screen, the alert, what it
        matched and why. Two lines for one notification on one screen is a bug: please send the diagnostics.</div>
      ${(st0.banner_log || []).length ? `<div class="list">${st0.banner_log.map((b) => `<div class="item"><div class="ico"><ha-icon icon="mdi:message-alert-outline"></ha-icon></div><div class="grow">
        <div class="name">${esc(b.alert || "?")}${b.message ? ` <span class="muted">“${esc(b.message)}”</span>` : ""}</div>
        <div class="muted">${esc([b.device || "unnamed device", b.user, b.entity, b.source === "targets" ? "" : b.source, b.view].filter(Boolean).join(" · "))}</div>
        ${b.why ? `<div class="muted">→ ${esc(b.why)}</div>` : ""}</div><div class="muted nowrap">${esc(ago(Math.round(b.t)))}</div></div>`).join("")}</div>`
        : `<div class="muted">None since Home Assistant started.</div>`}
</div>`;
  }

  _renderSettings() {
    const st = this._state, d = st.settings?.defaults || {};
    return `<div class="hc fold"><h2 class="fold-title">Settings</h2>
      <h3>Back up &amp; restore</h3>
      <div class="muted">A backup is everything you set up here (alerts, styles, popups, rule sets, targets and these
        settings) in one file: keep one before a big change, or to move to a new Home Assistant. Restoring replaces what's
        here (a backup of it is downloaded first). Devices, history and logs aren't in it.</div>
      <div class="row-btns"><button class="btn" data-act="backup">Download backup</button>
        <button class="btn" data-act="restore">Restore from a backup…</button>
        <button class="btn" data-act="diag" title="Your setup, the screens, what Home Assistant sees now and the logs (Activity tab), to find a problem">Download diagnostics</button></div>
      <div class="muted">Diagnostics are also under Settings → Devices &amp; services → Easy Alerts &amp; Popups → ⋮ → Download diagnostics.</div>
      <h3>Sidebar</h3>
      <label class="check"><input type="checkbox" data-set="sidebar" ${st.settings?.sidebar ? "checked" : ""}> Show Easy Alerts & Popups in the sidebar</label>
      <div class="muted">Hidden, this page is still at Settings → Devices &amp; services → Easy Alerts & Popups → Configure.</div>
      <h3>Defaults</h3>
      <div class="muted">For every popup and action that doesn't set its own.</div>
      <div class="cols">
        <label class="field"><span>Closes after (s)</span><input data-def="duration" type="number" value="${esc(d.duration ?? "")}" placeholder="30 (banners 8)"></label>
        <label class="field"><span>Snooze button (min)</span><input data-def="snooze" type="number" value="${esc(d.snooze ?? "")}" placeholder="30"></label>
        <label class="field"><span>Priority</span><select data-def="priority"><option value="">info</option>${PRIORITIES.map((x) => `<option value="${x}" ${d.priority === x ? "selected" : ""}>${x}</option>`).join("")}</select></label>
      </div>
      <button class="btn primary" data-act="save-defaults">Save defaults</button>
      <h3>Banners until acknowledged</h3>
      <div class="muted">When several wait, the banner shows each in turn (critical first) for this long. While a critical one
        waits, the banner glows and / or pulses so it isn't missed. Each device can have its own (Devices tab).</div>
      <div class="cols">
        <label class="field"><span>Each shows for (s)</span><input data-ack="ack_cycle" type="number" min="1" max="60" value="${esc(st.settings?.ack_cycle ?? "")}" placeholder="3"></label>
        <label class="field"><span>Critical cue</span><select data-ack="ack_cue">${CUE_OPTS.map(([v, l]) => `<option value="${v}" ${(st.settings?.ack_cue || "glow_pulse") === v ? "selected" : ""}>${l}</option>`).join("")}</select></label>
      </div>
      <button class="btn primary" data-act="save-ack">Save</button>
      <h3>Notification history</h3>
      <div class="muted">What the Notifications tab keeps (across restarts): every notification sent, of every kind.</div>
      ${SROW("Keep for", "Days; older ones are removed.", `<input class="small-in tiny" type="number" min="1" max="365" data-hist="history_days" value="${esc(st.settings?.history_days ?? 30)}">`)}
      ${SROW("At most", "Entries; the oldest go first.", `<input class="small-in" type="number" min="100" max="50000" step="100" data-hist="history_max" value="${esc(st.settings?.history_max ?? 5000)}">`)}
      ${SROW("Keep the message text", "Off: only titles are kept.", SWITCH('data-hist="history_text"', st.settings?.history_text !== false, "Keep the message text"))}
      <button class="btn primary" data-act="save-hist">Save</button>
      <h3>Easy Alert Card</h3>
      <div>${st.card_source === "bundled" ? "The copy included in this integration is in use." : "A separately installed copy (the same or newer) is in use."}</div>
      ${st.stale_card ? `<div class="msg err">A separately installed Easy Alert Card (${esc(st.stale_card.theirs)}) is older, so the included one is used. Remove it in HACS, or update it. <a href="/config/repairs" target="_top">Repairs</a></div>` : ""}
</div>`;
  }

  // ── Preview ───────────────────────────────────────────────────────────────
  async _previewCard() {
    const e = this._edit, p = e.popup;
    if (e.mode === "card") return p.card || null;
    if (e.mode === "banner") return { type: "markdown", content: `**${p.message || "Banner"}**` };
    if (!p.view) return null;
    const [dash, vref] = String(p.view).replace(/^\//, "").split("/");
    let conf = this._dashConf[dash];
    if (!conf) { try { conf = this._dashConf[dash] = await this._ws({ type: "lovelace/config", url_path: dash === "lovelace" ? null : dash }); } catch (_) { return { type: "markdown", content: `Dashboard “${dash}” not found.` }; } }
    return viewToCard(conf, vref ?? "0", p.section)?.card || { type: "markdown", content: `No view “${vref}” on “${dash}”.` };
  }

  async _renderPreview() {
    const slot = this._root.getElementById("pv");
    if (!slot) return;
    const cfg = await this._previewCard();
    const key = JSON.stringify(cfg);
    if (this._pv && key === this._pvKey) { slot.replaceChildren(this._pv); return; }
    this._pvKey = key;
    if (!cfg) { this._pv = null; slot.innerHTML = `<div class="muted pad">Nothing to show yet.</div>`; return; }
    try {
      let el;
      if (customElements.get("hui-card")) {   // Home Assistant's card wrapper, as the popup itself uses
        el = document.createElement("hui-card");
        el.preview = false;
        el.config = cfg;
        el.hass = this._hass;
        if (typeof el.load === "function") el.load();
      } else if (typeof window.loadCardHelpers === "function") {
        el = (await window.loadCardHelpers()).createCardElement(cfg);
        el.hass = this._hass;
      } else throw new Error("Home Assistant's cards aren't loaded on this page yet: open a dashboard once, then come back.");
      this._pv = el;
      const now = this._root.getElementById("pv");
      if (now && this._pvKey === key) now.replaceChildren(el);
    } catch (err) { slot.innerHTML = `<div class="errtxt pad">${esc(err?.message || err)}</div>`; }
  }

  // ── Events ────────────────────────────────────────────────────────────────
  _toast(text, err = false) {
    this._msg = { text, err };
    this._render();
    clearTimeout(this._mt);
    // Gone after 4 s, without redrawing the page (that would take the cursor out of a field being typed in)
    if (!err) this._mt = setTimeout(() => { this._msg = null; this._root?.querySelector(".msg")?.remove(); }, 4000);
  }

  _newEdit(name, p) {
    const popup = JSON.parse(JSON.stringify(p || {}));
    this._q = {};
    this._pv = null; this._pvKey = "";
    this._edit = { old_name: name || null, name: name || "", popup, mode: popup.view ? "view" : popup.card ? "card" : popup.message && !name ? "banner" : popup.message ? "banner" : "view",
      cardText: "", cardErr: "", dirty: !name };
    if (popup.card) this._ws({ type: `${DOMAIN}/admin/yaml`, value: popup.card }).then((r) => { if (this._edit?.popup === popup) { this._edit.cardText = r.text; this._render(); } }).catch(() => {});
    this._render();
  }

  _clean(p, mode) {
    const out = {};
    for (const [k, v] of Object.entries(p)) {
      if (v === "" || v == null || (Array.isArray(v) && !v.length)) continue;
      if (mode !== "view" && k === "view") continue;
      if (mode !== "card" && k === "card") continue;
      if (mode !== "banner" && ["message", "theme", "icon", "image"].includes(k)) continue;
      if (mode !== "view" && k === "section") continue;
      if (mode === "banner" && k === "modal") continue;
      if (["duration", "snooze", "margin"].includes(k)) { const n = Number(v); if (!Number.isFinite(n)) continue; out[k] = n; continue; }
      if (["width", "height"].includes(k) && /^\d+(\.\d+)?$/.test(String(v))) { out[k] = Number(v); continue; }
      out[k] = v;
    }
    if (out.wake === true) delete out.wake;
    if (out.modal === true) delete out.modal;
    if (out.dismissible === true) delete out.dismissible;
    if (out.hide_title !== true) delete out.hide_title;
    if (out.close_all !== true) delete out.close_all;
    if (out.hide_title) delete out.title;
    return out;
  }

  async _save() {
    const e = this._edit;
    if (e.mode === "card" && e.cardErr) { this._toast("Fix the cards' YAML first.", true); return false; }
    try {
      const r = await this._ws({ type: `${DOMAIN}/admin/popup_save`, name: e.name, old_name: e.old_name, popup: this._clean(e.popup, e.mode) });
      e.old_name = r.name; e.name = r.name; e.dirty = false;
      await this._reload();
      this._toast(`Saved “${r.name}”.`);
      return true;
    } catch (err) { this._toast(err?.message || String(err), true); return false; }
  }

  async _send(name, here) {
    let id = "";
    try { id = localStorage.getItem("eac-device-id") || ""; } catch (_) {}
    const data = { popup: name };
    if (here) { if (!id) { this._toast("This screen hasn't connected yet: reload the page, then try again.", true); return; } data.devices = [id]; data.users = []; }
    try {
      const r = await this._hass.callWS({ type: "call_service", domain: DOMAIN, service: "show", service_data: data, return_response: true });
      const res = r?.response || {};
      this._toast(res.screens ? `Sent to ${res.screens} screen(s)${(res.phones || []).length ? ` and ${res.phones.length} phone(s)` : ""}.` : (res.reason || "Reached no screen."), !res.screens);
    } catch (err) { this._toast(err?.message || String(err), true); }
  }

  async _onClick(ev) {
    const pick = ev.target.closest("[data-pick]");
    if (pick) {
      const f = pick.dataset.field, v = pick.dataset.pick;
      if (f.startsWith("t:") && this._te) {
        this._tSet(f, [...new Set([...this._tGet(f), v])]); this._q[f] = ""; this._te.dirty = true;
        this._render(); this._targetPreview(); this._root.querySelector(`[data-q="${f}"]`)?.focus(); return;
      }
      const p = this._edit.popup;
      if (EasyAlertPopupsPanel.MULTI.has(f)) { p[f] = [...new Set([...(p[f] || []), v])]; this._q[f] = ""; }
      else { p[f] = v; delete this._q[f]; this._open = null; this._noRefocus = true; }
      this._edit.dirty = true;
      this._render();
      this._noRefocus = false;
      if (EasyAlertPopupsPanel.MULTI.has(f)) { const inp = this._root.querySelector(`[data-q="${f}"]`); inp?.focus(); }
      return;
    }
    const b = ev.target.closest("[data-act]");
    if (!b) return;
    const act = b.dataset.act, v = b.dataset.v;
    if (act?.startsWith("ao:")) { try { await this._addonInst()?.click(act.slice(3), v, b); } catch (e) { this._toast(e?.message || String(e), true); } return; }
    if (act === "menu") { this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true })); return; }
    if (act === "fold") { const o = (this._shutFolds ||= new Set()); if (o.has(v)) o.delete(v); else o.add(v); b.closest(".hc.fold")?.classList.toggle("shut", o.has(v)); return; }
    if (act === "sub") { // open / close a section (kept across redraws)
      const o = (this._openSubs ||= new Set());
      if (o.has(v)) o.delete(v); else o.add(v);
      b.closest("section.sub")?.classList.toggle("open", o.has(v)); return;
    }
    if (act === "tab") {
      if ((this._te?.dirty || this._be?.dirty || this._ae?.dirty || this._edit?.dirty) && !confirm("Leave without saving?")) return;
      if (this._le?.dirty && !confirm("Leave without saving?")) return;
      this._tab = v; this._edit = null; this._te = null; this._ae = null; this._be = null; this._imp = null; this._le = null; this._ring = null; this._fi = null; this._pv = null; this._render(); if (v !== "popups") this._reload(); if (v === "notifications" || v === "targets") this._ntLoad(v === "targets" ? "src" : "both"); if (v === "status") { this._st = null; this._stLoad(); } this._addonInst(v)?.load?.(); return;
    }
    if (act.startsWith("nt-")) { await this._ntClick(act, v); return; }
    if (act === "st-refresh") { this._st = null; this._render(); await this._stLoad(); return; }
    if (act === "st-open") { await this._stOpen(v); return; }
    if (act === "st-export" || act === "st-copy") {
      try {
        const r = await this._ws({ type: `${DOMAIN}/admin/status_export` });
        const note = " It holds your logins' and devices' names: check it before sharing it publicly.";
        if (act === "st-export") { this._download(`easy-alerts-status-${this._stamp()}.json`, r); this._toast(`Exported ${r.problems} problem(s) and ${r.gaps} gap(s) with your setup.${note}`); }
        else { await navigator.clipboard.writeText(JSON.stringify(r, null, 2)); this._toast(`Copied ${r.problems} problem(s) and ${r.gaps} gap(s) with your setup.${note}`); }
      } catch (err) { this._toast(err?.message || String(err), true); }
      return;
    }
    if (act === "ban-new") { this._openBanner("", null); return; }
    if (act === "sty-preset") {
      const d = this._designs().find((x) => x.id === v.replace(/^d:/, "")) || {};
      this._openBanner("", { look: v, ...(d.message ? { message: d.message } : {}), ...(d.secondary ? { title: d.secondary } : {}) });
      this._be.name = this._freeName(v.replace(/^d:/, "").replace(/_/g, "-")); this._render(); return;
    }
    if (act === "ban-fam") { this._bfam = v; this._render(); return; }
    if (act === "ban-kind") { this._bkind = v; this._bfam = null; this._render(); return; }
    if (act === "ban-edit") { this._openBanner(v, this._state.styles?.[v]); return; }
    if (act === "ban-back") { if (this._be?.dirty && !confirm("Leave without saving?")) return; this._be = null; this._render(); return; }
    if (act === "ban-save") { await this._bannerSave(); this._render(); return; }
    if (act === "ban-here") { this._bannerSend(v, true); return; }
    if (act === "ban-here-edit" || act === "ban-send-edit") {
      if ((this._be.dirty || !this._be.old_name) && !(await this._bannerSave())) return;
      if (act === "ban-send-edit" && !confirm("Show it on every open screen now?")) return;
      this._render(); this._bannerSend(this._be.name, act === "ban-here-edit"); return;
    }
    if (act === "ban-dup") { const e = this._be; this._openBanner("", e.b); this._be.name = `${e.name}_copy`; this._render(); return; }
    if (act === "ban-del") {
      const n = (this._state.uses?.styles?.[this._be.old_name] || []).length;
      if (!confirm(`Delete the style “${this._be.old_name}”?${n ? ` ${n} alert(s) use it: they get the default look.` : ""} Automations using it will get an error.`)) return;
      await this._ws({ type: `${DOMAIN}/admin/style_delete`, name: this._be.old_name });
      this._be = null; await this._reload(); this._toast("Deleted."); return;
    }
    if (act === "ban-copy") { try { await navigator.clipboard.writeText(this._bannerYaml()); this._toast("Copied."); } catch (_) { this._toast("Couldn't copy: select the text instead.", true); } return; }
    if (act === "lib-save") { await this._saveLibrary(); return; }
    if (act === "alerts-save") { await this._saveAlerts(); this._render(); return; }
    if (act === "alerts-export") { this._exportAlerts(v === "one"); return; }
    if (act === "io-export") { this._exportKind(v); return; }
    if (act === "io-import") { this._importFile(); return; }
    if (act === "fi-file" || act === "fi-paste") { await this._importFrom(act === "fi-file" ? "file" : "paste"); return; }
    if (act === "fi-close") { this._fi = null; this._render(); return; }
    if (act === "fi-apply") {
      try {
        const r = await this._ws({ type: `${DOMAIN}/admin/file_import`, data: this._fi.data, choices: this._fi.choices });
        this._fi = null; this._ae = null; this._le = null; await this._reload();
        this._toast(`Imported ${Object.entries(r).filter(([, n]) => n).map(([k, n]) => `${n} ${k.replace("_", " ")}`).join(", ") || "nothing"}.`);
      } catch (err) { this._toast(err?.message || String(err), true); }
      return;
    }
    if (act === "backup") { try { this._download(`easy-alerts-backup-${this._stamp()}.json`, await this._ws({ type: `${DOMAIN}/admin/backup` })); this._toast("Backup downloaded."); } catch (err) { this._toast(err?.message || String(err), true); } return; }
    if (act === "restore") { this._restoreFile(); return; }
    if (act === "diag") { this._diagnostics(); return; }
    if (act === "logs-clear") { try { await this._ws({ type: `${DOMAIN}/admin/logs_clear` }); await this._reload(); } catch (err) { this._toast(err?.message || String(err), true); } return; }
    if (act === "tgt-new") { this._openTarget("", null); return; }
    if (act === "imp-scan") { this._importScan(); return; }
    if (act === "imp-close") { this._imp = null; this._render(); return; }
    if (act === "imp-apply") { this._importApply(); return; }
    if (act === "imp-restore") {
      if (!confirm("Put these dashboards back as they were before that import? Changes made to them since are lost. Profiles stay.")) return;
      try { const r = await this._ws({ type: `${DOMAIN}/admin/import_restore`, backup: v }); this._toast(`Put back: ${r.dashboards.join(", ") || "nothing"}. Reload your screens.`); this._importScan(); }
      catch (err) { this._toast(err?.message || String(err), true); }
      return;
    }
    if (act === "tgt-edit") { this._openTarget(v, this._state.targets?.[v]); return; }
    if (act === "tgt-back") { if (this._te?.dirty && !confirm("Leave without saving?")) return; this._te = null; this._render(); return; }
    if (act === "tgt-save") { await this._targetSave(); this._render(); return; }
    if (act === "tgt-dup") { const te = this._te; await this._openTarget("", { ...te.t, card: { ...te.config } }); this._te.name = `${te.name}-copy`; this._te.old_name = null; this._te.dirty = true; this._render(); return; }
    if (act === "tgt-del") {
      if (!confirm(`Delete the target “${this._te.old_name}”? Its screens and cards no longer show its alerts.`)) return;
      await this._ws({ type: `${DOMAIN}/admin/target_delete`, name: this._te.old_name });
      this._te = null; await this._reload(); this._toast("Deleted."); return;
    }
    if (act === "msg-x") { this._msg = null; this._render(); return; }
    if (act === "reload") { this._reload(); return; }
    if (act === "new") { // with Easy Ring Styler installed: a blank popup, or a doorbell from one of its cards
      if (await this._ringInstalled()) { this._ring = { step: "choose" }; this._render(); } else this._newEdit(null, {});
      return;
    }
    if (act.startsWith("ring-")) { await this._ringClick(act, v); return; }
    if (act === "edit") { this._newEdit(v, this._state.popups[v]); return; }
    if (act === "cancel") { if (this._edit?.dirty && !confirm("Leave without saving?")) return; this._edit = null; this._pv = null; this._render(); return; }
    if (act === "mode") { this._edit.mode = v; this._edit.dirty = true; this._render(); return; }
    if (act === "unpick" && b.dataset.field.startsWith("t:") && this._te) {
      const f = b.dataset.field; this._tSet(f, this._tGet(f).filter((x) => x !== v)); this._te.dirty = true; this._render(); this._targetPreview(); return;
    }
    if (act === "unpick") { const p = this._edit.popup; p[b.dataset.field] = (p[b.dataset.field] || []).filter((x) => x !== v); this._edit.dirty = true; this._render(); return; }
    if (act === "save") { await this._save(); return; }
    if (act === "test-edit" || act === "send-edit") { if ((this._edit.dirty || !this._edit.old_name) && !(await this._save())) return; this._send(this._edit.name, act === "test-edit"); return; }
    if (act === "test-here" || act === "send") { this._send(v, act === "test-here"); return; }
    if (act === "duplicate") { const e = this._edit; this._newEdit(null, this._clean(e.popup, e.mode)); this._edit.name = `${e.name}_copy`; this._edit.mode = e.mode; this._edit.cardText = e.cardText; this._render(); return; }
    if (act === "delete") {
      if (!confirm(`Delete the popup “${this._edit.old_name}”? Automations using it will get an error.`)) return;
      await this._ws({ type: `${DOMAIN}/admin/popup_delete`, name: this._edit.old_name });
      this._edit = null; await this._reload(); this._toast("Deleted."); return;
    }
    if (act === "copy") { try { await navigator.clipboard.writeText(this._root.querySelector(".code").textContent); this._toast("Copied."); } catch (_) { this._toast("Couldn't copy: select the text instead.", true); } return; }
    if (act === "dev-test") {
      try { const r = await this._hass.callWS({ type: "call_service", domain: DOMAIN, service: "show", return_response: true,
        service_data: { message: "Test from Easy Alerts & Popups", title: "This device", theme: "info", devices: [v] } });
        this._toast(r?.response?.screens ? "A test banner is showing on that device." : (r?.response?.reason || "It isn't open now."), !r?.response?.screens);
      } catch (err) { this._toast(err?.message || String(err), true); }
      return;
    }
    if (act === "dev-forget") { if (!confirm("Forget this device? It's listed again when it next connects.")) return; await this._ws({ type: `${DOMAIN}/device_label`, device_id: v, forget: true }); this._reload(); return; }
    if (act === "clear-history") {
      if (!confirm("Clear the popup history?")) return;
      await this._ws({ type: `${DOMAIN}/admin/activity_clear` }); this._reload(); this._toast("History cleared."); return;
    }
    if (act === "unsnooze") { await this._ws({ type: `${DOMAIN}/admin/unsnooze`, kind: b.dataset.kind, key: v }); this._reload(); return; }
    if (act === "save-hist") {
      const out = {};
      for (const el of this._root.querySelectorAll("[data-hist]")) out[el.dataset.hist] = el.type === "checkbox" ? el.checked : Number(el.value);
      try { await this._ws({ type: `${DOMAIN}/admin/settings`, ...out }); await this._reload(); this._toast("Saved."); } catch (err) { this._toast(err?.message || String(err), true); }
      return;
    }
    if (act === "save-ack") {
      const out = {};
      for (const el of this._root.querySelectorAll("[data-ack]")) out[el.dataset.ack] = el.value === "" ? null : (el.dataset.ack === "ack_cycle" ? Number(el.value) : el.value);
      try { await this._ws({ type: `${DOMAIN}/admin/settings`, ...out }); await this._reload(); this._toast("Saved: open screens use it now."); } catch (err) { this._toast(err?.message || String(err), true); }
      return;
    }
    if (act === "ack-remove") {
      try { await this._hass.callWS({ type: "call_service", domain: DOMAIN, service: "close", service_data: { id: v } }); await this._reload(); this._toast("Removed from every screen."); }
      catch (err) { this._toast(err?.message || String(err), true); }
      return;
    }
    if (act === "save-defaults") {
      const defaults = {};
      for (const el of this._root.querySelectorAll("[data-def]")) { const k = el.dataset.def; defaults[k] = el.value === "" ? null : (k === "priority" ? el.value : Number(el.value)); }
      try { await this._ws({ type: `${DOMAIN}/admin/settings`, defaults }); await this._reload(); this._toast("Defaults saved."); } catch (err) { this._toast(err?.message || String(err), true); }
    }
  }

  _onInput(ev) {
    const t = ev.target;
    if (t.dataset.nts === "search") { this._ntInput(t); return; }
    if (t.dataset.fipaste != null && this._fi) { this._fi.text = t.value; return; }
    if (t.dataset.bf && this._be) {
      if (t.dataset.bf === "__name") this._be.name = t.value.trim().toLowerCase();
      else if (t.type !== "checkbox" && t.tagName !== "SELECT") this._be.b[t.dataset.bf] = t.value;
      this._be.dirty = true; this._bannerRefresh(); return;
    }
    if (t.dataset.impname != null && this._imp?.names) { this._imp.names[Number(t.dataset.impname)] = t.value.trim().toLowerCase(); return; }
    if (t.dataset.tf && this._te) {
      if (t.dataset.tf === "name") this._te.name = t.value.trim().toLowerCase();
      this._te.dirty = true; this._targetSaveState(); return;
    }
    if (t.dataset.q) { this._q[t.dataset.q] = t.value; this._open = t.dataset.q; this._renderCombo(t.dataset.q); return; }
    if (!this._edit) return;
    const f = t.dataset.f;
    if (!f) return;
    this._edit.dirty = true;
    this._saveState();
    if (f === "__name") { this._edit.name = t.value.trim().toLowerCase(); const c = this._root.querySelector(".code"); if (c) c.textContent = `action: ${DOMAIN}.show\ndata:\n  popup: ${this._edit.name || "doorbell"}`; return; }
    if (f === "__cardtext") {
      this._edit.cardText = t.value;
      clearTimeout(this._yt);
      this._yt = setTimeout(async () => {
        const e = this._edit; if (!e) return;
        const err = this._root.getElementById("carderr");
        const text = e.cardText;
        try {
          const r = await this._ws({ type: `${DOMAIN}/admin/yaml`, text });
          if (this._edit !== e || e.cardText !== text) return; // typed on since: a newer parse follows
          const okv = r.value && typeof r.value === "object" && !Array.isArray(r.value) && r.value.type;
          e.popup.card = okv ? r.value : undefined;
          e.cardErr = r.value == null ? "" : okv ? "" : "The cards need a type, e.g. type: vertical-stack.";
        } catch (x) { e.cardErr = x?.message || String(x); }
        if (err) { err.textContent = e.cardErr || "Any card YAML, like a dashboard card's code editor."; err.classList.toggle("errtxt", !!e.cardErr); }
        this._renderPreview();
      }, 500);
      return;
    }
    if (t.type !== "checkbox" && t.tagName !== "SELECT") {
      this._edit.popup[f] = t.value;
      if (f === "title") { const pt = this._root.querySelector(".pv-title"); if (pt) pt.textContent = t.value; }
    }
  }

  async _onChange(ev) {
    const t = ev.target;
    if (t.dataset.ao != null) { try { await this._addonInst()?.change(t); } catch (e) { this._toast(e?.message || String(e), true); } return; }
    if (t.dataset.nts && t.dataset.nts !== "search") { await this._ntChange(t); return; }
    if (t.dataset.ring && this._ring) { if (t.dataset.ring === "pick") this._ring.pick = Number(t.value); else this._ring.alert = t.checked; this._render(); return; }
    if (t.dataset.to && this._te) {
      const tt = this._te.t, k = t.dataset.to, v = t.dataset.v;
      tt.speakers ||= []; tt.phones ||= [];
      if (k === "phones") tt.phones = t.checked ? [...new Set([...tt.phones, v])] : tt.phones.filter((x) => x !== v);
      else if (k === "players") tt.speakers = t.checked ? [...tt.speakers, { entity: v, ...(tt.speakers.find((x) => x.entity)?.engine ? { engine: tt.speakers.find((x) => x.entity).engine } : {}) }] : tt.speakers.filter((x) => x.entity !== v);
      else if (k === "notify") tt.speakers = t.checked ? [...tt.speakers, { notify_service: v, ...(tt.speakers.find((x) => x.notify_service)?.notify_type ? { notify_type: tt.speakers.find((x) => x.notify_service).notify_type } : {}) }] : tt.speakers.filter((x) => x.notify_service !== v);
      else if (k === "engine") tt.speakers = tt.speakers.map((x) => x.entity ? { entity: x.entity, ...(t.value ? { engine: t.value } : {}) } : x);
      else if (k === "ntype") tt.speakers = tt.speakers.map((x) => x.notify_service ? { notify_service: x.notify_service, ...(t.value ? { notify_type: t.value } : {}) } : x);
      this._te.dirty = true; this._render(); return;
    }
    if (t.dataset.tw && this._te) {
      const k = t.dataset.tw, tt = this._te.t;
      if (k === "everyone" || k === "banners") tt[k] = t.checked;
      else { const l = (tt[k] || []).filter((x) => x !== t.dataset.v); if (t.checked) l.push(t.dataset.v); tt[k] = l; }
      this._te.dirty = true; this._render(); this._targetPreview(); return;
    }
    if (t.dataset.fic && this._fi) { this._fi.choices[t.dataset.fic] = t.value; this._render(); return; }
    if (t.dataset.devack) {
      const k = t.dataset.devack, val = t.value === "" ? null : (k === "ack_cycle" ? Number(t.value) : t.value);
      try { await this._ws({ type: `${DOMAIN}/admin/device_ack`, device_id: t.dataset.v, [k]: val }); this._toast("Saved for that device."); }
      catch (err) { this._toast(err?.message || String(err), true); }
      return;
    }
    if (t.dataset.bf && this._be && (t.type === "checkbox" || t.tagName === "SELECT")) {
      const k = t.dataset.bf;
      if (k === "hide_badge") { if (t.checked) this._be.b.badge = false; else delete this._be.b.badge; this._be.dirty = true; this._render(); return; }
      if (t.type === "checkbox") this._be.b[k] = t.checked; else this._be.b[k] = t.value || undefined;
      this._be.dirty = true;
      if (k === "design" || k === "look" || k === "acknowledge" || k === "timebar" || k === "dismissible") { this._render(); return; }
      this._bannerRefresh(); return;
    }
    if (t.dataset.imp != null && this._imp?.pick) { this._imp.pick[Number(t.dataset.imp)] = t.checked; this._render(); return; }
    if (t.dataset.impname != null && this._imp?.names) { this._render(); return; }
    if (t.dataset.dev) { await this._ws({ type: `${DOMAIN}/device_label`, device_id: t.dataset.dev, label: t.value.trim() }); this._toast(t.value.trim() ? `Named “${t.value.trim()}”.` : "Name cleared."); this._reload(); return; }
    if (t.dataset.set === "sidebar") { try { await this._ws({ type: `${DOMAIN}/admin/settings`, sidebar: t.checked }); await this._reload(); this._toast(t.checked ? "Shown in the sidebar." : "Hidden from the sidebar."); } catch (err) { this._toast(err?.message || String(err), true); } return; }
    if (!this._edit) return;
    const f = t.dataset.f;
    if (!f || f.startsWith("__")) return;
    if (t.type === "checkbox") this._edit.popup[f] = t.checked;
    else if (t.tagName === "SELECT") this._edit.popup[f] = t.value || undefined;
    else return;
    this._edit.dirty = true;
    this._render();
  }
}

const STYLE = `
  :host {
    /* Ltek design tokens (CARD_DESIGN_SYSTEM.md §1), verbatim */
    --ltek-fs-panel-title: 16px; --ltek-fs-header: 15px; --ltek-fs-group: 14px; --ltek-fs-label: 13px;
    --ltek-fs-body: 12px; --ltek-fs-small: 11px; --ltek-fs-tiny: 10px;
    --ltek-fw-normal: 400; --ltek-fw-medium: 500; --ltek-fw-semibold: 600; --ltek-fw-bold: 700;
    --ltek-c-text: var(--primary-text-color, #e1e1e1); --ltek-c-label: var(--secondary-text-color, #ccc); --ltek-c-muted: var(--secondary-text-color, #888);
    --ltek-c-accent: var(--primary-color, #2196F3);
    --ltek-c-accent-fade: rgba(var(--rgb-primary-color,33,150,243),0.12);
    --ltek-c-accent-fade-soft: rgba(var(--rgb-primary-color,33,150,243),0.08);
    --ltek-c-error-fade: rgba(244,67,54,0.15);
    --ltek-c-error: var(--error-color, #f44336); --ltek-c-success: var(--success-color, #4caf50);
    --ltek-c-warning: var(--warning-color, #ffb300); --ltek-c-info: var(--info-color, #2196F3);
    --ltek-c-accent-lib: #7fd18a; --ltek-c-on-accent: #fff;
    --ltek-c-icon: var(--secondary-text-color, #aaa); --ltek-c-icon-hover: var(--primary-text-color, #fff);
    /* surfaces and lines from the user's Home Assistant theme (light or dark), not fixed dark values */
    --ltek-c-surface: color-mix(in srgb, var(--primary-text-color, #fff) 2%, transparent);
    --ltek-c-surface-raised: color-mix(in srgb, var(--primary-text-color, #fff) 3%, transparent);
    --ltek-c-panel-border: var(--divider-color, #3a3a3a); --ltek-c-border: var(--divider-color, #444); --ltek-c-border-soft: var(--divider-color, #333);
    --ltek-r-panel: 12px; --ltek-r-card: 10px; --ltek-r-md: 8px; --ltek-r-ctrl: 6px;
    --ltek-sp-1: 4px; --ltek-sp-2: 6px; --ltek-sp-3: 8px; --ltek-sp-4: 10px; --ltek-sp-5: 12px; --ltek-sp-6: 16px;
    --ltek-ctrl-pad: 6px 10px; --ltek-icon-sm: 16px; --ltek-icon-lg: 20px; --ltek-slider-val-w: 44px;
    /* This page's own: group subtitles use the theme accent (§2 "two accents"); lines and labels follow a light theme */
    --eap-c-theme-accent: var(--accent-color, var(--ltek-c-accent));
    --eap-c-line: var(--divider-color, var(--ltek-c-border-soft));
    --eap-c-label: var(--secondary-text-color, var(--ltek-c-label));
    display: block; min-height: 100vh; background: var(--primary-background-color); color: var(--ltek-c-text);
    font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif); font-size: var(--ltek-fs-label);
  }
  .top { display: flex; align-items: center; gap: var(--ltek-sp-6); padding: 0 var(--ltek-sp-6); min-height: 56px;
    background: var(--app-header-background-color, var(--primary-color)); color: var(--app-header-text-color, #fff);
    position: sticky; top: 0; z-index: 5; flex-wrap: wrap; box-sizing: border-box; }
  /* Title on the left, tabs centred on the page (the empty third column balances the title) */
  .top { display: grid; grid-template-columns: minmax(max-content, 1fr) minmax(0, max-content) minmax(0, 1fr); }
  .lead { display: flex; align-items: center; gap: var(--ltek-sp-3); min-width: 0; }
  .title { font-size: 20px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .tabs { display: flex; gap: var(--ltek-sp-1); justify-self: center; min-width: 0; max-width: 100%; overflow-x: auto; scrollbar-width: none; padding: 4px 2px; }
  .tabs::-webkit-scrollbar { display: none; }
  .tab { flex: none; }
  .tab { background: none; border: 0; color: inherit; opacity: .75; padding: var(--ltek-sp-3) var(--ltek-sp-5); font: inherit; font-size: 14px;
    cursor: pointer; border-bottom: 2px solid transparent; }
  .tab.on { opacity: 1; border-bottom-color: currentColor; }
  .tab.needs { opacity: 1; box-shadow: inset 0 0 0 2px var(--accent-color, #ff9800); border-radius: 8px; }
  .tab .tabn { display: inline-block; min-width: 18px; margin-left: 6px; padding: 0 5px; border-radius: 9px; font-size: 12px; line-height: 18px;
    text-align: center; background: var(--accent-color, #ff9800); color: var(--text-accent-color, var(--text-primary-color, #fff)); }
  .body { max-width: 1100px; margin: 0 auto; padding: var(--ltek-sp-6); }
  .muted, .hint { color: var(--eap-c-label); font-size: var(--ltek-fs-small); }
  .hint { margin: 0 0 var(--ltek-sp-3); }
  a { color: var(--ltek-c-accent); }
  .pad { padding: var(--ltek-sp-6); }
  h3 { font-size: var(--ltek-fs-group); font-weight: var(--ltek-fw-semibold); color: var(--eap-c-theme-accent); margin: 22px 0 var(--ltek-sp-3);
    display: flex; align-items: center; gap: var(--ltek-sp-4); padding-top: var(--ltek-sp-5); border-top: 1px solid var(--eap-c-line); }
  .body > h3:first-child, .body > .msg + h3 { border-top: 0; padding-top: 0; }
  code, .code { font-family: var(--code-font-family, monospace); font-size: var(--ltek-fs-body); background: var(--secondary-background-color);
    border-radius: 4px; padding: 1px 4px; }
  .code { display: block; padding: var(--ltek-sp-4); white-space: pre; margin: var(--ltek-sp-1) 0 var(--ltek-sp-3); }
  .btn { background: none; color: var(--ltek-c-text); border: 1px solid var(--eap-c-line); border-radius: var(--ltek-r-ctrl);
    padding: var(--ltek-ctrl-pad); font: inherit; font-size: var(--ltek-fs-label); cursor: pointer; white-space: nowrap;
    display: inline-flex; align-items: center; gap: var(--ltek-sp-1); }
  .btn:hover { border-color: var(--ltek-c-accent); background: var(--ltek-c-accent-fade-soft); }
  .btn.primary, .btn.accent { background: var(--ltek-c-accent); color: var(--ltek-c-on-accent); border-color: var(--ltek-c-accent); }
  .btn.accent:hover, .btn.primary:hover { filter: brightness(1.08); background: var(--ltek-c-accent); }
  .btn.saved { color: var(--ltek-c-success); border-color: var(--ltek-c-success); background: none; }
  .btn.small { padding: 3px 8px; font-size: var(--ltek-fs-body); }
  .btn[disabled] { opacity: .4; cursor: default; }
  .btn svg { flex: none; }
  .icon-btn { border-color: transparent; padding: 6px; color: var(--ltek-c-icon); }
  .icon-btn:hover { color: var(--ltek-c-icon-hover); background: var(--ltek-c-accent-fade-soft); border-color: transparent; }
  .icon-btn.del:hover { color: var(--ltek-c-error); background: var(--ltek-c-error-fade); }
  .icon { background: none; border: 0; color: inherit; cursor: pointer; padding: var(--ltek-sp-1) var(--ltek-sp-3); }
  .icon svg { display: block; }
  .msg { display: flex; align-items: center; gap: var(--ltek-sp-4); background: var(--card-background-color); border: 1px solid var(--eap-c-line);
    border-left: 4px solid var(--ltek-c-success); padding: var(--ltek-sp-4) var(--ltek-sp-5); margin: var(--ltek-sp-5) var(--ltek-sp-6) 0; border-radius: var(--ltek-r-ctrl); }
  .msg.err { border-left-color: var(--ltek-c-error); }
  .msg .icon { margin-left: auto; font-size: 14px; }
  .row-head { display: flex; align-items: center; gap: var(--ltek-sp-5); margin-bottom: var(--ltek-sp-5); }
  .grow { flex: 1; min-width: 0; }
  .list { display: flex; flex-direction: column; gap: var(--ltek-sp-3); }
  .item { display: flex; align-items: center; gap: var(--ltek-sp-4); background: var(--card-background-color); border-radius: var(--ltek-r-card);
    padding: var(--ltek-sp-4) var(--ltek-sp-5); border: 1px solid var(--eap-c-line); }
  .item .name { font-weight: var(--ltek-fw-medium); font-size: var(--ltek-fs-group); }
  .ico { width: 22px; text-align: center; }
  .nowrap { white-space: nowrap; }
  .empty { text-align: center; padding: 40px; color: var(--eap-c-label); }
  .badge { display: inline-block; font-size: var(--ltek-fs-tiny); padding: 1px 8px; border-radius: 10px; background: var(--secondary-background-color);
    text-transform: uppercase; letter-spacing: .04em; font-weight: var(--ltek-fw-semibold); }
  .badge.critical { background: var(--ltek-c-error); color: #fff; } .badge.warning { background: var(--ltek-c-warning); color: #000; }
  .badge.info { background: var(--ltek-c-info); color: #fff; } .badge.low { color: var(--eap-c-label); }
  .badge.on { background: var(--ltek-c-success); color: #fff; text-transform: none; letter-spacing: 0; }
  .editor { display: grid; grid-template-columns: minmax(0, 1fr) 380px; gap: 20px; align-items: start; }
  .editor.narrow { grid-template-columns: 1fr; }
  .form { background: var(--card-background-color); border-radius: var(--ltek-r-panel); border: 1px solid var(--eap-c-line); padding: 0 var(--ltek-sp-6) var(--ltek-sp-3); }
  .toolbar { display: flex; align-items: center; gap: var(--ltek-sp-2); flex-wrap: wrap; padding: var(--ltek-sp-5) 0;
    border-bottom: 1px solid var(--eap-c-line); position: sticky; top: 56px; background: var(--card-background-color); z-index: 3; }
  /* Groups: an accent subtitle (mixed case, semibold) with a divider line above (§2); the first has none */
  .grp { padding: var(--ltek-sp-5) 0 var(--ltek-sp-2); border-top: 1px solid var(--eap-c-line); }
  .toolbar + .grp { border-top: 0; }
  .grp h4 { margin: 0 0 var(--ltek-sp-3); color: var(--eap-c-theme-accent); font-size: var(--ltek-fs-group); font-weight: var(--ltek-fw-semibold); }
  /* Collapsible sections, as the card editor's: accent, upper case, a thin line above, a chevron on the right;
     open = framed */
  section.grp.sub { padding: 0; border-top: 1px solid var(--eap-c-line); border-radius: 8px; margin: 0; }
  section.grp.sub > .sub-h { display: flex; align-items: center; gap: 8px; margin: 0; padding: 11px 4px; cursor: pointer; user-select: none;
    font-size: .9rem; font-weight: 600; letter-spacing: .04em; text-transform: uppercase; color: var(--primary-color, #03a9f4); }
  section.grp.sub > .sub-h::after { content: ""; margin-left: auto; width: 9px; height: 9px; margin-right: 6px; flex: none;
    border-right: 2px solid currentColor; border-bottom: 2px solid currentColor; transform: rotate(-45deg); transition: transform .2s; }
  section.grp.sub > .sub-h:hover { color: var(--primary-text-color); }
  section.grp.sub.open > .sub-h::after { transform: rotate(45deg); }
  section.grp.sub > .sub-h .sub-n { text-transform: none; letter-spacing: 0; opacity: .7; font-weight: 500; }
  section.grp.sub:not(.open) > :not(.sub-h) { display: none !important; }
  section.grp.sub.open { border: 1px solid var(--accent-color, var(--primary-color, #03a9f4)); padding: 0 10px 12px; margin: 6px 0; }
  section.grp.sub.open > .sub-h { padding-left: 0; padding-right: 0; }
  section.grp.sub.open + section.grp.sub { border-top-color: transparent; }
  /* Field row: label content width, control right beside it (§2 canonical row) */
  .frow { display: flex; align-items: center; gap: var(--ltek-sp-4); padding: var(--ltek-sp-1) 0; flex-wrap: wrap; justify-content: flex-start; }
  .frow > label { color: var(--eap-c-label); font-size: var(--ltek-fs-label); font-weight: var(--ltek-fw-normal); white-space: nowrap; }
  .frow .fctl { flex: 1 1 240px; min-width: 0; display: flex; align-items: center; gap: var(--ltek-sp-2); }
  .frow.col { flex-direction: column; align-items: stretch; }
  .unit { color: var(--eap-c-label); font-size: var(--ltek-fs-small); }
  .errtxt { color: var(--ltek-c-error) !important; }
  input, select, textarea { font: inherit; font-size: .9rem; color: var(--ltek-c-text); background: var(--card-background-color, #fff);
    border: 1px solid var(--divider-color, #ccc); border-radius: 6px; padding: 5px 8px; box-sizing: border-box; width: 100%; }
  input[type=number] { max-width: 120px; }
  textarea { font-family: var(--code-font-family, monospace); font-size: var(--ltek-fs-body); resize: vertical; }
  input:focus, select:focus, textarea:focus { outline: none; border-color: var(--primary-color, #03a9f4); }
  .small-in { padding: 5px 8px; min-width: 140px; }
  .cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 0 var(--ltek-sp-5); }
  .field { display: flex; flex-direction: column; gap: var(--ltek-sp-1); margin: var(--ltek-sp-5) 0; }
  .field > span { font-size: var(--ltek-fs-label); color: var(--eap-c-label); }
  .check { display: flex; align-items: center; gap: var(--ltek-sp-3); margin: var(--ltek-sp-2) 0; font-size: var(--ltek-fs-label); cursor: pointer; }
  .check input { width: auto; accent-color: var(--ltek-c-accent); }
  .seg { display: inline-flex; border: 1px solid var(--eap-c-line); border-radius: var(--ltek-r-ctrl); overflow: hidden; width: fit-content; }
  .seg button { background: none; border: 0; padding: var(--ltek-ctrl-pad); font: inherit; font-size: var(--ltek-fs-label); color: var(--ltek-c-text); cursor: pointer; }
  .seg button + button { border-left: 1px solid var(--eap-c-line); }
  .seg button.on { background: var(--ltek-c-accent); color: var(--ltek-c-on-accent); }
  .combo { position: relative; width: 100%; }
  /* Alerts tab: its introduction above, its buttons on one line (Save on the right) */
  .atop { display: flex; flex-direction: column; gap: 8px; margin: 0 0 12px; }
  .atop .aintro { font-size: 14px; }
  .abtns { display: flex; flex-wrap: wrap; gap: 8px; align-items: center; }
  .abtns #asavebtn { margin-left: auto; }
  /* ── v2 (the Targets tab first): Home Assistant's own look. Sections are HA cards, settings are rows with a title,
     a one-line description and the control beside them, normal text size, one level of framing ── */
  .v2 { font-size: 14px; }
  .v2 .form { background: none; border: 0; padding: 0; }
  .v2 .toolbar { border-bottom: 0; }
  .v2 .hc { background: var(--ha-card-background, var(--card-background-color)); border-radius: var(--ha-card-border-radius, 12px);
    box-shadow: var(--ha-card-box-shadow, none); border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color));
    margin: 0 0 16px; padding: 0; overflow: visible; }
  .v2 section.grp.sub, .v2 section.grp.sub.open { padding: 0; margin: 0 0 16px; border: var(--ha-card-border-width, 1px) solid var(--ha-card-border-color, var(--divider-color)); }
  .v2 section.grp.sub.open { box-shadow: inset 3px 0 0 var(--accent-color, var(--primary-color)), var(--ha-card-box-shadow, 0 0 0 transparent); }
  .v2 section.grp.sub + section.grp.sub { border-top-color: var(--ha-card-border-color, var(--divider-color)); }
  .v2 section.grp > h4, .v2 section.grp.sub > .sub-h, .v2 section.grp.sub.open > .sub-h { font-size: 20px; font-weight: 400; text-transform: none;
    letter-spacing: 0; color: var(--ha-card-header-color, var(--primary-text-color)); padding: 14px 16px; margin: 0; }
  .v2 .sub-n { color: var(--secondary-text-color); font-size: 14px; }
  .v2 .srow { display: grid; grid-template-columns: minmax(180px, 34%) minmax(0, 1fr); gap: 6px 24px; align-items: center;
    padding: 14px 16px; min-height: 44px; border-top: 1px solid var(--divider-color); }
  .v2 section.grp > .srow:first-child { border-top: 0; }
  .v2 .srow.wide { grid-template-columns: 1fr; }
  .v2 .stitle { font-size: 14px; color: var(--primary-text-color); }
  .v2 .sdesc { font-size: 13px; color: var(--secondary-text-color); margin-top: 2px; line-height: 1.35; }
  .v2 .sctl { min-width: 0; }
  .v2 .sctl > input, .v2 .sctl > select { font-size: 14px; padding: 8px 10px; }
  .v2 .sintro { font-size: 13px; color: var(--secondary-text-color); margin: 8px 4px 12px; }
  .v2 .te-ed { padding: 0 16px 12px; }
  .v2 .hc.fold { padding: 8px 0 4px; }
  .v2 .fold-title { font-size: var(--ha-card-header-font-size, 24px); font-weight: 400; margin: 12px 16px 8px; color: var(--ha-card-header-color, var(--primary-text-color)); }
  /* An editor's title row: its name, and its actions (Save, preview, send, duplicate, delete) on the right; it stays
     in view while the editor scrolls */
  .v2 .fold-head { display: flex; align-items: center; gap: 8px 12px; flex-wrap: wrap; position: sticky; top: 56px; z-index: 3;
    background: var(--ha-card-background, var(--card-background-color)); border-radius: var(--ha-card-border-radius, 12px) var(--ha-card-border-radius, 12px) 0 0; }
  .v2 .fold-head > .fold-title { flex: 1 1 auto; min-width: 0; overflow-wrap: anywhere; }
  .v2 .fold-head > .tacts { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin: 4px 16px 0 auto; }
  .v2 .hc.fold > .libuse { margin: 0 16px 8px; }
  .v2 .hc.fold > section.grp.grp-lib { margin: 0 8px 8px; border: 0; padding: 0; }
  .v2 .hc.fold > .fold-intro + h3, .v2 .hc.fold > .list:last-child { margin-bottom: 16px; }
  .v2 .fold-intro { font-size: 14px; line-height: 1.5; margin: 0 16px 12px; color: var(--primary-text-color); }
  .v2 .hc.fold > .srow { border-top: 0; padding-top: 4px; }
  .v2 .hc.fold > section.grp, .v2 .hc.fold > section.grp.sub, .v2 .hc.fold > section.grp.sub.open {
    border: 1px solid var(--divider-color); border-radius: 10px; margin: 0 16px 12px; padding: 0; box-shadow: none; background: none; }
  .v2 .hc.fold > section.grp.sub.open { border-color: var(--primary-color); }
  .v2 .hc.fold > section.grp.sub > .sub-h, .v2 .hc.fold > section.grp.sub.open > .sub-h {
    display: flex; align-items: center; flex-wrap: wrap; gap: 8px; padding: 10px 12px; font-size: 13px; font-weight: 600;
    letter-spacing: .04em; text-transform: uppercase; color: var(--primary-color); }
  .v2 .hc.fold > section.grp.sub > .sub-h::after { display: none; }
  .v2 .hc.fold > section.grp.sub > .sub-h::before { content: ""; width: 7px; height: 7px; flex: none; margin: 0 6px 0 4px;
    border-right: 2px solid var(--primary-color); border-bottom: 2px solid var(--primary-color); transform: rotate(-45deg); transition: transform .2s; }
  .v2 .hc.fold > section.grp.sub.open > .sub-h::before { transform: rotate(45deg); }
  .v2 .hc.fold .sub-n { text-transform: none; letter-spacing: 0; font-weight: 400; font-size: 13px; color: var(--secondary-text-color); opacity: 1; }
  .v2 .hc.fold > section.grp > .srow { padding: 12px; }
  .v2 .hc.fold > section.grp > .te-ed { padding: 0 12px 12px; }
  .v2 .hc.fold > .row-head { margin: 0 16px 12px; }
  .v2 .hc.fold > .list, .v2 .hc.fold > .list.hc { margin: 0 16px 12px; border: 1px solid var(--divider-color); border-radius: 10px; gap: 0;
    background: none; box-shadow: none; overflow: hidden; }
  .v2 .hc.fold > .list > .item { background: none; border: 0; border-radius: 0; border-top: 1px solid var(--divider-color); padding: 12px; }
  .v2 .hc.fold > .list > .item:first-child { border-top: 0; }
  .v2 .hc.fold > .empty, .v2 .hc.fold > .bgrid, .v2 .hc.fold > .ftabs, .v2 .hc.fold > .tbl, .v2 .hc.fold > .muted { margin-left: 16px; margin-right: 16px; }
  .v2 .hc.fold > .bgrid { margin-bottom: 16px; }
  .v2 .hc.fold > .tbl { width: calc(100% - 32px); margin-bottom: 16px; }
  .v2 section.grp.sub > label.check, .v2 section.grp > label.check { padding: 12px; margin: 0; border-top: 1px solid var(--divider-color); font-size: 14px; }
  .v2 section.grp > label.check + label.check { border-top: 0; padding-top: 2px; }
  .v2 section.grp > label.check:has(+ label.check) { padding-bottom: 2px; }
  .v2 section.grp.sub > .hint, .v2 section.grp.sub > .muted, .v2 section.grp.sub > .list, .v2 section.grp.sub > .row-btns,
  .v2 section.grp.sub > .cols, .v2 section.grp.sub > pre, .v2 section.grp.sub > .btn { margin-left: 12px; margin-right: 12px; }
  .v2 section.grp.sub > .list { margin-bottom: 12px; border: 1px solid var(--divider-color); border-radius: 10px; gap: 0; overflow: hidden; }
  .v2 section.grp.sub > .list > .item { background: none; border: 0; border-radius: 0; border-top: 1px solid var(--divider-color); }
  .v2 section.grp.sub > .list > .item:first-child { border-top: 0; }
  .v2 .muted, .v2 .hint { font-size: 13px; }
  .v2 section.grp.sub > .muted:last-child, .v2 section.grp.sub > .btn:last-child, .v2 section.grp.sub > .row-btns:last-child,
  .v2 section.grp.sub > pre:last-child, .v2 section.grp.sub > .cols:last-child { margin-bottom: 12px; }
  .v2 .hc.fold > section.grp.sub > h3.sub-h .btn { text-transform: none; letter-spacing: 0; font-weight: 400; }
  .v2 section.grp-ed.hc, .v2 section.grp.hc:not(.sub) { padding: 8px 12px; }
  .v2 .frow.col { padding: 12px; border-top: 1px solid var(--divider-color); }
  .v2 .list.hc { gap: 0; }
  .v2 .list.hc > .item { background: none; border: 0; border-radius: 0; border-top: 1px solid var(--divider-color); padding: 14px 16px; min-height: 44px; }
  .v2 .list.hc > .item:first-child { border-top: 0; }
  .v2 .item .name { font-size: 16px; font-weight: 400; }
  .v2 .item .muted { font-size: 13px; }
  .v2 .row-head .muted { font-size: 14px; }
  /* a switch, as Home Assistant's */
  .tgl { position: relative; display: inline-block; width: 36px; height: 20px; flex: none; cursor: pointer; }
  .tgl input { position: absolute; opacity: 0; width: 100%; height: 100%; margin: 0; cursor: pointer; }
  .tgl span { position: absolute; inset: 3px 0; border-radius: 7px; background: color-mix(in srgb, var(--switch-unchecked-track-color, var(--disabled-color, #9e9e9e)) 50%, transparent); transition: background .15s; }
  .tgl span::after { content: ""; position: absolute; top: -3px; left: 0; width: 20px; height: 20px; border-radius: 50%;
    background: var(--switch-unchecked-button-color, #fafafa); box-shadow: 0 1px 3px rgba(0,0,0,.4); transition: transform .15s, background .15s; }
  .tgl input:checked + span { background: color-mix(in srgb, var(--switch-checked-track-color, var(--primary-color)) 55%, transparent); }
  .tgl input:checked + span::after { transform: translateX(16px); background: var(--switch-checked-button-color, var(--primary-color)); }
  .tgl input:focus-visible + span { outline: 2px solid var(--primary-color); outline-offset: 2px; }
  .mi { --mdc-icon-size: 16px; margin-right: 4px; vertical-align: -3px; color: var(--secondary-text-color); }
  .opt .mi { --mdc-icon-size: 18px; }
  .ico ha-icon { --mdc-icon-size: 20px; color: var(--secondary-text-color); }
  /* Property chips on list rows (the same look as the Alert Presets' chips) */
  .pchips { display: flex; flex-wrap: wrap; gap: 6px; margin-top: 6px; }
  .pchip { display: inline-flex; align-items: center; gap: 5px; padding: 3px 10px; border-radius: 14px; font-size: 13px; line-height: 1.3;
    background: color-mix(in srgb, var(--primary-color, #03a9f4) 16%, transparent); color: var(--primary-text-color); }
  .pchip ha-icon { --mdc-icon-size: 15px; color: var(--primary-color, #03a9f4); }
  .pchip.off { background: color-mix(in srgb, var(--secondary-text-color, #888) 14%, transparent); color: var(--secondary-text-color); }
  .pchip .pdot { display: inline-block; width: 9px; height: 9px; border-radius: 50%; }
  .pchip.critical, .pchip.warning, .pchip.info, .pchip.low { text-transform: capitalize; }
  button.pchip.link { border: 0; font: inherit; font-size: 13px; cursor: pointer; }
  button.pchip.link:hover { filter: brightness(1.15); text-decoration: underline; }
  .linkbtn { border: 0; background: none; padding: 0; font: inherit; color: var(--primary-color, #03a9f4); cursor: pointer; text-decoration: underline; }
  .ntsum { margin: 4px 0 14px; }
  .ntbar { align-items: center; gap: 12px; flex-wrap: wrap; }
  .ntq { flex: 1; min-width: 180px; max-width: 420px; padding: 8px 12px; border-radius: 8px; font: inherit;
    border: 1px solid var(--divider-color, rgba(127,127,127,.3)); background: var(--card-background-color, transparent); color: var(--primary-text-color); }
  .seg { display: inline-flex; border: 1px solid var(--divider-color, rgba(127,127,127,.3)); border-radius: 18px; overflow: hidden; }
  .seg button { border: 0; background: none; padding: 7px 16px; font: inherit; font-size: 14px; color: var(--primary-text-color); cursor: pointer; }
  .seg button.on { background: var(--primary-color, #03a9f4); color: var(--text-primary-color, #fff); }
  .ntfil { display: flex; align-items: center; gap: 12px; flex-wrap: wrap; margin: 10px 0; }
  .ntfil select { padding: 6px 10px; border-radius: 8px; font: inherit; border: 1px solid var(--divider-color, rgba(127,127,127,.3));
    background: var(--card-background-color, transparent); color: var(--primary-text-color); }
  .ntsrc { border: 1px solid var(--divider-color, rgba(127,127,127,.25)); border-radius: 12px; margin: 10px 0; overflow: hidden; }
  .ntsrc > .ntsh { border: 0; background: color-mix(in srgb, var(--primary-color, #03a9f4) 6%, transparent); }
  .ntsrc > .ntcalls { margin: 0; border-radius: 0; }
  .ntsrc > .ntcalls > .item { border-left: 0; border-right: 0; border-bottom: 0; border-radius: 0; padding-left: 28px; }
  .muted.small { font-size: 13px; }
  label.item.ringpick { cursor: pointer; } label.item.ringpick input[type=radio] { width: 18px; height: 18px; margin: 0 4px; accent-color: var(--primary-color); }
  .v2 .hc.fold > .pchips, .v2 .hc.fold > .ntfil, .v2 .hc.fold > .ntsrc, .v2 .hc.fold > .msg, .v2 .hc.fold > button.btn,
  .v2 .hc.fold > h3, .v2 .hc.fold > .row-btns { margin-left: 16px; margin-right: 16px; }
  .v2 .hc.fold > .row-btns { margin-bottom: 16px; }
  .v2 .hc.fold > button.btn { margin-bottom: 16px; }
  .ntfil select { width: auto !important; }
  @media (max-width: 600px) { .ntq { max-width: none; } .ntsrc > .ntcalls > .item { padding-left: 12px; } }
  .v2 .item .name, .v2 .bfoot .name { font-size: 16px; font-weight: 500; }
  .v2 .item .grow > .muted { font-size: 14px; margin-top: 2px; }
  /* A card that folds (Styles: My styles, Preset styles) */
  .v2 .hc.cfold > h2.fold-title { cursor: pointer; display: flex; align-items: center; gap: 8px; user-select: none; }
  .v2 .hc.cfold > h2.fold-title::after { content: ""; margin-left: auto; width: 10px; height: 10px; border-right: 2px solid var(--secondary-text-color);
    border-bottom: 2px solid var(--secondary-text-color); transform: rotate(45deg); transition: transform .2s; margin-right: 6px; }
  .v2 .hc.cfold.shut > h2.fold-title::after { transform: rotate(-45deg); }
  .v2 .hc.cfold.shut > :not(h2) { display: none !important; }
  .v2 .hc.cfold.shut { padding-bottom: 0; }
  .iacts { display: inline-flex; align-items: center; gap: 12px; flex: none; }
  .ibtn { background: none; border: 0; padding: 4px; line-height: 0; border-radius: 6px; cursor: pointer; color: var(--secondary-text-color, #aaa); }
  .ibtn ha-icon { --mdc-icon-size: 24px; }
  .ibtn:hover { color: var(--primary-text-color, #fff); background: color-mix(in srgb, var(--primary-color, #03a9f4) 12%, transparent); }
  .ibtn.del:hover { color: var(--error-color, #f44336); }
  .row-btns { display: flex; flex-wrap: wrap; gap: var(--ltek-sp-2); margin: var(--ltek-sp-3) 0 var(--ltek-sp-2); }
  .chips { display: flex; flex-wrap: wrap; gap: var(--ltek-sp-2); margin-bottom: var(--ltek-sp-2); }
  .chip { display: inline-flex; align-items: center; gap: var(--ltek-sp-1); background: var(--ltek-c-accent-fade); border-radius: 14px; padding: 2px 4px 2px 10px; font-size: var(--ltek-fs-body); }
  .chip button { background: none; border: 0; cursor: pointer; color: var(--eap-c-label); font-size: 12px; }
  .combo-list { display: none; position: absolute; left: 0; right: 0; top: calc(100% + 2px); z-index: 10; max-height: 280px; overflow: auto;
    background: var(--card-background-color); border: 1px solid var(--eap-c-line); border-radius: var(--ltek-r-md); box-shadow: 0 6px 20px rgba(0,0,0,.25); }
  .combo-list.open { display: block; }
  .opt { padding: var(--ltek-sp-3) var(--ltek-sp-5); cursor: pointer; display: flex; flex-direction: column; border-top: 1px solid var(--eap-c-line); }
  .opt:first-child { border-top: 0; }
  .opt:hover { background: var(--ltek-c-accent-fade-soft); }
  .opt small { color: var(--eap-c-label); font-size: var(--ltek-fs-small); }
  .opt.none { color: var(--eap-c-label); cursor: default; }
  .side { position: sticky; top: 72px; }
  .pv-head { font-size: var(--ltek-fs-group); color: var(--eap-c-theme-accent); font-weight: var(--ltek-fw-semibold); margin-bottom: var(--ltek-sp-2); }
  .pv-frame { background: var(--primary-background-color); border: 1px solid var(--eap-c-line); border-radius: var(--ltek-r-panel); overflow: hidden;
    box-shadow: 0 6px 24px rgba(0,0,0,.25); margin-bottom: var(--ltek-sp-3); }
  .pv-title { padding: var(--ltek-sp-4) var(--ltek-sp-5); font-weight: var(--ltek-fw-semibold); font-size: var(--ltek-fs-header); border-bottom: 1px solid var(--eap-c-line); min-height: 20px; }
  #pv { padding: var(--ltek-sp-3); max-height: 70vh; overflow: auto; }
  .tbl { width: 100%; border-collapse: collapse; margin-top: var(--ltek-sp-5); background: var(--card-background-color); border-radius: var(--ltek-r-panel);
    overflow: hidden; border: 1px solid var(--eap-c-line); }
  .tbl th, .tbl td { text-align: left; padding: var(--ltek-sp-3) var(--ltek-sp-4); border-bottom: 1px solid var(--eap-c-line); font-size: var(--ltek-fs-label); }
  .tbl tr:last-child td { border-bottom: 0; }
  .tbl th { font-size: var(--ltek-fs-small); color: var(--eap-c-label); font-weight: var(--ltek-fw-medium); text-transform: uppercase; letter-spacing: .04em; }
  .foot { display: flex; justify-content: flex-start; flex-wrap: wrap; gap: var(--ltek-sp-4); align-items: center; margin-top: 28px;
    padding-top: var(--ltek-sp-5); border-top: 1px solid var(--eap-c-line); }
  .foot a { text-decoration: none; }
  .foot .ver { margin-left: auto; font-size: var(--ltek-fs-small); color: var(--eap-c-label); }
  .foot .star { background: linear-gradient(90deg,#f7a92b,#f4731a); color: #fff; font-weight: var(--ltek-fw-bold); border-radius: 20px;
    padding: 6px 14px; box-shadow: 0 2px 6px rgba(244,115,26,.35); font-size: var(--ltek-fs-label); }
  .foot .issue { border: 1px solid var(--ltek-c-accent); color: var(--ltek-c-accent); border-radius: 14px; padding: 3px 10px; font-size: var(--ltek-fs-body); }
  @media (max-width: 700px) {
    .top { gap: 4px 8px; padding: 4px 8px 0; grid-template-columns: 1fr; }
    .tabs { justify-self: stretch; width: 100%; overflow-x: auto; }
    .tab { padding: 8px 10px; white-space: nowrap; flex: none; }
    .row-head { flex-wrap: wrap; }
    .item { flex-wrap: wrap; }
    .item .grow { flex-basis: 100%; }
    .toolbar { top: 92px; }
    .v2 .fold-head { top: 92px; }
    .v2 .fold-head > .tacts { margin: 0 8px 8px; width: 100%; }
    .body { padding: 8px; }
    .v2 .hc.fold > .row-head, .v2 .hc.fold > .list, .v2 .hc.fold > section.grp { margin-left: 8px; margin-right: 8px; }
    .v2 .srow { grid-template-columns: 1fr; gap: 6px; }
    .abtns .btn { padding: 6px 10px; }
    .editor { gap: 12px; }
    .tbl th:nth-child(2), .tbl td:nth-child(2), .tbl th:nth-child(4), .tbl td:nth-child(4) { display: none; }
  }
  .item.imp > input[type="checkbox"] { width: auto; flex: 0 0 auto; margin: 0; }
  .item.imp > .grow { flex: 1 1 auto; min-width: 0; }
  .impname { display: flex; align-items: center; gap: 8px; white-space: nowrap; flex: 0 0 auto; }
  .impname input { width: 170px; }
  .bgrid { display: grid; grid-template-columns: repeat(auto-fill, minmax(340px, 1fr)); gap: var(--ltek-sp-5); margin-bottom: var(--ltek-sp-5); }
  .bgrid.small { grid-template-columns: repeat(auto-fill, minmax(240px, 1fr)); gap: var(--ltek-sp-3); }
  .bcard { background: var(--card-background-color); border: 1px solid var(--eap-c-line); border-radius: var(--ltek-r-card); padding: var(--ltek-sp-4); display: flex; flex-direction: column; gap: var(--ltek-sp-3); }
  .bfoot { display: flex; align-items: center; gap: var(--ltek-sp-3); }
  .bpick { background: none; border: 1px solid transparent; border-radius: 14px; padding: 2px; cursor: pointer; text-align: left; }
  .bpick:hover { border-color: var(--ltek-c-accent); }
  .bgroup { margin: var(--ltek-sp-5) 0 var(--ltek-sp-3); font-size: var(--ltek-fs-group); color: var(--ltek-c-accent); }
  .bpv { padding: var(--ltek-sp-5); }
  .bcap { display: flex; justify-content: space-between; gap: 8px; font-size: var(--ltek-fs-small); padding: 4px 4px 0; }
  .bcap > span:first-child { opacity: .7; }
  .bcopy { color: var(--ltek-c-accent); opacity: 0; white-space: nowrap; display: inline-flex; align-items: center; gap: 2px; }
  .bcopy svg { width: 14px; height: 14px; }
  .bpick:hover .bcopy, .bpick:focus .bcopy { opacity: 1; }
  .ftabs { display: flex; flex-wrap: wrap; gap: 6px; margin: var(--ltek-sp-4) 0 var(--ltek-sp-4); }
  .ftabs + .ftabs { margin-top: 6px; } .ftab.sub { font-size: var(--ltek-fs-small); padding: 4px 12px; }
  .ftab { font: inherit; font-size: var(--ltek-fs-label); padding: 6px 14px; border-radius: 999px; cursor: pointer; color: inherit;
    background: transparent; border: 1px solid var(--eap-c-line); }
  .ftab.on { background: var(--ltek-c-accent); border-color: var(--ltek-c-accent); color: var(--ltek-c-on-accent); }
  .small-in.tiny { width: 64px; min-width: 0; }
  .tbl td.nowrap select.small-in { width: auto; min-width: 0; }
  .libuse { display: flex; flex-wrap: wrap; gap: 6px; margin: 0 0 var(--ltek-sp-4); }
  .chip { font-size: var(--ltek-fs-small); border: 1px solid var(--eap-c-line); border-radius: 999px; padding: 3px 10px; }
  .incl { display: flex; flex-direction: column; gap: 4px; }
  .hint.warn { color: var(--warning-color, #ffa600); }
  .incmv { margin-left: auto; display: inline-flex; gap: 4px; }
  .incl .check { display: flex; align-items: center; gap: 8px; }
  .fctl.incl { align-items: flex-start; } .incl details { margin-top: 4px; } .incl summary { cursor: pointer; }
`;

EasyAlertPopupsPanel.RING = { ringInResources, freeName, ringFindCards, ringLabel, ringPopupCard, ringAlert, ringScan }; // for the tests
if (!customElements.get("easy-alerts-panel")) customElements.define("easy-alerts-panel", EasyAlertPopupsPanel);
