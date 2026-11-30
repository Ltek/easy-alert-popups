# Easy Alert Popups (Ltek)

Pushes popups and banners onto every open Home Assistant screen: wall tablets, phones and PCs, for **any login,
admin or not**. A popup can be any cards, live cameras, or a whole **dashboard view** you design in the normal
editor. On Kiosk Satellite tablets it stops the screensaver and turns the screen on first.

It comes with [Easy Alert Card](https://github.com/Ltek/easy-alert-card), which draws the popups and banners. You
don't have to add the card to a dashboard: the integration loads it on every page.

[![Open in HACS](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Ltek&repository=easy-alert-popups&category=integration)

## Install

1. HACS → ⋮ → Custom repositories → add `https://github.com/Ltek/easy-alert-popups` as an **Integration**, then
   download **Easy Alert Popups (Ltek)**. Restart Home Assistant.
2. Settings → Devices & services → Add integration → **Easy Alert Popups**. There are no settings.
3. Reload Home Assistant on each device (or restart the Companion app / Kiosk Satellite).

If you already have Easy Alert Card installed on its own through HACS, the integration uses that copy and doesn't
add a second one. You can keep it, or remove it from HACS and let the integration provide the card.

## Show a popup

Design the popup on a dashboard: make one for popups (Settings → Dashboards → Add dashboard, for example **EAC
popups** at `eac-popups`; it can be hidden from the sidebar), add a view with a path (`doorbell`), and put the
cards on it. Then, in an automation:

```yaml
- action: easy_alert_popups.show
  data:
    title: "{{ now().strftime('%I:%M %p') }}"
    view: eac-popups/doorbell
```

Each screen reads the view when the popup comes, so an edit shows the next time. Or give the cards in the action:

```yaml
- action: easy_alert_popups.show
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
| `card` | | Any card config, instead of a view |
| `message` | | A banner's text (with no view or card) |
| `title` | the view's title | The popup's title bar, or the banner's second line |
| `theme`, `icon`, `badge` | | The banner's look |
| `duration` | popup 30, banner 8 | Seconds before it closes on its own; `0` = until closed |
| `position` | `top` | Banner position: `top`, `center`, `bottom` |
| `width`, `height` | 100, the cards' height | Popup size: a number is a share of the screen, or e.g. `600px` |
| `dismissible` | `true` | `false`: no ✕, tap outside or Escape; it closes after its duration |
| `wake` | popup on, banner off | Kiosk Satellite: stop the screensaver and turn the screen on first |
| `users` | everyone | Only these Home Assistant logins (name or id) |
| `devices` | everyone | Only these devices (below) |

With no `users` and no `devices`, every open screen shows it. With either, a screen shows it when its login **or**
its device is named. The action returns how many screens it reached (`response_variable`).

The popup fits the screen: it's as tall as its cards, and narrower when they'd be taller than the screen, so
cameras show whole with room around them to tap outside. Give each camera picture its `aspect_ratio` and it opens
at exactly the picture's size from the first time.

### Close it

✕, a tap outside, Escape, or after `duration`. A newer popup replaces the open one. From an automation:

```yaml
- action: easy_alert_popups.close
  data:
    users: [Kitchen]   # optional, like devices
```

A button in the popup can close it with `tap_action: { action: fire-dom-event, easy_alert: close }`.

## Devices

Give each device a name once: open any Easy Alert Card's editor on that device → **Overlay** → **This device's
name** (for example `kitchen-tablet`). It's saved in that browser. Then `devices: [kitchen-tablet]` reaches only
that device, even when others use the same login. No entities are made per device.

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
