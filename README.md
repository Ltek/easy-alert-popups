<h1 align="center">Easy Alerts & Popups (Ltek)</h1>

<p align="center">
  <img src="custom_components/easy_alerts/brand/icon.png" alt="Easy Alerts & Popups" width="128">
</p>

<p align="center">
  <strong>Popups, banners and alerts on every Home Assistant screen, set up in one place</strong><br>
  Wall tablets, phones and PCs, for any login, admin or not. A popup can be any cards, live cameras or a whole
  dashboard view; a banner one of 79 animated designs. Alerts are checked by Home Assistant itself and shown on the
  screens you choose, with or without a card on the dashboard. NO YAML required.
</p>

<p align="center">
  <a href="https://my.home-assistant.io/redirect/hacs_repository/?owner=Ltek&repository=easy-alert-popups&category=integration"><img src="https://my.home-assistant.io/badges/hacs_repository.svg" alt="Open your Home Assistant instance and open this repository in HACS."></a>
</p>

Moving from [AlertTicker Card](https://github.com/djdevil/AlertTicker-Card)? See
[Moving from AlertTicker Card](#-moving-from-alertticker-card).

---

### ✨ Highlights

- 🪟 **Popups on every screen** — any cards, live cameras, or a dashboard view you design in the normal editor; for any login, admin or not, with `users` / `devices` targets
- 🔔 **Banners** — a library of banner styles with 79 animated designs (security, power and devices, appliances, levels) and the plain Soft look; corners, toasts, pictures and tap to open a page
- 🚨 **Until acknowledged** — emergency banners that stay on every screen until someone acknowledges them, critical first, with a glow and pulse
- 🧩 **Profiles** — your alerts, rule sets and themes kept by the integration; a profile can include other profiles
- 🖥️ **No card needed** — a profile's **Shows on** puts its banners and popups on the screens you pick, on any view; a card is only for showing alerts inside a view
- 🧠 **Checked by Home Assistant** — every profile's alerts are matched once, on the server, the same on every screen; announcements and phone pushes are sent once
- 📲 **Phones too** — a lock-screen notification with a camera snapshot next to the popup, from the same action
- 😴 **Kiosk Satellite** — stops the screensaver and turns the screen on before a popup
- 📋 **Activity** — what was sent, closed, snoozed or acknowledged, where and by whom
- 🖼️ **Easy Alert Card included** — the alert card for dashboards, registered and kept up to date by the integration
- 📥 **Import from dashboards** — turns your existing Easy Alert Cards into profiles, with a dry run, backups and undo

---

## 📚 Table of Contents

- [Moving from AlertTicker Card](#-moving-from-alertticker-card)
- [Screenshots](#-screenshots)
- [Terms](#-terms) — the words used on every page
- [Features at a Glance](#features-at-a-glance)
- [The Easy Alerts & Popups page](#-the-easy-alerts--popups-page)
- [Popups](#-popups) — show, fields, close, popups defined once
- [Banners](#-banners) — the library, designs, until acknowledged
- [Profiles](#-profiles) — Shows on, Show as, includes, rule sets and themes, import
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
3. **Move it to the server:** Profiles → **Import from dashboards** makes the card's alerts, rule sets and themes a
   profile, and the card just shows it.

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
      <a href="screenshots/01-banner-library.png"><img src="screenshots/01-banner-library.png" width="100%" alt="Banner library"></a><br><sub>Banner library</sub>
    </td>
  </tr>
  <tr>
    <td align="center" valign="top" width="50%">
      <a href="screenshots/02-profiles.png"><img src="screenshots/02-profiles.png" width="100%" alt="Profiles"></a><br><sub>Profiles</sub>
    </td>
    <td align="center" valign="top" width="50%">
      <a href="screenshots/03-profile-editor.png"><img src="screenshots/03-profile-editor.png" width="100%" alt="Profile editor"></a><br><sub>Profile editor</sub>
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
| **Banner style** | A saved banner look and behaviour (design, place, size, timing, acknowledgement) in the banner library. |
| **Design** | One of the 79 animated banner looks, or the plain Soft look. |
| **Acknowledge** | A banner that stays on every screen until someone presses Acknowledge. |
| **Alert** | A condition to watch (an entity's state, a rule set, a notification) and the words to show when it's on. |
| **Profile** | A set of alerts with their look, kept by the integration. |
| **Shows on** | Per profile: which screens get its banners and popups (all, chosen logins and devices, or none). |
| **Show as** | Per alert: not shown, a banner, one of your banner styles, or one of your popups. |
| **Includes** | Per profile: other profiles whose alerts it shows too. |
| **Rule set** | A reusable filter for alerts: which entities, or which Home Assistant notifications. |
| **Theme** | How an alert looks in Easy Alert Card. |
| **Easy Alert Card** | The dashboard card that shows a profile's alerts inside a view. |

---

## Features at a Glance

| Feature | Details |
|---------|---------|
| **Popups** | Any cards, live cameras or a dashboard view (or one section of it); sized to fit, cameras keep their shape |
| **Targets** | Every open screen, or chosen logins and named devices; the action says how many screens it reached, and why none |
| **Popups defined once** | Saved on the page by name; an automation sends `popup: doorbell`, anything else in the action overrides |
| **Banner library** | Banner styles with icon, badge, picture, size, position, width, priority, timing and tap |
| **Animated designs** | 79 designs in families plus Soft; animate for the first 2 seconds, always or never; flow direction; level designs coloured by a value |
| **Positions** | Seven places, a margin from the edge, toasts that leave the page usable (`modal: false`) |
| **Priority** | Critical, warning, info, low: a higher one isn't replaced by a lower one; a critical banner shows over an open popup |
| **Until acknowledged** | Stays on every screen, several in turn (critical first), glow and pulse cue, an event saying who acknowledged |
| **Snooze and close everywhere** | A popup's 💤 mutes it on every screen; closed on one screen = closed on all |
| **Phones** | A lock-screen notification with a camera snapshot; tapping it opens the view |
| **Kiosk Satellite** | Stops the screensaver and turns the screen on first |
| **Profiles** | Alerts, look and rule sets kept by the integration; every card and screen follows a change at once |
| **Shows on** | A profile's banners and popups on all screens, chosen ones or none; no card needed |
| **Show as** | Per alert: not shown, the card's banner, a banner style or a popup |
| **Includes** | A profile shows other profiles' alerts after its own; an alert in several shows and pushes once |
| **Checked by Home Assistant** | Rules, notification rule sets, templates and "on change" alerts matched on the server |
| **Announcements and pushes** | `tts` and `push_notify` sent once by Home Assistant, however many screens are open |
| **Kept by Home Assistant** | History, persistent alerts and trigger snapshots, the same on every screen and in your backups |
| **Rule Sets and Themes** | Libraries every profile shares |
| **Import from dashboards** | Existing cards become profiles: dry run, backups, undo |
| **Devices** | Name each device once, from any computer; per-device banner settings |
| **Camera shapes** | Learned once and shared with every device |
| **Activity** | Sends, closes, snoozes and acknowledgements, and what's waiting to be acknowledged |

---

## 🧭 The Easy Alerts & Popups page

Everything is set up on one admin page: **Easy Alerts & Popups** in the sidebar, or Settings → Devices & services →
Easy Alerts & Popups → **Configure** (⚙). Admins only.

| Tab | What's on it |
|---|---|
| **Popups** | Your saved popups, each with **▶ Here** (this screen only), **Send** (to its own targets) and **Edit**. The editor picks a dashboard view from a searchable list or takes cards as YAML; picks logins, devices and phones; and shows a live preview and the automation code to copy |
| **Banners** | The banner library: your styles above the preset designs, a live preview, **Show Preview** and **Test Send** |
| **Profiles** | Your profiles, edited with Easy Alert Card's own editor and a live preview; **Import from dashboards** |
| **Rule Sets**, **Themes** | The libraries every profile shares, and which profiles use each |
| **Devices** | Every device that has connected: what it calls itself, its login, its card version, whether it's open now. Name it, **Test** it, set its banner timing, or **Forget** it |
| **Activity** | What's snoozed (with **Unsnooze**), what's waiting to be acknowledged, and recent sends and closes |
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
| `popup` | | A popup saved on the page (or a banner style), by name |
| `banner` | | A banner style from the library, by name |
| `message` | | A banner's text (with no view or card) |
| `title` | the view's title | The popup's title bar, or the banner's second line |
| `theme`, `icon`, `badge` | | The banner's look. `icon` can also be a picture's address (a source's logo) |
| `design`, `animate`, `flow`, `value` | | An animated design, how long it moves (`always`, `off`), which way its colour flows (`right_to_left`), and a level design's value |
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

## 🔔 Banners

### The banner library

The page's **Banners** tab shows every look a banner can have, drawn as screens show it: **User Custom Styles**
(yours) above **Preset Banner Styles** (locked; **Copy to my styles** to edit one). Pick one to start a banner, then
set its icon, badge, picture, size, position, width, priority, how long it stays and what tapping it opens, with a
live preview. Save it under a name and send it from any automation:

```yaml
- action: easy_alerts.show
  data:
    banner: washer-done
    message: The washer is done
```

Anything else in the action overrides the banner's settings. **Show Preview** shows it on the screen you're on,
**Test Send** on every open screen.

When an alert uses a banner, whatever the alert sets itself wins: its words, its icon and its priority. The banner
fills in the rest (its design or look, place, size and timing, and the icon and priority the alert leaves empty).

### Designs

79 animated designs, in families (security, power and devices, appliances, levels), plus the plain **Soft** look,
the default for new banners. Each has its own MDI icon, colour and movement: the icon, a glow and a soft halo around
it, and effects across the banner (water, frost, light sweeps, flowing colour…).

- **Animate**: the first 2 seconds (default), always, or not at all. Devices set to reduce motion never move.
- **Flow**: which way a flowing colour goes (left to right by default).
- **Level designs** (temperature, humidity, air quality, CO₂, tanks…) colour themselves by the value: an alert's
  entity, or `value:` in the action.

From an automation: `design: doorbell`, `animate: always`, `flow: right_to_left`, `value: 26`.

The designs are our own, made to look like [Anashost's HA-Animated-cards](https://github.com/Anashost/HA-Animated-cards).

### Banners that stay until acknowledged

For emergencies and anything that mustn't be missed, add `acknowledge: true` (or tick **Stays until acknowledged**
on a banner style):

```yaml
- action: easy_alerts.show
  data:
    message: Water leak under the sink
    priority: critical
    design: water-leak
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

## 🧩 Profiles

A profile is a set of alerts with their look, kept by the integration instead of in a dashboard. Make one on the
page → **Profiles** → **New profile**, with Easy Alert Card's own editor and a live preview.

### Shows on: no card needed

A profile's **Shows on** says which screens get its banners and popups: every open screen, only some logins and
devices, or none (only in its cards). They show on whatever view is open, from the moment the screen opens Home
Assistant, with no card on any dashboard.

A card is only needed to show the alerts inside a view, where you put it, or to keep something on screen when
nothing is wrong (`show_when_clear`: a message, clock or weather):

```yaml
type: custom:easy-alert-card
profile: wall
```

On a view that has the profile's card, the card shows the alerts, so their banners don't show there too (critical ones
still do: the card may be out of sight). The card's editor has both settings:

- **Don't show this profile's banners on this view**: on by default (`hide_banners: false` turns it off).
- **Don't show popups on this view**: off by default (`hide_popups: true`); it covers every popup, an automation's
  too, except critical ones.

A profile from before this takes its Shows on from its card's old banner switch: banners on = every screen, off =
only in its cards.

### Show as

Each alert has a **Show as** (the profile editor's Banners page): not shown, the card's banner, one of your banner
styles, or one of your popups. A banner style that stays until acknowledged works for alerts too: acknowledging it on
any screen dismisses the alert everywhere until it changes. Popups and banner looks live in their own tabs, so the
profile editor leaves out the card's own Popups page and older banner settings.

Every card using a profile follows its changes at once, on every screen and for every login (a wall tablet too),
without a reload. In the dashboard's card editor, a card with a profile shows only the profile picker, a link to
edit it and the two settings above; choose **None** to copy the profile's settings onto that card and edit them
there. Cards without a `profile` keep their own settings, as before.

### Checked by Home Assistant

A profile's alerts are matched by the integration itself, whenever a state changes (and once a minute, for time and
age rules), and every screen gets the result. Screens no longer scan every entity for them, and the results are the
same on every screen. That includes:

- **Notification rule sets:** Home Assistant follows every notify call and persistent notification itself (by
  sender, destination and text), so a wall tablet's non-admin login sees phone notifications too (in the browser
  only admins can).
- **Templates** (`{{ }}`), rendered by Home Assistant's own template engine.
- **"On change" alerts**, active from a change until `auto_dismiss_after`.
- **Announcements and phone pushes** (`tts`, `push_notify`): sent once, by Home Assistant, when an alert starts,
  however many screens are open (or none); not while it's snoozed or dismissed. The integration's own pushes never
  count as notifications for another alert.

Only who sees an alert (`visible_to`, per login) is still applied by each screen. Cards without a profile check
their own alerts, as before; import them (below) to have them checked by Home Assistant.

### Profiles that include other profiles

A profile's **Includes** adds other profiles' alerts after its own, in the order you set: for example a "tablet"
profile that includes "safety" and "notifications". The card stays `profile: tablet`; change what the tablet shows
on the page. An alert in more than one included profile shows, and pushes, once. A profile that doesn't set its own
look takes the first included one's.

### Kept by Home Assistant

A profile's **history**, its **persistent** alerts (latched until dismissed) and what each alert's entity was when
it started (`{trigger_state}`) are kept by the integration: the same on every screen, after a reload or on a new
device, and in your backups. Clear history clears it everywhere.

### Rule Sets and Themes

The page's **Rule Sets** and **Themes** tabs are libraries every profile shares, edited with the card's own editors;
each shows which profiles use it. A change there changes it for every profile (the profile editor's Rule Sets and
Themes pages edit the same libraries). Profiles' own rule sets and themes moved in by themselves; one with the same
id as another but different rules got its own id (`leak_wall`).

### Import your existing cards

Profiles → **Import from dashboards** lists every Easy Alert Card that still has its own settings, with the profile
each would become (cards with the same settings share one). This is a dry run: nothing changes until you press
**Import**. Then every dashboard it changes is saved to `easy_alerts_backups/<time>/` in your configuration folder,
the settings become profiles, and each card is left with just `profile: <name>` in the same place. **Put these
dashboards back** under Earlier imports undoes it. Cards on YAML dashboards are listed but have to be changed by hand.

---

## 📱 Devices

Name your devices once, from any computer: the page → **Devices** lists every device that has opened Home Assistant
(what it calls itself, its login, when it was last seen). Type a name (for example `kitchen-tablet`). Then
`devices: [kitchen-tablet]` reaches only that device, even when others use the same login, and a profile's Shows on
can pick it. A kiosk tablet needs nothing on the tablet itself. (On a device you can also set the name in any Easy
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
updates its Dashboard resource, so there is no separate download. As a dashboard card it shows a profile's alerts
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

**Events** (for automation triggers)

| Event | Fired when |
|---|---|
| `easy_alerts_closed` | A popup or banner was closed: `popup_id`, `view`, `how` (`button`, `tap_outside`, `escape`, `timer`, `replaced`, `action`, `snooze`, `acknowledged`), the `user` and the `device` |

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

**A profile's banners don't show**
- Check the profile's **Shows on**. On a view with the profile's card, the card shows the alerts instead (only
  critical ones also show as banners); turn off **Don't show this profile's banners on this view** in the card's
  editor to have both.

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
