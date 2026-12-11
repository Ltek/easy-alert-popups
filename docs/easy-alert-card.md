<h1 align="center">Easy Alert Card (Ltek)</h1>

<p align="center">
  <strong>An alert & notification card for Home Assistant dashboards</strong><br>
  64 visual themes and your own custom themes, rule sets, notification alerts, TTS, push notifications, a global overlay banner, media player mode, a weather widget, and a full visual editor. No YAML required.
</p>

The card comes with the **Easy Alerts & Popups** integration ([README](../README.md)): install the integration and
the card is there on every device. This page describes the card itself: alerts, rule sets, themes and its editor.
Every setting is also listed in [the YAML reference](easy-alert-card-yaml.md).

**With Easy Alerts & Popups (the usual way):** a card with no `alerts:` of its own (just
`type: custom:easy-alert-card`) shows its screen's alerts, set on the integration's page (Alerts, Targets and Styles
tabs); `target: <card id>` shows only the targets that list that card ID. See the integration's
[README](../README.md#-targets). Banners and popups don't need a card. A card showing them has two settings of its
own: `hide_banners` (default on: on its view, the card shows the alerts instead of banners) and `hide_popups`
(default off). Critical ones always show. Everything below is about a card with its own `alerts:` list, which keeps
working as before.

Card history up to v2026.12.06.76 in [easy-alert-card-changelog.md](easy-alert-card-changelog.md); after that, in
the integration's [CHANGELOG.md](../CHANGELOG.md).


 Migrating from [AlertTicker Card 1.3.17](https://github.com/djdevil/AlertTicker-Card) ... See [Moving from AlertTicker Card](#-moving-from-alertticker-card). 
 
 Huge thank you to djdevil for which my card is based on. its own card type (`custom:easy-alert-card`), so the two can be installed side by side.


---

### ✨ Highlights

- 🎨 **64 visual themes** — from subtle `info` to cinematic 3D, timer countdowns, weather badges, and a full music-player mode with album art
- ⚡ **Trigger on anything** — entity state, attribute, template, device class, entity filter with wildcards, AND/OR logic
- 🧩 **Rule Sets** — reusable, named filters by label, area, floor, device class, integration, state, other entities, time of day and weekday; edit once, every alert using it follows
- 📨 **Notification alerts** — raise an alert when Home Assistant sends a notification: by sender (automation / script), destination (phone, notify group, the 🔔 bell) and text
- 📢 **Notify everywhere** — in-dashboard cycling ticker, **global overlay banner** visible from any view, **TTS** (Alexa / Google / any speaker), **push notifications**, **camera snapshots & live streams**
- 🌍 **12 languages** — IT, EN, FR, DE, NL, VI, RU, DA, CS, PT-BR, ES, TR
- 🎯 **Per-alert control** — themes, time windows, user visibility, snooze, order, actions, group/collapse, `active_state_entity` for HA automations
- 🖼️ **Full visual editor** — configure every option in the GUI, no YAML needed
- 📱 **Mobile-first UX** — swipe to snooze, invisible touch zones, HA Companion push support

---

## 📚 Table of Contents

- [Moving from AlertTicker Card](#-moving-from-alertticker-card)
- [What's new](#-whats-new) — the main improvements, briefly
- [Translators](#translators)
- [Features at a Glance](#features-at-a-glance)
- [Text-to-Speech (TTS) Announcements](#-text-to-speech-announcements-new-in-122) — Alexa, Google Home, HA speakers
- [Mobile Push Notifications](#-mobile-push-notifications-new-in-13)
- [Music Player Mode](#-music-player-mode-new-in-126) — album art, playback controls, vinyl mode
- [Camera in Overlay & Card Background](#-camera-in-overlay-banner--card-background-snapshot-122--live-stream--card-bg-131) — snapshots & live streams
- [Rule Sets](#-rule-sets) — reusable entity filters and conditions
- [Notification alerts](#-notification-alerts) — alerts from Home Assistant notifications
- [Upgrading: filters & conditions become rules](#upgrading-filters--conditions-become-rules)
- [Themes](#themes) — all 64 themes explained
- [How It Works](#how-it-works)
- [Installation](#install-via-hacs) — HACS + manual
- [Visual Editor](#visual-editor)
- [YAML reference](easy-alert-card-yaml.md) — every option, snippets and real-world examples (separate file)
- [Troubleshooting](#troubleshooting)
- [License](#license)
- [Languages](#languages) — 12 supported languages

---

## 🚚 Moving from AlertTicker Card

Easy Alert Card reads every AlertTicker Card option, so an AlertTicker card's setup carries over as it is.

1. **Install Easy Alerts & Popups** from HACS (it includes this card; see its [README](../README.md#installation)). You can
   keep AlertTicker Card installed: the two use different card types, storage and events.
2. **Bring a card over**, either:
   - edit the card's YAML and change `type: custom:alertticker-card` to `type: custom:easy-alert-card`, or
   - add an Easy Alert Card, open **📥 Import from AlertTicker Card** on its editor's main screen, paste the old
     card's YAML (the card alone, or a whole view or dashboard that contains it) and click **Import**.
3. **Open the editor once and Save.** Filters and extra conditions become [rule sets](#-rule-sets), priority becomes
   the list order, and per-alert look settings (icon, colors, badge…) move into [custom themes](#-themes).
4. **Move it to the server:** on the Easy Alerts & Popups page → Targets → **Import from dashboards**. The card's
   alerts go to the Alerts tab (checked by Home Assistant), a target is made for them, and the card just shows it.

Snoozes, dismissed alerts, sticky alerts and history saved in your browser by AlertTicker Card are copied over the
first time Easy Alert Card loads; AlertTicker's own data isn't changed. When all your cards are moved, you can remove
AlertTicker Card.

---

## 🆕 What's new

What Easy Alert Card adds to AlertTicker Card 1.3.17, briefly — full details in the [CHANGELOG](easy-alert-card-changelog.md).

- 🧩 **Rule Sets** — one rule engine for every filter and condition: named, reusable sets of include / exclude rules on entity id, name, domain, device class, integration, area, floor, label, state, attribute, age, another entity, time, weekday, sun and visibility, with a live "can match N entities" list. Old filters and conditions convert automatically.
- 📨 **Notification alerts** — alert on Home Assistant notifications by sender, destination and text; Companion app commands are ignored and `clear_notification` clears the alert.
- 🎨 **Themes page & custom themes** — built-in themes are templates; duplicate one to set its icon, text size and color, severity label, pulse / flash effects, colors and layout. Every alert using it looks the same, and the preview matches the live card.
- 📚 **Alert Presets** — ready-made alerts by domain or device class (batteries, doors, leaks, all notifications…), with match counts, a 🔍 preview, and editable associations on any theme.
- ⚙️ **Reorganized editor** — full-width page tiles (Alerts, Rule Sets, Themes, Global Defaults, History, Overlay, All Clear), collapsible sections, checkboxes instead of toggles, drag to reorder, duplicate / enable / disable alerts, and a 💾 **Save** that keeps the editor open.
- ↕ **Order replaces priority** — the list order decides which alert shows first; **Show in overlay** is per alert.
- 🚦 **Priority** (`critical`, `warning`, `info`, `low`) is separate from the theme: the theme sets the look, the priority the badge, the sound, how long a notification stays eligible for the overlay, and which popup gives way. Empty = the theme's category, as before.
- 📋 **History** — keep up to 5000 alerts or 5 days; choose separately what the card's 📋 panel shows.
- 🌊 **New `water` theme**, **pulse** and **background flash** for any theme.
- 🧪 **Safer test mode & previews** — they only apply while the editor is open, so nothing leaks onto the live dashboard.
- ⚡ **Faster** — card updates take about 40% less time.
- 📥 **Import from AlertTicker Card** and automatic carry-over of its saved state.
- 📄 **YAML reference** in its own file, [YAML.md](easy-alert-card-yaml.md).


---

## Features at a Glance

| Feature | Details |
|---------|---------|
| **Themes** | **64** visual themes in 6 categories (including 4 timer themes and the 3D spectacular themes), plus your own **custom themes** |
| **Animations** | **12** selectable transition animations between alerts |
| **Per-alert theme** | Each alert picks a theme — built-in or your own custom theme, where all look settings live |
| **Multiple entities** | Unlimited alerts per card |
| **Order** | The list order decides which active alert shows first — drag to reorder (replaces the old 4-level priority) |
| **tap / hold / double-tap** | Standard Lovelace card interactions per alert |
| **Attribute triggers** | Trigger on any entity attribute (e.g. `battery_level`) |
| **AND / OR conditions** | Multiple entities must match (all or at least one) |
| **Numeric conditions** | Trigger on `>`, `<`, `>=`, `<=`, `!=` for sensor values |
| **on_change** | Trigger on any state change regardless of condition — with optional auto-dismiss |
| **time_range** | Restrict any alert to a specific time window (e.g. 22:00–07:00, midnight crossing supported) |
| **visible_to** | Removed (2026.12.11.30): who sees an alert is set on the Targets tab |
| **secondary_entity** | Live entity value shown below the message |
| **Jinja2 templates** | Full HA template syntax in messages — rendered server-side with live updates |
| **Jinja2 in `state`** | Trigger threshold driven by a helper entity via `{{ states(...) }}` template |
| **entity_filter** | Text filter — one alert per matched entity, with exclude list and wildcard `*` support |
| **device_class** | Auto-discover all entities with a given HA device class (e.g. `smoke`, `battery`, `motion`) |
| **Auto-icon** | Automatically uses the entity's HA icon when no icon is set |
| **Custom icon namespaces** | Any icon namespace works: `mdi:`, `hass:`, `hue:`, `phu:`, `cil:` and more |
| **Alert navigation** | ◀ ▶ buttons + left/right swipe to jump between active alerts |
| **Snooze** | Suspend any alert — fixed duration or menu — persisted in localStorage |
| **snooze_action** | Execute a Lovelace action when the 💤 button is tapped |
| **Alert history** | 📋 button flips the card to a timestamped event log |
| **Timer themes** | 4 animated themes for `timer.*` entities with live countdown |
| **HA icons** | Use any `mdi:` icon per alert via native icon picker |
| **Entity picture / custom image** | Use the entity's `entity_picture` attribute or a static `/local/` path as the alert icon |
| **Sound notifications** | Per-alert audio — auto-generated tones or custom URL |
| **🔊 TTS announcements** | Read alerts aloud via HA TTS, Alexa, or any notify service. Multilingual fallback messages auto-generated from alert theme (12 languages) |
| **📱 Push notifications** | Send a push notification to any `notify.*` service when an alert fires. Full Jinja2 support for title and message. Global master toggle. |
| **📷 Camera snapshot** | Attach a live camera frame to the overlay banner, scaled proportionally with overlay zoom |
| **📹 Camera live stream** | **NEW** — `camera_live: true` shows a live HLS/WebRTC stream in the overlay banner instead of a static snapshot |
| **🖼️ Camera card background** | **NEW** — `camera_in_card: true` uses the camera image as a full-bleed background layer behind any alert card slide |
| **Overlay scale** | Enlarge the overlay banner up to 3× for wall-mounted displays |
| **🎵 Music player mode** | **NEW** — `media_player` entity shown as a cinematic player card with album art, equalizer, and controls |
| **🌤 7-day forecast widget** | **NEW** — full forecast grid or alternating weather+forecast display mode |
| **Weather/time in cycle** | Insert the clock/weather widget as a slide in the alert rotation |
| **Large buttons** | Always-visible pill-shaped 💤 and 📋 buttons |
| **Persistent alerts** | `persistent: true` — alert stays visible after sensor clears, requires manual ✕ dismiss |
| **Swipe to snooze** | Swipe left on the card to snooze (or dismiss if `persistent: true`) — no conflict with `tap_action` |
| **Invisible touch zone** | Right-side tap zone shows action buttons on mobile without interfering with `tap_action` |
| **Vertical layout** | Stack icon on top, message below, centered — all themes |
| **HA theme adaptation** | `ha_theme: true` adapts colors to any active HA global theme |
| **Overlay notification** | Global floating banner — fires from any dashboard view, with top / center / bottom position and auto-dismiss |
| **Clear widget** | Animated clock or weather display (condition + temp + wind + humidity) when no alerts are active |
| **6 new clear styles** | Clock: `aurora`, `gold`, `matrix` — Weather badge: `stage`, `split`, `cinematic` |
| **Card border** | Toggle to show the standard HA border around the card — always visible, off by default |
| **Test mode** | Force-preview all alerts while the editor is open, regardless of conditions (the live card ignores it) |
| **Visual editor** | Full GUI — no YAML required |
| **Languages** | Italian, English, French, German, Dutch, Vietnamese, Russian, Danish, Czech, Portuguese (pt-BR), Spanish, Turkish — **12 languages** |
| **🔗 active_state_entity** | Per-alert option — write `on`/`off` to any `input_boolean` when that specific alert becomes active or clears. Each alert can target a different boolean, wiring them to independent HA automations (lamp, script, push notification…) |
| **Performance** | Signature-based dirty check — no unnecessary re-renders |

---

## 🔊 Text-to-Speech Announcements *(new in 1.2.2)*

Make Home Assistant read your alerts aloud the moment they trigger — on any speaker, Alexa Echo device, or Google Home.

> ⚠️ **Client-side limitation:** TTS is fired by the card itself, which runs in the browser. It works **only while at least one browser tab has Home Assistant open** (desktop, wall tablet, or the HA Companion app running in the foreground). For 24/7 unattended TTS announcements on critical events, use a **server-side HA automation** with the same `notify.alexa_media_*` / `tts.speak` service call.

> 📄 YAML: [Text-to-Speech Announcements](easy-alert-card-yaml.md#text-to-speech-announcements)

### How it works

- Enable `tts: true` on any individual alert.
- If no `tts_message` is set, the card **auto-generates a natural sentence** from a built-in dictionary in 10 languages, based on the alert's theme category. For example, a `critical` theme in Italian produces *"Allarme critico: Sensore fumo cucina"*.
- The spoken language is read from `hass.language` and falls back to English automatically.
- Set a global **master toggle** (`tts_enabled: false`) in Global Defaults → Voice & Push to disable all TTS at once without losing per-alert settings.

### TTS service options

| Method | When to use | Config |
|--------|-------------|--------|
| **Standard TTS** | HA media players, Sonos, Chromecast | `tts_entity` (speaker) + optional `tts_engine` |
| **notify service** | Alexa, Google Home via notify, mobile push | `tts_notify_service` (any `notify.*` service) |

Per-alert fields override global card-level defaults, so you can have one speaker for most alerts and a different one for critical alerts.

## 📱 Mobile Push Notifications *(new in 1.3)*

Send a push notification to any Home Assistant `notify.*` service the moment an alert fires — works with the HA Companion App, Telegram, Pushover, and any other notify integration.

> ⚠️ **Client-side limitation:** push notifications are fired by the card, which runs in the browser. They work **only while at least one browser tab has Home Assistant open** (desktop, wall tablet, or the HA Companion app running in the foreground). If nobody is looking at HA at 3 am, no push will be sent even if a sensor triggers. For 24/7 critical alerts (smoke, security, water leak, …), always create a **server-side HA automation** that calls the same `notify.*` service — the card push is best used as a convenience layer on top.

> 📄 YAML: [Mobile Push Notifications](easy-alert-card-yaml.md#mobile-push-notifications)

### How it works

- Enable `push_notify: true` on any individual alert.
- If no `push_notify_title` is set, the card uses the alert's **badge label** (or `name` if set).
- If no `push_notify_message` is set, the card uses the alert's **display message** (same text shown in the ticker).
- Both fields support `{state}`, `{name}`, `{entity}`, `{device}` placeholders and full Jinja2 templates.
- Set a global **master toggle** (`push_notify_enabled: false`) in Global Defaults → Voice & Push to disable all push notifications at once without touching individual alerts.

### Actionable & critical push notifications *(new in 1.3.9.9.4)*

Use `push_notify_data` to unlock every feature the HA Companion apps and other notify integrations support:

> 📄 YAML: [Actionable & critical push notifications](easy-alert-card-yaml.md#actionable--critical-push-notifications)

String values inside `push_notify_data` are template-resolved by the card's usual renderer, so `{state}`, `{name}`, `{area}`, `{trigger_state}` and full Jinja2 `{{ ... }}` work inside actions/titles/URIs.

Handle the `action` returned by the user in a server-side automation:

---

## 🎵 Music Player Mode *(new in 1.2.6)*

Turn any `media_player.*` entity into a full graphical player card. When `show_player_controls: true` is set and the entity is a media player, the `music` theme renders a cinematic player UI instead of the default floating notes.

> 📄 YAML: [Music Player Mode](easy-alert-card-yaml.md#music-player-mode)

### What the player shows

| Element | Description |
|---------|-------------|
| **Album art background** | Blurred, saturated backdrop pulled from `entity_picture` |
| **Spinning vinyl** | Circular album art thumbnail on the right — spins while playing, stops on pause |
| **Equalizer bars** | 3 animated bars pulse next to "NOW PLAYING" when playing; ◼ pause dot when paused |
| **Track info** | `media_title` as title, `media_artist` below |
| **Playback controls** | ⏮ previous · ⏸/▶ play-pause · ⏭ next |
| **Mute toggle** | 🔇/🔊 — highlights in accent color when muted |
| **Volume slider** | Live range slider — gradient fills to current level, updates in real time while dragging |
| **Accent line** | Animated gradient line at the bottom, pulses in the accent color |

### Accent color

All colors in the player UI (buttons, glow, equalizer, vinyl ring, accent line) are driven by a single **`--mu-accent` CSS custom property**, set from `music_player_color`. Change it from the editor's color picker to instantly retheme the entire player:

> 📄 YAML: [Accent color](easy-alert-card-yaml.md#accent-color)

### Auto-setup in the editor

Selecting a `media_player.*` entity in the visual editor automatically:
- Sets theme to `music`
- Enables `show_player_controls`
- Sets `state: playing` and `operator: =`

Switching back to a non-media-player entity reverts to `emergency`.

## 📷 Camera in Overlay Banner & Card Background *(snapshot: 1.2.2 · live stream + card bg: 1.3.1)*

Attach a **camera image** to an alert — either as a snapshot in the overlay banner, a live stream in the banner, or a background layer behind the alert card slide.

> 📄 YAML: [Camera in Overlay Banner & Card Background](easy-alert-card-yaml.md#camera-in-overlay-banner--card-background)

| Option | Description |
|--------|-------------|
| `camera_entity` | Camera entity whose image is used |
| `camera_live` | `true` = live HLS/WebRTC stream in the overlay banner; `false` (default) = static snapshot |
| `camera_in_card` | `true` = camera image shown as a background layer behind the alert card slide on every rotation |

- The snapshot/stream appears **below the alert header row** inside the overlay toast. Its height scales proportionally with `overlay_scale`.
- `camera_in_card` uses the entity's `entity_picture` attribute as a CSS background image, visible across the full card behind a semi-transparent overlay. Works with all themes.
- If a snapshot fails to load, the image is silently removed and the banner stays intact.
- `camera_live` requires a camera entity with HLS or WebRTC stream support. Falls back to static snapshot when the `<ha-camera-stream>` component is not yet loaded.

---

## 🧩 Rule Sets

A **rule set** is a named, reusable filter. Define it once in the editor's **🧩 Rule Sets** section (or under `rule_sets:` in YAML) and use it in any number of alerts: an alert that uses a rule set shows once for every entity that matches. Edit the set and every alert using it follows.

> 📄 YAML: [Rule Sets](easy-alert-card-yaml.md#rule-sets)

An entity matches when **all its include rules** hold and **no exclude rule** does. Each `groups:` entry is a list of rules that are either included or excluded, matching **all** or **any** of them. A set with no include rule matches nothing — never "every entity in Home Assistant".

Any rule can be switched off with `enabled: false` (the eye icon in the editor) — it's ignored without deleting it.

In the editor, **Can match N entities · M active now** sits under every set's ID: every entity the set can cover, whatever its state right now (a green state = matching now). **Exclude** leaves an entity out, **Include** brings it back. **Export** (on the set's row) gives the set as JSON with how many entities each rule matches on its own — handy for troubleshooting. **+ Create alert from this rule set** adds an alert that uses it, and *Alerts using this rule set* links to each one.

**Single-entity alerts** have a **Condition** section: *When this entity…* (an operator + value, or *changes (any value)*), *…and also* optional rules on the alert itself — the same rule editor, with *Another entity*, *Time of day*, *Day of week*, *Sun* and *Unchanged for*:

---

## 📨 Notification alerts

A **notification rule set** (`watch: notifications`) raises an alert for each Home Assistant notification that matches — mobile app pushes, persistent notifications (the 🔔 bell) and any other notify service.

> 📄 YAML: [Notification alerts](easy-alert-card-yaml.md#notification-rule-sets)

- **Notification Source** — which automation or script sent it, traced through Home Assistant's context ids (a script called by an automation counts for both). Notifications from no automation (integrations, Developer Tools) match only *any sender*.
- **Notification Destination** — `mobile_app` (any phone), `persistent` (the bell), a phone (`notify.mobile_app_pixel_7` or its notify entity), a notify service or group (`notify.parent_phones`), or a notify entity. A phone also matches notifications sent to a group it belongs to; a group send counts as **one** notification.
- **Conditions** — `notification_text` (title or message), `notification_title`, `notification_message`, `notification_tag`, `notification_sent_to`.
- **Message placeholders** — `{title}`, `{message}`, `{sent_by}`, `{sent_to}`. Notification text is shown as written, never run as a template.
- **Tap** dismisses the notification (a persistent one is dismissed in Home Assistant). In **test mode** an alert with nothing matching shows a sample notification.
- In the editor: **Scan automations for notifications** lists which automations and scripts send them (read-only, adapted from [Notification Manager Card](https://github.com/Ltek/notification-manager-card)); **Recent notifications** lists what arrived, with **Use** to build a rule from one.

- **One alert per notification.** The same notification sent to several destinations — by one automation, through a notify group, or by separate automations within 10 seconds with the same title, message and tag — is one alert listing every destination (`{sent_to}`). Dismissing it clears every copy. Untick *One alert per notification* on the rule set (`merge_duplicates: false`) for one alert per copy.
- **Companion app commands are ignored.** Messages like `clear_notification`, `remove_channel`, `request_location_update`, `clear_badge`, `update_complications`, `TTS` and `command_*` control the phone and show nothing, so they never become alerts. `clear_notification` with a `tag` also clears the matching notification's alert, and a new notification with a tag already shown replaces the old one — the same as on the phone.

> ⚠️ Like TTS and push, this runs in the browser: only notifications that arrive while a dashboard is open are seen. Who sent a notification, and notifications other than the bell, are visible to **admin users only** — Home Assistant restricts those events. A sent notification has no "dismissed" event, so its alert is kept for `notifications_retention` seconds (default 3600).

---

## Upgrading: filters & conditions become rules

Alerts written with `entity_filter`, `device_class`, `label_filter`, `area_filter`, `entity_filter_exclude`, `conditions` / `conditions_logic` or `time_range` **keep working unchanged**. When you open such a card in the visual editor, it converts them — the card shows exactly the same alerts — and saves the result on your next save:

- multi-entity alerts → a shared rule set (their filters, own condition, extra conditions and time range; identical ones share one set)
- single-entity alerts → their extra conditions and time range become inline rules

`trigger_delay`, `on_change`, `visible_to` and all display and action options stay on the alert. The sections below that describe the old fields still apply to YAML.

**Priority → order.** The editor also replaces the 1–4 `priority` with the list order: alerts are listed in the order they showed on the card, and `overlay_min_priority` becomes the per-alert **Show in overlay** switch (`overlay: false`) on the alerts it used to filter out. The card shows the same order as before; the overlay now follows the same order as the card.

---

## Themes

### 🚨 Critical

| Theme | Icon | Visual style |
|-------|------|-------------|
| `emergency` | 🚨 | Dark red card with pulsing red glow and flashing siren icon |
| `fire` | 🔥 | Deep orange card with flame flicker animation |
| `alarm` | 🔴 | Black card with rapid red strobe effect |
| `lightning` | 🌩️ | Dark purple card with electric glow and lightning flash |
| `nuclear` | ☢️ | Dark amber card with slowly rotating radiation symbol and radial glow pulse |
| `flood` | 🌊 | Deep blue card with animated horizontal water waves |
| `water` | 🌊 | Flood's colors with a fluid water level: two wave layers moving in opposite directions, a gentle swell and rising bubbles. With a `%` entity (e.g. a tank level) the water fills to its value; otherwise about half. Look inspired by [lovelace-fluid-level-background-card](https://github.com/swingerman/lovelace-fluid-level-background-card) (MIT), redrawn in CSS |
| `motion` | 👁️ | Dark green night-vision infrared scan effect |
| `intruder` | 🚷 | Black card with red siren flash and rotating warning icon |
| `toxic` | ☠️ | Black/green card with rising poison bubbles |
| `portal` | 🌀 | 3D spinning crimson vortex |
| `void` | ⚫ | 3D black hole |

### ⚠️ Warning

| Theme | Icon | Visual style |
|-------|------|-------------|
| `warning` | ⚠️ | Dark amber card with orange left border and pulsing dot |
| `caution` | 🟡 | Black/yellow card with diagonal stripe bar and blinking dot |
| `radar` | 🎯 | Dark green card with circular sonar display, sweeping cone and concentric rings |
| `temperature` | 🌡️ | Dark orange card with shaking thermometer and animated fill bar |
| `battery` | 🔋 | Dark card with blinking battery drain animation |
| `battery3d` | 🔋 | **New in 1.3.9.9.6** — CSS battery icon that fills based on the entity value, horizontal progress bar, dynamic colour (green > 60% / orange 21–60% / red ≤ 20%). Optional `charging_entity` shows ⚡ lightning bolt and switches to cyan while charging |
| `door` | 🚪 | Dark card with animated `mdi:door-open` icon that pivots on its hinge (CSS perspective rotateY) |
| `window` | 🪟 | Dark card with `mdi:window-open-variant` swinging on a top-pivot (rotateX) |
| `smoke` | 🌫️ | Dark grey card with drifting smoke puff animation |
| `wind` | 💨 | Dark card with fast horizontal streak lines |
| `leak` | 💧 | Dark blue card with animated drip effect |
| `nebula` | 🌌 | 3D gas clouds |
| `volt` | ⚡ | Electric discharge |
| `storm` | ⛈️ | Lightning storm |

### ℹ️ Info

| Theme | Icon | Visual style |
|-------|------|-------------|
| `info` | ℹ️ | Dark blue card with blue left border and circular icon wrap |
| `notification` | 🔔 | Deep navy card with blue app-icon bubble and pulsing red badge |
| `aurora` | 🌌 | Dark card with shifting aurora gradient background |
| `hologram` | 🔷 | Holographic card with grid lines, horizontal scan beam and glitch flicker |
| `presence` | 🏠 | Dark cyan card with expanding ping rings radiating from icon |
| `update` | 🔄 | Dark card with spinning double progress ring |
| `cloud` | ☁️ | Soft floating cloud pulse |
| `satellite` | 📡 | Radiating signal waves |
| `tips` | 💡 | Amber lightbulb glow |
| `light` | 🔆 | Warm incandescent glow with conical light beam fanning out from icon; bulb flares on pulse |
| `music` | 🎵 | Dark purple/magenta card with musical notes (♪ ♫ ♩ ♬) floating upward and pulsing icon glow |
| `arcade` | 🕹️ | 3D Tron grid |
| `prism` | 💎 | Prismatic spectrum |
| `frost` | ❄️ | Snow & frost |

### ✅ OK / All Clear

| Theme | Icon | Visual style |
|-------|------|-------------|
| `success` | ✅ | Dark green card with green left border |
| `check` | 🟢 | Dark green card with pulsing ring around icon |
| `confetti` | 🎉 | Dark green card with floating coloured particles |
| `heartbeat` | 💓 | Dark card with scrolling ECG line at the bottom and beating pulse ring |
| `shield` | 🛡️ | Dark teal card with rotating scan wave and glow pulse |
| `power` | ⚡ | Dark green card with energy surge lines and lightning zap |
| `sunrise` | 🌅 | Warm golden rising light |
| `plant` | 🌱 | Green growing pulse |
| `lock` | 🔒 | Deep blue secure pulse |
| `diamond` | 💠 | Crystal shimmer |
| `quantum` | ⚛️ | 3D atomic orbitals |

### 🎨 Style

| Theme | Icon | Visual style |
|-------|------|-------------|
| `ticker` | 📰 | Full-width scrolling news ticker bar with all active alerts |
| `neon` | ⚡ | Cyberpunk black card with cyan/magenta glow and scanning line |
| `glass` | 🔮 | Glassmorphism card with purple/pink gradient and frosted border |
| `matrix` | 💻 | Terminal-style green-on-black monospace card with blinking cursor |
| `minimal` | 📋 | Clean light card with dynamic accent left border |
| `retro` | 📺 | CRT amber phosphor card with scanlines, screen flicker and warm glow |
| `cyberpunk` | 🤖 | Neon purple/cyan diagonal stripes with glitch bar |
| `vapor` | 🌸 | Vaporwave perspective grid with pink/cyan gradient |
| `lava` | 🌋 | Black card with floating orange lava blobs |

### ⏱️ Timer *(available for `timer.*` entities and sensors with `device_class: timestamp`)*

| Theme | Icon | Visual style |
|-------|------|-------------|
| `countdown` | ⏱️ | Horizontal progress bar at the bottom that shrinks as time passes. Pulses red when < 20% remaining. |
| `hourglass` | ⏳ | Background vertical fill that drains from top to bottom, like sand in an hourglass. |
| `timer_pulse` | 💥 | Card glows with a pulsing halo — pulse speed increases as time runs out. |
| `timer_ring` | 🔵 | SVG circular ring on the right side with the countdown in the center. |

All timer themes transition green → orange → red as the remaining time decreases. When using a `device_class: timestamp` sensor (e.g. an Alexa/Echo timer sensor), the progress bar is hidden since no total duration is known — the countdown still shows.

> **Note:** The `clear_theme` accepts any theme from the ✅ OK category: `success`, `check`, `confetti`, `heartbeat`, `shield`, `power`, `sunrise`, `plant`, `lock`.

---

## How It Works

### Alert lifecycle

1. Configure one or more **alerts**, each linked to an entity + condition
2. When an entity matches the condition (and any extra `conditions` rules), the alert becomes **active**
3. Active alerts are shown **in list order** (drag to reorder in the editor)
4. The card **displays** the current alert and **auto-cycles** through multiple active alerts
5. Use ◀ / ▶ buttons (or swipe) to jump between alerts manually
6. **Tap** or **hold** the card to execute configured actions
7. **Snooze** any alert with 💤 — one tap for fixed duration, or choose from the menu
8. **📋** opens the alert history with timestamps
9. When no alerts are active and `show_when_clear: true`, the card shows the **all-clear state** (message, clock, or weather)

### Transition animations

When multiple alerts are active, the card cycles using the selected animation:

| Animation | Description |
|-----------|-------------|
| `fold` *(default)* | 3D page-turn along the X axis |
| `slide` | Horizontal push left/right |
| `fade` | Cross-dissolve opacity fade |
| `flip` | RotateY card flip |
| `zoom` | Scale punch in/out |
| `glitch` | Clip-path jitter digital noise |
| `bounce` | Elastic spring from below |
| `swing` | RotateZ pendulum |
| `blur` | Gaussian dissolve |
| `split` | Vertical split (top up, bottom down) |
| `roll` | RotateY + translateX combined roll |
| `curtain` | Opens from center (theater curtain) |

### Manual alert navigation

When 2 or more alerts are active, **◀** and **▶** buttons appear on the left/right edges on hover (first touch on mobile). Clicking jumps to the previous/next alert and resets the auto-cycle timer. On mobile, **left/right swipe** also navigates (if `swipe_to_snooze` is enabled, left-swipe keeps its snooze behaviour and only right-swipe navigates).

### Secondary entity value

Display a live entity value as a second line below the alert message:

> 📄 YAML: [Secondary entity value](easy-alert-card-yaml.md#secondary-entity-value)

### tap_action / hold_action / double_tap_action

Standard Lovelace interactions — tap, hold (500 ms), or double-tap the whole card to trigger any action:

> 📄 YAML: [tap_action / hold_action / double_tap_action](easy-alert-card-yaml.md#tap_action--hold_action--double_tap_action)

> When `double_tap_action` is set, a single tap waits 300 ms to distinguish the two gestures.

Supported action types: `call-service`, `navigate`, `more-info`, `url`, `none`.

#### `confirmation` — ask before executing *(new in 1.3.9.9.5)*

Any of the action fields (`tap_action`, `hold_action`, `double_tap_action`, `snooze_action`, and the card-level `clear_*_action`) now support the HA-native `confirmation` field. When set, a confirmation dialog appears before the action fires — perfect for destructive operations:

> 📄 YAML: [confirmation — ask before executing](easy-alert-card-yaml.md#confirmation--ask-before-executing)

**Short form** — reuse the default text:

**Full form** with per-user exemptions:

Any user listed under `exemptions` skips the prompt — useful when you want the owner to bypass while guests must confirm.

Fully editable in the visual editor: every action section now has an **Ask for confirmation** toggle with an optional custom message field.

### on_change — trigger on any state change

Fire an alert whenever an entity changes state, regardless of the `operator`/`state` condition. The alert stays visible until the next state change, or auto-dismisses after `auto_dismiss_after` seconds:

> 📄 YAML: [on_change — trigger on any state change](easy-alert-card-yaml.md#on_change--trigger-on-any-state-change)

### time_range — restrict to a time window

> 🧩 Still supported in YAML. The visual editor stores this as a [rule set](#-rule-sets).

Show an alert only within a specific time window. Supports midnight crossing:

> 📄 YAML: [time_range — restrict to a time window](easy-alert-card-yaml.md#time_range--restrict-to-a-time-window)

The card re-evaluates at each minute boundary so alerts appear and disappear on time without any entity state change. Leave both fields empty for always-active.

### visible_to — per-alert user filter (removed)

> **Removed in 2026.12.11.30.** Who sees an alert is set only on Easy Alerts & Popups' Targets tab (logins, devices,
> card IDs). Cards that still have `visible_to` show those alerts to every login; import the card (Targets → Import
> from dashboards) and give it a target.

Restrict an alert to specific Home Assistant users without separate cards or conditional wrappers:

> 📄 YAML: [visible_to — per-alert user filter](easy-alert-card-yaml.md#visible_to--per-alert-user-filter)

| Value | Effect |
|-------|--------|
| `admin` | Admins only |
| `non_admin` | Non-admin users only |
| `"Display Name"` | Single user by display name |
| `["Name1", "Name2"]` | Multiple users by display name |
| *(omit)* | Shown to everyone |

### device_class — auto-discover by device class

> 🧩 Still supported in YAML. The visual editor stores this as a [rule set](#-rule-sets).

Instead of listing individual entities or writing a text filter, specify a HA device class. The card auto-discovers every entity with that class and creates one alert per match:

> 📄 YAML: [device_class — auto-discover by device class](easy-alert-card-yaml.md#device_class--auto-discover-by-device-class)

Supports the same `include`/`exclude` panel as `entity_filter` and all the same message placeholders (`{name}`, `{state}`, `{entity}`, `{device}`).

### Jinja2 in the `state` trigger field

The trigger threshold itself can be a Jinja2 template — useful when the threshold is stored in a helper entity:

> 📄 YAML: [Jinja2 in the state trigger field](easy-alert-card-yaml.md#jinja2-in-the-state-trigger-field)

Any HA template that evaluates to a string or number works here.

### All-clear widget (clock / weather / forecast)

When `show_when_clear: true` is set and no alerts are active, the card can show an animated clock, live weather display, or 7-day forecast instead of a plain text message:

> 📄 YAML: [All-clear widget (clock / weather / forecast)](easy-alert-card-yaml.md#all-clear-widget-clock--weather--forecast)

| Mode | Display |
|------|---------|
| `message` | Standard all-clear text message (default) |
| `clock` | Animated digital clock with date, deep navy background and blue glow |
| `weather` | Animated weather background with condition, temperature, wind speed, humidity |
| `weather_clock` | Weather background + clock badge in top-right corner |
| `forecast` | **NEW** — full 7-day forecast grid: emoji, high/low temp, precipitation bars, today highlighted |
| `weather_forecast` | **NEW** — alternates every 5 s between current weather + clock and 7-day forecast |

Weather modes show full animated particle backgrounds (sun rays, stars/moon/aurora, floating clouds, fog, wind streaks, rain, snow, hail, lightning, exceptional). All weather info and the clock are rendered as frosted-glass corner badges so the animated sky stays fully visible.

#### 🗓️ 7-day forecast widget

The `forecast` and `weather_forecast` modes display a full-width daily forecast grid sourced from HA's `weather/subscribe_forecast` WebSocket API (HA 2023.9+):

- **Weather emoji** and condition label for each day
- **High / low temperatures** color-coded: blue (cold) → amber (warm) → red (hot)
- **Precipitation probability bar** visible when ≥20%
- **Today's column** elevated with frosted glass, floating emoji animation, and accent glow
- Day labels auto-localized via `Intl.DateTimeFormat` in all 11 supported languages

When used with `show_widget_in_cycle: true`, the card ensures **both** the weather panel and forecast panel have been shown before advancing to the next alert.

#### Clock styles (`clear_display_mode: clock`)

| Style | Visual |
|-------|--------|
| *(default)* | Deep navy background, blue glow digits |
| `aurora` | Animated northern-lights gradient background, green glow |
| `gold` | Warm golden hue, thin weight digits |
| `matrix` | Black background, monospace green digits with scanline glow |

#### Weather badge styles (all weather modes)

| Style | Layout |
|-------|--------|
| *(default)* | Animated sky, frosted corner badges |
| `stage` | Large centered clock on top; weather compacted into a single horizontal frosted pill below |
| `split` | Card divided into two equal full-height panels — left: weather icon + temperature, right: clock |
| `cinematic` | Animated weather background fills the entire card; all info condensed into a transparent caption bar pinned to the bottom |
| `wallpanel` | Default layout with larger weather typography for wall-mounted displays; hides high/low temperatures and wind and focuses on temperature + humidity |

> The `split` style works with all weather modes including `weather_forecast` — the first panel shows weather + clock side by side, then alternates with the 7-day forecast.

Configure these in the editor (All Clear tab). Use `clear_clock_show_date` to toggle the date display, and `clear_clock_date_position` (`above` / `below`) to choose its position relative to the time.

### Weather/time as a slide in the alert cycle

Insert the configured clear widget (clock / weather / weather+clock) as an extra slide in the alert rotation — displayed between alerts like any other:

> 📄 YAML: [Weather/time as a slide in the alert cycle](easy-alert-card-yaml.md#weathertime-as-a-slide-in-the-alert-cycle)

The widget uses the same `cycle_animation` and `cycle_interval` as alerts. Enable this in the editor (Cycling & Animation section), visible only when `clear_display_mode` is already configured.

### Banners and popups

The editor has two pages for what shows **over** the dashboard when one of this card's alerts triggers: **🔔 Banners** (a strip at the top, centre or bottom) and **🪟 Popups** (a window with any cards you build, such as cameras). A card shows one or the other; use a second card for both. Popups that automations send (Easy Alerts & Popups) don't need a card at all. The YAML keys keep their `overlay_…` names.

#### Banners

Enable a global floating banner that fires when a new alert triggers — **visible from any dashboard view**, not just the one where the card lives:

> 📄 YAML: [Overlay / toast notification](easy-alert-card-yaml.md#overlay--toast-notification)

How it works:
- When the card's view is **currently visible**, the banner is suppressed (no redundant notification — the card itself already shows the alert).
- When you navigate away to another view (or the card is off-screen), an independent watcher reads entity states from the always-present `<home-assistant>` element every 2 seconds and fires the banner automatically.
- A 10-second deduplication window prevents the same alert from firing twice.
- The banner is styled according to the alert category (Critical / Warning / Info / OK / Style / Timer) and dismisses automatically after `overlay_duration` seconds, or manually via the × button.

#### Overlay scale

Use `overlay_scale` to enlarge the entire banner for wall-mounted tablets or TVs:

| Value | Effect |
|-------|--------|
| `1` | Default size |
| `1.5` | 50% larger — font, icon, padding, border-radius all scale |
| `2` | Double size — ideal for wall tablets |
| `3` | Triple size — for TV or kiosk displays |

The max-width grows with the scale while staying within the viewport. Camera snapshot images (if set) also scale proportionally.

Position options:
| Value | Behavior |
|-------|----------|
| `top` | Slides in from the top of the screen |
| `top-left`, `top-right` | In that top corner |
| `center` | Pops in at the center of the screen (scale animation) |
| `bottom` | Slides in from the bottom of the screen |
| `bottom-left`, `bottom-right` | In that bottom corner |

**Banner width** (`overlay_banner_width`): at most this wide, px (`410`) or with a unit (`50vw`); default 520px. A narrow banner in a corner looks like a toast.

#### A card in a popup instead of the banner

Turn on the **Popups** page (`overlay_content: card`) and paste any card into **Popup card** (`overlay_card`): cameras, buttons, a grid of both. When an alert triggers, the card opens in a popup, full screen by default.

- It opens on every view, **including the card's own** (a banner waits until you leave that view).
- It stays until it's closed with ✕, a tap outside or Escape, unless you set a duration. Touching it restarts the duration.
- While it's open, banners from the page underneath wait and show once it closes. Easy Alert Cards inside the popup keep working.
- The card is built when the popup opens and removed when it closes, so camera streams stop.
- Snooze and dismiss apply as for the banner. **▶ Test overlay** opens the real popup.

Example: a doorbell / driveway popup with two live cameras, raised by any of four motion sensors unless motion alerts are bypassed:

```yaml
type: custom:easy-alert-card
overlay_mode: true
overlay_content: card
overlay_title: "{time}"
overlay_card:
  type: vertical-stack
  cards:
    - type: picture-entity
      entity: camera.front_door_live
      camera_view: live
      show_name: false
      show_state: false
    - type: picture-entity
      entity: camera.driveway
      camera_view: live
      show_name: false
      show_state: false
rule_sets:
  - id: front_motion
    name: Front motion
    groups:
      - mode: include
        match: all
        rules:
          - { field: entity_id, op: in, values: [binary_sensor.front_motion, binary_sensor.doorbell_motion, binary_sensor.driveway_motion] }
          - { field: state, op: eq, value: "on" }
          - { field: other_entity, entity: input_boolean.bypass_motion, op: eq, value: "off" }
alerts:
  - rule_set: front_motion
    message: Motion at the front
    theme: motion
```

| Option | Default | |
|---|---|---|
| `overlay_content` | `banner` | `card` shows `overlay_card` in a popup |
| `overlay_card` | | Any card config. Until it's set, the overlay shows the banner |
| `overlay_title` | *(none)* | Title bar text. `{time}` = when it opened, `{message}` = the alert's message, `{entity:sensor.x}` = an entity's state. No title = no title bar (the ✕ floats top-right) |
| `overlay_width` / `overlay_height` | `100` / *(the card's height)* | A number is a share of the screen (vw / vh); `600px` is a fixed size. `overlay_height: 100` = the whole screen height |
| `overlay_fit` | `true` | No scrolling: when the card is taller than the screen, the popup gets narrower until it fits, which also leaves room to tap outside it. Each camera picture (`picture-entity`, `picture-glance`) keeps its camera's shape (learned the first time, from its snapshot or stream), so the popup opens once at its final size. Set `aspect_ratio` on a picture to choose its shape yourself. A card that doesn't get shorter when narrower keeps the full width and scrolls |
| `overlay_close_button` / `overlay_tap_outside` | `true` | ✕ button, and closing by tapping outside the card |
| `overlay_duration` | `30` for a popup | Seconds before it closes on its own (it starts over when you touch it, or when the alert fires again); `0` = until closed |
| `overlay_dismissible` | `true` | `false` = no ✕, no tap outside, no Escape: it closes after `overlay_duration` only |

The popup is card-wide: every alert of that card opens it. For other alerts with a banner, use a second Easy Alert Card. A newer popup (from any card, or pushed) replaces the one that's open; banners wait until it closes.

#### Waking the screen

A popup on a dark tablet, or behind its screensaver, isn't seen. How the screen is woken depends on what shows the dashboard:

- **Kiosk Satellite:** the card does it. Before showing a card popup it stops the screensaver and turns the screen on, waits until the screensaver is gone, then opens the popup. While the popup is open, the screensaver stays off. Settings on the Popups page: **Stop the screensaver and turn the screen on first** (`overlay_wake`; on by default for a card popup, off for banners) and **Keep the screensaver off while the popup is open** (`overlay_hold_screensaver`, default on).
- **Home Assistant Companion app:** a sleeping phone or tablet pauses the dashboard, so the card on it can't wake it. Let Home Assistant do it, from the same trigger as the alert:

  ```yaml
  # Android: turn the screen on and bring the dashboard to the front
  - action: notify.mobile_app_wall_tablet
    data:
      message: command_screen_on
      data: { command: keep_screen_on }
  - action: notify.mobile_app_wall_tablet
    data:
      message: command_webview
      data: { command: /dashboard-wall/0 }
  # iOS (Companion kiosk mode, app open): drop the screensaver
  - action: notify.mobile_app_ipad
    data:
      message: kiosk_hide_screensaver
  ```

  `command_screen_on` doesn't unlock a lock screen, so this suits a device with no lock screen that runs the Companion app as its kiosk. The first `command_webview` asks for the *Display over other apps* permission.
- **Any other browser:** it can't wake its screen; the popup or banner shows when someone looks.

**Kiosk Satellite tip:** its *Filter dashboard updates* optimization (on by default) drops state changes for entities that aren't shown on the current view. An alert on a sensor that isn't on the tablet's view may then never trigger there. Turn the optimization off, or show the sensor on the view.

#### Showing an alert from an automation

**Best: the [Easy Alerts & Popups](https://github.com/Ltek/easy-alert-popups) integration.** Its action `easy_alerts.show` reaches every open screen for any login (admin or not, so wall tablets too), on any page, and can target users or single devices (name each device in Settings → Devices & services → Easy Alerts & Popups → Configure, or on the device under Popups → **This device's name**). It loads this card's code on every page, so you don't need the card on a dashboard. The events below still work without it.

**Which way to use:** an alert on the card only works in a browser that has loaded that card at least once (the browser saves its alerts then, and watches for them from any view after that). A browser that never opened the card's view, or a phone app that shows a different dashboard, shows nothing. An event needs no setup: every browser with Easy Alert Card loaded at all shows it, like a Browser Mod popup.

**With an ordinary alert** (works for every user): let the automation change a helper, and give the card an alert on it. For example, an `input_button.front_popup` that the automation presses, and an alert with `entity: input_button.front_popup` and **Trigger on ANY state change** (`on_change: true`). All the alert's settings apply: popup or banner, snooze, wake.

**With an event** (shows at once, admin users only): fire `easy_alert_show`, and every browser with Easy Alert Card loaded shows it, on any view:

```yaml
- event: easy_alert_show
  event_data:
    title: "Front door"
    card:                       # a card → popup; leave it out for a banner
      type: picture-entity
      entity: camera.front_door_live
      camera_view: live
    users: [Wallpanel]          # optional: only these Home Assistant users (name or id)
```

| Field | | |
|---|---|---|
| `card` | | Any card config: shown as a popup. Without it (and without `view`), `message` is shown as a banner |
| `view` | | A dashboard view as the popup: `dashboard/view`, e.g. `eac-popups/doorbell` (see below) |
| `message`, `title` | | Banner text (title as a second line), or the popup's title |
| `theme`, `icon`, `badge` | | Banner look (`badge: false` = none) |
| `priority` | info | `critical`, `warning`, `info`, `low`: a newer popup replaces the open one unless the open one is higher (a lower one waits and shows after it, if it hasn't expired); a banner's badge |
| `duration` | popup `30`, banner `8` | Seconds before it closes on its own; `0` = until closed |
| `position` | `top` | Banner position: `top`, `center`, `bottom` |
| `width`, `height` | `100`, the card's height | Popup size, as `overlay_width` / `overlay_height` (it fits to the screen as `overlay_fit`) |
| `dismissible` | `true` | `false` = it can only close on its own |
| `wake` | popup `true`, banner `false` | Kiosk Satellite: wake the screen first |
| `users` | everyone | Home Assistant user names or ids to show it for |

Give each camera picture its `aspect_ratio` (for example `"1:1"` for a square doorbell, `"16:9"` for most cameras) and the popup opens at exactly the picture's size, on every device, from the first time. Without it the card learns the camera's shape the first time it plays.

Home Assistant lets only **admin** users receive custom events, so a non-admin login (often a wall tablet's) never sees them; use the helper way there. Any admin's browser receives every event, so don't put secrets in one. The same event twice within 10 seconds shows once.

**A popup you design on a dashboard:** make a dashboard for popups (Settings → Dashboards → Add, for example *EAC popups* at `eac-popups`; it can be hidden from the sidebar), add a view with a path (`doorbell`), and put the cards on it in the normal editor. Then send just its name:

```yaml
- event: easy_alert_show
  event_data:
    title: "{{ now().strftime('%I:%M %p') }}"   # leave out to use the view's title
    view: eac-popups/doorbell
```

Each browser reads the view from Home Assistant when the event comes, so an edit shows the next time it opens, on every device, with nothing to set up on them. `dashboard` is the dashboard's URL path (`lovelace` for the default one); `view` is the view's path or its number (`0` = the first). Masonry and panel views give their cards, sections views every section's cards (headings left out), stacked top to bottom. The login has to be allowed to open that dashboard. If the view can't be read, the popup says why.

**Closing a popup:** ✕, a tap outside, Escape, or after `duration`. A button in the popup can close it with `tap_action: { action: fire-dom-event, easy_alert: close }`, and an automation can close it on every device with the event `easy_alert_close` (optional `users`).

**Which browsers are ready:** fire `easy_alert_report` with `todo: todo.your_list`, and every open browser (admin logins) adds one line to that to-do list: the device (Companion app, Kiosk Satellite, or browser), the user, the card version, which overlay cards it has saved, and the page it is on.

#### Phones with a notch, and testing the banner

On phones the banner keeps clear of the notch, status bar and home bar (**Keep clear of the notch and status bar**, `overlay_safe_area`, on by default). If it still sits too close to the edge on your phone, set **Extra space from the screen edge** (`overlay_edge_offset`, px).

Click **▶ Test banner** on the Banners page (or **▶ Test popup** on the Popups page) to show the real banner right away with your settings, or **▶** next to an alert to preview that alert. It works from the editor on any device, so you can check the position on your phone.

### Snooze

Tap 💤 on any active alert to snooze it. Two modes (configurable in Global Defaults → Snooze):

- **Menu** *(default)* — choose 1h / 4h / 8h / 24h from a menu on the card
- **Fixed duration** — configure 30min / 1h / 4h / 8h / 24h for immediate one-tap snooze

Snoozed alerts persist in `localStorage` and the card restores them automatically when the duration expires. A small amber 💤 pill appears when some alerts are snoozed while others remain active — tap it to resume all.

#### 🔄 Cross-device sync *(new in 1.3.9.9.5)*

If you have multiple browser tabs / wall panels / mobile devices all showing the same alert, snoozing, dismissing, or clearing a persistent alert on **one** device now propagates to **all the others in real time**. No configuration required — the card uses Home Assistant's WebSocket event bus (`alertticker_sync` events) to broadcast state changes. Each card instance ignores its own broadcasts via a per-tab device ID, so there are no loops.

Works for all state transitions:
- Snooze / unsnooze
- Dismiss / reset all dismissed
- Persistent alert dismiss

**Note:** Because the sync uses live events, a device that was offline (browser closed) when a snooze happened won't automatically catch up when it comes back online. In that case its local storage still holds the last-known state until the next sync event or the alert re-triggers.

**Requires admin user (since 1.3.9.9.6):** Home Assistant restricts custom-event WebSocket subscriptions to admin/owner accounts only. For **non-admin** users the card silently skips subscribing (no HA log noise, no errors) and falls back to local-only snooze/dismiss — exactly like pre-1.3.9.9.5. If you want cross-device sync to work for a specific user, that user needs the admin role in Home Assistant.

### snooze_action

Execute a Lovelace action when the 💤 button is tapped, in addition to snoozing. Useful for resetting sensors:

> 📄 YAML: [snooze_action](easy-alert-card-yaml.md#snooze_action)

### Alert history

Tap 📋 to flip the card and view a timestamped log of every alert that became active. Includes a Clear button. History is stored in `localStorage` (configurable max: 25 / 50 / 100 / 200 events).

### entity_filter

> 🧩 Still supported in YAML. The visual editor stores this as a [rule set](#-rule-sets).

Instead of specifying a single entity, write a text filter. The card finds all entities whose ID or friendly name contains the filter text and creates one alert per match:

> 📄 YAML: [entity_filter](easy-alert-card-yaml.md#entity_filter)

**Message placeholders:**

| Placeholder | Replaced with |
|---|---|
| `{name}` | Entity friendly name |
| `{entity}` | Entity ID |
| `{state}` | Current state value (translated) |
| `{device}` | HA device name from the device registry |
| `{area}` | HA area name (from entity or device area assignment) |
| `{timer}` | Live countdown for `timer.*` entities (`mm:ss` / `h:mm:ss`) |
| `{trigger_state}` | State the entity had when the alert **first fired** — useful for `persistent: true` alerts where the sensor may return to normal while the alert stays visible |
| `{trigger_attribute}` | Attribute value at fire time (only when `attribute:` is set) |
| `{trigger_time}` | Local time string of when the alert first fired |

The matched entity's friendly name is also automatically shown below the message so you always know which device triggered the alert.

### HA template syntax in messages

The `message` field (and `secondary_text`) supports **full Jinja2 template syntax** — rendered server-side by Home Assistant via the WebSocket API, with live updates whenever entities change.

> 📄 YAML: [HA template syntax in messages](easy-alert-card-yaml.md#ha-template-syntax-in-messages)

Any template that works in HA automations and template sensors works here too.

**Editor preview:** type a filter text and a live counter shows how many entities match. Click the counter to expand a full list with names, entity IDs and current states. Click any entity to exclude it (✗) or re-include it (✓).

### Timer themes

Select a `timer.*` entity and use one of the 4 dedicated timer themes. The card reads `finishes_at` from the timer attributes and updates the display every second:

> 📄 YAML: [Timer themes](easy-alert-card-yaml.md#timer-themes)

Use `{timer}` in the message to display the live countdown (`mm:ss` or `h:mm:ss`).

When a timer entity is selected in the editor, `state` is automatically set to `active` and the theme switches to `countdown`.

### Numeric / comparison conditions

> 📄 YAML: [Numeric / comparison conditions](easy-alert-card-yaml.md#numeric--comparison-conditions)

Supported operators: `=` (default), `!=`, `>`, `<`, `>=`, `<=`, `contains`, `not_contains`.

### Attribute-based triggers

> 📄 YAML: [Attribute-based triggers](easy-alert-card-yaml.md#attribute-based-triggers)

### AND / OR multi-entity conditions

> 🧩 Still supported in YAML. The visual editor stores this as a [rule set](#-rule-sets).

> 📄 YAML: [AND / OR multi-entity conditions](easy-alert-card-yaml.md#and--or-multi-entity-conditions)

- `and` — all conditions must match (default)
- `or` — at least one must match: the alert's own condition **or** any extra condition (an alert without its own condition shows when any extra condition matches)

### HA icons (mdi:)

> 🎨 In the visual editor this is set on a **custom theme** (Themes → Icon); every alert using the theme follows.

Enable the `use_ha_icon` toggle per alert to use a native HA icon instead of an emoji. When enabled, the card first reads the entity's icon from the HA entity registry — so you get the correct icon automatically without setting it manually. You can also pick any `mdi:` or `hass:` icon from the native HA icon picker in the editor. Combine with `icon_color` to tint the icon with any CSS color.

Any icon namespace is accepted — not just `mdi:` and `hass:`. Icons from `hue:`, `phu:`, `cil:`, and any other custom set registered via `extra_module_url` work automatically.

### Entity picture / custom image as icon *(new in 1.3.9.8)*

> 🎨 In the visual editor this is set on a **custom theme** (Themes → Icon); every alert using the theme follows.

Two new options let you use an image instead of an emoji or MDI icon.

**`use_entity_picture`** — pulls the image HA shows for the entity (`entity_picture` attribute). Works with any entity that exposes a picture: bin/waste sensors, person trackers, camera thumbnails, weather entities, etc.

> 📄 YAML: [Entity picture / custom image as icon](easy-alert-card-yaml.md#entity-picture--custom-image-as-icon)

**`icon_image`** — point directly to any image by path or URL, without needing an entity with `entity_picture`. Takes priority over `use_entity_picture` if both are set.

Both options render a small rounded square image. `icon_size` accepts any CSS length (`2rem`, `48px`, etc.) and its field appears automatically in the visual editor when either option is active.

### Message placeholders

`{state}`, `{name}`, `{entity}`, and `{device}` work in the `message` field of **any** alert that has an entity set — not just `entity_filter` alerts:

> 📄 YAML: [Message placeholders](easy-alert-card-yaml.md#message-placeholders)

### secondary_text

A static second line displayed below the message. Supports placeholders. Does not require a secondary entity:

> 📄 YAML: [secondary_text](easy-alert-card-yaml.md#secondary_text)

### Badge customization

> 🎨 In the visual editor this is set on a **custom theme** (Themes → Severity label); every alert using the theme follows.

Hide the category badge or replace its text:

> 📄 YAML: [Badge customization](easy-alert-card-yaml.md#badge-customization)

### Sound notifications

Play an audio tone when an alert becomes active. Uses the Web Audio API — no files required for the default tones:

> 📄 YAML: [Sound notifications](easy-alert-card-yaml.md#sound-notifications)

Default tones by category: Critical = double high beep · Warning = medium beep · Info = soft beep · OK = rising chime.

> **Note:** requires browser autoplay permission. Works out of the box on wall-mounted tablets with HA Companion.

### Large buttons

Always-visible pill-shaped 💤 and 📋 buttons — useful for wall-mounted tablets where hover is not available:

> 📄 YAML: [Large buttons](easy-alert-card-yaml.md#large-buttons)

### Swipe to snooze

Enable a left-swipe gesture to snooze the current alert on touch devices. Works independently of `tap_action` and `hold_action` — no conflict:

> 📄 YAML: [Swipe to snooze](easy-alert-card-yaml.md#swipe-to-snooze)

Swipe at least 60 px horizontally to trigger. Uses the configured `snooze_duration` (or 1 h if none is set).

### Invisible touch zone (mobile)

A 22%-wide invisible zone on the right side of the card reveals the action buttons (snooze / history / nav arrows) on the first tap. The buttons auto-hide after 4 seconds. Never interferes with `tap_action`, `hold_action`, or `double_tap_action`.

### Vertical layout

Stack the icon on top and the message below, centered — useful for narrow columns or square card grids:

> 📄 YAML: [Vertical layout](easy-alert-card-yaml.md#vertical-layout)

Works with all 50 themes. The **Ticker** theme keeps its horizontal scrolling. Can be combined with `ha_theme: true` and `large_buttons: true`.

### HA theme adaptation

Adapt the card's color palette to the active Home Assistant global theme:

> 📄 YAML: [HA theme adaptation](easy-alert-card-yaml.md#ha-theme-adaptation)

When enabled:
- Card background → `--card-background-color`
- Text → `--primary-text-color` / `--secondary-text-color`
- Critical badges/borders → `--error-color`
- Warning badges/borders → `--warning-color`
- Info badges/borders → `--info-color`
- OK badges/borders → `--success-color`

All 50 visual themes retain their animations and layouts — only the color palette adapts. Compatible with Mushroom, Material, iOS, and any custom HA theme.

### Severity border

Each alert block also gets a 1px border in its severity color (critical/warning/info/OK), separate from the badge/text colors above. Turn it off per-card while keeping the color-coded badges and icons:

> 📄 YAML: [Severity border](easy-alert-card-yaml.md#severity-border)

Default: `true` (on) — existing dashboards are unaffected. The border width is also exposed as the `--atc-severity-border-width` CSS custom property (default `1px`) if you'd rather control it theme-wide instead of per-card:

`severity_border: false` on the card always wins over the theme variable.

### Card border

Enable a persistent visible border around the card using the standard HA border style:

> 📄 YAML: [Card border](easy-alert-card-yaml.md#card-border)

Default: `false` (off). Uses `--ha-card-border-width` and `--ha-card-border-color` from the active HA theme. When `card_border` is on and the card is otherwise hidden (no alerts, `show_when_clear` off), a subtle dashed placeholder with a 🔔 icon is shown so the card remains discoverable and editable.

### Test mode

Force all configured alerts to display as active — useful for previewing the card appearance without waiting for real conditions:

> 📄 YAML: [Test mode](easy-alert-card-yaml.md#test-mode)

> Test mode only applies while this card's editor is open: a config saved with `test_mode: true` behaves normally once the editor is closed (a yellow banner shows it while editing).

In the visual editor, open the **Alerts tab** → enable **Test mode** at the bottom → expand any alert to instantly preview it on the card.

---

## Install via HACS

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Ltek&repository=easy-alert-card&category=plugin)

1. Click the button above, **or** open **HACS → ⋮ → Custom repositories** and add `https://github.com/Ltek/easy-alert-card` as type **Dashboard**
2. Find **Easy Alert Card (Ltek)** and click **Download**
3. **Reload** your browser

---

## Visual Editor

No YAML knowledge required. The editor uses a **hub-and-spoke** layout: the main menu shows all sections as tiles; click any tile to open it.

### 🧩 Rule Sets tab

Create **entity** and **notification** rule sets: name, include and exclude rules (field + operator + value) with Home Assistant's own pickers (labels, areas, floors, entities) and lists of your device classes, domains and integrations, and a live match list right under the ID, with **Exclude** / **Include** buttons per entity, and the alerts using the set at the top. See [Rule Sets](#-rule-sets) and [Notification alerts](#-notification-alerts).

### 🔔 Alerts tab

Add an alert with **Entity**, **Entity Rule Set** or **Notification Rule Set**, or from **Alert Presets**: each preset shows how many entities it can match on your system and how many are active now (click the count for the list), with **Create** (stays on the list) and **Create & edit** (opens the new alert). Preset alerts are inserted by importance — critical ones near the top. An alert's type is fixed when it's added.

Inside an entity rule-set alert, **Can match N entities** lists every entity it can cover, whatever their state right now; a green state marks the ones alerting now.

**Themes** (main screen) — all look settings live on themes, so an alert looks exactly like its theme and the editor preview matches the live card. There are two kinds:

- **Built-in themes** are fixed templates. Open one (👁) to see it and its preset associations; **✎+ Duplicate to customize** makes an editable copy.
- **Custom themes** (*My themes*) are your copies, each marked *based on Flood* etc. — rename, duplicate, delete (its alerts go back to the built-in), 🔍 preview. A custom theme's panel has Icon (theme icon, emoji, the entity's own icon, a custom `mdi:` icon, entity picture, image; color, size), Message / Entity info text (size, color), Severity label (show / hide, text), Effects (disable animations, pulse, flash background), Colors (accent, background) and Layout (card height, font scale, centered text, card border, severity border), with **Reset look to <built-in>**. *Default* means the Global Defaults value or the built-in's own look.

Buttons at the top filter the list — only the matching themes are shown, grouped by category (Critical, Warning, Info…) and sorted by name: **Themes in Use**, **My Custom Themes**, **Alert Presets**, **Built-Ins**. Every Reset asks for confirmation first. The alert editor has no look settings any more — it picks a theme and links to *Edit theme* or *Duplicate & customize theme*. Vertical, large buttons, the counter and the snooze / history buttons stay card-wide (Global Defaults).

When the editor opens a config with per-alert look settings (`icon`, `color`, `show_badge`, `badge_label`, `disable_animation`, …), it moves them into custom themes — alerts with the same base theme and settings share one — and says so once. The card itself still honours per-alert look keys written in YAML.

**Alert Presets and associations** are separate from the look and can be set on any theme, built-in or custom. Every preset shows what it is associated with as chips: a domain (`lock`), a device class (`class: moisture`), `notifications`, or *you pick the entity*. In a theme's *Alert Preset* group every association is a chip with ✕ — built-in ones (e.g. `class: door · Doors & Windows`) and your own domains / device classes alike. **+ Add association…** offers built-in associations from other themes (picking one *moves* it here), device classes and domains found in your HA. Removing a built-in association drops it from its preset (a preset with nothing left disappears); **Reset associations** restores the defaults. Your own domains / classes build one alert with the theme — when the state matches the optional *alert when state is*, otherwise on any change. Alerts created from a preset are separate copies.

> 📄 YAML: [Custom themes & Alert Preset associations](easy-alert-card-yaml.md#custom-themes--alert-preset-associations)

In **Alert Presets**, 🔍 on a preset previews it on the card in the editor's preview pane (only while editing; the preview is passed to the card directly, never through the card config, so saving can't store it — it stops when you click 🔍 again, close the panel or change anything).

On the main screen, **🚀 Quick Start** (click to open) explains how to get going with Alert Presets.

Each alert row: the theme icon, the name, then **Show in overlay**, on/off, duplicate, delete, and on the far right ▲▼ and the drag handle to reorder (the order decides which alert shows first). **Show in overlay** is greyed until the card's overlay is on. Click a row to open its settings in the same panel. Sections, top to bottom: **Options** (Persistent / Sticky, Show in overlay, per-alert snooze duration, and Trigger on any change for rule-set alerts), **Appearance** (theme, the entity-name line under the message, icon — theme icon, custom emoji, the entity's own HA icon, a custom `mdi:` icon, the entity picture (photo / thumbnail) or an image, accent color, animations, custom card), the alert's source / **Condition**, timing, **Message**, secondary values, sound, TTS, push, camera, visibility, **Tap Actions** (single tap, double tap, hold, snooze) and **Set Entity Value** (`active_state_entity`). Settings are checkboxes. Every section collapses; a ✎ marks sections whose settings differ from the defaults (*Expand all / Collapse all* at the top). The Banners and Popups pages list every alert with its **Show as a banner or popup** switch.

#### 📚 Alert Presets *(new in 1.3.9.9.7 as "presets")*

The **Alert Presets** panel (under the Add buttons) — the Alert Themes that have a domain or device class associated with them; using one immediately builds an alert for those entities, which you can still edit. It gives one-click access to **twelve built-in presets** plus any theme you gave **Associated domains** in Themes — *All Notifications* first, the rest alphabetical — each showing how many of your entities it can match (✓ *Added* when you already use it). Each preset uses HA `device_class` filters so it auto-matches every pertinent entity on your instance — no per-entity picking required.

**Basic bundles** (one feature per preset):

| Preset | What it does | Themes used |
|----------|-------------|-------------|
| 🔋 **Battery Monitor** | Alerts on every battery entity below 20% | `battery3d` |
| 🚪 **Doors & Windows** | Alerts on any door or window sensor left open | `caution` |
| 🔥 **Fire & CO Safety** | Smoke and CO detectors, critical priority | `fire`, `toxic` |
| 💧 **Water Leak** | Moisture / leak sensors, critical priority | `flood` |
| 👁 **Motion** | All motion sensors triggering | `motion` |
| 🔄 **Software Updates** | HA and integration updates available | `update` |

**Advanced bundles** (multi-feature showcase):

| Preset | What it does | Extra card features |
|----------|-------------|---------------------|
| 🎥 **Security Camera** | Motion → full-screen camera live overlay | `overlay_mode` + `camera_entity` + `camera_live` |
| 🔔 **Doorbell** | Persistent alert with camera, sound, TTS, push | Full notification stack in one preset |
| 🏠 **People Presence** | `on_change` on any `person.*` with auto-dismiss | `on_change` + `auto_dismiss_after` |
| 🌡 **Climate Comfort** | Alert when temperature exits 18–26°C range | Two numeric-operator alerts + `frost` theme |
| 📡 **Devices Offline** | Battery sensors going `unavailable` / `unknown` | Array-state match syntax |

Pick one → the preset's alerts are **appended** to your current list (you can edit / delete each one individually afterwards). Alert messages are intentionally minimal (`{name}` or `{name} — {state}%`) so the theme's icon and colour palette convey the alert type — no translation needed.

Advanced bundles that require card-level defaults (like `overlay_mode: true` for camera/doorbell) apply those defaults **only if you haven't already set them**, so your existing dashboard config is never overwritten.

Duplicates are allowed on purpose — if you want two Battery Monitor alerts with different thresholds, just pick the preset twice and tweak.

> ✨ **First-time hint:** the very first time you open the editor after upgrading, the presets panel pulses with a soft blue glow and a ✨ sparkle badge to draw your attention. Focus the dropdown once and the hint disappears permanently.

#### Alert editor sections

| Section | What's in it |
|---------|--------------|
| **Options** | Persistent / Sticky, Show in overlay, snooze duration, trigger on any change (rule-set alerts) |
| **Appearance** | Theme (built-in or *My themes*), the entity-name line under the message, custom card. Icon, colors, text, severity label and effects come from the theme — *Edit theme* / *Duplicate & customize theme* |
| **Condition** | Single-entity alerts: *When this entity…* (operator + value, or *changes*), then *…and also* inline rules |
| **Message** | Message (placeholders, Jinja2), history message |
| **Secondary value** | Secondary entity / attribute / text and its position |
| **Timing** | Trigger delay, auto-dismiss |
| **Alert Grouping** | Group many matches into one summary slide, with its own tap / hold |
| **Tap Actions** | Single tap, double tap, hold (500 ms), snooze |
| **Sound / Audio**, **TTS**, **Push**, **Camera** | Per-alert notifications and camera |
| **Visibility**, **Set Entity Value** | `visible_to`, `active_state_entity` |

Reorder alerts by dragging the handle or with ▲ / ▼; each row also has Show in overlay, on / off, duplicate and delete.

Every editor page has a **💾 Save** button in its header: it saves the card and keeps the editor open (HA's own Save closes it). It uses the edit dialog's internal save, so on a Home Assistant version where that isn't available the button is hidden.

The main screen lists every page as a full-width tile: Alerts, Rule Sets, Themes, Global Defaults, History, Overlay, All Clear. All on/off settings are checkboxes.

### ⚙️ Global Defaults

Card-wide settings, rarely changed, in collapsible groups (closed by default; ✎ marks a changed group). Themes can override the Look settings per theme, and an alert its own.

| Group | Fields |
|-------|--------|
| **🖼️ Look** | Adapt to HA theme, vertical layout, centered text, large buttons, fixed card height (and *Fill the card height*), font scale, card border, severity border, custom background |
| **🔄 Cycling & Animation** | Cycle interval, transition animation (preview plays on change), disable animations |
| **🎛️ Card controls** | Show the snooze bar, 💤 snooze button, 📋 history button, counter and dismiss bar |
| **💤 Snooze** | Fixed duration or menu (30 min – 1 month); swipe to snooze |
| **🗣️ Voice & Push** | Master switches for all TTS announcements and all push notifications |

### 📋 History

| Field | Description |
|-------|-------------|
| **Stored in this browser** | Keep up to N alerts (max 5000) or N days (max 5) |
| **Shown on the card (📋)** | Everything stored, the latest N (max 500), or a time window (1 hour – 5 days) |
| **View stored history** | List what this browser has recorded |

### 🎨 Themes

Built-in themes are templates; custom themes hold your look settings — see *Themes* above. A custom theme's *Default* values come from Global Defaults → Look.

### 🔔 Banners and 🪟 Popups pages

| Field | Description |
|-------|-------------|
| **Enable overlay** | Toggle the global floating banner notification |
| **Position** | A top or bottom corner, the top or bottom edge, or the centre: where the banner appears on screen |
| **Banner width** | At most this wide (px, or with a unit); default 520px |
| **Duration** | Seconds before auto-dismiss (0 = manual close only) |
| **Scale** | `1` / `1.5` / `2` / `3` — enlarge the banner for wall displays |

The tab shows an **ON** badge when overlay mode is active.

### ✅ All Clear tab

| Field | Description |
|-------|-------------|
| **Show when no alerts** | Toggle to keep the card visible when everything is OK |
| **Display mode** | `Message` · `Clock` · `Weather` · `Weather + Clock` |
| **Clock style** | Style variant for clock-only mode (`aurora`, `gold`, `matrix`) |
| **Weather badge style** | Layout variant for weather modes (`stage`, `split`, `cinematic`, `wallpanel`) |
| **Show date** | Toggle date display in clock / weather+clock mode |
| **Date position** | `Above` or `Below` the time digits |
| **Weather entity** | `weather.*` entity (shown when mode is Weather or Weather + Clock) |
| **Message when clear** | Text to show in message mode |
| **Theme for all-clear** | Visual theme for the all-clear card (OK themes only) |
| **Badge label** | Custom badge text on the all-clear card |
| **Tap / Hold / Double-tap action** | Actions for the all-clear card |

---

## YAML Configuration

Every YAML option — card-level, per alert, actions, custom themes, rule sets, notification rule sets, TTS / push / music options — with snippets and real-world examples is in **[YAML.md](easy-alert-card-yaml.md)**. You never need it: the visual editor writes all of it.

---

## Languages

The card automatically detects the language from your Home Assistant settings.

| Language | Code | Fallback |
|----------|------|---------|
| Italian | `it` | — |
| English | `en` | ✅ default |
| French | `fr` | — |
| German | `de` | — |
| Dutch | `nl` | — |
| Vietnamese | `vi` | — |
| Russian | `ru` | — |
| Danish | `da` | — |
| Czech | `cs` | — |
| Portuguese | `pt` | — |
| Spanish | `es` | — |
| Turkish | `tr` | — |

TTS fallback messages (auto-generated when no `tts_message` is set) are available in all 12 languages and adapt automatically to the alert's theme category (critical / warning / info / ok / timer).

---

## Troubleshooting

**Card not appearing after installation**
- Add `easy-alert-card.js` as a JavaScript module in Settings → Dashboards → Resources
- Hard-reload the browser (Ctrl+Shift+R / Cmd+Shift+R)

**Features not working after update (secondary text, templates, new options)**
- HA and browsers cache custom card files aggressively. After updating, always do a **hard-reload** (`Ctrl+Shift+R` / `Cmd+Shift+R`) or go to **Settings → System → Restart → Clear cache and restart**. You can verify the running version by searching for `CARD_VERSION` in the JS file via browser DevTools.

**Entity picker not showing in editor**
- Known HA lazy-loading issue. The card handles it automatically. If it still doesn't appear, close and reopen the editor.

**Card disappears when alerts resolve**
- Set `show_when_clear: true` to keep the card visible.

**Trigger state not matching**
- State values are case-sensitive exact strings. Use the live **Current state** hint in the editor or check Developer Tools → States.

**Timer not updating**
- Ensure the timer entity state is `active`. The card reads `finishes_at` from the timer attributes. If `finishes_at` is missing, the countdown shows `--:--`.

**entity_filter matching too many entities**
- Use a more specific filter text, or click individual entities in the editor preview list to exclude them.

**Weather widget shows placeholder but entity is configured**
- Make sure `clear_display_mode` is set to `weather` or `weather_clock` AND `clear_weather_entity` points to a valid `weather.*` entity.

**TTS not playing**
- Check that `tts_enabled` is not `false`. For standard TTS, ensure `tts_entity` is a valid `media_player.*`. For Alexa, set `tts_notify_service` to the correct `alexa_media_*` service name (visible in Developer Tools → Services). The TTS engine is auto-detected from the first `tts.*` state — if none is found, set `tts_engine` explicitly.
- TTS and push notifications are fired directly from the browser tab and only work while the dashboard is open. The card does **not** create any server-side automations. For 24/7 delivery (when the browser is closed), create a native HA automation that calls the same `notify.*` or `tts.speak` service.

**Push notifications not arriving**
- Verify `push_notify_enabled` is not `false`. Check that `push_notify_service` matches the service name exactly (e.g. `mobile_app_my_phone` — without the `notify.` prefix). The card sends push via the HA frontend API while the dashboard is open. For 24/7 delivery, create a native HA automation that calls the same `notify.*` service.

**Camera image not appearing in overlay**
- Verify the `camera_entity` entity exists and has an `entity_picture` attribute in Developer Tools → States. The image is loaded directly from the HA proxied URL — no extra authentication needed on the local network.

---

## License

MIT — see [LICENSE](../LICENSE). Easy Alert Card is based on [AlertTicker Card](https://github.com/djdevil/AlertTicker-Card) by djdevil; its copyright notice is kept in LICENSE. Report Easy Alert Card problems at [Ltek/easy-alert-card issues](https://github.com/Ltek/easy-alert-card/issues), not to AlertTicker Card.

---

## Translators

The translations come from AlertTicker Card and its contributors:

A special thank you to **[@edwardtich1](https://github.com/edwardtich1)** for contributing the full **Russian (RU) language** translation — covering all card labels, editor UI, theme defaults, and operator names. ([#53](https://github.com/djdevil/AlertTicker-Card/issues/53))

A special thank you to **[@vdt2210](https://github.com/vdt2210)** for contributing the **Vietnamese (VI) language** translation. ([#12](https://github.com/djdevil/AlertTicker-Card/pull/12))

A special thank you to **[@kgn3400](https://github.com/kgn3400)** for contributing the full **Danish (DA) language** translation — covering all card labels, editor UI, theme defaults, operator names, and overlay strings. ([#57](https://github.com/djdevil/AlertTicker-Card/pull/57))

A special thank you to **[@feixm1](https://github.com/feixm1)** for contributing the full **Czech (CS) language** translation — covering all card labels, editor UI, theme defaults, operator names, and overlay strings. ([#74](https://github.com/djdevil/AlertTicker-Card/pull/74))

A special thank you to **[@Bsector](https://github.com/Bsector)** for contributing the **Portuguese / pt-BR language** translation — providing the core card runtime strings that formed the basis of the full pt-BR support now included in the card. ([#90](https://github.com/djdevil/AlertTicker-Card/issues/90))

A special thank you to **[@yunusuztr](https://github.com/yunusuztr)** for contributing the full **Turkish (TR) language** translation — covering all card labels, editor UI, theme defaults, TTS prefixes, operator names, and overlay strings. ([#134](https://github.com/djdevil/AlertTicker-Card/issues/134))
