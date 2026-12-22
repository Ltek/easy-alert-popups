<h1 align="center">Easy Alerts & Popups (Ltek)</h1>

<p align="center">
  <img src="custom_components/easy_alerts/brand/icon.png" alt="Easy Alerts & Popups" width="128">
</p>

<p align="center">
  <strong>Popups, banners and alerts on every Home Assistant screen, set up in one place</strong><br>
  Wall tablets, phones and PCs, for any login, admin or not. A popup can be any cards, live cameras or a whole
  dashboard view; a banner one of 79 animated designs. Alerts are checked by Home Assistant itself and shown to the
  targets you choose, with or without a card on the dashboard. NO YAML required.
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=Ltek&repository=easy-alert-popups&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open your Home Assistant instance and open this repository in HACS."></a>
</p>

Moving from [AlertTicker Card](https://github.com/djdevil/AlertTicker-Card)? See
[Moving from AlertTicker Card](#-moving-from-alertticker-card).

---

### ✨ Highlights

- 🪟 **Popups on every screen** — any cards, live cameras, or a dashboard view you design in the normal editor; for any login, admin or not
- 🎨 **Styles** — one look per alert, in the card and as a banner: 79 modern animated designs (security, power and devices, appliances, levels) and 64 classic looks, or your own copies, with where the banner sits, how long it stays and what tapping it opens
- 🚨 **Until acknowledged** — emergency banners that stay on every screen until someone acknowledges them, critical first, with a glow and pulse
- 🔔 **Alerts** — what to watch, what it says, and how it shows (a banner, a popup or only in a card), in one list, with optional collections
- 🎯 **Targets** — who sees which alerts (everyone, some logins, some devices, or a card with a card ID) and where they speak and push; banners show on any view, no card needed
- 🧠 **Checked by Home Assistant** — every alert is matched once, on the server, the same on every screen; announcements and phone pushes are sent once
- 📲 **Phones too** — a lock-screen notification with a camera snapshot next to the popup, from the same action
- 😴 **Kiosk Satellite** — stops the screensaver and turns the screen on before a popup
- 🔔 **Notifications** — every notification sent (phones, the bell, speech, popups, banners), kept 30 days, and every one
  your automations and scripts can send: when each last sent, which never do, and what came from somewhere else
- 📋 **Activity** — what's waiting, snoozed and shown on each screen now
- 🖼️ **Easy Alert Card included** — shows its screen's alerts inside a view; registered and kept up to date by the integration
- 📥 **Import from dashboards** — turns your existing Easy Alert Cards into alerts and targets, with a dry run, backups and undo

---

## 📚 Table of Contents

- [Moving from AlertTicker Card](#-moving-from-alertticker-card)
- [Screenshots](#-screenshots)
- [Terms](#-terms) — the words used on every page
- [Features at a Glance](#features-at-a-glance)
- [The Easy Alerts & Popups page](#-the-easy-alerts--popups-page)
- [Popups](#-popups) — show, fields, close, the Easy Ring Styler doorbell, popups defined once
- [Styles](#-styles) — looks, designs, banners until acknowledged
- [Alerts](#-alerts) — Show as, collections, checked by Home Assistant
- [Targets](#-targets) — who sees which alerts, cards, import
- [Devices](#-devices)
- [Camera shapes](#-camera-shapes)
- [Easy Alert Card](#-easy-alert-card)
- [Actions & Events](#-actions--events) — for your automations
- [How it works](#how-it-works)
- [Installation](#installation) — HACS + manual
- [Documentation](#documentation)
- [Troubleshooting](#troubleshooting)
- [Development](#development)
- [License](#license)

---

## 🚚 Moving from AlertTicker Card

Easy Alert Card reads every AlertTicker Card option, so an AlertTicker card's setup carries over as it is.

1. **Install** Easy Alerts & Popups from HACS (see [Installation](#installation)). AlertTicker Card can stay
   installed: the two use different card types, storage and events.
2. **Bring a card over:** change `type: custom:alertticker-card` to `type: custom:easy-alert-card`, or paste the old
   card's YAML into **📥 Import from AlertTicker Card** in Easy Alert Card's editor.
3. **Move it to the server:** Targets → **Import from dashboards** puts the card's alerts on the Alerts tab, makes a
   target for them, and leaves the card showing it.

Step by step: [docs/easy-alert-card.md](docs/easy-alert-card.md#-moving-from-alertticker-card).

---

## 📸 Screenshots

Rendered from a demo house with made-up names (see [Development](#development)).

<!-- SCREENSHOTS:START -->
<table>
  <tr>
    <td align="center" valign="top" width="50%">
      <a href="screenshots/00-popups.png"><img src="screenshots/00-popups.png" width="100%" alt="Popups"></a><br><sub>Popups</sub>
    </td>
    <td align="center" valign="top" width="50%">
      <a href="screenshots/01-styles.png"><img src="screenshots/01-styles.png" width="100%" alt="Styles"></a><br><sub>Styles</sub>
    </td>
  </tr>
  <tr>
    <td align="center" valign="top" width="50%">
      <a href="screenshots/02-alerts.png"><img src="screenshots/02-alerts.png" width="100%" alt="Alerts"></a><br><sub>Alerts</sub>
    </td>
    <td align="center" valign="top" width="50%">
      <a href="screenshots/03-target.png"><img src="screenshots/03-target.png" width="100%" alt="Target"></a><br><sub>Target</sub>
    </td>
  </tr>
  <tr>
    <td align="center" valign="top" width="50%">
      <a href="screenshots/04-dashboard-card.png"><img src="screenshots/04-dashboard-card.png" width="100%" alt="Dashboard card"></a><br><sub>Dashboard card</sub>
    </td>
    <td align="center" valign="top" width="50%">
      <a href="screenshots/05-doorbell-popup.png"><img src="screenshots/05-doorbell-popup.png" width="100%" alt="Doorbell popup"></a><br><sub>Doorbell popup</sub>
    </td>
  </tr>
  <tr>
    <td align="center" valign="top" width="50%">
      <a href="screenshots/06-alert-banner.png"><img src="screenshots/06-alert-banner.png" width="100%" alt="Alert banner"></a><br><sub>Alert banner</sub>
    </td>
    <td align="center" valign="top" width="50%">
      <a href="screenshots/07-until-acknowledged.png"><img src="screenshots/07-until-acknowledged.png" width="100%" alt="Until acknowledged"></a><br><sub>Until acknowledged</sub>
    </td>
  </tr>
  <tr>
    <td align="center" valign="top" width="50%">
      <a href="screenshots/08-toast.png"><img src="screenshots/08-toast.png" width="100%" alt="Toast"></a><br><sub>Toast</sub>
    </td>
    <td align="center" valign="top" width="50%">
      <a href="screenshots/09-devices.png"><img src="screenshots/09-devices.png" width="100%" alt="Devices"></a><br><sub>Devices</sub>
    </td>
  </tr>
  <tr>
    <td align="center" valign="top" width="50%">
      <a href="screenshots/10-activity.png"><img src="screenshots/10-activity.png" width="100%" alt="Activity"></a><br><sub>Activity</sub>
    </td>
    <td></td>
  </tr>
</table>
<!-- SCREENSHOTS:END -->

---

## 📖 Terms

| Term | Meaning |
|---|---|
| **Screen** | A browser, Companion app or Kiosk Satellite tablet with Home Assistant open. |
| **Device** | A screen the integration remembers, which you can name (`kitchen-tablet`) to send to it alone. |
| **Popup** | A window over the page with any cards, live cameras or a dashboard view. |
| **Banner** | A strip with words, an icon and a design, at the top, bottom or a corner of the screen. |
| **Style** | An alert's look, in the card and as a banner (a modern animated design or a classic look, with your colours), and how its banner behaves (place, size, timing, until acknowledged). It sets no priority. |
| **Design** | One of the 79 modern animated looks, or the plain Info look. |
| **Acknowledge** | A banner that stays on every screen until someone presses Acknowledge. |
| **Alert** | A condition to watch (an entity's state, a rule set, a notification), what to say when it's on, its style and its Show as. |
| **Collection** | An optional bundle of alerts (safety, doors), so a target can take them all at once, including ones added later. Not an HA group or label. |
| **Show as** | Per alert: not shown (only in cards), a banner, or one of your popups. |
| **Target** | Who sees which alerts (everyone, logins, devices or card IDs), its speakers and phones, and how its cards look. |
| **Card ID** | A name a card can show instead of its screen's targets (`target: wall-left`). |
| **Rule set** | A reusable filter for alerts: which entities, or which Home Assistant notifications. |
| **Easy Alert Card** | The dashboard card that shows alerts inside a view. |

---

## Features at a Glance

| Feature | Details |
|---------|---------|
| **Popups** | Any cards, live cameras or a dashboard view (or one section of it); sized to fit, cameras keep their shape |
| **Who gets it** | Every open screen, targets, chosen logins or named devices; the action says how many screens it reached, and why none |
| **Popups defined once** | Saved on the page by name; an automation sends `popup: doorbell`, anything else in the action overrides |
| **Styles** | One look per alert (card and banner): 79 modern designs, 64 classic looks, or your own copies with colours, icon, badge on or off, place, size, timing and tap |
| **Animated designs** | Animate for the first 2 seconds, always or never; flow direction; level designs coloured by a value |
| **Positions** | Seven places, a margin from the edge, toasts that leave the page usable (`modal: false`) |
| **Priority** | Critical, warning, info, low: a higher one isn't replaced by a lower one; a critical banner shows over an open popup |
| **Until acknowledged** | Stays on every screen, several in turn (critical first), glow and pulse cue, an event saying who acknowledged |
| **Snooze and close everywhere** | A popup's 💤 mutes it on every screen; closed on one screen = closed on all |
| **Phones** | A lock-screen notification with a camera snapshot; tapping it opens the view |
| **Kiosk Satellite** | Stops the screensaver and turns the screen on first |
| **Alerts** | One list, each with optional collections, a style and a Show as (banner, popup or only in cards) |
| **Targets** | Who sees which alerts (collections or single ones), and their speakers and phones; a screen gets every target it matches, each alert once |
| **No card needed** | Banners and popups show on any view; a card shows alerts inside a view, and its view's banners give way to it |
| **Checked by Home Assistant** | Rules, notification rule sets, templates and "on change" alerts matched on the server |
| **Announcements and pushes** | Sent once by Home Assistant to the alert's targets' speakers and phones, however many screens are open |
| **Kept by Home Assistant** | History, persistent alerts and trigger snapshots, the same on every screen and in your backups |
| **Rule Sets** | A library every alert shares |
| **Import from dashboards** | Existing cards become alerts and targets: dry run, backups, undo |
| **Devices** | Name each device once, from any computer; per-device banner settings |
| **Camera shapes** | Learned once and shared with every device |
| **Notifications** | Every notification sent, of every kind, joined to the automation or script call that sent it |
| **Activity** | What's waiting to be acknowledged, what's snoozed, and the banners each screen showed |

---

## 🧭 The Easy Alerts & Popups page

Everything is set up on one admin page: **Easy Alerts & Popups** in the sidebar, or Settings → Devices & services →
Easy Alerts & Popups → **Configure** (⚙). Admins only.

| Tab | What's on it |
|---|---|
| **Status** | What in your setup can't work (an alert's popup, style, rule set or entity that isn't there; a target's or popup's phone or speaker that's gone; an automation sending a popup or style that doesn't exist) and what doesn't reach anything yet (an alert in no target, a popup nothing opens, a target with no alerts or nobody), each with a button to open it. The tab is outlined, with a count, while there's anything. **Export** (or **Copy**, to paste into a message) gives the findings with your setup, the automations' Easy Alerts calls and what the alerts watch, as one file to review or ask for advice on |
| **Popups** | Your saved popups, each with **▶ Here** (this screen only), **Send** (to its own targets) and **Edit**. The editor picks a dashboard view from a searchable list or takes cards as YAML; picks targets, logins, devices and phones; and shows a live preview and the automation code to copy |
| **Styles** | Your styles above the presets (classic looks and animated designs, one family at a time), with a banner and a card preview, **Show Preview** and **Test Send** |
| **Alerts** | Every alert, edited with Easy Alert Card's own editor: condition, message, collections, style and Show as |
| **Targets** | Who sees which alerts, and how their cards look, with a card preview; **Import from dashboards** |
| **Rule Sets** | The library every alert shares, and which alerts use each |
| **Devices** | Every device that has connected: what it calls itself, its login, its card version, whether it's open now. Name it, **Test** it, set its banner timing, or **Forget** it |
| **Notifications** | **Sent**: every notification sent (phones, the bell, speech, popups, banners, alerts started, test sends), who it went to and which automation or script sent it, filtered by kind, time, recipient or source, kept across restarts (30 days, up to 5,000; Settings). **Sources**: every notification each automation and script can send, YAML and blueprint ones too, nested at any depth, with when it last sent and how often; **Test send** and **Open** in Home Assistant's editor. Tap a recipient to see everything for it |
| **Activity** | What's snoozed (with **Unsnooze**), what's waiting to be acknowledged, and the banners each screen showed |
| **Settings** | The page in the sidebar or not, the defaults for every popup, banners until acknowledged, and which copy of Easy Alert Card is in use |

---

## 🪟 Popups

### Show a popup

Design the popup on a dashboard: make one for popups (Settings → Dashboards → Add dashboard, for example **EAC
popups** at `eac-popups`; it can be hidden from the sidebar), add a view with a path (`doorbell`), and put the
cards on it. Then, in an automation:

```yaml
- action: easy_alerts.show
  data:
    title: "{{ now().strftime('%I:%M %p') }}"
    view: eac-popups/doorbell
```

Each screen reads the view when the popup comes, so an edit shows the next time. Or give the cards in the action:

```yaml
- action: easy_alerts.show
  data:
    title: Front door
    card:
      type: picture-entity
      entity: camera.front_door
      camera_view: live
      aspect_ratio: "1:1"
```

A banner instead of a popup: give only a `message` (and a `theme`, e.g. `warning`), or a `banner` from the library
(see [Banners](#-banners)).

### Fields

| Field | Default | |
|---|---|---|
| `view` | | A dashboard view: `dashboard/view` (`lovelace` = the default dashboard; the view's path or its number) |
| `section` | the whole view | With a sections view: only the section with this heading (`Doorbell`), so one hidden view can hold every popup |
| `card` | | Any card config, instead of a view |
| `popup` | | A popup saved on the page, by name |
| `style` | | A style (yours by name, or a preset by its id): its look and banner settings. `banner:` is the older name |
| `targets` | | Targets made on the Targets tab: their logins and devices, added to `users` and `devices` |
| `message` | | A banner's text (with no view or card) |
| `title` | the view's title | The popup's title bar, or the banner's second line |
| `theme`, `icon`, `badge` | | The banner's look (a classic look or a design's id; a classic look with a matching design uses it). `icon` can also be a picture's address (a source's logo) |
| `design`, `animate`, `flow`, `value` | | An animated design, how long it moves (`always`, `off`), which way its colour flows (`right_to_left`), and a level design's value |
| `timebar`, `timebar_glow` | `grow`, on | The time-left bar: `grow` (left to right), `shrink` (right to left) or `off`; `timebar_glow: false` turns its glow and pulse off |
| `image` | | A banner's picture under the message: an address (`/local/…`, `https://…`) or an entity whose picture to show (a camera, a media player's poster) |
| `tap` | | Tapping the banner, or a popup's title bar, opens this page: a dashboard path (`/lovelace/media`) or a web address |
| `duration` | popup 30, banner 8 | Seconds before it closes on its own; `0` = until closed |
| `position` | banner `top`, popup `center` | `top-left`, `top`, `top-right`, `center`, `bottom-left`, `bottom`, `bottom-right` |
| `margin` | banner 0, popup 16 | Space from the screen edge in px, in a corner or against an edge |
| `modal` | `true` | Popups: `false` = no dark backdrop, and the page underneath stays usable (a toast) |
| `width`, `height` | 100, the cards' height | Popup size: a number is a share of the screen, or e.g. `600px`. A banner's `width` is in px (`410`); default 520 |
| `scale` | 1 | A banner's size |
| `dismissible` | `true` | `false`: no ✕, tap outside or Escape; it closes after its duration |
| `priority` | `info` | `critical`, `warning`, `info`, `low`. A newer popup replaces the open one unless the open one is higher; a lower one waits and shows when that one closes (if it hasn't expired). Also a banner's badge |
| `acknowledge` | `false` | A banner that stays until acknowledged (below) |
| `id` | | A name for this popup (`doorbell`): what its Snooze button mutes, and what `close` can close on its own |
| `snooze` | `30` | Minutes the popup's 💤 button mutes it for, on every screen; `0` = no button |
| `close_all` | `false` | When someone closes it on one screen, it closes on every screen |
| `phones` | | Also send a lock-screen notification to these phones (`mobile_app_s23`), with a camera snapshot; tapping it opens the view |
| `phone_image` | first camera | The camera for the phones' picture |
| `wake` | popup on, banner off | Kiosk Satellite: stop the screensaver and turn the screen on first |
| `users` | everyone | Only these Home Assistant logins (name or id) |
| `devices` | everyone | Only these devices (see [Devices](#-devices)) |

With no `users` and no `devices`, every open screen shows it. With either, a screen shows it when its login **or**
its device is named. The action returns how many screens it reached (`response_variable`), the popup's `id`, the
`phones` it notified, and, when it reached no screen, the `reason` (for example "Kitchen: no screen open now (last
on kitchen-tablet 14:02)").

A phone can't show a popup over its lock screen (Android and iOS don't allow it), which is what `phones:` is for:
the doorbell automation can reach the tablet, the PC and your phone with one action.

The popup fits the screen: it's as tall as its cards, and narrower when they'd be taller than the screen, so
cameras show whole with room around them to tap outside. Give each camera picture its `aspect_ratio` and it opens
at exactly the picture's size from the first time.

A toast in the corner, for example when a film is added (Mediarr), with its poster:

```yaml
- action: easy_alerts.show
  data:
    message: "{{ trigger.event.data.title }} was added"
    title: Plex
    icon: /local/logos/plex.png
    image: "{{ trigger.event.data.poster }}"
    position: top-right
    width: 410
    duration: 10
    tap: /lovelace/media
```

The same as a popup that holds any card: give `card:` (or `view:`) with `position: top-right`, `width: 410px` and
`modal: false`, and the page underneath stays usable.

A critical banner (`priority: critical`) shows at once, even over an open popup. Other banners wait until the popup
closes. Between ordinary banners, a newer one replaces the one showing, unless that one has a higher priority: then
the newer one waits and shows after it (if its time hasn't run out).

### Close it

✕, a tap outside, Escape, or after `duration`. A newer popup replaces the open one. From an automation:

```yaml
- action: easy_alerts.close
  data:
    users: [Kitchen]   # optional, like devices
```

A button in the popup can close it with `tap_action: { action: fire-dom-event, easy_alert: close }`. Give `id` to
close only that popup.

When a popup is closed, Home Assistant gets the event `easy_alerts_closed` (see [Actions & Events](#-actions--events)).
For example, to stop the doorbell popup for 5 minutes once someone has looked:

```yaml
triggers:
  - trigger: event
    event_type: easy_alerts_closed
    event_data: {popup_id: doorbell}
```

### Doorbell popup from Easy Ring Styler

With [Easy Ring Styler Card](https://github.com/Ltek/easy-ring-styler-card) installed (v2026.12.16.49 or later),
**Popups → New popup** offers **Doorbell (Easy Ring Styler)**: no YAML.

1. It finds every Easy Ring Styler card on your dashboards (inside stacks, grids, conditional cards and sections),
   listed by the card's name or its live camera's, with the dashboard and view. Dashboards in YAML or made by a
   strategy can't be read here and are skipped.
2. Pick one. The popup **doorbell** (or `doorbell-2`…) is a copy of that card set to start live, with sound and
   tappable (`dashboard_behavior: interactive`, `dashboard_start: live`, `dashboard_live_muted: false`, without
   `doorbell_open_viewer`), titled "Someone is at the front door", closing after 60 s, for every screen.
3. **Also make the alert** (on by default) adds the alert **Doorbell**, which opens the popup when the card's
   `doorbell_entity` rings: an `event.*` entity's new event with `event_type` `ring` (or `press`, `single_press`,
   `ding` on a doorbell), or a `binary_sensor.*` going from off to on. It's added to every target that shows
   banners. A card without a `doorbell_entity` gets no alert: send the popup from an automation (`popup: doorbell`).
4. The popup opens in its editor to check; **▶** shows it on this screen.

On a screen, the popup's card takes over the camera's live stream from the dashboard's card and hands it back when
the popup closes, and the card's own viewer waits while the popup is open.

### Popups defined once

On the page → **Popups** → **New popup**: give it a name (`doorbell`), what it shows (a dashboard view or cards) and
how it behaves (title, priority, duration, snooze, close everywhere, who gets it, phones). Then an automation needs
only:

```yaml
- action: easy_alerts.show
  data:
    popup: doorbell
```

Anything else in the action overrides the saved setting for that send (for example `devices: [kitchen-tablet]`).
Change the popup on the page and every automation using it follows. **▶ Test here** shows it on the screen you're
using. The name is also the popup's `id`, so its Snooze button and `close` with `id: doorbell` work without more
setup.

---

## 🎨 Styles

A **style** is an alert's whole look and how its banner behaves:

- **Look:** one of the 79 **modern** animated designs or one of the 64 **classic** looks. A classic look keeps its
  classic banner unless the style picks a design for it. A design shown in a card is a simple version: its icon and
  colour.
- **Your changes:** icon, colours, badge (or none), picture, size.
- **Its banner:** position, margin, width, priority, how long it stays, until acknowledged, can be closed, what tapping
  it opens.

A style is only a look: it sets no priority (that's the alert's, Information when it has none). The page's **Styles**
tab shows **My styles** above the **Preset styles** (locked): **Modern** or **Classic**, then one family at a time
(Info, Security, Power and devices, Appliances, Levels; Critical, Warning, Information…). An alert can use a preset as it is; **Copy to my styles** makes a
copy to change. The editor previews it as a banner and in the card. Each alert picks one style (Alerts tab), so it
looks the same in the card and as a banner. Automations use it by name, or a preset by its id:

```yaml
- action: easy_alerts.show
  data:
    style: washer-done
    message: The washer is done
```

Anything else in the action overrides the style's settings. `banner:` (the old name), `theme:` and `design:` still
work. When an alert uses a style, whatever the alert sets itself wins: its words, its icon and its priority.

### Designs

79 animated designs, in families (security, power and devices, appliances, levels), plus the plain **Info** look.
Each has its own MDI icon, colour and movement: the icon, a glow and a soft halo around it, and effects across the
banner (water, frost, light sweeps, flowing colour…).

- **Animate**: the first 2 seconds (default), always, or not at all. Devices set to reduce motion never move.
- **Flow**: which way a flowing colour goes (left to right by default).
- **Level designs** (temperature, humidity, air quality, CO₂, tanks…) colour themselves by the value: an alert's
  entity, or `value:` in the action.

From an automation: `style: doorbell`, `animate: always`, `flow: right_to_left`, `value: 26`.

The designs are our own, made to look like [Anashost's HA-Animated-cards](https://github.com/Anashost/HA-Animated-cards).

### Banners that stay until acknowledged

For emergencies and anything that mustn't be missed, add `acknowledge: true` (or tick **Stays until acknowledged**
on a style):

```yaml
- action: easy_alerts.show
  data:
    message: Water leak under the sink
    priority: critical
    style: water-leak
    acknowledge: true
    id: kitchen-leak
```

- It shows an **Acknowledge** button instead of ✕ and never closes on its own. Acknowledged on one screen, it's gone
  from every screen, and Home Assistant gets `easy_alerts_closed` with `how: acknowledged`, who and which device
  (so an automation can repeat or escalate when nobody does).
- Several wait in turn, **critical first**, then the newest: each shows for 3 seconds ("1 of 3", with ‹ › to step
  through). There's no "acknowledge all", on purpose.
- While a critical one waits, the banner **glows and pulses** red, whichever one is showing.
- They survive a reload: a screen that reloads, wakes or opens later shows them again.
- Other banners wait until they're all acknowledged (a critical one shows on top for its time).
- `easy_alerts.close` with the `id` takes one off every screen (for example when the leak sensor is dry again).
- Settings tab → **Banners until acknowledged**: how long each shows and the critical cue (glow and pulse, glow,
  pulse or off); the Devices tab sets them per device. The Activity tab lists what's waiting.

---

## 🔔 Alerts

The page's **Alerts** tab holds every alert, edited with Easy Alert Card's own editor. Each alert has:

- **What to watch:** an entity, an entity rule set (many entities by area, label, class…) or a notification rule set.
- **What it says:** its message, name, icon and priority (Information when it has none).
- **Collections:** optional, comma separated (`safety, doors`), so a target can take them all at once.
- **Show as:** a banner, one of your popups, or not shown (it then only appears in cards).
- **Style:** its look in the card and as a banner, and how its banner behaves. A popup alert's style is its look in a
  card; the popup shows its view.
- **Spoken and push text:** what its targets' speakers say and what their phones get (title, message, extra data).
  Whether it speaks or pushes, and where, is its targets' (speakers and phones, Targets tab).
- **Summary slide:** for an alert that matches many entities, one summary ("5 batteries low") instead of one slide or
  banner each, once at least a minimum are on.

Who sees an alert is only its targets: alerts have no User Visibility of their own.

Alerts that no target has yet are listed at the top: no screen shows them until one does. The open alert is
previewed on the right, as a banner and in a card; ▶ on a row shows it as a banner on your screen.

### Checked by Home Assistant

Alerts are matched by the integration itself, whenever a state changes (and once a minute, for time and age rules),
and every screen gets the result. Screens don't scan every entity for them, and the results are the same on every
screen. That includes:

- **Notification rule sets:** Home Assistant follows every notify call and persistent notification itself (by
  sender, destination and text), so a wall tablet's non-admin login sees phone notifications too (in the browser
  only admins can).
- **Templates** (`{{ }}`), rendered by Home Assistant's own template engine.
- **"On change" alerts**, active from a change until `auto_dismiss_after`.
- **Announcements and phone pushes:** sent by Home Assistant when an alert starts, to the speakers and phones of every
  target it is in, each once, however many screens are open (or none); not while it's snoozed or dismissed. The
  integration's own pushes never count as notifications for another alert.
- **Sounds:** played by the screens that show the alert (as a banner, or in a card on the view).

### Kept by Home Assistant

The **history**, the **persistent** alerts (latched until dismissed) and what each alert's entity was when it started
(`{trigger_state}`) are kept by the integration: the same on every screen, after a reload or on a new device, and in
your backups. A card shows its own alerts' history; its Clear history clears them everywhere.

### Export and import

Alerts, Styles, Popups and Rule Sets each have **Export** and **Import** (the Alerts tab also exports just the alert
you have open). An export file holds those items. **Import** takes the file, or its text pasted in (from a message or a forum
post); it lists what's in it, and for a name already in use you
choose **Add as a copy**, **Replace mine** or **Skip**. Copies get new names, and alerts follow their rule set's,
style's and popup's new names. Targets can be exported but come back only with a backup.

**Settings → Back up & restore** downloads everything you set up (alerts, styles, popups, rule sets, targets and
settings) as one file, and restores it, replacing what's there (a backup of the current setup is downloaded first).

### Rule Sets

The page's **Rule Sets** tab is a library every alert shares, edited with the card's own editor; it shows which alerts
use each set.

---

## 🎯 Targets

A **target** says who sees which alerts. On the page's **Targets** tab, each target has:

- **Devices & Logins:** every screen, or some logins and devices (named on the Devices tab), and / or **card IDs**, each picked from a search box and shown as chips.
- **Alerts:** whole collections and / or single alerts.
- **Banners and popups:** whether its alerts also show over the page on those screens (each alert's Show as), on
  any view, from the moment the screen opens Home Assistant. Off: they only show in cards.
- **Speakers and phones:** every alert in the target speaks on its speakers and pushes to its phones when it starts
  (media players with a voice, notify services such as Alexa, Companion app phones). A target with none sends nothing
  extra. To push only some alerts to a phone, make a target with just those alerts and that phone, and no screens in Devices & Logins.
- **Its cards:** how a card showing it looks (cycling, all clear, history, layout), with a preview.

A screen gets the alerts of **every target it matches, added up**: each alert once, however many targets reach it
(and its push or announcement once). A card's settings come from the **most specific** target: card ID, then device,
then login, then everyone.

### On a dashboard

A card only shows alerts inside a view (where you put it), or keeps something on screen when nothing is wrong
(`show_when_clear`: a message, clock or weather). Banners don't need one.

```yaml
type: custom:easy-alert-card          # this screen's targets
```

```yaml
type: custom:easy-alert-card
target: wall-left                     # only the targets that list the card ID wall-left
```

On a view that has a card showing them, the card shows the alerts, so their banners don't show there too (critical
ones still do: the card may be out of sight). The card's editor has both settings:

- **Don't show these alerts' banners on this view**: on by default (`hide_banners: false` turns it off).
- **Don't show popups on this view**: off by default (`hide_popups: true`); it covers every popup, an automation's
  too, except critical ones.

A card with its own `alerts:` list keeps its own settings, as before. An old card's `profile: <name>` is read as a
card ID.

### From automations

`targets: [kitchen-tablet]` in `easy_alerts.show` / `close`, and on a saved popup (Popups → Who gets it): the
targets' logins and devices (a target that is everyone: every screen), added to any `users` / `devices`, and their
phones too.

### Moved from profiles

Profiles (2026.12.06 – 12.11) moved over by themselves: each profile's alerts went to the Alerts tab (an alert in
several profiles became one alert), and each profile became a target with its name, which is also its card ID, so
`profile:` cards keep working, listing those alerts. Its Shows on became the target's who, its includes their alerts,
and its banner, voice and push defaults moved onto its alerts. Custom themes and banner styles
became styles; an alert whose theme and banner style didn't match got a style made from the pair, so nothing looks
different. In 2026.12.11.30: a style's priority moved onto its alerts, each alert's User Visibility became a target
with those logins (admins / non-admins: the logins that were at the time), and each alert's speaker and phone moved to
its targets; the Activity tab lists where an alert now reaches a phone or speaker it didn't before. Until 2026.12.12.34
those alerts were put in a group (now called a collection) with the target's name; those are gone, and each target lists the alerts itself.

### Import your existing cards

Targets → **Import from dashboards** lists every Easy Alert Card that still has its own alerts, with the target each
would become (cards with the same settings share one). This is a dry run: nothing changes until you press **Import**.
Then every dashboard it changes is saved to `easy_alerts_backups/<time>/` in your configuration folder, the alerts
go to the Alerts tab, the target is made with them, and each card is left with just
`target: <name>` in the same place. **Put these dashboards back** under Earlier imports undoes it. Cards on YAML
dashboards are listed but have to be changed by hand.

---

## 📱 Devices

Name your devices once, from any computer: the page → **Devices** lists every device that has opened Home Assistant
(what it calls itself, its login, when it was last seen). Type a name (for example `kitchen-tablet`). Then
`devices: [kitchen-tablet]` reaches only that device, even when others use the same login, and a target can pick it. A kiosk tablet needs nothing on the tablet itself. (On a device you can also set the name in any Easy
Alert Card's editor → **Overlay** → **This device's name**.) No entities are made per device.

---

## 📷 Camera shapes

Each camera picture keeps its camera's shape, so a popup opens at its final size with no bars and no resizing. The
first device that shows a camera learns its shape and tells the integration, which shares it with every device.
Give a picture an `aspect_ratio` to choose its shape yourself (`fit_mode: cover` crops it, e.g. to give one camera
more height than another).

---

## 🖼️ Easy Alert Card

*Easy Alert Card* is included: the integration loads it on every page (it draws the popups and banners) and adds and
updates its Dashboard resource, so there is no separate download. As a dashboard card it shows its screen's alerts
inside a view, cycling through them, with themes, snooze and dismiss, history, and an all-clear message, clock or
weather when nothing is wrong. Full guide: [docs/easy-alert-card.md](docs/easy-alert-card.md); every option:
[docs/easy-alert-card-yaml.md](docs/easy-alert-card-yaml.md).

---

## ⚙️ Actions & Events

**Actions**

| Action | What it does |
|---|---|
| `easy_alerts.show` | Show a popup or banner (the fields in [Popups](#fields)); returns the screens it reached, the `id`, the `phones` notified and, when none, the `reason` |
| `easy_alerts.close` | Close popups and banners: all, or by `id`, `users` or `devices` |
| `easy_alerts.acknowledge` | Acknowledge an alert on every screen, as its banner's ✕ does (away until its entity changes): `alert` (its id or name), optionally `entity` |
| `easy_alerts.snooze` | Snooze an alert on every screen: `alert`, optionally `entity`, `minutes` (default 60) |
| `easy_alerts.list_active` | Returns every alert on now, for each entity, with what `easy_alerts_alert` says when it starts (not the snoozed or acknowledged ones) |

**Events** (for automation triggers)

| Event | Fired when |
|---|---|
| `easy_alerts_closed` | A popup or banner was closed: `popup_id`, `view`, `how` (`button`, `tap_outside`, `escape`, `timer`, `replaced`, `action`, `snooze`, `acknowledged`), the `user` and the `device` |
| `easy_alerts_alert` | An alert from the Alerts tab started, cleared, was acknowledged or snoozed, for one entity: `state` (`started`, `cleared`, `acknowledged`, `snoozed`), `alert` (its id), `name`, `entity`, `key`. A start also has its words as its banner shows them (`label`, `message`, `secondary`), `priority`, `style`, `look`, `color` (the style's colour, if it has one), `style_def` (the style's whole look), `accent` (its colour as its banner shows it), `icon`, `label_hidden`, `popup`, `camera` (the first camera in that popup), `targets` and `notification` (true for a notification). Once per start, checked by Home Assistant, whether or not a screen is open; not while it's snoozed or acknowledged |

To show alerts on Android TVs, see [Easy Alerts TV (Ltek)](https://github.com/Ltek/easy-alerts-tv), built on these: once installed, its settings are the **TVs** tab on this page.

The older names from Easy Alert Popups (`easy_alert_popups.show` / `.close`) still work.

---

## How it works

Every page subscribes to the integration over Home Assistant's own websocket connection. Any login may, so a
non-admin wall tablet gets popups too (Home Assistant's events only reach admins). The integration keeps the open
pages in memory and sends each popup only to the ones it's for. A small script (under 1 KB) on every page loads
Easy Alert Card's code where no dashboard has loaded it, so popups also show on pages such as Settings.

Without the integration, Easy Alert Card still listens for the `easy_alert_show` / `easy_alert_close` events
(admin logins only), so automations written for those keep working.

---

## Installation

### Install via HACS

[![Open your Home Assistant instance and open this repository in HACS.](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Ltek&repository=easy-alert-popups&category=integration)

1. Click the button above, **or** open **HACS → ⋮ → Custom repositories** and add
   `https://github.com/Ltek/easy-alert-popups` as type **Integration**
2. Find **Easy Alerts & Popups (Ltek)** and click **Download**
3. **Restart** Home Assistant
4. **Settings → Devices & services → Add integration → Easy Alerts & Popups**. There are no settings to fill in
5. Reload Home Assistant on each device (or restart the Companion app / Kiosk Satellite), then open **Easy Alerts &
   Popups** in the sidebar

Requires Home Assistant 2026.5 or newer.

### Manual

Copy `custom_components/easy_alerts` from this repository to `/config/custom_components/easy_alerts` and restart
Home Assistant.

---

## Documentation

| Document | What's in it |
|---|---|
| [docs/easy-alert-card.md](docs/easy-alert-card.md) | Easy Alert Card: alerts, rule sets, themes, moving from AlertTicker Card |
| [docs/easy-alert-card-yaml.md](docs/easy-alert-card-yaml.md) | Every Easy Alert Card option in YAML |
| [CHANGELOG.md](CHANGELOG.md) | Every build |
| [docs/easy-alert-card-changelog.md](docs/easy-alert-card-changelog.md) | Easy Alert Card builds up to v2026.12.06.76, from before it moved into the integration |

---

## Troubleshooting

**A popup or banner doesn't show on a screen**
- The action's response says how many screens it reached and, when none, why. The **Devices** tab shows which
  screens are open now; **Test** sends that device a banner.
- Reload Home Assistant on that device after installing or updating.

**An alert doesn't show**
- The Alerts tab lists alerts that no target has yet. On the Targets tab, check the target is for that screen (its
  login, its device or everyone) and that **Also show them as banners and popups** is on for banners.
- On a view with a card showing them, the card shows the alerts instead (only critical ones also show as banners);
  turn off **Don't show these alerts' banners on this view** in the card's editor to have both.

**One alert shows several banners (notification rule sets)**
- Notifications tab → **Sent** lists every notify call and bell notification, which automation sent it and what became
  of it (merged, a copy, new). One run of an automation that sends different words to each phone, or a phone push
  and a bell notification, is several notifications. Turn on **One alert per automation run** in the alert's
  notification rule set to show it once.
- Activity tab → **Banners shown on screens** lists each banner a screen showed and why (kept until Home Assistant
  restarts).
- **Download diagnostics** (Activity or Settings tab, or the integration's ⋮ menu) gives one file with your setup,
  what Home Assistant sees and both lists: attach it to an issue (it holds your logins' and devices' names).

**A banner won't go away**
- It stays until acknowledged: press **Acknowledge** on any screen, or close it with `easy_alerts.close` and its
  `id`. The Activity tab lists what's waiting.

**Easy Alert Card is old or loads twice after an update**
- If you still have Easy Alert Card installed on its own through HACS (retired 2026-12-05), remove it there and
  restart. Until then the newer copy is used, Settings → Repairs says so if the separate one is older, and the card
  never loads twice.
- Otherwise hard-reload the browser (Ctrl+Shift+R / Cmd+Shift+R).

Report problems at [Ltek/easy-alert-popups issues](https://github.com/Ltek/easy-alert-popups/issues).

---

## Development

- Python: `pytest -q` (tests in `tests/`).
- Easy Alert Card's code is in `custom_components/easy_alerts/frontend/`; `easy-alert-designs.js` is generated by
  `tools/designs/make_preview.py` (don't edit it by hand).
- Build a release: write the `## v<version>` CHANGELOG entry (`YYYY.MM.DD.BUILD`), then
  `tools/release.sh <version> "summary"` (designs, card version, checks, tests, commit and tag).
- Screenshots (demo data, no real house): [tools/screenshots/README.md](tools/screenshots/README.md) →
  `screenshots/*.png`. Pushing them runs the *Update Screenshot Grid* workflow, which rebuilds the gallery above.

---

## License

MIT — see [LICENSE](LICENSE). Easy Alert Card is based on [AlertTicker Card](https://github.com/djdevil/AlertTicker-Card)
by djdevil (MIT), modified extensively. A huge thank you to djdevil.

---

<a href="https://github.com/Ltek/easy-alert-popups"><img src="https://img.shields.io/badge/⭐_Star_on_GitHub-orange?style=for-the-badge" alt="Star on GitHub"></a>
<a href="https://github.com/Ltek/easy-alert-popups/issues"><img src="https://img.shields.io/badge/🐛_Report_an_issue-white?style=for-the-badge" alt="Report an issue"></a>
