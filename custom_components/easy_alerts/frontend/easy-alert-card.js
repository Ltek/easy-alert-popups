/**
 * Easy Alert Card (Ltek)
 * Based on AlertTicker Card by djdevil (MIT) — https://github.com/djdevil/AlertTicker-Card
 * Part of Easy Alerts & Popups: https://github.com/Ltek/easy-alert-popups
 */
// Version: v2026.12.18.121
// ---------------------------------------------------------------------------
// LitElement bootstrap — resolves against the running HA instance
// ---------------------------------------------------------------------------
// Guard: if HA custom elements aren't registered yet (cold first load race),
// re-inject this script after ha-card is defined rather than crashing silently.
// The first of these whose base class has Lit's html (hui-view's doesn't, and pages outside a dashboard, such as
// the Easy Alerts & Popups page, have no ha-panel-lovelace)
const _atcBase = ["ha-panel-lovelace", "ha-card", "hui-masonry-view", "hui-view"].map((n) => customElements.get(n))
  .find((c) => c && typeof Object.getPrototypeOf(c)?.prototype?.html === "function") ||
  customElements.get("ha-panel-lovelace") || customElements.get("hui-view") || customElements.get("ha-card");
if (!_atcBase) {
  customElements.whenDefined("ha-card").then(() => {
    if (!customElements.get("easy-alert-card")) {
      const _existing = document.querySelector('script[src*="easy-alert-card.js"]');
      if (_existing) {
        const _s = document.createElement("script");
        _s.src = _existing.src + (_existing.src.includes("?") ? "&" : "?") + "_eacr=" + Date.now();
        document.head.appendChild(_s);
      }
    }
  });
  throw new Error("Easy Alert Card: HA not ready yet — will auto-retry once ha-card is defined.");
}
const LitElement = Object.getPrototypeOf(_atcBase);
const html = LitElement.prototype.html;
const css = LitElement.prototype.css ?? ((strings, ...values) => {
  let cssText = strings[0];
  values.forEach((v, i) => { cssText += (v?.cssText ?? v ?? '') + strings[i + 1]; });
  return { cssText, _$cssResult$: true };
});

// ---------------------------------------------------------------------------
// Card version — declared early so getConfigElement() can reference it
// ---------------------------------------------------------------------------
const CARD_VERSION = "2026.12.18.121";

// ---------------------------------------------------------------------------
// Moving from AlertTicker Card: copy its saved browser state once (snoozes,
// dismissals, latched persistent alerts, trigger states, history). Only keys this
// card doesn't have yet are written; AlertTicker's own keys are never changed.
// ---------------------------------------------------------------------------
function _eacImportAlertTickerState(ls) {
  try {
    if (!ls || ls.getItem("eac-migrated")) return 0;
    let n = 0;
    const keys = [];
    for (let i = 0; i < ls.length; i++) keys.push(ls.key(i));
    for (const k of keys) {
      if (!k || !/^atc-(snooze|dismissed|persistent|trigger-states|history(-.*)?)$/.test(k)) continue;
      const to = "eac-" + k.slice(4);
      if (ls.getItem(to) == null) { ls.setItem(to, ls.getItem(k)); n++; }
    }
    ls.setItem("eac-migrated", "1");
    return n;
  } catch (_) { return 0; }
}
_eacImportAlertTickerState(globalThis.localStorage);

// ---------------------------------------------------------------------------
// Google Cast compatibility (#171)
// Cast exposes adoptedStyleSheets on ShadowRoot but the setter throws
// "Failed to convert value to 'CSSStyleSheet'" — patch it with a fallback
// that injects <style> elements instead.
// ---------------------------------------------------------------------------
(function () {
  try {
    const desc = Object.getOwnPropertyDescriptor(ShadowRoot.prototype, "adoptedStyleSheets");
    if (!desc?.set) return;
    const origSet = desc.set;
    Object.defineProperty(ShadowRoot.prototype, "adoptedStyleSheets", {
      ...desc,
      set(sheets) {
        try {
          origSet.call(this, sheets);
        } catch (_) {
          for (const sheet of (sheets || [])) {
            if (!sheet) continue;
            try {
              const el = document.createElement("style");
              el.setAttribute("data-eac-cast", "");
              el.textContent = Array.from(sheet.cssRules || [], (r) => r.cssText).join("\n");
              if (el.textContent) this.appendChild(el);
            } catch (_) {}
          }
        }
      },
    });
  } catch (_) {}
})();

// The animated designs, briefly (the designs themselves are in easy-alert-designs.js, loaded when first needed)
// @design-meta-start (made by tools/designs/make_preview.py)
const _EAD_META = {"soft":{"n":"Info (no animation)","f":"Info","i":"mdi:information-outline","p":"info"},"doorbell":{"n":"Doorbell","f":"Security","i":"mdi:bell-ring","c":"244,67,54","p":"critical"},"alarm":{"n":"Alarm","f":"Security","i":"mdi:alarm-light","c":"233,30,99","p":"critical"},"alarm-round":{"n":"Alarm (round)","f":"Security","i":"mdi:shield-alert","c":"244,67,54","p":"critical"},"alarm-panel":{"n":"Alarm panel","f":"Security","i":"mdi:shield-home","c":"76,175,80","p":"info"},"alarm-armed":{"n":"Alarm armed","f":"Security","i":"mdi:shield-lock","c":"244,67,54","p":"warning"},"alarm-disarmed":{"n":"Alarm disarmed","f":"Security","i":"mdi:shield-off","c":"76,175,80","p":"info"},"alarm-triggered":{"n":"Alarm triggered","f":"Security","i":"mdi:shield-alert","c":"255,87,34","p":"critical"},"alarm-arming":{"n":"Alarm arming","f":"Security","i":"mdi:shield-sync","c":"255,152,0","p":"warning"},"lock":{"n":"Lock","f":"Security","i":"mdi:lock-open-variant","c":"244,67,54","p":"warning"},"open-door":{"n":"Open door","f":"Security","i":"mdi:door-open","c":"255,152,0","p":"warning"},"garage-door":{"n":"Garage door","f":"Security","i":"mdi:garage-open","c":"255,152,0","p":"warning"},"garage-door-lift":{"n":"Garage door (lift)","f":"Security","i":"mdi:garage-alert","c":"255,193,7","p":"warning"},"motion":{"n":"Motion","f":"Security","i":"mdi:motion-sensor","c":"158,158,158","p":"info"},"motion-sensor":{"n":"Motion sensor","f":"Security","i":"mdi:radar","c":"244,67,54","p":"warning"},"motion-sensor-sweep":{"n":"Motion sensor (sweep)","f":"Security","i":"mdi:walk","c":"0,150,136","p":"info"},"vibration":{"n":"Vibration","f":"Security","i":"mdi:vibrate","c":"244,67,54","p":"warning"},"water-leak":{"n":"Water leak","f":"Security","i":"mdi:pipe-leak","c":"33,150,243","p":"critical"},"water-leak-flood":{"n":"Water leak (flood)","f":"Security","i":"mdi:water-alert","c":"33,150,243","p":"critical"},"mailbox":{"n":"Mailbox","f":"Security","i":"mdi:mailbox-up","c":"255,152,0","p":"info"},"smart-plug":{"n":"Smart plug","f":"Power and devices","i":"mdi:power-plug","c":"76,175,80","p":"info"},"smart-plug-pulse":{"n":"Smart plug (pulse)","f":"Power and devices","i":"mdi:power-socket-eu","c":"76,175,80","p":"info"},"smart-plug-arcs":{"n":"Smart plug (arcs)","f":"Power and devices","i":"mdi:power-socket-eu","c":"76,175,80","p":"info"},"plug":{"n":"Plug","f":"Power and devices","i":"mdi:power-socket-eu","c":"139,195,74","p":"info"},"charger":{"n":"Charger","f":"Power and devices","i":"mdi:ev-station","c":"76,175,80","p":"info"},"solar-panels":{"n":"Solar panels","f":"Power and devices","i":"mdi:solar-power-variant","c":"255,193,7","p":"info"},"fan":{"n":"Fan","f":"Power and devices","i":"mdi:fan","c":"33,150,243","p":"info"},"fan-turbo":{"n":"Fan (turbo)","f":"Power and devices","i":"mdi:fan","c":"0,188,212","p":"info"},"fan-breeze":{"n":"Fan (breeze)","f":"Power and devices","i":"mdi:ceiling-fan","c":"0,150,136","p":"info"},"heater":{"n":"Heater","f":"Power and devices","i":"mdi:heat-wave","c":"255,87,34","p":"info"},"heater-radiant":{"n":"Heater (radiant)","f":"Power and devices","i":"mdi:radiator","c":"255,193,7","p":"info"},"fireplace":{"n":"Fireplace","f":"Power and devices","i":"mdi:fire","c":"255,87,34","p":"info"},"lamp":{"n":"Lamp","f":"Power and devices","i":"mdi:lamp","c":"255,235,59","p":"info"},"lamp-sweep":{"n":"Lamp (sweep)","f":"Power and devices","i":"mdi:floor-lamp","c":"255,193,7","p":"info"},"led-strip":{"n":"LED strip","f":"Power and devices","i":"mdi:led-strip-variant","c":"33,150,243","p":"info"},"rgb-lights":{"n":"RGB lights","f":"Power and devices","i":"mdi:led-on","c":"156,39,176","p":"info"},"projector":{"n":"Projector","f":"Power and devices","i":"mdi:projector","c":"156,39,176","p":"info"},"tv":{"n":"TV","f":"Power and devices","i":"mdi:television","c":"33,150,243","p":"info"},"tv-scan":{"n":"TV (scan)","f":"Power and devices","i":"mdi:television-play","c":"0,188,212","p":"info"},"speaker":{"n":"Speaker","f":"Power and devices","i":"mdi:speaker","c":"156,39,176","p":"info"},"router":{"n":"Router","f":"Power and devices","i":"mdi:router-wireless","c":"33,150,243","p":"warning"},"console":{"n":"Console","f":"Power and devices","i":"mdi:controller","c":"156,39,176","p":"info"},"game-handheld":{"n":"Game handheld","f":"Power and devices","i":"mdi:nintendo-switch","c":"244,67,54","p":"info"},"gaming-pc":{"n":"Gaming PC","f":"Power and devices","i":"mdi:desktop-tower","c":"233,30,99","p":"info"},"pc":{"n":"PC","f":"Power and devices","i":"mdi:desktop-classic","c":"33,150,243","p":"info"},"home-server":{"n":"Home server","f":"Power and devices","i":"mdi:server-network","c":"76,175,80","p":"info"},"led-clock":{"n":"LED clock","f":"Power and devices","i":"mdi:clock-digital","c":"0,188,212","p":"info"},"washing-machine":{"n":"Washing machine","f":"Appliances","i":"mdi:washing-machine","c":"33,150,243","p":"info"},"washing-machine-bubbles":{"n":"Washing machine (bubbles)","f":"Appliances","i":"mdi:washing-machine","c":"0,188,212","p":"info"},"washing-machine-drum":{"n":"Washing machine (drum)","f":"Appliances","i":"mdi:washing-machine","c":"33,150,243","p":"info"},"washing-machine-spin":{"n":"Washing machine (spin)","f":"Appliances","i":"mdi:washing-machine","c":"33,150,243","p":"info"},"dishwasher":{"n":"Dishwasher","f":"Appliances","i":"mdi:dishwasher","c":"0,150,136","p":"info"},"kettle":{"n":"Kettle","f":"Appliances","i":"mdi:kettle-steam","c":"121,85,72","p":"info"},"fridge":{"n":"Fridge","f":"Appliances","i":"mdi:fridge-industrial","c":"0,188,212","p":"warning"},"fridge-frosted":{"n":"Fridge (frosted)","f":"Appliances","i":"mdi:fridge-industrial-alert","c":"3,169,244","p":"warning"},"vacuum":{"n":"Vacuum","f":"Appliances","i":"mdi:robot-vacuum","c":"33,150,243","p":"info"},"3d-printer":{"n":"3D printer","f":"Appliances","i":"mdi:printer-3d-nozzle","c":"156,39,176","p":"info"},"3d-printer-layers":{"n":"3D printer (layers)","f":"Appliances","i":"mdi:printer-3d","c":"156,39,176","p":"info"},"printer":{"n":"Printer","f":"Appliances","i":"mdi:printer","c":"255,193,7","p":"info"},"printer-scan":{"n":"Printer (scan)","f":"Appliances","i":"mdi:printer","c":"33,150,243","p":"info"},"printer-ink-colours":{"n":"Printer ink (colours)","f":"Appliances","i":"mdi:printer-alert","c":"233,30,99","p":"warning"},"printer-ink-drops":{"n":"Printer ink (drops)","f":"Appliances","i":"mdi:water","c":"156,39,176","p":"warning"},"printer-ink-black":{"n":"Printer ink (black)","f":"Appliances","i":"mdi:printer","c":"96,108,120","p":"warning"},"water-pump":{"n":"Water pump","f":"Appliances","i":"mdi:pump","c":"33,150,243","p":"info"},"sprinkler":{"n":"Sprinkler","f":"Appliances","i":"mdi:sprinkler-variant","c":"33,150,243","p":"info"},"sprinkler-corner":{"n":"Sprinkler (corner)","f":"Appliances","i":"mdi:sprinkler","c":"0,150,136","p":"info"},"air-purifier":{"n":"Air purifier","f":"Appliances","i":"mdi:air-purifier","c":"3,169,244","p":"info"},"roller-shade":{"n":"Roller shade","f":"Appliances","i":"mdi:roller-shade","c":"255,193,7","p":"info"},"curtains":{"n":"Curtains","f":"Appliances","i":"mdi:curtains","c":"156,39,176","p":"info"},"temperature-c":{"n":"Temperature (°C)","f":"Levels","i":"mdi:thermometer","c":null,"p":"warning"},"temperature-f":{"n":"Temperature (°F)","f":"Levels","i":"mdi:thermometer","c":null,"p":"warning"},"humidity":{"n":"Humidity","f":"Levels","i":"mdi:water-percent","c":null,"p":"critical"},"air-quality-home":{"n":"Air quality (home)","f":"Levels","i":"mdi:air-filter","c":null,"p":"warning"},"air-quality-eu":{"n":"Air quality (EU)","f":"Levels","i":"mdi:air-filter","c":null,"p":"warning"},"air-quality-us":{"n":"Air quality (US)","f":"Levels","i":"mdi:air-filter","c":null,"p":"info"},"co2":{"n":"CO₂","f":"Levels","i":"mdi:molecule-co2","c":null,"p":"warning"},"voc":{"n":"VOC","f":"Levels","i":"mdi:air-filter","c":null,"p":"warning"},"pressure":{"n":"Pressure","f":"Levels","i":"mdi:gauge","c":null,"p":"info"},"light-lux":{"n":"Light (lux)","f":"Levels","i":"mdi:weather-night","c":null,"p":"info"},"pollen-grass":{"n":"Pollen: grass","f":"Levels","i":"mdi:grass","c":null,"p":"warning"},"pollen-trees":{"n":"Pollen: trees","f":"Levels","i":"mdi:forest","c":null,"p":"info"},"pollen-weeds":{"n":"Pollen: weeds","f":"Levels","i":"mdi:flower-pollen","c":null,"p":"info"},"water-boiler-c":{"n":"Water boiler (°C)","f":"Levels","i":"mdi:water-boiler","c":null,"p":"critical"},"water-boiler-f":{"n":"Water boiler (°F)","f":"Levels","i":"mdi:water-boiler","c":null,"p":"critical"},"water-tank":{"n":"Water tank","f":"Levels","i":"mdi:water","c":"33,150,243","p":"warning"},"fuel-tank":{"n":"Fuel tank","f":"Levels","i":"mdi:barrel","c":"255,193,7","p":"warning"},"window":{"n":"Window","f":"Security","i":"mdi:window-open-variant","c":"128,216,255","p":"warning"},"window-tilt":{"n":"Window (tilt)","f":"Security","i":"mdi:window-open","c":"0,188,212","p":"warning"},"window-slide":{"n":"Window (slide)","f":"Security","i":"mdi:window-shutter-open","c":"0,150,136","p":"warning"},"fire":{"n":"Fire","f":"Security","i":"mdi:fire-alert","c":"244,67,54","p":"critical"},"fire-inferno":{"n":"Fire (inferno)","f":"Security","i":"mdi:fire","c":"255,87,34","p":"critical"},"fire-sparks":{"n":"Fire (sparks)","f":"Security","i":"mdi:fire-alert","c":"255,152,0","p":"critical"},"fire-flame":{"n":"Fire (flame)","f":"Security","i":"mdi:fire","c":"244,67,54","p":"critical"},"smoke":{"n":"Smoke","f":"Security","i":"mdi:smoke-detector-variant-alert","c":"158,158,158","p":"critical"},"intruder":{"n":"Intruder","f":"Security","i":"mdi:account-alert","c":"244,67,54","p":"critical"},"emergency":{"n":"Emergency","f":"Alerts","i":"mdi:alarm-light","c":"244,67,54","p":"critical"},"warning":{"n":"Warning","f":"Alerts","i":"mdi:alert","c":"255,152,0","p":"warning"},"caution":{"n":"Caution","f":"Alerts","i":"mdi:alert-octagon","c":"255,235,59","p":"warning"},"nuclear":{"n":"Nuclear","f":"Alerts","i":"mdi:radioactive","c":"255,193,7","p":"critical"},"toxic":{"n":"Toxic","f":"Alerts","i":"mdi:skull-crossbones","c":"139,195,74","p":"critical"},"notification":{"n":"Notification","f":"Alerts","i":"mdi:bell","c":"33,150,243","p":"info"},"tip":{"n":"Tip","f":"Alerts","i":"mdi:lightbulb-on","c":"255,235,59","p":"info"},"success":{"n":"Success","f":"Alerts","i":"mdi:check-circle","c":"76,175,80","p":"info"},"check":{"n":"Check","f":"Alerts","i":"mdi:check-decagram","c":"76,175,80","p":"info"},"celebration":{"n":"Celebration","f":"Alerts","i":"mdi:party-popper","c":"233,30,99","p":"info"},"update":{"n":"Update","f":"Alerts","i":"mdi:update","c":"33,150,243","p":"info"},"presence":{"n":"Presence","f":"People","i":"mdi:home-account","c":"33,150,243","p":"info"},"heartbeat":{"n":"Heartbeat","f":"People","i":"mdi:heart-pulse","c":"244,67,54","p":"warning"},"battery-low":{"n":"Battery low","f":"Power and devices","i":"mdi:battery-alert-variant-outline","c":"255,193,7","p":"warning"},"battery":{"n":"Battery","f":"Power and devices","i":"mdi:battery-charging-high","c":"76,175,80","p":"info"},"voltage":{"n":"Voltage","f":"Power and devices","i":"mdi:flash-alert","c":"255,235,59","p":"warning"},"satellite":{"n":"Satellite","f":"Power and devices","i":"mdi:satellite-uplink","c":"33,150,243","p":"warning"},"plant":{"n":"Plant","f":"Appliances","i":"mdi:sprout","c":"76,175,80","p":"info"},"lightning":{"n":"Lightning","f":"Weather","i":"mdi:weather-lightning","c":"156,39,176","p":"warning"},"storm":{"n":"Storm","f":"Weather","i":"mdi:weather-pouring","c":"33,150,243","p":"warning"},"wind":{"n":"Wind","f":"Weather","i":"mdi:weather-windy","c":"3,169,244","p":"warning"},"cloudy":{"n":"Cloudy","f":"Weather","i":"mdi:weather-cloudy","c":"3,169,244","p":"info"},"frost":{"n":"Frost","f":"Weather","i":"mdi:snowflake-alert","c":"3,169,244","p":"info"},"sunrise":{"n":"Sunrise","f":"Weather","i":"mdi:weather-sunset-up","c":"255,193,7","p":"info"},"countdown":{"n":"Countdown","f":"Timers","i":"mdi:timer-outline","c":"0,188,212","p":"info"},"hourglass":{"n":"Hourglass","f":"Timers","i":"mdi:timer-sand","c":"255,193,7","p":"info"},"timer-pulse":{"n":"Timer (pulse)","f":"Timers","i":"mdi:timer-alert-outline","c":"244,67,54","p":"warning"},"timer-ring":{"n":"Timer (ring)","f":"Timers","i":"mdi:timer","c":"0,188,212","p":"info"},"neon":{"n":"Neon","f":"Style","i":"mdi:lightning-bolt","c":"233,30,99","p":"info"},"glass":{"n":"Glass","f":"Style","i":"mdi:cube-outline","c":"3,169,244","p":"info"},"matrix":{"n":"Matrix","f":"Style","i":"mdi:matrix","c":"76,175,80","p":"info"},"retro":{"n":"Retro","f":"Style","i":"mdi:television-classic","c":"255,193,7","p":"info"},"cyberpunk":{"n":"Cyberpunk","f":"Style","i":"mdi:robot","c":"233,30,99","p":"info"},"vapor":{"n":"Vapor","f":"Style","i":"mdi:palm-tree","c":"156,39,176","p":"info"},"lava":{"n":"Lava","f":"Style","i":"mdi:volcano","c":"255,87,34","p":"info"},"aurora":{"n":"Aurora","f":"Style","i":"mdi:weather-night","c":"0,150,136","p":"info"},"hologram":{"n":"Hologram","f":"Style","i":"mdi:hexagon-multiple","c":"0,188,212","p":"info"},"portal":{"n":"Portal","f":"Style","i":"mdi:orbit","c":"156,39,176","p":"info"},"nebula":{"n":"Nebula","f":"Style","i":"mdi:star-shooting","c":"103,58,183","p":"info"},"prism":{"n":"Prism","f":"Style","i":"mdi:triangle-outline","c":"233,30,99","p":"info"},"arcade":{"n":"Arcade","f":"Style","i":"mdi:gamepad-variant","c":"156,39,176","p":"info"},"diamond":{"n":"Diamond","f":"Style","i":"mdi:diamond-stone","c":"0,188,212","p":"info"},"quantum":{"n":"Quantum","f":"Style","i":"mdi:atom","c":"63,81,181","p":"info"},"void":{"n":"Void","f":"Style","i":"mdi:circle-slice-8","c":"103,58,183","p":"critical"},"minimal":{"n":"Minimal","f":"Style","i":"mdi:circle-small","c":"158,158,158","p":"info"},"music":{"n":"Music","f":"Power and devices","i":"mdi:music","c":"156,39,176","p":"info"},"door":{"n":"Door","f":"Security","i":"mdi:door-open","c":"255,152,0","p":"warning"},"radar":{"n":"Radar","f":"Security","i":"mdi:radar","c":"139,195,74","p":"warning"},"leak":{"n":"Leak","f":"Security","i":"mdi:water-alert-outline","c":"3,169,244","p":"critical"},"flood":{"n":"Flood","f":"Security","i":"mdi:home-flood","c":"33,150,243","p":"critical"},"water":{"n":"Water","f":"Security","i":"mdi:water","c":"0,188,212","p":"critical"},"shield":{"n":"Shield","f":"Security","i":"mdi:shield-check","c":"76,175,80","p":"info"},"info":{"n":"Info","f":"Alerts","i":"mdi:information","c":"3,169,244","p":"info"},"tips":{"n":"Tips","f":"Alerts","i":"mdi:lightbulb-on-outline","c":"255,193,7","p":"info"},"confetti":{"n":"Confetti","f":"Alerts","i":"mdi:party-popper","c":"156,39,176","p":"info"},"power":{"n":"Power","f":"Power and devices","i":"mdi:power","c":"76,175,80","p":"info"},"light":{"n":"Light","f":"Power and devices","i":"mdi:lightbulb-on","c":"255,235,59","p":"info"},"volt":{"n":"Volt","f":"Power and devices","i":"mdi:lightning-bolt-circle","c":"255,235,59","p":"warning"},"battery-3d":{"n":"Battery (3D)","f":"Power and devices","i":"mdi:battery-30","c":"255,193,7","p":"warning"},"cloud":{"n":"Cloud","f":"Weather","i":"mdi:cloud","c":"3,169,244","p":"info"},"temperature":{"n":"Temperature","f":"Levels","i":"mdi:thermometer-alert","c":"255,152,0","p":"warning"},"ticker":{"n":"Ticker","f":"Style","i":"mdi:newspaper-variant-outline","c":"33,150,243","p":"info"}};
// @design-meta-end

// ---------------------------------------------------------------------------
// Theme metadata — drives default icons and category labels
// ---------------------------------------------------------------------------
const THEME_META = {
  // --- Critical ---
  emergency:    { icon: "🚨", category: "critical", color: "#ff5252", bg: "linear-gradient(135deg,#1a0000,#3d0000)" },
  fire:         { icon: "🔥", category: "critical", color: "#ff6d00", bg: "linear-gradient(135deg,#1a0800,#3d1500)" },
  alarm:        { icon: "🔴", category: "critical", color: "#ff1744", bg: "linear-gradient(135deg,#0d0000,#1a0000)" },
  lightning:    { icon: "🌩️", category: "critical", color: "#d500f9", bg: "linear-gradient(135deg,#0d001a,#1a0033)" },
  nuclear:      { icon: "☢️", category: "critical", color: "#ffd54f", bg: "linear-gradient(135deg,#1a1000,#2e1c00)" },
  flood:        { icon: "🌊", category: "critical", color: "#40c4ff", bg: "linear-gradient(135deg,#000d1a,#00264d)" },
  water:        { icon: "🌊", category: "critical", color: "#40c4ff", bg: "linear-gradient(135deg,#000d1a,#00264d)" },
  motion:       { icon: "👁️", category: "critical", color: "#00e676", bg: "linear-gradient(135deg,#001a00,#003300)" },
  intruder:     { icon: "🚷", category: "critical", color: "#ff1744", bg: "linear-gradient(135deg,#0d0000,#1a0000)" },
  toxic:        { icon: "☠️", category: "critical", color: "#76ff03", bg: "linear-gradient(135deg,#0a0f00,#141f00)" },
  // --- Warning ---
  warning:      { icon: "⚠️", category: "warning",  color: "#ffab40", bg: "linear-gradient(135deg,#e65100,#ef6c00)" },
  caution:      { icon: "🟡", category: "warning",  color: "#ffc107", bg: "linear-gradient(135deg,#1a1400,#3d3200)" },
  radar:        { icon: "🎯", category: "warning",  color: "#64ffda", bg: "linear-gradient(135deg,#001a00,#002e1a)" },
  temperature:  { icon: "🌡️", category: "warning",  color: "#ff6d00", bg: "linear-gradient(135deg,#1a0800,#3d1500)" },
  battery:      { icon: "🔋", category: "warning",  color: "#ffca28", bg: "linear-gradient(135deg,#1a1400,#2e2200)" },
  battery3d:    { icon: "🔋", category: "warning",  color: "#4caf50", bg: "linear-gradient(135deg,#0a1a0a,#1a2e1a)" },
  door:         { icon: "🚪", mdiIcon: "mdi:door-open",            animClass: "eac-icon-swing",   wrapClass: "eac-icon-wrap-h", category: "warning",  color: "#ffab40", bg: "linear-gradient(135deg,#1a1000,#2e1c00)" },
  window:       { icon: "🪟", mdiIcon: "mdi:window-open-variant", animClass: "eac-icon-swing-v", wrapClass: "eac-icon-wrap-v", category: "warning",  color: "#80d8ff", bg: "linear-gradient(135deg,#001a2e,#00294d)" },
  smoke:        { icon: "🌫️", category: "warning",  color: "#b0bec5", bg: "linear-gradient(135deg,#1a1a1a,#2e2e2e)" },
  wind:         { icon: "💨", category: "warning",  color: "#80d8ff", bg: "linear-gradient(135deg,#001433,#002e66)" },
  leak:         { icon: "💧", category: "warning",  color: "#40c4ff", bg: "linear-gradient(135deg,#001433,#002e66)" },
  // --- Info ---
  info:         { icon: "ℹ️", category: "info",     color: "#40c4ff", bg: "linear-gradient(135deg,#0d47a1,#1565c0)" },
  notification: { icon: "🔔", category: "info",     color: "#40c4ff", bg: "linear-gradient(135deg,#001a33,#002e5c)" },
  aurora:       { icon: "🌌", category: "info",     color: "#ea80fc", bg: "linear-gradient(135deg,#0d0019,#1a0033)" },
  hologram:     { icon: "🔷", category: "info",     color: "#18ffff", bg: "linear-gradient(135deg,#001a1a,#003333)" },
  presence:     { icon: "🏠", category: "info",     color: "#40c4ff", bg: "linear-gradient(135deg,#001a33,#002e5c)" },
  update:       { icon: "🔄", category: "info",     color: "#40c4ff", bg: "linear-gradient(135deg,#001433,#002e66)" },
  cloud:        { icon: "☁️", category: "info",     color: "#82b1ff", bg: "linear-gradient(135deg,#001433,#002e66)" },
  satellite:    { icon: "📡", category: "info",     color: "#40c4ff", bg: "linear-gradient(135deg,#001433,#002e66)" },
  tips:         { icon: "💡", category: "info",     color: "#ffeb3b", bg: "linear-gradient(135deg,#1a1400,#2e2600)" },
  light:        { icon: "🔆", category: "info",     color: "#ffd600", bg: "linear-gradient(135deg,#0d0b00,#1a1500)" },
  // --- OK / Success ---
  success:      { icon: "✅", category: "ok",       color: "#69f0ae", bg: "linear-gradient(135deg,#1b5e20,#2e7d32)" },
  check:        { icon: "🟢", category: "ok",       color: "#69f0ae", bg: "linear-gradient(135deg,#001a00,#003300)" },
  confetti:     { icon: "🎉", category: "ok",       color: "#69f0ae", bg: "linear-gradient(135deg,#1b5e20,#2e7d32)" },
  heartbeat:    { icon: "💓", category: "ok",       color: "#ff4081", bg: "linear-gradient(135deg,#1a0019,#330033)" },
  shield:       { icon: "🛡️", category: "ok",       color: "#69f0ae", bg: "linear-gradient(135deg,#001a00,#003300)" },
  power:        { icon: "⚡", category: "ok",       color: "#ffab40", bg: "linear-gradient(135deg,#1a0f00,#2e1c00)" },
  sunrise:      { icon: "🌅", category: "ok",       color: "#ffd54f", bg: "linear-gradient(135deg,#1a0f00,#2e2200)" },
  plant:        { icon: "🌱", category: "ok",       color: "#69f0ae", bg: "linear-gradient(135deg,#001400,#002900)" },
  lock:         { icon: "🔒", category: "ok",       color: "#69f0ae", bg: "linear-gradient(135deg,#001a00,#003300)" },
  // --- 3D Spectacular ---
  portal:   { icon: "🌀", category: "critical", color: "#ff1744", bg: "linear-gradient(135deg,#1a0005,#2d0010)" },
  void:     { icon: "⚫", category: "critical", color: "#d500f9", bg: "linear-gradient(135deg,#08000f,#14002a)" },
  volt:     { icon: "⚡", category: "warning",  color: "#f9f926", bg: "linear-gradient(135deg,#080800,#141400)" },
  nebula:   { icon: "🌌", category: "warning",  color: "#ce93d8", bg: "linear-gradient(135deg,#0d0019,#0a1529)" },
  prism:    { icon: "💎", category: "info",     color: "#ffffff", bg: "linear-gradient(135deg,#0a0a14,#14141e)" },
  arcade:   { icon: "🕹️", category: "info",     color: "#00e5ff", bg: "linear-gradient(135deg,#00050d,#00101a)" },
  diamond:  { icon: "💠", category: "ok",       color: "#80deea", bg: "linear-gradient(135deg,#00141a,#001a24)" },
  quantum:  { icon: "⚛️", category: "ok",       color: "#69f0ae", bg: "linear-gradient(135deg,#001a0d,#001a19)" },
  // --- Weather Forecast ---
  storm:    { icon: "⛈️", category: "warning",  color: "#82b0ff", bg: "linear-gradient(160deg,#050810,#080f1a,#0c1628)" },
  frost:    { icon: "❄️", category: "info",     color: "#90caf9", bg: "linear-gradient(160deg,#020610,#040d1c,#06142a)" },
  // --- Style ---
  ticker:       { icon: "📰", category: "style",    color: "#ea80fc", bg: "linear-gradient(135deg,#0d0019,#1a0033)" },
  neon:         { icon: "⚡", category: "style",    color: "#ea80fc", bg: "linear-gradient(135deg,#0d0019,#1a0033)" },
  glass:        { icon: "🔮", category: "style",    color: "#40c4ff", bg: "linear-gradient(135deg,rgba(255,255,255,0.08),rgba(255,255,255,0.03))" },
  matrix:       { icon: "💻", category: "style",    color: "#00ff41", bg: "linear-gradient(135deg,#0a0f0a,#0d1a0d)" },
  minimal:      { icon: "📋", category: "style",    color: "#cfd8dc", bg: "linear-gradient(135deg,#1a1a1a,#2a2a2a)" },
  retro:        { icon: "📺", category: "style",    color: "#ff6d00", bg: "linear-gradient(135deg,#1a0800,#2e1400)" },
  cyberpunk:    { icon: "🤖", category: "style",    color: "#ff00ff", bg: "linear-gradient(135deg,#0d0019,#00001a)" },
  vapor:        { icon: "🌸", category: "style",    color: "#ff80ab", bg: "linear-gradient(135deg,#1a001a,#330033)" },
  lava:         { icon: "🌋", category: "style",    color: "#ff6d00", bg: "linear-gradient(135deg,#1a0000,#3d0000)" },
  // --- Timer ---
  countdown:    { icon: "⏱️", category: "timer",    color: "#18ffff", bg: "linear-gradient(135deg,#003333,#005555)" },
  hourglass:    { icon: "⏳", category: "timer",    color: "#18ffff", bg: "linear-gradient(135deg,#003333,#005555)" },
  timer_pulse:  { icon: "💥", category: "timer",    color: "#ff4444", bg: "linear-gradient(135deg,#1a0000,#2e0000)" },
  timer_ring:   { icon: "🔵", category: "timer",    color: "#18ffff", bg: "linear-gradient(135deg,#001a1a,#003333)" },
  // --- Music ---
  music:        { icon: "🎵", category: "info",     color: "#e040fb", bg: "linear-gradient(135deg,#1a001a,#2e0033)" },
};

// ---------------------------------------------------------------------------
// Styles (2026.12.11): a style is the whole look of an alert, in Easy Alert Card and as a banner, plus how its
// banner behaves. look: a classic theme (THEME_META) or an animated design (_EAD_META); a style may add colours,
// icon and sizes (as custom themes did), its design for banners, animate / flow, and the banner settings (place,
// size, timing, acknowledge, tap). Presets are the classic themes and the designs themselves, by their id.
// ---------------------------------------------------------------------------
// (2026.12.11.29 – .30) classic looks drew a matching design as their banner; since .30 a classic look keeps its
// classic banner unless its style picks a design. Kept (empty) for older references.
const THEME_DESIGN = {};
const _THEME_DESIGN_OLD = { flood: "water-leak-flood", leak: "water-leak", water: "water-leak", door: "open-door", lock: "lock",
  motion: "motion", intruder: "motion", alarm: "alarm", temperature: "temperature-c", smoke: "alarm-round",
  music: "speaker", update: "router", light: "lamp", power: "smart-plug", radar: "motion-sensor-sweep", wind: "fan-breeze" };
// A design's card look: the classic theme of its priority, with the design's icon and colour
const _DESIGN_BASE = { critical: "emergency", warning: "warning", info: "info", low: "minimal", ok: "success" };
const _STYLE_BANNER_KEYS = ["message", "title", "icon", "badge", "image", "duration", "position", "margin",
  "width", "scale", "dismissible", "tap", "animate", "flow", "acknowledge", "timebar", "timebar_glow"];
const _rgbHex = (c) => { const p = String(c || "").split(",").map(Number); return p.length === 3 && p.every(Number.isFinite) ? "#" + p.map((x) => x.toString(16).padStart(2, "0")).join("") : ""; };
/** A preset style (a classic theme or a design, by id), or null. */
/** The design a look names: a design's id, or "d:<id>" for one that shares its id with a classic look (alarm,
 *  motion). A classic look's own id is the classic look. */
function _lookDesign(look) {
  const l = String(look || "");
  if (l.startsWith("d:")) return _EAD_META[l.slice(2)] ? l.slice(2) : "";
  return _EAD_META[l] && !THEME_META[l] ? l : "";
}
function _stylePreset(id) { return THEME_META[id] || _lookDesign(id) ? { look: id, preset: true } : null; }
/** The classic theme a style's card look is drawn with. */
function _styleBase(s) {
  const look = s?.look || "info";
  const d = _lookDesign(look);
  return d ? (_DESIGN_BASE[_EAD_META[d].p] || "info") : THEME_META[look] ? look : "info";
}
/** The design a style's banner is drawn with (none: the classic gradient). */
function _styleDesign(s) {
  if (!s) return "";
  if (s.design) return s.design;
  return _lookDesign(s.look);
}
/** A style as a custom theme (for the card): { base, name, …its look }. */
function _styleTheme(s) {
  const did = _lookDesign(s?.look), d = _EAD_META[did];
  // a modern look: the card draws the design too (__design; the classic base is its fallback until it loads)
  const out = { base: _styleBase(s), ...(d ? { icon: d.i, color: _rgbHex(d.c), __design: did, ...(s.animate ? { __animate: s.animate } : {}), ...(s.flow ? { __flow: s.flow } : {}) } : {}) };
  for (const k of [..._ATC_THEME_ALERT_KEYS, ..._ATC_THEME_LAYOUT_KEYS]) // (defined below; read when called)
    if (s?.[k] !== undefined) out[k] = s[k];
  if (s?.name) out.name = s.name;
  return out;
}
/** A style as a library banner: { design, theme, …its banner settings }. */
function _styleBanner(s) {
  const out = { theme: _styleBase(s) };
  const d = _styleDesign(s);
  if (d) out.design = d;
  for (const k of _STYLE_BANNER_KEYS) if (s?.[k] !== undefined && s[k] !== "") out[k] = s[k];
  return out; // a style is only a look: the priority is the alert's (or the action's)
}

// Priority (separate from the theme, which sets only the look): critical, warning, info or low. It decides the
// badge, the sound, the spoken prefix, the overlay max-age and which popup gives way. No priority = the theme's
// category, as before. A number (1–4) is AlertTicker's old setting: the editor turns it into the list order.
const _PRIO_CAT = { critical: "critical", warning: "warning", info: "info", low: "low" };
const _PRIO_RANK = { critical: 4, warning: 3, info: 2, timer: 2, style: 2, ok: 1, low: 1 };
function _atcPrioWord(p) { return typeof p === "string" ? _PRIO_CAT[p.trim().toLowerCase()] || null : null; }
/** The category an alert behaves as: its priority, else its theme's category. */
function _atcCat(alert, fallback = "info") {
  return _atcPrioWord(alert?.priority) || (THEME_META[alert?.theme] || {}).category || fallback;
}
/** An alert's sound (sound: true; sound_url, else a tone by its priority). */
function _atcPlaySound(alert) {
  if (!alert.sound) return;

  // Custom URL per-alert
  const url = alert.sound_url;
  if (url) {
    try { new Audio(url).play(); } catch (_) {}
    return;
  }

  // Generated tones via Web Audio API — no external files needed
  try {
    const AudioCtx = window.AudioContext || /** @type {any} */(window).webkitAudioContext;
    const ctx = new AudioCtx();
    // iOS/Safari suspends AudioContext until a user gesture; resume() unlocks it
    // when the context was previously warmed by a prior interaction.
    if (ctx.state === "suspended") ctx.resume();
    const cat = _atcCat(alert);
    const now = ctx.currentTime;

    const tone = (freq, start, dur, vol = 0.3) => {
      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.type = "sine";
      osc.frequency.value = freq;
      gain.gain.setValueAtTime(vol, start);
      gain.gain.exponentialRampToValueAtTime(0.001, start + dur);
      osc.start(start);
      osc.stop(start + dur);
    };

    switch (cat) {
      case "critical":
        // Two sharp high beeps
        tone(960, now,        0.15, 0.45);
        tone(960, now + 0.22, 0.15, 0.45);
        break;
      case "warning":
        // Single medium beep
        tone(700, now, 0.35, 0.30);
        break;
      case "ok":
        // Two rising tones — positive chime
        tone(440, now,        0.15, 0.20);
        tone(660, now + 0.18, 0.28, 0.20);
        break;
      default: // info, timer, style
        // Single soft beep
        tone(520, now, 0.30, 0.20);
        break;
    }
  } catch (_) {}
}

/** Old numeric priority (AlertTicker), or null. */
function _atcNumPrio(p) { return typeof p === "number" || (typeof p === "string" && /^\d+$/.test(p.trim())) ? Number(p) : null; }

// ---------------------------------------------------------------------------
// TTS fallback message prefixes by language and theme category
// ---------------------------------------------------------------------------
const TTS_PREFIXES = {
  it: {
    critical: (name) => `Allarme critico: ${name}`,
    warning:  (name) => `Attenzione: ${name}`,
    info:     (name) => `Notifica: ${name}`,
    ok:       (name) => `${name}: tornato alla normalità`,
    timer:    (name) => `Timer: ${name}`,
    _default: (name) => `Avviso: ${name}`,
  },
  en: {
    critical: (name) => `Critical alert: ${name}`,
    warning:  (name) => `Warning: ${name}`,
    info:     (name) => `Notification: ${name}`,
    ok:       (name) => `${name}: back to normal`,
    timer:    (name) => `Timer: ${name}`,
    _default: (name) => `Alert: ${name}`,
  },
  fr: {
    critical: (name) => `Alerte critique: ${name}`,
    warning:  (name) => `Attention: ${name}`,
    info:     (name) => `Notification: ${name}`,
    ok:       (name) => `${name}: retour à la normale`,
    timer:    (name) => `Minuterie: ${name}`,
    _default: (name) => `Alerte: ${name}`,
  },
  de: {
    critical: (name) => `Kritischer Alarm: ${name}`,
    warning:  (name) => `Achtung: ${name}`,
    info:     (name) => `Hinweis: ${name}`,
    ok:       (name) => `${name}: wieder normal`,
    timer:    (name) => `Timer: ${name}`,
    _default: (name) => `Warnung: ${name}`,
  },
  nl: {
    critical: (name) => `Kritieke melding: ${name}`,
    warning:  (name) => `Let op: ${name}`,
    info:     (name) => `Melding: ${name}`,
    ok:       (name) => `${name}: weer normaal`,
    timer:    (name) => `Timer: ${name}`,
    _default: (name) => `Waarschuwing: ${name}`,
  },
  vi: {
    critical: (name) => `Cảnh báo nghiêm trọng: ${name}`,
    warning:  (name) => `Chú ý: ${name}`,
    info:     (name) => `Thông báo: ${name}`,
    ok:       (name) => `${name}: đã trở lại bình thường`,
    timer:    (name) => `Hẹn giờ: ${name}`,
    _default: (name) => `Cảnh báo: ${name}`,
  },
  ru: {
    critical: (name) => `Критическая тревога: ${name}`,
    warning:  (name) => `Внимание: ${name}`,
    info:     (name) => `Уведомление: ${name}`,
    ok:       (name) => `${name}: вернулось в норму`,
    timer:    (name) => `Таймер: ${name}`,
    _default: (name) => `Оповещение: ${name}`,
  },
  no: {
    critical: (name) => `Kritisk alarm: ${name}`,
    warning:  (name) => `Advarsel: ${name}`,
    info:     (name) => `Varsling: ${name}`,
    ok:       (name) => `${name}: tilbake til normalt`,
    timer:    (name) => `Timer: ${name}`,
    _default: (name) => `Advarsel: ${name}`,
  },
  cs: {
    critical: (name) => `Kritické varování: ${name}`,
    warning:  (name) => `Pozor: ${name}`,
    info:     (name) => `Oznámení: ${name}`,
    ok:       (name) => `${name}: zpět na normální stav`,
    timer:    (name) => `Časovač: ${name}`,
    _default: (name) => `Varování: ${name}`,
  },
  pt: {
    critical: (name) => `Alerta crítico: ${name}`,
    warning:  (name) => `Aviso: ${name}`,
    info:     (name) => `Notificação: ${name}`,
    ok:       (name) => `${name}: voltou ao normal`,
    timer:    (name) => `Temporizador: ${name}`,
    _default: (name) => `Alerta: ${name}`,
  },
  es: {
    critical: (name) => `Alerta crítica: ${name}`,
    warning:  (name) => `Atención: ${name}`,
    info:     (name) => `Notificación: ${name}`,
    ok:       (name) => `${name}: vuelto a la normalidad`,
    timer:    (name) => `Temporizador: ${name}`,
    _default: (name) => `Alerta: ${name}`,
  },
  tr: {
    critical: (name) => `Kritik uyarı: ${name}`,
    warning:  (name) => `Dikkat: ${name}`,
    info:     (name) => `Bildirim: ${name}`,
    ok:       (name) => `${name}: normale döndü`,
    timer:    (name) => `Zamanlayıcı: ${name}`,
    _default: (name) => `Uyarı: ${name}`,
  },
};

// ---------------------------------------------------------------------------
// Translations (IT / EN / FR / DE / NL / VI / RU)
// ---------------------------------------------------------------------------
const T = {
  it: {
    alerts: "Avvisi",
    critical: "Critico",
    warning_label: "Attenzione",
    info_label: "Informazione",
    success_label: "Risolto",
    no_alerts: "Nessun avviso attivo",
    all_clear: "Tutto ok",
    priority_short: "P",
    alert_system: "SISTEMA AVVISI",
    cmd_prefix: "root@ha:~$",
    cmd_read: "alert --leggi",
    snooze: "Sospendi",
    snoozed: "Sospeso",
    snooze_1h: "1 ora",
    snooze_4h: "4 ore",
    snooze_8h: "8 ore",
    snooze_24h: "24 ore",
    snooze_1w: "1 settimana",
    snooze_1m: "1 mese",
    snooze_reset: "Riattiva tutti",
    dismiss: "Rimuovi",
    alerts_snoozed: "avvisi sospesi",
    alerts_dismissed: "avvisi ignorati",
    dismiss_reset: "Ripristina tutti",
    history: "Cronologia",
    history_clear: "Svuota",
    history_empty: "Nessun evento registrato",
    timer_active: "In corso",
    timer_done: "Scaduto",
    test_mode_active: "MODALITÀ TEST ATTIVA — disattivala prima di salvare",
    "weather.sunny": "Soleggiato", "weather.clear-night": "Sereno di notte", "weather.partlycloudy": "Parzialmente nuvoloso",
    "weather.cloudy": "Nuvoloso", "weather.fog": "Nebbia", "weather.windy": "Ventoso", "weather.windy-variant": "Molto ventoso",
    "weather.rainy": "Pioggia", "weather.snowy-rainy": "Pioggia mista a neve", "weather.pouring": "Pioggia intensa",
    "weather.snowy": "Neve", "weather.hail": "Grandine", "weather.lightning": "Temporale", "weather.lightning-rainy": "Temporale con pioggia",
    "weather.exceptional": "Eccezionale",
    clear_weather_entity_label: "Seleziona entità meteo",
    today: "Oggi",
  },
  en: {
    alerts: "Alerts",
    critical: "Critical",
    warning_label: "Warning",
    info_label: "Information",
    success_label: "Resolved",
    low_label: "Low",
    no_alerts: "No active alerts",
    all_clear: "All clear",
    priority_short: "P",
    alert_system: "ALERT SYSTEM",
    cmd_prefix: "root@ha:~$",
    cmd_read: "alert --read",
    snooze: "Snooze",
    snoozed: "Snoozed",
    snooze_1h: "1 hour",
    snooze_4h: "4 hours",
    snooze_8h: "8 hours",
    snooze_24h: "24 hours",
    snooze_1w: "1 week",
    snooze_1m: "1 month",
    snooze_reset: "Resume all",
    dismiss: "Dismiss",
    alerts_snoozed: "alerts snoozed",
    alerts_dismissed: "alerts dismissed",
    dismiss_reset: "Restore all",
    history: "History",
    history_clear: "Clear",
    history_empty: "No events recorded yet",
    timer_active: "Running",
    timer_done: "Expired",
    test_mode_active: "TEST MODE — only while editing; the live card ignores it",
    "weather.sunny": "Sunny", "weather.clear-night": "Clear Night", "weather.partlycloudy": "Partly Cloudy",
    "weather.cloudy": "Cloudy", "weather.fog": "Foggy", "weather.windy": "Windy", "weather.windy-variant": "Very Windy",
    "weather.rainy": "Rainy", "weather.snowy-rainy": "Sleet", "weather.pouring": "Pouring",
    "weather.snowy": "Snowy", "weather.hail": "Hail", "weather.lightning": "Lightning", "weather.lightning-rainy": "Thunderstorm",
    "weather.exceptional": "Exceptional",
    clear_weather_entity_label: "Select weather entity",
    today: "Today",
  },
  fr: {
    alerts: "Alertes",
    critical: "Critique",
    warning_label: "Attention",
    info_label: "Information",
    success_label: "Résolu",
    no_alerts: "Aucune alerte active",
    all_clear: "Tout va bien",
    priority_short: "P",
    alert_system: "SYSTÈME D'ALERTE",
    cmd_prefix: "root@ha:~$",
    cmd_read: "alerte --lire",
    snooze: "Suspendre",
    snoozed: "Suspendue",
    snooze_1h: "1 heure",
    snooze_4h: "4 heures",
    snooze_8h: "8 heures",
    snooze_24h: "24 heures",
    snooze_1w: "1 semaine",
    snooze_1m: "1 mois",
    snooze_reset: "Réactiver tout",
    dismiss: "Effacer",
    alerts_snoozed: "alertes suspendues",
    alerts_dismissed: "alertes ignorées",
    dismiss_reset: "Restaurer tout",
    history: "Historique",
    history_clear: "Effacer",
    history_empty: "Aucun événement enregistré",
    timer_active: "En cours",
    timer_done: "Expiré",
    test_mode_active: "MODE TEST ACTIF — désactivez-le avant de sauvegarder",
    "weather.sunny": "Ensoleillé", "weather.clear-night": "Ciel dégagé (nuit)", "weather.partlycloudy": "Partiellement nuageux",
    "weather.cloudy": "Nuageux", "weather.fog": "Brouillard", "weather.windy": "Venteux", "weather.windy-variant": "Très venteux",
    "weather.rainy": "Pluvieux", "weather.snowy-rainy": "Neige fondue", "weather.pouring": "Averse intense",
    "weather.snowy": "Neigeux", "weather.hail": "Grêle", "weather.lightning": "Orage", "weather.lightning-rainy": "Orage pluvieux",
    "weather.exceptional": "Exceptionnel",
    clear_weather_entity_label: "Sélectionner une entité météo",
    today: "Aujourd'hui",
  },
  de: {
    alerts: "Warnungen",
    critical: "Kritisch",
    warning_label: "Warnung",
    info_label: "Information",
    success_label: "Gelöst",
    no_alerts: "Keine aktiven Warnungen",
    all_clear: "Alles in Ordnung",
    priority_short: "P",
    alert_system: "WARNSYSTEM",
    cmd_prefix: "root@ha:~$",
    cmd_read: "alarm --lesen",
    snooze: "Pausieren",
    snoozed: "Pausiert",
    snooze_1h: "1 Stunde",
    snooze_4h: "4 Stunden",
    snooze_8h: "8 Stunden",
    snooze_24h: "24 Stunden",
    snooze_1w: "1 Woche",
    snooze_1m: "1 Monat",
    snooze_reset: "Alle fortsetzen",
    dismiss: "Verwerfen",
    alerts_snoozed: "Warnungen pausiert",
    alerts_dismissed: "Warnungen ignoriert",
    dismiss_reset: "Alle wiederherstellen",
    history: "Verlauf",
    history_clear: "Leeren",
    history_empty: "Noch keine Ereignisse aufgezeichnet",
    timer_active: "Läuft",
    timer_done: "Abgelaufen",
    test_mode_active: "TESTMODUS AKTIV — vor dem Speichern deaktivieren",
    "weather.sunny": "Sonnig", "weather.clear-night": "Klare Nacht", "weather.partlycloudy": "Teils bewölkt",
    "weather.cloudy": "Bewölkt", "weather.fog": "Neblig", "weather.windy": "Windig", "weather.windy-variant": "Sehr windig",
    "weather.rainy": "Regnerisch", "weather.snowy-rainy": "Schneeregen", "weather.pouring": "Starkregen",
    "weather.snowy": "Schnee", "weather.hail": "Hagel", "weather.lightning": "Gewitter", "weather.lightning-rainy": "Gewitterregen",
    "weather.exceptional": "Außergewöhnlich",
    clear_weather_entity_label: "Wetterentität auswählen",
    today: "Heute",
  },
  nl: {
    alerts: "Meldingen",
    critical: "Kritiek",
    warning_label: "Waarschuwing",
    info_label: "Informatie",
    success_label: "Opgelost",
    no_alerts: "Geen actieve meldingen",
    all_clear: "Alles in orde",
    priority_short: "P",
    alert_system: "MELDINGSSYSTEEM",
    cmd_prefix: "root@ha:~$",
    cmd_read: "melding --lees",
    snooze: "Sluimer",
    snoozed: "Gesluimerd",
    snooze_1h: "1 uur",
    snooze_4h: "4 uur",
    snooze_8h: "8 uur",
    snooze_24h: "24 uur",
    snooze_1w: "1 week",
    snooze_1m: "1 maand",
    snooze_reset: "Alles hervatten",
    dismiss: "Verwijderen",
    alerts_snoozed: "meldingen gesluimerd",
    alerts_dismissed: "meldingen genegeerd",
    dismiss_reset: "Alles herstellen",
    history: "Geschiedenis",
    history_clear: "Wissen",
    history_empty: "Nog geen gebeurtenissen opgeslagen",
    timer_active: "Actief",
    timer_done: "Verlopen",
    test_mode_active: "TESTMODUS ACTIEF — schakel uit voor het opslaan",
    "weather.sunny": "Zonnig", "weather.clear-night": "Heldere nacht", "weather.partlycloudy": "Gedeeltelijk bewolkt",
    "weather.cloudy": "Bewolkt", "weather.fog": "Mistig", "weather.windy": "Winderig", "weather.windy-variant": "Zeer winderig",
    "weather.rainy": "Regenachtig", "weather.snowy-rainy": "Natte sneeuw", "weather.pouring": "Zware regen",
    "weather.snowy": "Sneeuw", "weather.hail": "Hagel", "weather.lightning": "Onweer", "weather.lightning-rainy": "Onweer met regen",
    "weather.exceptional": "Uitzonderlijk",
    clear_weather_entity_label: "Weerentiteit selecteren",
    today: "Vandaag",
  },
  vi: {
    alerts: "Báo động",
    critical: "Nghiêm trọng",
    warning_label: "Cảnh báo",
    info_label: "Thông tin",
    success_label: "Mọi thứ ổn",
    no_alerts: "Không có báo động nào",
    all_clear: "Không có vấn đề",
    priority_short: "P",
    alert_system: "HỆ THỐNG BÁO ĐỘNG",
    cmd_prefix: "root@ha:~$",
    cmd_read: "báo động --đọc",
    snooze: "Tạm hoãn",
    snoozed: "Đã tạm hoãn",
    snooze_1h: "1 giờ",
    snooze_4h: "4 giờ",
    snooze_8h: "8 giờ",
    snooze_24h: "24 giờ",
    snooze_1w: "1 tuần",
    snooze_1m: "1 tháng",
    snooze_reset: "Bỏ tạm hoãn tất cả",
    dismiss: "Xóa bỏ",
    alerts_snoozed: "báo động đã tạm hoãn",
    alerts_dismissed: "cảnh báo đã bỏ qua",
    dismiss_reset: "Khôi phục tất cả",
    history: "Lịch sử",
    history_clear: "Xóa",
    history_empty: "Chưa có sự kiện nào",
    timer_active: "Đang chạy",
    timer_done: "Hết hạn",
    test_mode_active: "CHẾ ĐỘ THỬ ĐANG BẬT — tắt trước khi lưu",
    "weather.sunny": "Nắng", "weather.clear-night": "Đêm quang đãng", "weather.partlycloudy": "Có mây rải rác",
    "weather.cloudy": "Nhiều mây", "weather.fog": "Sương mù", "weather.windy": "Có gió", "weather.windy-variant": "Gió mạnh",
    "weather.rainy": "Mưa", "weather.snowy-rainy": "Mưa tuyết", "weather.pouring": "Mưa to",
    "weather.snowy": "Tuyết", "weather.hail": "Mưa đá", "weather.lightning": "Sét", "weather.lightning-rainy": "Dông",
    "weather.exceptional": "Đặc biệt",
    clear_weather_entity_label: "Chọn thực thể thời tiết",
    today: "Hôm nay",
  },
  ru: {
    alerts: "Оповещения",
    critical: "Критично",
    warning_label: "Внимание",
    info_label: "Информация",
    success_label: "Норма",
    no_alerts: "Нет активных оповещений",
    all_clear: "Всё в порядке",
    priority_short: "П",
    alert_system: "СИСТЕМА ОПОВЕЩЕНИЙ",
    cmd_prefix: "root@ha:~$",
    cmd_read: "alert --читать",
    snooze: "Отложить",
    snoozed: "Отложено",
    snooze_1h: "1 час",
    snooze_4h: "4 часа",
    snooze_8h: "8 часов",
    snooze_24h: "24 часа",
    snooze_1w: "1 неделя",
    snooze_1m: "1 месяц",
    snooze_reset: "Восстановить все",
    dismiss: "Сбросить",
    alerts_snoozed: "оповещений отложено",
    alerts_dismissed: "оповещений отклонено",
    dismiss_reset: "Восстановить все",
    history: "История",
    history_clear: "Очистить",
    history_empty: "Событий пока нет",
    timer_active: "Идёт",
    timer_done: "Истёк",
    test_mode_active: "РЕЖИМ ТЕСТИРОВАНИЯ — отключите перед сохранением",
    "weather.sunny": "Солнечно", "weather.clear-night": "Ясная ночь", "weather.partlycloudy": "Переменная облачность",
    "weather.cloudy": "Облачно", "weather.fog": "Туман", "weather.windy": "Ветрено", "weather.windy-variant": "Очень ветрено",
    "weather.rainy": "Дождь", "weather.snowy-rainy": "Мокрый снег", "weather.pouring": "Ливень",
    "weather.snowy": "Снег", "weather.hail": "Град", "weather.lightning": "Гроза", "weather.lightning-rainy": "Гроза с дождём",
    "weather.exceptional": "Чрезвычайно",
    clear_weather_entity_label: "Выбрать объект погоды",
    today: "Сегодня",
  },
  da: {
    alerts: "Alarmer",
    critical: "Kritisk",
    warning_label: "Advarsel",
    info_label: "Information",
    success_label: "Løst",
    no_alerts: "Ingen aktive alarmer",
    all_clear: "Alt er i orden",
    priority_short: "P",
    alert_system: "ALARM SYSTEM",
    cmd_prefix: "root@ha:~$",
    cmd_read: "alarm --læs",
    snooze: "Udskyd",
    snoozed: "Udsat",
    snooze_1h: "1 time",
    snooze_4h: "4 timer",
    snooze_8h: "8 timer",
    snooze_24h: "24 timer",
    snooze_1w: "1 uge",
    snooze_1m: "1 måned",
    snooze_reset: "Genoptag alle",
    dismiss: "Afvis",
    alerts_snoozed: "alarmer udsat",
    alerts_dismissed: "alarmer afvist",
    dismiss_reset: "Gendan alle",
    history: "Historik",
    history_clear: "Ryd",
    history_empty: "Ingen hændelser registreret endnu",
    timer_active: "Kører",
    timer_done: "Udløbet",
    test_mode_active: "TESTTILSTAND AKTIV — deaktiver før gemning",
    "weather.sunny": "Solrig", "weather.clear-night": "Klar nat", "weather.partlycloudy": "Delvist skyet",
    "weather.cloudy": "Skyet", "weather.fog": "Tåge", "weather.windy": "Blæsende", "weather.windy-variant": "Meget blæsende",
    "weather.rainy": "Regnfuld", "weather.snowy-rainy": "Slud", "weather.pouring": "Øsende regn",
    "weather.snowy": "Snefald", "weather.hail": "Hagl", "weather.lightning": "Torden", "weather.lightning-rainy": "Tordenvejr",
    "weather.exceptional": "Usædvanligt",
    clear_weather_entity_label: "Vælg vejrentitet",
    today: "I dag",
  },
  cs: {
    alerts: "Varování",
    critical: "Kritické",
    warning_label: "Upozornění",
    info_label: "Informace",
    success_label: "Vše vyřešeno",
    no_alerts: "Žádné aktivní varování",
    all_clear: "Vše OK",
    priority_short: "P",
    alert_system: "SYSTÉM UPOZORNĚNÍ",
    cmd_prefix: "root@ha:~$",
    cmd_read: "alert --read",
    snooze: "Odložit",
    snoozed: "Odloženo",
    snooze_1h: "1 hodina",
    snooze_4h: "4 hodiny",
    snooze_8h: "8 hodin",
    snooze_24h: "24 hodin",
    snooze_1w: "1 týden",
    snooze_1m: "1 měsíc",
    snooze_reset: "Obnovit vše",
    dismiss: "Zamítnout",
    alerts_snoozed: "varování odložena",
    alerts_dismissed: "varování zamítnuta",
    dismiss_reset: "Obnovit vše",
    history: "Historie",
    history_clear: "Nic",
    history_empty: "Zatím žádné události",
    timer_active: "Běží",
    timer_done: "Skončeno",
    test_mode_active: "TESTOVACÍ MÓD AKTIVNÍ — vypni před uložením",
    "weather.sunny": "Slunečno", "weather.clear-night": "Jasná noc", "weather.partlycloudy": "Částečně zataženo",
    "weather.cloudy": "Zataženo", "weather.fog": "Mlhavo", "weather.windy": "Větrno", "weather.windy-variant": "Velmi větrno",
    "weather.rainy": "Déšť", "weather.snowy-rainy": "Déšť se sněhem", "weather.pouring": "Déšť",
    "weather.snowy": "Sněží", "weather.hail": "Kroupy", "weather.lightning": "Bouřka", "weather.lightning-rainy": "Bouřka",
    "weather.exceptional": "Mimořádné",
    clear_weather_entity_label: "Vyberte entitu s počasím",
    today: "Dnes",
  },
  pt: {
    alerts: "Alertas",
    critical: "Crítico",
    warning_label: "Aviso",
    info_label: "Informação",
    success_label: "Resolvido",
    no_alerts: "Nenhum alerta ativo",
    all_clear: "Tudo limpo",
    priority_short: "P",
    alert_system: "SISTEMA DE ALERTAS",
    cmd_prefix: "root@ha:~$",
    cmd_read: "alert --read",
    snooze: "Silenciar",
    snoozed: "Silenciado",
    snooze_1h: "1 hora",
    snooze_4h: "4 horas",
    snooze_8h: "8 horas",
    snooze_24h: "24 horas",
    snooze_1w: "1 semana",
    snooze_1m: "1 mês",
    snooze_reset: "Retomar todos",
    dismiss: "Descartar",
    alerts_snoozed: "alertas silenciados",
    alerts_dismissed: "alertas dispensados",
    dismiss_reset: "Restaurar todos",
    history: "Histórico",
    history_clear: "Limpar",
    history_empty: "Nenhum evento registrado ainda",
    timer_active: "Em execução",
    timer_done: "Expirado",
    test_mode_active: "MODO TESTE ATIVO — desative antes de salvar",
    "weather.sunny": "Ensolarado", "weather.clear-night": "Noite clara", "weather.partlycloudy": "Parcialmente nublado",
    "weather.cloudy": "Nublado", "weather.fog": "Nebuloso", "weather.windy": "Ventoso", "weather.windy-variant": "Muito ventoso",
    "weather.rainy": "Chuvoso", "weather.snowy-rainy": "Aguaneve", "weather.pouring": "Chuva forte",
    "weather.snowy": "Neve", "weather.hail": "Granizo", "weather.lightning": "Relâmpagos", "weather.lightning-rainy": "Trovoada",
    "weather.exceptional": "Excepcional",
    clear_weather_entity_label: "Selecione a entidade de clima",
    today: "Hoje",
  },
  es: {
    alerts: "Alertas",
    critical: "Crítico",
    warning_label: "Atención",
    info_label: "Información",
    success_label: "Resuelto",
    no_alerts: "Sin alertas activas",
    all_clear: "Todo bien",
    priority_short: "P",
    alert_system: "SISTEMA DE ALERTAS",
    cmd_prefix: "root@ha:~$",
    cmd_read: "alerta --leer",
    snooze: "Posponer",
    snoozed: "Pospuesto",
    snooze_1h: "1 hora",
    snooze_4h: "4 horas",
    snooze_8h: "8 horas",
    snooze_24h: "24 horas",
    snooze_1w: "1 semana",
    snooze_1m: "1 mes",
    snooze_reset: "Reanudar todo",
    dismiss: "Descartar",
    alerts_snoozed: "alertas pospuestas",
    alerts_dismissed: "alertas descartadas",
    dismiss_reset: "Restaurar todo",
    history: "Historial",
    history_clear: "Borrar",
    history_empty: "No hay eventos registrados aún",
    timer_active: "En curso",
    timer_done: "Expirado",
    test_mode_active: "MODO PRUEBA ACTIVO — desactívalo antes de guardar",
    "weather.sunny": "Soleado", "weather.clear-night": "Noche despejada", "weather.partlycloudy": "Parcialmente nublado",
    "weather.cloudy": "Nublado", "weather.fog": "Niebla", "weather.windy": "Ventoso", "weather.windy-variant": "Muy ventoso",
    "weather.rainy": "Lluvioso", "weather.snowy-rainy": "Aguanieve", "weather.pouring": "Lluvia intensa",
    "weather.snowy": "Nevado", "weather.hail": "Granizo", "weather.lightning": "Tormenta", "weather.lightning-rainy": "Tormenta con lluvia",
    "weather.exceptional": "Excepcional",
    clear_weather_entity_label: "Seleccionar entidad del tiempo",
    today: "Hoy",
  },
  tr: {
    alerts: "Uyarılar",
    critical: "Kritik",
    warning_label: "Uyarı",
    info_label: "Bilgi",
    success_label: "Çözüldü",
    no_alerts: "Aktif uyarı yok",
    all_clear: "Her şey yolunda",
    priority_short: "Ö",
    alert_system: "UYARI SİSTEMİ",
    cmd_prefix: "root@ha:~$",
    cmd_read: "uyari --oku",
    snooze: "Ertele",
    snoozed: "Ertelendi",
    snooze_1h: "1 saat",
    snooze_4h: "4 saat",
    snooze_8h: "8 saat",
    snooze_24h: "24 saat",
    snooze_1w: "1 hafta",
    snooze_1m: "1 ay",
    snooze_reset: "Tümünü sürdür",
    dismiss: "Kapat",
    alerts_snoozed: "uyarı ertelendi",
    alerts_dismissed: "uyarı reddedildi",
    dismiss_reset: "Tümünü geri yükle",
    history: "Geçmiş",
    history_clear: "Temizle",
    history_empty: "Henüz kaydedilmiş olay yok",
    timer_active: "Çalışıyor",
    timer_done: "Süresi doldu",
    test_mode_active: "TEST MODU AKTİF — kaydetmeden önce devre dışı bırakın",
    "weather.sunny": "Güneşli", "weather.clear-night": "Açık gece", "weather.partlycloudy": "Parçalı bulutlu",
    "weather.cloudy": "Bulutlu", "weather.fog": "Sisli", "weather.windy": "Rüzgarlı", "weather.windy-variant": "Çok rüzgarlı",
    "weather.rainy": "Yağmurlu", "weather.snowy-rainy": "Karla karışık yağmur", "weather.pouring": "Sağanak yağmur",
    "weather.snowy": "Karlı", "weather.hail": "Dolu", "weather.lightning": "Yıldırımlı", "weather.lightning-rainy": "Gök gürültülü fırtına",
    "weather.exceptional": "İstisnai",
    clear_weather_entity_label: "Hava durumu varlığını seç",
    today: "Bugün",
  },
};

// ---------------------------------------------------------------------------
// Shared overlay helpers — used by both the card class and the watcher IIFE.
// ---------------------------------------------------------------------------
function _ovFmtState(hass, es, attribute) {
  if (!es) return "";
  if (attribute) {
    if (hass.formatEntityAttributeValue) {
      try { const v = hass.formatEntityAttributeValue(es, attribute); if (v != null) return String(v); } catch (_) {}
    }
    let v = es.attributes; for (const p of String(attribute).split(".")) v = v?.[p];
    return v != null ? String(v) : es.state;
  }
  if (hass.formatEntityState) {
    try { const v = hass.formatEntityState(es); if (v != null) return String(v); } catch (_) {}
  }
  return es.state;
}


// ---------------------------------------------------------------------------
// User-visibility filter — used by both the overlay IIFE and the card class.
// ---------------------------------------------------------------------------
function _evalVisibleTo(hass, a) {
  return true; // removed 2026.12.11.30: who sees an alert is set on Easy Alerts & Popups' Targets tab
  const vt = a.visible_to;
  if (vt == null || vt === "" || vt === "all") return true;
  const user = hass && hass.user;
  if (!user) return true;
  if (vt === "admin") return user.is_admin === true;
  if (vt === "non_admin") return user.is_admin !== true;
  const names = Array.isArray(vt) ? vt : [vt];
  return names.some(n => typeof n === "string" && n.toLowerCase() === (user.name || "").toLowerCase());
}

// ---------------------------------------------------------------------------
// Time-range filter — returns true if current local time is within [from, to].
// Both values are "HH:MM" strings. Handles midnight crossing (e.g. 22:00–06:00).
// ---------------------------------------------------------------------------
function _evalTimeRange(a) {
  const tr = a.time_range;
  if (!tr || !tr.from || !tr.to) return true;
  const parse = (s) => {
    const [h, m] = String(s).split(":").map(Number);
    return (isNaN(h) || isNaN(m)) ? null : h * 60 + m;
  };
  const from = parse(tr.from);
  const to   = parse(tr.to);
  if (from === null || to === null) return true;
  const now = new Date();
  const cur = now.getHours() * 60 + now.getMinutes();
  return from <= to ? (cur >= from && cur < to) : (cur >= from || cur < to);
}

// ---------------------------------------------------------------------------
// Entity-filter matching — the single place that decides which entities a
// filter alert (entity_filter / device_class / label_filter / area_filter)
// covers. Used by the overlay IIFE and the card class.
// Membership only: the caller applies the alert's state/operator condition.
// ---------------------------------------------------------------------------

/** True when the alert targets a set of entities via filters rather than one `entity`. */
function _atcIsFilterAlert(a) {
  // An `entity` key — even still empty in the editor — makes it a single-entity alert;
  // its rule_set then holds its inline conditions, not a set of entities to cover.
  if (!a || a.entity || (typeof a.entity === "string" && a.rule_set && typeof a.rule_set === "object")) return false;
  return !!(a.entity_filter || a.device_class || a.label_filter || a.area_filter || a.rule_set);
}

// ---------------------------------------------------------------------------
// Rule sets — named, reusable entity filters. Defined once at card level under
// `rule_sets:` and referenced from any alert with `rule_set: <id>`, or written
// inline on one alert as `rule_set: { groups: [...] }`.
//
//   rule_sets:
//     - id: entry_security
//       name: Entry security
//       groups:
//         - mode: include          # include = must match · exclude = drops matches
//           match: all             # all | any — how the group's rules combine
//           rules:
//             - { field: label, op: in, values: [security] }
//             - { field: area,  op: eq, value: entry }
//         - mode: exclude
//           match: any
//           rules:
//             - { field: label, op: in, values: [ignore_alerts] }
//
// An entity is in the set when every include group matches and no exclude group
// does. Groups with no rules are ignored, and a set without any include rule
// matches nothing — never "every entity in Home Assistant".
//
// Fields: entity_id · name · domain · device_class · area · floor · label ·
//   integration · state · attribute (+ `attribute: <dot.path>`) · last_changed_ago (s)
// Ops: eq · ne · in · not_in · contains · not_contains · regex · gt · lt · ge · le · between
// Text comparisons are case-insensitive. area / floor match the id or the name;
// area falls back to the device's area, like area_filter. Multi-valued fields
// (label, list attributes) match when ANY value matches; the negative ops
// (ne / not_in / not_contains) hold when NO value matches.
// ---------------------------------------------------------------------------
const ATC_RULE_FIELDS = ["entity_id", "name", "domain", "device_class", "area", "floor", "label",
  "integration", "state", "attribute", "last_changed_ago", "other_entity", "time", "weekday", "visibility", "sun"];
/** Condition fields of a `watch: notifications` rule set. */
const ATC_NOTIFICATION_FIELDS = ["notification_text", "notification_title", "notification_message",
  "notification_tag", "notification_sent_to"];
const ATC_RULE_OPS = ["eq", "ne", "in", "not_in", "contains", "not_contains", "regex",
  "gt", "lt", "ge", "le", "between", "older", "newer"];
const ATC_WEEKDAYS = ["sun", "mon", "tue", "wed", "thu", "fri", "sat"];

// ── Re-check scheduling ──────────────────────────────────────────────────────
// Time-dependent rules (time, weekday, last_changed_ago, older / newer) change
// result as time passes, not only when an entity changes. While evaluating,
// each such rule notes the next moment its result can flip; the card re-checks
// then. Reset before a pass, read after it.
const _ATC_WAKE = { at: Infinity };
function _atcWakeReset() { _ATC_WAKE.at = Infinity; }
function _atcWakeNote(ms) { if (ms > Date.now() && ms < _ATC_WAKE.at) _ATC_WAKE.at = ms; }
function _atcNextMinute() { const d = new Date(); d.setSeconds(0, 0); return d.getTime() + 60000; }

/** "HH:MM" → minutes since midnight, or null. */
function _atcParseHM(v) {
  const m = /^(\d{1,2}):(\d{2})/.exec(String(v ?? "").trim());
  if (!m) return null;
  const h = +m[1], mi = +m[2];
  return h < 24 && mi < 60 ? h * 60 + mi : null;
}
const _ATC_NEGATED_OP = { ne: "eq", not_in: "in", not_contains: "contains" };
/** Stand-in for a `rule_set:` id that doesn't exist in `rule_sets:` — matches nothing. */
const _ATC_MISSING_RULE_SET = Object.freeze({ groups: [], _missing: true });

/**
 * `rules:` is an alias of `groups:` on a rule set. A flat list of rules
 * (`rules: [{ field, op, … }]`) means one include block that needs all of them.
 */
const _atcNormCache = new WeakMap();
function _atcNormRuleSet(def) {
  if (!def || typeof def !== "object" || Array.isArray(def.groups) || !Array.isArray(def.rules)) return def;
  let n = _atcNormCache.get(def);
  if (!n) {
    const blocks = def.rules.every((r) => r && Array.isArray(r.rules));
    const { rules, ...rest } = def;
    n = { ...rest, groups: blocks ? rules : [{ mode: "include", match: "all", rules }] };
    _atcNormCache.set(def, n);
  }
  return n;
}

/** Resolves an alert's rule_set (id string or inline object) against the card's rule_sets list. */
function _atcLookupRuleSet(ref, ruleSets) {
  if (!ref) return null;
  if (typeof ref === "object") return _atcNormRuleSet(ref);
  const list = Array.isArray(ruleSets) ? ruleSets : [];
  return _atcNormRuleSet(list.find(rs => rs && String(rs.id) === String(ref))) || _ATC_MISSING_RULE_SET;
}

/**
 * Returns the alerts with each `rule_set` id resolved into `_rule_set_def`, so every
 * consumer (card, overlay watcher, persisted overlay registrations) evaluates the same
 * definition without needing the card config. Alerts without rule_set pass through as-is.
 */
function _atcAttachRuleSets(alerts, ruleSets) {
  if (!Array.isArray(alerts)) return alerts;
  return alerts.map(a => (a && a.rule_set && typeof a.rule_set !== "object")
    ? { ...a, _rule_set_def: _atcLookupRuleSet(a.rule_set, ruleSets) }
    : a);
}

/** The values a rule's field yields for one entity — always an array (empty = field absent). */
function _atcRuleFieldValues(hass, eid, es, rule) {
  // Hot path: the common fields first, without registry lookups.
  switch (rule.field) {
    case "state":        return [es.state];
    case "device_class": { const dc = es.attributes?.device_class; return dc != null && dc !== "" ? [dc] : []; }
    case "entity_id":    return [eid];
    case "domain":       return [eid.slice(0, eid.indexOf("."))];
    case "name":         return [es.attributes?.friendly_name || ""];
    case "label":        { const l = hass.entities?.[eid]?.labels; return Array.isArray(l) ? l : []; }
    case "visibility":   return [hass.entities?.[eid]?.hidden ? "hidden" : "shown"]; // hidden in Settings → Entities
  }
  if (rule.field === "other_entity") {
    // Another entity's state or attribute; "{entity}" / "this.entity_id" = the matched entity.
    const oid = (rule.entity === "{entity}" || rule.entity === "this.entity_id") ? eid : rule.entity;
    const other = oid ? hass.states?.[oid] : null;
    if (!other) return null; // missing entity: the rule fails, whatever its operator
    return _atcRuleFieldValues(hass, oid, other, { ...rule, field: rule.attribute ? "attribute" : "state" });
  }
  if (rule.field === "time") {
    const d = new Date();
    return [String(d.getHours() * 60 + d.getMinutes())];
  }
  if (rule.field === "sun") {
    // the sun's position: above_horizon / below_horizon (sun.sun)
    const sun = hass.states?.["sun.sun"];
    return sun ? [sun.state] : null;
  }
  if (rule.field === "weekday") {
    const day = new Date().getDay();
    return [ATC_WEEKDAYS[day], String(day === 0 ? 7 : day)];
  }
  const meta = hass.entities?.[eid];
  const present = (v) => v != null && v !== "";
  const areaOf = () => meta?.area_id || (meta?.device_id ? hass.devices?.[meta.device_id]?.area_id : null) || null;
  switch (rule.field) {
    case "entity_id":    return [eid];
    case "name":         return [es.attributes?.friendly_name || ""];
    case "domain":       return [eid.split(".")[0]];
    case "device_class": return present(es.attributes?.device_class) ? [es.attributes.device_class] : [];
    case "area": {
      // include_device_area: the entity's own area AND its device's (area_filter's
      // matching); otherwise the entity's area, falling back to the device's, by id or name.
      if (rule.include_device_area) {
        const devArea = meta?.device_id ? hass.devices?.[meta.device_id]?.area_id : null;
        return [meta?.area_id, devArea].filter(present);
      }
      const areaId = areaOf();
      return areaId ? [areaId, hass.areas?.[areaId]?.name].filter(present) : [];
    }
    case "floor": {
      const areaId = areaOf();
      const floorId = areaId ? hass.areas?.[areaId]?.floor_id : null;
      return floorId ? [floorId, hass.floors?.[floorId]?.name].filter(present) : [];
    }
    case "integration":  return present(meta?.platform) ? [meta.platform] : [];
    case "state":        return [es.state];
    case "attribute": {
      if (!rule.attribute) return [];
      if (rule.as_text) return [_atcCondValue(es, rule.attribute)]; // one string, "" when missing (alert conditions' form)
      let v = es.attributes;
      for (const p of String(rule.attribute).replace(/\[(\d+)\]/g, ".$1").split(".")) v = v?.[p];
      if (v == null) return [];
      if (Array.isArray(v)) return v.map(x => (x != null && typeof x === "object") ? JSON.stringify(x) : String(x));
      return [typeof v === "object" ? JSON.stringify(v) : String(v)];
    }
    case "last_changed_ago": {
      const t = es.last_changed ? new Date(es.last_changed).getTime() : NaN;
      return isNaN(t) ? [] : [String(Math.max(0, (Date.now() - t) / 1000))];
    }
    case "notification_title":   return [es.attributes?.title ?? ""];
    case "notification_message": return [es.attributes?.message ?? ""];
    case "notification_text":    return [es.attributes?.title ?? "", es.attributes?.message ?? ""];
    case "notification_tag":     return present(es.attributes?.tag) ? [es.attributes.tag] : [];
    case "notification_sent_to": return Array.isArray(es.attributes?.sent_to) ? es.attributes.sent_to.slice() : [];
    default: return [];
  }
}

/**
 * Compiles one rule into (values[], ctx?) → boolean. Unknown fields/ops compile to
 * "never matches". `ctx.resolve(str)` renders {{ }} values (the card passes its
 * template cache); without it the mini template evaluator is used.
 */
function _atcCompileRule(rule) {
  if (!rule || !(ATC_RULE_FIELDS.includes(rule.field) || ATC_NOTIFICATION_FIELDS.includes(rule.field))
      || !ATC_RULE_OPS.includes(rule.op)) return () => false;
  const raw = (Array.isArray(rule.values) && rule.values.length ? rule.values : [rule.value]);
  const isTpl = (v) => typeof v === "string" && (v.includes("{{") || v.includes("{%"));
  if (raw.some(isTpl) || isTpl(rule.value2)) {
    // Template values: resolve on each evaluation, compile once per rendered result.
    const memo = new Map();
    return (values, ctx) => {
      const res = (v) => (isTpl(v) ? (ctx?.resolve ? ctx.resolve(v) : (_atcMiniTemplate(ctx?.hass, v) ?? v)) : v);
      const r = { ...rule, values: Array.isArray(rule.values) ? rule.values.map(res) : undefined, value: res(rule.value), value2: res(rule.value2) };
      if ([...(r.values || []), r.value, r.value2].some(isTpl)) return false; // not renderable yet
      const key = JSON.stringify([r.values, r.value, r.value2]);
      if (!memo.has(key)) { if (memo.size > 20) memo.clear(); memo.set(key, _atcCompileRule(r)); }
      return memo.get(key)(values, ctx);
    };
  }
  const negated = _ATC_NEGATED_OP[rule.op];
  const op = negated || rule.op;
  const isTime = rule.field === "time";
  const conv = (v) => (isTime ? (_atcParseHM(v) ?? NaN) : v);
  const targets = raw.filter(t => t != null && t !== "").map(t => String(conv(t)));
  const cs = rule.case_sensitive === true;
  const norm = (v) => (cs ? v : v.toLowerCase());
  const lower = targets.map(norm);
  const num = (v) => { const n = parseFloat(v); return isNaN(n) ? null : n; };
  let test;
  switch (op) {
    case "eq":
    case "in":
      if (rule.exact) { const set = new Set(targets); test = (v) => set.has(v); break; } // exact text only
      // case-sensitive, no numeric targets: a plain lookup (numbers can't match by value)
      if (cs && targets.every((t) => isNaN(parseFloat(t)))) { const set = new Set(targets); test = (v) => set.has(v); break; }
      test = (v) => {
        const lv = norm(v), nv = num(v);
        return lower.some((t, i) => t === lv || (nv !== null && num(targets[i]) === nv));
      };
      break;
    case "contains":
      test = (v) => { const lv = v.toLowerCase(); return lower.some(t => lv.includes(t.toLowerCase())); };
      break;
    case "regex": {
      const res = targets.map(t => { try { return new RegExp(t, cs ? "" : "i"); } catch (_) { return null; } }).filter(Boolean);
      test = (v) => res.some(re => re.test(v));
      break;
    }
    case "gt": case "lt": case "ge": case "le": {
      const t = num(targets[0]);
      test = (v) => {
        const n = num(v);
        if (n === null || t === null) return false;
        return op === "gt" ? n > t : op === "lt" ? n < t : op === "ge" ? n >= t : n <= t;
      };
      break;
    }
    case "between": {
      const lo = num(conv(rule.value)), hi = num(conv(rule.value2));
      test = isTime
        // time of day: [from, to), crossing midnight when from > to — like time_range
        ? (v) => { const n = num(v); if (n === null || lo === null || hi === null) return false; return lo <= hi ? (n >= lo && n < hi) : (n >= lo || n < hi); }
        : (v) => { const n = num(v); return n !== null && lo !== null && hi !== null && n >= lo && n <= hi; };
      break;
    }
    case "older": case "newer": {
      // value = a timestamp (ISO or epoch); target = seconds. Suppressed right after tab wake (#224).
      const thr = num(targets[0]);
      test = (v) => {
        if (thr === null || _inTimestampGrace()) return false;
        const ms = _parseTimestamp(v);
        if (ms == null) return false;
        _atcWakeNote(ms + thr * 1000);
        const age = (Date.now() - ms) / 1000;
        return op === "older" ? age > thr : age < thr;
      };
      break;
    }
    default: test = () => false;
  }
  if (!targets.length && op !== "between") test = () => false;
  // Time-dependent fields: note when the result can next change.
  let wake = null;
  if (rule.field === "time" || rule.field === "weekday") wake = () => _atcWakeNote(_atcNextMinute());
  else if (rule.field === "last_changed_ago") {
    const thrs = [num(rule.value), num(rule.value2), ...targets.map(num)].filter((x) => x !== null);
    wake = (values) => { const ago = num(values[0]); if (ago !== null) thrs.forEach((t) => _atcWakeNote(Date.now() + (t - ago) * 1000 + 50)); };
  }
  const run = negated ? (values) => !values.some(test) : (values) => values.some(test);
  return wake ? (values) => { wake(values); return run(values); } : run;
}

/** {{ }} renderer used when no card template cache is available (overlay, editor). */
function _atcMiniTemplate(hass, str) {
  try { return hass ? _evalTemplate(hass, str) : null; } catch (_) { return null; }
}

/**
 * Compiles a rule-set definition into (hass, entityId, stateObj) → boolean.
 * Compile once per evaluation pass; the result is cheap to call per entity.
 */
function _atcCompileRuleSet(def) {
  def = _atcNormRuleSet(def);
  if (!def || def._missing) return () => false;
  const forNotifications = _atcIsNotificationSet(def);
  if (!Array.isArray(def.groups) && !forNotifications) return () => false;
  const allGroups = Array.isArray(def.groups) ? def.groups : [];
  const compileGroup = (g) => {
    const rules = (Array.isArray(g?.rules) ? g.rules : []).filter(r => r?.enabled !== false)
      .map(r => ({ rule: r, test: _atcCompileRule(r) }));
    const any = g?.match === "any";
    return (hass, eid, es, ctx) => {
      const c = ctx || (hass._atcCtx || (hass._atcCtx = { hass }));
      for (let i = 0; i < rules.length; i++) {
        const v = _atcRuleFieldValues(hass, eid, es, rules[i].rule);
        const ok = v !== null && rules[i].test(v, c);
        if (any ? ok : !ok) return any;
      }
      return !any;
    };
  };
  // switched-off rules (enabled: false) don't count; a block left without rules is ignored
  const withRules = allGroups.filter(g => Array.isArray(g?.rules) && g.rules.some(r => r?.enabled !== false));
  const includes = withRules.filter(g => g.mode !== "exclude").map(compileGroup);
  const excludes = withRules.filter(g => g.mode === "exclude").map(compileGroup);
  const rulesPass = (hass, eid, es, ctx) =>
    includes.every(g => g(hass, eid, es, ctx)) && !excludes.some(g => g(hass, eid, es, ctx));

  if (!forNotifications) {
    if (!includes.length) return () => false; // never "every entity in Home Assistant"
    return (hass, eid, es, ctx) => !_ATC_NOTIFY.isNotification(eid, es) && rulesPass(hass, eid, es, ctx);
  }
  // Notification set: source and destination first; with neither and no rules,
  // every notification matches.
  const sources = Array.isArray(def.notification_source) && def.notification_source.length
    ? new Set(def.notification_source.map(String)) : null;
  const dests = Array.isArray(def.notification_destination) && def.notification_destination.length
    ? def.notification_destination.map(String) : null;
  // merge_duplicates (default on): the same notification sent separately to several
  // destinations is one alert — its first copy, with every copy's destinations / senders.
  const merge = def.merge_duplicates !== false;
  const oneRun = def.one_per_run === true;
  const pass = (hass, eid, es, ctx, firstOfRun = true) => {
    if (!_ATC_NOTIFY.isNotification(eid, es)) return false;
    const at = es.attributes;
    // One alert per automation run: not when an earlier one of its run matches
    if (oneRun && firstOfRun && (at.run_earlier || []).some((e2) => hass.states?.[e2] && pass(hass, e2, hass.states[e2], ctx, false))) return false;
    if (merge && at.duplicate_of && hass.states?.[at.duplicate_of]) return false;
    const by = merge ? (at.all_sent_by || at.sent_by) : at.sent_by;
    const to = merge ? (at.all_sent_to || at.sent_to) : at.sent_to;
    if (sources && !(by || []).some(s => sources.has(s))) return false;
    if (dests && !_atcDestinationMatches(hass, dests, to || [])) return false;
    return rulesPass(hass, eid, es, ctx);
  };
  return (hass, eid, es, ctx) => pass(hass, eid, es, ctx);
}

/**
 * The rule-set form of an alert's quick-filter fields (entity_filter, device_class,
 * label_filter, area_filter, entity_filter_exclude / device_class_exclude), or null.
 * Matches exactly what those fields always matched:
 *   entity_filter — entity id OR friendly name; text = case-insensitive substring,
 *                   with * = an anchored wildcard pattern
 *   device_class / label_filter — exact; a list matches any of its values
 *   area_filter   — the entity's area or its device's area, by id
 *   exclusions    — entity_filter_exclude, else device_class_exclude
 * The editor saves these as a shared rule set; old YAML keeps working through this.
 */
function _atcLegacyFilterDef(a) {
  const list = (v) => (Array.isArray(v) ? v : (v ? [v] : null));
  const all = [], any = [];
  // device_class may be a list (AlertTicker 1.3.29, #250 upstream): any of them matches
  const classes = list(a.device_class);
  if (classes) all.push({ field: "device_class", op: "in", values: classes.map(String), case_sensitive: true });
  const labels = list(a.label_filter);
  if (labels) all.push({ field: "label", op: "in", values: labels, case_sensitive: true });
  const areas = list(a.area_filter);
  if (areas) all.push({ field: "area", op: "in", values: areas, case_sensitive: true, include_device_area: true });
  if (a.entity_filter) {
    const f = String(a.entity_filter);
    if (f.includes("*")) {
      const re = "^" + f.toLowerCase().replace(/[.+?^${}()|[\]\\]/g, "\\$&").replace(/\*/g, ".*") + "$";
      any.push({ field: "entity_id", op: "regex", value: re }, { field: "name", op: "regex", value: re });
    } else {
      any.push({ field: "entity_id", op: "contains", value: f }, { field: "name", op: "contains", value: f });
    }
  }
  if (!all.length && !any.length) return null;
  const groups = [];
  if (all.length) groups.push({ mode: "include", match: "all", rules: all });
  if (any.length) groups.push({ mode: "include", match: "any", rules: any });
  const exclude = a.entity_filter_exclude || a.device_class_exclude || [];
  if (exclude.length) groups.push({ mode: "exclude", match: "any", rules: [{ field: "entity_id", op: "in", values: exclude.map(String), case_sensitive: true }] });
  // label_filter_exclude (AlertTicker 1.3.29, #249 upstream): skip entities with any of these labels
  const exLabels = list(a.label_filter_exclude);
  if (exLabels) groups.push({ mode: "exclude", match: "any", rules: [{ field: "label", op: "in", values: exLabels.map(String), case_sensitive: true }] });
  return { groups };
}

const _atcCompiledSets = new WeakMap(); // rule-set definition → compiled matcher
function _atcCompiledRuleSet(def) {
  if (!def || typeof def !== "object") return _atcCompileRuleSet(def);
  let c = _atcCompiledSets.get(def);
  if (!c) { c = _atcCompileRuleSet(def); _atcCompiledSets.set(def, c); }
  return c;
}

const _atcLegacyDefs = new WeakMap(); // alert → { key, def } (re-derived if its filter fields change)

/**
 * Returns a predicate (entityId, stateObj) → boolean: the alert's quick-filter fields
 * (as a rule set) AND its rule_set. `applyExclude: false` keeps excluded entities
 * (the editor preview lists them too, marked ✗).
 */
function _atcFilterPredicate(hass, a, { applyExclude = true, ctx } = {}) {
  const key = JSON.stringify([a.entity_filter, a.device_class, a.label_filter, a.area_filter,
    applyExclude ? (a.entity_filter_exclude || a.device_class_exclude) : null, applyExclude ? a.label_filter_exclude : null]);
  let legacy = _atcLegacyDefs.get(a);
  if (!legacy || legacy.key !== key) {
    const def = _atcLegacyFilterDef(applyExclude ? a : { ...a, entity_filter_exclude: undefined, device_class_exclude: undefined, label_filter_exclude: undefined });
    legacy = { key, test: def ? _atcCompileRuleSet(def) : null };
    if (a && typeof a === "object") _atcLegacyDefs.set(a, legacy);
  }
  const def = a.rule_set ? (a._rule_set_def || _atcLookupRuleSet(a.rule_set, null)) : null;
  const ruleSet = def ? _atcCompiledRuleSet(def) : null;
  const wantsNotifications = _atcIsNotificationSet(def);
  return (eid, es) => {
    // Notifications are matched only by notification rule sets (and those match nothing else).
    if (_ATC_NOTIFY.isNotification(eid, es) !== wantsNotifications) return false;
    if (es.attributes?._sample) return false; // test-mode samples are injected per alert, never matched
    if (legacy.test && !legacy.test(hass, eid, es, ctx)) return false;
    if (ruleSet && !ruleSet(hass, eid, es, ctx)) return false;
    return !!(legacy.test || ruleSet);
  };
}

// Results per states object and alert, so the card, the overlay and the editor
// share one scan per Home Assistant update. Not cached when the result depends on
// the clock (time rules) or on templates, which can change without a state change.
const _atcFilterCache = new WeakMap(); // hass.states → WeakMap(alert → { [applyExclude]: result })

const _atcEntriesCache = new WeakMap(); // hass.states → Object.entries(hass.states), built once per update
function _atcStateEntries(states) {
  let e = _atcEntriesCache.get(states);
  if (!e) { e = Object.entries(states); _atcEntriesCache.set(states, e); }
  return e;
}

/** All [entityId, stateObj] pairs covered by the alert's filters, in hass.states order. */
function _atcFilterEntities(hass, a, opts = {}) {
  if (!hass?.states) return [];
  const exKey = opts.applyExclude === false ? "all" : "ex";
  const byAlert = _atcFilterCache.get(hass.states);
  const hit = byAlert?.get(a)?.[exKey];
  if (hit) { if (hit.wake < _ATC_WAKE.at) _ATC_WAKE.at = hit.wake; return hit.result; }
  const prevWake = _ATC_WAKE.at;
  _ATC_WAKE.at = Infinity;
  const matches = _atcFilterPredicate(hass, a, opts);
  const all = _atcStateEntries(hass.states);
  const result = [];
  for (let i = 0; i < all.length; i++) if (matches(all[i][0], all[i][1])) result.push(all[i]);
  const wake = _ATC_WAKE.at;
  _ATC_WAKE.at = Math.min(prevWake, wake);
  const def = a.rule_set ? (a._rule_set_def || a.rule_set) : null;
  const usesTemplates = def && typeof def === "object" && JSON.stringify(def).includes("{{");
  if (wake === Infinity && !usesTemplates && a && typeof a === "object") {
    let m = byAlert;
    if (!m) { m = new WeakMap(); _atcFilterCache.set(hass.states, m); }
    const entry = m.get(a) || {};
    entry[exKey] = { result, wake };
    m.set(a, entry);
  }
  return result;
}

// ---------------------------------------------------------------------------
// Notification rule sets — alerts raised by Home Assistant notifications.
//
// A rule set with `watch: notifications` watches notifications instead of
// entities. It narrows them by who sent them (Notification Source), where they
// went (Notification Destination) and, optionally, conditions on the text:
//
//   rule_sets:
//     - id: bypass_to_pixel
//       name: Bypass to Pixel
//       watch: notifications
//       notification_source: [automation.garage_bypass]       # omitted = any sender
//       notification_destination: [notify.mobile_app_pixel_7] # omitted = anywhere
//       groups:                                               # optional conditions
//         - mode: include
//           match: all
//           rules:
//             - { field: notification_text, op: contains, value: bypass }
//
// Source: automation.* / script.* entity ids. A notification sent from no
//   automation or script (an integration, Developer Tools, the Companion app)
//   matches only "any sender".
// Destination: a notify service or entity id (notify.mobile_app_pixel_7,
//   notify.all_phones, notify.living_room_tv), or the shortcuts `mobile_app`
//   (any mobile device) and `persistent` (the HA notification bell). A phone
//   matches whether it was addressed by its service or its notify entity, and
//   also when it was reached through a notify group that contains it.
// Condition fields: notification_text (title or message), notification_title,
//   notification_message, notification_tag, notification_sent_to.
// With no source, destination or conditions, every notification matches.
// Entity rule sets and entity filters never match notifications, and
// notification rule sets never match entities.
//
// How it works. The card listens to persistent_notification/subscribe (any
// user) and, for admin users only — HA restricts these events to admins — to
// call_service, automation_triggered and script_started. Every service call an
// automation makes carries the automation run's context id, so:
//   - context id → the automations/scripts running in it = the sender(s);
//   - notify calls with the same context, title and message are ONE
//     notification: a notify group's per-member calls and a repeat over several
//     phones merge into one alert whose destination list has every target.
// Each notification is added to the card's own copy of hass.states as an
// internal notification.* entry, so the alert pipeline (overlay, snooze,
// history, TTS/push) needs no special case. Those entries exist only in this
// browser — HA is never written to. notify calls have no "dismissed" event, so
// they expire after `notifications_retention` seconds (card option, default
// 3600); persistent ones clear when dismissed in HA. Like TTS and push, this
// works only while a browser has the dashboard open. Notifications the card
// sends itself (push_notify, TTS via notify) are ignored, so an alert can never
// re-trigger itself.
// ---------------------------------------------------------------------------
/**
 * Home Assistant Companion app command messages — sent through notify, but they
 * control the phone instead of showing anything, so they are never notifications.
 */
const _ATC_COMPANION_COMMANDS = new Set(["clear_notification", "remove_channel", "request_location_update",
  "clear_badge", "update_complications", "TTS"]);
function _atcIsCompanionCommand(message) {
  const m = String(message ?? "").trim();
  return _ATC_COMPANION_COMMANDS.has(m) || /^command_[a-z_]+$/.test(m);
}

const _ATC_NOTIFY = (() => {
  const DEFAULT_RETENTION_S = 3600;
  const MAX_ITEMS = 50;
  const MERGE_WINDOW_MS = 10000;   // same context + text within this window = one notification
  const CTX_TTL_MS = 3600 * 1000;  // how long "context → sender" links are kept
  const SENDERS_KEY = "eac-notify-senders";
  let _conn = null;           // connection the subscriptions belong to
  let _gen = 0;               // bumps on every (re)subscribe; late results from an old one are dropped
  let _unsubs = [];
  let _persistent = {};       // notification_id → { title, message, created_at, ctx }
  let _items = [];            // notify deliveries: [{ id, ctx, parent, title, message, tag, dest: [], at }]
  let _pendingPersistent = []; // persistent_notification.create calls awaiting their "added" message
  let _outgoing = [];         // [{ service, message, at }] — notify calls this card made itself
  const _ctx = new Map();     // context id → { senders: Set<entity_id>, parent, at }
  let _seq = 0;
  let _version = 0;           // bumps on every change; keys the merged-states cache
  let _retentionS = DEFAULT_RETENTION_S;
  const _listeners = new Set();
  const _cache = new WeakMap(); // original hass.states → { version, merged }

  const slug = (v) => String(v ?? "").toLowerCase().replace(/[^a-z0-9_]+/g, "_").replace(/^_+|_+$/g, "") || "x";
  const str = (v) => (v == null ? "" : String(v));

  function _changed() {
    _version++;
    for (const fn of _listeners) { try { fn(); } catch (_) {} }
  }

  function _prune() {
    const now = Date.now();
    const cutoff = now - _retentionS * 1000;
    const before = _items.length;
    _items = _items.filter(n => n.at >= cutoff).slice(-MAX_ITEMS);
    _pendingPersistent = _pendingPersistent.filter(p => now - p.at < MERGE_WINDOW_MS);
    for (const [id, c] of _ctx) if (now - c.at > CTX_TTL_MS) _ctx.delete(id);
    return _items.length !== before;
  }

  // ── context → sender ──────────────────────────────────────────────────────
  function _noteContext(context, entityId) {
    if (!context?.id) return;
    const c = _ctx.get(context.id) || { senders: new Set(), parent: context.parent_id || null, at: Date.now() };
    if (entityId) c.senders.add(entityId);
    _ctx.set(context.id, c);
  }

  /** Senders of a context, following parent links (an automation that called a script, …). */
  function _senders(ctxId, parentId) {
    const out = new Set();
    let id = ctxId, hops = 0;
    const seen = new Set();
    while (id && hops++ < 6 && !seen.has(id)) {
      seen.add(id);
      const c = _ctx.get(id);
      if (!c) { id = hops === 1 ? parentId : null; continue; }
      c.senders.forEach(s => out.add(s));
      id = c.parent || (hops === 1 ? parentId : null);
    }
    return [...out];
  }

  function _remember(senders) {
    if (!senders.length) return;
    try {
      const saved = JSON.parse(localStorage.getItem(SENDERS_KEY) || "{}");
      const now = Date.now();
      senders.forEach(s => { saved[s] = now; });
      const trimmed = Object.fromEntries(Object.entries(saved).sort((a, b) => b[1] - a[1]).slice(0, 200));
      localStorage.setItem(SENDERS_KEY, JSON.stringify(trimmed));
    } catch (_) {}
  }

  /** Automations/scripts this browser has seen send notifications, newest first. */
  function observedSenders() {
    try {
      const saved = JSON.parse(localStorage.getItem(SENDERS_KEY) || "{}");
      return Object.entries(saved).sort((a, b) => b[1] - a[1]).map(([entity_id, last]) => ({ entity_id, last }));
    } catch (_) { return []; }
  }

  // ── own sends ────────────────────────────────────────────────────────────
  /** Called right before the card itself calls a notify service, so the echo is ignored. */
  function noteOutgoing(service, message) {
    const now = Date.now();
    _outgoing = _outgoing.filter(o => now - o.at < 15000);
    _outgoing.push({ service: str(service).replace(/^notify\./, ""), message: str(message), at: now });
  }

  function _isOwnEcho(service, message) {
    const now = Date.now();
    const i = _outgoing.findIndex(o => now - o.at < 15000 && o.service === service && o.message === message);
    if (i < 0) return false;
    _outgoing.splice(i, 1);
    return true;
  }

  // ── incoming messages ─────────────────────────────────────────────────────
  function _onPersistent(msg) {
    // persistent_notification/subscribe: { type: "added"|"current"|"updated"|"removed", notifications: { id: {...} } }
    const list = msg?.notifications || {};
    if (msg?.type === "current") _persistent = {};
    for (const [nid, n] of Object.entries(list)) {
      if (msg.type === "removed") { delete _persistent[nid]; continue; }
      const prev = _persistent[nid];
      let ctx = prev?.ctx || null;
      if (!ctx) {
        // Link to the create call that made it (same id, else same text) to learn its sender.
        const i = _pendingPersistent.findIndex(p => (p.nid && p.nid === nid) || (!p.nid && p.message === str(n?.message)));
        if (i >= 0) { ctx = _pendingPersistent[i].ctx; _pendingPersistent.splice(i, 1); }
      }
      _persistent[nid] = { title: str(n?.title), message: str(n?.message), created_at: n?.created_at || new Date().toISOString(), ctx };
    }
    _changed();
  }

  function _onEvent(ev) {
    const t = ev?.event_type;
    if (t === "automation_triggered" || t === "script_started") {
      _noteContext(ev.context, ev.data?.entity_id);
      return;
    }
    if (t !== "call_service") return;
    const d = ev.data || {};
    const data = d.service_data || {};
    const ctx = ev.context || {};
    if (d.domain === "persistent_notification" && d.service === "create") {
      _pendingPersistent.push({ ctx, nid: data.notification_id ? str(data.notification_id) : null, message: str(data.message), at: Date.now() });
      return;
    }
    if (d.domain !== "notify") return;
    let svc = str(d.service);
    if (svc === "persistent_notification") {
      // Creates a persistent notification, which the other subscription reports.
      _pendingPersistent.push({ ctx, nid: null, message: str(data.message), at: Date.now() });
      return;
    }
    let dest;
    if (svc === "send_message") {
      const target = data.entity_id ?? d.target?.entity_id;
      dest = (Array.isArray(target) ? target : [target]).filter(Boolean).map(String);
      if (!dest.length) return;
      svc = dest[0];
    } else {
      dest = [`notify.${svc}`];
    }
    const title = str(data.title), message = str(data.message);
    if (_isOwnEcho(svc.replace(/^notify\./, ""), message)) return;
    // Date a notification by when HA sent it (time_fired), not when this page processed it:
    // a sleeping device that kept its connection gets the backlog on wake, all at once.
    const fired = Date.parse(ev.time_fired || "");
    const now = Number.isFinite(fired) ? Math.min(Date.now(), fired) : Date.now();
    const tag = data.data?.tag != null ? str(data.data.tag) : "";
    // Companion app commands are instructions to the phone, not notifications (never alerts).
    // clear_notification + tag takes back an earlier notification: clear it here too.
    if (_atcIsCompanionCommand(message)) {
      if (message.trim() === "clear_notification" && tag) {
        _items = _items.filter((n) => {
          if (n.tag !== tag) return true;
          const left = n.dest.filter((x) => !dest.includes(x));
          if (left.length && left.length < n.dest.length) { n.dest = left; return true; } // cleared on some phones only
          return false;
        });
        _changed();
      }
      return;
    }
    // A new notification with a tag already shown replaces the old one, like the phone does.
    if (tag) {
      _items = _items.filter((n) => !(n.tag === tag && n.ctx !== (ctx.id || null) && n.dest.some((x) => dest.includes(x))));
    }
    // Same context + text = the same notification reaching another target
    // (a notify group's members, or a repeat over several phones).
    // Related = the same context, or parent / child / sibling contexts (a notify group
    // calling its members gives each member call a child context of the group call).
    const related = (n) => !!ctx.id && (n.ctx === ctx.id || (ctx.parent_id && (n.ctx === ctx.parent_id || n.parent === ctx.parent_id))
      || (n.parent && n.parent === ctx.id));
    const sameText = (n) => n.title === title && n.message === message && n.tag === tag && Math.abs(now - n.at) < MERGE_WINDOW_MS;
    const same = _items.find(n => sameText(n) && related(n));
    if (same) {
      dest.forEach(x => { if (!same.dest.includes(x)) same.dest.push(x); });
    } else {
      const item = {
        id: `${slug(dest[0].replace(/^notify\./, ""))}_${++_seq}`,
        ctx: ctx.id || null, parent: ctx.parent_id || null,
        title, message, tag,
        dest, at: now, dups: [],
      };
      // Same text from an unrelated send (e.g. one automation per phone): kept as its
      // own entry, linked to the first one — rule sets merge them unless merge_duplicates: false.
      const first = _items.find(n => !n.dupOf && sameText(n));
      if (first) { item.dupOf = first.id; first.dups.push(item.id); }
      _items.push(item);
    }
    _prune();
    _changed();
  }

  function _stop() {
    _gen++;
    for (const u of _unsubs) { try { typeof u === "function" && u(); } catch (_) {} }
    _unsubs = [];
    _conn = null;
    _persistent = {};
    _items = [];
    _pendingPersistent = [];
    _ctx.clear();
    _changed();
  }

  /** Subscribes once per connection. Safe to call on every hass update. */
  function ensure(hass) {
    const conn = hass?.connection;
    if (!conn || conn === _conn) return;
    if (_conn) _stop();
    _conn = conn;
    const gen = ++_gen;
    const subs = [];
    if (typeof conn.subscribeMessage === "function") {
      subs.push(conn.subscribeMessage(_onPersistent, { type: "persistent_notification/subscribe" }).catch(() => null));
    }
    // These events are admin-only in HA; non-admins would get "Unauthorized".
    if (hass.user?.is_admin === true && typeof conn.subscribeEvents === "function") {
      for (const type of ["automation_triggered", "script_started", "call_service"]) {
        subs.push(conn.subscribeEvents(_onEvent, type).catch(() => null));
      }
    }
    Promise.all(subs).then(us => {
      const live = us.filter(Boolean);
      if (gen === _gen) { _unsubs = live; return; }
      for (const u of live) { try { typeof u === "function" && u(); } catch (_) {} } // superseded
    });
  }

  function setRetention(seconds) {
    const n = Number(seconds);
    _retentionS = n > 0 ? n : DEFAULT_RETENTION_S;
  }

  /** The internal notification.* entries (hass-independent part). */
  function entities() {
    if (_prune()) _version++;
    const out = {};
    for (const [nid, n] of Object.entries(_persistent)) {
      const id = `notification.persistent_${slug(nid)}`;
      const senders = n.ctx ? _senders(n.ctx.id, n.ctx.parent_id) : [];
      if (senders.length && !n.remembered) { n.remembered = true; _remember(senders); }
      out[id] = {
        entity_id: id, state: "active",
        attributes: {
          friendly_name: n.title || n.message || "Notification",
          title: n.title, message: n.message, notification_type: "persistent", tag: "",
          sent_by: senders, sent_to: ["persistent"], context_id: n.ctx?.id || null,
          notification_id: nid, created_at: n.created_at, icon: "mdi:bell",
        },
        last_changed: n.created_at, last_updated: n.created_at,
      };
    }
    for (const n of _items) {
      const id = `notification.${n.id}`;
      const at = new Date(n.at).toISOString();
      const senders = _senders(n.ctx, n.parent);
      if (senders.length && !n.remembered) { n.remembered = true; _remember(senders); }
      out[id] = {
        entity_id: id, state: "active",
        attributes: {
          friendly_name: n.title || n.message || n.dest[0],
          title: n.title, message: n.message, notification_type: "notify", tag: n.tag,
          sent_by: senders, sent_to: n.dest.slice(), context_id: n.ctx,
          created_at: at, icon: "mdi:message-badge",
          duplicate_of: n.dupOf && _items.some(x => x.id === n.dupOf) ? `notification.${n.dupOf}` : null,
          duplicates: (n.dups || []).filter(d => _items.some(x => x.id === d)).map(d => `notification.${d}`),
        },
        last_changed: at, last_updated: at,
      };
    }
    return out;
  }

  /**
   * Returns hass with the notification entries added to `states`, or the same
   * hass when there are none. Display names for sent_by / sent_to are resolved
   * against this hass. Cached per original states object + version.
   */
  function augment(hass) {
    if (!hass?.states) return hass;
    const extra = entities();
    if (!Object.keys(extra).length) return hass;
    const hit = _cache.get(hass.states);
    if (hit && hit.version === _version) return hit.merged;
    for (const es of Object.values(extra)) {
      const at = es.attributes;
      const dups = (at.duplicates || []).map(d => extra[d]).filter(Boolean);
      at.all_sent_to = [...new Set([...at.sent_to, ...dups.flatMap(d => d.attributes.sent_to)])];
      at.all_sent_by = [...new Set([...at.sent_by, ...dups.flatMap(d => d.attributes.sent_by)])];
      at.sent_by_names = at.sent_by.map(e => hass.states[e]?.attributes?.friendly_name || e);
      at.sent_to_names = at.sent_to.map(d => _atcDestinationName(hass, d));
      at.all_sent_by_names = at.all_sent_by.map(e => hass.states[e]?.attributes?.friendly_name || e);
      at.all_sent_to_names = at.all_sent_to.map(d => _atcDestinationName(hass, d));
    }
    const merged = Object.create(hass);
    merged.states = { ...hass.states, ...extra };
    _cache.set(hass.states, { version: _version, merged });
    return merged;
  }

  /** Dismisses a persistent notification in HA (notify items just drop locally). */
  function dismiss(hass, entityId) {
    const es = augment(hass)?.states?.[entityId];
    if (!es) return;
    if (es.attributes.notification_type === "persistent") {
      hass.callService?.("persistent_notification", "dismiss", { notification_id: es.attributes.notification_id });
    } else {
      const gone = new Set([entityId, ...(es.attributes.duplicates || [])]);
      _items = _items.filter(n => !gone.has(`notification.${n.id}`));
      _changed();
    }
  }

  return {
    ensure, augment, dismiss, setRetention, entities, noteOutgoing, observedSenders,
    /** True for the internal notification.* entries this manager adds to hass.states. */
    isNotification: (eid, es) => typeof eid === "string" && eid.startsWith("notification.") && !!es?.attributes?.notification_type,
    onChange(fn) { _listeners.add(fn); return () => _listeners.delete(fn); },
    // test hooks
    _onPersistent, _onEvent, _reset() { _stop(); _seq = 0; _outgoing = []; },
  };
})();

// ── Notification destinations ───────────────────────────────────────────────
// Mobile app phones exist twice: as a notify service (notify.mobile_app_s23)
// and as a notify entity (notify.s23). These helpers treat both as one device.
const _ATC_DEST_CACHE = new WeakMap(); // hass.entities → { byAlias: Map<id, Set<id>>, mobile: Set<id>, names: Map }

function _atcDestIndex(hass) {
  const key = hass?.entities || hass;
  if (!key) return { byAlias: new Map(), mobile: new Set(), names: new Map() };
  const hit = _ATC_DEST_CACHE.get(key);
  if (hit) return hit;
  const byAlias = new Map(), mobile = new Set(), names = new Map();
  const link = (ids, name) => {
    const set = new Set(ids);
    ids.forEach(id => { byAlias.set(id, set); if (name) names.set(id, name); });
  };
  for (const [eid, meta] of Object.entries(hass.entities || {})) {
    if (!eid.startsWith("notify.") || meta?.platform !== "mobile_app") continue;
    const dev = meta.device_id ? hass.devices?.[meta.device_id] : null;
    const devName = dev?.name || hass.states?.[eid]?.attributes?.friendly_name || eid.slice(7);
    const svc = `notify.mobile_app_${String(devName).toLowerCase().replace(/[^a-z0-9]+/g, "_").replace(/^_+|_+$/g, "")}`;
    link([eid, svc], dev?.name_by_user || devName);
    mobile.add(eid); mobile.add(svc);
  }
  for (const svc of Object.keys(hass.services?.notify || {})) {
    if (!svc.startsWith("mobile_app_")) continue;
    const id = `notify.${svc}`;
    mobile.add(id);
    if (!byAlias.has(id)) link([id], svc.slice(11).replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase()));
  }
  const idx = { byAlias, mobile, names };
  _ATC_DEST_CACHE.set(key, idx);
  return idx;
}

/** Human name for a destination id: "S23", "All Phones", "Persistent Notification"… */
function _atcDestinationName(hass, id) {
  if (id === "persistent") return "Persistent Notification";
  if (id === "mobile_app") return "All mobile devices";
  const named = _atcDestIndex(hass).names.get(id);
  if (named) return named;
  const st = hass?.states?.[id];
  if (st?.attributes?.friendly_name) return st.attributes.friendly_name;
  return String(id).replace(/^notify\./, "").replace(/_/g, " ").replace(/\b\w/g, c => c.toUpperCase());
}

/** True when a notification that went to `sentTo` reached any of the `wanted` destinations. */
function _atcDestinationMatches(hass, wanted, sentTo) {
  const idx = _atcDestIndex(hass);
  return wanted.some(w => {
    if (w === "persistent") return sentTo.includes("persistent");
    if (w === "mobile_app") return sentTo.some(d => idx.mobile.has(d) || /^notify\.mobile_app_/.test(d));
    const id = String(w).includes(".") ? String(w) : `notify.${w}`;
    const aliases = idx.byAlias.get(id) || new Set([id]);
    return sentTo.some(d => aliases.has(d));
  });
}

/**
 * Destinations the user can pick, grouped:
 *   mobile   — one entry per phone (value = its notify service, like automations use)
 *   services — other notify services, incl. legacy notify groups (all_phones, …)
 *   entities — notify entities that aren't phones (Fully Kiosk, PiPup TVs, …)
 */
function _atcNotifyDestinations(hass) {
  const idx = _atcDestIndex(hass);
  const mobile = [], services = [], entities = [];
  const seenSet = new Set();
  for (const [id, aliases] of idx.byAlias) {
    if (seenSet.has(aliases)) continue;
    seenSet.add(aliases);
    const svc = [...aliases].find(a => /^notify\.mobile_app_/.test(a)) || id;
    mobile.push({ value: svc, label: idx.names.get(id) || _atcDestinationName(hass, svc) });
  }
  for (const svc of Object.keys(hass?.services?.notify || {})) {
    if (svc.startsWith("mobile_app_") || ["send_message", "persistent_notification"].includes(svc)) continue;
    if (hass.states?.[`notify.${svc}`]) continue; // has an entity — listed below
    services.push({ value: `notify.${svc}`, label: _atcDestinationName(hass, `notify.${svc}`) });
  }
  for (const eid of Object.keys(hass?.states || {})) {
    if (!eid.startsWith("notify.") || idx.mobile.has(eid)) continue;
    entities.push({ value: eid, label: _atcDestinationName(hass, eid) });
  }
  const byLabel = (a, b) => a.label.localeCompare(b.label);
  return { mobile: mobile.sort(byLabel), services: services.sort(byLabel), entities: entities.sort(byLabel) };
}

/**
 * Fills {title} {message} {sent_by} {sent_to} for an alert raised by a notification.
 * Run AFTER template rendering so notification text is never evaluated as a template.
 * Leaves the placeholders untouched for entity alerts.
 */
function _atcNotificationPlaceholders(msg, es) {
  if (!msg || !msg.includes("{") || !_ATC_NOTIFY.isNotification(es?.entity_id, es)) return msg;
  const at = es.attributes;
  const list = (v) => (Array.isArray(v) ? v.join(", ") : "");
  return msg
    .replace(/\{title\}/g, () => at.title || "")
    .replace(/\{message\}/g, () => at.message || "")
    .replace(/\{sent_by\}/g, () => list(at.all_sent_by_names || at.sent_by_names || at.sent_by))
    .replace(/\{sent_to\}/g, () => list(at.all_sent_to_names || at.sent_to_names || at.sent_to));
}

/** True for a rule-set definition that watches notifications. */
function _atcIsNotificationSet(rs) {
  return !!rs && typeof rs === "object" && (rs.watch === "notifications" || rs.source === "notifications");
}

/** True when the card config has a notification rule set (by id or inline). */
function _atcUsesNotifications(config) {
  if (Array.isArray(config?.rule_sets) && config.rule_sets.some(_atcIsNotificationSet)) return true;
  return Array.isArray(config?.alerts) && config.alerts.some(a => _atcIsNotificationSet(a?.rule_set));
}

/** Returns hass as a card with this config sees it: plus notifications when it uses them. */
const _atcSrvMerged = new WeakMap(); // hass.states → { v, merged }
function _atcHassFor(config, hass) {
  if (!hass || !_atcUsesNotifications(config)) return hass;
  if (config?.__srv && _ATC_SRV.n) { // alerts from Easy Alerts & Popups: Home Assistant's notifications (it tracks them for every login)
    const hit = _atcSrvMerged.get(hass.states);
    if (hit && hit.v === _ATC_SRV.v) return hit.merged;
    const merged = Object.create(hass);
    merged.states = { ...hass.states, ..._ATC_SRV.n };
    _atcSrvMerged.set(hass.states, { v: _ATC_SRV.v, merged });
    return merged;
  }
  _ATC_NOTIFY.ensure(hass);
  _ATC_NOTIFY.setRetention(config.notifications_retention);
  return _ATC_NOTIFY.augment(hass);
}

// ---------------------------------------------------------------------------
// Alert conditions — the one implementation used by the card AND the overlay.
// An alert's own condition (attribute / operator / state) and its extra
// `conditions` are tested here; their operators run on the rule engine. The
// behaviour is the card's (the overlay used to differ on a missing state, a
// missing attribute, [n] attribute paths, templates, and filter alerts'
// conditions, which it ignored).
// ---------------------------------------------------------------------------

/** The value an alert or condition tests: its attribute (dot path / [n]) as a string, else the state. */
function _atcCondValue(es, attribute) {
  if (attribute == null || attribute === "") return es.state;
  let v = es.attributes;
  for (const p of String(attribute).replace(/\[(\d+)\]/g, ".$1").split(".")) {
    if (v == null) { v = undefined; break; }
    v = v[p];
  }
  return String(v ?? "");
}

const _ATC_COND_OPS = { "=": "eq", "==": "eq", "!=": "ne", ">": "gt", "<": "lt", ">=": "ge", "<=": "le",
  contains: "contains", not_contains: "not_contains", older: "older", newer: "newer" };
const _atcCondTests = new Map(); // op → Map(target → compiled rule)

/**
 * Tests a value against an alert's or condition's operator + state. A missing state
 * means "on"; a list means "is one of" (exact). = and != compare numbers as numbers,
 * else text exactly (case-sensitive); contains is case-insensitive.
 */
function _atcConditionTest(value, cond, ctx) {
  let trigger = (cond.state == null || cond.state === "") ? "on" : cond.state;
  if (Array.isArray(trigger)) return trigger.map(String).includes(value);
  if (typeof trigger === "string" && (trigger.includes("{{") || trigger.includes("{%"))) {
    trigger = ctx?.resolve ? ctx.resolve(trigger) : (_atcMiniTemplate(ctx?.hass, trigger) ?? trigger);
  }
  const t = String(trigger);
  const op = _ATC_COND_OPS[cond.operator || "="];
  if (!op) { // unknown operator: numbers required, then exact text
    if (isNaN(parseFloat(value)) || isNaN(parseFloat(t))) return false;
    return value === t;
  }
  if (t === "") { // a template that rendered empty
    if (op === "eq") return value === "";
    if (op === "ne") return value !== "";
    return op === "contains";
  }
  let byOp = _atcCondTests.get(op);
  if (!byOp) { byOp = new Map(); _atcCondTests.set(op, byOp); }
  let test = byOp.get(t);
  if (!test) {
    if (byOp.size > 300) byOp.clear();
    test = _atcCompileRule({ field: "state", op, value: t, case_sensitive: true });
    byOp.set(t, test);
  }
  return test([value], ctx);
}

function _atcNormConditions(c) {
  return Array.isArray(c) ? c : (c && typeof c === "object" && c.entity ? [c] : []);
}

/** Results of an alert's extra conditions ([] when it has none). "{entity}" = the alert's entity. */
function _atcExtraConditionResults(hass, alert, ctx) {
  return _atcNormConditions(alert.conditions).map((c) => {
    const eid = (c.entity === "{entity}" || c.entity === "this.entity_id") ? alert.entity : c.entity;
    const es = eid ? hass.states?.[eid] : null;
    return !!es && _atcConditionTest(_atcCondValue(es, c.attribute), c, ctx);
  });
}

/**
 * The line shown under a multi-entity alert's message (show_filter_name, default on):
 * the matched entity's name, or a notification's message. null for single-entity
 * alerts. (Label- and area-only filters were left out before.)
 */
/**
 * Custom themes (custom_themes: { <id>: { base, name, ...look } }). Built-in themes
 * are fixed; a custom theme is a copy of one (base) with its own look. Alerts pick a
 * theme by id; the card renders the base theme with the custom theme's look merged in.
 *   THEME_ALERT_KEYS  are merged into each alert of that theme (setConfig).
 *   THEME_LAYOUT_KEYS override the card-wide layout while that theme is on screen.
 * Per-alert values of these keys are still honoured (YAML written for earlier
 * versions); the editor turns them into custom themes (_atcMigrateLook).
 * theme_styles (in-place edits from test builds) is still read the same way.
 */
const _ATC_THEME_ALERT_KEYS = ["message_size", "message_color", "entity_size", "entity_color",
  "flash_background", "pulse", "disable_animation", "color", "show_badge", "badge_label",
  "icon", "icon_color", "icon_size", "icon_image", "use_ha_icon", "use_entity_picture"];
const _ATC_THEME_LAYOUT_KEYS = ["card_height", "card_height_fill", "compact", "font_scale", "text_align", "card_border", "severity_border", "card_background"];

function _atcThemeLook(config, id) {
  return config?.custom_themes?.[id] || config?.theme_styles?.[id] || null;
}

/** The alert's own label (badge_text, badge_hide: set on the alert, not its style) over its style's. */
function _atcOwnBadge(a) {
  if (!a || (!a.badge_hide && !String(a.badge_text ?? "").trim())) return a;
  return a.badge_hide ? { ...a, show_badge: false } : { ...a, show_badge: true, badge_label: String(a.badge_text).trim() };
}

function _atcApplyThemeStyles(alerts, config) {
  if (!Array.isArray(alerts)) return alerts;
  const customs = config?.custom_themes || {}, styles = config?.theme_styles || {};
  return alerts.map((a) => {
    if (!a) return a;
    const ct = customs[a.theme];
    const ts = ct || styles[a.theme];
    if (!ts) return _atcOwnBadge(a);
    const out = { ...a };
    if (ct) { out.theme = ct.base || "emergency"; out._customTheme = a.theme; if (ct.__design) Object.assign(out, { _design: ct.__design, _animate: ct.__animate, _flow: ct.__flow }); }
    for (const k of _ATC_THEME_ALERT_KEYS) if (a[k] === undefined && ts[k] !== undefined) out[k] = ts[k];
    return _atcOwnBadge(out);
  });
}

/** Card config with the on-screen theme's layout overrides applied (alert or theme id). */
function _atcLayoutFor(config, alertOrTheme) {
  const id = alertOrTheme && typeof alertOrTheme === "object" ? (alertOrTheme._customTheme || alertOrTheme.theme) : alertOrTheme;
  const ts = id && _atcThemeLook(config, id);
  if (!ts) return config || {};
  const out = { ...config };
  for (const k of _ATC_THEME_LAYOUT_KEYS) if (ts[k] !== undefined) out[k] = ts[k];
  return out;
}

/**
 * Editor migration: per-alert look settings and theme_styles become custom themes, so
 * every look setting lives on a theme. Alerts with the same base theme and the same
 * settings share one custom theme. An icon equal to the theme's own emoji is dropped
 * (the editor used to write it on every theme change). Associations in theme_styles
 * move to theme_associations. Returns { config, made, moved }.
 */
function _atcMigrateLook(config) {
  if (!config || typeof config !== "object") return { config, made: 0, moved: 0 };
  const styles = config.theme_styles || {};
  const customs = { ...(config.custom_themes || {}) };
  const assoc = { ...(config.theme_associations || {}) };
  const LOOK = _ATC_THEME_ALERT_KEYS, LAYOUT = _ATC_THEME_LAYOUT_KEYS;
  const pick = (o, keys) => { const r = {}; for (const k of keys) if (o && o[k] !== undefined) r[k] = o[k]; return r; };
  for (const [th, ts] of Object.entries(styles)) {
    if (!ts || assoc[th]) continue;
    const items = Array.isArray(ts.preset_items) ? ts.preset_items
      : (ts.preset_domains || []).length ? ts.preset_domains.map((d) => `domain:${d}`) : null;
    if (items || ts.preset_state) assoc[th] = { ...(items ? { items } : {}), ...(ts.preset_state ? { state: ts.preset_state } : {}) };
  }
  const cap = (t) => String(t).replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
  const bySig = new Map();
  let made = 0, moved = 0, changed = Object.keys(assoc).length !== Object.keys(config.theme_associations || {}).length;
  const newCustom = (base, look) => {
    const sig = base + "|" + JSON.stringify(Object.keys(look).sort().map((k) => [k, look[k]]));
    if (bySig.has(sig)) return bySig.get(sig);
    let n = 1, id = `${base}_custom`;
    while (customs[id]) id = `${base}_custom_${++n}`;
    customs[id] = { base, name: `${cap(base)} (custom${n > 1 ? " " + n : ""})`, ...look };
    bySig.set(sig, id); made++;
    return id;
  };
  const alerts = (config.alerts || []).map((a) => {
    if (!a || typeof a !== "object") return a;
    const theme = a.theme || "emergency";
    const own = pick(a, LOOK);
    if (own.icon !== undefined && own.icon === (THEME_META[theme] || {}).icon) delete own.icon;
    const fromStyles = customs[theme] ? {} : pick(styles[theme], [...LOOK, ...LAYOUT]);
    const strip = () => { const r = { ...a }; for (const k of LOOK) delete r[k]; return r; };
    if (!Object.keys(own).length && !Object.keys(fromStyles).length) {
      if (LOOK.some((k) => a[k] !== undefined)) { changed = true; return strip(); }   // only a redundant default icon
      return a;
    }
    const base = customs[theme] ? (customs[theme].base || "emergency") : theme;
    const look = customs[theme] ? { ...pick(customs[theme], [...LOOK, ...LAYOUT]), ...own } : { ...fromStyles, ...own };
    moved++;
    return { ...strip(), theme: newCustom(base, look) };
  });
  // theme_styles entries no alert uses are kept as custom themes too
  for (const [th, ts] of Object.entries(styles)) {
    if (customs[th]) continue;
    const look = pick(ts, [...LOOK, ...LAYOUT]);
    if (Object.keys(look).length) newCustom(th, look);
  }
  if (!made && !moved && !changed && !config.theme_styles) return { config, made: 0, moved: 0 };
  const out = { ...config, alerts };
  delete out.theme_styles;
  if (Object.keys(customs).length) out.custom_themes = customs; else delete out.custom_themes;
  if (Object.keys(assoc).length) out.theme_associations = assoc; else delete out.theme_associations;
  return { config: out, made, moved };
}

/** Themes whose look already flashes the background (flash_background defaults on). */
const _ATC_NATIVE_FLASH = new Set(["alarm", "intruder"]);

/**
 * Per-alert look classes / CSS variables on the card's clip box: accent color,
 * message & entity-info text size / color, pulse, background flash.
 * Pulse and flash are animations, so Disable animations switches them off too.
 */
function _atcAlertLook(alert, config) {
  const cls = [], sty = [];
  if (!alert) return { cls: "", sty: "", flash: false };
  const add = (c, v, val) => { cls.push(c); sty.push(`${v}:${val}`); };
  if (alert.color) add("eac-has-accent", "--eac-accent-color", alert.color);
  if (Number(alert.message_size) > 0) add("eac-msg-size", "--eac-msg-size", `${Number(alert.message_size)}px`);
  if (alert.message_color) add("eac-msg-color", "--eac-msg-color", alert.message_color);
  if (Number(alert.entity_size) > 0) add("eac-ent-size", "--eac-ent-size", `${Number(alert.entity_size)}px`);
  if (alert.entity_color) add("eac-ent-color", "--eac-ent-color", alert.entity_color);
  const anim = !(alert.disable_animation || config?.disable_animation);
  const themeColor = alert.color || (THEME_META[alert.theme] || {}).color || "#ffffff";
  if (anim && alert.pulse) add("eac-pulse", "--eac-pulse-color", themeColor);
  const native = _ATC_NATIVE_FLASH.has(alert.theme);
  const flashOn = alert.flash_background ?? native;
  let flash = false;
  if (native && !flashOn) cls.push("eac-no-flash");
  else if (!native && flashOn && anim) { add("eac-flash", "--eac-flash-color", themeColor); flash = true; }
  return { cls: cls.length ? " " + cls.join(" ") : "", sty: sty.join(";"), flash };
}

function _atcMatchedLine(alert, es) {
  if (!alert?._expanded || alert.show_filter_name === false) return null;
  if (_ATC_NOTIFY.isNotification(alert.entity, es)) return es?.attributes?.message || null;
  return es?.attributes?.friendly_name || alert.entity;
}

/** Stable identity of an alert config entry for overlay keys and fingerprints. */
function _atcAlertKey(a) {
  if (!a) return "";
  if (a.entity) return a.entity;
  const rs = a.rule_set ? (typeof a.rule_set === "object" ? "rs:inline" : "rs:" + a.rule_set) : "";
  return a.entity_filter || a.device_class || rs || [].concat(a.label_filter || [], a.area_filter || []).join(",");
}

/** Entities an alert's extra conditions look at — its `conditions` and its rule set's other-entity rules. */
function _atcConditionEntities(alert) {
  const ids = _atcNormConditions(alert.conditions).map((c) => c.entity);
  const def = alert._rule_set_def || (typeof alert.rule_set === "object" ? alert.rule_set : null);
  for (const g of def?.groups || []) for (const r of g?.rules || []) if (r?.field === "other_entity") ids.push(r.entity);
  return ids.filter((e) => e && e !== "{entity}" && e !== "this.entity_id");
}

/** Single-entity alert with a rule_set (inline conditions): the entity must also pass it. */
function _atcEntityRulesPass(hass, alert, es, ctx) {
  if (!alert.entity || !alert.rule_set || alert._expanded) return true;
  const def = alert._rule_set_def || (typeof alert.rule_set === "object" ? alert.rule_set : null);
  return def ? _atcCompiledRuleSet(def)(hass, alert.entity, es, ctx) : false;
}

/** The alert's own condition — no state means no condition. */
function _atcPrimaryPass(alert, es, ctx) {
  if (alert.state == null || alert.state === "") return true;
  return _atcConditionTest(_atcCondValue(es, alert.attribute), alert, ctx);
}

/**
 * Own condition + extra conditions for an alert on one entity (`alert.entity` set):
 * AND → own && all; OR → own && any.
 */
function _atcConditionsPass(hass, alert, es, ctx) {
  if (!_atcEntityRulesPass(hass, alert, es, ctx)) return false;
  const extra = _atcExtraConditionResults(hass, alert, ctx);
  if (!extra.length) return _atcPrimaryPass(alert, es, ctx);
  if (alert.conditions_logic === "or") {
    // OR: the alert's own condition OR any extra condition (#231). With no own
    // condition (no state), any extra condition decides.
    const hasOwn = alert.state != null && alert.state !== "";
    return (hasOwn && _atcPrimaryPass(alert, es, ctx)) || extra.some(Boolean);
  }
  return _atcPrimaryPass(alert, es, ctx) && extra.every(Boolean);
}

/**
 * Entities an alert currently matches — [[entityId, stateObj]] — ignoring its
 * lifecycle (snooze, dismiss, persistent, trigger_delay, auto-dismiss, on_change).
 */
function _atcAlertMatches(hass, alert, ctx) {
  if (alert.enabled === false) return []; // switched off in the editor (#232)
  if (!_evalVisibleTo(hass, alert) || !_evalTimeRange(alert)) return [];
  const srv = _atcServerMatches(hass, alert);
  if (srv) return srv; // a profile's alert, checked by Easy Alerts & Popups
  if (_atcIsFilterAlert(alert)) {
    return _atcFilterEntities(hass, alert, { ctx })
      .filter(([eid, es]) => _atcConditionsPass(hass, { ...alert, entity: eid, _expanded: true }, es, ctx));
  }
  const es = alert.entity ? hass.states?.[alert.entity] : null;
  return es && _atcConditionsPass(hass, alert, es, ctx) ? [[alert.entity, es]] : [];
}

// ---------------------------------------------------------------------------
// Alerts checked by Easy Alerts & Popups (Phase 5 step 4): a profile's alerts are matched in Home Assistant, which
// sends {alert id: [entity ids] | null} to every screen. An alert from Easy Alerts & Popups carries _srv: {i: id}.
// null (or nothing yet) = this screen checks the alert itself, as before.
// ---------------------------------------------------------------------------
// Also from Home Assistant: the notifications those alerts matched (n: id → entry, as _ATC_NOTIFY builds them; a
// wall tablet's login can't see the events behind them), and actions: it sends the alerts' announcements and pushes.
// h: the history (newest first, each entry with its alert's id), l: the persistent alerts latched (their keys),
// t: what each active alert's entity was when it started.
const _ATC_SRV = { m: null, n: null, v: 0, actions: false, h: null, l: null, t: null };
/** History, persistent latches, trigger snapshots: kept by Easy Alerts & Popups (hello, then changes). */
function _atcServerState(m) {
  if (m.type === "hello") {
    _ATC_SRV.h = Array.isArray(m.history) ? m.history : null;
    _ATC_SRV.l = Array.isArray(m.latched) ? m.latched : null;
    _ATC_SRV.t = m.triggers && typeof m.triggers === "object" ? m.triggers : null;
  } else if (m.type === "history") {
    _ATC_SRV.h = m.all ? m.all : [...(m.add || []), ...(_ATC_SRV.h || [])].slice(0, 5000);
  } else if (m.type === "latched") {
    _ATC_SRV.l = m.keys || [];
  } else if (m.type === "triggers") {
    _ATC_SRV.t = m.triggers || {};
  } else return;
  try { window.dispatchEvent(new CustomEvent("eac-srvstate")); } catch (_) {}
}
function _atcServerSet(matches, full, gone, notifications) {
  if (full || !_ATC_SRV.m) _ATC_SRV.m = {};
  Object.assign(_ATC_SRV.m, matches || {});
  for (const g of gone || []) delete _ATC_SRV.m[g];
  if (notifications) { _ATC_SRV.n = notifications; _ATC_SRV.v++; }
  try { window.dispatchEvent(new CustomEvent("eac-matches")); } catch (_) {}
}
/** [[entityId, stateObj]] from Home Assistant for this alert, or null to check it here. */
function _atcServerMatches(hass, alert) {
  const s = alert?._srv;
  const ids = s && _ATC_SRV.m ? _ATC_SRV.m[String(s.i)] : null;
  if (!Array.isArray(ids)) return null;
  const st = hass?.states || {};
  return ids.filter((e) => st[e]).map((e) => [e, st[e]]);
}

// ---------------------------------------------------------------------------
// Migration — turns an alert's own matching fields into rules. Used by the
// editor (the card evaluates both forms, so old YAML keeps working as written):
//   multi-entity alerts (quick-filter fields, or a rule set plus their own
//     condition / extra conditions / time_range) → a shared rule set
//     (identical definitions are shared, not duplicated)
//   single-entity alerts → extra conditions and time_range become inline rules;
//     the alert keeps its own entity condition
// Every converted rule keeps the condition's exact comparison (case-sensitive
// text, exact lists, attributes as text, a missing condition entity = false).
// trigger_delay, on_change, visible_to and display options stay on the alert.
// ---------------------------------------------------------------------------
const _ATC_MIGRATED_KEYS = ["entity_filter", "device_class", "label_filter", "area_filter",
  "entity_filter_exclude", "device_class_exclude", "label_filter_exclude", "conditions", "conditions_logic", "time_range"];

/** One alert condition (alert-level or extra) as a rule, or undefined if it can't be expressed. */
function _atcConditionRule(c, { other = false, missingStateIsOn = true } = {}) {
  let trigger = c.state;
  if (trigger == null || trigger === "") {
    if (!missingStateIsOn) return null; // no condition
    trigger = "on";
  }
  const base = other
    ? { field: "other_entity", entity: c.entity, ...(c.attribute ? { attribute: c.attribute, as_text: true } : {}) }
    : (c.attribute ? { field: "attribute", attribute: c.attribute, as_text: true } : { field: "state" });
  if (Array.isArray(trigger)) return { ...base, op: "in", values: trigger.map(String), exact: true, case_sensitive: true };
  const op = _ATC_COND_OPS[c.operator || "="];
  if (!op) return undefined;
  return { ...base, op, value: String(trigger), case_sensitive: true };
}

/**
 * Rule groups for an alert's own condition, extra conditions and time_range; null if
 * one can't be converted. With OR, the own condition joins the extra conditions' "any"
 * group (own OR any extra, #231); `ownRule` overrides how the own condition is written.
 */
function _atcConditionGroups(a, { includePrimary, ownRule = null }) {
  const groups = [];
  const all = [];
  const or = a.conditions_logic === "or" && _atcNormConditions(a.conditions).length > 0;
  let own = null;
  if (includePrimary || ownRule) {
    own = ownRule || _atcConditionRule(a, { missingStateIsOn: false });
    if (own === undefined) return null;
    if (own && !or) all.push(own);
  }
  const tr = a.time_range;
  if (tr && tr.from && tr.to) all.push({ field: "time", op: "between", value: tr.from, value2: tr.to });
  if (all.length) groups.push({ mode: "include", match: "all", rules: all });
  const conds = _atcNormConditions(a.conditions);
  if (conds.length) {
    const rules = conds.map((c) => (c.entity ? _atcConditionRule(c, { other: true }) : { field: "other_entity", op: "eq", value: "on" }));
    if (rules.some((r) => r === undefined)) return null;
    if (or && own) rules.unshift(own);
    groups.push({ mode: "include", match: or ? "any" : "all", rules });
  }
  return groups;
}

function _atcRuleSetSlug(v) {
  return String(v || "").toLowerCase().replace(/[^a-z0-9_]+/g, "_").replace(/^_+|_+$/g, "") || "rule_set";
}

/**
 * Migrates a card config. Returns { config, migrated } — `config` is a new object
 * (the input is not changed); `migrated` lists the alert indices that changed.
 */
function _atcMigrateConfig(config) {
  // Priority → list order: sort by priority the way the card does (none = last, ties
  // keep their order), drop `priority`; overlay_min_priority → `overlay: false` on the
  // alerts it filtered out (a missing priority counted as 3 there).
  let alerts = Array.isArray(config?.alerts) ? config.alerts : [];
  let priorityMoved = false;
  const minP = config?.overlay_min_priority;
  // A priority word (critical, warning, info, low) is the current setting and stays.
  if (alerts.some((a) => a && _atcNumPrio(a.priority) != null) || minP != null) {
    priorityMoved = true;
    alerts = alerts.map((a, i) => ({ a, i }))
      .sort((x, y) => ((_atcNumPrio(x.a?.priority) ?? 99) - (_atcNumPrio(y.a?.priority) ?? 99)) || (x.i - y.i))
      .map(({ a }) => {
        if (!a || typeof a !== "object") return a;
        const old = _atcNumPrio(a.priority);
        const rest = { ...a };
        if (old != null) delete rest.priority;
        if (minP != null && (old ?? 3) > minP) rest.overlay = false;
        return rest;
      });
    config = { ...config, alerts };
    delete config.overlay_min_priority;
  }
  const sets = Array.isArray(config?.rule_sets) ? config.rule_sets.map((x) => _atcNormRuleSet(x)) : [];
  const migrated = [];
  const notifyKey = (rs) => (_atcIsNotificationSet(rs) ? JSON.stringify([rs.watch || rs.source, rs.notification_source, rs.notification_destination]) : null);
  const byGroups = new Map(sets.map((rs) => [JSON.stringify({ g: rs.groups || [], w: notifyKey(rs) }), rs.id]));
  const taken = new Set(sets.map((rs) => String(rs.id)));
  const newId = (base) => { let id = _atcRuleSetSlug(base), n = 2; const b = id; while (taken.has(id)) id = `${b}_${n++}`; taken.add(id); return id; };
  const strip = (a, keys) => { const o = { ...a }; keys.forEach((k) => delete o[k]); return o; };
  const out = alerts.map((a, i) => {
    if (!a || typeof a !== "object") return a;
    const hasConds = _atcNormConditions(a.conditions).length > 0;
    const hasTime = !!(a.time_range && (a.time_range.from || a.time_range.to));
    if (a.entity || typeof a.entity === "string") {
      // single entity (also while its entity is still empty in the editor): extra
      // conditions + time_range → inline rules; own condition stays
      if (!hasConds && !hasTime) return a;
      if (a.rule_set && typeof a.rule_set !== "object") return a; // shared ref on an entity alert: leave it
      const orOwn = a.conditions_logic === "or" && hasConds && !a.on_change && a.state != null && a.state !== "";
      // OR with an own condition: it becomes a rule on the alert's entity, in the same "any" group
      const ownRule = orOwn ? _atcConditionRule(a, { missingStateIsOn: false }) : null;
      if (ownRule === undefined) return a;
      if (a.conditions_logic === "or" && a.on_change) return a; // on_change keeps its own logic
      const groups = _atcConditionGroups(a, { includePrimary: false, ownRule });
      if (!groups) return a;
      const inline = a.rule_set && typeof a.rule_set === "object" ? a.rule_set : { groups: [] };
      migrated.push(i);
      const res = strip(a, ["conditions", "conditions_logic", "time_range", ...(orOwn ? ["state", "operator"] : [])]);
      if (groups.length || (inline.groups || []).length) res.rule_set = { ...inline, groups: [...(inline.groups || []), ...groups] };
      return res;
    }
    const legacy = _atcLegacyFilterDef(a);
    const hasPrimary = a.state != null && a.state !== "";
    if (!legacy && !a.rule_set) return a;
    const baseDef = a.rule_set ? (typeof a.rule_set === "object" ? a.rule_set : sets.find((rs) => String(rs.id) === String(a.rule_set))) : null;
    const notify = _atcIsNotificationSet(baseDef);
    const inlineRef = a.rule_set && typeof a.rule_set === "object";
    if (!legacy && !hasConds && !hasTime && !hasPrimary && !inlineRef) return a; // already just a shared rule set
    if (legacy && notify) return a; // quick-filter fields on a notification set never matched anything; leave as written
    const extra = _atcConditionGroups(a, { includePrimary: !notify });
    if (!extra) return a;
    if (!legacy && !inlineRef && !extra.length) {
      // only a state condition on a notification set (notifications are always "active"): drop it
      migrated.push(i);
      return strip(a, ["state", "operator"]);
    }
    const def = notify
      ? { ...strip(baseDef, ["id", "name"]), groups: [...(baseDef.groups || []), ...extra] }
      : { groups: [...(baseDef?.groups || []), ...(legacy?.groups || []), ...extra] };
    const key = JSON.stringify({ g: def.groups, w: notifyKey(def) });
    let id = byGroups.get(key);
    if (!id) {
      id = newId(a.name || baseDef?.name || [].concat(a.device_class || [])[0] || a.entity_filter || (Array.isArray(a.label_filter) ? a.label_filter[0] : a.label_filter) || "rule_set");
      const name = a.name || baseDef?.name || id.replace(/_/g, " ").replace(/\b\w/g, (ch) => ch.toUpperCase());
      sets.push({ id, name, ...def });
      byGroups.set(key, id);
    }
    migrated.push(i);
    // `attribute` stays: it also decides what {state} shows in the message.
    const keys = [..._ATC_MIGRATED_KEYS, ...(notify || hasPrimary ? ["state", "operator"] : [])];
    return { ...strip(a, keys), rule_set: id };
  });
  const aliasMoved = Array.isArray(config?.rule_sets) && config.rule_sets.some((x, i) => x !== sets[i]);
  if (!migrated.length && !aliasMoved) return { config, migrated, priorityMoved };
  if (!migrated.length) return { config: { ...config, rule_sets: sets }, migrated, priorityMoved, aliasMoved };
  return { config: { ...config, rule_sets: sets.length ? sets : undefined, alerts: out }, migrated, priorityMoved };
}

// ---------------------------------------------------------------------------
// Possible matches — every entity an alert CAN match, whatever their state now.
// Rules on things that change (state, attributes, other entities, time, weekday,
// sun, "unchanged for") are treated as "could be true": dropped from include
// groups that need all of them, and an include group that needs any of them is
// then always satisfiable. Exclusions are kept only when they always apply.
// What's left — entity id, name, domain, device class, area, floor, label,
// integration, visibility — decides which entities the alert can cover.
// ---------------------------------------------------------------------------
const _ATC_DYNAMIC_FIELDS = new Set(["state", "attribute", "last_changed_ago", "other_entity", "time", "weekday", "sun"]);

/** The scope of a rule set: its rules on fixed entity properties only (see above). */
function _atcScopeDef(def) {
  def = _atcNormRuleSet(def);
  if (!def || typeof def !== "object" || _atcIsNotificationSet(def)) return def;
  const dyn = (r) => _ATC_DYNAMIC_FIELDS.has(r?.field) || JSON.stringify(r?.value ?? "").includes("{{");
  const groups = [];
  for (const g of def.groups || []) {
    const rules = (g?.rules || []).filter((r) => r?.enabled !== false);
    if (!rules.length) continue;
    const fixed = rules.filter((r) => !dyn(r));
    const anyDyn = fixed.length !== rules.length;
    const any = g.match === "any";
    if (g.mode === "exclude") {
      // any-group: its fixed rules always exclude; all-group with a changing rule may not
      if (any) { if (fixed.length) groups.push({ ...g, rules: fixed }); }
      else if (!anyDyn) groups.push(g);
    } else if (any) {
      if (!anyDyn) groups.push(g); // one changing rule can make the group true
    } else if (fixed.length) {
      groups.push({ ...g, rules: fixed });
    } else {
      groups.push({ mode: "include", match: "all", rules: [{ field: "entity_id", op: "regex", value: "." }], _anyEntity: true });
    }
  }
  return { ...def, groups };
}

/**
 * Entities an alert can match — [[entityId, stateObj]]. A single-entity alert can
 * match only its entity; a notification alert's possible matches can't be listed
 * ahead of time (returns null).
 */
function _atcPossibleEntities(hass, alert) {
  if (!hass?.states || !alert) return [];
  if (alert.entity) return hass.states[alert.entity] ? [[alert.entity, hass.states[alert.entity]]] : [];
  const def = alert._rule_set_def || (typeof alert.rule_set === "object" ? alert.rule_set : null);
  if (def && _atcIsNotificationSet(def)) return null;
  const scope = def ? _atcScopeDef(def) : null;
  return _atcFilterEntities(hass, { ...alert, rule_set: scope || undefined, _rule_set_def: undefined });
}

/**
 * Troubleshooting export: the rule set as stored, plus how many entities each block
 * and each rule matches on this system, the set's possible matches and its matches now.
 */
function _atcRuleSetDiagnostics(hass, def) {
  const n = _atcNormRuleSet(def) || {};
  const count = (d) => _atcFilterEntities(hass, { rule_set: d }, { applyExclude: false }).length;
  const isN = _atcIsNotificationSet(n);
  const blocks = (n.groups || []).map((g, gi) => ({
    block: gi + 1, mode: g.mode || "include", match: g.match || "all",
    rules: (g.rules || []).map((r, ri) => ({
      rule: ri + 1, field: r.field, op: r.op, enabled: r.enabled !== false,
      // alone, as an include rule (exclude rules: what they would remove)
      matches_alone: r.enabled === false ? null : count({ ...(isN ? n : {}), groups: [{ mode: "include", match: "all", rules: [{ ...r }] }] }),
    })),
  }));
  return {
    card_version: CARD_VERSION,
    exported_at: new Date().toISOString(),
    entities_in_home_assistant: Object.keys(hass?.states || {}).length,
    can_match: isN ? null : (_atcPossibleEntities(hass, { rule_set: n }) || []).length,
    matches_now: count(n),
    blocks,
  };
}

// ---------------------------------------------------------------------------
// Alert history — stored in this browser (localStorage), per card.
//   Stored:  history_keep_mode "count" (history_keep alerts, up to 5000) or
//            "days" (history_keep days, up to 5). Legacy history_max_events = a count.
//   Shown on the card's 📋 panel: history_show_mode "count" (up to 500) or "hours"
//            (history_show hours: 1, 24 … 120). Default: everything stored.
// ---------------------------------------------------------------------------
function _atcHistoryKey(config) {
  const ids = (config?.alerts || []).map(a => a?.entity || "").filter(Boolean).sort().join("|");
  return "eac-history" + (ids ? "-" + ids : "");
}

function _atcPruneHistory(list, config) {
  const mode = config?.history_keep_mode === "days" ? "days" : "count";
  if (mode === "days") {
    const days = Math.min(5, Math.max(1, Number(config.history_keep) || 1));
    const cutoff = Date.now() - days * 86400000;
    return list.filter((e) => e.ts >= cutoff).slice(0, 5000);
  }
  const max = Math.min(5000, Math.max(1, Number(config?.history_keep ?? config?.history_max_events) || 50));
  return list.slice(0, max);
}

function _atcShownHistory(list, config) {
  const v = Number(config?.history_show);
  if (!v) return list;
  if (config.history_show_mode === "hours") {
    const cutoff = Date.now() - Math.min(120, v) * 3600000;
    return list.filter((e) => e.ts >= cutoff);
  }
  return list.slice(0, Math.min(500, v));
}

// The editor is a separate module (loaded on demand by getConfigElement), so it
// reaches the same matcher through this namespace instead of keeping its own copy —
// the editor's entity preview then always agrees with what the card shows.
globalThis.__easyAlertShared = Object.freeze({
  // The banner library (Easy Alerts & Popups page): draw a banner from its settings; the themes to start from
  bannerElement: (d, hass) => _ATC_OVERLAY.bannerElement(d, hass),
  bannerCss: () => _ATC_OVERLAY.bannerCss(),
  loadDesigns: () => _ATC_OVERLAY.loadDesigns(),
  designs: () => _ATC_OVERLAY.designs(),
  themes: () => Object.entries(THEME_META).map(([id, m]) => ({ id, ...m })),
  // Styles: the user's (by name), and the presets (every classic theme and every design, by id)
  styles: () => _ATC_OVERLAY.styles(),
  style: (n) => _ATC_OVERLAY.style(n),
  presetStyles: () => [
    ...Object.entries(THEME_META).map(([id, m]) => ({ id, name: id.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase()), kind: "Classic", family: { critical: "Critical", warning: "Warning", info: "Information", ok: "Success", style: "Style", timer: "Timer" }[m.category] || "Other", icon: m.icon, category: m.category, design: "" })),
    ...Object.entries(_EAD_META).map(([id, d]) => ({ id: THEME_META[id] ? "d:" + id : id, name: d.n, kind: "Modern", family: d.f, icon: d.i, category: d.p, design: id })),
  ],
  styleBanner: (st) => _styleBanner(st),
  /** A design drawn in place (a card's alert, a preview): the same element a banner of that design is. */
  designElement: (d, hass) => _ATC_OVERLAY.bannerElement({ ...d, __inCard: true }, hass),
  styleTheme: (st) => _styleTheme(st),
  // The alerts and targets kept by Easy Alerts & Popups (a card shows its screen's targets, or target: <card id>)
  feed: (cfg) => _ATC_OVERLAY.feed(cfg),
  targets: () => _ATC_OVERLAY.targets(),
  cardIds: () => _ATC_OVERLAY.cardIds(),
  here: () => _ATC_OVERLAY.here(),
  library: () => _ATC_OVERLAY.library(),
  libraryKnown: () => _ATC_OVERLAY.libraryKnown(),
  // A card's Clear history: its alerts' history, for every screen (kept by Easy Alerts & Popups)
  clearHistory: (ids) => _ATC_OVERLAY.clearHistory(ids),
  banners: () => _ATC_OVERLAY.banners(),
  popups: () => _ATC_OVERLAY.popups(),
  popup: (n) => _ATC_OVERLAY.popup(n),
  banner: (n) => _ATC_OVERLAY.banner(n),
  notifications: _ATC_NOTIFY,
  legacyFilterDef: _atcLegacyFilterDef,
  migrateConfig: _atcMigrateConfig,
  importAlertTickerState: _eacImportAlertTickerState,
  previewOverlay: (cfg, alert, hass, lang, sampleMsg) => _ATC_OVERLAY.preview(cfg, alert, hass, lang, sampleMsg),
  deviceName: () => _ATC_OVERLAY.deviceName(),
  defaultDeviceName: () => _ATC_OVERLAY.defaultDeviceName(),
  setDeviceName: (n) => _ATC_OVERLAY.setDeviceName(n),
  popupsIntegrationOn: () => _ATC_OVERLAY.integrationOn(),
  syncSend: (data) => _ATC_OVERLAY.syncSend(data),
  restoreOverlayRegs: () => _eacRestoreOverlayRegs(),
  nativeFlashThemes: _ATC_NATIVE_FLASH,
  themeAlertKeys: _ATC_THEME_ALERT_KEYS,
  themeLayoutKeys: _ATC_THEME_LAYOUT_KEYS,
  applyThemeStyles: _atcApplyThemeStyles,
  layoutFor: _atcLayoutFor,
  migrateLook: _atcMigrateLook,
  ownBadge: _atcOwnBadge,
  configSig: _atcConfigSig,
  historyKey: _atcHistoryKey,
  isCompanionCommand: _atcIsCompanionCommand,
  possibleEntities: _atcPossibleEntities,
  normRuleSet: _atcNormRuleSet,
  ruleSetDiagnostics: _atcRuleSetDiagnostics,
  scopeDef: _atcScopeDef,
  alertMatches: _atcAlertMatches,
  usesNotifications: _atcUsesNotifications,
  hassFor: _atcHassFor,
  isFilterAlert: _atcIsFilterAlert,
  filterEntities: _atcFilterEntities,
  attachRuleSets: _atcAttachRuleSets,
  lookupRuleSet: _atcLookupRuleSet,
  ruleFields: ATC_RULE_FIELDS,
  wakeReset: _atcWakeReset,
  wakeAt: () => _ATC_WAKE.at,
  notificationFields: ATC_NOTIFICATION_FIELDS,
  isNotificationSet: _atcIsNotificationSet,
  notifyDestinations: _atcNotifyDestinations,
  destinationName: _atcDestinationName,
  ruleOps: ATC_RULE_OPS,
});

// ---------------------------------------------------------------------------
// Global overlay / toast manager — singleton shared across all card instances.
// Two trigger paths:
//   1. Card-based (immediate): card calls _ATC_OVERLAY.showDirect() when it
//      detects a new alert while it is live in the DOM (same view).
//   2. Watcher (cross-view): a 2-second setInterval reads hass directly from
//      <home-assistant> so the overlay fires even when the card's view is not
//      currently mounted.  Deduplicated so both paths never double-fire.
// Every code path is wrapped in try/catch — any failure is silent.
// ---------------------------------------------------------------------------
/**
 * Editor preview channel (🔍 on a preset / theme). The editor publishes the alerts to
 * show in globalThis.__eacEditorPreview with the signature of the config it is
 * editing; the card whose config matches shows them (only while the dashboard is
 * being edited). Nothing goes into the card config, so nothing can be saved.
 */
function _atcConfigSig(cfg) {
  return JSON.stringify(cfg?.alerts || []) + "|" + JSON.stringify(cfg?.custom_themes || {});
}

/**
 * Test mode and editor previews apply only while an Easy Alert Card editor is open
 * (the editor counts itself in globalThis.__eacEditorsOpen and fires
 * "eac-editor-preview" when it opens or closes). Closing the card editor ends them,
 * even while the dashboard itself stays in edit mode.
 */
function _atcPreviewAllowed() {
  if (globalThis.__eacForceEditMode) return true; // tests
  return (globalThis.__eacEditorsOpen || 0) > 0 && _isEditMode();
}

function _isEditMode() {
  try {
    const ha = document.querySelector("home-assistant");
    if (!ha) return false;
    // Walk shadow DOM recursively looking for hui-root (HA structure varies by version)
    function _findHuiRoot(root, depth) {
      if (!root || depth > 6) return null;
      const el = root.querySelector("hui-root");
      if (el) return el;
      for (const tag of ["home-assistant-main", "partial-panel-resolver", "ha-panel-lovelace", "ha-drawer"]) {
        const child = root.querySelector(tag);
        if (child?.shadowRoot) {
          const found = _findHuiRoot(child.shadowRoot, depth + 1);
          if (found) return found;
        }
      }
      return null;
    }
    const huiRoot = _findHuiRoot(ha.shadowRoot, 0);
    return !!(huiRoot?._editMode);
  } catch (_) { return false; }
}

// Evaluates common HA template patterns directly from hass.states — no WebSocket needed.
// Module scope: used by the overlay, the card's navigate action and the rule engine.
// Supports: {{ state_attr('e','a') }}, {{ states('e') }}, {{ states.e.a }}.
// Returns the rendered string, or null if the template contains unsupported syntax.
function _evalTemplate(hass, tpl) {
  let r = tpl;
  r = r.replace(/\{\{\s*state_attr\s*\(\s*['"]([^'"]+)['"]\s*,\s*['"]([^'"]+)['"]\s*\)\s*\}\}/g, (_, e, a) => {
    const v = hass.states[e]?.attributes?.[a];
    return v != null ? String(v) : "";
  });
  r = r.replace(/\{\{\s*states\s*\(\s*['"]([^'"]+)['"]\s*\)\s*\}\}/g, (_, e) => {
    return _ovFmtState(hass, hass.states[e], null) || "";
  });
  r = r.replace(/\{\{\s*states\.([a-z0-9_]+)\.([a-z0-9_.]+)\s*\}\}/g, (_, e_prefix, rest) => {
    const parts = rest.split(".");
    const field = parts[0];
    const es = hass.states[e_prefix + "." + (field === "state" ? "" : "")];
    if (!es) return "";
    if (field === "state") return es.state;
    let v = es.attributes; for (const p of parts) v = v?.[p];
    return v != null ? String(v) : "";
  });
  if (/\{\{/.test(r) || /\{%/.test(r)) return null; // unsupported syntax remains
  return r.trim();
}

// #223 helper: parse a value as a timestamp. Accepts ISO 8601 strings and
// numeric unix epoch (ms if > 1e12, seconds otherwise). Returns ms-since-epoch
// or null if invalid. Lives at module scope so the rule engine (used by the card
// and the overlay) can reach it — moving it
// here fixes a v1.3.11 regression where the older/newer operators threw
// ReferenceError when used in extra conditions (#223 bug reported by @sciurius).
function _parseTimestamp(v) {
  if (v == null || v === "" || v === "unknown" || v === "unavailable") return null;
  const n = Number(v);
  if (!isNaN(n) && n > 0) return n > 1e12 ? n : n * 1000;
  const d = Date.parse(v);
  return isNaN(d) ? null : d;
}

// #224: timestamp operators (older / newer) depend on the current hass.states
// being fresh. When the browser tab was backgrounded, hass has stale cached
// state until the WebSocket reconnects and HA sends state_changed events —
// usually within 1-3 seconds. During that window, a timestamp sensor still
// reads its last-known-stale value, which naively evaluates as "older than N
// seconds" and causes a brief false-positive alert flash on tab wake.
//
// Fix: track the moment the tab becomes visible and suppress older/newer
// evaluations for the next 10 seconds, letting HA re-sync first. Initialized
// to Date.now() so the same guard protects the very first page load.
let _tsWakeAt = Date.now();
if (typeof document !== 'undefined' && typeof document.addEventListener === 'function') {
  try {
    document.addEventListener('visibilitychange', () => {
      if (document.visibilityState === 'visible') _tsWakeAt = Date.now();
    }, { passive: true });
  } catch (_) {}
}
function _inTimestampGrace() {
  return _tsWakeAt > 0 && (Date.now() - _tsWakeAt) < 10000;
}

const _ATC_OVERLAY = (() => {
  // ── DOM helpers ────────────────────────────────────────────────────────────
  let _root  = null;
  let _style = null;
  let _autoTimer = null;

  // Where the banner and popup go: inside <home-assistant>'s shadow root, like HA's own dialogs.
  // HA's camera player (and other parts) get their connection from <home-assistant> through Lit
  // context, which only answers elements inside it: under document.body a camera stays blank.
  // A shadow root doesn't see document styles, so it gets its own copy of ours.
  const _styledHosts = new WeakSet();
  function _host() {
    let host = null;
    try { host = document.querySelector("home-assistant")?.shadowRoot || null; } catch (_) {}
    if (!host) return document.body;
    if (_style && !_styledHosts.has(host)) {
      const c = document.createElement("style");
      c.id = "eac-overlay-style";
      c.textContent = _style.textContent;
      host.appendChild(c);
      _styledHosts.add(host);
    }
    return host;
  }

  function _ensureStyle() {
    if (_style) return;
    _style = document.createElement("style");
    _style.textContent = `
      #eac-overlay-root {
        position: fixed; left: 0; right: 0; z-index: 999999;
        pointer-events: none; padding: 12px 16px;
        display: flex; flex-direction: column; gap: 8px;
        box-sizing: border-box;
      }
      #eac-overlay-root[popover] {
        margin: 0; border: 0; background: transparent; color: inherit; overflow: visible;
        inset: auto; left: 0; right: 0; width: auto; height: auto; max-width: none; max-height: none;
      }
      #eac-overlay-root.eac-ov-top    { top: 0; }
      #eac-overlay-root.eac-ov-bottom { bottom: 0; }
      #eac-overlay-root.eac-ov-center { top: 50%; transform: translateY(-50%); }
      .eac-ov-h-left .eac-ov-toast  { margin-left: 0; margin-right: auto; }
      .eac-ov-h-right .eac-ov-toast { margin-left: auto; margin-right: 0; }
      .eac-ov-icon img { width: 26px; height: 26px; object-fit: contain; border-radius: 4px; display: block; }
      .eac-ov-toast.eac-ov-tap { cursor: pointer; }
      /* Banners that stay until acknowledged */
      .eac-ack-ctl { position: relative; z-index: 3; display: flex; align-items: center; gap: 6px; flex-shrink: 0; margin-left: auto; }
      .eac-ack-btn { border: 0; border-radius: 999px; padding: 8px 14px; font: inherit; font-size: 13px; font-weight: 600; cursor: pointer;
        color: #fff; background: rgba(255,255,255,.18); box-shadow: inset 0 0 0 1px rgba(255,255,255,.35); white-space: nowrap; }
      .eac-ack-btn:hover { background: rgba(255,255,255,.3); }
      .ead .eac-ack-btn { color: inherit; background: rgba(var(--c), .2); box-shadow: inset 0 0 0 1px rgba(var(--c), .55); }
      .ead .eac-ack-btn:hover { background: rgba(var(--c), .32); }
      .eac-ack-nav { border: 0; background: none; color: inherit; opacity: .7; font-size: 22px; line-height: 1; padding: 0 4px; cursor: pointer; }
      .eac-ack-nav:hover { opacity: 1; }
      /* While a critical banner waits to be acknowledged: glow and / or pulse (designs are clipped: inside edge) */
      @keyframes eac-ack-pulse { 0%, 100% { box-shadow: 0 0 0 2px rgba(255,23,68,.95), 0 0 10px 2px rgba(255,23,68,.45); }
        50% { box-shadow: 0 0 0 3px rgba(255,23,68,1), 0 0 30px 10px rgba(255,23,68,.75); } }
      @keyframes eac-ack-pulse-in { 0%, 100% { box-shadow: inset 0 0 0 2px rgba(255,23,68,.95), inset 0 0 12px rgba(255,23,68,.35); }
        50% { box-shadow: inset 0 0 0 3px rgba(255,23,68,1), inset 0 0 34px rgba(255,23,68,.65); } }
      .eac-ack-cue-glow, .eac-ack-cue-glow_pulse { box-shadow: 0 0 0 2px rgba(255,23,68,.95), 0 0 22px 6px rgba(255,23,68,.6) !important; }
      .eac-ack-cue-pulse { box-shadow: 0 0 0 2px rgba(255,23,68,.95) !important; }
      .eac-ack-cue-pulse, .eac-ack-cue-glow_pulse { animation: eac-ack-pulse 1.2s ease-in-out infinite !important; }
      .ead.eac-ack-cue-glow, .ead.eac-ack-cue-glow_pulse { box-shadow: inset 0 0 0 2px rgba(255,23,68,.95), inset 0 0 22px rgba(255,23,68,.5) !important; }
      .ead.eac-ack-cue-pulse { box-shadow: inset 0 0 0 2px rgba(255,23,68,.95) !important; }
      .ead.eac-ack-cue-pulse, .ead.eac-ack-cue-glow_pulse { animation: eac-ack-pulse-in 1.2s ease-in-out infinite !important; }
      @media (prefers-reduced-motion: reduce) { .eac-ack-cue-pulse, .eac-ack-cue-glow_pulse { animation: none !important; } }
      .eac-ov-toast {
        pointer-events: auto; position: relative;
        display: flex; align-items: center; gap: 12px;
        padding: 12px 16px; border-radius: 12px;
        box-shadow: 0 4px 24px rgba(0,0,0,.45);
        font-family: var(--paper-font-body1_-_font-family, sans-serif);
        font-size: 14px; color: #fff; max-width: 520px;
        margin: 0 auto; width: 100%; box-sizing: border-box;
        backdrop-filter: blur(6px);
        animation: eac-ov-slidein .3s cubic-bezier(.22,1,.36,1);
        overflow: hidden;
      }
      .eac-ov-toast.eac-ov-critical { background: linear-gradient(135deg,#b71c1c,#c62828); border-left: 4px solid #ff5252; }
      .eac-ov-toast.eac-ov-warning  { background: linear-gradient(135deg,#e65100,#ef6c00); border-left: 4px solid #ffab40; }
      .eac-ov-toast.eac-ov-info     { background: linear-gradient(135deg,#0d47a1,#1565c0); border-left: 4px solid #40c4ff; }
      .eac-ov-toast.eac-ov-ok       { background: linear-gradient(135deg,#1b5e20,#2e7d32); border-left: 4px solid #69f0ae; }
      .eac-ov-toast.eac-ov-style    { background: linear-gradient(135deg,#4a148c,#6a1b9a); border-left: 4px solid #ea80fc; }
      .eac-ov-toast.eac-ov-timer    { background: linear-gradient(135deg,#006064,#00838f); border-left: 4px solid #18ffff; }
      .eac-ov-icon  { font-size: 26px; flex-shrink: 0; line-height: 1; }
      .eac-ov-icon ha-icon { --mdc-icon-size: 26px; display: block; }
      .eac-ov-body  { flex: 1; min-width: 0; }
      .eac-ov-badge { font-size: 10px; opacity: .75; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 3px; }
      .eac-ov-msg   { font-weight: 500; line-height: 1.35; word-break: break-word; }
      .eac-ov-secondary { font-size: 12px; opacity: .7; margin-top: 3px; word-break: break-word; white-space: pre-line; }
      .eac-ov-close {
        flex-shrink: 0; background: none; border: none;
        color: rgba(255,255,255,.65); font-size: 18px;
        cursor: pointer; padding: 0 4px; line-height: 1;
      }
      .eac-ov-close:hover { color: #fff; }
      .eac-ov-counter {
        flex-shrink: 0; font-size: 11px; font-weight: 600;
        letter-spacing: 0.5px; opacity: 0.75; color: #fff;
        padding: 3px 8px; border-radius: 10px;
        background: rgba(255,255,255,0.12); font-variant-numeric: tabular-nums;
      }
      .eac-ov-bar {
        position: absolute; bottom: 0; left: 0; height: 3px;
        background: rgba(255,255,255,.45);
        animation: eac-ov-shrink linear forwards;
      }
      @keyframes eac-ov-slidein {
        from { opacity: 0; transform: translateY(-18px); }
        to   { opacity: 1; transform: translateY(0); }
      }
      .eac-ov-center .eac-ov-toast {
        animation: eac-ov-popin .3s cubic-bezier(.22,1,.36,1);
      }
      @keyframes eac-ov-popin {
        from { opacity: 0; transform: scale(0.88); }
        to   { opacity: 1; transform: scale(1); }
      }
      @keyframes eac-ov-shrink { from { width: 100%; } to { width: 0; } }
      @keyframes eac-ov-grow { from { width: 0; } to { width: 100%; } }
      /* The time-left bar: grows left to right, or shrinks right to left (the default); glow adds a soft light, a
         bright leading edge and a pulse */
      .eac-ov-bar.eac-bar-grow { animation-name: eac-ov-grow; }
      .eac-ov-bar.eac-bar-glow { height: 4px; border-radius: 0 3px 3px 0;
        box-shadow: 0 0 6px 1px var(--bc, rgba(255,255,255,.6)), 0 0 14px 2px var(--bc, rgba(255,255,255,.35));
        animation-name: eac-ov-shrink, eac-ov-barpulse; animation-timing-function: linear, ease-in-out;
        animation-iteration-count: 1, infinite; animation-fill-mode: forwards, none; }
      .eac-ov-bar.eac-bar-glow.eac-bar-grow { animation-name: eac-ov-grow, eac-ov-barpulse; }

      @keyframes eac-ov-barpulse { 0%, 100% { opacity: .75; filter: brightness(1); } 50% { opacity: 1; filter: brightness(1.45); } }
      @media (prefers-reduced-motion: reduce) { .eac-ov-bar.eac-bar-glow { animation-name: eac-ov-shrink; }
        .eac-ov-bar.eac-bar-glow.eac-bar-grow { animation-name: eac-ov-grow; } }

      /* Per-category ambient animations */
      .eac-ov-toast.eac-ov-critical {
        animation: eac-ov-slidein .3s cubic-bezier(.22,1,.36,1), eac-ov-pulse 1.8s ease-in-out infinite;
      }
      .eac-ov-center .eac-ov-toast.eac-ov-critical {
        animation: eac-ov-popin .3s cubic-bezier(.22,1,.36,1), eac-ov-pulse 1.8s ease-in-out infinite;
      }
      @keyframes eac-ov-pulse {
        0%,100% { box-shadow: 0 4px 24px rgba(0,0,0,.45), 0 0 0 0 rgba(255,82,82,.0); }
        50%      { box-shadow: 0 4px 32px rgba(0,0,0,.55), 0 0 18px 6px rgba(255,82,82,.35); }
      }
      .eac-ov-toast.eac-ov-warning {
        animation: eac-ov-slidein .3s cubic-bezier(.22,1,.36,1), eac-ov-glow-warn 2.2s ease-in-out infinite;
      }
      .eac-ov-center .eac-ov-toast.eac-ov-warning {
        animation: eac-ov-popin .3s cubic-bezier(.22,1,.36,1), eac-ov-glow-warn 2.2s ease-in-out infinite;
      }
      @keyframes eac-ov-glow-warn {
        0%,100% { box-shadow: 0 4px 24px rgba(0,0,0,.45); }
        50%      { box-shadow: 0 4px 28px rgba(0,0,0,.5), 0 0 14px 4px rgba(255,171,64,.3); }
      }
      .eac-ov-toast.eac-ov-style {
        animation: eac-ov-slidein .3s cubic-bezier(.22,1,.36,1), eac-ov-neon 2.5s ease-in-out infinite;
      }
      .eac-ov-center .eac-ov-toast.eac-ov-style {
        animation: eac-ov-popin .3s cubic-bezier(.22,1,.36,1), eac-ov-neon 2.5s ease-in-out infinite;
      }
      @keyframes eac-ov-neon {
        0%,100% { box-shadow: 0 4px 24px rgba(0,0,0,.45); }
        50%      { box-shadow: 0 4px 28px rgba(0,0,0,.5), 0 0 20px 6px rgba(234,128,252,.25); }
      }
      .eac-ov-toast.eac-ov-timer {
        animation: eac-ov-slidein .3s cubic-bezier(.22,1,.36,1), eac-ov-timer-ring 1.4s ease-in-out infinite;
      }
      .eac-ov-center .eac-ov-toast.eac-ov-timer {
        animation: eac-ov-popin .3s cubic-bezier(.22,1,.36,1), eac-ov-timer-ring 1.4s ease-in-out infinite;
      }
      @keyframes eac-ov-timer-ring {
        0%,100% { box-shadow: 0 4px 24px rgba(0,0,0,.45); }
        50%      { box-shadow: 0 4px 28px rgba(0,0,0,.5), 0 0 16px 5px rgba(24,255,255,.3); }
      }
      /* Card popup (overlay_content: card): any card, full screen by default */
      #eac-popup-root {
        position: fixed; inset: 0; z-index: 1000000; margin: 0; padding: 0; border: 0;
        width: 100vw; height: 100vh; max-width: none; max-height: none; overflow: hidden;
        background: transparent; color: var(--primary-text-color, #fff);
        display: flex; align-items: center; justify-content: center; box-sizing: border-box;
      }
      #eac-popup-root:not([open]) { display: none; }
      #eac-popup-root.eac-pp-nomodal { pointer-events: none; }
      #eac-popup-root.eac-pp-nomodal .eac-pp-panel { pointer-events: auto; }
      .eac-pp-head.eac-pp-tap { cursor: pointer; }
      .eac-pp-backdrop { position: absolute; inset: 0; background: rgba(0,0,0,.55); }
      .eac-pp-panel {
        position: relative; display: flex; flex-direction: column; box-sizing: border-box;
        max-width: 100vw; max-height: 100vh; overflow: hidden;
        background: var(--primary-background-color, #111); border-radius: var(--ha-card-border-radius, 12px);
        box-shadow: 0 8px 40px rgba(0,0,0,.6); animation: eac-ov-popin .25s cubic-bezier(.22,1,.36,1);
      }
      .eac-pp-panel.eac-pp-full { border-radius: 0; }
      .eac-pp-head {
        display: flex; align-items: center; gap: 12px; padding: 10px 14px; flex-shrink: 0;
        font-family: var(--paper-font-body1_-_font-family, sans-serif); font-size: 1.1rem; font-weight: 600;
        border-bottom: 1px solid var(--divider-color, rgba(255,255,255,.12));
      }
      .eac-pp-title { flex: 1; min-width: 0; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
      .eac-pp-close {
        margin-left: auto; flex-shrink: 0; width: 40px; height: 40px; border-radius: 50%; border: 0; cursor: pointer;
        font-size: 20px; line-height: 40px; color: inherit; background: var(--secondary-background-color, rgba(255,255,255,.1));
      }
      .eac-pp-close.eac-pp-float { position: absolute; top: 8px; right: 8px; z-index: 2; }
      .eac-pp-snooze {
        margin-left: auto; flex-shrink: 0; height: 36px; padding: 0 12px; border-radius: 18px; border: 0; cursor: pointer;
        font-size: 14px; color: inherit; background: var(--secondary-background-color, rgba(255,255,255,.1));
      }
      .eac-pp-head .eac-pp-snooze + .eac-pp-close { margin-left: 8px; }
      .eac-pp-snooze.eac-pp-float { position: absolute; top: 10px; right: 56px; z-index: 2; margin: 0; }
      .eac-pp-body { flex: 1; min-height: 0; overflow: auto; padding: 8px; box-sizing: border-box; }
      .eac-pp-body > * { display: block; }
      .eac-pp-panel.eac-pp-sizing { visibility: hidden; animation: none; }
      .eac-pp-error { padding: 16px; color: var(--error-color, #db4437); }
    `;
    document.head.appendChild(_style);
  }

  function _ensureRoot(pos) {
    if (!_root || !_root.isConnected) {
      if (!_root) { _root = document.createElement("div"); _root.id = "eac-overlay-root"; }
      _host().appendChild(_root);
    }
    const p = _ovPos(pos);
    _root.className = `eac-ov-${_ovVert(p)}${p.endsWith("-left") ? " eac-ov-h-left" : p.endsWith("-right") ? " eac-ov-h-right" : ""}`;
  }

  // Where a banner or popup sits: one of seven places (corners, top / bottom edge, centre)
  const _POS = ["top-left", "top", "top-right", "center", "bottom-left", "bottom", "bottom-right"];
  function _ovPos(p, dflt = "top") { const v = String(p || "").toLowerCase().replace(/_/g, "-"); return _POS.includes(v) ? v : dflt; }
  const _ovVert = (p) => (p === "center" ? "center" : p.startsWith("bottom") ? "bottom" : "top");
  /** Opens a page: a Home Assistant path (/lovelace/0) in this window, a web address in a new tab. */
  function _ovOpen(path) {
    const t = String(path || "").trim();
    if (!t) return;
    try {
      if (/^https?:\/\//i.test(t)) { window.open(t, "_blank", "noopener"); return; }
      const p = t.startsWith("/") ? t : `/${t}`;
      window.history.pushState(null, "", p);
      window.dispatchEvent(new CustomEvent("location-changed", { detail: { replace: false } }));
    } catch (_) {}
  }
  /** An image to show: a web or /local address, or an entity's picture (a camera snapshot, a media poster). */
  function _ovImage(hass, v) {
    const t = String(v || "").trim();
    if (!t) return null;
    if (/^[a-z_]+\.[\w]+$/i.test(t)) return hass?.states?.[t]?.attributes?.entity_picture || null;
    return /^(https?:\/\/|\/)/i.test(t) ? t : null;
  }

  // Space between the banner and the screen edge. overlay_safe_area (default on) adds the
  // insets the device reports (notch / status bar / home bar; 0 on other screens);
  // overlay_edge_offset adds fixed px on the edge the banner sits against (#240 upstream).
  function _applyEdges(cfg) {
    const safe = cfg.overlay_safe_area !== false;
    const off = Math.max(0, Math.min(300, Number(cfg.overlay_edge_offset) || 0));
    const p = _ovPos(cfg.overlay_position), pos = _ovVert(p);
    const ins = (side) => (safe ? `env(safe-area-inset-${side}, 0px)` : "0px");
    _root.style.paddingTop = `calc(12px + ${ins("top")}${pos === "top" ? ` + ${off}px` : ""})`;
    _root.style.paddingBottom = `calc(12px + ${ins("bottom")}${pos === "bottom" ? ` + ${off}px` : ""})`;
    _root.style.paddingLeft = `calc(16px + ${ins("left")}${p.endsWith("-left") ? ` + ${off}px` : ""})`;
    _root.style.paddingRight = `calc(16px + ${ins("right")}${p.endsWith("-right") ? ` + ${off}px` : ""})`;
  }

  // Editor previews show the banner above the open edit dialog: HA's dialogs can sit in
  // the browser's top layer, which no z-index beats, so the preview uses a popover.
  function _setTopLayer(on) {
    if (!_root || typeof _root.showPopover !== "function") return;
    try {
      if (on) {
        _root.setAttribute("popover", "manual");
        if (_root.matches(":popover-open")) _root.hidePopover();
        _root.showPopover();
      } else if (_root.hasAttribute("popover")) {
        if (_root.matches(":popover-open")) _root.hidePopover();
        _root.removeAttribute("popover");
      }
    } catch (_) {}
  }

  // ── Screen wake (roadmap Phase 2) ──────────────────────────────────────────
  // On Kiosk Satellite the page keeps running behind the screensaver and with the screen off,
  // so before showing it stops the screensaver and turns the screen on, then waits for the
  // screensaver to report it stopped (or 1.5 s). Its API returns promises that never reject.
  // overlay_wake: default on for a card popup, off for banners. Other devices: Home Assistant
  // sends the Companion app's commands (README); a sleeping Companion page can't wake itself.
  const _ks = () => (window.kioskSatellite?.platform === "kiosksatellite" ? window.kioskSatellite : null);
  const _wantsWake = (cfg) => !!_ks() && (cfg?.overlay_wake ?? (cfg?.overlay_content === "card" && !!cfg?.overlay_card));
  const _within = (p, ms) => Promise.race([Promise.resolve(p).catch(() => null), new Promise((r) => setTimeout(() => r(null), ms))]);
  async function _ksWake() {
    const ks = _ks();
    if (!ks) return;
    const st = await _within(ks.getKioskState?.(), 800);
    const saver = st ? !!st.screensaver?.active : true;   // unknown state: wake anyway
    const off = st ? st.screenOn === false : true;
    if (!saver && !off) return;                          // awake: nothing to do (no idle-timer reset)
    let stopped = null;
    if (saver) {
      stopped = new Promise((r) => {
        const done = () => { window.removeEventListener("kiosksatellite:screensaverstop", done); r(); };
        window.addEventListener("kiosksatellite:screensaverstop", done);
        setTimeout(done, 1500);
      });
      await _within(ks.stopScreensaver?.(), 1000);
    }
    if (off) await _within(ks.screenOn?.(), 1000);
    if (stopped) await stopped;
  }
  let _ksHeld = false;
  function _ksHold(on) {
    const ks = _ks();
    if (!ks || on === _ksHeld) return;
    _ksHeld = on;
    try { ks.setInteractionActive?.(on); } catch (_) {}
  }

  // ── Card popup (overlay_content: card) ─────────────────────────────────────
  // A full card (overlay_card, any type) instead of the banner. Built when it opens and removed
  // when it closes, so camera streams stop. While it is open it supersedes the page: watcher
  // banners from cards outside it don't paint (they show after it closes); Easy Alert Cards
  // inside it keep running, and their banners show above it.
  let _pp = null;          // { root, panel, body, el, sig, cfg, timer, hassPoll, hass, onClose }
  let _ppPendingPush = null; // the newest pushed banner that came while a popup was open
  // ── Banners that stay until acknowledged (Easy Alerts & Popups' acknowledge) ──────────────────────────────
  // They stack: one shows at a time, cycling every few seconds ("1 of 3"), critical first, then newest. Acknowledge
  // clears the one showing, on every screen. Other banners wait until the stack is empty (a critical one shows on top
  // for its time). While a critical one waits, the banner glows and/or pulses.
  let _ackStack = [], _ackCur = null, _ackTimer = null, _ackShowing = false, _ackPaused = false;
  let _ackCfg = { cycle: 3, cue: "glow_pulse" };
  let _bnPending = null;  // an ordinary banner waiting: {args, rank, until}
  let _curPush = null;    // the ordinary pushed banner on screen: {rank, until, id}
  const _ackSort = () => _ackStack.sort((a, b) => b.rank - a.rank || b.t - a.t);
  function _ackPut(it) {
    const i = _ackStack.findIndex((x) => x.id === it.id);
    if (i >= 0) _ackStack[i] = it; else _ackStack.push(it);
    _ackSort();
    const cur = _ackStack.find((x) => x.id === _ackCur);
    if (!cur || it.rank > cur.rank) _ackCur = it.id; // a more important one shows at once
    _ackRender();
  }
  function _ackDrop(id) {
    const n = _ackStack.length;
    _ackStack = _ackStack.filter((x) => x.id !== id);
    if (_ackStack.length === n) return false;
    if (_ackCur === id) _ackCur = _ackStack[0]?.id ?? null;
    _ackRender();
    return true;
  }
  function _ackDone(id) { // pressed Acknowledge on this screen
    const it = _ackStack.find((x) => x.id === id);
    if (it?.alertKey) { // an alert's banner: acknowledged = dismissed until the alert changes, on every screen
      const lsc = _getHass()?.states?.[it.alertKey.eid]?.last_changed || "";
      try { const dm = JSON.parse(localStorage.getItem("eac-dismissed") || "{}") || {}; dm[it.alertKey.key] = lsc; localStorage.setItem("eac-dismissed", JSON.stringify(dm)); _muteCache = null; } catch (_) {}
      const data = { action: "dismiss", key: it.alertKey.key, lsc, deviceId: _deviceId() };
      if (_eapOn) _eapSend({ type: `${_eapPfx}/sync`, data });
      try { window.dispatchEvent(new CustomEvent("eac-sync", { detail: { ...data, deviceId: "ack" } })); } catch (_) {}
      _ackDrop(id);
      return;
    }
    if (_eapOn) _eapSend({ type: `${_eapPfx}/closed`, popup_id: id, how: "acknowledged", device_id: _deviceId() });
    _ackDrop(id);
  }
  // An alert's banner waiting to be acknowledged goes when the alert changes (its entity's state changed)
  let _ackWatchT = null;
  function _ackWatch() {
    if (_ackWatchT) return;
    _ackWatchT = setInterval(() => {
      const items = _ackStack.filter((x) => x.alertKey);
      if (!items.length) { clearInterval(_ackWatchT); _ackWatchT = null; return; }
      const st = _getHass()?.states || {};
      for (const it of items) if (st[it.alertKey.eid] && st[it.alertKey.eid].last_changed !== it.alertKey.lsc) _ackDrop(it.id);
    }, 2000);
    try { _ackWatchT.unref?.(); } catch (_) {}
  }
  function _ackStep(d) {
    if (_ackStack.length < 2) return;
    const i = Math.max(0, _ackStack.findIndex((x) => x.id === _ackCur));
    _ackCur = _ackStack[(i + d + _ackStack.length) % _ackStack.length].id;
    _ackRender();
  }
  function _ackRender() {
    clearTimeout(_ackTimer); _ackTimer = null;
    if (!_ackStack.length) {
      if (_ackShowing) { _ackShowing = false; try { _root.innerHTML = ""; _root.style.display = "none"; _setTopLayer(false); } catch (_) {} }
      if (_bnPending && !_ackPaused) { const w = _bnPending; _bnPending = null; if (Date.now() < w.until) setTimeout(() => { try { _paint(...w.args); } catch (_) {} }, 200); }
      return;
    }
    if (_ackPaused) return; // a critical banner (or an editor preview) is on top for now
    const anyCrit = _ackStack.some((x) => x.rank >= 4);
    if (_ppOpen() && !anyCrit) { _ackShowing = false; return; } // waits behind the popup unless one is critical
    let i = _ackStack.findIndex((x) => x.id === _ackCur);
    if (i < 0) { i = 0; _ackCur = _ackStack[0].id; }
    const it = _ackStack[i];
    const [icon, cat, badge, msg, cfg0, theme, secondary, cameraUrl] = it.args;
    if (cfg0.__eadDesign && !_ead) { _eadLoad().then(() => _ackRender()); return; }
    const cfg = { ...cfg0, overlay_dismissible: false, overlay_duration: 0, overlay_tap: undefined };
    _ensureStyle();
    _ensureRoot(cfg.overlay_position);
    _applyEdges(cfg);
    clearTimeout(_autoTimer);
    const n = _ackStack.length;
    const { toast } = _buildToast(icon, cat, badge, msg, cfg, theme, secondary, cameraUrl, false, it.args[9], null, n > 1 ? `${i + 1} of ${n}` : "");
    const ctl = document.createElement("div");
    ctl.className = "eac-ack-ctl";
    ctl.innerHTML = (n > 1 ? `<button class="eac-ack-nav" data-d="-1" title="Previous">‹</button><button class="eac-ack-nav" data-d="1" title="Next">›</button>` : "") +
      `<button class="eac-ack-btn">Acknowledge</button>`;
    ctl.addEventListener("click", (e) => {
      e.stopPropagation();
      const b = e.target.closest("button");
      if (!b) return;
      if (b.classList.contains("eac-ack-btn")) _ackDone(it.id); else _ackStep(Number(b.dataset.d));
    });
    const bar = toast.querySelector(".eac-ov-bar");
    toast.insertBefore(ctl, bar || null);
    toast.classList.add("eac-ack");
    if (anyCrit && _ackCfg.cue !== "off") toast.classList.add(`eac-ack-cue-${_ackCfg.cue}`);
    _root.innerHTML = "";
    _root.style.display = "";
    _root.appendChild(toast);
    _setTopLayer(_ppOpen());
    _ackShowing = true;
    if (n > 1) _ackTimer = setTimeout(() => _ackStep(1), Math.max(1, Number(_ackCfg.cycle) || 3) * 1000);
  }
  /** The integration's list of banners waiting (in its hello): it's the truth after a reload or reconnect. */
  function _ackSync(list, hass) {
    const ids = new Set((list || []).map((m) => String(m.popup_id)));
    _ackStack = _ackStack.filter((x) => ids.has(x.id));
    for (const m of list || []) _onPush({ data: m }, true);
    if (!_ackStack.length) _ackRender();
  }
  let _ppPendingPopup = null; // a lower-priority popup that came while one was open
  let _ppRotDone = null;   // { cardId, keys } when the popup came from a rotation: closed = done
  let _paintingRotation = false;
  const _ppSize = (v, unit) => {
    if (v == null || v === "" || v === "full") return `100${unit}`;
    if (typeof v === "number" || /^\d+(\.\d+)?$/.test(String(v))) return `${Math.min(100, Number(v))}${unit}`;
    return /^\d+(\.\d+)?(px|vw|vh|%|rem|em)$/.test(String(v)) ? String(v) : `100${unit}`;
  };
  function _ppTitle(cfg, msg, hass) {
    const t = cfg.overlay_title;
    if (!t) return "";
    const time = (() => { try { return new Date().toLocaleTimeString(hass?.language || undefined, { hour: "numeric", minute: "2-digit" }); } catch (_) { return new Date().toLocaleTimeString(); } })();
    return String(t)
      .replace(/\{time\}/g, time)
      .replace(/\{(?:message|name)\}/g, String(msg ?? "").replace(/<[^>]*>/g, ""))
      .replace(/\{entity:([a-z0-9_]+\.[a-z0-9_]+)\}/gi, (_, id) => (hass?.states?.[id] ? _ovFmtState(hass, hass.states[id], null) : ""));
  }
  function _ppOpen() { return !!(_pp && _pp.root.isConnected && _pp.root.hasAttribute("open")); }
  /** True when `el` sits inside the open popup (walking out through shadow roots). */
  function _insidePopup(el) {
    if (!_pp || !el) return false;
    for (let n = el, hops = 0; n && hops < 200; hops++) {
      if (n === _pp.root) return true;
      n = n.parentNode || (n.host ?? null);
    }
    return false;
  }
  async function _ppMount(body, cardCfg, hass) {
    let el = null;
    if (_EAC_BODY.uses(cardCfg)) await _EAC_BODY.load(); // a popup that holds an Easy Alert Card
    try {
      if (customElements.get("hui-card")) {
        el = document.createElement("hui-card");
        el.preview = false;
        el.config = cardCfg;
        if (hass) el.hass = hass;
        if (typeof el.load === "function") el.load();
      } else if (typeof window.loadCardHelpers === "function") {
        const helpers = await window.loadCardHelpers();
        el = helpers.createCardElement(cardCfg);
        try { if (hass) el.hass = hass; } catch (_) {}
      }
    } catch (_) { el = null; }
    if (!el) {
      const d = document.createElement("div");
      d.className = "eac-pp-error";
      d.textContent = `Could not create card: ${String(cardCfg?.type || "unknown type")}`;
      body.replaceChildren(d);
      return null;
    }
    body.replaceChildren(el);
    return el;
  }
  // overlay_fit (default on): no scrolling, and no resizing on screen. Each camera picture gets
  // a fixed shape (aspect_ratio, fit_mode contain) before the card is built: the shape the card
  // learned from that camera before, else its snapshot's shape (when it loads within 0.7 s), else
  // 16:9. With every height known, the popup is sized while still hidden and then shown once.
  // Cameras and pictures grow with their width, so when the card is taller than the space the
  // popup gets narrower until it fits, which leaves room around it to tap outside. Cards that
  // don't get shorter when narrower (a list) keep the full width and scroll.
  const _CAM_RATIO_KEY = "eac-cam-ratio";
  const _camRatios = (() => { try { return JSON.parse(localStorage.getItem(_CAM_RATIO_KEY) || "{}") || {}; } catch (_) { return {}; } })();
  function _camRatioLearn(eid, w, h) {
    if (!eid || !(w > 0 && h > 0)) return;
    const r = Math.round((w / h) * 1000) / 1000;
    if (Math.abs((_camRatios[eid] || 0) - r) < 0.02) return;
    _camRatios[eid] = r;
    try { localStorage.setItem(_CAM_RATIO_KEY, JSON.stringify(_camRatios)); } catch (_) {}
    if (_eapOn) _eapSend({ type: `${_eapPfx}/shape`, entity_id: eid, ratio: r }); // for every device
  }
  /** Shapes from Easy Alerts & Popups (learned on any device). */
  function _camRatiosMerge(shapes) {
    let changed = false;
    for (const [eid, r] of Object.entries(shapes || {})) {
      if (eid.startsWith("camera.") && Number(r) > 0 && Math.abs((_camRatios[eid] || 0) - Number(r)) >= 0.02) { _camRatios[eid] = Number(r); changed = true; }
    }
    if (changed) try { localStorage.setItem(_CAM_RATIO_KEY, JSON.stringify(_camRatios)); } catch (_) {}
  }
  const _PP_PIC_TYPES = new Set(["picture-entity", "picture-glance"]);
  /** The picture cards in a card config (walks stacks, grids, conditionals). */
  function _ppPictures(node, out = []) {
    if (!node || typeof node !== "object") return out;
    if (Array.isArray(node)) { node.forEach((n) => _ppPictures(n, out)); return out; }
    if (_PP_PIC_TYPES.has(node.type)) {
      const eid = node.camera_image || (String(node.entity || "").startsWith("camera.") ? node.entity : "");
      if (eid && !node.aspect_ratio) out.push({ node, eid });
    }
    if (Array.isArray(node.cards)) _ppPictures(node.cards, out);
    if (node.card) _ppPictures(node.card, out);
    return out;
  }
  function _snapRatio(hass, eid, ms) {
    return new Promise((res) => {
      let done = false;
      const fin = (v) => { if (!done) { done = true; res(v); } };
      try {
        const pic = hass?.states?.[eid]?.attributes?.entity_picture;
        if (!pic) return fin(null);
        const img = new Image();
        img.onload = () => fin(img.naturalWidth > 0 && img.naturalHeight > 0 ? img.naturalWidth / img.naturalHeight : null);
        img.onerror = () => fin(null);
        img.src = typeof hass.hassUrl === "function" ? hass.hassUrl(pic) : pic;
        setTimeout(() => fin(null), ms);
      } catch (_) { fin(null); }
    });
  }
  /** A copy of the card config with a fixed shape on each camera picture. Returns the config
   *  at once when every shape is known (or can't be looked up), else a promise of it. */
  function _ppPrepCard(card, hass) {
    const cfg = JSON.parse(JSON.stringify(card));
    const pics = _ppPictures(cfg);
    const set = (p, r) => {
      p.node.aspect_ratio = `${Math.round((r > 0 ? r : 16 / 9) * 1000)}:1000`;
      if (!p.node.fit_mode) p.node.fit_mode = "contain";
    };
    const unknown = pics.filter((p) => !(_camRatios[p.eid] > 0) && hass?.states?.[p.eid]?.attributes?.entity_picture);
    pics.filter((p) => !unknown.includes(p)).forEach((p) => set(p, _camRatios[p.eid]));
    if (!unknown.length) return cfg;
    return Promise.all(unknown.map(async (p) => {
      const r = await _snapRatio(hass, p.eid, 700);
      if (r > 0) _camRatioLearn(p.eid, r * 1000, 1000);
      set(p, r);
    })).then(() => cfg);
  }
  /** After the streams start: remember each camera's real shape for next time (no resizing now). */
  function _ppLearnShapes(p) {
    let left = 0;
    const seen = [];
    const walk = (n, d = 0) => {
      if (!n || d > 40) return;
      if (n.localName === "ha-camera-stream") seen.push(n);
      for (const c of [...(n.shadowRoot?.children || []), ...(n.children || [])]) walk(c, d + 1);
    };
    try { walk(p.body); } catch (_) {}
    for (const cs of seen) {
      try {
        const eid = cs.stateObj?.entity_id;
        let sz = cs.pictureSize;
        if (!sz) {
          const v = cs.shadowRoot?.querySelector("video"), im = cs.shadowRoot?.querySelector("img");
          if (v?.videoWidth) sz = { width: v.videoWidth, height: v.videoHeight };
          else if (im?.naturalWidth) sz = { width: im.naturalWidth, height: im.naturalHeight };
        }
        if (sz?.width > 0) _camRatioLearn(eid, sz.width, sz.height);
        else left++;
      } catch (_) { left++; }
    }
    return left; // cameras whose picture hasn't started yet
  }
  /** Panel width (px) that fits the card, or null for the full requested width. The card's
   *  height is taken to follow its width (height / width stays the same). */
  function _ppFitWidth({ availH, contentH, innerW, chromeW, fullW, minW = 240 }) {
    if (!(availH > 0 && contentH > 0 && innerW > 0 && fullW > 0)) return null;
    const px = Math.max(minW, Math.floor(innerW * (availH / contentH) + chromeW));
    return px >= fullW ? null : px;
  }
  /** One sizing step; true when nothing changed. */
  function _ppFitStep(p) {
    const panel = p.panel, body = p.body;
    const head = panel.querySelector(".eac-pp-head");
    const cs = getComputedStyle(body);
    const padV = (parseFloat(cs.paddingTop) || 0) + (parseFloat(cs.paddingBottom) || 0);
    const padH = (parseFloat(cs.paddingLeft) || 0) + (parseFloat(cs.paddingRight) || 0);
    const panelH = panel.style.height ? panel.clientHeight : (parseFloat(getComputedStyle(panel).maxHeight) || window.innerHeight);
    const availH = panelH - (head ? head.offsetHeight : 0) - padV;
    const contentH = p.el.offsetHeight;
    const innerW = body.clientWidth - padH;
    if (!(contentH > 0 && innerW > 0)) return false;
    if (p.fitPrev && innerW < p.fitPrev.w * 0.95 && contentH > p.fitPrev.h * 0.98) {
      p.fitOff = true; panel.style.width = p.fitW0; return true; // doesn't scale: full width, scroll
    }
    const px = _ppFitWidth({ availH, contentH, innerW, chromeW: panel.offsetWidth - innerW, fullW: p.fitFullW });
    const cur = panel.offsetWidth;
    let want = px == null ? p.fitFullW : px;
    // Still taller than the room (parts that don't scale, like a row of buttons, make the estimate fall a little
    // short): narrow by at least what's left over, until it fits.
    if (contentH > availH + 1 && want > cur - 2) want = cur - Math.max(2, Math.ceil(((contentH - availH) * innerW) / contentH) + 2);
    want = Math.max(240, want);
    if (Math.abs(want - cur) < 3 && (contentH <= availH + 1 || want === 240)) return true;
    if (want === cur) return true;
    p.fitPrev = { w: innerW, h: contentH };
    panel.style.width = want >= p.fitFullW ? p.fitW0 : `${want}px`;
    return false;
  }
  /** Sizes the hidden popup (a few frames, at most 1.5 s), then shows it. */
  /** True when every card inside has been drawn (on a slow tablet a camera card can take a second or two:
   *  measured before that, the popup would look short and get the full width). */
  function _ppCardsReady(root) {
    let ready = true, n = 0;
    const walk = (x, d = 0) => {
      if (!x || !ready || d > 60 || ++n > 4000) return;
      if (x.localName === "hui-card" && !x.hidden) {
        const c = x.firstElementChild;
        if (!c || !(c.offsetHeight > 0)) { ready = false; return; }
      }
      for (const k of [...(x.shadowRoot?.children || []), ...(x.children || [])]) walk(k, d + 1);
    };
    try { walk(root); } catch (_) {}
    return ready;
  }
  /** Sizes the hidden popup once all its cards are drawn (at most 3 s), then shows it. If its cards still change
   *  size afterwards (a late camera, a turned phone), it's sized again. */
  function _ppFitAndShow(p, fit) {
    const show = () => { if (_pp === p) p.panel.classList.remove("eac-pp-sizing"); };
    if (!fit || !p.el) { show(); return; }
    p.fitW0 = p.panel.style.width;
    p.fitFullW = p.panel.offsetWidth;
    const t0 = Date.now();
    let stable = 0, lastH = -1;
    const step = () => {
      if (_pp !== p) return;
      let ok = false;
      try { ok = p.fitOff || _ppFitStep(p); } catch (_) { ok = true; }
      const h = p.el.offsetHeight;
      stable = ok && h > 0 && Math.abs(h - lastH) < 2 && _ppCardsReady(p.body) ? stable + 1 : 0;
      lastH = h;
      if (stable >= 3 || Date.now() - t0 > 3000) { show(); watch(); return; }
      requestAnimationFrame(step);
    };
    requestAnimationFrame(step);
    // After it shows: size again only when its cards really change size (not every frame)
    let refit = null;
    const fitAgain = () => {
      if (_pp !== p) return;
      p.fitOff = false; p.fitPrev = null;
      try { p.panel.style.width = p.fitW0; p.fitFullW = p.panel.offsetWidth; } catch (_) {}
      let n = 0;
      const again = () => { if (_pp === p && !(_ppFitStep(p) || ++n > 8)) requestAnimationFrame(again); };
      requestAnimationFrame(again);
    };
    const watch = () => {
      try {
        let base = p.el.offsetHeight, w = p.panel.offsetWidth;
        p.fitRo = new ResizeObserver(() => {
          const h = p.el.offsetHeight, pw = p.panel.offsetWidth;
          if (pw !== w) { w = pw; base = h; return; }          // our own resize
          if (Math.abs(h - base) < Math.max(8, base * 0.05)) return;
          base = h;
          clearTimeout(refit); refit = setTimeout(fitAgain, 120);
        });
        p.fitRo.observe(p.el);
      } catch (_) {}
    };
    p.fitOnResize = fitAgain; // a turned phone or a resized window
    window.addEventListener("resize", p.fitOnResize);
  }
  function _ppArmTimer() {
    if (!_pp) return;
    clearTimeout(_pp.timer);
    const d = _pp.cfg.overlay_duration != null ? Number(_pp.cfg.overlay_duration) : 30; // 0 = until closed
    if (d > 0) _pp.timer = setTimeout(() => _ppClose("timer"), d * 1000);
  }
  function _ppClose(how = "other") {
    if (!_pp) return;
    const replacing = how === "replaced";
    const p = _pp;
    // Easy Alerts & Popups: say how it was closed (its easy_alert_popups_closed event; close everywhere if asked)
    if (p.cfg?.__eapId && how !== "snooze") _eapSend({ type: `${_eapPfx}/closed`, popup_id: p.cfg.__eapId, how, device_id: _deviceId() });
    clearTimeout(p.timer); clearInterval(p.hassPoll);
    try { _ppLearnShapes(p); clearInterval(p.learnT1); p.fitRo?.disconnect(); window.removeEventListener("resize", p.fitOnResize); } catch (_) {}
    try { document.removeEventListener("keydown", p.onKey, true); } catch (_) {}
    try { if (p.root.matches?.(":popover-open")) p.root.hidePopover(); } catch (_) {}
    p.root.removeAttribute("open");
    p.body.replaceChildren(); // removes the card: streams stop
    _pp = null;
    _ksHold(false);
    if (_ppRotDone) { // a popup from a rotation stays closed until its alerts clear
      const done = _rotDone.get(_ppRotDone.cardId) || new Set();
      _ppRotDone.keys.forEach((k) => done.add(k));
      _rotDone.set(_ppRotDone.cardId, done);
      _ppRotDone = null;
    }
    try { p.root.remove(); } catch (_) {}
    if (!replacing && _ppPendingPopup) { // a lower-priority popup waited: show it now, if still in time
      const w = _ppPendingPopup; _ppPendingPopup = null;
      if (Date.now() < w.until) setTimeout(() => { try { if (!_ppOpen()) _ppShow(...w.args); } catch (_) {} }, 300);
    }
    if (!replacing && _ackStack.length) setTimeout(_ackRender, 300); // banners waiting to be acknowledged come back
    if (!replacing && _ppPendingPush) { // a pushed banner waited behind the popup: show it now (or, if a waiting
      const a = _ppPendingPush; _ppPendingPush = null; // popup opens first, it waits again behind that one)
      setTimeout(() => { try { _paint(...a); } catch (_) {} }, 350);
    }
  }
  function _ppShow(cfg, msg, hass, cat = "info", force = false) {
    _ensureStyle();
    hass = hass || _getHass();
    const rank = _PRIO_RANK[cat] ?? 2;
    const sig = JSON.stringify(cfg.overlay_card) + "|" + [cfg.overlay_title, cfg.overlay_width, cfg.overlay_height,
      cfg.overlay_modal, cfg.overlay_popup_position, cfg.overlay_popup_margin, cfg.overlay_tap,
      cfg.overlay_close_button, cfg.overlay_tap_outside, cfg.overlay_dismissible, cfg.overlay_duration, cfg.overlay_hold_screensaver, cfg.overlay_fit].join("|");
    if (_ppOpen() && _pp.sig === sig) { // the same popup: keep it (and its streams), refresh the title
      const tEl = _pp.panel.querySelector(".eac-pp-title");
      if (tEl) tEl.textContent = _ppTitle(cfg, msg, hass);
      if (cfg.__eapId) _pp.cfg = { ..._pp.cfg, __eapId: cfg.__eapId }; // the newest send's id (close everywhere)
      _ppArmTimer(); // triggered again: its time starts over
      return;
    }
    // A different popup replaces it, unless the open one has a higher priority: then this one waits and shows
    // when that one closes (if it hasn't expired by then). Only the most important waiting one is kept.
    if (_ppOpen() && !force && rank < (_pp.rank ?? 2)) {
      const d = cfg.overlay_duration != null ? Number(cfg.overlay_duration) : 30;
      if (!_ppPendingPopup || rank >= _ppPendingPopup.rank) {
        _ppPendingPopup = { args: [cfg, msg, hass, cat], rank, until: d > 0 ? Date.now() + d * 1000 : Infinity };
      }
      return;
    }
    if (_pp) _ppClose("replaced"); // a different popup replaces it (newest wins)
    // From a rotation: its slides count as shown once the popup is closed.
    const fromRot = _paintingRotation && _rotation ? { cardId: _rotation.cardId, keys: _rotation.items.map((x) => x.dedupeKey) } : null;
    // Supersede: a page banner on screen closes now, without marking it shown.
    _stopRotation();
    try { clearTimeout(_autoTimer); if (_root) _root.style.display = "none"; } catch (_) {}
    _currentWatcherAlert = null;
    const dismissible = cfg.overlay_dismissible !== false;
    const root = document.createElement("div");
    root.id = "eac-popup-root";
    const w = _ppSize(cfg.overlay_width, "vw");
    const h = cfg.overlay_height == null || cfg.overlay_height === "" ? "" : _ppSize(cfg.overlay_height, "vh"); // "" = as tall as the card
    const full = w === "100vw" && h === "100vh";
    const title = _ppTitle(cfg, msg, hass);
    const modal = cfg.overlay_modal !== false; // false: no backdrop, the page underneath stays usable (a toast)
    // Its own place (pushed popups; a card's overlay_position is the banners' setting)
    const ppos = _ovPos(cfg.overlay_popup_position, "center");
    if (!modal) root.className = "eac-pp-nomodal";
    if (ppos !== "center") { // placed against an edge or in a corner, the edge margin away
      const v = _ovVert(ppos), m = Math.max(0, Math.min(300, Number(cfg.overlay_popup_margin ?? 16) || 0));
      root.style.alignItems = v === "top" ? "flex-start" : "flex-end";
      root.style.justifyContent = ppos.endsWith("-left") ? "flex-start" : ppos.endsWith("-right") ? "flex-end" : "center";
      root.style.padding = `calc(${m}px + env(safe-area-inset-top, 0px)) calc(${m}px + env(safe-area-inset-right, 0px)) calc(${m}px + env(safe-area-inset-bottom, 0px)) calc(${m}px + env(safe-area-inset-left, 0px))`;
    }
    root.innerHTML = (modal ? `<div class="eac-pp-backdrop"></div>` : "") + `<div class="eac-pp-panel eac-pp-sizing${full ? " eac-pp-full" : ""}" role="dialog" aria-modal="${modal}">` +
      (title ? `<div class="eac-pp-head"><span class="eac-pp-title"></span></div>` : "") +
      `<div class="eac-pp-body"></div></div>`;
    const panel = root.querySelector(".eac-pp-panel");
    panel.style.width = w; panel.style.maxWidth = w; if (h) panel.style.height = h;
    if (ppos !== "center") { const m = Number(cfg.overlay_popup_margin ?? 16) || 0; panel.style.maxWidth = `min(${w}, calc(100vw - ${2 * m}px))`; panel.style.maxHeight = `calc(100vh - ${2 * m}px)`; }
    if (title) panel.querySelector(".eac-pp-title").textContent = title;
    if (cfg.__eapSnooze?.key) { // Easy Alerts & Popups: mute this popup for a while, on every screen
      const z = document.createElement("button");
      z.className = "eac-pp-snooze" + (title ? "" : " eac-pp-float eac-pp-float2");
      const mins = Number(cfg.__eapSnooze.minutes) || 30;
      z.title = `Don't show this again for ${mins} min`;
      z.textContent = `💤 ${mins >= 60 && mins % 60 === 0 ? `${mins / 60} h` : `${mins} min`}`;
      z.addEventListener("click", (e) => {
        e.stopPropagation();
        _eapSend({ type: `${_eapPfx}/snooze`, key: cfg.__eapSnooze.key, minutes: mins, popup_id: cfg.__eapId || "", device_id: _deviceId() });
        _ppClose("snooze");
      });
      (title ? panel.querySelector(".eac-pp-head") : panel).appendChild(z);
    }
    if (dismissible && cfg.overlay_close_button !== false) {
      const b = document.createElement("button");
      b.className = "eac-pp-close" + (title ? "" : " eac-pp-float");
      b.title = "Close"; b.textContent = "✕";
      b.addEventListener("click", (e) => { e.stopPropagation(); _ppClose("button"); });
      (title ? panel.querySelector(".eac-pp-head") : panel).appendChild(b);
    }
    if (modal && dismissible && cfg.overlay_tap_outside !== false) {
      root.querySelector(".eac-pp-backdrop").addEventListener("click", () => _ppClose("tap_outside"));
    }
    if (cfg.overlay_tap && title) { // tapping the title bar opens a page
      const hd = panel.querySelector(".eac-pp-head");
      hd.classList.add("eac-pp-tap");
      hd.addEventListener("click", (e) => { if (e.target.closest?.("button")) return; _ppClose("tap"); _ovOpen(cfg.overlay_tap); });
    }
    const body = root.querySelector(".eac-pp-body");
    _host().appendChild(root);
    root.setAttribute("open", "");
    if (typeof root.showPopover === "function") { try { root.setAttribute("popover", "manual"); root.showPopover(); } catch (_) {} }
    _pp = { root, panel, body, el: null, sig, cfg, timer: null, hassPoll: null, hass, rank };
    _ppRotDone = fromRot;
    if (cfg.overlay_hold_screensaver !== false) _ksHold(true); // Kiosk Satellite: no screensaver over it
    // Touching the popup restarts its timer; Escape closes it.
    for (const ev of ["pointerdown", "keydown", "wheel"]) panel.addEventListener(ev, () => _ppArmTimer(), { passive: true });
    _pp.onKey = (e) => { if (e.key === "Escape" && dismissible && _ppOpen()) { e.stopPropagation(); _ppClose("escape"); } };
    document.addEventListener("keydown", _pp.onKey, true);
    _ppArmTimer();
    const mine = _pp;
    const fit = cfg.overlay_fit !== false;
    const mounted = (el) => {
      if (_pp !== mine) return;
      mine.el = el;
      _ppFitAndShow(mine, fit);
      // Learn each camera's real shape as soon as its picture starts (every 1.5 s, for 30 s)
      let n = 0;
      mine.learnT1 = setInterval(() => {
        if (_pp !== mine || ++n > 20 || (_ppLearnShapes(mine) === 0 && n > 1)) clearInterval(mine.learnT1);
      }, 1500);
    };
    const mount = (cardCfg) => (_pp === mine ? _ppMount(body, cardCfg, mine.hass || hass).then(mounted) : null);
    let prepped;
    try { prepped = fit ? _ppPrepCard(cfg.overlay_card, hass) : JSON.parse(JSON.stringify(cfg.overlay_card)); }
    catch (_) { prepped = JSON.parse(JSON.stringify(cfg.overlay_card)); }
    if (prepped && typeof prepped.then === "function") prepped.catch(() => JSON.parse(JSON.stringify(cfg.overlay_card))).then(mount);
    else mount(prepped); // no lookup needed: built now
    // Live states for the card: the page's hass, as soon as it changes.
    if (_ackStack.length) { _ackShowing = false; setTimeout(_ackRender, 0); } // a critical one stays over the popup
    _pp.hassPoll = setInterval(() => {
      if (_pp !== mine) return;
      const nh = _getHass();
      if (nh && nh !== mine.hass) { mine.hass = nh; try { if (mine.el) mine.el.hass = nh; } catch (_) {} }
    }, 250);
  }

  /** Paints the banner or popup; on Kiosk Satellite, wakes the screen first when asked to. */
  function _paint(...args) {
    const cfg = args[4] || {};
    if (cfg.__eacAlertPopup && !cfg.__eacInside) { // an alert shown as a library popup
      const msg = String(args[3] || "").replace(/<[^>]*>/g, "");
      try { _onPush({ data: { message: msg, ...cfg.__eacAlertPopup } }, true); } catch (_) {}
      return;
    }
    if (cfg.__eacAckAlert && !cfg.__eacInside) { // an alert whose banner style stays until acknowledged
      const lsc = (args[9] || _getHass())?.states?.[cfg.__eacAckAlert.eid]?.last_changed || "";
      _ackPut({ id: cfg.__eacAckAlert.id, args, rank: _PRIO_RANK[args[1]] ?? 2, t: Date.now(), alertKey: { ...cfg.__eacAckAlert, lsc } });
      _ackWatch();
      return;
    }
    if (cfg.__eadDesign && !_ead) { _eadLoad().then(() => { try { _paint(...args); } catch (_) {} }); return; }
    if (_wantsWake(cfg) && !cfg.__eacWoken) {
      const a = args.slice(); a[4] = { ...cfg, __eacWoken: true };
      _ksWake().then(() => { try { _paintNow(...a); } catch (_) {} });
      return;
    }
    return _paintNow(...args);
  }

  function _paintNow(icon, cat, badge, msg, cfg, theme, secondary, cameraUrl, cameraLive, camHass, camState, counterText) {
    if (cfg?.overlay_content === "card" && cfg.overlay_card && typeof cfg.overlay_card === "object" && !cfg.__eacInside) {
      _ppShow(cfg, msg, camHass, cat);
      return;
    }
    // Supersede: while a popup is open, only banners from cards inside it (or editor previews) paint.
    // A card's own banners show again after it closes (the watcher checks again); a pushed one is
    // sent once, so the newest waits here and shows when the popup closes.
    // A critical banner doesn't wait: it shows over the popup at once.
    if (_ppOpen() && !cfg?.__eacInside && cat !== "critical") {
      if (cfg?.__eacPush) _ppPendingPush = [icon, cat, badge, msg, cfg, theme, secondary, cameraUrl, cameraLive, camHass, camState, counterText];
      return;
    }
    const args = [icon, cat, badge, msg, cfg, theme, secondary, cameraUrl, cameraLive, camHass, camState, counterText];
    const rank = _PRIO_RANK[cat] ?? 2, dur = cfg.overlay_duration != null ? Number(cfg.overlay_duration) : 8;
    const wait = () => { // keep the most important (then newest) waiting banner, for as long as it would have shown
      if (!_bnPending || rank >= _bnPending.rank) _bnPending = { args, rank, until: dur > 0 ? Date.now() + dur * 1000 : Infinity };
    };
    if (_ackStack.length && !cfg?.__eacInside) { // banners waiting to be acknowledged come first
      if (cat !== "critical") { wait(); return; }
    }
    // Between ordinary pushed banners: a newer one replaces the one showing, unless that one is more important
    if (cfg?.__eacPush && !cfg?.__eacInside && _curPush && Date.now() < _curPush.until && rank < _curPush.rank && _root?.style.display !== "none") { wait(); return; }
    if (_ackShowing) { _ackPaused = true; _ackShowing = false; clearTimeout(_ackTimer); } // on top of the stack for now
    _curPush = cfg?.__eacPush ? { rank, until: dur > 0 ? Date.now() + dur * 1000 : Infinity, id: cfg.__eapId } : null;
    _ensureStyle();
    _ensureRoot(cfg.overlay_position);
    _setTopLayer(false);
    _applyEdges(cfg);
    clearTimeout(_autoTimer);
    _root.innerHTML = "";
    const { toast, duration } = _buildToast(icon, cat, badge, msg, cfg, theme, secondary, cameraUrl, cameraLive, camHass, camState, counterText);
    _root.style.display = "";
    _root.appendChild(toast);
    if (_ppOpen()) _setTopLayer(true); // shown after the popup, so it stacks above it
    if (duration > 0) _autoTimer = setTimeout(_hide, duration * 1000);
  }

  /** The time-left bar: cfg.overlay_timebar grow (left to right, the default) | shrink (right to left) | off;
   *  with the glow and pulse unless cfg.overlay_timebar_glow is false. color: a CSS colour, or "" for the default. */
  function _timeBar(duration, color, cfg) {
    if ((cfg.overlay_timebar || "") === "off") return null;
    const glow = cfg.overlay_timebar_glow !== false;
    const bar = document.createElement("div");
    bar.className = "eac-ov-bar" + (cfg.overlay_timebar !== "shrink" ? " eac-bar-grow" : "") + (glow ? " eac-bar-glow" : "");
    bar.style.animationDuration = glow ? `${duration}s, 1.4s` : `${duration}s`;
    if (cfg.__eacStatic) bar.style.animationIterationCount = glow ? "infinite, infinite" : "infinite"; // a preview: loops
    if (color) { bar.style.background = color; bar.style.setProperty("--bc", color); }
    return bar;
  }

  /** A banner in one of the animated designs (easy-alert-designs.js, already loaded). */
  function _buildDesignToast(icon, cat, badge, msg, cfg, theme, secondary, cameraUrl, cameraLive, camHass, camState, counterText) {
    const duration = cfg.overlay_duration != null ? Number(cfg.overlay_duration) : 8;
    const dismissible = cfg.overlay_dismissible !== false;
    _eadStyle();
    const meta = THEME_META[theme] || {};
    const toast = _ead.designToast({ id: cfg.__eadDesign, icon: cfg.__eadIconSet ? icon : "", themeIcon: meta.icon, rgb: _hexRgb(meta.color),
      msg, secondary, badge, cat, value: cfg.__eadValue, animate: cfg.__eadAnimate, flow: cfg.__eadFlow, dismissible, counter: counterText,
      light: (camHass || _getHass())?.themes?.darkMode === false });
    const closeBtn = toast.querySelector(".eac-ov-close");
    if (closeBtn && !cfg.__eacStatic) closeBtn.addEventListener("click", (e) => { e.stopPropagation(); _hide(); });
    if (dismissible && duration > 0) {
      const bar = _timeBar(duration, "rgb(var(--c))", cfg);
      if (bar) toast.appendChild(bar);
    }
    const scale = parseFloat(cfg.overlay_scale) || 1;
    if (scale !== 1) toast.style.zoom = String(scale);
    const pic = cameraUrl || (cameraLive && camState ? camState.attributes?.entity_picture : null);
    if (pic) { // a picture (a snapshot, a poster) under the words
      const img = document.createElement("img"); img.className = "ead-img"; img.src = pic; img.onerror = () => img.remove();
      toast.querySelector(".ead-tx")?.appendChild(img);
    }
    if (cfg.overlay_banner_width != null && cfg.overlay_banner_width !== "") {
      const raw = String(cfg.overlay_banner_width).trim();
      const bw = /^\d+(\.\d+)?$/.test(raw) ? `${raw}px` : /^\d+(\.\d+)?(px|vw|%|rem|em)$/.test(raw) ? raw : "520px";
      toast.style.maxWidth = `min(${bw}, calc(100vw - 24px))`;
    }
    if (cfg.overlay_tap && !cfg.__eacStatic) {
      toast.classList.add("eac-ov-tap");
      toast.addEventListener("click", (e) => { if (e.target.closest?.(".eac-ov-close")) return; _hide(); _ovOpen(cfg.overlay_tap); });
    }
    return { toast, duration };
  }

  /** The banner itself (a .eac-ov-toast element), as _paintNow shows it; also drawn by the banner library's
   *  gallery and editor on the Easy Alerts & Popups page (cfg.__eacStatic: no close or tap handlers). */
  function _buildToast(icon, cat, badge, msg, cfg, theme, secondary, cameraUrl, cameraLive, camHass, camState, counterText) {
    if (cfg.__eadDesign && _ead?.DESIGNS?.[cfg.__eadDesign]) return _buildDesignToast(icon, cat, badge, msg, cfg, theme, secondary, cameraUrl, cameraLive, camHass, camState, counterText);
    const duration = cfg.overlay_duration != null ? Number(cfg.overlay_duration) : 8;
    // #221: when the user wants the banner to stay (e.g. dashboards shared with
    // casual users), suppress BOTH the close button and the auto-hide timer.
    const dismissible = cfg.overlay_dismissible !== false;
    const safeCat   = ["critical","warning","info","ok","style","timer"].includes(cat) ? cat : "info";
    const themeMeta = THEME_META[theme] || {};
    const themeColor = themeMeta.color || null;
    const themeBg    = themeMeta.bg    || null;
    const toast    = document.createElement("div");
    toast.className = `eac-ov-toast eac-ov-${safeCat}`;
    if (themeBg)    toast.style.background    = themeBg;
    if (themeColor) toast.style.borderLeftColor = themeColor;
    const showBar = dismissible && duration > 0;
    toast.innerHTML =
      `<span class="eac-ov-icon">${icon}</span>` +
      `<div class="eac-ov-body">` +
        (badge ? `<div class="eac-ov-badge">${badge}</div>` : "") +
        `<div class="eac-ov-msg">${msg}</div>` +
        (secondary ? `<div class="eac-ov-secondary">${secondary}</div>` : "") +
      `</div>` +
      (counterText ? `<span class="eac-ov-counter">${counterText}</span>` : "") +
      (dismissible ? `<button class="eac-ov-close" title="Dismiss">✕</button>` : "") +
      "";
    if (showBar) { const bar = _timeBar(duration, themeColor || "", cfg); if (bar) toast.appendChild(bar); }
    const closeBtn = toast.querySelector(".eac-ov-close");
    if (closeBtn && !cfg.__eacStatic) closeBtn.addEventListener("click", e => { e.stopPropagation(); _hide(); });
    // Camera snapshot or live stream — restructure toast to column layout (image added after scale)
    if (cameraUrl || (cameraLive && camHass && camState)) {
      toast.style.flexDirection = "column";
      toast.style.alignItems    = "stretch";
      const header = document.createElement("div");
      header.style.cssText = "display:flex;align-items:center;gap:12px;width:100%;";
      const bar = toast.querySelector(".eac-ov-bar");
      Array.from(toast.childNodes).forEach(n => { if (n !== bar) header.appendChild(n); });
      toast.insertBefore(header, bar || null);
    }
    const scale = parseFloat(cfg.overlay_scale) || 1;
    if (scale !== 1) {
      toast.style.fontSize     = (14 * scale) + 'px';
      toast.style.padding      = `${12 * scale}px ${16 * scale}px`;
      toast.style.gap          = (12 * scale) + 'px';
      toast.style.borderRadius = (12 * scale) + 'px';
      toast.style.maxWidth     = Math.min(520 * scale, window.innerWidth - 24) + 'px';
      toast.style.overflow     = 'visible';
      const iconEl = toast.querySelector('.eac-ov-icon');
      if (iconEl) {
        iconEl.style.fontSize = (26 * scale) + 'px';
        const haIcon = iconEl.querySelector('ha-icon');
        if (haIcon) haIcon.style.setProperty('--mdc-icon-size', (26 * scale) + 'px');
      }
      const closeEl = toast.querySelector('.eac-ov-close');
      if (closeEl) closeEl.style.fontSize = (18 * scale) + 'px';
      const counterEl = toast.querySelector('.eac-ov-counter');
      if (counterEl) {
        counterEl.style.fontSize = (11 * scale) + 'px';
        counterEl.style.padding = `${3 * scale}px ${8 * scale}px`;
      }
    }
    // Add camera (snapshot or live stream) AFTER scale so dimensions are proportional
    if (cameraLive && camHass && camState) {
      const bar = toast.querySelector(".eac-ov-bar");
      if (customElements.get("ha-camera-stream")) {
        const wrapper = document.createElement("div");
        wrapper.style.cssText = `width:100%;border-radius:${8 * scale}px;margin-top:${6 * scale}px;flex-shrink:0;overflow:hidden;line-height:0;background:#000;`;
        const stream = document.createElement("ha-camera-stream");
        stream.hass = camHass;
        stream.stateObj = camState;
        stream.style.cssText = "width:100%;display:block;";
        wrapper.appendChild(stream);
        toast.insertBefore(wrapper, bar || null);
      } else {
        // ha-camera-stream not yet loaded — fall back to snapshot img
        const snapUrl = camState.attributes?.entity_picture;
        if (snapUrl) {
          const img = document.createElement("img");
          img.src = snapUrl;
          img.style.cssText = `width:100%;max-height:${180 * scale}px;object-fit:cover;border-radius:${8 * scale}px;margin-top:${6 * scale}px;display:block;flex-shrink:0;`;
          img.onerror = () => img.remove();
          toast.insertBefore(img, bar || null);
        }
      }
    } else if (cameraUrl) {
      const bar = toast.querySelector(".eac-ov-bar");
      const wrapper = document.createElement("div");
      wrapper.style.cssText = `width:100%;border-radius:${8 * scale}px;margin-top:${6 * scale}px;flex-shrink:0;overflow:hidden;line-height:0;background:#000;`;
      const img = document.createElement("img");
      img.src = cameraUrl;
      // A pushed image (a poster, a logo) stays a thumbnail; a camera snapshot keeps the banner's width
      img.style.cssText = cfg.__eacImage ? `display:block;margin:0 auto;max-width:100%;max-height:${200 * scale}px;object-fit:contain;` : "width:100%;display:block;";
      if (cfg.__eacImage) wrapper.style.background = "transparent";
      img.onerror = () => wrapper.remove();
      wrapper.appendChild(img);
      toast.insertBefore(wrapper, bar || null);
    }
    if (cfg.overlay_banner_width != null && cfg.overlay_banner_width !== "") { // a set width (a corner toast, 410px)
      const raw = String(cfg.overlay_banner_width).trim(); // a plain number is px here
      const bw = /^\d+(\.\d+)?$/.test(raw) ? `${raw}px` : /^\d+(\.\d+)?(px|vw|%|rem|em)$/.test(raw) ? raw : "520px";
      toast.style.maxWidth = `min(${bw}, calc(100vw - 24px))`;
    }
    if (cfg.overlay_tap && !cfg.__eacStatic) { // tapping the banner opens a page (not the ✕)
      toast.classList.add("eac-ov-tap");
      toast.addEventListener("click", (e) => { if (e.target.closest?.(".eac-ov-close")) return; _hide(); _ovOpen(cfg.overlay_tap); });
    }
    return { toast, duration };
  }

  function _hide() {
    if (_ackShowing) return; // banners waiting to be acknowledged stay until they are
    _curPush = null;
    setTimeout(_afterHide, 0);
    _currentWatcherAlert = null;
    // Rotation: whatever was in the banner when it closed (✕, auto-hide, or the card coming
    // on screen) stays closed until that alert / entity / notification clears.
    if (_rotation) {
      const done = _rotDone.get(_rotation.cardId) || new Set();
      for (const it of _rotation.items) { done.add(it.dedupeKey); _ovMarkShown(it.notifKey); }
      _rotDone.set(_rotation.cardId, done);
    }
    _stopRotation();
    try {
      clearTimeout(_autoTimer);
      if (_root) {
        // Remove live stream element before hiding so its disconnectedCallback fires and stops audio
        const stream = _root.querySelector("ha-camera-stream");
        if (stream) stream.remove();
        _root.style.display = "none";
      }
    } catch (_) {}
  }

  function _afterHide() {
    if (_ackPaused) { _ackPaused = false; if (_ackStack.length) { setTimeout(_ackRender, 50); return; } }
    if (_ackStack.length || !_bnPending || (_root && _root.style.display !== "none")) return;
    const w = _bnPending; _bnPending = null;
    if (Date.now() < w.until) setTimeout(() => { try { _paint(...w.args); } catch (_) {} }, 300);
  }

  // #221: rotation helpers — show multiple active alerts in sequence with
  // 1/N counter. One rotation state at a time (shared singleton overlay).
  function _paintRotationCurrent() {
    if (!_rotation) return;
    const r = _rotation;
    const it = r.items[r.idx];
    if (!it) return;
    const counter = r.items.length > 1 ? `${r.idx + 1}/${r.items.length}` : "";
    _paintingRotation = true;
    try {
      _paint(it.icon, it.cat, it.badge, it.msg, it.cfg, it.theme, it.secondary,
             it.cameraUrl, it.cameraLive, it.camHass, it.camState, counter);
    } finally { _paintingRotation = false; }
  }

  function _startRotation(cardId, items, cfg) {
    _stopRotation();
    if (!items.length) return;
    const interval = Math.max(1, Number(cfg.overlay_rotation_interval) || 5) * 1000;
    _rotation = { cardId, items, idx: 0, cfg, timer: null };
    _paintRotationCurrent();
    if (!_rotation) return; // the slide opened a card popup, which ends the rotation
    if (items.length > 1) {
      _rotation.timer = setInterval(() => {
        if (!_rotation) return;
        _rotation.idx = (_rotation.idx + 1) % _rotation.items.length;
        _paintRotationCurrent();
      }, interval);
    }
  }

  function _stopRotation() {
    if (_rotation?.timer) { try { clearInterval(_rotation.timer); } catch (_) {} }
    _rotation = null;
  }

  // Returns true if rotation was updated in place (same cardId + same item set),
  // false if the caller should call _startRotation to (re)start.
  function _updateRotationItems(cardId, items) {
    if (!_rotation || _rotation.cardId !== cardId) return false;
    const oldKeys = _rotation.items.map(i => i.dedupeKey).join("|");
    const newKeys = items.map(i => i.dedupeKey).join("|");
    if (oldKeys === newKeys) {
      _rotation.items = items; // refresh content (updated msg etc.)
      return true;
    }
    return false;
  }

  // ── Dedup — prevents card-path + watcher-path from both firing ─────────────
  let _lastKey = "";
  let _lastAt  = 0;
  // Tracks the watcher-fired overlay currently on screen so it can be auto-dismissed
  // when the triggering alert resolves or the card becomes visible (#135)
  let _currentWatcherAlert = null; // { id, alertIdx } | null
  function _isDupe(key) {
    const now = Date.now();
    if (key === _lastKey && now - _lastAt < 10000) return true;
    _lastKey = key; _lastAt = now;
    return false;
  }

  // ── Watcher — independent hass polling via <home-assistant> ───────────────
  // regs:  cardId → { alerts: [], config: {}, lang: "" }
  // bases: cardId → Set<number>   (active alert indices on last tick)
  // prevS: cardId → Map<string, string> (entity+attr → state on last tick)
  let _regs          = new Map();
  let _bases         = new Map();
  let _prevS         = new Map();
  let _filterNotified = new Map(); // cardId → Map<alertIndex, Set<entityId>> — per-entity dedup for filter alerts
  let _watchInterval = null;
  // #221: rotation state — cycles the overlay through multiple active alerts
  // from the same card at the user's chosen interval, with 1/N counter.
  let _rotation = null; // null | { cardId, items, idx, timer, cfg }
  // Rotation slides already shown and closed, per card: not shown again until they clear.
  // Without this, the next tick restarted the rotation 2 s after ✕ or auto-hide.
  const _rotDone = new Map(); // cardId → Set<dedupeKey>
  // trigger_delay tracking for overlay (mirrors card-side logic for when card is not mounted)
  const _ovDelayTimers = new Map(); // "cardId:i" → setTimeout ID
  const _ovDelayActive = new Set(); // "cardId:i" keys whose delay has elapsed

  // ── Push from automations (roadmap Phase 3b) ───────────────────────────────
  // An automation fires the event easy_alert_show; every browser with this card loaded shows it
  // at once. data: card (any card config → popup) or message (→ banner), plus optional title,
  // theme, icon, badge, duration, position, width, height, dismissible, wake, users (HA user
  // names or ids to show it for; empty = everyone). Home Assistant only lets admin users
  // subscribe to custom events, so for other users this does nothing (use a helper entity
  // and an ordinary alert instead). No secrets in the event: every admin browser receives it.
  const PUSH_EVENT = "easy_alert_show";
  let _pushConn = null, _pushUnsub = null;
  // ── Easy Alerts & Popups (the integration): its own channel, for any login ──────
  // Each page subscribes once per connection, saying which device it is. While the integration answers, it's the
  // one way popups arrive (the events below are then ignored, so nothing shows twice).
  let _eapConn = null, _eapOn = false;
  const _EAP_ID_KEY = "eac-device-id", _EAP_NAME_KEY = "eac-device-name";
  function _deviceId() {
    try {
      let id = localStorage.getItem(_EAP_ID_KEY);
      if (!id) {
        id = (crypto?.randomUUID?.() || `${Date.now().toString(36)}-${Math.random().toString(36).slice(2, 10)}`).slice(0, 36);
        localStorage.setItem(_EAP_ID_KEY, id);
      }
      return id;
    } catch (_) { return ""; }
  }
  function _deviceLabel() {
    try { return (localStorage.getItem(_EAP_NAME_KEY) || "").trim().slice(0, 64) || _deviceName(); } catch (_) { return _deviceName(); }
  }
  // Snoozes and dismissals, kept by Easy Alerts & Popups for every screen and login (Home Assistant's events, used
  // without it, only reach admins). A page that opens gets the current state with its hello.
  function _syncStateMerge(st) {
    try {
      const now = Date.now();
      let sn = {}, dm = {};
      try { sn = JSON.parse(localStorage.getItem("eac-snooze") || "{}") || {}; } catch (_) {}
      try { dm = JSON.parse(localStorage.getItem("eac-dismissed") || "{}") || {}; } catch (_) {}
      // The integration's state is the shared truth: its snoozes and dismissals replace this browser's
      sn = Object.fromEntries(Object.entries(st.snooze || {}).filter(([, exp]) => Number(exp) > now));
      dm = { ...(st.dismiss || {}) };
      localStorage.setItem("eac-snooze", JSON.stringify(sn));
      localStorage.setItem("eac-dismissed", JSON.stringify(dm));
      _muteCache = null;
      window.dispatchEvent(new CustomEvent("eac-sync-reload"));
    } catch (_) {}
  }
  function _eapSend(msg) {
    try { if (_eapOn && _eapConn?.sendMessagePromise) _eapConn.sendMessagePromise(msg).catch(() => {}); } catch (_) {}
  }
  const _vnum = (v) => String(v || "").split(".").map((x) => parseInt(x, 10) || 0);
  const _vnewer = (a, b) => { const x = _vnum(a), y = _vnum(b); for (let i = 0; i < Math.max(x.length, y.length); i++) { if ((x[i] || 0) !== (y[i] || 0)) return (x[i] || 0) > (y[i] || 0); } return false; };
  /** Home Assistant has a newer card than this page runs (an update without a restart): reload once to load it. */
  function _eapNewerCard(v) {
    if (!v || !_vnewer(v, CARD_VERSION)) return;
    try {
      const k = `eac-reloaded:${v}`;
      if (sessionStorage.getItem(k)) return;  // reloaded once already: don't loop
      sessionStorage.setItem(k, "1");
      if (_ppOpen()) return;                  // not in the middle of a popup; the next load picks it up
      setTimeout(() => { try { location.reload(); } catch (_) {} }, 1500);
    } catch (_) {}
  }
  // The subscription is ours to keep alive: after Home Assistant restarts, the page reconnects before the
  // integration has loaded, and a subscribe sent then is refused ("Unknown command"). So: subscribe on every
  // (re)connect, and while it's refused, try again (5 s, then up to every 60 s). A page left open (a wall tablet)
  // comes back by itself.
  let _eapUnsub = null, _eapRetry = null, _eapTries = 0, _eapReadyConn = null;
  // The integration's name: easy_alerts (Easy Alerts & Popups), easy_alert_popups before 2026.12.05. Each refused
  // subscribe tries the other name, so the card works with either version.
  let _eapPfx = "easy_alerts";
  // The alerts and targets from Easy Alerts & Popups (in its hello, and again whenever one changes). null until it
  // has said.
  let _eapLib = null;
  // The banner library (Easy Alerts & Popups page → Banners): an alert's banner: <name>, or the card's overlay_banner
  let _eapBanners = null;
  let _eapStyles = {};    // the user's styles (Easy Alerts & Popups page → Styles): name → style
  let _eapOldBanners = {}; // banners sent the old way (a hello's banners), still honoured
  /** A style by name: the user's, else a preset (a classic theme or a design). */
  const _styleGet = (n) => (n && (_eapStyles[n] || _stylePreset(n))) || null;
  function _eapBannersSync() {
    _eapBanners = { ..._eapOldBanners };
    for (const [n, st] of Object.entries(_eapStyles)) _eapBanners[n] = _styleBanner(st);
  }
  let _eapNamed = null; // the popups defined on the Easy Alerts & Popups page (what they show), for alerts' "Show as"
  // The animated designs (easy-alert-designs.js): loaded the first time a banner with a design is shown
  let _ead = null, _eadP = null;
  function _eadLoad() {
    return _eadP ??= import(new URL(`./easy-alert-designs.js?v=${CARD_VERSION}`, import.meta.url).href)
      .then((m) => (_ead = m)).catch((e) => { _eadP = null; console.warn("Easy Alert Card: designs not loaded", e); return null; });
  }
  function _eadStyle() {
    if (!_ead) return;
    const put = (root) => {
      try {
        if (!root || root.querySelector?.("#ead-style")) return;
        const st = document.createElement("style"); st.id = "ead-style"; st.textContent = _ead.DESIGN_CSS;
        (root === document ? document.head : root).appendChild(st);
      } catch (_) {}
    };
    put(document);
    try { put(document.querySelector("home-assistant")?.shadowRoot); } catch (_) {}
  }
  const _hexRgb = (h) => { const m = /^#?([0-9a-f]{6})$/i.exec(String(h || "")); return m ? [0, 2, 4].map((i) => parseInt(m[1].slice(i, i + 2), 16)).join(",") : ""; };
  const _badgeFor = (a, cat, tLang) => a?.show_badge === false ? "" : (_ovEsc(a?.badge_label || "") ||
    ({ critical: tLang.critical, warning: tLang.warning_label, ok: tLang.success_label, low: tLang.low_label || "Low" }[cat] ?? tLang.info_label));
  /** The look a library banner gives an alert's banner. Whatever the alert sets itself wins (its icon, badge, priority
   *  and words); the banner fills in the rest (its design, look, place, size, timing, and the icon and priority the
   *  alert leaves empty). */
  function _libLook(a, cfg, icon, badge, cat, hass, tLang) {
    // Show as a popup from the library: it opens on this screen (as easy_alerts.show with popup: <name> would)
    const pn = String(a?.popup || "").trim().toLowerCase();
    if (pn && _eapNamed?.[pn]) {
      const key = `${a.entity || ""}||${a.attribute || ""}||${a.operator || "="}||${JSON.stringify(a.state)}`;
      return { cfg: { ...cfg, __eacAlertPopup: { ..._eapNamed[pn], popup_id: `alert:${pn}:${key}`.slice(0, 64) } }, theme: a?.theme, icon, badge, cat };
    }
    const n = String(a?.banner || cfg?.overlay_banner || "").trim().toLowerCase();
    // its banner style; else, for a theme with an animated design (or a design), that look (a theme is the whole look)
    const b = n ? (_eapBanners?.[n] || (_stylePreset(n) ? _styleBanner(_stylePreset(n)) : null))
      : (a?.theme && _lookDesign(a.theme) ? _styleBanner({ look: a.theme }) : null);
    if (!b) return { cfg, theme: a?.theme, icon, badge, cat };
    const c = { ...cfg };
    if (b.position) c.overlay_position = b.position;
    if (b.margin != null) c.overlay_edge_offset = b.margin;
    if (b.width != null) c.overlay_banner_width = b.width;
    if (b.scale) c.overlay_scale = b.scale;
    if (b.duration != null) c.overlay_duration = b.duration;
    if (b.dismissible === false) c.overlay_dismissible = false;
    if (b.tap) c.overlay_tap = b.tap;
    if (b.design) {
      c.__eadDesign = b.design;
      if (b.animate) c.__eadAnimate = b.animate;
      if (b.flow) c.__eadFlow = b.flow;
      const v = parseFloat(hass?.states?.[a?.entity]?.state);
      if (Number.isFinite(v)) c.__eadValue = v;
    }
    if (b.timebar) c.overlay_timebar = b.timebar;
    if (b.timebar_glow != null) c.overlay_timebar_glow = !!b.timebar_glow;
    const theme = b.theme || a?.theme;
    let ic = icon;
    if (!a?.icon) { // the alert has no icon of its own: the banner's, else (for a design) the design's own
      const r = String(b.icon || "");
      if (r) ic = /^(https?:\/\/|\/)/i.test(r) ? `<img src="${_ovEsc(r)}" alt="">`
        : /^[\w-]+:/.test(r) ? `<ha-icon icon="${r.replace(/"/g, "")}"></ha-icon>` : _ovEsc(r);
      else if (b.theme && !b.design) { const t = THEME_META[b.theme]?.icon; if (t) ic = t; }
    }
    c.__eadIconSet = !!(a?.icon || b.icon);
    if (b.acknowledge && a?.entity) { // the style stays until acknowledged: acknowledging dismisses the alert everywhere
      const key = `${a.entity}||${a.attribute || ""}||${a.operator || "="}||${JSON.stringify(a.state)}`;
      c.__eacAckAlert = { id: `alert:${key}`.slice(0, 120), key, eid: a.entity };
    }
    const pc = a?.priority ? cat : (_atcPrioWord(b.priority) || cat);
    const bd = a?.badge_label || a?.show_badge === false ? badge
      : b.badge === false ? "" : b.badge ? _ovEsc(b.badge) : pc !== cat && tLang ? _badgeFor(a, pc, tLang) : badge;
    return { cfg: c, theme, icon: ic, badge: bd, cat: pc };
  }
  // What Easy Alerts & Popups says this screen gets: the targets it matches (most specific first) and the alerts it
  // shows as banners and popups, on whatever view is open. Those are one watcher registration, "srv:here", with no
  // card behind it (each alert once, however many targets reach it).
  let _eapHere = { targets: [], banners: [] };
  /** An alert from the library, as a card shows it: its style is its theme (look in the card) and, when it shows as
   *  a banner, its banner style. */
  const _libAlert = (a, themes) => {
    const out = { ...a, _srv: { i: a.id }, priority: a.priority || "info" };
    const st = a.style ? _styleGet(a.style) : null;
    if (st) {
      if (_eapStyles[a.style] || !THEME_META[a.style]) themes[a.style] = _styleTheme(st);
      out.theme = a.style;
      if (!a.popup && a.overlay !== false) out.banner = a.style;
    }
    return out;
  };
  function _libConfig(card, ids) {
    const lib = _eapLib || {};
    const by = new Map((lib.alerts || []).map((a) => [a.id, a]));
    const themes = { ...(lib.themes || {}) };
    // by priority (critical first), then by name: the Alerts tab's order (a card's own list order no longer applies)
    const rank = { critical: 4, warning: 3, info: 2, low: 1 };
    const alerts = ids.map((i) => by.get(i)).filter(Boolean)
      .sort((x, y) => (rank[String(y.priority || "info").toLowerCase()] || 2) - (rank[String(x.priority || "info").toLowerCase()] || 2)
        || String(x.name || x.message || "").localeCompare(String(y.name || y.message || "")))
      .map((a) => _libAlert(a, themes));
    if (card?.clear_style && _styleGet(card.clear_style)) { themes[card.clear_style] = _styleTheme(_styleGet(card.clear_style)); }
    return { ...(card || {}), alerts, rule_sets: lib.rule_sets || [], custom_themes: themes };
  }
  function _srvRegsSync() {
    const id = "srv:here";
    const ids = (_eapHere.banners || []).filter((i) => (_eapLib?.alerts || []).some((a) => a.id === i));
    if (ids.length) _ovDropRestored();
    const old = _regs.get(id);
    if (!ids.length) {
      if (old) { _regs.delete(id); _prevS.delete(id); _bases.delete(id); _filterNotified.delete(id); _rotDone.delete(id); _ovClearChanges(id); }
      return;
    }
    const first = _eapLib?.targets?.[_eapHere.targets?.[0]];
    const config = { ..._libConfig(first?.card, ids), overlay_mode: true, __srv: "here" };
    // A target's banners show each alert once as it starts. An imported card's "rotate between alerts" (not on the
    // Targets tab) made every screen cycle through everything still on (an hour of notifications) again and again.
    delete config.overlay_rotation; delete config.overlay_rotation_interval;
    const alerts = _atcApplyThemeStyles(_atcAttachRuleSets(config.alerts, config.rule_sets), config);
    const sig = (l) => (l || []).map((a) => (a._srv?.i || "") + ":" + _atcAlertKey(a)).join("|");
    if (old && sig(old.alerts) !== sig(alerts)) { _bases.delete(id); _prevS.delete(id); _filterNotified.delete(id); _rotDone.delete(id); _ovClearChanges(id); }
    const lang = (_getHass()?.language || "en").split("-")[0];
    _regs.set(id, { alerts, config, lang, element: null, server: true, disconnected: false });
    if (!_watchInterval) _watchInterval = setInterval(_tick, 2000);
  }
  /** What a card shows. target: <card id> (or an old card's profile: <name>): the targets that list that card ID;
   *  neither: this screen's targets. Card settings from the first (most specific); alerts added up, each once. */
  function _feed(cfg) {
    if (!_eapLib) return { key: "", missing: true, why: "waiting for Easy Alerts & Popups…", ids: [], config: _libConfig({}, []) };
    const T = _eapLib.targets || {};
    const cid = String(cfg?.target || cfg?.profile || "").trim().toLowerCase();
    let names;
    if (cid) {
      names = Object.keys(T).filter((n) => (T[n].cards || []).includes(cid)).sort();
      if (!names.length && T[cid]) names = [cid]; // a target's own name works as its card ID too
    } else names = (_eapHere.targets || []).filter((n) => T[n]);
    const ids = [...new Set(names.flatMap((n) => T[n].ids || []))];
    const why = names.length ? "" : cid
      ? `no target lists the card ID “${cid}”. Add it to a target on the Easy Alerts & Popups page → Targets.`
      : "no target is set up for this screen. Add one on the Easy Alerts & Popups page → Targets.";
    return { key: cid ? "card:" + cid : "here", names, ids, missing: !names.length && !!cid, empty: !names.length, why,
      config: _libConfig(T[names[0]]?.card, ids) };
  }
  // Cards showing Easy Alerts & Popups' alerts on the page now (Lovelace detaches the cards of other views):
  // id → {ids, banners, popups}. banners: those alerts' banners aren't shown on this view (the card shows them);
  // popups: no popup here.
  const _here = new Map();
  /** An alert's banner (popup: a popup) isn't shown on this view: a card here shows it (or the card asks for no
   *  popups). Critical ones always show (the card may be out of sight). */
  const _hereNow = (h) => h.el?.isConnected || h.el?._mounted || (h.away && !!h.path && h.path === window.location?.pathname);
  /** A card showing Home Assistant's alerts is on this view: it plays their sounds (a banner doesn't again). */
  const _hereNow4Sound = () => [..._here.values()].some(_hereNow);
  function _heldHere(reg, i, cat, popup) {
    if (cat === "critical" || !_here.size) return false;
    const aid = reg.alerts?.[i]?._srv?.i;
    for (const [, h] of _here) {
      if (!_hereNow(h)) continue;
      if (popup ? !h.popups : !h.banners) continue;
      if (popup && h.popups) return true;
      if (aid && h.ids?.has(aid)) return true;
    }
    return false;
  }
  /** A popup sent by an automation: not opened on a view whose card asks for no popups (critical ones still are). */
  function _popupHeldHere(cat) {
    if (cat === "critical") return false;
    for (const [, h] of _here) if (_hereNow(h) && h.popups) return true;
    return false;
  }
  function _eapSetLib(lib, here) {
    _eapLib = lib && typeof lib === "object" ? { alerts: lib.alerts || [], targets: lib.targets || {}, rule_sets: lib.rule_sets || [], themes: lib.themes || {}, styles: lib.styles || {} } : null;
    _eapStyles = _eapLib?.styles || {};
    _eapBannersSync();
    try { window.dispatchEvent(new CustomEvent("eac-banners")); } catch (_) {}
    if (here && typeof here === "object") _eapHere = { targets: here.targets || [], banners: here.banners || [] };
    try { _srvRegsSync(); } catch (_) {}
    try { window.dispatchEvent(new CustomEvent("eac-profiles")); } catch (_) {}
  }
  function _eapOnMessage(m) {
    try {
      if (m?.type === "hello") {
        _eapOn = !!m.enabled;
        _eapTries = 0;
        if (m.sync) _syncStateMerge(m.sync);
        // Already shown before this page opened: don't show again
        for (const k of Object.keys(m.sync?.shown || {})) _ovShownNotif.add(k);
        _camRatiosMerge(m.shapes);
        // What Home Assistant does for profiles comes first: the cards redraw when the profiles arrive
        _ATC_SRV.actions = !!m.actions;
        _atcServerState(m);
        _atcServerSet(m.matches || {}, true, null, m.notifications || {});
        _eapSetLib(m.library || {}, m.here || {});
        if (m.ack) _ackCfg = { ..._ackCfg, ...m.ack };
        _eapOldBanners = m.banners && typeof m.banners === "object" ? m.banners : {};
        _eapBannersSync();
        _eapNamed = m.named && typeof m.named === "object" ? m.named : {};
        if (Array.isArray(m.acks)) _ackSync(m.acks);
        _eapNewerCard(m.card_version);
        return;
      }
      if (m?.type === "shapes") { _camRatiosMerge(m.shapes); return; }
      if (m?.type === "library") { _eapSetLib(m.library || m, m.here); return; }
      if (m?.type === "ack_clear") { _ackDrop(String(m.popup_id)); return; }
      if (m?.type === "history" || m?.type === "latched" || m?.type === "triggers") { _atcServerState(m); return; }
      if (m?.type === "matches") { _atcServerSet(m.matches, m.full, m.gone, m.notifications); try { _tick(); } catch (_) {} return; }
      if (m?.type === "named") { _eapNamed = m.named || {}; try { window.dispatchEvent(new CustomEvent("eac-banners")); } catch (_) {} return; }
      if (m?.type === "ack_settings") { _ackCfg = { ..._ackCfg, cycle: m.cycle ?? _ackCfg.cycle, cue: m.cue ?? _ackCfg.cue }; if (_ackShowing) _ackRender(); return; }
      if (m?.type === "banners") { _eapOldBanners = m.banners || {}; _eapBannersSync(); try { window.dispatchEvent(new CustomEvent("eac-banners")); } catch (_) {} return; }
      if (m?.type === "sync" && m.data?.action === "shown") { // a notification shown on another screen
        if (m.data.key && !_ovShownElsewhere.has(m.data.key)) _ovShownElsewhere.set(m.data.key, Date.now());
        while (_ovShownElsewhere.size > 500) _ovShownElsewhere.delete(_ovShownElsewhere.keys().next().value);
        return;
      }
      if (m?.type === "sync" && m.data?.action === "dismiss" && m.data.key) { // an alert acknowledged on another screen
        for (const it of [..._ackStack]) if (it.alertKey?.key === m.data.key) _ackDrop(it.id);
        try { const dm = JSON.parse(localStorage.getItem("eac-dismissed") || "{}") || {}; dm[m.data.key] = m.data.lsc; localStorage.setItem("eac-dismissed", JSON.stringify(dm)); _muteCache = null; } catch (_) {}
      }
      if (m?.type === "sync") { // a snooze / dismiss on any screen: every card on this page applies it
        try { window.dispatchEvent(new CustomEvent("eac-sync", { detail: m.data || {} })); } catch (_) {}
        return;
      }
      if (m?.type === "show") { _eapOn = true; _onPush({ data: m }, true); return; }
      if (m?.type === "close") {
        _eapOn = true;
        if (m.popup_id && _ackDrop(String(m.popup_id))) return; // a banner waiting to be acknowledged, closed by an action
        if (_curPush && (!m.popup_id || m.popup_id === _curPush.id)) _hide(); // an ordinary pushed banner
        if (!_ppOpen()) return;
        const c = _pp.cfg || {};
        // With an id (or a snooze key) only that popup closes; without, whatever is open
        if ((m.popup_id || m.snooze_key) && m.popup_id !== c.__eapId && !(m.snooze_key && c.__eapSnooze?.key === m.snooze_key)) return;
        _ppClose("action");
      }
    } catch (_) {}
  }
  function _eapSubscribe(conn) {
    clearTimeout(_eapRetry); _eapRetry = null;
    if (_eapUnsub) { const u = _eapUnsub; _eapUnsub = null; Promise.resolve(u).then((f) => { try { f?.(); } catch (_) {} }).catch(() => {}); }
    const p = conn.subscribeMessage(_eapOnMessage,
      { type: `${_eapPfx}/subscribe`, device_id: _deviceId(), device_name: _deviceLabel(), card_version: CARD_VERSION },
      { resubscribe: false });
    _eapUnsub = p;
    p.catch(() => {
      if (_eapUnsub === p) _eapUnsub = null;
      _eapOn = false;
      // Not there (yet): the integration loading after a restart, an older version, or not installed. Ask again
      // later, under the other name.
      _eapPfx = _eapPfx === "easy_alerts" ? "easy_alert_popups" : "easy_alerts";
      _eapTries++;
      const wait = Math.min(60000, 5000 * _eapTries);
      // The second name is tried at once; then the wait grows
      _eapRetry = setTimeout(() => { if (_eapConn === conn && conn.connected !== false) _eapSubscribe(conn); }, _eapTries % 2 ? 0 : wait);
    });
  }
  function _eapEnsure(hass, force = false) {
    const conn = hass?.connection;
    if (!conn || typeof conn.subscribeMessage !== "function") return;
    if (conn === _eapConn && !force) return;
    _eapConn = conn;
    if (_eapReadyConn !== conn && typeof conn.addEventListener === "function") {
      _eapReadyConn = conn;
      // Every reconnect (an HA restart, a network blip): subscribe again, the old one died with the socket
      conn.addEventListener("ready", () => { if (_eapConn === conn) { _eapTries = 0; _eapSubscribe(conn); } });
      conn.addEventListener("disconnected", () => { _eapUnsub = null; });
    }
    _eapSubscribe(conn);
  }

  function _pushEnsure(hass) {
    _eapEnsure(hass);
    const conn = hass?.connection;
    if (!conn || conn === _pushConn || hass.user?.is_admin !== true || typeof conn.subscribeEvents !== "function") return;
    if (_pushUnsub) { try { _pushUnsub.then?.((u) => u?.()); } catch (_) {} }
    _pushConn = conn;
    _pushUnsub = conn.subscribeEvents((ev) => { try { _onPush(ev); } catch (_) {} }, PUSH_EVENT).catch(() => null);
    conn.subscribeEvents((ev) => { try { _onReport(ev); } catch (_) {} }, REPORT_EVENT).catch(() => null);
    conn.subscribeEvents((ev) => {
      try {
        const u = [].concat(ev?.data?.users ?? []).map(String).filter(Boolean), h = _getHass();
        if (u.length && !u.some((x) => x === h?.user?.name || x === h?.user?.id)) return;
        if (_eapOn) return; // the integration sends it
        if (_ppOpen()) _ppClose("action");
      } catch (_) {}
    }, "easy_alert_close").catch(() => null);
  }
  // easy_alert_report {todo: "todo.x"}: every open browser adds one line to that to-do list,
  // saying what it is and what it would show. For finding out why one device doesn't.
  const REPORT_EVENT = "easy_alert_report";
  function _deviceName() {
    const ua = navigator.userAgent || "";
    const os = /Android/i.test(ua) ? "Android" : /iPhone|iPad|iOS/i.test(ua) ? "iOS" : /Windows/i.test(ua) ? "Windows" : /Mac OS/i.test(ua) ? "Mac" : /Linux/i.test(ua) ? "Linux" : "?";
    if (_ks()) return `Kiosk Satellite ${os}`;
    if (/Home ?Assistant\//i.test(ua) || window.externalApp || window.webkit?.messageHandlers?.getExternalAuth) return `Companion ${os}`;
    const br = /Edg\//.test(ua) ? "Edge" : /Firefox\//.test(ua) ? "Firefox" : /Chrome\//.test(ua) ? "Chrome" : /Safari\//.test(ua) ? "Safari" : "Browser";
    return `${br} ${os}`;
  }
  function _onReport(ev) {
    const todo = String(ev?.data?.todo || "");
    const hass = _getHass();
    if (!/^todo\.[a-z0-9_]+$/.test(todo) || !hass?.callService) return;
    const cards = [];
    for (const [, reg] of _regs) {
      if (!reg.config?.overlay_mode) continue;
      const pop = reg.config.overlay_content === "card" && !!reg.config.overlay_card;
      const where = reg.restored ? "saved" : reg.element?.isConnected ? "on screen" : "loaded";
      cards.push(`${pop ? "popup" : "banner"} [${(reg.alerts || []).map((a) => a.entity || a.rule_set || "?").join(",")}] ${where}`);
    }
    const line = `📱 ${_deviceLabel()}, ${hass.user?.name || "?"}${hass.user?.is_admin ? " (admin)" : ""}: v${CARD_VERSION}, ` +
      `${cards.length} overlay card(s)${cards.length ? ": " + cards.join("; ") : ""}; watcher ${_watchInterval ? "running" : "off"}` +
      `${_ppOpen() ? ", popup open" : ""}, Easy Alerts & Popups ${_eapOn ? "on" : "off"}, page ${window.location?.pathname || "?"}`;
    hass.callService("todo", "add_item", { entity_id: todo, item: line.slice(0, 250) }).catch(() => {});
  }
  function _onPush(ev, fromIntegration = false) {
    const d = ev?.data || {};
    const hass = _getHass();
    if (!fromIntegration) {
      if (_eapOn) return; // the integration sends these now; an event would show it twice
      const users = [].concat(d.users ?? []).map(String).filter(Boolean);
      if (users.length && !users.some((u) => u === hass?.user?.name || u === hass?.user?.id)) return;
    }
    // An event can arrive twice (a retrying automation, two pages of the same login): shown once within 10 s.
    // A message from Easy Alerts & Popups is one per action call, so it always shows (an open popup that's the
    // same just starts its time over).
    if (!fromIntegration && _isDupe("push:" + JSON.stringify(d))) return;
    // style: <name> (the user's or a preset): its banner settings under the action's own; a theme with an animated
    // design (or a design's id as the theme) draws that design
    if (d.style && _styleGet(String(d.style))) {
      const sb = _styleBanner(_styleGet(String(d.style)));
      for (const [k, v] of Object.entries(sb)) if (d[k] === undefined) d[k] = v;
    }
    if (d.theme && !d.design && _lookDesign(d.theme)) d.design = _lookDesign(d.theme);
    const base = {
      __eacPush: true,
      ...(d.popup_id ? { __eapId: String(d.popup_id) } : {}),
      ...(d.snooze?.key ? { __eapSnooze: { key: String(d.snooze.key), minutes: Number(d.snooze.minutes) || 30 } } : {}),
      ...(d.duration != null ? { overlay_duration: Number(d.duration) } : {}),
      ...(d.position ? { overlay_position: String(d.position) } : {}),
      ...(d.margin != null ? { overlay_edge_offset: Number(d.margin) } : {}),
      ...(d.modal === false ? { overlay_modal: false } : {}),
      ...(d.tap ? { overlay_tap: String(d.tap) } : {}),
      ...(Number(d.scale) > 0 ? { overlay_scale: Number(d.scale) } : {}),
      ...(d.design ? { __eadDesign: String(d.design), __eadIconSet: !!d.icon } : {}),
      ...(d.animate ? { __eadAnimate: String(d.animate) } : {}),
      ...(d.flow ? { __eadFlow: String(d.flow) } : {}),
      ...(d.timebar ? { overlay_timebar: String(d.timebar) } : {}),
      ...(d.timebar_glow != null ? { overlay_timebar_glow: !!d.timebar_glow } : {}),
      ...(Number.isFinite(Number(d.value)) && d.value !== "" && d.value != null ? { __eadValue: Number(d.value) } : {}),
      ...(d.dismissible === false ? { overlay_dismissible: false } : {}),
      ...(d.wake != null ? { overlay_wake: !!d.wake } : {}),
    };
    // Pushed: its priority, else its theme's category; a popup with neither counts as info
    const pcat = _atcPrioWord(d.priority) || (THEME_META[d.theme] || {}).category || "info";
    const popup = (card, title) => {
      if (_popupHeldHere(pcat)) return; // a card on this view asks for no popups
      const cfg = { ...base, overlay_content: "card", overlay_card: card, overlay_title: title,
        ...(d.position ? { overlay_popup_position: String(d.position) } : {}),
        ...(d.margin != null ? { overlay_popup_margin: Number(d.margin) } : {}),
        overlay_width: d.width, overlay_height: d.height, ...(d.wake == null ? { overlay_wake: true } : {}) };
      _paint("", pcat, "", String(d.message ?? ""), cfg, d.theme, "", null, false, hass, null);
    };
    // hide_title: no title bar at all (not the view's title either); the ✕ floats in the corner
    if (d.card && typeof d.card === "object" && d.card.type) { popup(d.card, d.hide_title ? "" : d.title); return; }
    if (d.view) { // a dashboard view, read from Home Assistant now: edits show the next time
      _viewCard(hass, String(d.view), d.section)
        .then(({ card, title }) => popup(card, d.hide_title ? "" : (d.title ?? title)))
        .catch((e) => popup({ type: "markdown", content: `**Easy Alert Card:** ${String(e?.message || e).replace(/[&<>]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;" }[c]))}` }, d.title));
      return;
    }
    const msg = String(d.message ?? d.title ?? "");
    if (!msg) return;
    const meta = THEME_META[d.theme] || {};
    const cat = pcat;
    const tLang = T[(hass?.language || "en").split("-")[0]] || T.en;
    const rawIcon = String(d.icon || meta.icon || "mdi:bell");
    const iconImg = /^(https?:\/\/|\/)/i.test(rawIcon) ? rawIcon : null; // a picture (a source's logo)
    const icon = iconImg ? `<img src="${_ovEsc(iconImg)}" alt="">`
      : /^[\w-]+:/.test(rawIcon) ? `<ha-icon icon="${rawIcon.replace(/"/g, "")}"></ha-icon>` : _ovEsc(rawIcon);
    const badge = d.badge === false ? "" : _ovEsc(d.badge || ({ critical: tLang.critical, warning: tLang.warning_label, ok: tLang.success_label, low: tLang.low_label || "Low" }[cat] ?? tLang.info_label));
    _currentWatcherAlert = null;
    const bcfg = { ...base, ...(d.width != null && d.width !== "" ? { overlay_banner_width: d.width } : {}), ...(d.image ? { __eacImage: true } : {}) };
    const pargs = [icon, cat, badge, _ovEsc(msg), bcfg, d.theme, d.title && d.message ? _ovEsc(String(d.title)) : "", _ovImage(hass, d.image), false, hass, null];
    if (d.acknowledge && d.popup_id) { // stays until acknowledged: joins the stack
      if (_wantsWake(bcfg) && !bcfg.__eacWoken) _ksWake();
      _ackPut({ id: String(d.popup_id), args: pargs, rank: _PRIO_RANK[cat] ?? 2, t: Number(d.t) || Date.now() });
      return;
    }
    _paint(...pargs);
  }
  /** A banner as an element, from the same settings a pushed one has (message, title, theme, icon, badge, priority,
   *  width, scale, image): the Easy Alerts & Popups page draws its banner library with it. Not shown anywhere. */
  function _bannerElement(d, hass) {
    _ensureStyle();
    hass = hass || _getHass();
    if (d.style && _styleGet(String(d.style))) d = { ..._styleBanner(_styleGet(String(d.style))), ...d };
    if (d.theme && !d.design && _lookDesign(d.theme)) d = { ...d, design: _lookDesign(d.theme) };
    const meta = THEME_META[d.theme] || {};
    const cat = _atcPrioWord(d.priority) || meta.category || "info";
    const tLang = T[(hass?.language || "en").split("-")[0]] || T.en;
    const rawIcon = String(d.icon || meta.icon || "mdi:bell");
    const iconImg = /^(https?:\/\/|\/)/i.test(rawIcon) ? rawIcon : null;
    const icon = iconImg ? `<img src="${_ovEsc(iconImg)}" alt="">`
      : /^[\w-]+:/.test(rawIcon) ? `<ha-icon icon="${rawIcon.replace(/"/g, "")}"></ha-icon>` : _ovEsc(rawIcon);
    const badge = d.badge === false ? "" : _ovEsc(d.badge || ({ critical: tLang.critical, warning: tLang.warning_label, ok: tLang.success_label, low: tLang.low_label || "Low" }[cat] ?? tLang.info_label));
    const msg = String(d.message ?? "") || "Message";
    const cfg = { __eacStatic: true, overlay_duration: d.duration != null ? Number(d.duration) : 8,
      ...(d.design ? { __eadDesign: String(d.design), __eadIconSet: !!d.icon, __eadAnimate: d.animate || "first", __eadFlow: d.flow } : {}),
      ...(Number.isFinite(Number(d.value)) && d.value !== "" && d.value != null ? { __eadValue: Number(d.value) } : {}),
      ...(d.dismissible === false ? { overlay_dismissible: false } : {}),
      ...(d.timebar ? { overlay_timebar: String(d.timebar) } : {}),
      ...(d.timebar_glow != null ? { overlay_timebar_glow: !!d.timebar_glow } : {}),
      ...(Number(d.scale) > 0 ? { overlay_scale: Number(d.scale) } : {}),
      ...(d.width != null && d.width !== "" ? { overlay_banner_width: d.width } : {}),
      ...(d.image ? { __eacImage: true } : {}) };
    const { toast } = _buildToast(icon, cat, badge, _ovEsc(msg), cfg, d.theme, d.title ? _ovEsc(String(d.title)) : "", _ovImage(hass, d.image), false, hass, null);
    toast.style.margin = "0";
    if (cfg.__eadDesign) { toast.style.maxWidth = "none"; toast.style.animation = "none"; }
    return toast;
  }

  /**
   * "dashboard/view": the cards of that dashboard view, as one vertical stack. dashboard is the
   * dashboard's URL path ("lovelace" = the default one), view is the view's path or its number
   * (0 = the first). Masonry and panel views give their cards, sections views every section's
   * cards in order. Read with lovelace/config, which any login that can open the dashboard may use.
   */
  async function _viewCard(hass, ref, section) {
    const m = /^\/?([^/]+)\/([^/]+)\/?$/.exec(ref.trim());
    if (!m) throw new Error(`view "${ref}": write it as dashboard/view, e.g. eac-popups/doorbell`);
    const [, dash, vref] = m;
    if (typeof hass?.callWS !== "function") throw new Error("no connection to Home Assistant");
    let conf;
    try { conf = await hass.callWS({ type: "lovelace/config", url_path: dash === "lovelace" ? null : dash }); }
    catch (e) { throw new Error(`dashboard "${dash}" not found or not allowed for this login (${e?.message || e?.code || e})`); }
    const views = Array.isArray(conf?.views) ? conf.views : [];
    const view = views.find((v) => v?.path === vref) ?? (/^\d+$/.test(vref) ? views[Number(vref)] : undefined);
    if (!view) throw new Error(`no view "${vref}" on dashboard "${dash}" (views: ${views.map((v, i) => v?.path || i).join(", ") || "none"})`);
    const cards = [];
    const sname = section == null ? "" : String(section).trim();
    let secTitle = ""; // a section's popup is titled with its heading
    if (sname) { // one section of a sections view, found by its heading
      const secs = Array.isArray(view.sections) ? view.sections : [];
      const head = (sec) => (sec?.cards || []).find((c) => c?.type === "heading")?.heading;
      const sec = secs.find((x) => String(head(x) ?? "").trim().toLowerCase() === sname.toLowerCase());
      if (!sec) throw new Error(`no section "${sname}" in view "${vref}" (sections: ${secs.map(head).filter(Boolean).join(", ") || "none with a heading"})`);
      cards.push(...sec.cards);
      secTitle = String(head(sec)).trim();
    } else {
      if (Array.isArray(view.cards)) cards.push(...view.cards);
      if (Array.isArray(view.sections)) for (const sec of view.sections) if (Array.isArray(sec?.cards)) cards.push(...sec.cards);
    }
    // A sections view's heading cards title its sections; in a popup they'd only take room.
    const shown = cards.filter((c) => c && typeof c === "object" && c.type && !(view.sections && c.type === "heading"));
    if (sname && !shown.length) throw new Error(`section "${sname}" has no cards besides its heading`);
    if (!shown.length) throw new Error(`view "${vref}" has no cards`);
    return { card: shown.length === 1 ? shown[0] : { type: "vertical-stack", cards: shown }, title: secTitle || view.title };
  }
  // Closing from a button in the popup: tap_action { action: fire-dom-event, easy_alert: close }.
  // Home Assistant sends that as an ll-custom event. From an automation: the easy_alert_close event.
  try {
    window.addEventListener("ll-custom", (e) => {
      const x = e?.detail?.easy_alert ?? e?.detail?.easy_alert_card;
      if (x === "close" && _ppOpen()) _ppClose("button");
    });
  } catch (_) {}
  const _ovEsc = (v) => String(v ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
  // Subscribe as soon as Home Assistant's page is there, even with no overlay card on it.
  try {
    let tries = 0;
    const t = setInterval(() => { const h = _getHass(); if (h?.connection || ++tries > 120) { clearInterval(t); _pushEnsure(h); } }, 1000);
  } catch (_) {}

  function _getHass() {
    try { return document.querySelector("home-assistant")?.hass ?? null; } catch (_) { return null; }
  }

  function _getVal(hass, entity, attribute) {
    try {
      const es = hass.states[entity];
      if (!es) return null;
      if (attribute) {
        let v = es.attributes;
        for (const p of String(attribute).split(".")) v = v?.[p];
        return v != null ? String(v) : null;
      }
      return es.state;
    } catch (_) { return null; }
  }

  /** Template rendering for conditions evaluated by the overlay (no card template cache). */
  function _ovCtx(hass) {
    return { hass, resolve: (s) => _evalTemplate(hass, s) ?? s };
  }

  // Matches for a filter alert — the same evaluation as the card (_atcAlertMatches).
  function _findAllFilterMatches(hass, a) {
    return _atcAlertMatches(hass, a, _ovCtx(hass));
  }

  // Snoozed / dismissed alerts (#254 upstream): the overlay skips what the card hides. The
  // card keeps both in this browser (eac-snooze: key → expiry; eac-dismissed: key → the
  // entity's last_changed when dismissed). Read once per watcher check.
  let _muteCache = null;
  function _ovMuteState() {
    if (_muteCache) return _muteCache;
    let sn = {}, dm = {};
    try { sn = JSON.parse(localStorage.getItem("eac-snooze") || "{}") || {}; } catch (_) {}
    try { dm = JSON.parse(localStorage.getItem("eac-dismissed") || "{}") || {}; } catch (_) {}
    return (_muteCache = { sn, dm });
  }
  /** Same key as the card's _snoozeKey for this alert on entity `eid`. */
  function _ovMuted(hass, a, eid) {
    if (!a || !eid) return false;
    const key = `${eid}||${a.attribute || ""}||${a.operator || "="}||${JSON.stringify(a.state)}`;
    const { sn, dm } = _ovMuteState();
    if (sn[key] && sn[key] > Date.now()) return true;
    const lsc = dm[key];
    return !!lsc && lsc === hass?.states?.[eid]?.last_changed;
  }

  // overlay_max_age_<info|warning|critical> (seconds; 0 = no limit): the overlay skips a
  // notification older than this, e.g. one that reached a device after it woke up. The card
  // itself still lists it (notifications_retention). ok / style / timer use the info limit.
  const _OV_MAX_AGE_DEFAULT = { info: 10, warning: 7200, critical: 0 };
  function _ovMaxAgeS(cfg, cat) {
    const k = cat === "critical" || cat === "warning" ? cat : "info";
    const v = cfg?.[`overlay_max_age_${k}`];
    return v != null && v !== "" && Number(v) >= 0 ? Number(v) : _OV_MAX_AGE_DEFAULT[k];
  }
  function _ovTooOld(cfg, a, es) {
    if (!es?.attributes?.notification_type) return false;
    const lim = _ovMaxAgeS(cfg, _atcCat(a));
    if (!(lim > 0)) return false;
    const t = Date.parse(es.attributes.created_at || "");
    return Number.isFinite(t) && Date.now() - t > lim * 1000;
  }
  // Notifications the overlay already showed (entity + send time). When the connection to HA
  // comes back, HA lists the bell's notifications again; these don't fire a second time.
  const _ovShownNotif = new Set();
  // Shown on another screen (Easy Alerts & Popups): key → when this page heard of it. Counts as shown here only after
  // 30 s, so a notification arriving now still shows on every open screen; a page opened later doesn't show it again.
  const _ovShownElsewhere = new Map();
  const _ovNotifKey = (eid, es) => (es?.attributes?.notification_type ? `${eid}@${es.attributes.created_at || ""}` : "");
  function _ovWasShown(key) {
    if (!key) return false;
    if (_ovShownNotif.has(key)) return true;
    const at = _ovShownElsewhere.get(key);
    return at != null && Date.now() - at > 30000;
  }
  function _ovMarkShown(key) {
    if (!key) return;
    if (!_ovShownNotif.has(key) && _eapOn) _eapSend({ type: `${_eapPfx}/sync`, data: { action: "shown", key, deviceId: _deviceId() } });
    _ovShownNotif.add(key);
    if (_ovShownNotif.size > 500) _ovShownNotif.delete(_ovShownNotif.values().next().value);
  }

  // Rotation slides for a many-entity alert, shown the way the card shows it: one slide
  // with group_message when grouped (and at least group_min match), else one slide per
  // matching entity, at most _OV_ROT_MAX per alert (the last one says "+N more").
  const _OV_ROT_MAX = 10;
  function _ovFilterRotationItems(hass, a, i, reg, tLang) {
    const matches = _findAllFilterMatches(hass, a)
      .filter(([eid, es]) => !_ovTooOld(reg.config, a, es) && !_ovWasShown(_ovNotifKey(eid, es)) && !_ovMuted(hass, a, eid));
    if (!matches.length) return [];
    const cat     = _atcCat(a);
    const rawIcon = a.icon || (THEME_META[a.theme] || {}).icon || "mdi:bell";
    const icon    = /^[\w-]+:/.test(rawIcon)
      ? `<ha-icon icon="${rawIcon}"${a.icon_color ? ` style="color:${a.icon_color}"` : ""}></ha-icon>` : rawIcon;
    const badge   = a.show_badge === false ? "" : (_ovEsc(a.badge_label || "") || ({ critical: tLang.critical, warning: tLang.warning_label, ok: tLang.success_label, low: tLang.low_label || "Low" }[cat] ?? tLang.info_label));
    const L = _libLook(a, reg.config, icon, badge, cat, hass, tLang);
    const base = { icon: L.icon, cat: L.cat, badge: L.badge, cfg: L.cfg, theme: L.theme, cameraUrl: null, cameraLive: false, camHass: hass, camState: null };
    const names = matches.map(([eid, es]) => es?.attributes?.friendly_name || eid);
    if (a.group && matches.length >= (a.group_min || 3)) {
      const sub = (t) => String(t || "").replace(/\{count\}/g, matches.length).replace(/\{names\}/g, names.join(", "));
      const msg = _resolveMsg(hass, { ...a, entity: undefined, message: sub(a.group_message || "{count} alert") });
      const secondary = a.group_secondary_text ? _resolveMsg(hass, { ...a, entity: undefined, message: sub(a.group_secondary_text), badge_label: "" }) : "";
      return [{ ...base, dedupeKey: "g:" + i, msg, secondary }];
    }
    const shown = matches.slice(0, _OV_ROT_MAX);
    return shown.map(([eid, fes], k) => {
      const fname = names[k];
      const msg = _resolveMsg(hass, { ...a, entity: eid, message: _ovEntityRaw(hass, a, eid, a.message || "") }) || fname;
      let secondary = "";
      if (a.show_filter_name !== false) secondary = _ATC_NOTIFY.isNotification(eid, fes) ? String(fes.attributes?.message || "")
        : a.show_filter_state ? `${fname}: ${_ovFmtState(hass, fes, a.attribute || null)}` : fname;
      if (a.secondary_text) {
        const st = _atcNotificationPlaceholders(_ovEntityRaw(hass, a, eid, a.secondary_text), fes).replace(/\s+/g, " ").trim();
        if (st && !/\{\{|\{%/.test(st)) secondary = [secondary, st].filter(Boolean).join("\n");
      }
      if (secondary === msg) secondary = ""; // (a notification with no title: its message once)
      if (k === shown.length - 1 && matches.length > shown.length) {
        secondary = [secondary, `+${matches.length - shown.length} ${tLang.more_label || "more"}`].filter(Boolean).join(" · ");
      }
      return { ...base, dedupeKey: "f:" + i + ":" + eid, msg, secondary, notifKey: _ovNotifKey(eid, fes) };
    });
  }

  // on_change alerts (#245 upstream): a state change shows on one watcher check only, so
  // the next check (2 s later) saw the alert as cleared and hid the banner. The moment of
  // the change is remembered and the alert stays active for auto_dismiss_after seconds, or,
  // without it, until the banner is closed (overlay duration when it can't be closed).
  const _ovChangeAt = new Map(); // "cardId:i" → ms
  function _ovClearChanges(id) { for (const k of [..._ovChangeAt.keys()]) if (k.startsWith(id + ":")) _ovChangeAt.delete(k); }
  function _evalAlert(hass, a, prevMap, id, i, cfg) {
    if (!a.entity && !_atcIsFilterAlert(a)) return false;
    if (a.on_change && a.entity) {
      if (a.enabled === false || !_evalVisibleTo(hass, a) || !_evalTimeRange(a)) return false;
      const key = a.entity + (a.attribute || "");
      const cur  = _getVal(hass, a.entity, a.attribute);
      const prev = prevMap.get(key);
      const changed = cur != null && prev !== undefined && cur !== prev;
      if (id == null) return changed;
      const ck = id + ":" + i;
      if (changed) {
        _ovChangeAt.set(ck, Date.now());
        _bases.get(id)?.delete(i);                       // a new change shows the banner again
        _rotDone.get(id)?.delete("e:" + a.entity + ":" + i);
      }
      const at = _ovChangeAt.get(ck);
      if (at == null) return false;
      let ttl = Number(a.auto_dismiss_after) > 0 ? Number(a.auto_dismiss_after) : null;
      if (ttl == null && cfg?.overlay_dismissible === false) {
        const d = cfg.overlay_duration != null ? Number(cfg.overlay_duration) : 8;
        ttl = d > 0 ? d : 8;
      }
      if (ttl != null && Date.now() - at >= ttl * 1000) { _ovChangeAt.delete(ck); return false; }
      return true;
    }
    return _atcAlertMatches(hass, a, _ovCtx(hass)).length > 0;
  }

  function _resolveMsg(hass, a) {
    let msg = a.message || "";
    const es = a.entity ? hass.states[a.entity] : null;
    const entityEntry = a.entity ? hass.entities?.[a.entity] : null;
    const deviceId   = entityEntry?.device_id ?? null;
    const dev        = deviceId ? hass.devices?.[deviceId] : null;
    const deviceName = dev ? (dev.name_by_user || dev.name || "") : "";
    const areaId     = entityEntry?.area_id || dev?.area_id || null;
    const areaName   = areaId ? (hass.areas?.[areaId]?.name || "") : "";
    // Resolve {placeholders} first so _evalTemplate sees real entity IDs
    msg = msg
      .replace(/\{state\}/g,  es ? _ovFmtState(hass, es, null) : "")
      .replace(/\{name\}/g,   es?.attributes?.friendly_name || a.entity || "")
      .replace(/\{entity\}/g, a.entity || "")
      .replace(/\{device\}/g, deviceName)
      .replace(/\{area\}/g,   areaName)
      .replace(/\{timer\}/g,  "");
    // Try to evaluate supported {{ }} template patterns directly from hass.states
    const evaluated = _evalTemplate(hass, msg);
    if (evaluated !== null) {
      msg = evaluated;
    } else {
      // Unsupported syntax — strip control blocks, replace remaining {{ }} with …
      msg = msg
        .replace(/\{%-?\s*[\s\S]*?-?%\}/g, "")
        .replace(/\{\{[\s\S]*?\}\}/g, "…");
    }
    msg = es ? _atcNotificationPlaceholders(msg, es) : msg;
    return msg.replace(/\s+/g, " ").trim() || a.badge_label || es?.attributes?.friendly_name || a.entity || "";
  }


  // Resolves {placeholders} only — used to pre-substitute before sending to HA engine.
  function _resolvePlaceholders(hass, a, raw) {
    const es = a.entity ? hass.states[a.entity] : null;
    const entityEntry = a.entity ? hass.entities?.[a.entity] : null;
    const deviceId   = entityEntry?.device_id ?? null;
    const dev        = deviceId ? hass.devices?.[deviceId] : null;
    const deviceName = dev ? (dev.name_by_user || dev.name || "") : "";
    const areaId     = entityEntry?.area_id || dev?.area_id || null;
    const areaName   = areaId ? (hass.areas?.[areaId]?.name || "") : "";
    return raw
      .replace(/\{state\}/g,  es ? _ovFmtState(hass, es, null) : "")
      .replace(/\{name\}/g,   es?.attributes?.friendly_name || a.entity || "")
      .replace(/\{entity\}/g, a.entity || "")
      .replace(/\{device\}/g, deviceName)
      .replace(/\{area\}/g,   areaName)
      .replace(/\{timer\}/g,  "");
  }

  // Message for one entity matched by a many-entity alert (device class / filter / rule set):
  // {state} honours the alert's attribute; {name}/{entity}/{device}/{area} come from the
  // matched entity, like the card shows them (#241 upstream: {area} stayed literal).
  /** A banner's text for one entity: its templates rendered, then {state} {name} {entity} {device} {area}, and for a
   *  notification {title} {message} {sent_by} {sent_to} (never rendered as a template). */
  function _ovText(hass, a, eid, raw) {
    const r = _ovEntityRaw(hass, a, eid, raw);
    const es = eid ? hass.states?.[eid] : null;
    const tidy = (m) => _atcNotificationPlaceholders(String(m ?? ""), es).replace(/\s+/g, " ").trim();
    if (!(r.includes("{{") || r.includes("{%"))) return Promise.resolve(tidy(r));
    const quick = _evalTemplate(hass, r);
    return quick !== null ? Promise.resolve(tidy(quick)) : _resolveMsgAsync(hass, { ...a, entity: eid, message: r }).then(tidy, () => tidy(r));
  }

  function _ovEntityRaw(hass, a, eid, raw) {
    const es = hass.states?.[eid];
    const st = es ? _ovFmtState(hass, es, a.attribute || null) : "";
    return _resolvePlaceholders(hass, { ...a, entity: eid }, String(raw ?? "").replace(/\{state\}/g, st));
  }

  // Resolves the alert message asynchronously, using HA's WebSocket render_template
  // for complex Jinja2 expressions. Falls back to synchronous _resolveMsg on error/timeout.
  function _resolveMsgAsync(hass, a) {
    const es = a.entity ? hass.states?.[a.entity] : null;
    return _resolveMsgAsyncBase(hass, a).then(m => (es ? _atcNotificationPlaceholders(m, es) : m));
  }

  function _resolveMsgAsyncBase(hass, a) {
    const fallback = _resolveMsg(hass, a);
    const raw = a.message || "";
    if (!raw.includes("{{") && !raw.includes("{%")) return Promise.resolve(fallback);
    // Substitute {placeholders} before sending to HA so {entity} becomes the real ID
    const tpl = _resolvePlaceholders(hass, a, raw);
    // Fast synchronous path for simple supported patterns
    const quick = _evalTemplate(hass, tpl);
    if (quick !== null) return Promise.resolve(quick.replace(/\s+/g, " ").trim() || fallback);
    // Complex template — render server-side via WebSocket
    return new Promise((resolve) => {
      let done = false;
      const finish = (val) => { if (!done) { done = true; resolve(val || fallback); } };
      const timer = setTimeout(() => finish(fallback), 3000);
      try {
        let unsubFn;
        hass.connection.subscribeMessage(
          (result) => {
            clearTimeout(timer);
            try { unsubFn?.(); } catch (_) {}
            finish((result.result ?? "").replace(/\s+/g, " ").trim());
          },
          { type: "render_template", template: tpl, variables: {}, strict: false }
        ).then(u => {
          unsubFn = u;
          // Unsubscribe after first result — we only need a one-shot render
          setTimeout(() => { try { u(); } catch (_) {} }, 500);
        }).catch(() => finish(fallback));
      } catch (_) { finish(fallback); }
    });
  }

  // Easy Alerts & Popups' alerts this device already showed as a banner, each time it started (its start from Home
  // Assistant, else its entity's last change): not again after a reload, a reconnect or a library change. Kept per
  // browser, 7 days, at most 600.
  const _SEEN_KEY = "eac-seen-v1";
  let _seen = null;
  function _seenMap() {
    if (_seen) return _seen;
    try { _seen = JSON.parse(localStorage.getItem(_SEEN_KEY) || "{}") || {}; } catch (_) { _seen = {}; }
    const old = Date.now() - 7 * 86400000;
    for (const [k, v] of Object.entries(_seen)) if (!(v > old)) delete _seen[k];
    return _seen;
  }
  function _seenKey(hass, a, eid) {
    const aid = a?._srv?.i;
    if (!aid || !eid) return "";
    const tk = `${eid}||${a.attribute || ""}||${a.operator || "="}||${a.state === undefined ? "undefined" : JSON.stringify(a.state)}`;
    const ts = _ATC_SRV.t?.[tk]?.ts || hass?.states?.[eid]?.last_changed || "";
    return ts ? `${aid}|${tk}|${ts}` : "";
  }
  const _wasSeen = (k) => !!k && !!_seenMap()[k];
  function _markSeen(k) {
    if (!k) return;
    const m = _seenMap();
    m[k] = Date.now();
    const keys = Object.keys(m);
    if (keys.length > 600) for (const x of keys.sort((p, q) => m[p] - m[q]).slice(0, keys.length - 600)) delete m[x];
    try { localStorage.setItem(_SEEN_KEY, JSON.stringify(m)); } catch (_) {}
  }

  /** Tells Easy Alerts & Popups this screen showed a banner (its Activity tab's Banners list and diagnostics). */
  /** Saves the registrations of cards with their own alerts (#222), so their banners show on every view after a
   *  reload. Cards of Easy Alerts & Popups' targets aren't saved: Home Assistant sends those. */
  function _ovSaveRegs() {
    try {
      const out = [];
      for (const [rid, r] of _regs) {
        if (!r.config?.overlay_mode || r.server || r.config?.profile || r.config?.__srv) continue;
        out.push({ id: rid, alerts: r.alerts, config: r.config, lang: r.lang, savedAt: r.restored ? r.savedAt : Date.now() });
      }
      if (!out.length) localStorage.removeItem("eac-overlay-regs");
      else { const payload = JSON.stringify(out); if (payload.length < 500000) localStorage.setItem("eac-overlay-regs", payload); }
    } catch (_) {}
  }
  /** A screen that gets banners from Easy Alerts & Popups' targets drops saved copies of cards not on it this time:
   *  an old card (often one since turned into a target card) would otherwise keep showing its own banners, and
   *  rotating them, on every view for 30 days. */
  function _ovDropRestored() {
    let n = 0;
    for (const [rid, r] of [..._regs]) {
      if (!r.restored || r.server) continue;
      if (_rotation?.cardId === rid) _hide();
      _regs.delete(rid); _prevS.delete(rid); _bases.delete(rid); _filterNotified.delete(rid); _rotDone.delete(rid); _ovClearChanges(rid); n++;
    }
    if (n) _ovSaveRegs();
    return n;
  }

  function _bannerReport(reg, id, a, eid, why) {
    try {
      _eapSend({ type: `${_eapPfx}/banner_log`, device_id: _deviceId(), alert: String(a?._srv?.i || a?.name || "").slice(0, 80),
        entity: String(eid || "").slice(0, 160), message: String(a?.message || "").slice(0, 200),
        source: reg.server ? "targets" : `card ${String(id).slice(0, 30)}`, why: String(why || "").slice(0, 200),
        view: String(window.location?.pathname || "").slice(0, 160) });
    } catch (_) {}
  }

  function _tick() {
    _muteCache = null;
    const rawHass = _getHass();
    if (!rawHass) return;
    _pushEnsure(rawHass); // follows reconnects to a new connection
    let notifyHass = null; // rawHass + synthetic notification entities, built on first use
    const ppOpen = _ppOpen();
    // What Home Assistant shows here already: a card's own (or an old saved card's) alert on the same entity doesn't
    // show a second banner
    const srvReg = _regs.get("srv:here");
    const srvKeys = srvReg ? new Set(srvReg.alerts.map(_atcAlertKey).filter(Boolean)) : null;
    for (const [id, reg] of _regs) {
      try {
        if (!reg.config?.overlay_mode) continue;
        // Supersede: while a card popup is open, cards outside it wait (nothing is marked shown,
        // so what is still active shows once it closes). Cards inside it run as usual.
        const cardPopup = reg.config.overlay_content === "card" && !!reg.config.overlay_card && !_insidePopup(reg.element);
        if (ppOpen && !cardPopup && !_insidePopup(reg.element)) continue; // banners wait; a newer popup replaces it
        // Only cards with a notification rule set see notifications.
        let hass = rawHass;
        if (_atcUsesNotifications(reg.config)) {
          _ATC_NOTIFY.setRetention(reg.config.notifications_retention);
          hass = notifyHass || (notifyHass = _atcHassFor(reg.config, rawHass));
        }
        const prevMap  = _prevS.get(id) || new Map();
        const newMap   = new Map();
        for (const a of reg.alerts) {
          if (a.entity) newMap.set(a.entity + (a.attribute || ""), _getVal(hass, a.entity, a.attribute));
        }
        const isFirst = !_prevS.has(id);
        _prevS.set(id, newMap);

        const curActive = new Set(), held = new Set();
        reg.alerts.forEach((a, i) => {
          try {
            if (!_evalAlert(hass, a, prevMap, id, i, reg.config) || (!_atcIsFilterAlert(a) && _ovMuted(hass, a, a.entity))) {
              // Condition false — cancel any pending trigger_delay
              const dk = id + ":" + i;
              if (_ovDelayTimers.has(dk)) { clearTimeout(_ovDelayTimers.get(dk)); _ovDelayTimers.delete(dk); }
              _ovDelayActive.delete(dk);
              return;
            }
            // Per-alert overlay exclusion (#160)
            if (a.overlay === false) return;
            if (srvKeys && !reg.server && srvKeys.has(_atcAlertKey(a))) return;
            if (reg.server && _heldHere(reg, i, _atcCat(a), !!(a.popup && _eapNamed?.[String(a.popup).trim().toLowerCase()]))) { held.add(i); return; }
            // Global priority gate (#160)
            if (reg.config?.overlay_min_priority != null && (_atcNumPrio(a.priority) ?? 3) > reg.config.overlay_min_priority) return;
            if (a.trigger_delay) {
              const dk = id + ":" + i;
              if (_ovDelayActive.has(dk)) {
                curActive.add(i); // delay already elapsed
              } else if (!_ovDelayTimers.has(dk)) {
                // Use max last_changed across primary + condition entities (#107)
                const primEs = a.entity ? hass.states[a.entity] : null;
                let latestLc = primEs?.last_changed ? new Date(primEs.last_changed).getTime() : 0;
                if (Array.isArray(a.conditions)) {
                  for (const cond of a.conditions) {
                    const ces = cond.entity ? hass.states[cond.entity] : null;
                    if (ces?.last_changed) {
                      const t = new Date(ces.last_changed).getTime();
                      if (t > latestLc) latestLc = t;
                    }
                  }
                }
                const elapsed = latestLc ? (Date.now() - latestLc) / 1000 : 0;
                const remaining = Math.max(0, a.trigger_delay - elapsed);
                _ovDelayTimers.set(dk, setTimeout(() => {
                  _ovDelayActive.add(dk);
                  _ovDelayTimers.delete(dk);
                }, remaining * 1000));
              }
              // still waiting — don't add to curActive yet
            } else {
              curActive.add(i);
            }
          } catch (_) {}
        });

        // Bug #135 fix 2: if the overlay is showing an alert from THIS registration
        // and that alert is now inactive, dismiss the banner immediately.
        // #229 skip: when rotation is active for this card the alertIdx is the
        // sentinel -1 (not a real index) — the rotation branch below handles
        // its own lifecycle (_hide when curActive becomes empty), so we must
        // not call _hide here or every tick would kill the rotation timer and
        // restart it from index 0, producing the "only first alert, flashing"
        // symptom reported in #229 by @ThomDyson.
        const isRotatingThisCard = _rotation && _rotation.cardId === id;
        if (!isRotatingThisCard && _currentWatcherAlert && _currentWatcherAlert.id === id && (!curActive.has(_currentWatcherAlert.alertIdx)
            || (_currentWatcherAlert.eid && _ovMuted(hass, reg.alerts[_currentWatcherAlert.alertIdx], _currentWatcherAlert.eid)))) {
          _hide();
        }

        const prevActive = _bases.get(id) || new Set();
        // newBases = (prevActive ∩ curActive): keeps already-notified active alerts,
        // drops deactivated ones so they can re-fire when they become active again.
        // Newly-active alerts are added one per tick as they are shown.
        const newBases = new Set();
        for (const pi of prevActive) { if (curActive.has(pi)) newBases.add(pi); }
        // Shown by a card on this view: counted as shown, so leaving the view doesn't bring them up as banners
        for (const i of held) {
          newBases.add(i);
          const a = reg.alerts[i];
          if (_atcIsFilterAlert(a)) {
            const fn = _filterNotified.get(id) || new Map(), ids = fn.get(i) || new Set();
            for (const [eid] of _findAllFilterMatches(hass, a)) ids.add(eid);
            fn.set(i, ids); _filterNotified.set(id, fn);
          }
        }
        _bases.set(id, newBases);

        // First tick = baseline: record current state, don't fire.
        // If the card is already mounted at baseline, stamp all currently-active alerts
        // immediately so the second tick doesn't re-fire them (prevents overlay on page load
        // when condition was already active and card is on screen).
        const el = reg.element;
        if (isFirst) {
          if (el && (el._mounted || el.isConnected)) {
            const cfnFirst = _filterNotified.get(id) || new Map();
            for (const i of curActive) {
              newBases.add(i);
              const a = reg.alerts[i];
              if (_atcIsFilterAlert(a)) {
                const notifiedEids = cfnFirst.get(i) || new Set();
                for (const [eid] of _findAllFilterMatches(hass, a)) notifiedEids.add(eid);
                cfnFirst.set(i, notifiedEids);
              }
            }
            _filterNotified.set(id, cfnFirst);
            _bases.set(id, newBases);
          }
          continue;
        }

        // Card is visible on the current view — watcher must not fire.
        // Also stamp all currently-active alerts into bases so a brief unmount
        // (e.g. config save in editor) doesn't re-fire already-visible alerts.
        // A card popup is the exception: it opens on the card's own view too.
        if (el && (el._mounted || el.isConnected) && !cardPopup) {
          const cardFN = _filterNotified.get(id) || new Map();
          for (const i of curActive) {
            newBases.add(i);
            const a = reg.alerts[i];
            if (_atcIsFilterAlert(a)) {
              const notifiedEids = cardFN.get(i) || new Set();
              for (const [eid] of _findAllFilterMatches(hass, a)) notifiedEids.add(eid);
              cardFN.set(i, notifiedEids);
            }
          }
          _filterNotified.set(id, cardFN);
          _bases.set(id, newBases);
          continue;
        }

        // For filter-mode alerts: remove entities from _filterNotified that no longer match
        // so they can re-fire the overlay if they become active again.
        {
          const cardFN = _filterNotified.get(id);
          if (cardFN) {
            for (const [fi, notifiedEids] of cardFN) {
              if (!curActive.has(fi)) { cardFN.delete(fi); continue; } // whole alert inactive — clear
              const a = reg.alerts[fi];
              if (!a || a.entity) continue;
              const currentEids = new Set(_findAllFilterMatches(hass, a).map(([eid]) => eid));
              for (const eid of [...notifiedEids]) { if (!currentEids.has(eid)) notifiedEids.delete(eid); }
            }
          }
        }

        // #221: rotation mode — cycle the overlay through ALL currently active
        // alerts for this card instead of firing them one-by-one with dedup.
        // Many-entity alerts (device class / filter / rule set) are included: one
        // slide per matching entity, or one group slide when the alert is grouped.
        if (reg.config?.overlay_rotation) {
          const items = [];
          const tLang = T[reg.lang] || T.en;
          for (const i of curActive) {
            const a = reg.alerts[i];
            if (!a) continue;
            if (a.overlay === false) continue;
            if (reg.config.overlay_min_priority != null && (_atcNumPrio(a.priority) ?? 3) > reg.config.overlay_min_priority) continue;
            if (_atcIsFilterAlert(a)) { items.push(..._ovFilterRotationItems(hass, a, i, reg, tLang)); newBases.add(i); continue; }
            const cat     = _atcCat(a);
            const rawIcon = a.icon || (THEME_META[a.theme] || {}).icon || "mdi:bell";
            const icon    = (rawIcon && /^[\w-]+:/.test(rawIcon))
              ? `<ha-icon icon="${rawIcon}"${a.icon_color ? ` style="color:${a.icon_color}"` : ""}></ha-icon>`
              : rawIcon;
            const badge   = a.show_badge === false ? "" : (_ovEsc(a.badge_label || "") || ({ critical: tLang.critical, warning: tLang.warning_label, ok: tLang.success_label, low: tLang.low_label || "Low" }[cat] ?? tLang.info_label));
            const msg     = _resolveMsg(hass, a);
            const entityPart = (() => {
              if (!a.secondary_entity) return "";
              const es = hass.states[a.secondary_entity];
              if (!es) return "";
              const st = _ovFmtState(hass, es, a.secondary_attribute || null);
              return a.show_secondary_name ? `${es.attributes?.friendly_name || a.secondary_entity} ${st}` : st;
            })();
            const cameraLive = !!a.camera_live;
            const camState   = (a.camera_entity && cameraLive) ? (hass.states[a.camera_entity] || null) : null;
            const camUrl     = (a.camera_entity && !cameraLive) ? (hass.states[a.camera_entity]?.attributes?.entity_picture || null) : null;
            const L = _libLook(a, reg.config, icon, badge, cat, hass, tLang); // rotations use the banner library too
            items.push({
              dedupeKey: "e:" + (a.entity || "") + ":" + i,
              icon: L.icon, cat: L.cat, badge: L.badge, msg,
              cfg: L.cfg, theme: L.theme,
              secondary: entityPart,
              cameraUrl: camUrl, cameraLive, camHass: hass, camState,
            });
            newBases.add(i);
          }
          {
            const done = _rotDone.get(id);
            if (done) {
              const live = new Set(items.map((x) => x.dedupeKey));
              for (const k of [...done]) if (!live.has(k)) done.delete(k); // cleared → may show again
              const fresh = items.filter((x) => !done.has(x.dedupeKey));
              items.length = 0; items.push(...fresh);
            }
          }
          if (items.length) {
            if (!_updateRotationItems(id, items)) { _startRotation(id, items, reg.config); _bannerReport(reg, id, { name: "rotation" }, items.map((x) => x.dedupeKey).join(", "), `a rotation of ${items.length} (the card's "Rotate between multiple alerts")`); }
            _currentWatcherAlert = { id, alertIdx: -1 }; // sentinel so hideIfFromCard works
            _bases.set(id, newBases);
            continue;
          }
          // No active items for this card — stop rotation if we were running one.
          if (_rotation && _rotation.cardId === id) _hide();
          _bases.set(id, newBases);
          continue;
        }

        for (const i of curActive) {
          const a = reg.alerts[i];
          const isFilterMode = _atcIsFilterAlert(a);

          // ── Filter-mode alerts: fire one overlay per matching entity ──────────
          if (isFilterMode && a.group) { // a summary slide: one banner for all its matches (once at least group_min)
            const items = _ovFilterRotationItems(hass, a, i, reg, T[reg.lang] || T.en);
            if (items.length === 1 && items[0].dedupeKey === "g:" + i) {
              const cardFN = _filterNotified.get(id) || new Map();
              const notifiedEids = cardFN.get(i) || new Set();
              const all = _findAllFilterMatches(hass, a).map(([e]) => e);
              const fresh = all.filter((e) => !notifiedEids.has(e) && !_ovMuted(hass, a, e) && !(reg.server && _wasSeen(_seenKey(hass, a, e))));
              for (const e of all) notifiedEids.add(e);
              if (reg.server && fresh.length) for (const e of all) _markSeen(_seenKey(hass, a, e));
              cardFN.set(i, notifiedEids); _filterNotified.set(id, cardFN);
              newBases.add(i);
              const gk = id + ":g:" + i + ":" + all.length;
              if (fresh.length && !_isDupe(gk)) {
                const it = items[0];
                _bannerReport(reg, id, a, fresh.join(", "), `summary of ${all.length} (new: ${fresh.length})`);
                _currentWatcherAlert = { id, alertIdx: i };
                if (reg.server && !_hereNow4Sound()) _atcPlaySound(a);
                try { _paint(it.icon, it.cat, it.badge, it.msg, it.cfg, it.theme, it.secondary, null, false, hass, null); } catch (_) {}
                break; // one overlay per tick total
              }
              continue;
            }
          }
          if (isFilterMode) {
            const allMatches = _findAllFilterMatches(hass, a);
            const cardFN = _filterNotified.get(id) || new Map();
            const notifiedEids = cardFN.get(i) || new Set();
            let firedFilter = false;
            for (const [eid, fes] of allMatches) {
              if (notifiedEids.has(eid)) continue;
              if (_ovMuted(hass, a, eid)) continue;
              const nKey = _ovNotifKey(eid, fes);
              if (_ovTooOld(reg.config, a, fes) || (nKey && _ovWasShown(nKey))) { notifiedEids.add(eid); continue; }
              const key = id + ":" + eid + ":" + i;
              if (_isDupe(key)) { notifiedEids.add(eid); continue; }
              const sk = reg.server ? _seenKey(hass, a, eid) : "";
              if (_wasSeen(sk)) { notifiedEids.add(eid); continue; } // shown on this device already, this time it started
              if (firedFilter) break; // one overlay per tick; remaining entities fire on next ticks
              _markSeen(sk);
              _bannerReport(reg, id, a, eid, `a new match${fes.attributes?.notification_type ? ` (notification sent ${fes.attributes.created_at || ""}${fes.attributes.duplicate_of ? `, copy of ${fes.attributes.duplicate_of}` : ""}${(fes.attributes.run_earlier || []).length ? `, same run as ${fes.attributes.run_earlier.join(", ")}` : ""})` : ""}`);
              const fname  = fes.attributes?.friendly_name || eid;
              const fstate = _ovFmtState(hass, fes, a.attribute || null);
              const filterMsgPromise = _ovText(hass, a, eid, a.message || "").then((m) => m || fname);
              // the line under it (as the card's): a notification's message, or the matched entity's name (and state)
              let filterSecondary = "";
              if (a.show_filter_name !== false) filterSecondary = _ATC_NOTIFY.isNotification(eid, fes)
                ? String(fes.attributes?.message || "") : a.show_filter_state ? `${fname}: ${fstate}` : fname;
              const filterSecTextPromise = a.secondary_text ? _ovText(hass, a, eid, a.secondary_text) : Promise.resolve("");
              const cat     = _atcCat(a);
              const rawIcon = a.icon || (THEME_META[a.theme] || {}).icon || "mdi:bell";
              const icon    = (rawIcon && /^[\w-]+:/.test(rawIcon))
                ? `<ha-icon icon="${rawIcon}"${a.icon_color ? ` style="color:${a.icon_color}"` : ""}></ha-icon>` : rawIcon;
              const tLang  = T[reg.lang] || T.en;
              const badge  = a.show_badge === false ? "" : (_ovEsc(a.badge_label || "") || ({ critical: tLang.critical, warning: tLang.warning_label, ok: tLang.success_label, low: tLang.low_label || "Low" }[cat] ?? tLang.info_label));
              const cameraLive = !!a.camera_live;
              const camState   = (a.camera_entity && cameraLive) ? (hass.states[a.camera_entity] || null) : null;
              const camUrl     = (a.camera_entity && !cameraLive) ? (hass.states[a.camera_entity]?.attributes?.entity_picture || null) : null;
              const { cfg: paintCfg, theme: paintTheme, icon: libIcon, badge: libBadge, cat: libCat } = _libLook(a, reg.config, icon, badge, cat, hass, tLang);
              notifiedEids.add(eid);
              _ovMarkShown(nKey);
              _currentWatcherAlert = { id, alertIdx: i, eid };
              firedFilter = true;
              if (reg.server && !_hereNow4Sound()) _atcPlaySound(a);
              Promise.all([filterMsgPromise, filterSecTextPromise]).then(([resolvedMsg, secText]) => {
                const parts = [filterSecondary, secText].filter((x, k, l) => x && l.indexOf(x) === k && x !== resolvedMsg);
                try { _paint(libIcon, libCat, libBadge, resolvedMsg || fname, paintCfg, paintTheme, parts.join("\n"), camUrl, cameraLive, hass, camState); } catch (_) {}
              });
            }
            cardFN.set(i, notifiedEids);
            _filterNotified.set(id, cardFN);
            newBases.add(i);
            if (firedFilter) break; // one overlay per tick total
            continue;
          }

          // ── Single-entity alerts ──────────────────────────────────────────────
          if (newBases.has(i)) continue; // already notified or was already active
          const key = "e:" + _atcAlertKey(a) + ":" + i;
          if (_isDupe(key)) continue;
          if (reg.server) { // shown on this device already, this time it started: not again
            const sk = _seenKey(hass, a, a.entity);
            if (_wasSeen(sk)) { newBases.add(i); continue; }
            _markSeen(sk);
          }
          _bannerReport(reg, id, a, a.entity, isFirst ? "on when the page opened" : "it started");
          const cat     = _atcCat(a);
          const rawIcon = a.icon || (THEME_META[a.theme] || {}).icon || "mdi:bell";
          const icon    = (rawIcon && /^[\w-]+:/.test(rawIcon))
            ? `<ha-icon icon="${rawIcon}"${a.icon_color ? ` style="color:${a.icon_color}"` : ""}></ha-icon>`
            : rawIcon;
          const tLang  = T[reg.lang] || T.en;
          const badge  = a.show_badge === false ? "" : (_ovEsc(a.badge_label || "") || ({ critical: tLang.critical, warning: tLang.warning_label, ok: tLang.success_label, low: tLang.low_label || "Low" }[cat] ?? tLang.info_label));
          const msgPromise = _resolveMsgAsync(hass, a);
          const entityPart = (() => {
            if (!a.secondary_entity) return "";
            const es = hass.states[a.secondary_entity];
            if (!es) return "";
            const st = _ovFmtState(hass, es, a.secondary_attribute || null);
            return a.show_secondary_name ? `${es.attributes?.friendly_name || a.secondary_entity} ${st}` : st;
          })();
          const secondaryTextPromise = a.secondary_text ? _ovText(hass, a, a.entity, a.secondary_text) : Promise.resolve("");
          const cameraLive = !!a.camera_live;
          const camState   = (a.camera_entity && cameraLive) ? (hass.states[a.camera_entity] || null) : null;
          const camUrl     = (a.camera_entity && !cameraLive) ? (hass.states[a.camera_entity]?.attributes?.entity_picture || null) : null;
          const { cfg: paintCfg, theme: paintTheme, icon: libIcon, badge: libBadge, cat: libCat } = _libLook(a, reg.config, icon, badge, cat, hass, tLang);
          _currentWatcherAlert = { id, alertIdx: i };
          newBases.add(i); // mark as notified synchronously — prevents re-firing on next tick
          if (reg.server && !_hereNow4Sound()) _atcPlaySound(a);
          Promise.all([msgPromise, secondaryTextPromise]).then(([resolvedMsg, resolvedSecondary]) => {
            const resolvedParts = [];
            if (resolvedSecondary) resolvedParts.push(resolvedSecondary);
            if (entityPart)        resolvedParts.push(entityPart);
            try { _paint(libIcon, libCat, libBadge, resolvedMsg, paintCfg, paintTheme, resolvedParts.join("\n"), camUrl, cameraLive, hass, camState); } catch (_) {}
          });
          break; // one overlay per tick
        }
      } catch (_) {}
    }
  }

  // ── Public API ─────────────────────────────────────────────────────────────
  return {
    // Called by the card when it detects a new alert itself (same-view, immediate)
    showDirect(icon, cat, badge, msg, cfg, dedupeKey, theme, secondary, cameraUrl, cameraLive, camHass, camState) {
      try { if (!_isDupe(dedupeKey)) _paint(icon, cat, badge, msg, cfg, theme, secondary, cameraUrl, cameraLive, camHass, camState); } catch (_) {}
    },
    // Card is visible — suppress watcher for this alert without showing the banner
    suppress(dedupeKey) {
      try { _lastKey = dedupeKey; _lastAt = Date.now(); } catch (_) {}
    },
    hide: _hide,
    _fitWidth: _ppFitWidth,
    _prepCard: (card, hass) => Promise.resolve(_ppPrepCard(card, hass)),
    _report: (ev) => _onReport(ev),
    _viewCard: (hass, ref, section) => _viewCard(hass, ref, section),
    // This device's name for Easy Alerts & Popups' devices: target (editor, Overlay page)
    deviceName: () => { try { return localStorage.getItem(_EAP_NAME_KEY) || ""; } catch (_) { return ""; } },
    defaultDeviceName: () => _deviceName(),
    setDeviceName: (name) => {
      try {
        const v = String(name || "").trim().slice(0, 64);
        if (v) localStorage.setItem(_EAP_NAME_KEY, v); else localStorage.removeItem(_EAP_NAME_KEY);
        _eapEnsure(_getHass(), true); // tell the integration the new name
      } catch (_) {}
    },
    integrationOn: () => _eapOn,
    dismissNotification: (eid) => _eapSend({ type: `${_eapPfx}/notification_dismiss`, entity_id: eid }),
    clearHistory: (ids) => _eapSend({ type: `${_eapPfx}/history_clear`, ...(ids ? { ids } : {}) }),
    bannerElement: (d, hass) => _bannerElement(d || {}, hass),
    bannerCss: () => { _ensureStyle(); return _style.textContent + (_ead ? _ead.DESIGN_CSS : ""); },
    loadDesigns: () => _eadLoad(),
    designs: () => (_ead ? _ead.designList() : []),
    feed: (cfg) => JSON.parse(JSON.stringify(_feed(cfg))),
    targets: () => Object.keys(_eapLib?.targets || {}).sort(),
    cardIds: () => [...new Set(Object.values(_eapLib?.targets || {}).flatMap((t) => t.cards || []))].sort(),
    here: () => ({ ..._eapHere }),
    library: () => (_eapLib ? JSON.parse(JSON.stringify(_eapLib)) : null),
    libraryKnown: () => _eapLib !== null,
    popups: () => Object.keys(_eapNamed || {}).sort(),
    popup: (n) => { const p = _eapNamed?.[String(n || "").trim().toLowerCase()]; return p ? JSON.parse(JSON.stringify(p)) : null; },
    banners: () => Object.keys(_eapBanners || {}).sort(),
    styles: () => Object.keys(_eapStyles).sort(),
    style: (n) => { const st = _styleGet(String(n || "").trim()); return st ? { ...st } : null; },
    banner: (n) => { const b = _eapBanners?.[String(n || "").trim().toLowerCase()]; return b ? { ...b } : null; },
    /** Send a snooze / dismiss through Easy Alerts & Popups; false when it isn't there (use the event). */
    syncSend: (data) => { if (!_eapOn || !_eapConn) return false; _eapSend({ type: `${_eapPfx}/sync`, data }); return true; },
    closePopup: () => _ppClose(),
    popupOpen: () => _ppOpen(),
    // Editor "Test overlay": paint the real banner now with this config, for one alert or a
    // sample. Skips dedupe and min priority; always closes on its own (8 s if it wouldn't).
    preview(cfg, a, hass, lang, sampleMsg) {
      try {
        const tLang = T[lang] || T.en;
        const alert = a || { theme: "emergency", icon: "🚨", message: sampleMsg || "Test" };
        const cat = _atcCat(alert);
        const rawIcon = alert.icon || (THEME_META[alert.theme] || {}).icon || "mdi:bell";
        const icon = /^[\w-]+:/.test(rawIcon)
          ? `<ha-icon icon="${rawIcon}"${alert.icon_color ? ` style="color:${alert.icon_color}"` : ""}></ha-icon>` : rawIcon;
        const badge = alert.show_badge === false ? "" : (_ovEsc(alert.badge_label || "") || ({ critical: tLang.critical, warning: tLang.warning_label, ok: tLang.success_label, low: tLang.low_label || "Low" }[cat] ?? tLang.info_label));
        const msgP = (hass && alert.message) ? _resolveMsgAsync(hass, alert).catch(() => alert.message) : Promise.resolve(alert.message || "");
        const secP = (hass && alert.secondary_text) ? _resolveMsgAsync(hass, { ...alert, message: alert.secondary_text }).catch(() => "") : Promise.resolve("");
        return Promise.all([msgP, secP]).then(([m, sec]) => {
          _currentWatcherAlert = null;
          const text = (m && String(m).trim()) || alert.name || sampleMsg || "Test";
          if (cfg?.overlay_content === "card" && cfg.overlay_card && typeof cfg.overlay_card === "object") {
            _ppShow(cfg, text, hass, cat, true); // the real popup; it closes like any popup (✕, outside, Escape)
            return;
          }
          // A banner preview shows even above an open popup
          const L = _libLook(alert, cfg || {}, icon, badge, cat, hass, tLang);
          _paint(L.icon, L.cat, L.badge, text, { ...L.cfg, __eacInside: true }, L.theme, sec || "");
          _setTopLayer(true);
          const d = cfg?.overlay_duration != null ? Number(cfg.overlay_duration) : 8;
          if (!(d > 0)) { clearTimeout(_autoTimer); _autoTimer = setTimeout(_hide, 8000); }
        }).catch(() => {});
      } catch (_) { return Promise.resolve(); }
    },
    // Bug #135 fix 1: dismiss overlay when the card that owns it becomes visible
    hideIfFromCard(id) {
      try { if (_currentWatcherAlert && _currentWatcherAlert.id === id) _hide(); } catch (_) {}
    },
    // Register / update a card's config so the watcher can track it cross-view
    register(id, alerts, config, lang, element, savedAt) {
      try {
        if (Array.isArray(alerts)) alerts = alerts.map(_atcOwnBadge); // (a card has done it; a direct caller may not)
        if (config?.__srv) { // a card showing Easy Alerts & Popups' alerts: their banners come from Home Assistant
          if (element) for (const [k, h] of _here) if (h.away && h.path === window.location?.pathname && h.key === String(config.__srv)) _here.delete(k);
          if (element) _here.set(id, { key: String(config.__srv), ids: new Set(config.__ids || []), el: element, path: window.location?.pathname,
            banners: config.__hereBanners !== false, popups: config.__herePopups === true });
          if (_regs.has(id)) { _regs.delete(id); _prevS.delete(id); _bases.delete(id); _filterNotified.delete(id); }
          return;
        }
        // Clean up stale registrations. Rules:
        // - NEVER delete a registration whose element is still active (connected or mounted) —
        //   that card is legitimately on another view and must keep firing cross-view banners.
        // - Delete orphans: element gone AND detach() was never called (hot-reload leftovers).
        // - Delete same-slot remounts: same alert fingerprint AND properly disconnected.
        const fp = (alerts || []).map(_atcAlertKey).join("|");
        for (const [oid, oreg] of _regs) {
          if (oid === id || oreg.server) continue;
          const oel = oreg.element;
          if (oel && (oel.isConnected || oel._mounted)) continue; // active — leave it alone
          const ofp = (oreg.alerts || []).map(_atcAlertKey).join("|");
          // A copy restored from storage (#222) belongs to a card that may not be mounted
          // this session: drop it only when this card is that card (same alerts).
          if (oreg.restored) {
            if (ofp === fp) { _regs.delete(oid); _prevS.delete(oid); _bases.delete(oid); _filterNotified.delete(oid); _ovClearChanges(oid); }
            continue;
          }
          const isOrphan   = !oreg.disconnected;       // never called detach() — leftover
          const isSameSlot = oreg.disconnected && ofp === fp; // same card remounting
          if (isOrphan || isSameSlot) {
            _regs.delete(oid); _prevS.delete(oid); _bases.delete(oid); _filterNotified.delete(oid); _ovClearChanges(oid);
          }
        }
        // If the alerts array changed (entity set or order), reset state so stale
        // indices don't cause already-notified alerts to re-fire after an edit.
        const existing = _regs.get(id);
        if (existing) {
          const oldSig = (existing.alerts || []).map((a, i) => i + ":" + _atcAlertKey(a)).join("|");
          const newSig = (alerts || []).map((a, i) => i + ":" + _atcAlertKey(a)).join("|");
          if (oldSig !== newSig) { _bases.delete(id); _prevS.delete(id); _filterNotified.delete(id); _rotDone.delete(id); _ovClearChanges(id); }
        }
        const restored = !element; // only the module-load restore passes no element
        _regs.set(id, { alerts: alerts || [], config, lang, element, disconnected: false,
          restored, savedAt: restored ? (existing?.savedAt ?? savedAt ?? Date.now()) : undefined });
        if (!_watchInterval) _watchInterval = setInterval(_tick, 2000);
        // #222: persist overlay-enabled registrations so overlay keeps firing
        // on page reloads even if the user never navigates back to the view
        // holding the card (lazy-loaded Lovelace views would otherwise skip
        // re-instantiating the card and the watcher would stay dormant).
        // Rewritten on every live registration (not only when the overlay is on), so a card
        // whose overlay was turned off — or whose old copy it replaces — drops out of
        // storage (#238 upstream: overlay kept firing after overlay_mode: false).
        if (!restored) _ovSaveRegs();
      } catch (_) {}
    },
    detach(id, hidden = false) {
      try {
        // A card that hid itself (no alerts) is taken off the page by Lovelace: it still counts for its view, and
        // comes back when its alert starts. Any other detach (another view, edited away): it's gone.
        const h = _here.get(id);
        if (h && hidden) h.away = true; else _here.delete(id);
        const reg = _regs.get(id);
        if (reg) reg.disconnected = true;
        _lastKey = ""; _lastAt = 0;
        // Clean up overlay trigger_delay timers for this card
        for (const [dk, t] of _ovDelayTimers) {
          if (dk.startsWith(id + ":")) { clearTimeout(t); _ovDelayTimers.delete(dk); }
        }
        for (const dk of _ovDelayActive) {
          if (dk.startsWith(id + ":")) _ovDelayActive.delete(dk);
        }
      } catch (_) {}
    },
    updateConfig(id, config) {
      try { const r = _regs.get(id); if (r) r.config = config; } catch (_) {}
    },
    updateAlerts(id, alerts, lang) {
      try { const r = _regs.get(id); if (r) { r.alerts = (alerts || []).map(_atcOwnBadge); if (lang) r.lang = lang; } } catch (_) {}
    },
  };
})();

// #222: restore persisted overlay registrations at module load time so the
// watcher starts running immediately, before any card instance mounts. Without
// this, overlay banners only fire after the user has visited the dashboard
// view holding the card at least once per browser session.
function _eacRestoreOverlayRegs() {
try {
  const _savedRaw = localStorage.getItem("eac-overlay-regs");
  if (_savedRaw) {
    const _saved = JSON.parse(_savedRaw);
    const _maxAgeMs = 30 * 24 * 3600 * 1000; // 30 days — drop stale configs
    if (Array.isArray(_saved)) {
      for (const r of _saved) {
        if (!r || !r.id || !r.config?.overlay_mode || r.config?.profile || r.config?.__srv) continue; // these come from Home Assistant
        if (r.savedAt && Date.now() - r.savedAt > _maxAgeMs) continue;
        _ATC_OVERLAY.register(r.id, r.alerts || [], r.config || {}, r.lang || "en", null, r.savedAt);
      }
    }
  }
} catch (_) {}
}
_eacRestoreOverlayRegs();

// ---------------------------------------------------------------------------
// The card itself: a separate file, loaded only where it's needed
// ---------------------------------------------------------------------------
// This file is everything popups and banners need, and loads on every page. The card that shows the alert list on a
// dashboard (most of the code: its rendering, styles and slides) is easy-alert-card-body.js, loaded only on a
// dashboard that uses it, on any dashboard being edited (to add one), or in a popup that holds one. Home Assistant
// waits for a card that's defined late and draws it then.
globalThis.__easyAlertCardLoad = () => _EAC_BODY.load(); // the card's body (the Easy Alerts & Popups page uses it)
globalThis.__easyAlertCore = Object.freeze({ _atcPlaySound, _ATC_SRV, _atcServerMatches, LitElement, html, css, CARD_VERSION, THEME_META, _atcPrioWord, _atcCat, TTS_PREFIXES, T, _evalVisibleTo, _evalTimeRange, _atcIsFilterAlert, _ATC_WAKE, _atcWakeReset, _atcWakeNote, _atcAttachRuleSets, _atcFilterEntities, _ATC_NOTIFY, _atcDestinationName, _atcNotificationPlaceholders, _atcIsNotificationSet, _atcUsesNotifications, _atcHassFor, _atcExtraConditionResults, _atcApplyThemeStyles, _atcLayoutFor, _atcAlertLook, _atcMatchedLine, _atcAlertKey, _atcConditionEntities, _atcEntityRulesPass, _atcPrimaryPass, _atcConditionsPass, _atcPossibleEntities, _atcHistoryKey, _atcPruneHistory, _atcShownHistory, _atcConfigSig, _atcPreviewAllowed, _isEditMode, _evalTemplate, _ATC_OVERLAY });
const _EAC_BODY = (() => {
  let loading = null, timer = null, seen = null;
  const load = () => loading ??= (async () => {
    const u = new URL("./easy-alert-card-body.js", import.meta.url);
    const tag = new URL(import.meta.url).searchParams.get("hacstag");
    if (tag) u.searchParams.set("hacstag", tag); else u.searchParams.set("v", CARD_VERSION);
    await import(u.href);
  })().catch((e) => { loading = null; console.error("Easy Alert Card: the card's code didn't load", e); });
  const uses = (cfg) => { try { return JSON.stringify(cfg).includes("easy-alert-card"); } catch (_) { return false; } };
  /** The open dashboard's settings (null on other pages). */
  const lovelace = () => {
    try {
      const main = document.querySelector("home-assistant")?.shadowRoot?.querySelector("home-assistant-main");
      return main?.shadowRoot?.querySelector("ha-panel-lovelace")?.lovelace ?? null;
    } catch (_) { return null; }
  };
  const check = () => {
    if (customElements.get("easy-alert-card")) { clearInterval(timer); return; }
    const lv = lovelace();
    if (!lv) return;
    if (lv.editMode) { load(); return; }
    if (lv.config !== seen) { seen = lv.config; if (uses(lv.config)) load(); }
  };
  try { if (typeof window !== "undefined" && document.querySelector) { timer = setInterval(check, 300); timer?.unref?.(); check(); } } catch (_) {} // unref: a test run (Node) can end
  return { load, uses, check };
})();

window.customCards = window.customCards || [];
const _atcIdx = window.customCards.findIndex((c) => c.type === "easy-alert-card");
const _atcEntry = {
  type: "easy-alert-card",
  name: "Easy Alert Card (Ltek)",
  description: "Display alerts based on entity states with 50 visual themes, 12 animations, snooze, numeric conditions, attribute triggers, AND/OR conditions, action buttons, and a full visual editor.",
  preview: false,
  version: CARD_VERSION,
};
if (_atcIdx === -1) window.customCards.push(_atcEntry);
else window.customCards[_atcIdx] = _atcEntry;
