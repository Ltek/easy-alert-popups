# Easy Alerts & Popups (Ltek)

<img src="custom_components/easy_alerts/brand/icon.png" alt="Easy Alerts & Popups" width="128">

Pushes popups and banners onto every open Home Assistant screen: wall tablets, phones and PCs, for **any login,
admin or not**. A popup can be any cards, live cameras, or a whole **dashboard view** you design in the normal
editor. On Kiosk Satellite tablets it stops the screensaver and turns the screen on first.

It comes with **Easy Alert Card**, which draws the popups and banners, and is also a card you can put on any dashboard
(alerts, rule sets, themes: see [docs/easy-alert-card.md](docs/easy-alert-card.md)). You don't have to add the card
to a dashboard for popups: the integration loads it on every page.

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Ltek&repository=easy-alert-popups&category=integration)

## Install

1. HACS → ⋮ → Custom repositories → add `https://github.com/Ltek/easy-alert-popups` as an **Integration**, then
   download **Easy Alerts & Popups (Ltek)**. Restart Home Assistant.
2. Settings → Devices & services → Add integration → **Easy Alerts & Popups**. There are no settings to fill in.
3. Reload Home Assistant on each device (or restart the Companion app / Kiosk Satellite).

The integration includes Easy Alert Card (the card and its editor) and keeps it up to date on every device: you
don't install the card yourself. If you still have Easy Alert Card installed on its own through HACS (retired
2026-12-05), remove it there and restart; until then the newer copy is used, Settings → Repairs says so if the
separate one is older, and the card never loads twice.

## The Easy Alerts & Popups page

Everything is set up on one admin page: **Easy Alerts & Popups** in the sidebar, or Settings → Devices & services →
Easy Alerts & Popups → **Configure** (⚙). Admins only.

- **Popups**: the popups you've defined, each with **▶ Here** (show it on this screen only), **Send** (to its own
  targets) and **Edit**. The editor picks a dashboard view from a searchable list of your dashboards, or takes cards
  as YAML, or a banner message; picks logins, devices and phones from searchable lists; and shows a live preview and
  the automation code to copy.
- **Devices**: every device that has connected, with what it calls itself, its login, its card version and whether
  it's open now. Type a name to target it with `devices:`; **Test** shows a banner on it; **Forget** removes it.
