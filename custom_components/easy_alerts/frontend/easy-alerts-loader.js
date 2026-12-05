// Easy Alerts & Popups: loads on every Home Assistant page (an extra frontend module, under 2 KB).
// If the page has Easy Alert Card's code (a dashboard loaded it), that code receives the popups itself. Otherwise
// (a page with no dashboard, such as Settings) this loads the card's code once, which then subscribes.
(async () => {
  if (window.__eapLoader) return;
  window.__eapLoader = true;
  const card = new URL(import.meta.url).searchParams.get("card"); // empty: the card is installed separately
  const ha = () => document.querySelector("home-assistant");
  for (let i = 0; i < 120 && !ha()?.hass?.connection; i++) await new Promise((r) => setTimeout(r, 500));
  if (!ha()?.hass?.connection) return;
  await new Promise((r) => setTimeout(r, 1500)); // a dashboard loads the card by then
  if (window.__easyAlertShared || customElements.get("easy-alert-card")) return;
  try { if (card) await import(card); } catch (e) { console.warn("Easy Alerts & Popups: card not loaded", e); }
})();
