// Easy Alert Popups: the admin page (Settings → Devices & services → Easy Alert Popups → Configure, the sidebar
// item, or /easy-alert-popups). Popups, devices, activity, settings. Plain JS, no build step; it draws its own
// searchable pickers so it doesn't depend on Home Assistant's internal elements.
// Version: v2026.12.01.7

const DOMAIN = "easy_alert_popups";
const PRIORITIES = ["critical", "warning", "info", "low"];
const ICON = {
  menu: '<svg viewBox="0 0 24 24" width="24" height="24"><path fill="currentColor" d="M3 6h18v2H3zm0 5h18v2H3zm0 5h18v2H3z"/></svg>',
  plus: '<svg viewBox="0 0 24 24" width="18" height="18"><path fill="currentColor" d="M19 13h-6v6h-2v-6H5v-2h6V5h2v6h6z"/></svg>',
};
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
function viewToCard(conf, vref) {
  const views = Array.isArray(conf?.views) ? conf.views : [];
  const view = views.find((v) => v?.path === vref) ?? (/^\d+$/.test(vref) ? views[Number(vref)] : undefined);
  if (!view) return null;
  const cards = [...(view.cards || [])];
  for (const sec of view.sections || []) cards.push(...(sec?.cards || []));
  const shown = cards.filter((c) => c && c.type && !(view.sections && c.type === "heading"));
  if (!shown.length) return null;
  return { card: shown.length === 1 ? shown[0] : { type: "vertical-stack", cards: shown }, title: view.title };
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
    if (this._pv) try { this._pv.hass = h; } catch (_) {}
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
    this._root.addEventListener("change", (e) => this._onChange(e));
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
  static MULTI = new Set(["users", "devices", "phones"]);

  /** A devices: target as people read it: its name, else what it calls itself and its login. */
  _devName(v) {
    const d = (this._state?.devices || []).find((x) => x.id === v || (x.label && x.label.toLowerCase() === String(v).toLowerCase()));
    return d ? (d.label || `${d.name || "device"} (${d.user || "?"})`) : v;
  }

  // ── Render ────────────────────────────────────────────────────────────────
  _render() {
    if (!this._main) return;
    // Keep the cursor where it was: the field being typed in is drawn again, so focus it again
    const a = this._root.activeElement;
    const keep = a && (a.dataset?.f || a.dataset?.q || a.dataset?.dev || a.dataset?.def)
      ? { sel: a.dataset.f ? `[data-f="${a.dataset.f}"]` : a.dataset.q ? `[data-q="${a.dataset.q}"]` : a.dataset.dev ? `[data-dev="${a.dataset.dev}"]` : `[data-def="${a.dataset.def}"]`,
          start: a.selectionStart, end: a.selectionEnd } : null;
    this._renderNow();
    if (keep) {
      const b = this._root.querySelector(keep.sel);
      if (b) { b.focus(); try { if (keep.start != null) b.setSelectionRange(keep.start, keep.end); } catch (_) {} }
    }
  }

  _renderNow() {
    const st = this._state;
    const tabs = [["popups", "Popups"], ["devices", "Devices"], ["activity", "Activity"], ["settings", "Settings"]];
    this._main.innerHTML = `
      <div class="top">
        ${this._narrow ? `<button class="icon menu" data-act="menu" title="Menu">${ICON.menu}</button>` : ""}
        <div class="title">Easy Alert Popups</div>
        <div class="tabs">${tabs.map(([k, l]) => `<button class="tab ${this._tab === k ? "on" : ""}" data-act="tab" data-v="${k}">${l}</button>`).join("")}</div>
      </div>
      ${this._msg ? `<div class="msg ${this._msg.err ? "err" : ""}">${esc(this._msg.text)}<button class="icon" data-act="msg-x">✕</button></div>` : ""}
      <div class="body">${!st ? `<div class="muted">Loading…</div>` : st.error ? `<div class="msg err">${esc(st.error)}</div>`
        : this._tab === "popups" ? (this._edit ? this._renderEditor() : this._renderPopups())
        : this._tab === "devices" ? this._renderDevices()
        : this._tab === "activity" ? this._renderActivity() : this._renderSettings()}</div>`;
    if (this._edit) this._renderPreview();
  }

  _renderPopups() {
    const pops = Object.entries(this._state.popups || {}).sort(([a], [b]) => a.localeCompare(b));
    const what = (p) => p.view ? (this._dash.find((o) => o.value === p.view)?.label || p.view) : p.card ? "Cards" : `Banner: ${p.message || ""}`;
    const who = (p) => [...(p.users || []), ...(p.devices || []).map((d) => this._devName(d))].join(", ") || "every open screen";
    return `
      <div class="row-head">
        <div class="muted">Popups you define here are sent from any automation with <code>popup: &lt;name&gt;</code>.
          Anything else in the action overrides their settings.</div>
        <button class="btn primary" data-act="new">${ICON.plus} New popup</button>
      </div>
      ${pops.length ? `<div class="list">${pops.map(([name, p]) => `
        <div class="item">
          <div class="grow">
            <div class="name">${esc(name)} ${p.priority ? `<span class="badge ${esc(p.priority)}">${esc(p.priority)}</span>` : ""}</div>
            <div class="muted">${esc(what(p))} · to ${esc(who(p))}${(p.phones || []).length ? ` · phones: ${esc(p.phones.join(", "))}` : ""}</div>
          </div>
          <button class="btn" data-act="test-here" data-v="${esc(name)}" title="Show it on this screen only">▶ Here</button>
          <button class="btn" data-act="send" data-v="${esc(name)}" title="Send it now, to its own targets">Send</button>
          <button class="btn" data-act="edit" data-v="${esc(name)}">Edit</button>
        </div>`).join("")}</div>`
        : `<div class="empty">No popups yet. <button class="btn primary" data-act="new">${ICON.plus} New popup</button></div>`}`;
  }

  _renderEditor() {
    const e = this._edit, p = e.popup;
    const field = (label, inner, help = "") => `<label class="field"><span>${label}</span>${inner}${help ? `<small>${help}</small>` : ""}</label>`;
    const input = (k, ph = "", type = "text") => `<input data-f="${k}" type="${type}" value="${esc(p[k] ?? "")}" placeholder="${esc(ph)}">`;
    const mode = e.mode;
    const viewOpt = this._dash.find((o) => o.value === p.view);
    return `
      <div class="editor ${this._narrow ? "narrow" : ""}">
        <div class="form">
          <div class="row-head">
            <button class="btn" data-act="cancel">← Popups</button>
            <div class="grow"></div>
            ${e.old_name ? `<button class="btn" data-act="duplicate">Duplicate</button><button class="btn danger" data-act="delete">Delete</button>` : ""}
          </div>
          ${field("Name", `<input data-f="__name" value="${esc(e.name)}" placeholder="doorbell">`, "What automations use: <code>popup: " + esc(e.name || "doorbell") + "</code>. Lower case, numbers, _ or -.")}
          <div class="field"><span>Shows</span>
            <div class="seg">${[["view", "Dashboard view"], ["card", "Cards (YAML)"], ["banner", "Banner"]].map(([k, l]) =>
              `<button class="${mode === k ? "on" : ""}" data-act="mode" data-v="${k}">${l}</button>`).join("")}</div>
          </div>
          ${mode === "view" ? field("Dashboard view", this._combo("view", "Search your dashboards…"),
            p.view ? `<a href="/${esc(p.view)}" target="_top">Open it</a> · <a href="/${esc(p.view)}?edit=1" target="_top">Edit its cards</a> (Home Assistant's dashboard editor; the popup follows)`
              : "Build the popup as a dashboard view (a dashboard for popups can be hidden from the sidebar), then pick it here.") : ""}
          ${mode === "card" ? field("Cards", `<textarea data-f="__cardtext" rows="10" spellcheck="false" placeholder="type: picture-entity&#10;entity: camera.front_door&#10;camera_view: live">${esc(e.cardText)}</textarea>
            <small class="${e.cardErr ? "errtxt" : ""}" id="carderr">${esc(e.cardErr || "Any card YAML, like a dashboard card's code editor.")}</small>`) : ""}
          ${mode === "banner" ? field("Message", input("message", "Someone is at the front door")) + field("Theme", input("theme", "warning"), "An Easy Alert Card theme for the banner's look: info, warning, emergency, motion…") : ""}
          ${field("Title", input("title", mode === "view" ? (viewOpt ? "the view's title" : "") : ""), "Shown above the popup. Template-free text; the time can be added by the automation.")}
          <div class="cols">
            ${field("Priority", `<select data-f="priority"><option value="">Default (${esc(this._state.settings?.defaults?.priority || "info")})</option>${PRIORITIES.map((x) => `<option value="${x}" ${p.priority === x ? "selected" : ""}>${x[0].toUpperCase() + x.slice(1)}</option>`).join("")}</select>`,
              "A higher open popup isn't replaced by a lower one; the lower one waits.")}
            ${field("Closes after (s)", input("duration", String(this._state.settings?.defaults?.duration ?? 30), "number"), "0 = until closed")}
            ${field("Snooze button (min)", input("snooze", String(this._state.settings?.defaults?.snooze ?? 30), "number"), "0 = no button")}
          </div>
          <label class="check"><input type="checkbox" data-f="close_all" ${p.close_all ? "checked" : ""}> Closed on one screen = closed on every screen</label>
          <h3>Who gets it</h3>
          ${field("Logins", this._combo("users", "Search users…"))}
          ${field("Devices", this._combo("devices", "Search devices…"), "Empty logins and devices = every open screen. Name devices on the Devices tab.")}
          ${mode !== "banner" ? field("Also notify phones", this._combo("phones", "Search phones…"), "A lock-screen notification with a camera snapshot; tapping it opens the view.") : ""}
          ${mode !== "banner" && (p.phones || []).length ? field("Phones' picture", this._combo("phone_image", "Default: the first camera in it")) : ""}
          ${mode !== "banner" ? `<h3>Size</h3><div class="cols">${field("Width", input("width", "100"), "share of the screen, or 600px")}${field("Height", input("height", "auto"), "empty = as tall as its cards")}</div>
            <label class="check"><input type="checkbox" data-f="wake" ${p.wake !== false ? "checked" : ""}> Wake Kiosk Satellite tablets first</label>` : ""}
          <label class="check"><input type="checkbox" data-f="dismissible" ${p.dismissible !== false ? "checked" : ""}> Can be closed (✕, tap outside, Escape)</label>
          <div class="actions">
            <button class="btn primary" data-act="save">${e.dirty || !e.old_name ? "Save" : "Saved"}</button>
            <button class="btn" data-act="test-edit" title="Saves, then shows it on this screen only">▶ Test here</button>
            <button class="btn" data-act="send-edit" title="Saves, then sends it to its targets">Send now</button>
          </div>
          <div class="field"><span>In an automation</span>
            <pre class="code">action: ${DOMAIN}.show
data:
  popup: ${esc(e.name || "doorbell")}</pre>
            <button class="btn small" data-act="copy">Copy</button>
          </div>
        </div>
        <div class="side">
          <div class="pv-head">Preview</div>
          <div class="pv-frame"><div class="pv-title">${esc(p.title || (mode === "view" ? viewOpt?.label?.split(" › ").pop() : "") || "")}</div><div id="pv"></div></div>
          <small class="muted">Close to how it looks; on a screen it's sized to fit, and cameras keep their shape.</small>
        </div>
      </div>`;
  }

  _combo(field, ph) {
    const multi = EasyAlertPopupsPanel.MULTI.has(field);
    const v = this._edit.popup[field];
    const chosen = multi ? (v || []) : (v ? [v] : []);
    const label = (val) => this._options(field).find((o) => o.value === val)?.label || val;
    return `<div class="combo" data-field="${field}">
      ${multi ? `<div class="chips">${chosen.map((c) => `<span class="chip">${esc(label(c))}<button data-act="unpick" data-field="${field}" data-v="${esc(c)}">✕</button></span>`).join("")}</div>` : ""}
      <input class="combo-in" data-q="${field}" value="${esc(multi ? (this._q[field] || "") : (this._q[field] ?? (v ? label(v) : "")))}" placeholder="${esc(ph)}" autocomplete="off">
      <div class="combo-list" data-list="${field}"></div>
    </div>`;
  }

  _renderCombo(field) {
    const list = this._root.querySelector(`[data-list="${field}"]`);
    if (!list) return;
    if (this._open !== field) { list.innerHTML = ""; list.classList.remove("open"); return; }
    const multi = EasyAlertPopupsPanel.MULTI.has(field);
    const q = (this._q[field] || "").trim().toLowerCase();
    const have = new Set(multi ? (this._edit.popup[field] || []) : []);
    let opts = this._options(field).filter((o) => !have.has(o.value));
    if (q && !(field === "view" && this._edit.popup.view && q === (this._options(field).find((o) => o.value === this._edit.popup.view)?.label || "").toLowerCase())) {
      opts = opts.filter((o) => `${o.label} ${o.hint || ""} ${o.value}`.toLowerCase().includes(q));
    }
    const custom = q && !opts.some((o) => o.value.toLowerCase() === q) && ["view", "users", "devices", "phones"].includes(field);
    list.innerHTML = opts.slice(0, 60).map((o) => `<div class="opt" data-pick="${esc(o.value)}" data-field="${field}"><b>${esc(o.label)}</b>${o.hint ? `<small>${esc(o.hint)}</small>` : ""}</div>`).join("")
      + (custom ? `<div class="opt" data-pick="${esc(this._q[field].trim())}" data-field="${field}"><b>Use “${esc(this._q[field].trim())}”</b><small>not in the list</small></div>` : "")
      + (!opts.length && !custom ? `<div class="opt none">${q ? "Nothing matches" : "Nothing to choose"}</div>` : "");
    list.classList.add("open");
  }

  _renderDevices() {
    const ds = this._state.devices || [];
    return `
      <div class="muted">Every device that has opened Home Assistant with Easy Alert Popups. Name one to send popups
        to it alone (<code>devices: [kitchen-tablet]</code>), even when others use the same login. ${this._state.open_screens} screen(s) open now.</div>
      ${ds.length ? `<table class="tbl"><thead><tr><th>Name</th><th>Calls itself</th><th>Login</th><th>Card</th><th>Seen</th><th></th></tr></thead><tbody>
        ${ds.map((d) => `<tr>
          <td><input class="small-in" data-dev="${esc(d.id)}" value="${esc(d.label || "")}" placeholder="${esc(d.name || "")}"></td>
          <td>${esc(d.name || "")}</td><td>${esc(d.user || "?")}</td><td>${esc(d.card_version || "")}</td>
          <td>${d.open ? `<span class="badge on">open now</span>` : esc(ago(d.last_seen))}</td>
          <td class="nowrap"><button class="btn small" data-act="dev-test" data-v="${esc(d.id)}" ${d.open ? "" : "disabled"}>Test</button>
            <button class="btn small danger" data-act="dev-forget" data-v="${esc(d.id)}">Forget</button></td></tr>`).join("")}
      </tbody></table>` : `<div class="empty">No device has connected yet. Open Home Assistant on a device (after updating), and it appears here.</div>`}`;
  }

  _renderActivity() {
    const act = this._state.activity || [], sn = this._state.snoozes || [];
    const icon = { show: "▶", close: "■", closed: "✕", snooze: "💤", snoozed: "💤" };
    const line = (a) => {
      if (a.kind === "show") return `Sent <b>${esc(a.popup_id || "")}</b> ${a.title ? `“${esc(a.title)}” ` : ""}to ${a.screens ?? 0} screen(s)${(a.targets || []).length ? ` (${esc(a.targets.map((x) => this._devName(x)).join(", "))})` : ""}${(a.phones || []).length ? `, phones: ${esc(a.phones.join(", "))}` : ""}${a.reason ? `<div class="muted">${esc(a.reason)}</div>` : ""}`;
      if (a.kind === "close") return `Closed by an action${a.popup_id ? ` (<b>${esc(a.popup_id)}</b>)` : ""} on ${a.screens ?? 0} screen(s)`;
      if (a.kind === "closed") return `<b>${esc(a.popup_id || "popup")}</b> closed by ${esc(a.how || "")} on ${esc(a.device || "?")} (${esc(a.user || "?")})`;
      if (a.kind === "snooze") return `<b>${esc(a.popup_id || a.key || "")}</b> snoozed ${a.minutes} min on ${esc(a.device || "?")} (${esc(a.user || "?")})`;
      if (a.kind === "snoozed") return `<b>${esc(a.popup_id || "")}</b> not sent: snoozed`;
      return esc(JSON.stringify(a));
    };
    return `
      <h3>Snoozed now</h3>
      ${sn.length ? `<div class="list">${sn.map((s) => `<div class="item"><div class="grow"><div class="name">${esc(s.kind === "popup" ? s.key.replace(/^(id|view):/, "") : s.key.split("||")[0])}</div>
        <div class="muted">${s.kind === "popup" ? "Popup" : "Card alert"} · ${esc(until(s.until))}</div></div>
        <button class="btn small" data-act="unsnooze" data-kind="${s.kind}" data-v="${esc(s.key)}">Unsnooze</button></div>`).join("")}</div>`
        : `<div class="muted">Nothing is snoozed.</div>`}
      <h3>Recent <button class="btn small" data-act="reload">Refresh</button></h3>
      ${act.length ? `<div class="list">${act.map((a) => `<div class="item"><div class="ico">${icon[a.kind] || "•"}</div><div class="grow">${line(a)}</div><div class="muted nowrap">${esc(ago(a.t))}</div></div>`).join("")}</div>`
        : `<div class="muted">Nothing yet since Home Assistant started.</div>`}`;
  }

  _renderSettings() {
    const st = this._state, d = st.settings?.defaults || {};
    return `
      <h3>Sidebar</h3>
      <label class="check"><input type="checkbox" data-set="sidebar" ${st.settings?.sidebar ? "checked" : ""}> Show Easy Alert Popups in the sidebar</label>
      <div class="muted">Hidden, this page is still at Settings → Devices &amp; services → Easy Alert Popups → Configure.</div>
      <h3>Defaults</h3>
      <div class="muted">For every popup and action that doesn't set its own.</div>
      <div class="cols">
        <label class="field"><span>Closes after (s)</span><input data-def="duration" type="number" value="${esc(d.duration ?? "")}" placeholder="30 (banners 8)"></label>
        <label class="field"><span>Snooze button (min)</span><input data-def="snooze" type="number" value="${esc(d.snooze ?? "")}" placeholder="30"></label>
        <label class="field"><span>Priority</span><select data-def="priority"><option value="">info</option>${PRIORITIES.map((x) => `<option value="${x}" ${d.priority === x ? "selected" : ""}>${x}</option>`).join("")}</select></label>
      </div>
      <button class="btn primary" data-act="save-defaults">Save defaults</button>
      <h3>Easy Alert Card</h3>
      <div>Version <b>${esc(st.card_version)}</b> ${st.card_source === "bundled" ? "(the copy included here)" : "(a separately installed copy, same or newer)"}.</div>
      ${st.stale_card ? `<div class="msg err">A separately installed Easy Alert Card (${esc(st.stale_card.theirs)}) is older, so the included one is used. Remove it in HACS, or update it. <a href="/config/repairs" target="_top">Repairs</a></div>` : ""}
      <div class="muted">Easy Alert Popups ${esc(st.version)}.</div>`;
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
    return viewToCard(conf, vref ?? "0")?.card || { type: "markdown", content: `No view “${vref}” on “${dash}”.` };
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
      if (mode !== "banner" && (k === "message" || k === "theme")) continue;
      if (["duration", "snooze"].includes(k)) { const n = Number(v); if (!Number.isFinite(n)) continue; out[k] = n; continue; }
      if (["width", "height"].includes(k) && /^\d+(\.\d+)?$/.test(String(v))) { out[k] = Number(v); continue; }
      out[k] = v;
    }
    if (out.wake === true) delete out.wake;
    if (out.dismissible === true) delete out.dismissible;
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
      const f = pick.dataset.field, v = pick.dataset.pick, p = this._edit.popup;
      if (EasyAlertPopupsPanel.MULTI.has(f)) { p[f] = [...new Set([...(p[f] || []), v])]; this._q[f] = ""; }
      else { p[f] = v; delete this._q[f]; this._open = null; }
      this._edit.dirty = true;
      this._render();
      if (EasyAlertPopupsPanel.MULTI.has(f)) { const inp = this._root.querySelector(`[data-q="${f}"]`); inp?.focus(); }
      return;
    }
    const b = ev.target.closest("[data-act]");
    if (!b) return;
    const act = b.dataset.act, v = b.dataset.v;
    if (act === "menu") { this.dispatchEvent(new CustomEvent("hass-toggle-menu", { bubbles: true, composed: true })); return; }
    if (act === "tab") { this._tab = v; this._edit = null; this._render(); if (v !== "popups") this._reload(); return; }
    if (act === "msg-x") { this._msg = null; this._render(); return; }
    if (act === "reload") { this._reload(); return; }
    if (act === "new") { this._newEdit(null, {}); return; }
    if (act === "edit") { this._newEdit(v, this._state.popups[v]); return; }
    if (act === "cancel") { if (this._edit?.dirty && !confirm("Leave without saving?")) return; this._edit = null; this._pv = null; this._render(); return; }
    if (act === "mode") { this._edit.mode = v; this._edit.dirty = true; this._render(); return; }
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
        service_data: { message: "Test from Easy Alert Popups", title: "This device", theme: "info", devices: [v] } });
        this._toast(r?.response?.screens ? "A test banner is showing on that device." : (r?.response?.reason || "It isn't open now."), !r?.response?.screens);
      } catch (err) { this._toast(err?.message || String(err), true); }
      return;
    }
    if (act === "dev-forget") { if (!confirm("Forget this device? It's listed again when it next connects.")) return; await this._ws({ type: `${DOMAIN}/device_label`, device_id: v, forget: true }); this._reload(); return; }
    if (act === "unsnooze") { await this._ws({ type: `${DOMAIN}/admin/unsnooze`, kind: b.dataset.kind, key: v }); this._reload(); return; }
    if (act === "save-defaults") {
      const defaults = {};
      for (const el of this._root.querySelectorAll("[data-def]")) { const k = el.dataset.def; defaults[k] = el.value === "" ? null : (k === "priority" ? el.value : Number(el.value)); }
      try { await this._ws({ type: `${DOMAIN}/admin/settings`, defaults }); await this._reload(); this._toast("Defaults saved."); } catch (err) { this._toast(err?.message || String(err), true); }
    }
  }

  _onInput(ev) {
    const t = ev.target;
    if (t.dataset.q) { this._q[t.dataset.q] = t.value; this._open = t.dataset.q; this._renderCombo(t.dataset.q); return; }
    if (!this._edit) return;
    const f = t.dataset.f;
    if (!f) return;
    this._edit.dirty = true;
    const sv = this._root.querySelector('[data-act="save"]'); if (sv) sv.textContent = "Save";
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
  :host { display: block; min-height: 100vh; background: var(--primary-background-color); color: var(--primary-text-color);
    font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif); }
  .top { display: flex; align-items: center; gap: 16px; padding: 0 16px; min-height: 56px; background: var(--app-header-background-color, var(--primary-color));
    color: var(--app-header-text-color, #fff); position: sticky; top: 0; z-index: 5; flex-wrap: wrap; box-sizing: border-box; }
  .btn svg { vertical-align: -4px; margin-right: 2px; }
  .icon svg { display: block; }
  .title { font-size: 20px; }
  .tabs { display: flex; gap: 4px; margin-left: auto; }
  .tab { background: none; border: 0; color: inherit; opacity: .75; padding: 8px 12px; font: inherit; cursor: pointer; border-bottom: 2px solid transparent; }
  .tab.on { opacity: 1; border-bottom-color: currentColor; }
  .body { max-width: 1100px; margin: 0 auto; padding: 16px; }
  .muted { color: var(--secondary-text-color); font-size: 14px; }
  .pad { padding: 16px; }
  h3 { font-size: 16px; font-weight: 500; margin: 22px 0 8px; display: flex; align-items: center; gap: 10px; }
  code, .code { font-family: var(--code-font-family, monospace); font-size: 13px; background: var(--secondary-background-color); border-radius: 4px; padding: 1px 4px; }
  .code { display: block; padding: 10px; white-space: pre; margin: 4px 0; }
  .btn { background: var(--card-background-color); color: var(--primary-text-color); border: 1px solid var(--divider-color); border-radius: 8px;
    padding: 7px 14px; font: inherit; font-size: 14px; cursor: pointer; white-space: nowrap; }
  .btn:hover { border-color: var(--primary-color); }
  .btn.primary { background: var(--primary-color); color: var(--text-primary-color, #fff); border-color: var(--primary-color); }
  .btn.danger { color: var(--error-color); }
  .btn.small { padding: 4px 10px; font-size: 13px; }
  .btn[disabled] { opacity: .4; cursor: default; }
  .icon { background: none; border: 0; color: inherit; font-size: 18px; cursor: pointer; padding: 4px 8px; }
  .msg { display: flex; align-items: center; gap: 10px; background: var(--card-background-color); border-left: 4px solid var(--success-color, #43a047);
    padding: 10px 14px; margin: 12px 16px 0; border-radius: 6px; box-shadow: var(--ha-card-box-shadow, 0 1px 3px rgba(0,0,0,.2)); }
  .msg.err { border-left-color: var(--error-color); }
  .msg .icon { margin-left: auto; font-size: 14px; }
  .row-head { display: flex; align-items: center; gap: 12px; margin-bottom: 12px; }
  .grow { flex: 1; min-width: 0; }
  .list { display: flex; flex-direction: column; gap: 8px; }
  .item { display: flex; align-items: center; gap: 10px; background: var(--card-background-color); border-radius: var(--ha-card-border-radius, 12px);
    padding: 12px 14px; box-shadow: var(--ha-card-box-shadow, none); border: 1px solid var(--divider-color); }
  .item .name { font-weight: 500; }
  .ico { width: 22px; text-align: center; }
  .nowrap { white-space: nowrap; }
  .empty { text-align: center; padding: 40px; color: var(--secondary-text-color); }
  .badge { display: inline-block; font-size: 11px; padding: 1px 8px; border-radius: 10px; background: var(--secondary-background-color); text-transform: uppercase; letter-spacing: .03em; }
  .badge.critical { background: var(--error-color); color: #fff; } .badge.warning { background: var(--warning-color, #ffa000); color: #000; }
  .badge.on { background: var(--success-color, #43a047); color: #fff; text-transform: none; }
  .editor { display: grid; grid-template-columns: minmax(0, 1fr) 380px; gap: 20px; align-items: start; }
  .editor.narrow { grid-template-columns: 1fr; }
  .form { background: var(--card-background-color); border-radius: var(--ha-card-border-radius, 12px); padding: 16px 18px; border: 1px solid var(--divider-color); }
  .field { display: flex; flex-direction: column; gap: 4px; margin: 12px 0; }
  .field > span { font-size: 13px; font-weight: 500; color: var(--secondary-text-color); }
  .field small { color: var(--secondary-text-color); font-size: 12px; }
  .field a { color: var(--primary-color); }
  .errtxt { color: var(--error-color) !important; }
  input, select, textarea { font: inherit; font-size: 14px; color: var(--primary-text-color); background: var(--secondary-background-color, rgba(0,0,0,.04));
    border: 1px solid var(--divider-color); border-radius: 6px; padding: 8px 10px; box-sizing: border-box; width: 100%; }
  textarea { font-family: var(--code-font-family, monospace); font-size: 13px; resize: vertical; }
  input:focus, select:focus, textarea:focus { outline: 2px solid var(--primary-color); outline-offset: -1px; }
  .small-in { padding: 5px 8px; min-width: 140px; }
  .cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(150px, 1fr)); gap: 0 12px; }
  .check { display: flex; align-items: center; gap: 8px; margin: 10px 0; font-size: 14px; cursor: pointer; }
  .check input { width: auto; }
  .seg { display: inline-flex; border: 1px solid var(--divider-color); border-radius: 8px; overflow: hidden; width: fit-content; }
  .seg button { background: none; border: 0; padding: 7px 14px; font: inherit; font-size: 14px; color: var(--primary-text-color); cursor: pointer; }
  .seg button.on { background: var(--primary-color); color: var(--text-primary-color, #fff); }
  .actions { display: flex; gap: 8px; flex-wrap: wrap; margin: 18px 0 8px; }
  .combo { position: relative; }
  .chips { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 6px; }
  .chip { display: inline-flex; align-items: center; gap: 4px; background: var(--secondary-background-color); border-radius: 14px; padding: 3px 4px 3px 10px; font-size: 13px; }
  .chip button { background: none; border: 0; cursor: pointer; color: var(--secondary-text-color); font-size: 12px; }
  .combo-list { display: none; position: absolute; left: 0; right: 0; top: calc(100% + 2px); z-index: 10; max-height: 280px; overflow: auto;
    background: var(--card-background-color); border: 1px solid var(--divider-color); border-radius: 8px; box-shadow: 0 6px 20px rgba(0,0,0,.25); }
  .combo-list.open { display: block; }
  .opt { padding: 8px 12px; cursor: pointer; display: flex; flex-direction: column; }
  .opt:hover { background: var(--secondary-background-color); }
  .opt small { color: var(--secondary-text-color); font-size: 12px; }
  .opt.none { color: var(--secondary-text-color); cursor: default; }
  .side { position: sticky; top: 72px; }
  .pv-head { font-size: 13px; font-weight: 500; color: var(--secondary-text-color); margin-bottom: 6px; }
  .pv-frame { background: var(--primary-background-color); border: 1px solid var(--divider-color); border-radius: 12px; overflow: hidden; box-shadow: 0 6px 24px rgba(0,0,0,.25); }
  .pv-title { padding: 10px 14px; font-weight: 600; border-bottom: 1px solid var(--divider-color); min-height: 20px; }
  #pv { padding: 8px; max-height: 70vh; overflow: auto; }
  .tbl { width: 100%; border-collapse: collapse; margin-top: 12px; background: var(--card-background-color); border-radius: 12px; overflow: hidden; }
  .tbl th, .tbl td { text-align: left; padding: 8px 10px; border-bottom: 1px solid var(--divider-color); font-size: 14px; }
  .tbl th { font-size: 12px; color: var(--secondary-text-color); font-weight: 500; }
  @media (max-width: 700px) {
    .top { gap: 4px 8px; padding: 4px 8px 0; }
    .tabs { margin-left: 0; width: 100%; overflow-x: auto; }
    .tab { padding: 8px 10px; }
    .row-head { flex-wrap: wrap; }
    .item { flex-wrap: wrap; }
    .item .grow { flex-basis: 100%; } .tbl th:nth-child(2), .tbl td:nth-child(2), .tbl th:nth-child(4), .tbl td:nth-child(4) { display: none; } }
`;

if (!customElements.get("easy-alert-popups-panel")) customElements.define("easy-alert-popups-panel", EasyAlertPopupsPanel);
