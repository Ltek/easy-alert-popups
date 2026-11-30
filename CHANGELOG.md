# Changelog

## v2026.11.30.3

- **Fixed: Easy Alert Card's visual editor didn't open** when the card came from this integration. The card loads its editor from a second file, `easy-alert-card-editor.js`, which wasn't bundled. Both files ship now, at the same version.

## v2026.11.30.2

- Bundles Easy Alert Card **v2026.11.30.67**: on a slow tablet the popup no longer takes the full width and scrolls (it waits until its cards are drawn before sizing itself), and it no longer ends up a few pixels too tall.

## v2026.11.30.1

First release.

- **`easy_alert_popups.show`**: a popup (a dashboard view, or any cards) or a banner on every open Home Assistant screen, for any login, admin or not. Targets: `users` (logins) and `devices` (the name set on each device in Easy Alert Card's editor); with neither, every screen. Returns how many screens it reached.
- **`easy_alert_popups.close`**: closes the popup, on every screen or the ones named.
- **Its own channel**: each page subscribes over Home Assistant's websocket, so a non-admin wall tablet gets popups (Home Assistant's events only reach admins).
- **Ships Easy Alert Card** (v2026.11.30.66) and adds it as a Dashboard resource, unless the card is installed separately (then that copy is used). A small loader on every page loads the card's code where no dashboard did, so popups also show on pages such as Settings.