- **Activity**: what's snoozed now (with **Unsnooze**), and recent sends and closes (who closed what, and how).
- **Settings**: show or hide the page in the sidebar (hidden, it's still behind Configure), the defaults for every
  popup (closes after, snooze minutes, priority), and which copy of Easy Alert Card is in use.

## Show a popup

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

A banner instead of a popup: give only a `message` (and a `theme`, e.g. `warning`).

| Field | Default | |
|---|---|---|
| `view` | | A dashboard view: `dashboard/view` (`lovelace` = the default dashboard; the view's path or its number) |
| `section` | the whole view | With a sections view: only the section with this heading (`Doorbell`), so one hidden view can hold every popup |
| `card` | | Any card config, instead of a view |
| `message` | | A banner's text (with no view or card) |
| `title` | the view's title | The popup's title bar, or the banner's second line |
| `theme`, `icon`, `badge` | | The banner's look. `icon` can also be a picture's address (a source's logo) |
| `image` | | A banner's picture under the message: an address (`/local/…`, `https://…`) or an entity whose picture to show (a camera, a media player's poster) |
| `tap` | | Tapping the banner, or a popup's title bar, opens this page: a dashboard path (`/lovelace/media`) or a web address |
| `duration` | popup 30, banner 8 | Seconds before it closes on its own; `0` = until closed |
| `position` | banner `top`, popup `center` | `top-left`, `top`, `top-right`, `center`, `bottom-left`, `bottom`, `bottom-right` |
| `margin` | banner 0, popup 16 | Space from the screen edge in px, in a corner or against an edge |
| `modal` | `true` | Popups: `false` = no dark backdrop, and the page underneath stays usable (a toast) |
| `width`, `height` | 100, the cards' height | Popup size: a number is a share of the screen, or e.g. `600px`. A banner's `width` is in px (`410`); default 520 |
| `dismissible` | `true` | `false`: no ✕, tap outside or Escape; it closes after its duration |
| `priority` | `info` | `critical`, `warning`, `info`, `low`. A newer popup replaces the open one unless the open one is higher; a lower one waits and shows when that one closes (if it hasn't expired). Also a banner's badge |
| `id` | | A name for this popup (`doorbell`): what its Snooze button mutes, and what `close` can close on its own |
| `snooze` | `30` | Minutes the popup's 💤 button mutes it for, on every screen; `0` = no button |
| `close_all` | `false` | When someone closes it on one screen, it closes on every screen |
| `phones` | | Also send a lock-screen notification to these phones (`mobile_app_s23`), with a camera snapshot; tapping it opens the view |
| `phone_image` | first camera | The camera for the phones' picture |
| `wake` | popup on, banner off | Kiosk Satellite: stop the screensaver and turn the screen on first |
| `users` | everyone | Only these Home Assistant logins (name or id) |
| `devices` | everyone | Only these devices (below) |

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
closes.

### Banners that stay until acknowledged

For emergencies and anything that mustn't be missed, add `acknowledge: true` (or tick **Stays until acknowledged**
on a library banner):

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

Between ordinary banners, a newer one replaces the one showing, unless that one has a higher priority: then the newer
one waits and shows after it (if its time hasn't run out).

### Close it

✕, a tap outside, Escape, or after `duration`. A newer popup replaces the open one. From an automation:

```yaml
- action: easy_alerts.close
  data:
    users: [Kitchen]   # optional, like devices
```

A button in the popup can close it with `tap_action: { action: fire-dom-event, easy_alert: close }`. Give `id` to
close only that popup.

When a popup is closed, Home Assistant gets the event **`easy_alerts_closed`** with `popup_id`, `view`,
`how` (`button`, `tap_outside`, `escape`, `timer`, `replaced`, `action`, `snooze`), the `user` and the `device`.
For example, to stop the doorbell popup for 5 minutes once someone has looked:

```yaml
triggers:
  - trigger: event
    event_type: easy_alerts_closed
    event_data: {popup_id: doorbell}
```

## Popups defined once

On the Easy Alerts & Popups page → **Popups** → **New popup**: give it a name (`doorbell`), what it shows (a dashboard
view, cards, or a message for a banner) and how it behaves (title, priority, duration, snooze, close everywhere, who
gets it, phones). Then an automation needs only:

```yaml
- action: easy_alerts.show
  data:
    popup: doorbell
```

Anything else in the action overrides the saved setting for that send (for example `devices: [kitchen-tablet]`).
Change the popup on the page and every automation using it follows. **▶ Test here** shows it on the screen you're
using. The name is also the popup's `id`, so its Snooze button and `close` with `id: doorbell`
work without more setup.

## Banners

The page's **Banners** tab is the banner library. It shows every look a banner can have, drawn as screens show
it; pick one to start a banner, then set its icon, badge, picture, size, position, width, priority, how long it
stays and what tapping it opens, with a live preview. Save it under a name and send it from any automation:

```yaml
- action: easy_alerts.show
  data:
    banner: washer-done
    message: The washer is done
```

**Designs:** the Banners tab also has the animated designs (79, in families: security, power and devices, appliances,
levels, plus the plain **Soft** look). Each has its own MDI icon, colour and movement: the icon, a glow and a soft
halo around it, and effects across the banner (water, frost, light sweeps, flowing colour…). A banner picks one with
**Design**, and **Animate** sets how long it moves: the first 2 seconds (default), always, or not at all (devices set
to reduce motion never move). **Flow** sets which way a flowing colour goes (left to right by default). Level designs
(temperature, humidity, air quality, CO₂, tanks…) colour themselves by the value: an alert's entity, or `value:` in
the action. From an automation: `design: doorbell`, `animate: always`, `flow: right_to_left`, `value: 26`.

When an alert uses a banner, whatever the alert sets itself wins: its words, its icon and its priority. The banner
fills in the rest (its design or look, place, size and timing, and the icon and priority the alert leaves empty).

The designs are our own, made to look like [Anashost's HA-Animated-cards](https://github.com/Anashost/HA-Animated-cards).

Easy Alert Card's alerts use the library too: on the card's **Banners** page, **Banner** picks the look, place and
timing for all its banners (`overlay_banner: <name>`), and each alert can pick its own (`banner: <name>`). A card
or profile that still has its own banner look from before (position, width, size, duration) keeps working; profiles
move theirs into the library by themselves, and a card's Banners page has **Move to the banner library**.

Anything else in the action overrides the banner's settings. **Show Preview** shows it on the screen you're on,
**Test Send** on every open screen. Popups defined before this that were only a banner moved to the library by
themselves, and `popup: <name>` still finds them.

## Profiles

A profile is an Easy Alert Card's alerts, rule sets, themes and look, kept by the integration instead of in a
dashboard. Make one on the Easy Alerts & Popups page → **Profiles** → **New profile**, with the card's own editor and
a live preview, then put the card on any dashboard with nothing else:

```yaml
type: custom:easy-alert-card
profile: wall
```

**No card needed for banners.** A profile's **Shows on** (Profiles → a profile) says which screens get its banners
and popups: every open screen, only some logins and devices, or none (only in its cards). They show on whatever view
is open, from the moment the screen opens Home Assistant, with no card on any dashboard. A card is only needed to show
the alerts inside a view (where you put it), or to keep something on screen when nothing is wrong
(`show_when_clear`: a message, clock or weather).

On a view that has the profile's card, the card shows the alerts, so their banners don't show there too (critical ones
still do: the card may be out of sight). The card's editor has both settings:

- **Don't show this profile's banners on this view**: on by default (`hide_banners: false` turns it off).
- **Don't show popups on this view**: off by default (`hide_popups: true`); it covers every popup, an automation's
  too, except critical ones.

A profile from before this takes its Shows on from its card's old banner switch: banners on = every screen, off =
only in its cards.

In a profile, each alert has a **Show as** (the card's Banners page): not shown, the card's banner, one of your
banner styles, or one of your popups. A banner style that stays until acknowledged works for alerts too:
acknowledging it on any screen dismisses the alert everywhere until it changes. The profile editor leaves out the
card's own Popups page and older banner settings: popups and banner looks live in their own tabs.

Every card using a profile follows its changes at once, on every screen and for every login (a wall tablet too),
without a reload. In the dashboard's card editor, a card with a profile shows only the profile picker and a link to
edit it; choose **None** to copy the profile's settings onto that card and edit them there. Cards without a
`profile` keep their own settings, as before.

**Checked by Home Assistant:** a profile's alerts are matched by the integration itself, whenever a state changes
(and once a minute, for time and age rules), and every screen gets the result. Screens no longer scan every entity
for them, and the results are the same on every screen. That includes:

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

A profile's **Includes** (Profiles → a profile) adds other profiles' alerts after its own, in the order you set: for
example a "tablet" profile that includes "safety" and "notifications". The card stays `profile: tablet`; change
what the tablet shows on this page. An alert in more than one included profile shows, and pushes, once. A profile
that doesn't set its own look takes the first included one's.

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

## Devices

Name your devices once, from any computer: the Easy Alerts & Popups page → **Devices** lists every device that has
opened Home Assistant (what it calls itself, its login, when it was last seen). Type a name (for example
`kitchen-tablet`). Then `devices: [kitchen-tablet]` reaches only that device, even when
others use the same login. A kiosk tablet needs nothing on the tablet itself. (On a device you can also set the
name in any Easy Alert Card's editor → **Overlay** → **This device's name**.) No entities are made per device.

## Camera shapes

Each camera picture keeps its camera's shape, so a popup opens at its final size with no bars and no resizing. The
first device that shows a camera learns its shape and tells the integration, which shares it with every device.
Give a picture an `aspect_ratio` to choose its shape yourself (`fit_mode: cover` crops it, e.g. to give one camera
more height than another).

## How it works

Every page subscribes to the integration over Home Assistant's own websocket connection. Any login may, so a
non-admin wall tablet gets popups too (Home Assistant's events only reach admins). The integration keeps the open
pages in memory and sends each popup only to the ones it's for. A small script (under 1 KB) on every page loads
Easy Alert Card's code where no dashboard has loaded it, so popups also show on pages such as Settings.

Without the integration, Easy Alert Card still listens for the `easy_alert_show` / `easy_alert_close` events
(admin logins only), so automations written for those keep working.

## Releases

See [CHANGELOG.md](CHANGELOG.md).

## Support

<a href="https://github.com/Ltek/easy-alert-popups"><img src="https://img.shields.io/badge/⭐_Star_on_GitHub-orange?style=for-the-badge" alt="Star on GitHub"></a>
<a href="https://github.com/Ltek/easy-alert-popups/issues"><img src="https://img.shields.io/badge/🐛_Report_an_issue-white?style=for-the-badge" alt="Report an issue"></a>
