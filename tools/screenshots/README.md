# README screenshots

The pictures in `screenshots/` come from a test Home Assistant with a made-up house (no real names), drawn by a
headless Chromium. Pushing them runs `.github/workflows/update-screenshots.yml`, which rebuilds the README gallery
(`scripts/update-screenshots.py`); run that script yourself to see it locally.

1. A test Home Assistant (2026.11 or newer) in its own folder: copy `configuration.yaml` there, `porch.svg` to its
   `www/`, and `custom_components/easy_alerts` to its `custom_components/`. Start it on port 8123.
2. Onboard (a user named **Alex**), add the Easy Alerts & Popups integration, and save the login's token JSON
   (`/auth/token`) to `/tmp/eap-tok.json`.
3. `python setup.py` (with Home Assistant's Python): the banner styles, popups, rule set, theme, alerts, targets and the
   **Home** dashboard.
4. `node capture.mjs <dir> --warmup` once (the browser's device appears on the Devices tab), name that device
   `kitchen-tablet` on the Devices tab, then `node capture.mjs screenshots`. `ONLY=<regex>` takes just some.
   Set `PLAYWRIGHT_CORE` (path to playwright-core's `index.mjs`) and `CHROME` (a Chromium) if they aren't found.

Emoji need a colour emoji font on the machine (Noto Color Emoji), or they show as boxes.
