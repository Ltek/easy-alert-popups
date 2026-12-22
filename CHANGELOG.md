# Changelog

## v2026.12.22.71

- **Add-on tabs:** a separate integration can add a tab to this page and its findings to the Status tab
  (`hass.data["easy_alerts_addons"]`). Easy Alerts TV uses it: its settings are now the **TVs** tab, after Targets,
  in this page's look, and its problems (a TV offline, a missing PiPup permission) show on Status. Without an add-on
  nothing changes.

## v2026.12.22.70

- `easy_alerts_alert` also carries `accent`: the alert's colour as its banner shows it (its style's colour, else its
  design's, else its classic theme's). Easy Alerts TV colours its popups and buttons with it.
- `design_meta.py` lists each design's and classic theme's colour (made by `tools/designs/make_preview.py`).

## v2026.12.22.69

- `easy_alerts_alert` also carries the style's whole look (`style_def`: a user style's settings, else its preset or
  theme), the alert's `icon` and whether its label is hidden (`label_hidden`), so an add-on can draw the same banner
  (Easy Alerts TV draws it on a TV).

## v2026.12.22.68

- **New action `easy_alerts.list_active`:** every alert on now, for each entity, with what a start says. Add-ons use
  it to catch up after a restart.
- `easy_alerts_alert` also carries the style's `color` and, for an alert that opens a popup, the first `camera` in it
  (from its card or its dashboard view).
- A phone push's picture is also found in Easy Ring Styler cards (`live_entity`) and cards with a `camera_entity`.

## v2026.12.22.67

- **New event `easy_alerts_alert`:** fired when an alert starts or clears on an entity, and when it's acknowledged or
  snoozed (on any screen or by an action). A start carries its words as its banner shows them (label, message, the
  line under it), its priority, style and targets. For automations, and for add-ons such as Easy Alerts TV.
- **New actions `easy_alerts.acknowledge` and `easy_alerts.snooze`:** do what a banner's ✕ and Snooze do, on every
  screen, by the alert's id or name (and optionally one entity).

## v2026.12.18.66

- **Fix: old cards' banners kept showing and rotating.** A browser keeps a copy of each card that has its own alerts,
  so its banners show on every view after a reload (for 30 days). A card later turned into a target card never
  claimed its old copy, which went on showing its own banners, rotating them every few seconds, on every view. A
  screen that gets banners from targets now drops those copies.
- **Fix: a notification's title shown twice** in rotating banners. As in single banners (since .64), the line under
  the title is the notification's message, and the alert's secondary text is filled in too.

## v2026.12.18.65

- **An alert's own label.** In the alert editor, above **Message to display**: **Label** (the small word above the
  message, such as INFORMATION) and **No label**. Empty keeps the style's label. It's set on the alert only, so the
  style and its other alerts don't change. Used by banners, the card and phone pushes (as their title, when no push
  title is set).
- The editor's banner preview fills in `{title}`, `{message}`, `{sent_by}` and `{sent_to}` with sample words, instead
  of showing them as written.
- A label set in a style is now shown as plain text in banners (it could hold HTML before).

## v2026.12.17.64

- **Fix: banners of notification alerts.** A banner showed `{title}` as written, with the notification's title again
  under it. Now, as the card already did, `{title}`, `{message}`, `{sent_by}` and `{sent_to}` are filled in, and the
  line under it is the notification's message (**Show the notification text under the message**). With the default
  message `{title}`, a banner shows the notification's title, then its message (once, when there's no title).
- **Secondary text** in a banner gets the same placeholders as the message (`{state}`, `{name}`, …, and for a
  notification `{title}`, `{message}`, `{sent_by}`, `{sent_to}`); before, only a template was filled in. Rule-set
  alerts' banners show it too.

## v2026.12.16.63

- **Alerts tab: each row says how the alert shows**, as a chip: **Popup · <name>** or **Banner** (or **Not shown**).
- **Alert editor: Edit the popup's view.** For an alert shown as a popup built from a dashboard view, **Edit the popup's
  view** opens that view in the dashboard editor in a new tab, and **Open it** shows it. A popup made of cards says
  they're set on the Popups tab.

## v2026.12.16.62

- **Alerts tab: an alert shown as a popup no longer previews as a banner.** On screens it only ever opened its popup;
  the preview now says so ("Shown as the popup “front-entry”: no banner", with ▶ to show that popup here, or a
  warning if the popup doesn't exist), and ▶ on its row shows the popup, not a banner.

## v2026.12.16.61

- **No more Back buttons.** The tabs are the way back: tapping the open tab leaves an editor (it asks first when
  something isn't saved, now in the popup editor too). On a narrow screen the open tab is scrolled into view.
- **An editor's actions are on its title row** (Save, ▶, Send, Duplicate, Delete), not in a bar above the card; the row
  stays in view while the editor scrolls. The same for the import pages, the doorbell starter (with Cancel) and the
  Rule Sets tab (Export, Import, Save).

## v2026.12.16.60

- **Status: Export and Copy.** One file with the findings and what's needed to review them: your setup (as a backup
  has it), the automations' and scripts' Easy Alerts calls, what each alert's entity is now (or that it's missing),
  and the notify actions, media players and devices there are. **Copy** puts it on the clipboard to paste into a
  message. It holds your logins' and devices' names: check it before sharing it publicly.

## v2026.12.16.59

- **Status tab (new).** Lists what in your setup can't work and what doesn't reach anything yet, each with a button to
  open it:
  - **Problems:** an alert's popup, style or rule set that doesn't exist; an alert watching an entity Home Assistant
    doesn't have, or nothing; a target's or popup's phone or speaker that's gone; a popup going to a target that's
    gone; an automation or script sending a popup or style that doesn't exist.
  - **Gaps:** an alert in no target (so no screen shows it), a popup no alert, automation or script opens, a target
    with no alerts, or one that names nobody.
  - The tab is outlined in the accent colour, with a count, while there's anything to look at.
