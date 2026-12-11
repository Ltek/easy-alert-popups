// Easy Alerts & Popups: the README screenshots, from a test Home Assistant with the demo house (tools/screenshots/
// README.md). Usage: node capture.mjs <out dir>. Needs playwright-core and a Chromium (PLAYWRIGHT_CORE, CHROME env).
import fs from 'fs';
const { chromium } = await import(process.env.PLAYWRIGHT_CORE || 'playwright-core');
const B = process.env.HA_URL || 'http://localhost:8123';
const tok = JSON.parse(fs.readFileSync(process.env.HA_TOKEN_FILE || '/tmp/eap-tok.json'));
const OUT = process.argv[2] || 'screenshots';
const ONLY = process.env.ONLY ? new RegExp(process.env.ONLY) : null;
const wait = (ms) => new Promise((r) => setTimeout(r, ms));
const api = (path, body) => fetch(`${B}/api/${path}`, { method: 'POST', headers: { Authorization: `Bearer ${tok.access_token}`, 'Content-Type': 'application/json' }, body: JSON.stringify(body || {}) });
const set = (e, on) => api(`services/input_boolean/turn_${on ? 'on' : 'off'}`, { entity_id: e });
const show = (d) => api('services/easy_alerts/show', d);
const close = (d) => api('services/easy_alerts/close', d || {});

const ctx = await chromium.launchPersistentContext(process.env.PROFILE_DIR || '/tmp/eap-pw/profile', {
  executablePath: process.env.CHROME || undefined, viewport: { width: 1280, height: 800 }, deviceScaleFactor: 1,
  env: Object.fromEntries(Object.entries(process.env).filter(([k]) => k !== 'LD_LIBRARY_PATH')) });
const pg = ctx.pages()[0] || await ctx.newPage();
const go = async (path, ms = 5000) => { for (let t = 0; t < 3; t++) { try { await pg.goto(B + path); break; } catch (_) { await wait(1500); } } await wait(ms); };
await go('/', 2500);
await pg.evaluate((t) => localStorage.setItem('hassTokens', JSON.stringify({ ...t, hassUrl: location.origin, clientId: location.origin + '/', expires: Date.now() + 1e8 })), tok);
await pg.evaluate(() => localStorage.setItem('dockedSidebar', '"docked"'));
const shot = async (name) => { if (ONLY && !ONLY.test(name)) return; await pg.screenshot({ path: `${OUT}/${name}.png` }); console.log('saved', name); };
const all = ['input_boolean.front_door', 'input_boolean.garage_door', 'input_boolean.kitchen_leak', 'input_boolean.washer'];
for (const e of all) await set(e, false);
await close();
const ws = (m) => pg.evaluate((m) => document.querySelector('home-assistant')?.hass?.callWS(m), m);
const ack = () => pg.evaluate(() => document.querySelector('home-assistant')?.shadowRoot?.querySelector('.eac-ack-btn')?.click());

if (process.argv.includes('--warmup')) { await go('/demo-home/home', 6000); await ctx.close(); process.exit(0); }

// The page's tabs
await go('/easy-alerts?tab=popups', 6000); await ws({ type: 'easy_alerts/admin/activity_clear' }); await pg.reload(); await wait(5000); await shot('00-popups');
await go('/easy-alerts?tab=banners', 7000); await shot('01-banner-library');
await go('/easy-alerts?tab=profiles', 5000); await shot('02-profiles');
await go('/easy-alerts?tab=profiles&profile=kitchen-tablet', 8000); await shot('03-profile-editor');
// A dashboard with the profile's card: it shows the alerts (their banners don't show on its view)
await set('input_boolean.front_door', true); await set('input_boolean.garage_door', true);
await go('/demo-home/home', 7000); await shot('04-dashboard-card');
// The doorbell popup over the dashboard
await show({ popup: 'doorbell', width: 62 }); await wait(3500); await shot('05-doorbell-popup');
await close(); await set('input_boolean.front_door', false); await set('input_boolean.garage_door', false); await wait(2000);
// Banners on a page with no card: an alert's banner, then the until-acknowledged stack
await go('/demo-home/rooms', 5000); // a view without the profile's card
await set('input_boolean.washer', true); await wait(3500); await shot('06-alert-banner');
await set('input_boolean.washer', false); await wait(2000); await close(); await wait(1000);
await show({ message: 'Smoke detected in the hallway', priority: 'critical', design: 'alarm', acknowledge: true, id: 'hall-smoke' });
await set('input_boolean.kitchen_leak', true); await wait(4000); await shot('07-until-acknowledged');
// A toast in the corner
await ack(); await wait(1500); await ack(); await wait(1500); // acknowledged on this screen = gone everywhere
await set('input_boolean.kitchen_leak', false); await wait(1500);
await show({ banner: 'plex-toast', message: 'Dune: Part Two was added', title: 'Plex' }); await wait(2500); await shot('08-toast');
await close(); await wait(1000);
await go('/easy-alerts?tab=devices', 5000); await shot('09-devices');
await go('/easy-alerts?tab=activity', 5000); await shot('10-activity');
await ctx.close();
