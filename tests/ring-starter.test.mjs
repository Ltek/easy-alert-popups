// The doorbell starter (Popups → New popup → Doorbell (Easy Ring Styler)): finding the cards, naming, the popup's
// overrides and the alert. Run: node tests/ring-starter.test.mjs (tools/release.sh runs it).
import { readFileSync } from "node:fs";
import vm from "node:vm";
import assert from "node:assert/strict";

const FE = new URL("../custom_components/easy_alerts/frontend/", import.meta.url);
const defined = {};
const ctx = { console, setTimeout, clearTimeout, URLSearchParams, location: { search: "" },
  HTMLElement: class {}, customElements: { get: (n) => defined[n], define: (n, c) => { defined[n] = c; } } };
vm.createContext(ctx);
vm.runInContext(readFileSync(new URL("easy-alerts-panel.js", FE), "utf8"), ctx);
const R = defined["easy-alerts-panel"].RING;
let n = 0;
const test = async (name, fn) => { await fn(); n++; console.log(`ok - ${name}`); };
const plain = (v) => JSON.parse(JSON.stringify(v));

const RING = (extra = {}) => ({ type: "custom:easy-ring-styler-card", live_entity: "camera.front_live", doorbell_entity: "event.front_ding", ...extra });

await test("finds the cards at any depth, on several dashboards", () => {
  const found = R.ringFindCards([
    { url_path: null, title: "Overview", config: { views: [{ title: "Home", path: "home", cards: [
      { type: "vertical-stack", cards: [{ type: "horizontal-stack", cards: [RING({ name: "Front" })] }] },
      { type: "conditional", conditions: [], card: RING({ live_entity: "camera.back" }) }] }] } },
    { url_path: "doors", title: "Doors", config: { views: [{ title: "Sections", sections: [{ type: "grid", cards: [
      { type: "grid", cards: [{ type: "entities", entities: [] }, RING({ live_entity: "camera.side" })] }] }] },
      { cards: [{ type: "markdown" }] }] } },
    { url_path: "strategy", title: "Auto", config: { strategy: { type: "original-states" } } },
  ]);
  assert.deepEqual(plain(found.map((f) => [f.dash, f.dashTitle, f.view, f.viewTitle, f.config.live_entity])), [
    [null, "Overview", "home", "Home", "camera.front_live"], [null, "Overview", "home", "Home", "camera.back"],
    ["doors", "Doors", "0", "Sections", "camera.side"]]);
});

await test("an unreadable dashboard is skipped, the others still read", async () => {
  const calls = [];
  const ws = async (m) => {
    calls.push(m);
    if (m.type === "lovelace/dashboards/list") return [{ url_path: "yaml-one", title: "YAML" }, { url_path: "doors", title: "Doors" }];
    if (m.url_path === "yaml-one") throw new Error("not readable");
    if (m.url_path === "doors") return { views: [{ path: "d", cards: [RING()] }] };
    return { views: [{ cards: [] }] };
  };
  const found = await R.ringScan(ws);
  assert.equal(found.length, 1);
  assert.equal(found[0].dash, "doors");
  assert.ok(calls.some((m) => m.type === "lovelace/config" && m.url_path === null), "the default dashboard is read too");
  assert.deepEqual(plain(await R.ringScan(async () => { throw new Error("down"); })), [], "nothing readable: none, no error");
});

await test("labels: the card's name, else the live camera's name", () => {
  const states = { "camera.front_live": { attributes: { friendly_name: "Front door live" } } };
  assert.equal(R.ringLabel({ config: RING({ name: "Front door" }) }, states), "Front door");
  assert.equal(R.ringLabel({ config: RING() }, states), "Front door live");
  assert.equal(R.ringLabel({ config: RING({ live_entity: "camera.x" }) }, states), "camera.x");
});

await test("installed: found in the dashboards' resources too (this page doesn't load them)", () => {
  assert.equal(R.ringInResources([{ url: "/hacsfiles/easy-ring-styler-card/easy-ring-styler-card.js?hacstag=123" }]), true);
  assert.equal(R.ringInResources([{ url: "/local/easy-ring-styler-card.js" }]), true);
  assert.equal(R.ringInResources([{ url: "/hacsfiles/easy-ring-styler-card-extra/x.js" }, { url: "/local/other.js" }]), false);
  assert.equal(R.ringInResources(null), false);
});

await test("naming: doorbell, then doorbell-2…; alert ids with _", () => {
  assert.equal(R.freeName("doorbell", []), "doorbell");
  assert.equal(R.freeName("doorbell", ["doorbell", "doorbell-2"]), "doorbell-3");
  assert.equal(R.freeName("doorbell_ring", new Set(["doorbell_ring"]), "_"), "doorbell_ring_2");
});

await test("the popup's card: a copy, live, unmuted, interactive, without its own viewer", () => {
  const src = RING({ recording_entity: "camera.rec", two_way_audio: true, talk_mode: "hold", layout_height: 300,
    snapshot_fit: "cover", doorbell_open_viewer: true, dashboard_start: "snapshot", dashboard_live_muted: true });
  const c = R.ringPopupCard(src);
  assert.equal(c.type, "custom:easy-ring-styler-card");
  assert.equal(c.dashboard_behavior, "interactive");
  assert.equal(c.dashboard_start, "live");
  assert.equal(c.dashboard_live_muted, false);
  assert.ok(!("doorbell_open_viewer" in c));
  for (const k of ["recording_entity", "two_way_audio", "talk_mode", "layout_height", "snapshot_fit", "doorbell_entity", "live_entity"]) assert.equal(c[k], src[k]);
  assert.equal(src.doorbell_open_viewer, true, "the dashboard's card is left as it is");
});

await test("the alert: an event's ring, a binary sensor's off → on, none without a doorbell", () => {
  const ev = R.ringAlert(RING(), { "event.front_ding": { attributes: { device_class: "doorbell" } } }, "doorbell", "doorbell_ring").alert;
  assert.deepEqual(plain(ev), { id: "doorbell_ring", name: "Doorbell", entity: "event.front_ding", message: "Someone is at the front door",
    popup: "doorbell", on_change: true, auto_dismiss_after: 60,
    conditions: [{ entity: "{entity}", attribute: "event_type", state: ["ring", "press", "single_press", "ding"] }] });
  const other = R.ringAlert(RING(), { "event.front_ding": { attributes: { device_class: "button" } } }, "doorbell", "a").alert;
  assert.deepEqual(plain(other.conditions[0].state), ["ring"], "press is a ring only on a doorbell");
  const bs = R.ringAlert(RING({ doorbell_entity: "binary_sensor.bell" }), {}, "doorbell-2", "b").alert;
  assert.deepEqual(plain(bs), { id: "b", name: "Doorbell", entity: "binary_sensor.bell", message: "Someone is at the front door", popup: "doorbell-2", state: "on" });
  assert.match(R.ringAlert(RING({ doorbell_entity: "" }), {}, "doorbell", "c").skip, /no doorbell_entity/);
  assert.match(R.ringAlert(RING({ doorbell_entity: "sensor.x" }), {}, "doorbell", "c").skip, /neither an event nor a binary sensor/);
});

await test("the popup root the card relies on is still #eac-popup-root with its open attribute", () => {
  const card = readFileSync(new URL("easy-alert-card.js", FE), "utf8");
  assert.ok(card.includes('root.id = "eac-popup-root"') && card.includes('root.setAttribute("open", "")') && card.includes('removeAttribute("open")'));
});

console.log(`${n} passed, 0 failed`);