- **Alerts tab:** Export this alert, Export all, Import and Save are in the Configured alerts box now, not at the top
  of the page.
- The page's title no longer gets cut off by the tabs; when they don't fit, they scroll.

## v2026.12.16.58

- **Import: paste it in.** Import (on Alerts, Styles, Popups and Rule Sets) opens a page with **Open a file…** and a
  box to paste an export's text, from a message, a forum post or another Home Assistant.
- **Alerts tab:** **Alert Presets** is a box of its own, above a **Configured alerts** box (the add buttons and your
  alerts). Each folds from its title; presets start folded. Easy Alert Card's own editor is unchanged.

## v2026.12.16.57

- **Fix: Popups → New popup didn't offer "Doorbell (Easy Ring Styler)"** when the page was opened directly (after a
  reload, or from the sidebar first thing). It only looked for the card's code on the page, which loads with a
  dashboard. It now also finds Easy Ring Styler in your dashboard resources, and loads it so the popup's preview can
  draw the card.

## v2026.12.16.56

- **Doorbell popup from Easy Ring Styler, no YAML.** With Easy Ring Styler Card installed, Popups → New popup offers
  **Doorbell (Easy Ring Styler)**: pick one of your Easy Ring Styler cards (found on every dashboard, at any depth),
  and it makes the popup **doorbell** (a copy of the card, live with sound, "Someone is at the front door", 60 s) and,
  if you like, the alert **Doorbell** that opens it when the card's doorbell rings (an event's ring, or a binary
  sensor turning on), in every target that shows banners. The popup opens in its editor to check and ▶ test.

## v2026.12.13.55

- **Notifications tab (new): one place for every notification in the house.**
  - **Sent:** every notification Home Assistant sends, of every kind: phone and other notify calls, the bell, speech
    (`tts`, announcements), Easy Alerts' popups, banners and pushes (marked as its own), alerts that started, test
    sends. Each shows who it went to, which automation or script sent it, and what became of it. Filter by kind,
    time, recipient or source, or search. Kept across restarts: 30 days, up to 5,000 (Settings → Notification history;
    message text can be left out).
  - **Sources:** every notification each automation and script can send, found inside Home Assistant: UI, YAML and
    blueprint ones (their real actions, with the inputs filled in), at any depth (`choose`, `if`, `repeat`,
    `parallel`), and which scripts each one uses. Each shows when it last sent, how often in 7 days, or "Never sent in
    30 days". Show the titles and messages with their current values, **Test send** one (filled in now, confirmed
    first), or **Open** it in Home Assistant's editor.
  - The summary at the top: how many there are, sent today, never sent, and sent from somewhere unknown (Node-RED,
    an integration, Developer tools). Tap any recipient to see everything for it.
- **Targets:** a chip says how many automation notifications reach each target's phones; tap it to see them.
- **Activity** keeps what's waiting, snoozed and shown on each screen; its two sent lists moved to Notifications.
- **Fix:** a popup's phone push (`easy_alerts.show` with `phones`) counted as a notification for rule sets; it's
  Easy Alerts' own now, as alerts' pushes already were.

## v2026.12.13.54

- **New designs, from Anashost's HA-Animated-cards:**
  - Alarm armed (a radar beam turns inside the shape, sonar rings leave it), Alarm disarmed (a sheen passes down the shape, which floats), Alarm triggered (strobe, shockwave and shaking icon) and Alarm arming (breathing glow). Each fills the banner with its colour from the shape.
  - Washing machine (drum): the drum turns in the machine's window.
  - Printer (scan): a laser line sweeps across the banner.
  - Smart plug (arcs): the shape pulses and sparks turn around it.
- **Pollen designs:** two soft clouds of the level's colour turn behind the banner, faster as the level rises (Low, Moderate, High).

## v2026.12.13.53

- **Designs:** Water pump spins. Plant: the drops fall from above the plant onto it. Light (lux) / "It's getting dark" shows a moon. Nuclear (radiation): rounded waves spread from the icon to the right, instead of the alarm flash.

## v2026.12.13.52

- **List rows read the same on every tab** (Alerts, Rule Sets, Targets, Popups, Styles, as the Alert Presets do): the name, then one line of text saying what it is (what an alert watches, a popup's view, a target's screens), then its properties as chips with an icon (priority with a coloured dot, style, collections, how it shows, phones, speakers, time…). Names are 16 px, the text line 14 px and chips 13 px, larger than before, Alert Presets included.
- **Styles tab:** My styles and Preset styles each fold closed and open from their title.

## v2026.12.13.51

- **Fixed: glows that ended in a hard edge.** The large soft glows around a design's icon (the alarm's red and blue light, and the halos of most other designs) were wider than browsers draw smoothly, so they stopped in a visible line. They are now drawn within the range that fades out smoothly.
- **Icons centred in the corner bubble:** every design's icon now sits in the middle of its bubble, so icons that turn (fans and others) turn around their own centre. The classic Info, Update and Notification looks' spinning icons also turn around their centre.
- **Fire, more designs:** **Fire** now has embers rising across the banner over a flickering glow from below; **Fire (inferno)** is stronger and faster; **Fire (sparks)** throws sparks out from the icon; **Fire (flame)** is the old one.
- **Caution:** a band of light scans up and down the banner instead of the moving stripes.
- **Time-left bar:** just the bar, without the bright dot at its end (the glow and pulse stay).

## v2026.12.13.50

- **The Alerts tab on a phone:** its introduction runs the full width with its buttons on a line under it (before, the text was squeezed into a narrow column one word per line). On a narrow screen each alert row puts its buttons under its name, the add buttons wrap, and settings rows stack their control under their name. Tab names stay on one line (the tab bar scrolls).

