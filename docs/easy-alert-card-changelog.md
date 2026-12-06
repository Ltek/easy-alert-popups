# Easy Alert Card: changelog (until 2026-12-06)

Since 2026-12-06 the card is part of Easy Alerts & Popups: newer changes are in [CHANGELOG.md](../CHANGELOG.md).

## v2026.12.06.76

- **Banners and popups in a corner:** `top-left`, `top-right`, `bottom-left` and `bottom-right` join top, centre and bottom (the Banners page's Position, and pushed `position`). The edge margin also keeps a corner banner off the side.
- **Banner width** (`overlay_banner_width`, or a pushed banner's `width` in px): a narrow banner in a corner looks like a toast.
- **Pushed from Easy Alerts & Popups:** popups without a backdrop (`modal: false`, the page stays usable), popups placed in a corner with a margin, one **section** of a sections view by its heading (titled with it), a banner **image** (an address or an entity's picture, kept as a thumbnail), an **icon picture**, and **tap** to open a page.
- **A critical banner shows over an open popup at once.** Other banners still wait until the popup closes.

## v2026.12.05.75

- For the integration's new name, **Easy Alerts & Popups** (`easy_alerts`, was Easy Alert Popups / `easy_alert_popups`): the card uses the new channel name and falls back to the old one, so it works with either version.

## v2026.12.01.74

- **Fixed: a screen left open (a wall tablet) stopped getting Easy Alert Popups after Home Assistant restarted.** The page reconnects before the integration has loaded, so its subscribe was refused and never sent again. It now subscribes on every reconnect, and while refused tries again (after 5 s, then up to every minute), so the tablet comes back by itself.
- `hide_title` on a pushed popup: no title bar (not even the view's title); the ✕ floats in the corner.

## v2026.12.01.73

- **Fixed: a popup sent again by Easy Alert Popups within 10 seconds of closing it didn't show.** The 10-second guard against a doubled event now applies only to the `easy_alert_show` event, not to the integration's popups (one per action call).

## v2026.11.30.72

- **Snoozes and dismissals are the same on every screen** with [Easy Alert Popups](https://github.com/Ltek/easy-alert-popups) 2026.11.30.5: they go through the integration (any login, so a non-admin wall tablet too; without it they only sync between admin logins), the integration keeps them, and a page that opens gets the current state. With the integration, its state replaces each browser's own.

## v2026.11.30.71

- **Banners and Popups are separate pages in the editor** (they were both under "Overlay"): **🔔 Banners** (position, duration, size, notch spacing, max age, rotation, ▶ Test banner) and **🪟 Popups** (the popup's cards, title, size and fit, duration, closing, which alerts open it, waking the screen, this device's name, ▶ Test popup). A card shows one or the other; turning one on switches from the other. The word "overlay" is gone from the English interface; the YAML keys (`overlay_…`) are unchanged.

## v2026.11.30.70

- **Fixed: the visual editor didn't open** where Home Assistant's page element has no `css` helper (pages outside a dashboard, some builds): it now uses the same stand-in as the card.
- Closed reports to Easy Alert Popups say which device closed the popup.

## v2026.11.30.69

For [Easy Alert Popups](https://github.com/Ltek/easy-alert-popups) 2026.11.30.4:

- **Snooze button** on pushed popups (💤 30 min by default): the same popup isn't shown again for that long, on every screen.
- **Reports how a popup closed** (✕, tap outside, Escape, a button, the timer, replaced, closed by an action), for the integration's `easy_alert_popups_closed` event and its "close everywhere".
- **Camera shapes are shared:** a shape learned on one device is sent to the integration and used by every device, so no device opens its first popup with bars beside a camera.
- **Reloads once when Home Assistant has a newer card** (an update without a restart), like Plex Center.
- `close` with a popup id closes only that popup.

## v2026.11.30.68

- **Priority, separate from the theme.** Each alert (editor: next to the theme) and each pushed popup or banner can have `priority: critical | warning | info | low`. The theme now only sets the look; the priority sets the badge, the sound, the spoken prefix, the overlay max-age and the minimal theme's accent. With no priority (Auto) each alert keeps its theme's category, so nothing changes until you set one. (A number 1–4 is still AlertTicker's old setting and is turned into the list order.)
- **Popups give way by priority.** A newer popup replaces the open one unless the open one has a higher priority; a lower one waits and shows when that one closes, if it hasn't expired by then. Pushed popups without a priority count as info.
- A pushed banner waiting behind a popup now also waits behind a popup that opens after it.

## v2026.11.30.67

- **Fixed: on a slow tablet the popup took the full width and scrolled.** It was measured before its camera cards were drawn (they load on first use there), so it looked short and kept the full width. It now waits until every card in it is drawn (at most 3 s), then sizes itself while hidden and shows once. If its cards still change size later, it sizes again.
- **Fixed: a popup could end up a few pixels too tall and scroll** when part of it doesn't scale with width (a row of buttons). It now narrows until it really fits.

## v2026.11.30.66

- **Works with the new [Easy Alert Popups](https://github.com/Ltek/easy-alert-popups) integration.** When it's installed, each page subscribes to the integration's own channel, for any login (Home Assistant's events only reach admins, so a non-admin wall tablet never got pushed popups). Popups and closes then come from `easy_alert_popups.show` / `.close`, and the `easy_alert_show` / `easy_alert_close` events are ignored so nothing shows twice. Without the integration the events work as before.
- **This device's name** (Overlay page): the name the integration's `devices:` target uses for this browser. Saved in this browser only.
- `easy_alert_report` lines now say whether Easy Alert Popups is on, and use this device's name.

## v2026.11.30.65

- **A popup designed on a dashboard view.** Push `view: dashboard/view` (for example `eac-popups/doorbell`) with `easy_alert_show`, and each browser reads that view from Home Assistant when the event comes and shows its cards in the popup. Build the popup in the normal dashboard editor; an edit shows the next time it opens, on every device, with nothing to set up on them. Masonry, panel and sections views (headings left out); the view's title is the popup's title unless the event gives one. If the view can't be read, the popup says why.
- **Closing a popup from a button in it:** `tap_action: { action: fire-dom-event, easy_alert: close }`. **And from an automation:** the event `easy_alert_close` (optional `users`) closes it on every device.

## v2026.11.30.64

- **A pushed banner that arrives while a popup is open now shows when the popup closes** (it used to be dropped; a card's own banners already came back).
- **Learns a camera's shape sooner:** checked every 1.5 s while the popup is open (and once more as it closes), instead of at 4 s and 12 s only, so a short look is enough for the next popup to open at the right size.
- README: give camera pictures in a pushed card an `aspect_ratio` for an exact size from the first popup.

## v2026.11.30.63

- **The card popup opens once, at its final size.** Each camera picture (`picture-entity`, `picture-glance`) gets its camera's shape before the card is built: the shape learned from that camera before, else its snapshot's (first time only, up to 0.7 s), else 16:9. The popup is sized while hidden and then shown, so it no longer resizes on screen, and a single camera's popup is as wide as its picture. Set `aspect_ratio` on a picture to choose its shape.
- **Popups close after 30 seconds** by default (`overlay_duration`, and `duration` for a pushed popup; `0` = until closed). The time starts over when you touch it or when its alert fires again.
- **A newer popup replaces the open one**, also when it comes from an alert while a pushed popup is open. Banners still wait until the popup closes.
- **`easy_alert_report`**: fire it with `todo: todo.your_list`, and every open browser (admin logins) adds a line saying what device it is, its card version, and which overlay cards it has saved. For finding out why one device doesn't show an alert.

## v2026.11.30.62

- **The card popup fits the screen.** It's as tall as its card (no longer always the whole screen), and when the card is taller than the screen the popup gets narrower until the card fits, so two cameras show without scrolling and there's room around them to tap outside. Cards that don't get shorter when narrower (a long list) keep the full width and scroll. New option `overlay_fit` (on by default; Overlay page → *Fit the card to the screen*); `overlay_height: 100` gives the old full-height popup.

## v2026.11.30.61

- **Fixed: live cameras were blank in a card popup** (and in a banner's live camera) on current Home Assistant. Its camera player now gets its connection from the page through `<home-assistant>`, and the popup sat outside it. The popup and the banner now open inside `<home-assistant>`, the same place Home Assistant's own dialogs go.

## v2026.11.29.60

- **Wakes Kiosk Satellite tablets.** Before showing a card popup, the card stops the screensaver and turns the screen on, waits until the screensaver is gone, then opens the popup; while it's open the screensaver stays off. Overlay page → *Wake the screen* (`overlay_wake`: on by default for a card popup, off for banners; `overlay_hold_screensaver`). Other devices ignore it; the README shows how Home Assistant wakes Companion app devices (`command_screen_on`, `command_webview`, iOS `kiosk_hide_screensaver`).
- **Show an alert from an automation** with the event `easy_alert_show`: a `card` opens a popup, a `message` shows a banner, on every browser with the card loaded and on any view. Optional `title`, `theme`, `icon`, `duration`, `position`, `width` / `height`, `wake`, and `users` to show it only for some Home Assistant users. Admin users only (Home Assistant's rule for custom events); for other users the README shows the helper-entity way with an ordinary alert.

## v2026.11.29.59

- **A card in a popup instead of the banner.** Overlay page → *Show as* → *Card (popup)* (`overlay_content: card`), then paste any card into *Popup card* (`overlay_card`): cameras, buttons, a grid. When an alert triggers, the card opens in a popup, full screen by default (`overlay_width` / `overlay_height`), with an optional title (`overlay_title`, with `{time}`, `{message}`, `{entity:ID}`).
  - It opens on every view, including the card's own, and stays until it's closed with ✕, a tap outside or Escape (`overlay_close_button`, `overlay_tap_outside`), or after `overlay_duration` seconds; touching it restarts the timer.
  - While it's open, banners from the page underneath wait and show once it closes; a second popup replaces the first.
  - The card is built when the popup opens and removed when it closes, so camera streams stop. Snooze and dismiss apply. *▶ Test overlay* opens the real popup.

## v2026.11.27.58

- **The overlay now follows snooze and dismiss.** A snoozed alert doesn't show a banner until its snooze ends, and a dismissed one until its entity changes, the same as on the card. This covers single alerts, each entity of an alert that matches many, and rotation. Snoozing or dismissing an alert while its banner shows closes the banner. Requested in AlertTicker Card [#254](https://github.com/djdevil/AlertTicker-Card/issues/254).
- **Fixed: the Dismiss action did nothing on a collapsed group.** As a group tap, hold or double-tap action, Dismiss now dismisses every alert in the group; on an alert inside an expanded group it still dismisses only that one. Each comes back when its own entity changes. Requested in AlertTicker Card [#255](https://github.com/djdevil/AlertTicker-Card/issues/255).

## v2026.11.23.57

From AlertTicker Card 1.3.28–1.3.30:

- **Fixed: `device_class` as a list** (`device_class: [door, window]`) matched nothing; any of the listed classes now matches. Also in the editor's convert-to-rule-set and when an old config is converted. AlertTicker [#250](https://github.com/djdevil/AlertTicker-Card/issues/250).
- **`label_filter_exclude`** is read: entities with any of these HA labels are skipped, as in AlertTicker 1.3.29 ([#249](https://github.com/djdevil/AlertTicker-Card/issues/249)). Old configs are converted into a rule set with a label exclusion.
- **Fixed: the History ✕ and Clear buttons were invisible on light themes** unless *Adapt to HA theme* was on. They now use the HA theme colours. AlertTicker [#251](https://github.com/djdevil/AlertTicker-Card/issues/251).
- **Dismiss in the 💤 snooze menu** (`snooze_menu_dismiss`, Global Defaults → Snooze): hides the alert until its entity changes. AlertTicker [#252](https://github.com/djdevil/AlertTicker-Card/issues/252).
- **Compact layout** (`compact`, Global Defaults → Look, and per custom theme under Layout): icon and badge on the top row, the message full width below. The right-hand value stays clear of the 💤 / history buttons, and the battery3d battery shrinks. AlertTicker [#253](https://github.com/djdevil/AlertTicker-Card/issues/253).
- **battery3d**: a picked icon or emoji now replaces the drawn battery, like a custom image (the theme's own 🔋 keeps it); `icon_size` applies to it; a custom accent colour now colours the border and badge.

## v2026.11.19.56

- **Fixed: editor toggles and checkboxes had no labels on Home Assistant 2026.11.** HA removed the `ha-formfield` component the editor used for all 49 of them. They now use the editor's own label row; clicking a label still toggles it. Reported in AlertTicker Card [#246](https://github.com/djdevil/AlertTicker-Card/issues/246).
- **Fixed: the overlay banner of an `on_change` alert vanished after about 2 seconds.** The change is now remembered: the banner stays for `auto_dismiss_after` seconds, a new change shows it again, and without `auto_dismiss_after` it stays until closed (or for the overlay duration when it can't be closed). Reported in AlertTicker Card [#245](https://github.com/djdevil/AlertTicker-Card/issues/245).
- **Custom image on the `battery3d` theme**: `icon_image` and `use_entity_picture` now replace the drawn battery; the level, progress bar and colors stay. Asked in AlertTicker Card [#247](https://github.com/djdevil/AlertTicker-Card/issues/247).

## v2026.11.17.55

- **Fixed: devices showed old notifications as new after waking up.** A sleeping phone or tablet can keep its connection to Home Assistant and receive hours of notifications at once when it wakes; each was dated by when the page processed it. Notifications are now dated by when HA sent them, so ones older than `notifications_retention` are dropped on arrival.
- **Skip old notifications in the overlay**, per category: Critical never expires, Warning after 2 hours, Info (and success / timer / style) after 10 seconds. Set on the Overlay page (`overlay_max_age_critical`, `overlay_max_age_warning`, `overlay_max_age_info`; 0 = always show). The card itself still lists them.
- **A notification the overlay already showed doesn't show again** when the connection to HA comes back (HA then lists the bell's notifications again).
- Editor footer: ⭐ Star on GitHub and 🐛 Report an issue on one row, and the "Based on AlertTicker Card" line is removed (the credit stays in the README and LICENSE).

## v2026.11.16.54

- **Fixed: with *Rotate between alerts* on, the overlay kept coming back** about 2 seconds after it was closed with ✕ or hid itself, for as long as the alert stayed active. Since v2026.11.12.51 this also hit notification and rule-set alerts. A closed slide now stays closed until its alert, entity or notification clears; something new still shows (only the new slides).

## v2026.11.16.53

- **Fixed: the countdown was hidden on the countdown, hourglass and timer pulse themes** when `secondary_value_align: right` was set. Right-aligned values hide each theme's right column, which on these themes holds the remaining time. Reported in AlertTicker Card [#244](https://github.com/djdevil/AlertTicker-Card/issues/244).
- **Fixed: the secondary entity value showed twice and its scrolling jumped.** It now scrolls only when it really doesn't fit, loops smoothly and stays inside the right margin; with animations off it shows one copy, cut with "…". Reported in AlertTicker Card [#239](https://github.com/djdevil/AlertTicker-Card/issues/239).

## v2026.11.14.52

- **Fixed: forecast dates didn't line up** when some days had rain and others didn't. Every day now has the same rows.
- **Forecast rows can be hidden**: *Show the date row* (`clear_forecast_show_date`) and *Show the rain row* (`clear_forecast_show_rain`) in the All Clear section, to make the forecast shorter.
- **Clock size** (`clear_clock_size`): a bigger clock next to the weather; 2× is about as tall as the temperature in the Wall panel style. Same option names as AlertTicker Card 1.3.24, which added them for [#243](https://github.com/djdevil/AlertTicker-Card/issues/243).

## v2026.11.12.51

- **Fixed: `{area}` showed as literal text in the overlay** for alerts that match many entities (device class, filter or rule set), and `{device}` was left empty. Both are now filled in from the matched entity, as on the card. Reported in AlertTicker Card [#241](https://github.com/djdevil/AlertTicker-Card/issues/241).
- **Overlay rotation now includes alerts that match many entities.** They were left out of the rotation. Each matching entity gets its own slide (up to 10 per alert; the last one says "+N more"), and a grouped alert shows one slide with its group message once at least `group_min` entities match.

## v2026.11.09.50

- **▶ Test overlay**: a button on the Overlay page shows the real banner right away with the current settings and a sample alert, and **▶** next to each alert in the overlay list previews that alert. The preview shows above the open editor and always closes on its own.
- **Fixed: on phones with a notch the overlay sat under the status bar** (top) or the home bar (bottom). The banner now keeps clear of them by default (**Keep clear of the notch and status bar**, `overlay_safe_area`), and **Extra space from the screen edge** (`overlay_edge_offset`, px) moves it further in when needed. Reported in AlertTicker Card [#240](https://github.com/djdevil/AlertTicker-Card/issues/240).

## v2026.11.05.49

- **Fixed: the global overlay kept appearing after `overlay_mode` was turned off** (or after the card was deleted). The browser's saved copy of overlay cards (kept so the overlay works after a reload) was only written while the overlay was on, so the old "on" copy came back on every reload for up to 30 days. It's now rewritten every time a card loads, so a card that has the overlay off drops out. With several overlay cards, loading one no longer drops the others' saved copies until their views are opened. Reported in AlertTicker Card [#238](https://github.com/djdevil/AlertTicker-Card/issues/238).

## v2026.11.02.48

- **Fill the card height** (`card_height_fill`): with a fixed card height, every alert block stretches to the full height instead of sitting centered at its own size, so short and long alerts match and line up with neighbouring cards. In Global Defaults → Look (shown once a height is set) and per custom theme. Requested in AlertTicker Card [#237](https://github.com/djdevil/AlertTicker-Card/issues/237).

## v2026.11.02.47

**Easy Alert Card (Ltek)** — forked from [AlertTicker Card](https://github.com/djdevil/AlertTicker-Card) 1.3.17 by djdevil and now a separate card.

- New identity: card type `custom:easy-alert-card`, files `easy-alert-card.js` / `easy-alert-card-editor.js`, its own element names, shared-code object, browser storage keys (`eac-*`), events and overlay, so it can run next to AlertTicker Card without either affecting the other.
- Moving from AlertTicker Card: every AlertTicker option is read as is (change `type:`), **📥 Import from AlertTicker Card** in the editor, and AlertTicker's saved snoozes, dismissals, sticky alerts, trigger states and history are copied once on first load.

Changes since AlertTicker Card 1.3.17:

### Added

- Notification alerts: one alert per notification — copies sent through a notify group (child contexts) or by separate automations (same title, message and tag within 10 s) merge into one alert listing every destination; dismissing it clears all copies. `merge_duplicates: false` on a rule set keeps one alert per copy.
- Docs: README gets a short **What's new** section, the missing 3D / weather themes in the theme tables (64 in all) and a current alert-editor section list; every YAML option, snippet and example moved to **[YAML.md](YAML.md)** (with undocumented options added and the push keys corrected to `push_notify*`).
- **Rule Sets** — named, reusable filters (`rule_sets:`, `rule_set:` on alerts) with include and exclude rules on the fields `entity_id`, `name`, `domain`, `device_class`, `area`, `floor`, `label`, `integration`, `state`, `attribute`, `last_changed_ago`, `other_entity`, `time` and `weekday`; operators `eq` `ne` `in` `not_in` `contains` `not_contains` `regex` `gt` `lt` `ge` `le` `between` `older` `newer`; `{{ template }}` values. Editor: a 🧩 Rule Sets section with HA pickers, a live match list with Exclude / Include per entity, "used by" links and *Create alert from this rule set*.
- **Notification alerts** — `watch: notifications` rule sets raise alerts from Home Assistant notifications, by Notification Source (automation / script, via context ids), Notification Destination (phones, notify groups and entities, the bell) and text; placeholders `{title}` `{message}` `{sent_by}` `{sent_to}`; tap dismisses. Editor: a scan for automations that send notifications and a *Recent notifications* list. `notifications_retention` card option.
- **Inline rules on single-entity alerts** — extra conditions with other entities, time of day, weekday and "unchanged for".
- Editor: Add buttons per alert type, one panel per alert / rule set (settings open inside the row), collapsible sections with a "changed" marker on non-default ones, summary chips.
- **Duplicate** an alert or a rule set (#233); **switch an alert off** with `enabled: false` (#232).
- **Order instead of priority:** drag-and-drop or ▲▼ reorder; a **Show in overlay** switch on each alert row and an "Alerts shown in the overlay" list in the Overlay tab.
- Rule fields `visibility` (hidden in HA) and `sun`.
- History: keep by number of alerts (up to 5000) or days (up to 5), and choose separately how much the card's 📋 panel shows (up to 500 alerts, or 1 hour – 5 days); a stored-history viewer in the editor.
- Notification alerts ignore Companion app commands (`clear_notification`, `command_*`, …); `clear_notification` + tag clears the matching alert, and a repeated tag replaces the earlier notification.
- Editor reorganised: the main screen is a stack of full-width tiles (Alerts, Rule Sets, Themes, Global Defaults, History, Overlay, All Clear). **Global Defaults** merges General and Layout into collapsible groups — Look, Cycling & Animation, Card controls, Snooze, Voice & Push. **History** has its own page. Every toggle is now a checkbox; headings, text and icon sizes follow the design guide (uppercase accent subtitles).
- Theme panel: on/off settings are checkboxes with a "Default: On/Off" note (accent when changed); new **Severity label** group (show / hide the Critical / Warning… label, custom text) per theme.
- **Test mode only applies while the card editor is open** (it ends when the editor closes, even if the dashboard stays in edit mode), so saving with it on is harmless (the "remember to disable" warning is gone). Editor previews (🔍) no longer travel in the card config, so a Save during a preview can't store them.
- **💾 Save** in every editor page header: saves the card and keeps editing (through the HA edit dialog's save function; hidden when unavailable).
- Themes filters: Themes in Use / My Custom Themes / Alert Presets / Built-Ins, each showing only its themes, by category and name; Reset buttons ask for confirmation.
- **Custom themes** replace in-place theme edits and per-alert look settings: built-in themes are read-only templates; ✎+ duplicates one into *My themes* (`custom_themes`, marked "based on …"), where icon, text, severity label, effects, colors and layout are set. The alert editor no longer has look settings. The editor moves existing per-alert look settings (and test-build `theme_styles`) into shared custom themes; the card still honours per-alert look keys in YAML. Associations are separate (`theme_associations`) and work on any theme.
- Alert Presets are fully editable: built-in and own associations are the same chips on a theme — remove, add, or move a built-in association to another theme (that preset then uses it); Reset associations restores the defaults. Stored as `theme_styles.<theme>.preset_items`.
- Overlay tab: "Alerts shown in the overlay" rows use an eye icon (shown / hidden) instead of checkboxes; fixes the `[object Object]` that appeared before each name.
- Presets show their domain / device class as chips in every header (Alert Presets, theme list, theme panel); the Alert Preset group is first in a theme's panel; subtitles inside panels have a divider above them.
- **Themes** page: filter buttons (Used / Customized / Alert Presets / All), a ✎ pencil to edit each theme, and **Associated domains** that turn a theme into an Alert Preset (`preset_domains`, `preset_state`). Customize any theme in place (`theme_styles`) — text size/color, effects, colors and layout per theme, with preview and Reset to Default; settings layer card → theme → alert.
- Alert Presets: 🔍 previews a preset on the card in the editor's preview pane.
- Per-alert text style: size (slider) and color (default / theme color / custom / CSS) for the message and for the entity info line.
- Per-alert **Pulse the card** and **Flash the background** (on by default for alarm and intruder, which already flash; can be turned off there). Both follow Disable animations.
- New theme **`water`** ("Water"): Flood's look with a fluid water level — layered waves, swell and bubbles; fills to a `%` entity's value.
- **All Notifications** preset (listed first; the other presets are alphabetical); a **Quick Start** panel on the editor's main screen.
- Alert editor sections: **Options** (Persistent / Sticky, Show in overlay, snooze duration, trigger on any change), **Appearance** (theme, entity-name line, icon source — theme / emoji / entity's HA icon / custom `mdi:` / entity picture / image —, accent color, animations, custom card), **Condition**, **Alert Grouping** (tap / hold inside), **Tap Actions** (Single Tap, Double Tap, Hold, Snooze), **Set Entity Value**. Checkboxes instead of toggles; a pencil marks sections changed from the defaults.
- `rules:` as an alias for `groups:` on a rule set (a flat list = all must match); per-rule `enabled: false`; rule-set Export with per-rule match counts for troubleshooting.
- **Alert Presets panel** (was "Alert Templates") replaces the template dropdown: each preset shows what it can match here and what's active now, with Create / Create & edit; preset alerts are inserted by importance.
- **Can match N entities** inside an alert: every entity it can cover, independent of their current state.

### Changed

- The editor converts quick filters (`entity_filter`, `device_class`, `label_filter`, `area_filter`, exclusions), extra `conditions` and `time_range` into rules when a card is opened; the card shows the same alerts. All of them still work in YAML. The Quick filter mode, the extra-conditions list and the time-range section are replaced by rule sets / inline rules.
- One matching engine for the card, the overlay and the editor. The overlay now follows the card where they differed: an empty `state`, no state on an "off" entity, `attribute[n]` paths, missing attributes, `{{ }}` states, and filter alerts' extra conditions (the overlay ignored them).
- Faster matching: ~37% less work per card update and ~82% per overlay tick (2,000-entity benchmark); results are shared by the card, the overlay and the editor.
- `label_filter`- and `area_filter`-only alerts now show the matched entity's name under the message, like `entity_filter` / `device_class` alerts.
- The editor replaces `priority` with the list order (same order on the card) and `overlay_min_priority` with the per-alert **Show in overlay** switch. YAML with `priority` still sorts by it. The overlay follows the card's order.

### Fixed

- `auto_dismiss_after` never fired when the dashboard was reloaded, the view changed or the card re-rendered before it ran out: the timer lived in the browser and restarted each time. It now counts from when the condition became true (the entity's last change, like `trigger_delay`), so it also holds after a reload (#234).
- `conditions_logic: or` required the alert's own condition and applied OR only among the extra conditions; it now means own condition OR any extra condition (#231).
- `navigate` tap actions with `{{ }}` in the path threw a ReferenceError.

---

For AlertTicker Card's own history up to 1.3.17, see [its changelog](https://github.com/djdevil/AlertTicker-Card/blob/main/CHANGELOG.md).