## v2026.12.12.48

- **Checkboxes stacked closer:** in settings sections (a target's Its cards, the popup and style editors), checkboxes that stand alone (no description, nothing that opens under them) sit close together with no line between them, as in House Modes. Ones with a description or settings under them keep their line.
- Labels no longer end in an emoji either (for example "Show snooze button 💤"), as they no longer start with one since .46.

## v2026.12.12.47

- **Alarm design, the blue phase again:** the blue light's glow is wider and its tint now runs across the whole banner, fading out gradually like the red one; in .45 it still faded out within the first third, so it looked cut off.

## v2026.12.12.46

- **Material Design Icons instead of emoji** for the page's own controls and labels, so they take your theme's colour and look the same on every device: the alert editor's section headings (Triggers, Appearance, Sound…), the card editor's tiles, Global Defaults groups, warnings and notices, the chips on alert rows, the Alert Presets list (each preset shows its modern look's icon), the Targets pickers and chips (logins, devices, collections, phones, speakers), and the Activity tab's lists. Labels and dropdown options no longer start with an emoji.
- **The default alert icon is the bell icon** (`mdi:bell`) in banners, cards, the history list and the card's placeholder, instead of the 🔔 emoji.
- Unchanged on purpose: an icon you chose for an alert or a style (an emoji stays an emoji), the classic looks' own emoji icons, and the ⭐ / 🐛 footer links.

## v2026.12.12.45

- **Targets → Its cards:** the options in Card look, Cycling, Card controls, Snooze, History and All clear sit close together, with a line between them, instead of spread far apart.
- **Time-left bar:** now grows left to right with the glow and pulse by default. A style can still choose right to left (shrinks), none, or turn the glow off; automations: `timebar: shrink`, `timebar_glow: false`.
- **Alert Presets use the Modern styles:** on the Alerts tab, a preset's alerts get the modern (animated) style that matches their look, and their priority; ▶ previews them that way.
- **Battery designs** (Battery, Battery low, Battery (3D)) use a pulse that runs left to right instead of the water wave.
- **Alarm design:** the banner's tint now turns red and blue with the light and fades out across the banner; before, the blue light ended in a hard edge against a pink tint.

## v2026.12.12.44

- **The new look on every tab:** Popups, Styles, Alerts, Rule Sets, Devices, Activity and Settings now look like the Targets tab and House Modes' pages. Each tab, and each popup and style editor, is a card in your theme with a large title and a short introduction; its parts are rounded boxes with a › chevron, an accent-coloured title and a summary; settings are rows with their name and a one-line description beside the control; lists are one box with a line between rows; text is Home Assistant's normal size.
- **Quieter alert rows** on the Alerts tab: a coloured dot for the priority before the name, and the rest (what it watches, priority, style, collections, options) as one line of plain text under it, instead of a row of coloured chips.

## v2026.12.12.43

- **Targets tab, subsections as in House Modes:** a target's editor is two cards: the target (its name as the title, a short introduction, then Devices & Logins, Alerts, and Speakers and phones) and Its cards (Card look, Cycling, Card controls, Snooze, History, All clear). Each subsection is a rounded box inside its card with a › chevron, an accent-coloured title and a short summary (for example "2 screen(s) · 1 card ID(s)" or "3 alerts"); an open one has an accent-coloured border.

## v2026.12.12.42

- **A new look, on the Targets tab first** (a sample, for review before the other tabs follow), in the style of Home Assistant's own settings pages: each section is a card in your theme (its background, corners, border and shadow); headings are larger and in normal case; each setting is a row with its name and a one-line description on the left and the control beside it, with lines between rows; text is Home Assistant's normal size; on / off settings are switches. The open section has an accent-coloured edge. The list of targets is one card with a row per target.

## v2026.12.12.41

- **Alert Presets:** the Preview button (it previewed in a card pane the page doesn't have) is now **▶**, which shows the preset as a banner on this screen, like ▶ on an alert.
- **Rows open only with Edit:** Configured alerts and rule sets have an **Edit** button (✎; again to close), and tapping the row no longer opens it by accident.
- **The same buttons everywhere:** the icon buttons the Alerts tab uses (size and spacing) are used on every list and editor: Popups, Styles and Targets have ▶ Preview, ➤ Test send, ✎ Edit, ⧉ Duplicate and 🗑 Delete as icon buttons, with a label when you point at them. The action buttons on Alert Presets, rule sets and alerts are larger and further apart.
- **Follows your Home Assistant theme:** the page's text, icons, lines and surfaces use your theme's colours (light or dark) instead of fixed dark ones, and its dropdowns and checkboxes follow light or dark mode.

## v2026.12.12.40

- **Fixed: one notification shown as several banners.** Targets made by importing cards kept the old card's **Rotate between multiple alerts**, which isn't on the Targets tab. Every screen then cycled one banner through every notification still on (notifications stay on for an hour), and showed them all again after each reload or library change. A target's banners now show each alert once as it starts, with no rotation. Cards' own banners keep the setting, and a rotation now shows in the Activity tab's Banners list.

## v2026.12.12.39

- **Troubleshooting repeated banners:** the Activity tab has two new lists, kept until Home Assistant restarts. **Notifications Home Assistant saw** shows every notify call and bell notification, which automation sent it, its run, and what became of it: merged, kept as a copy, ignored, or a new notification, with the reason (for example "the same run sent another one with other text"). **Banners shown on screens** shows each alert banner a screen showed: the screen, the alert, what it matched and why.
- **One alert per automation run:** a new option on notification rule sets. An automation or script that sends several notifications in one run (different words per phone, or a phone push and a bell notification) shows as one alert, the first one the rule set matches. Off by default.
- **Diagnostics:** **Download diagnostics** on the Activity and Settings tabs, and Home Assistant's own Download diagnostics for the integration, give one file with the setup, the screens, what Home Assistant sees now and both lists.
- **Import and export:** Alerts, Styles, Popups and Rule Sets each have **Export** and **Import**. Importing shows what's in the file; for a name already in use, choose Add as a copy, Replace mine or Skip. Copies get new names and alerts follow them. Targets can be exported (they come back with a backup).
- **Back up & restore** on the Settings tab: everything you set up in one file, and restoring it (a backup of the current setup is downloaded first).

## v2026.12.12.38

- **Groups are now called Collections** (🗂️), so they aren't confused with Home Assistant's groups and labels. Only the name changed: they're still optional, a target can pick a whole collection, and nothing needs redoing.

## v2026.12.12.37

- **A target's card settings are one level deep:** instead of an "Its cards" section with Global Defaults, History and All Clear tiles that each opened another page (and Global Defaults' own sub-sections inside), the target editor has a section for each: **Card look**, **Cycling**, **Card controls**, **Snooze**, **History** and **All clear**, collapsible like the others.

## v2026.12.12.36

- **Target editor, reworked:** the name sits at the top on its own. **Who** is now **Devices & Logins**: one search box for logins and devices, and one for card IDs, each showing what's picked as chips (✕ removes one). **Alerts** is one search box for alerts and groups (🏷️) instead of two lists of checkboxes, and the confusing "No groups yet" line is gone. **Phones** and **Speakers** (media players and notify services) are search boxes with chips too. Enter picks the first match.

## v2026.12.12.35

- **Fixed: banners repeating.** A screen showed an alert's banner again every time the page reloaded, the tablet woke or reconnected, or the alert library changed, while the alert was still on. Now each device shows a banner once each time the alert starts (Home Assistant records when it started), and again only when it clears and starts again. Also fixed: after a failed check, Home Assistant re-sent every alert that was on to the speakers and phones; an old card's saved alerts (from before Targets) showed a second banner next to Home Assistant's for the same entity.
- **Export alerts:** the Alerts tab has **Export this alert** (the one open) and **Export all**. Each downloads a JSON file, also copied, with the alerts, the styles, rule sets and targets they use, and the latest Activity entries.
- **Triggers:** a rule-set alert no longer repeats "Entity rule set" as a heading with a description above the picker.
- **Groups named after targets are gone.** Importing cards or profiles put each target's alerts in a group with the target's name, so groups looked like targets. Each target now lists those alerts itself, and those groups were removed (the Activity tab lists each target changed). Groups you made yourself stay. New imports work the same way.
- **Every classic style has a modern one:** added Door, Radar, Leak, Flood, Water, Shield, Info, Tips, Confetti, Power, Light, Volt, Battery (3D), Cloud and Temperature, by the classic names (146 modern designs in all).

## v2026.12.12.34

- **A modern style for every classic one:** 53 new animated designs, so Window, Fire, Smoke, Intruder, Emergency, Warning, Caution, Nuclear, Toxic, Notification, Tip, Success, Check, Celebration, Update, Presence, Heartbeat, Battery, Voltage, Satellite, Plant, Lightning, Storm, Wind, Cloudy, Frost, Sunrise, Music, the four timers and the pure looks (Neon, Glass, Matrix, Retro, Cyberpunk, Vapor, Lava, Aurora, Hologram, Portal, Nebula, Prism, Arcade, Diamond, Quantum, Void, Minimal, Ticker) all have a Modern version. Windows get three: Window (the pane swings open, in the classic window's light blue), Window (tilt) and Window (slide). New families: Alerts, People, Weather, Timers and Style. Styles you already have keep their look.
- **Style picker filters:** under an alert's Appearance, **Modern** and **Classic** chips above the Style box choose which presets are listed (one or both; your choice is kept on that browser). Your own styles are always listed.
- **Time-left bar:** a style can choose how the bar along a banner's bottom counts down: **right to left** (it shrinks, as before), **left to right** (it grows) or none, and **Glow and pulse** for a soft light, a bright leading edge and a slow pulse. The style editor's preview plays it. Automations: `timebar: grow`, `timebar_glow: true`.
- **Fixed:** an alert with a modern style showed a different icon in the card than on its banner (the Info style showed a bell in the card and ℹ️ on the banner). Both now use the style's icon.

## v2026.12.12.33

- **Every box is compact now:** the entity pickers (an alert's entity, second line, camera, rule sets, actions, all clear weather), the icon pickers and the tap-action picker use the small search boxes too. A tap action that calls an action has a searchable Action, an optional Entity, and its data as YAML.
- **Alerts tab rows:** the priority, style (with Modern or Classic), Show as and groups chips sit beside the name; the buttons are bigger and further apart. The style's icon on each row is gone (it looked like a status light).
- **No more ordering:** alerts are listed, and shown in cards and banner stacks, by priority (critical first), then by name. The ▲▼ arrows and drag handles are gone from the Alerts tab. Cards with their own alerts keep their order.

## v2026.12.12.32

- **Alert editor, reorganised:** Name, **Priority** and Groups at the top; then **Triggers** (what to watch: entity or rule set, its condition, on change, delay), **Appearance** (Show as, Style, the message and second line, the line under it, custom card), **Time on screen** (sticky, auto-hide, snooze), Summary slide, and **Sound, speech and push** in one section. Each collapsed row shows a **priority chip**.
- **Style is a search picker:** type to find a style; each says whether it's Modern or Classic, and its family (your styles first).
- **Compact boxes everywhere:** the editors' large Home Assistant text fields are replaced by small boxes with the label above, and dropdowns are slimmer, the same on every tab.
- Removed what no longer applies on the page: the Look note with theme links on the Alerts tab, and Voice & push in a target's card settings (its speakers and phones are on the target).

## v2026.12.11.31

- **The card draws modern looks too.** An alert whose style's look is a modern (animated) design now looks the same in Easy Alert Card as its banner; before, the card fell back to a classic look.
- **Alert preview:** the Alerts tab previews the open alert on the right, as a banner and in a card, with its own words, icon and priority, as you change it; ▶ on each row shows the alert as a banner on this screen without opening it.
- **A target speaks and pushes every alert in it** to its speakers and phones. Alerts no longer have Speak / Push switches, only the words (Spoken text, Push text: empty = the priority's words, the alert's name and message). Moved over by themselves: a target whose alerts didn't all have Push (Speak) on had its phones (speakers) moved to a new target "<name>-phones" ("<name>-speakers") with only the alerts that had it on, so nothing starts pushing or speaking that didn't; the Activity tab lists each one.
- **Collapsible sections everywhere:** editing a popup, a style or a target, and the Activity and Settings tabs, use the same sections as the alert editor (Alerts, Rule Sets): closed to start with, framed when open, and they stay as you left them. A new item opens its first section. The Activity tab's sections show how many items they hold.

## v2026.12.11.30

- **Speakers and phones are a target's.** On the Targets tab, each target has its phones (Companion app) and speakers (media players with a voice, or notify services such as Alexa). An alert keeps only whether it speaks or pushes, and the words; when it starts, Home Assistant sends it to the speakers and phones of every target it is in, each once. To push only some alerts to a phone, make a target with those alerts and the phone and no one in Who. Automations sending to `targets:` reach their phones too. Moved over by themselves: each alert's speaker and phone went to the targets that hold it; the Activity tab lists every alert that now reaches a phone or speaker it didn't before.
- **User Visibility is gone** (alerts and cards): who sees an alert is only its targets. An alert limited to some logins got a target with those logins (admins only / non-admins only: the logins that were admins / not at the update), and left its other targets. A card with its own alerts ignores the setting from now on.
- **A style is only a look:** it sets no priority. An alert's priority is its own, Information when it has none; a style's priority moved onto the alerts using it.
- Styles tab: presets as **Modern** (the animated designs) or **Classic**, then one family at a time. A classic look keeps its classic banner unless the style picks a design (since .29 some drew a design: that was confusing). **Soft** is now called **Info**. A style can **hide the badge**.
- **Summary slides work for banners:** an alert with "Show many matches as one summary" now shows one banner with its summary ("3 lights on") instead of one banner each; before, only cards and the banner rotation did.
- **Sounds** play on the screens that show the alert as a banner, not only where a card shows it.
- Alerts tab: no more "theme" in its words; no "Show in overlay" button (Show as does it); "Alert Grouping" is now **Summary slide**; Alert Presets and older alerts get their look as a style when saved.
- Card editor: the Secondary value alignment dropdown works on Home Assistant 2026.12 (it no longer includes `mwc-list-item`); the User Visibility dropdown, which used it too, is gone.

## v2026.12.11.29

- **Styles replace themes and banner styles.** A style is an alert's whole look, the same in Easy Alert Card and as a banner, plus how its banner behaves (place, width, size, how long it stays, until acknowledged, tap). Its look is one of the 64 classic looks or one of the 79 animated designs; a classic look with a matching design uses it for its banners (flood, leak, water, door, lock, motion, intruder, alarm, temperature, smoke, music, update, light, power, radar, wind), and a style can pick another. A design shown in a card is a simple version: its icon and colour.
  - One **Styles** tab replaces the Banners and Themes tabs: My styles above the presets (one family at a time: Classic, Soft, Security, Power and devices, Appliances, Levels). A preset can be used as it is; **Copy to my styles** makes a copy to change. The editor previews it as a banner and in the card.
  - Each alert picks one style (Alerts tab, next to Show as); a popup alert's style is its look in a card.
  - Automations: `style: <name>` (yours, or a preset's id). `banner:`, `theme:` and `design:` still work; a theme with a matching design now draws that design as a banner.
  - Moved over by themselves: custom themes and banner styles became styles with the same names; an alert whose theme and banner style didn't match got a style made from the pair (the theme for the card, the banner's design and settings for the banner), so nothing looks different. The old themes and banners are kept in storage.
  - A style keeps every look setting a custom theme had; the page edits the main ones (icon, colours, badge, picture, size).
- Screenshots: the Styles, Alerts and Targets tabs.
- Easy Alert Card's docs: how a card shows its screen's alerts.

## v2026.12.11.28

- **Alerts and Targets replace profiles.** One **Alerts** tab holds every alert (condition, message, Show as), each with **groups** (labels). A **Targets** tab says who sees which alerts: everyone, logins, devices, or cards with a card ID; whole groups and / or single alerts; whether they also show as banners and popups on those screens; and how that target's cards look.
  - A screen gets the alerts of every target it matches, added up, each alert once (and its push or announcement once). Card settings come from the most specific target: card ID, then device, then login, then everyone.
  - A card on a dashboard is just `type: custom:easy-alert-card`: it shows its screen's targets. `target: <card id>` shows only the targets that list that card ID. An old card's `profile: <name>` still works (read as a card ID). A card with its own `alerts:` keeps them, as before.
  - Automations: `targets: [name]` in `easy_alerts.show` and `close`, and on saved popups (Popups → Who gets it).
  - Your profiles moved over by themselves: each profile's alerts went to the Alerts tab (in a group named after it; an alert in several profiles became one alert in several groups), and each profile became a target with its name (its card ID too, so `profile:` cards keep working; Shows on → who; includes → groups; card settings kept). A profile's banner, voice and push defaults moved onto its alerts. The old profiles are kept in storage, unused.
  - History, persistent latches and trigger snapshots are kept for all alerts (each history entry with its alert); a card shows and clears its own alerts' history.
- Fixed: a card's **Clear history** didn't reach Home Assistant (the history came back after a reload).
- Import from dashboards now makes alerts and targets, and leaves each card with `target: <name>`.
- The profile editor's clutter is gone: inside the page, the card's editor has no title, version or footer of its own; the page's footer has the only version.
- The card editor's ⭐ and 🐛 links point to this repository.

## v2026.12.11.27

- Devices tab: the critical-cue list no longer covers the **Test** button.
- README: screenshots of the page, a dashboard card, popups and banners (from a demo house), kept up to date by the screenshot workflow.

## v2026.12.11.26

- **Banners without a card.** A profile's new **Shows on** (Profiles → a profile) sends its banners and popups to every open screen, chosen logins and devices, or none; they show on any view, from the moment a screen opens Home Assistant. Before, a profile's banners only worked in a browser that had loaded its card (kept 30 days), so a hidden card on a dashboard was needed to switch them on. Profiles from before take it from their card's banner switch (on = every screen, off = only in its cards).
- **On a view with the profile's card**, the card shows the alerts and their banners don't show there too (critical ones still do). The card's editor: **Don't show this profile's banners on this view** (on by default, `hide_banners: false` turns it off) and **Don't show popups on this view** (off by default, `hide_popups: true`; every popup but critical ones). A card that hid itself because nothing was active still counts for its view, and comes back as soon as an alert starts.
- The profile editor's Banners page no longer has the on/off switch (Shows on replaces it).
- Easy Alert Card **v2026.12.11.90**.

## v2026.12.10.25

- **Profiles can include other profiles** (Profiles → a profile → Includes): their alerts after its own, in the order you set, put together by Home Assistant. The card stays `profile: <name>` and only displays it; what a screen shows is changed on the page. An alert in more than one included profile shows, and pushes, once; a profile without its own look takes the first included one's. Renaming or deleting a profile updates the ones that include it.
- The card takes one profile again (the card-side `profiles: [..]` of the previous version is gone; it was never published on its own). Its editor: a profile picker and a link to edit it.
- Easy Alert Card **v2026.12.10.89**.

## v2026.12.10.24

- **History, persistent latches and trigger snapshots are kept by Home Assistant** for profiles (they were each browser's own): the same on every screen, after a reload or on a new device, and in backups. Recorded once when an alert starts; a persistent alert stays latched until dismissed on any screen; Clear history clears it everywhere.
- Several profiles in one card (`profiles: [..]` on the card): replaced in the next version by profiles that include other profiles, on the server.
- **Rule Sets and Themes libraries** (new tabs): shared by every profile, edited with the card's own rule set and theme editors, each showing which profiles use it. Profiles' own rule sets and themes moved in by themselves (a different one with a used id gets a new id; its alerts follow). The profile editor edits the same libraries.
- Deleting a profile also deletes its history and latches.
- Easy Alert Card **v2026.12.10.88**.

## v2026.12.10.23

- **Everything a profile's alerts do is now done by Home Assistant:**
  - **Notification rule sets:** Home Assistant follows every notify call and persistent notification itself (sender, destination, text, a notify group's copies as one, companion commands ignored, tags replaced), so a wall tablet's non-admin login now sees phone notifications (before, only admin screens could).
  - **Templates** in alerts and rules, with Home Assistant's own template engine.
  - **"On change" alerts**, active from a change until auto_dismiss_after.
  - **Announcements and pushes** (tts, push_notify) are sent once by Home Assistant when an alert starts, whatever number of screens are open (even none); not while snoozed or dismissed. Screens no longer send them for profiles. The integration's own pushes never trigger a notification alert.
- Fixed: a card's push or announcement set as `notify.mobile_app_x` (with notify.) failed.
- Easy Alert Card **v2026.12.10.87**.

## v2026.12.10.22

- **A profile's alerts are checked by Home Assistant:** the integration matches them (rules, rule sets, quick filters, conditions, time windows, every field and operator) whenever a state changes, and once a minute for time and age rules, and sends every screen the result. Screens no longer scan every entity for them; every screen shows the same.
- Still checked on each screen, as before: alerts on a rule set that watches notifications, alerts with a template, and "on change" alerts. Cards without a profile check their own alerts; **Profiles → Import from dashboards** moves them to the server.
- The Python engine is held to the card's: 98 cases (including your own rule sets) are decided by the card's engine and must give the same answers in Python, in every release.
- Home Assistant no longer logs an error at startup about the old action names (easy_alert_popups.show / .close).
- Easy Alert Card **v2026.12.10.86**.

## v2026.12.10.21

- **Profiles: "Show as" for each alert** (the card's Banners page): not shown, the card's banner, one of your banner styles, or one of your popups (from the Popups tab: it opens on the screen that shows the alert).
- A banner style that **stays until acknowledged** now works for alerts in profiles too: acknowledged on any screen, the alert is dismissed everywhere until it changes; it goes by itself when the alert clears.
- The profile editor no longer shows the card's own Popups page or the older banner settings: popups and banner styles are made in their own tabs.
- Screens get the popups' definitions (what they show, not who they're sent to) and their changes at once.
- Easy Alert Card **v2026.12.10.85**.

## v2026.12.10.20

- **Banners tab:** "User Custom Styles" (your banners) above "Preset Banner Styles", which show one family at a time (Soft, Security, Power and devices, Appliances, Levels, Classic) with a tab for each.
- Presets can't be changed: **Copy to my styles** makes your own copy (named after the preset, with -2, -3… for more copies) to edit.
- **Priority** always shows a real choice (Critical, Warning, Information, Low): a copy starts with its preset's own (a leak critical, a garage door warning, a washer information); a banner saved without one shows its look's.
- The frosted fridge and black ink designs are readable in the light theme.
- Easy Alert Card **v2026.12.10.84**.

## v2026.12.10.19

- **Banners until acknowledged** (`acknowledge: true`, or "Stays until acknowledged" on a library banner): an Acknowledge button, no timer. Acknowledged on one screen, gone from all (`easy_alerts_closed` with `how: acknowledged`, who and which device). They survive reloads, and `easy_alerts.close` with the id removes one everywhere.
- **They stack and cycle:** critical first, then newest, 3 seconds each by default ("1 of 3", with ‹ › to step). No "acknowledge all".
- **Critical cue:** while a critical one waits, the banner glows and pulses red on every slide (glow and pulse, glow, pulse or off; steady for reduced motion).
- Settings tab → Banners until acknowledged (cycle time, cue); the Devices tab sets them per device; the Activity tab lists what's waiting, with Remove.
- **Banner priority:** other banners wait while any are waiting to be acknowledged (a critical one shows on top for its time); between ordinary pushed banners, a lower one waits behind a higher one.
- `easy_alerts.close` also closes an ordinary banner (with its id, or any without one).
- Easy Alert Card **v2026.12.10.83**.

## v2026.12.10.18

- **Animated banner designs** in the banner library: 78 designs in families (security, power and devices, appliances, levels) and a plain **Soft** look, each with its own MDI icon, colour and movement (the icon, a glow, a soft halo, and effects across the banner: water, frost, sprinklers, light sweeps, flowing colour…). The Banners tab shows them all moving; pick one to make a banner.
- A banner's **Design**, **Animate** (the first 2 seconds by default, always, or off) and **Flow** (left to right by default, or right to left). Reduced motion on a device: no movement. Level designs colour themselves by the value (an alert's entity, or `value:`). `easy_alerts.show` takes `design`, `animate`, `flow` and `value`.
- **An alert's own settings win over its banner's:** its words, icon and priority; the banner fills in the rest. Before, a library banner's icon replaced the alert's.
- New banners start with the Soft design; banners you already have keep their look.
- The designs load only the first time one is shown (a separate file, 82 KB).
- Easy Alert Card **v2026.12.10.82**.

## v2026.12.09.17

- **Easy Alert Card uses the banner library:** the card's Banners page has a **Banner** picker (`overlay_banner`) for the look, place, size and timing of all its banners, and each alert in its list can pick its own (`banner`). The position, width, size, duration and edge settings now live in the library banner instead of the card.
- Existing looks move over: a profile's own banner look becomes a library banner by itself (named after the profile); a dashboard card with one shows it under "This card's own look", with **Move to the banner library**. Until then it keeps working as before.
- Every screen gets the library and its changes at once (any login).
- Easy Alert Card **v2026.12.09.81**.

## v2026.12.09.16

- **Banner library** (new **Banners** tab): every banner look (all 64 themes) drawn as screens show it; start from one, set the icon, badge, picture, size, position, width, priority, duration and tap, with a live preview, and save it under a name. **Show Preview** (this screen) and **Test Send** (every open screen).
- `easy_alerts.show` takes `banner: <name>` (with a `message`; anything else in the action wins) and `scale` (a larger banner for a TV or wall panel).
- Named popups that were only a banner moved to the library by themselves; `popup: <name>` still finds them. The Popups editor no longer offers Banner.
- Easy Alert Card **v2026.12.09.80**.

## v2026.12.09.15

- The Easy Alerts & Popups page's tabs (Popups, Profiles, Devices, Activity, Settings) are centred in the top bar, over the page's content, instead of at the far right. On a phone they stay on their own row under the title.

## v2026.12.06.14

- **Import from dashboards** (Profiles tab): turns the Easy Alert Cards that have their own settings into profiles. It starts as a dry run listing each card, where it is and the profile it would become (cards with the same settings share one); nothing changes until you press Import. Every dashboard it changes is backed up to `easy_alerts_backups/` first, each card keeps its place on the dashboard, and **Put these dashboards back** undoes it.
- **"Already shown" is shared:** a Home Assistant notification shown as a banner on one screen is remembered by the integration, so a screen opened later (or reloaded) doesn't show it again. Screens that are open when it arrives all still show it.
- Easy Alert Card **v2026.12.06.79**.

## v2026.12.06.13

- **Profiles:** an Easy Alert Card's alerts, rule sets, themes and look, kept by the integration. Make and edit them on the Easy Alerts & Popups page → **Profiles**, with the card's own editor and a live preview. A card on any dashboard needs only `type: custom:easy-alert-card` and `profile: <name>`; every card using a profile follows its changes at once, on every screen and login, without a reload.
- The dashboard's card editor shows only a profile picker for a card with a profile (with a link to edit it), and a profile picker above the full editor for one without. **None** copies the profile's settings onto the card.
- Easy Alert Card's editor now also works on pages outside a dashboard.
- Easy Alert Card **v2026.12.06.78**.

## v2026.12.06.12

- **Faster pages:** Easy Alert Card is split in two. The part every page loads (popups, banners, the shared alert engine) is 237 KB instead of 716 KB. The alert-list card (482 KB) loads only on a dashboard that has the card, on a dashboard being edited, or in a popup that holds one. Nothing to change: `custom:easy-alert-card` and its settings stay the same.
- Easy Alert Card **v2026.12.06.77**.

## v2026.12.06.11

- **Toasts and corners** (`easy_alerts.show`): `position` can be a corner (`top-left`, `top-right`, `bottom-left`, `bottom-right`) as well as top, centre or bottom, for banners and popups; `margin` sets the space from the edge; `modal: false` shows a popup without a backdrop, so the page underneath stays usable; a banner's `width` (px) makes it a toast.
- **`section:`** shows one section of a sections view, found by its heading, so one hidden view can hold every popup. The popup is titled with the heading, and each section is snoozed on its own.
- **Banners:** `image:` (an address, or an entity's picture such as a poster or a snapshot), an icon that's a picture (a source's logo), and `tap:` to open a page (also a popup's title bar).
- **A critical banner shows over an open popup at once**; other banners still wait for the popup to close.
- **Popup history:** the Activity tab's history (sends, closes, snoozes; the last 300) is now kept across restarts, with a Clear button.
- The admin page's popup editor has a **Placement** group (position, edge margin, width, backdrop, tap opens) and the section, icon and image fields.
- Bundles Easy Alert Card **v2026.12.06.76**.

## v2026.12.05.10

- **Renamed: Easy Alert Popups is now Easy Alerts & Popups (Ltek)**, domain `easy_alerts`: actions `easy_alerts.show` / `.close`, event `easy_alerts_closed`, the page at `/easy-alerts`. To Home Assistant it's a new integration: add **Easy Alerts & Popups** once after updating (README, "Updating from Easy Alert Popups"). It imports your popups, device names, snoozes and settings, removes the old entry, and Repairs says to restart once.
- The old names keep working for now: `easy_alert_popups.show` / `.close` (Repairs reminds you to update), the `easy_alert_popups_closed` event (fired too), and screens still running the old card (they reload once onto the new one).
- Bundles Easy Alert Card **v2026.12.05.75** (uses the new name, and falls back to the old one).

## v2026.12.04.9

- **Its own icon** in Settings → Devices & services and on the integration's page (`brand/icon.png`, `icon@2x.png`), and at the top of the README. The full-size artwork is in `logos/` (not installed with the integration).

## v2026.12.01.8

- **Fixed: popups stopped reaching a screen left open across a Home Assistant restart** (a wall tablet). Bundles Easy Alert Card v2026.12.01.74, which subscribes again on every reconnect and keeps trying while the integration is still loading.
- **Fixed: the card could fail to load on screens** when Home Assistant didn't serve `/local` (no `www` folder when it started): the card's address is `/local` only when it's really served, else the integration's own.
- **Admin page:** Save, Show Preview, Test Send, Duplicate and Delete in one row at the top of the editor; Save is in the accent colour while there's something to save, then a green "Saved"; the settings are in groups with dividers (What it shows, Behaviour, Who gets it, Size and screen, In an automation) and the design-guide colours and type; delete and forget are trash icons that turn red on hover; the footer has Star and Report an issue. "▶ Here" is now **Show Preview** and "Send" **Test Send**. A picked view closes its list.
- **Hide the header** (`hide_title`): a popup with no title bar.

## v2026.12.01.7

- **An admin page for everything:** **Easy Alert Popups** in the sidebar, also behind the integration's **Configure** (⚙) and at `/easy-alert-popups`; admins only. **Popups**: list with ▶ Here / Send / Edit; the editor picks a dashboard view from a searchable list of your dashboards (or cards as YAML, or a banner), picks logins, devices and phones from searchable lists, the phones' camera from your cameras, and shows a live preview and the automation code. **Devices**: name, rename, test, forget. **Activity**: what's snoozed (Unsnooze) and recent sends and closes. **Settings**: show or hide the sidebar item, defaults for every popup (closes after, snooze, priority), the card copy in use.
- Unnamed devices are targeted by their id, so two devices that both call themselves "Chrome Linux" aren't mixed up.

## v2026.11.30.6

- Bundles Easy Alert Card **v2026.12.01.73**: a popup sent again within 10 seconds of closing it shows again.

## v2026.11.30.5

- **Popups defined once:** Configure → **Popups** → ➕ New popup (a view, cards or a message, plus title, priority, duration, snooze, close everywhere, users, devices, phones, size). Automations send it with `popup: doorbell`; anything else in the action overrides the saved setting. **Show it now** tests it. Configure is now a menu: **Devices** and **Popups**.
- **Easy Alert Card snoozes and dismissals are shared** with every screen and login (the card's own sync only reached admins); a page that opens gets the current state.
- Bundles Easy Alert Card **v2026.11.30.72** (Banners and Popups are now separate pages in its editor).

## v2026.11.30.4

- **Name devices in Settings:** Settings → Devices & services → Easy Alert Popups → Configure lists every device that has connected; name one there and `devices:` reaches it. Kiosk tablets need nothing on the tablet.
- **The newer card wins, and stays up to date like Plex Center:** the card and editor are served with no-cache and an ETag, copied to `/local` for HA's start, and the resource URL carries the build; after a HACS update without a restart the next page refreshes it, and an older page reloads once. A separately installed Easy Alert Card is used only when it's the same or newer; when it's older the bundled one is used and Settings → Repairs says so.
- **Says why a popup reached no screen:** the action's response has a `reason` (nobody open, that login not open now and when it was last seen, no device by that name).
- **`phones:`** sends a lock-screen notification with a camera snapshot to the phones listed; tapping it opens the view (`phone_image` picks the camera).
- **`easy_alert_popups_closed` event** (`popup_id`, `view`, `how`, `user`, `device`) and **`close_all`**: closed on one screen, closed on all.
- **`priority`** (`critical`, `warning`, `info`, `low`): a lower popup doesn't replace a higher one; it waits.
- **Snooze button** in the popup (`snooze`, 30 min by default): mutes that popup on every screen; `show` then answers `snoozed_until`.
- **`id`** names a popup, for snooze and for `close` of just that popup.
- **Camera shapes shared:** learned on one device, used by all.
- Bundles Easy Alert Card **v2026.11.30.70**.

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
