#!/usr/bin/env python3
"""Builds the animated-designs preview (Easy Alerts & Popups, roadmap "Banner library and Animated designs" step 3).

Our own designs and CSS, made to look like Anashost/HA-Animated-cards (CC BY-NC-SA 4.0: its code is not used here,
only the look): a large MDI icon shape that bleeds off the banner's top-left corner, a glow layer and a large soft
halo around it (blended so it lights the banner), filters on the icon (drop-shadow, brightness, hue), and effects on
the whole banner (liquid, frost, haze, light sweeps, rain, scan lines…). Calm when idle.

Controls: how long animations run (the first 2 seconds by default, always, or off), priority (how lively), light /
dark. Icons come from the Material Design Icons web font (the same icons Home Assistant uses).

    python3 tools/designs/make_preview.py            → tools/designs/preview.html
"""

from __future__ import annotations

import html
import re
from pathlib import Path

OUT = Path(__file__).with_name("preview.html")
MDI_CSS = "https://cdn.jsdelivr.net/npm/@mdi/font@7.4.47/css/materialdesignicons.min.css"

RED, ORANGE, DORANGE, AMBER, YELLOW = "244,67,54", "255,152,0", "255,87,34", "255,193,7", "255,235,59"
GREEN, LGREEN, TEAL, CYAN, LBLUE = "76,175,80", "139,195,74", "0,150,136", "0,188,212", "3,169,244"
BLUE, INDIGO, PURPLE, DPURPLE, PINK = "33,150,243", "63,81,181", "156,39,176", "103,58,183", "233,30,99"
BROWN, GREY, WHITE = "121,85,72", "158,158,158", "230,236,240"

T_C = [(16, "Cold", BLUE), (19, "Cool", CYAN), (24, "Comfortable", GREEN), (27, "Warm", ORANGE), (99, "Hot", RED)]
T_F = [(61, "Cold", BLUE), (66, "Cool", CYAN), (75, "Comfortable", GREEN), (81, "Warm", ORANGE), (999, "Hot", RED)]
HUM = [(30, "Dry", AMBER), (60, "Comfortable", GREEN), (70, "Humid", CYAN), (100, "Wet", BLUE)]
AQ_US = [(50, "Good", GREEN), (100, "Moderate", YELLOW), (150, "Sensitive", ORANGE), (200, "Unhealthy", RED),
         (300, "Very unhealthy", PURPLE), (999, "Hazardous", "136,14,79")]
AQ_EU = [(20, "Good", GREEN), (40, "Fair", LGREEN), (50, "Moderate", YELLOW), (100, "Poor", ORANGE),
         (150, "Very poor", RED), (999, "Extremely poor", PURPLE)]
AQ_HOME = [(1, "Excellent", GREEN), (2, "Good", LGREEN), (3, "Fair", YELLOW), (4, "Poor", ORANGE), (9, "Bad", RED)]
LUX = [(10, "Dark", INDIGO), (100, "Dim", DPURPLE), (500, "Comfortable", YELLOW), (2000, "Bright", AMBER), (9e9, "Sunlight", ORANGE)]
POLLEN = [(1, "Low", GREEN), (2, "Moderate", YELLOW), (3, "High", ORANGE), (9, "Very high", RED)]
CO2 = [(600, "Fresh", GREEN), (1000, "OK", LGREEN), (1500, "Stuffy", AMBER), (2500, "High", ORANGE), (9e9, "Ventilate now", RED)]
VOC = [(220, "Good", GREEN), (660, "Moderate", YELLOW), (2200, "High", ORANGE), (9e9, "Bad", RED)]
PRES = [(990, "Low (rain)", BLUE), (1010, "Normal", GREEN), (1025, "High (fair)", AMBER), (9e9, "Very high", ORANGE)]
BOIL_C = [(30, "Cold", BLUE), (45, "Warm", AMBER), (99, "Hot", RED)]
BOIL_F = [(86, "Cold", BLUE), (113, "Warm", AMBER), (999, "Hot", RED)]

# Recipes: what moves in a design. Parts: sh = the icon shape, g = glow (8 px out), h = halo (22 px out, lights the
# banner), ic = the icon itself, cf = the whole banner. (keyframes, seconds[, extra CSS for that part])
R: dict[str, dict[str, tuple]] = {
    "ring":        {"sh": ("k-swing", .9), "g": ("g-ring", .9), "h": ("h-ripple", 1.8), "ic": ("i-glow", .9)},
    "siren":       {"sh": ("k-pulse", .6), "g": ("g-police", .6, "steps(1)"), "h": ("h-police", .6, "steps(1)"), "cf": ("c-police", .6, "steps(1)")},
    "siren-ring":  {"sh": ("k-pop", .9), "g": ("g-ring", .9), "h": ("h-breathe", 1.8), "cf": ("c-flash", .9)},
    "shield":      {"sh": ("k-breathe", 2.6), "g": ("g-pulse", 2.6), "h": ("h-breathe", 3.2), "cf": ("c-flowgrad", 4, "linear")},
    "lock":        {"sh": ("k-shake", 1.2), "g": ("g-pulse", 1.2), "h": ("h-ripple", 2.4), "ic": ("i-glow", 1.2)},
    "door":        {"sh": ("k-door", 2), "g": ("g-pulse", 2), "h": ("h-stream", 2), "cf": ("c-shoot", 3)},
    "garage":      {"g": ("g-pulse", 2), "cf": ("c-stripes", 1.2, "linear")},
    "garage-lift": {"sh": ("k-pulse", 1.6), "h": ("h-up", 1.6), "cf": ("c-flowgrad", 3, "linear"), "g": ("g-pulse", 1.6)},
    "motion":      {"sh": ("k-pulse", 1.6), "g": ("g-ring", 1.6), "h": ("h-ripple", 1.6), "ic": ("i-glow", 1.6)},
    "radar":       {"h": ("h-sweep", 1.6, "linear"), "g": ("g-pulse", 1.6), "ic": ("i-glow", 1.6)},
    "sweep":       {"sh": ("k-walk", .8), "g": ("g-pulse", 1.4), "cf": ("c-shoot", 1.4)},
    "buzz":        {"sh": ("k-buzz", .16), "g": ("g-strobe", .5), "h": ("h-stream", .9)},
    "drip":        {"g": ("g-ring", 1.2), "h": ("h-breathe", 2.4), "dp": "leak"},
    "flood":       {"sh": ("k-pulse", 2), "h": ("h-breathe", 2.4), "cf": ("c-wave", 1, "linear")},
    "mail":        {"sh": ("k-pop", 1.6), "g": ("g-ring", 1.6), "ic": ("i-glow", 1.6)},
    "current":     {"g": ("g-pulse", .9), "h": ("h-stream", 1.4), "cf": ("c-flowgrad", 2, "linear"), "ic": ("i-glow", .9)},
    "power-pulse": {"sh": ("k-pulse", 1), "g": ("g-pulse", 1), "h": ("h-breathe", 2)},
    "plug-glow":   {"g": ("g-pulse", 2.4), "h": ("h-breathe", 3), "ic": ("i-glow", 2.4)},
    "battery":     {"sh": ("k-pulse", 1.6), "g": ("g-pulse", 1.6), "ic": ("i-glow", 1.6), "cf": ("c-shoot", 2.4)},
    "charge":      {"g": ("g-pulse", 1.6), "ic": ("i-glow", 1.6), "cf": ("c-wave", 2.6, "linear")},
    "solar":       {"h": ("h-rays", 10, "linear"), "g": ("g-pulse", 2.4), "cf": ("c-flowgrad", 5, "linear"), "ic": ("i-glow", 2.4)},
    "spin":        {"sh": ("k-spin", 1.2, "linear"), "g": ("g-pulse", 1.2)},
    "spin-fast":   {"sh": ("k-spin", .45, "linear"), "g": ("g-ring", 1.4), "h": ("h-stream", 1.6), "ic": ("i-glow", .45)},
    "breeze":      {"sh": ("k-rock", 2.2), "h": ("h-stream", 1.6), "g": ("g-pulse", 2.2), "cf": ("c-air", 2, "linear")},
    "heat":        {"sh": ("k-breathe", 1.6), "g": ("g-warm", 1.6), "h": ("h-up", 1.6), "cf": ("c-haze", 4)},
    "radiant":     {"sh": ("k-pulse", 1.8), "g": ("g-warm", 1.8), "h": ("h-breathe", 2.4), "cf": ("c-haze", 5)},
    "fire-embers": {"sh": ("k-flick", 1.2), "g": ("g-warm", 1.6), "h": ("h-up", 2.4), "ic": ("i-flick", .9), "cf": ("c-blaze", 2.2), "dp": "embers"},
    "fire-inferno": {"sh": ("k-flick", .8), "g": ("g-warm", 1), "h": ("h-up", 1.4), "ic": ("i-flick", .6), "cf": ("c-inferno", 1.4), "dp": "embers-fast"},
    "fire-sparks": {"sh": ("k-flick", 1), "g": ("g-warm", 1.2), "h": ("h-breathe", 2), "ic": ("i-flick", .8), "dp": "sparks"},
    "caution":     {"g": ("g-pulse", 2.4), "h": ("h-breathe", 3), "cf": ("c-scanv", 2.4)},
    "flame":       {"sh": ("k-flick", 1.2), "g": ("g-warm", 1.6), "h": ("h-up", 2.4), "ic": ("i-flick", .9)},
    "lamp":        {"g": ("g-pulse", 3), "h": ("h-breathe", 3), "ic": ("i-glow", 3)},
    "lamp-sweep":  {"g": ("g-pulse", 2.6), "cf": ("c-cone", 2.6), "ic": ("i-glow", 2.6)},
    "rgb":         {"h": ("h-rgb", 3, "linear"), "g": ("g-pulse", 1.5), "ic": ("i-hue", 3, "linear")},
    "rgb-wave":    {"sh": ("k-pulse", 1.2), "h": ("h-rgb", 3, "linear"), "cf": ("c-hue", 4, "linear"), "ic": ("i-hue", 4, "linear")},
    "beam":        {"g": ("g-pulse", 2), "ic": ("i-glow", 2), "cf": ("c-beam", 2)},
    "screen":      {"g": ("g-tv", 3), "h": ("h-tv", 3), "cf": ("c-tv", 3)},
    "scanline":    {"g": ("g-pulse", 1.6), "cf": ("c-scan", 1.6, "linear")},
    "equalizer":   {"sh": ("k-pulse", .5), "h": ("h-ripple", 1), "cf": ("c-eq", .6)},
    "signal":      {"g": ("g-ring", 1.4), "h": ("h-ripple", 1.4), "ic": ("i-blink", 1.4)},
    "controller":  {"sh": ("k-buzz", .3), "g": ("g-pulse", 1.5), "h": ("h-rgb", 3, "linear"), "cf": ("c-shoot", 2.4)},
    "joycon":      {"g": ("g-police", 1, "steps(1)"), "h": ("h-police", 1, "steps(1)")},
    "rig":         {"h": ("h-rgb", 2.5, "linear"), "g": ("g-rainbow", 2.5, "linear"), "cf": ("c-hue", 6, "linear")},
    "hdd":         {"g": ("g-pulse", 3), "cf": ("c-leds", 1.3, "steps(1)"), "ic": ("i-glow", 3)},
    "server":      {"g": ("g-pulse", 2), "cf": ("c-leds", .8, "steps(1)"), "h": ("h-breathe", 3)},
    "pixels":      {"g": ("g-pulse", 2), "cf": ("c-pixels", 1.6, "steps(16)"), "ic": ("i-glow", 2)},
    "drum":        {"sh": ("k-wobble", .7), "g": ("g-pulse", 1.4), "h": ("h-breathe", 2.8), "cf": ("c-wave", 1.4, "linear")},
    "bubbles":     {"g": ("g-pulse", 1.6), "cf": ("c-bubbles", 2.4, "linear"), "ic": ("i-glow", 1.6)},
    "drum-fast":   {"sh": ("k-buzz", .12), "g": ("g-ring", 1.2), "h": ("h-stream", 1.2), "cf": ("c-wave", .6, "linear")},
    "swash":       {"g": ("g-pulse", 2.2), "cf": ("c-swash", 1.1), "ic": ("i-glow", 2.2)},
    "steam":       {"sh": ("k-buzz", .35), "h": ("h-steam", 1.8), "cf": ("c-steam", 2.4, "linear"), "g": ("g-warm", 1.8)},
    "frost":       {"g": ("g-pulse", 2.4), "ic": ("i-glow", 2.4), "cf": ("c-frost", 2.4), "h": ("h-breathe", 3)},
    "frost-glass": {"g": ("g-pulse", 3), "cf": ("c-frost", 3), "h": ("h-breathe", 3.6)},
    "orbit":       {"sh": ("k-roam", 3, "linear"), "g": ("g-pulse", 1.5), "cf": ("c-path", 3, "linear")},
    "printhead":   {"sh": ("k-slide", .9), "g": ("g-pulse", 1.8), "cf": ("c-build", 4, "steps(8)")},
    "layers":      {"g": ("g-pulse", 2.2), "cf": ("c-build", 2.2, "steps(6)"), "h": ("h-breathe", 2.2)},
    "paper":       {"sh": ("k-buzz", .2), "g": ("g-pulse", 1.2), "cf": ("c-paper", 1.2)},
    "ink":         {"g": ("g-strobe", .9), "ic": ("i-blink", .9)},
    "ink-drop":    {"g": ("g-pulse", 1.2), "ic": ("i-glow", 1.2), "dp": "ink"},
    "pump":        {"sh": ("k-spin", 1.1, "linear"), "g": ("g-ring", .9), "h": ("h-ripple", 1.8)},
    "wash-drum":   {"sh": ("k-pulse", 1.8), "g": ("g-ultra", 1.8), "h": ("h-drum", .6, "cubic-bezier(.4,0,.2,1)")},
    "laser":       {"sh": ("k-buzz", .25), "g": ("g-pulse", 1.6), "ic": ("i-glow", 1.6), "cf": ("c-laser", 2.5)},
    "plug-arcs":   {"sh": ("k-plug", 1.2), "g": ("g-ultra", 1.8), "h": ("h-arcs", 1.2, "linear")},
    "alarm-armed": {"g": ("g-sonar", 2, "ease-out"), "h": ("h-radar", 2, "linear"), "ic": ("i-breathe", 2), "cf": ("c-fill", 2)},
    "alarm-disarmed": {"sh": ("k-bob", 3), "h": ("h-sheen", 3), "ic": ("i-breathe", 3), "cf": ("c-fill", 4)},
    "alarm-triggered": {"g": ("g-sonar", .5, "linear"), "h": ("h-panic", .5, "steps(2)"), "ic": ("i-shake", .1, "linear"), "cf": ("c-fill", .5)},
    "alarm-pending": {"g": ("g-arming", 1), "ic": ("i-breathe", 2), "cf": ("c-fill", 2)},
    "water-plant": {"g": ("g-pulse", 2.4), "h": ("h-breathe", 2.4), "dp": "water"},
    "radiate":     {"sh": ("k-pulse", 1.8), "g": ("g-pulse", 1.8), "ic": ("i-glow", 1.8), "cf": ("c-radiate", 1.8, "ease-out")},
    "spray":       {"sh": ("k-rock", 2.4), "h": ("h-breathe", 2.4), "dp": "spray"},
    "spray-corner": {"sh": ("k-rock", 1.6), "g": ("g-pulse", 1.6), "dp": "fan"},
    "airflow":     {"sh": ("k-breathe", 3), "h": ("h-up", 1.6), "cf": ("c-air", 1.6, "linear")},
    "shade":       {"g": ("g-pulse", 2.4), "cf": ("c-shade", 2.4)},
    "curtain":     {"g": ("g-pulse", 2.4), "cf": ("c-curtain", 2.4)},
    "window":      {"sh": ("k-window", 2.2), "g": ("g-pulse", 2.2), "h": ("h-stream", 2.2), "cf": ("c-shoot", 3.2)},
    "window-tilt": {"sh": ("k-tilt", 2.4), "g": ("g-pulse", 2.4), "h": ("h-breathe", 3), "cf": ("c-flowgrad", 4, "linear")},
    "level":       {"sh": ("k-breathe", 2.4), "g": ("g-pulse", 2.2), "h": ("h-breathe", 2.8)},
    "level-wave":  {"g": ("g-pulse", 2.2), "h": ("h-breathe", 2.8), "cf": ("c-wave", 4, "linear")},
    "level-haze":  {"sh": ("k-breathe", 3), "g": ("g-pulse", 2.6), "h": ("h-breathe", 3.2), "cf": ("c-haze", 4)},
    "level-rise":  {"g": ("g-pulse", 2), "h": ("h-up", 2), "cf": ("c-haze", 4)},
    "level-rays":  {"h": ("h-rays", 12, "linear"), "g": ("g-pulse", 2.4), "ic": ("i-glow", 2.4)},
    "pollen":      {"g": ("g-pulse", 2.2), "h": ("h-breathe", 2.6), "cf": ("c-pollen", 4, "linear")},
    "boil":        {"g": ("g-warm", 1.4), "h": ("h-up", 1.8), "cf": ("c-bubbles", 1.6, "linear")},
    "tank":        {"g": ("g-pulse", 2.4), "cf": ("c-wave", 3.2, "linear"), "h": ("h-breathe", 3)},
}

# Droplets: (dx, up, fall, delay s, seconds). Each starts at the icon and flies dx right, up first, then falls.
DROPS = {
    # A sprinkler throws water out across the lawn (to the right of the icon), in arcs of different lengths
    "spray": [(dx, up, 52, i * .14, 1.3) for i, (dx, up) in enumerate([(70, 14), (120, 18), (170, 20), (220, 20), (95, 16), (145, 19), (195, 20), (245, 18), (60, 10), (270, 16)])],
    "fan":   [(dx, up, 56, i * .12, 1.1) for i, (dx, up) in enumerate([(50, 12), (80, 16), (110, 18), (140, 18), (170, 16), (65, 14), (125, 18), (155, 17), (95, 17)])],
    "leak":  [(0, 0, 58, 0, 1.2), (3, 0, 58, .6, 1.2)],
    # Watering: drops fall from above the icon onto it (up = where across, fall = how far down)
    "water": [(0, 28, 20, 0, 1.1), (0, 38, 22, .37, 1.1), (0, 47, 19, .73, 1.1), (0, 33, 21, .55, 1.1), (0, 43, 20, .18, 1.1)],
    # Embers (fire): (where along the banner, how high, drift, delay, seconds); they rise from the bottom and fade
    "embers": [(x, 60 + (i * 17) % 40, (-1) ** i * (6 + i % 9), round(i * .23, 2), round(2.2 + (i % 4) * .35, 2))
               for i, x in enumerate([30, 70, 110, 150, 200, 240, 290, 330, 370, 420, 460, 500, 90, 180, 270, 390])],
    "embers-fast": [(x, 70 + (i * 13) % 30, (-1) ** i * (8 + i % 7), round(i * .12, 2), round(1.3 + (i % 3) * .25, 2))
                    for i, x in enumerate([20, 50, 85, 120, 160, 195, 230, 270, 310, 345, 380, 420, 455, 490, 140, 300, 440, 65])],
    # Sparks: shot out from the icon in short arcs
    "sparks": [(dx, up, 30, round(i * .1, 2), 0.9) for i, (dx, up) in enumerate([(60, 22), (100, 30), (140, 26), (80, 34), (180, 24), (120, 36), (220, 20), (160, 32)])],
    "ink":   [(0, 0, 54, 0, 1.3), (-4, 0, 54, .65, 1.3)],
}

# (family, name, mdi icon, colour, recipe, message, second line, extra)
D = [
    ("Security", "Doorbell", "bell-ring", RED, "ring", "Someone is at the front door", "Front door · just now", None),
    ("Security", "Alarm", "alarm-light", PINK, "siren", "Alarm triggered", "Living room motion", None),
    ("Security", "Alarm (round)", "shield-alert", RED, "siren-ring", "Intruder alarm", "Back door opened while armed", None),
    ("Security", "Alarm panel", "shield-home", GREEN, "shield", "Alarm armed: away", "All doors closed", None),
    ("Security", "Alarm armed", "shield-lock", RED, "alarm-armed", "Alarm armed: away", "All doors closed", None),
    ("Security", "Alarm disarmed", "shield-off", GREEN, "alarm-disarmed", "Alarm disarmed", "Welcome home", None),
    ("Security", "Alarm triggered", "shield-alert", DORANGE, "alarm-triggered", "Alarm triggered", "Back door", None),
    ("Security", "Alarm arming", "shield-sync", ORANGE, "alarm-pending", "Alarm arming", "Leave within 60 s", None),
    ("Security", "Lock", "lock-open-variant", RED, "lock", "Front door unlocked", "By keypad · 2 min ago", None),
    ("Security", "Open door", "door-open", ORANGE, "door", "Patio door is open", "Open for 5 min", None),
    ("Security", "Garage door", "garage-open", ORANGE, "garage", "Garage door is opening", "Left door", None),
    ("Security", "Garage door (lift)", "garage-alert", AMBER, "garage-lift", "Garage door open", "Since 21:40", None),
    ("Security", "Motion", "motion-sensor", GREY, "motion", "Motion in the hallway", "Just now", None),
    ("Security", "Motion sensor", "radar", RED, "radar", "Driveway motion", "Camera 2", None),
    ("Security", "Motion sensor (sweep)", "walk", TEAL, "sweep", "Someone in the garden", "Back yard", None),
    ("Security", "Vibration", "vibrate", RED, "buzz", "Vibration on the window", "Office window", None),
    ("Security", "Water leak", "pipe-leak", BLUE, "drip", "Water leak under the sink", "Kitchen", None),
    ("Security", "Water leak (flood)", "water-alert", BLUE, "flood", "Water on the floor", "Laundry room", ("fill", 28)),
    ("Security", "Mailbox", "mailbox-up", ORANGE, "mail", "The post has arrived", "Mailbox opened 10:42", None),
    ("Power and devices", "Smart plug", "power-plug", GREEN, "current", "Heater plug is on", "1,240 W", None),
    ("Power and devices", "Smart plug (pulse)", "power-socket-eu", GREEN, "power-pulse", "Coffee machine on", "860 W", None),
    ("Power and devices", "Smart plug (arcs)", "power-socket-eu", GREEN, "plug-arcs", "Kettle plug is on", "2,100 W", None),
    ("Power and devices", "Plug", "power-socket-eu", LGREEN, "plug-glow", "Charger plugged in", "12 W", None),
    ("Power and devices", "Charger", "ev-station", GREEN, "charge", "Car is charging", "64 % · 7.2 kW", ("fill", 64)),
    ("Power and devices", "Solar panels", "solar-power-variant", AMBER, "solar", "Solar is producing", "4.6 kW", None),
    ("Power and devices", "Fan", "fan", BLUE, "spin", "Bedroom fan is on", "Speed 2", None),
    ("Power and devices", "Fan (turbo)", "fan", CYAN, "spin-fast", "Fan on high", "Speed 4", None),
    ("Power and devices", "Fan (breeze)", "ceiling-fan", TEAL, "breeze", "Ceiling fan on", "Low", None),
    ("Power and devices", "Heater", "heat-wave", DORANGE, "heat", "Heater is on", "Office · 21 °C", None),
    ("Power and devices", "Heater (radiant)", "radiator", AMBER, "radiant", "Radiator heating", "Bathroom", None),
    ("Power and devices", "Fireplace", "fire", DORANGE, "flame", "Fireplace is lit", "Living room", None),
    ("Power and devices", "Lamp", "lamp", YELLOW, "lamp", "Porch light left on", "Since 06:00", None),
    ("Power and devices", "Lamp (sweep)", "floor-lamp", AMBER, "lamp-sweep", "Reading lamp on", "Living room", None),
    ("Power and devices", "LED strip", "led-strip-variant", BLUE, "rgb", "LED strip is on", "Rainbow", None),
    ("Power and devices", "RGB lights", "led-on", PURPLE, "rgb-wave", "Party lights on", "Colour loop", None),
    ("Power and devices", "Projector", "projector", PURPLE, "beam", "Projector is on", "Theater · HDMI 1", None),
    ("Power and devices", "TV", "television", BLUE, "screen", "TV is on", "Living room", None),
    ("Power and devices", "TV (scan)", "television-play", CYAN, "scanline", "Android TV playing", "Plex", None),
    ("Power and devices", "Speaker", "speaker", PURPLE, "equalizer", "Speaker playing", "Kitchen · Radio", None),
    ("Power and devices", "Router", "router-wireless", BLUE, "signal", "Internet is down", "Router offline 3 min", None),
    ("Power and devices", "Console", "controller", PURPLE, "controller", "PlayStation is on", "Den", None),
    ("Power and devices", "Game handheld", "nintendo-switch", RED, "joycon", "Switch is on", "Docked", None),
    ("Power and devices", "Gaming PC", "desktop-tower", PINK, "rig", "Gaming PC is on", "GPU 71 °C", None),
    ("Power and devices", "PC", "desktop-classic", BLUE, "hdd", "Office PC is on", "CPU 24 %", None),
    ("Power and devices", "Home server", "server-network", GREEN, "server", "Server backup running", "38 % done", None),
    ("Power and devices", "LED clock", "clock-digital", CYAN, "pixels", "Clock shows a message", "Bin day tomorrow", None),
    ("Appliances", "Washing machine", "washing-machine", BLUE, "drum", "Washer running", "Rinse", ("progress", 62, "32 min left")),
    ("Appliances", "Washing machine (bubbles)", "washing-machine", CYAN, "bubbles", "The washer is done", "Cotton 40°", None),
    ("Appliances", "Washing machine (drum)", "washing-machine", BLUE, "wash-drum", "Washer running", "Cotton 40°", None),
    ("Appliances", "Washing machine (spin)", "washing-machine", BLUE, "drum-fast", "Washer spinning", "1,400 rpm", ("progress", 88, "6 min left")),
    ("Appliances", "Dishwasher", "dishwasher", TEAL, "swash", "Dishwasher running", "Eco", ("progress", 40, "1 h 10 min left")),
    ("Appliances", "Kettle", "kettle-steam", BROWN, "steam", "Kettle boiled", "100 °C", None),
    ("Appliances", "Fridge", "fridge-industrial", CYAN, "frost", "Freezer door open", "−14 °C and rising", None),
    ("Appliances", "Fridge (frosted)", "fridge-industrial-alert", LBLUE, "frost-glass", "Fridge too warm", "7 °C", None),
    ("Appliances", "Vacuum", "robot-vacuum", BLUE, "orbit", "Robot is cleaning", "Kitchen · 12 m²", None),
    ("Appliances", "3D printer", "printer-3d-nozzle", PURPLE, "printhead", "Print running", "Layer 112 of 300", ("progress", 37, "2 h 4 min left")),
    ("Appliances", "3D printer (layers)", "printer-3d", PURPLE, "layers", "Print finished", "Benchy · 1 h 12 min", None),
    ("Appliances", "Printer", "printer", AMBER, "paper", "Printing", "3 of 12 pages", None),
    ("Appliances", "Printer (scan)", "printer", BLUE, "laser", "Printing", "Page 2 of 5", None),
    ("Appliances", "Printer ink (colours)", "printer-alert", PINK, "ink", "Ink is low", "Cyan 8 %", ("bars", [8, 54, 71, 33])),
    ("Appliances", "Printer ink (drops)", "water", PURPLE, "ink-drop", "Order ink", "Magenta 5 %", ("bars", [62, 5, 48, 70])),
    ("Appliances", "Printer ink (black)", "printer", "96,108,120", "ink", "Black ink low", "11 %", ("bars", [11])),
    ("Appliances", "Water pump", "pump", BLUE, "pump", "Pump running", "Well · 2.1 bar", None),
    ("Appliances", "Sprinkler", "sprinkler-variant", BLUE, "spray", "Sprinklers on", "Front lawn · 8 min", None),
    ("Appliances", "Sprinkler (corner)", "sprinkler", TEAL, "spray-corner", "Watering", "Back garden", None),
    ("Appliances", "Air purifier", "air-purifier", LBLUE, "airflow", "Purifier on", "Auto · PM2.5 12", None),
    ("Appliances", "Roller shade", "roller-shade", AMBER, "shade", "Shades closing", "Bedroom", None),
    ("Appliances", "Curtains", "curtains", PURPLE, "curtain", "Curtains opening", "Living room", None),
    ("Levels", "Temperature (°C)", "thermometer", None, "level", "Living room is warm", "", ("level", 26.4, "°C", T_C)),
    ("Levels", "Temperature (°F)", "thermometer", None, "level", "Living room is warm", "", ("level", 79, "°F", T_F)),
    ("Levels", "Humidity", "water-percent", None, "level-wave", "Bathroom is humid", "", ("level", 74, "%", HUM)),
    ("Levels", "Air quality (home)", "air-filter", None, "level-haze", "Air quality is poor", "", ("level", 4, "", AQ_HOME)),
    ("Levels", "Air quality (EU)", "air-filter", None, "level-haze", "Outdoor air is poor", "Amsterdam", ("level", 72, "AQI", AQ_EU)),
    ("Levels", "Air quality (US)", "air-filter", None, "level-haze", "Unhealthy for sensitive groups", "", ("level", 132, "AQI", AQ_US)),
    ("Levels", "CO₂", "molecule-co2", None, "level-rise", "Open a window", "Office", ("level", 1640, "ppm", CO2)),
    ("Levels", "VOC", "air-filter", None, "level-haze", "VOCs are high", "Workshop", ("level", 900, "ppb", VOC)),
    ("Levels", "Pressure", "gauge", None, "level", "Pressure falling", "Rain likely", ("level", 986, "mbar", PRES)),
    ("Levels", "Light (lux)", "weather-night", None, "level-rays", "It's getting dark", "Living room", ("level", 42, "lx", LUX)),
    ("Levels", "Pollen: grass", "grass", None, "pollen", "Grass pollen high", "Today", ("level", 3, "", POLLEN)),
    ("Levels", "Pollen: trees", "forest", None, "pollen", "Tree pollen moderate", "Today", ("level", 2, "", POLLEN)),
    ("Levels", "Pollen: weeds", "flower-pollen", None, "pollen", "Weed pollen low", "Today", ("level", 1, "", POLLEN)),
    ("Levels", "Water boiler (°C)", "water-boiler", None, "boil", "Hot water ready", "Boiler", ("level", 58, "°C", BOIL_C)),
    ("Levels", "Water boiler (°F)", "water-boiler", None, "boil", "Hot water ready", "Boiler", ("level", 136, "°F", BOIL_F)),
    ("Levels", "Water tank", "water", BLUE, "tank", "Rain tank is low", "18 %", ("fill", 18)),
    ("Levels", "Fuel tank", "barrel", AMBER, "tank", "Heating oil low", "22 %", ("fill", 22)),
    # ── a modern counterpart for every classic look (2026.12.12) ──
    ("Security", "Window", "window-open-variant", "128,216,255", "window", "Bedroom window is open", "Open for 10 min", None),
    ("Security", "Window (tilt)", "window-open", CYAN, "window-tilt", "Bathroom window tilted", "Since 08:15", None),
    ("Security", "Window (slide)", "window-shutter-open", TEAL, "printhead", "Sliding window open", "Kitchen", None),
    ("Security", "Fire", "fire-alert", RED, "fire-embers", "Fire detected", "Kitchen smoke alarm", None),
    ("Security", "Fire (inferno)", "fire", DORANGE, "fire-inferno", "Fire in the garage", "Heat sensor 68 °C", None),
    ("Security", "Fire (sparks)", "fire-alert", ORANGE, "fire-sparks", "Fire detected", "Workshop", None),
    ("Security", "Fire (flame)", "fire", RED, "flame", "Fire detected", "Kitchen", None),
    ("Security", "Smoke", "smoke-detector-variant-alert", GREY, "steam", "Smoke detected", "Hallway", None),
    ("Security", "Intruder", "account-alert", RED, "siren-ring", "Intruder detected", "Back garden camera", None),
    ("Alerts", "Emergency", "alarm-light", RED, "siren-ring", "Emergency", "Panic button pressed", None),
    ("Alerts", "Warning", "alert", ORANGE, "buzz", "Something needs attention", "Garage", None),
    ("Alerts", "Caution", "alert-octagon", YELLOW, "caution", "Caution", "Wet floor", None),
    ("Alerts", "Nuclear", "radioactive", AMBER, "radiate", "Radiation warning", "Radon above limit", None),
    ("Alerts", "Toxic", "skull-crossbones", LGREEN, "bubbles", "Toxic gas detected", "Garage", None),
    ("Alerts", "Notification", "bell", BLUE, "motion", "New notification", "From your phone", None),
    ("Alerts", "Tip", "lightbulb-on", YELLOW, "lamp", "Tip of the day", "Close the blinds at noon", None),
    ("Alerts", "Success", "check-circle", GREEN, "shield", "All done", "Backup finished", None),
    ("Alerts", "Check", "check-decagram", GREEN, "power-pulse", "Everything is fine", "All sensors OK", None),
    ("Alerts", "Celebration", "party-popper", PINK, "rgb", "Happy birthday!", "Today", None),
    ("Alerts", "Update", "update", BLUE, "orbit", "Update available", "Home Assistant 2026.12", None),
    ("People", "Presence", "home-account", BLUE, "sweep", "Someone arrived home", "Front door", None),
    ("People", "Heartbeat", "heart-pulse", RED, "power-pulse", "Heart rate high", "Watch · 128 bpm", None),
    ("Power and devices", "Battery low", "battery-alert-variant-outline", AMBER, "battery", "Battery low", "Door sensor · 12 %", None),
    ("Power and devices", "Battery", "battery-charging-high", GREEN, "battery", "Battery charging", "Phone · 78 %", None),
    ("Power and devices", "Voltage", "flash-alert", YELLOW, "current", "Voltage spike", "Mains · 252 V", None),
    ("Power and devices", "Satellite", "satellite-uplink", BLUE, "signal", "Satellite link down", "Dish", None),
    ("Appliances", "Plant", "sprout", GREEN, "water-plant", "Plant needs water", "Monstera · 18 % moisture", None),
    ("Weather", "Lightning", "weather-lightning", PURPLE, "buzz", "Lightning nearby", "3 km away", None),
    ("Weather", "Storm", "weather-pouring", BLUE, "drip", "Heavy rain", "Next hour", None),
    ("Weather", "Wind", "weather-windy", LBLUE, "breeze", "Strong wind", "62 km/h gusts", None),
    ("Weather", "Cloudy", "weather-cloudy", LBLUE, "breeze", "Clouds rolling in", "Solar output dropping", None),
    ("Weather", "Frost", "snowflake-alert", LBLUE, "frost", "Frost tonight", "−3 °C", None),
    ("Weather", "Sunrise", "weather-sunset-up", AMBER, "solar", "Good morning", "Sunrise 07:42", None),
    ("Timers", "Countdown", "timer-outline", CYAN, "ring", "Oven timer", "Pizza", ("progress", 45, "6 min left")),
    ("Timers", "Hourglass", "timer-sand", AMBER, "steam", "Laundry timer", "Dryer", ("progress", 70, "12 min left")),
    ("Timers", "Timer (pulse)", "timer-alert-outline", RED, "power-pulse", "Timer done", "Tea", None),
    ("Timers", "Timer (ring)", "timer", CYAN, "motion", "Timer running", "Kitchen", ("progress", 30, "20 min left")),
    ("Style", "Neon", "lightning-bolt", PINK, "rgb-wave", "Neon", "Night mode", None),
    ("Style", "Glass", "cube-outline", LBLUE, "frost-glass", "Glass", "Calm", None),
    ("Style", "Matrix", "matrix", GREEN, "pixels", "Matrix", "System status", None),
    ("Style", "Retro", "television-classic", AMBER, "scanline", "Retro", "Now showing", None),
    ("Style", "Cyberpunk", "robot", PINK, "rgb", "Cyberpunk", "City lights", None),
    ("Style", "Vapor", "palm-tree", PURPLE, "rgb-wave", "Vapor", "Chill", None),
    ("Style", "Lava", "volcano", DORANGE, "heat", "Lava", "Warm", None),
    ("Style", "Aurora", "weather-night", TEAL, "rgb-wave", "Aurora", "Northern lights", None),
    ("Style", "Hologram", "hexagon-multiple", CYAN, "scanline", "Hologram", "Projection", None),
    ("Style", "Portal", "orbit", PURPLE, "orbit", "Portal", "Gateway", None),
    ("Style", "Nebula", "star-shooting", DPURPLE, "rgb-wave", "Nebula", "Deep space", None),
    ("Style", "Prism", "triangle-outline", PINK, "rgb", "Prism", "Spectrum", None),
    ("Style", "Arcade", "gamepad-variant", PURPLE, "controller", "Arcade", "Player 1", None),
    ("Style", "Diamond", "diamond-stone", CYAN, "shield", "Diamond", "Shine", None),
    ("Style", "Quantum", "atom", INDIGO, "orbit", "Quantum", "Entangled", None),
    ("Style", "Void", "circle-slice-8", DPURPLE, "orbit", "Void", "Signal lost", None),
    ("Style", "Minimal", "circle-small", GREY, "motion", "Minimal", "Quiet", None),
    ("Power and devices", "Music", "music", PURPLE, "equalizer", "Music playing", "Living room · Jazz", None),
    # ── the rest of the classic looks, by the same name (2026.12.12.35) ──
    ("Security", "Door", "door-open", ORANGE, "door", "Front door is open", "Open for 2 min", None),
    ("Security", "Radar", "radar", LGREEN, "radar", "Movement on the radar", "Driveway", None),
    ("Security", "Leak", "water-alert-outline", LBLUE, "drip", "Leak detected", "Bathroom", None),
    ("Security", "Flood", "home-flood", BLUE, "flood", "Flooding", "Basement", ("fill", 40)),
    ("Security", "Water", "water", CYAN, "ink-drop", "Water detected", "Under the dishwasher", None),
    ("Security", "Shield", "shield-check", GREEN, "shield", "Protected", "Alarm armed", None),
    ("Alerts", "Info", "information", LBLUE, "motion", "For your information", "Bins go out tonight", None),
    ("Alerts", "Tips", "lightbulb-on-outline", AMBER, "lamp-sweep", "Tip", "Lower the heating at night", None),
    ("Alerts", "Confetti", "party-popper", PURPLE, "rgb-wave", "Congratulations!", "Goal reached", None),
    ("Power and devices", "Power", "power", GREEN, "power-pulse", "Power is on", "Workshop", None),
    ("Power and devices", "Light", "lightbulb-on", YELLOW, "lamp", "Light left on", "Garage", None),
    ("Power and devices", "Volt", "lightning-bolt-circle", YELLOW, "buzz", "Power surge", "Mains", None),
    ("Power and devices", "Battery (3D)", "battery-30", AMBER, "battery", "Battery at 30 %", "Smoke alarm", None),
    ("Weather", "Cloud", "cloud", LBLUE, "breeze", "Overcast", "All day", None),
    ("Levels", "Temperature", "thermometer-alert", ORANGE, "heat", "Temperature alert", "Freezer", None),
    ("Style", "Ticker", "newspaper-variant-outline", BLUE, "scanline", "Ticker", "Latest news", None),
]

FAMILY_NOTE = {
    "Security": "The alert's icon moves, and its light rings, flashes or sweeps across the banner.",
    "Power and devices": "Something is on: spin, glow, flow, blink or beam.",
    "Appliances": "Running or done, with a progress bar where there is one.",
    "Levels": "The colour, glow and band follow the value: the colour comes from the band.",
    "Alerts": "General alerts: emergency, warning, notice, done. Modern takes on the classic alert looks.",
    "People": "People and health: arrivals, presence, heart rate.",
    "Weather": "Weather outside: storms, wind, frost, sunrise.",
    "Timers": "Timers and countdowns, with a bar for the time left.",
    "Style": "Pure looks with no subject: neon, glass, retro and more.",
}

CSS = r"""
* { box-sizing: border-box; }
body { margin: 0; font: 14px/1.4 Roboto, system-ui, -apple-system, "Segoe UI", sans-serif; background: #111315; color: #e8eaed; }
body.light { background: #eef0f3; color: #1f2328; }
.top { position: sticky; top: 0; z-index: 50; display: flex; flex-wrap: wrap; gap: 10px 18px; align-items: center;
  padding: 12px 18px; background: inherit; border-bottom: 1px solid rgba(128,128,128,.25); }
.top h1 { font-size: 17px; margin: 0 12px 0 0; font-weight: 500; }
.top label { display: flex; gap: 6px; align-items: center; font-size: 13px; opacity: .9; }
.top select, .top button { font: inherit; font-size: 13px; padding: 5px 10px; border-radius: 8px;
  border: 1px solid rgba(128,128,128,.4); background: transparent; color: inherit; cursor: pointer; }
.top button.go { background: #039be5; border-color: #039be5; color: #fff; }
.note { padding: 10px 18px 0; font-size: 12.5px; opacity: .7; max-width: 1100px; }
main { padding: 6px 18px 40px; }
h2 { font-size: 15px; margin: 26px 0 2px; color: #ffa726; font-weight: 500; }
.fam { font-size: 12.5px; opacity: .65; margin: 0 0 12px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(380px, 1fr)); gap: 16px; }
.cell { display: flex; flex-direction: column; gap: 6px; }
.cap { font-size: 11.5px; opacity: .55; padding-left: 4px; }
.cap code { font-size: 11px; }

/* ── The banner: a card, clipped to its rounded edge, with a large icon shape bleeding off its corner ── */
.bn { --c: 33,150,243; --i: 1; --sp: 1; position: relative; display: flex; align-items: center; gap: 12px;
  min-height: 92px; padding: 14px 16px 14px 86px; border-radius: 14px; overflow: hidden; isolation: isolate;
  clip-path: inset(0 round 14px); background: #1c1f23; color: #e8eaed; box-shadow: 0 8px 26px rgba(0,0,0,.4); cursor: pointer; }
body.light .bn { background: #fff; color: #1f2328; box-shadow: 0 4px 16px rgba(0,0,0,.1); }
.cf { position: absolute; inset: 0; z-index: 0; pointer-events: none; }
.sh { position: absolute; left: -6px; top: -6px; width: 88px; height: 88px; border-radius: 50%; z-index: 1;
  display: grid; place-items: center; background: rgba(var(--c), .2); transform-origin: 50% 50%; opacity: .85; }
.sh .g, .sh .h { position: absolute; border-radius: 50%; pointer-events: none; }
.sh .g { inset: -2px; box-shadow: 0 0 14px rgba(var(--c), .3); }
.sh .h { inset: -1px; mix-blend-mode: screen; }
body.light .sh .h { mix-blend-mode: multiply; opacity: .55; }
.ic { position: relative; z-index: 2; font-size: 46px; line-height: 1; color: rgb(var(--c)); margin: 0; width: 46px; height: 46px; display: grid; place-items: center; }
.tx { flex: 1; min-width: 0; position: relative; z-index: 2; }
.bd { font-size: 10px; letter-spacing: 1.2px; text-transform: uppercase; color: rgb(var(--c)); font-weight: 600; }
.ms { font-weight: 500; font-size: 15px; margin: 1px 0; }
.sc { font-size: 12px; opacity: .65; }
.x { opacity: .5; font-size: 16px; align-self: flex-start; position: relative; z-index: 2; }
.val { font-weight: 600; font-size: 22px; color: rgb(var(--c)); position: relative; z-index: 2; white-space: nowrap; }
.val small { font-size: 11px; font-weight: 600; opacity: .8; margin-left: 2px; }
.band { position: absolute; left: 0; right: 0; bottom: 0; height: 4px; display: flex; z-index: 2; }
.band i { flex: 1; opacity: .8; }
.band b { position: absolute; top: -3px; width: 10px; height: 10px; border-radius: 50%; background: #fff;
  box-shadow: 0 0 0 2px rgb(var(--c)), 0 0 8px rgb(var(--c)); transform: translateX(-50%); }
.prog { position: absolute; left: 0; bottom: 0; height: 4px; z-index: 2; background: rgb(var(--c)); box-shadow: 0 0 10px rgb(var(--c)); border-radius: 0 3px 3px 0; }
.prog-t { font-size: 11.5px; opacity: .75; white-space: nowrap; position: relative; z-index: 2; }
.bars { display: flex; gap: 5px; align-items: flex-end; height: 38px; position: relative; z-index: 2; }
.bars span { width: 10px; border-radius: 3px; background: currentColor; display: block; box-shadow: 0 0 6px currentColor; }
.bars span.low { animation: none; }
.run .bars span.low { animation: b-low calc(.9s / var(--sp)) ease-in-out infinite; }
@keyframes b-low { 50% { opacity: .25; } }
/* Liquid level for fill designs (static; the wave on top moves while running) */
.bn[data-fill] .cf { background: linear-gradient(0deg, rgba(var(--c), .32), rgba(var(--c), .14)) bottom / 100% var(--fill) no-repeat; }

/* ── Running: each part takes its keyframes and time from the recipe (below) ── */
.run .sh { opacity: 1; }
.run .sh, .run .g, .run .h, .run .ic, .run .cf, .run .cf::before, .run .cf::after { animation-iteration-count: infinite; }
@media (prefers-reduced-motion: reduce) { .bn * { animation: none !important; } }

/* Shape */
@keyframes k-spin { 0% { transform: rotate(0) scale(1); } 50% { transform: rotate(180deg) scale(calc(1 + .04 * var(--i))); } 100% { transform: rotate(360deg) scale(1); } }
@keyframes k-rock { 0%, 100% { transform: rotate(calc(-7deg * var(--i))); } 50% { transform: rotate(calc(7deg * var(--i))); } }
@keyframes k-swing { 0%, 100% { transform: rotate(0); } 12% { transform: rotate(calc(16deg * var(--i))) scale(1.05); } 28% { transform: rotate(calc(-14deg * var(--i))); } 44% { transform: rotate(calc(9deg * var(--i))); } 60% { transform: rotate(calc(-5deg * var(--i))); } 76% { transform: rotate(0) scale(1); } }
@keyframes k-shake { 0%, 100% { transform: translateX(0); } 15% { transform: translateX(calc(-4px * var(--i))) rotate(-5deg); } 30% { transform: translateX(calc(4px * var(--i))) rotate(5deg); } 45% { transform: translateX(calc(-3px * var(--i))); } 60% { transform: translateX(calc(2px * var(--i))); } 75% { transform: scale(calc(1 + .05 * var(--i))); } }
@keyframes k-buzz { 0%, 100% { transform: translate(0, 0); } 25% { transform: translate(calc(-2px * var(--i)), calc(1px * var(--i))); } 50% { transform: translate(calc(2px * var(--i)), calc(-1px * var(--i))); } 75% { transform: translate(calc(-1px * var(--i)), calc(-1px * var(--i))); } }
@keyframes k-bob { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(calc(-5px * var(--i))); } }
@keyframes k-breathe { 0%, 100% { transform: scale(.97); } 50% { transform: scale(calc(1 + .05 * var(--i))); } }
@keyframes k-pulse { 0%, 100% { transform: scale(1); } 50% { transform: scale(calc(1 + .08 * var(--i))); } }
@keyframes k-pop { 0%, 100% { transform: scale(1); } 20% { transform: scale(calc(1 + .12 * var(--i))); } 40% { transform: scale(.96); } 60% { transform: scale(1.04); } }
@keyframes k-flick { 0%, 100% { transform: translateY(0) scale(1); } 15% { transform: translateY(-2px) scale(1.05); } 30% { transform: translateY(1px) scale(.98); } 45% { transform: translateY(-3px) scale(calc(1 + .07 * var(--i))); } 60% { transform: translateY(0) scale(1.02); } 80% { transform: translateY(2px) scale(.97); } }
@keyframes k-drop { 0% { transform: translateY(-14px); } 35% { transform: translateY(3px); } 50% { transform: translateY(-4px); } 65%, 100% { transform: translateY(0); } }
@keyframes k-slide { 0%, 100% { transform: translateX(calc(-4px * var(--i))); } 50% { transform: translateX(calc(4px * var(--i))); } }
@keyframes k-door { 0%, 100% { transform: perspective(120px) rotateY(0); } 50% { transform: perspective(120px) rotateY(calc(-32deg * var(--i))); } }
@keyframes k-window { 0%, 100% { transform: perspective(120px) rotateY(0); } 50% { transform: perspective(120px) rotateY(calc(28deg * var(--i))); } }
@keyframes k-tilt { 0%, 100% { transform: perspective(120px) rotateX(0); } 50% { transform: perspective(120px) rotateX(calc(-30deg * var(--i))); } }
@keyframes k-walk { 0%, 100% { transform: translate(calc(-3px * var(--i)), 0); } 25% { transform: translate(0, calc(-2px * var(--i))); } 50% { transform: translate(calc(3px * var(--i)), 0); } 75% { transform: translate(0, calc(-2px * var(--i))); } }
@keyframes k-roam { 0%, 100% { transform: translate(0, 0) rotate(0); } 25% { transform: translate(calc(6px * var(--i)), calc(-3px * var(--i))) rotate(25deg); } 50% { transform: translate(calc(8px * var(--i)), calc(3px * var(--i))) rotate(90deg); } 75% { transform: translate(calc(2px * var(--i)), calc(5px * var(--i))) rotate(160deg); } }
@keyframes k-plug { 0%, 100% { transform: scale(1); } 25% { transform: scale(calc(1 + .05 * var(--i))) translateY(-1px); } 50% { transform: scale(calc(1 + .08 * var(--i))) translateY(-2px); } 75% { transform: scale(calc(1 + .04 * var(--i))) translateY(-1px); } }
@keyframes k-wobble { 0%, 100% { transform: rotate(-4deg) translateX(-2px); } 50% { transform: rotate(4deg) translateX(2px); } }

/* Glow (just around the shape) */
@keyframes g-pulse { 0%, 100% { box-shadow: 0 0 16px 0 rgba(var(--c), .45), 0 0 28px 4px rgba(var(--c), .3); } 50% { box-shadow: 0 0 26px 4px rgba(var(--c), calc(.6 + .35 * var(--i))), 0 0 46px 12px rgba(var(--c), calc(.4 + .4 * var(--i))); } }
@keyframes g-ring { 0% { box-shadow: 0 0 0 0 rgba(var(--c), .9), 0 0 0 0 rgba(var(--c), .6), 0 0 0 0 rgba(var(--c), .35); } 35% { box-shadow: 0 0 0 calc(4px * var(--i)) rgba(var(--c), .8), 0 0 0 calc(10px * var(--i)) rgba(var(--c), .55), 0 0 0 calc(18px * var(--i)) rgba(var(--c), .3); } 100% { box-shadow: 0 0 0 calc(12px * var(--i)) rgba(var(--c), 0), 0 0 0 calc(22px * var(--i)) rgba(var(--c), 0), 0 0 0 calc(32px * var(--i)) rgba(var(--c), 0); } }
@keyframes g-police { 0%, 49% { box-shadow: 0 0 22px 6px rgba(255,30,60, calc(.6 + .4 * var(--i))), 0 0 50px 14px rgba(255,30,60,.5); } 50%, 100% { box-shadow: 0 0 22px 6px rgba(40,120,255, calc(.6 + .4 * var(--i))), 0 0 50px 14px rgba(40,120,255,.5); } }
@keyframes g-warm { 0%, 100% { box-shadow: 0 0 14px 8px rgba(var(--c), .75), 0 -12px 24px -6px rgba(255,200,0,.4); } 33% { box-shadow: 0 0 22px 10px rgba(var(--c), 1), 0 -18px 30px -8px rgba(255,160,0,.55); } 66% { box-shadow: 0 0 18px 9px rgba(var(--c), .9), 0 -8px 20px -6px rgba(255,220,0,.35); } }
@keyframes g-strobe { 0%, 100% { box-shadow: 0 0 10px rgba(var(--c), .3); } 10% { box-shadow: 0 0 34px 10px rgba(var(--c), 1); } 20% { box-shadow: 0 0 10px rgba(var(--c), .3); } 30% { box-shadow: 0 0 30px 8px rgba(var(--c), .9); } }
@keyframes g-tv { 0%, 100% { box-shadow: 0 0 24px 6px rgba(var(--c), .7); } 33% { box-shadow: 0 0 24px 6px rgba(255,120,0,.65); } 66% { box-shadow: 0 0 24px 6px rgba(0,200,120,.6); } }
@keyframes g-ultra { 0%, 100% { box-shadow: 0 0 10px 3px rgba(var(--c), .6), 0 0 20px 8px rgba(var(--c), .3); } 50% { box-shadow: 0 0 18px 6px rgba(var(--c), calc(.6 + .3 * var(--i))), 0 0 32px 12px rgba(var(--c), .4); } }
/* Sonar: a ring leaves the shape and fades (alarm armed; fast for triggered) */
@keyframes g-sonar { 0% { transform: scale(1); opacity: .8; border-width: 2px; } 100% { transform: scale(2.5); opacity: 0; border-width: 0; } }
.run .g[data-k=g-sonar] { border: 2px solid rgba(var(--c), .6); box-shadow: none; }
.run[data-r=alarm-triggered] .g[data-k=g-sonar] { animation-name: g-shock; }
@keyframes g-shock { 0% { transform: scale(1); opacity: 1; } 100% { transform: scale(1.5); opacity: 0; } }
@keyframes g-arming { 0%, 100% { box-shadow: 0 0 10px rgba(var(--c), .5); } 50% { box-shadow: 0 0 30px rgba(var(--c), 1); } }
@keyframes g-rainbow { to { filter: hue-rotate(360deg); } }
.run [data-g=g-rainbow].g, .g.rainbow { box-shadow: 0 0 24px 6px rgba(255,0,128,.8); }

/* Halo (large and soft; lights the banner) */
@keyframes h-breathe { 0%, 100% { box-shadow: 0 0 70px 16px rgba(var(--c), .28); } 50% { box-shadow: 0 0 72px 56px rgba(var(--c), calc(.3 + .25 * var(--i))); } }
@keyframes h-ripple { 0% { box-shadow: 0 0 0 0 rgba(var(--c), .5), 0 0 40px 6px rgba(var(--c), .3); } 100% { box-shadow: 0 0 0 calc(46px * var(--i)) rgba(var(--c), 0), 0 0 72px 38px rgba(var(--c), 0); } }
@keyframes h-police { 0%, 49% { box-shadow: 0 0 72px 62px rgba(255,30,60,.55); } 50%, 100% { box-shadow: 0 0 72px 100px rgba(60,140,255,.5); } }
@keyframes h-up { 0% { box-shadow: 0 0 50px 10px rgba(var(--c), .25), 0 -10px 60px -10px rgba(var(--c), .2); } 50% { box-shadow: 0 0 72px 34px rgba(var(--c), .45), 0 -40px 90px -6px rgba(var(--c), calc(.3 + .3 * var(--i))); } 100% { box-shadow: 0 0 50px 10px rgba(var(--c), .25), 0 -10px 60px -10px rgba(var(--c), .2); } }
@keyframes h-steam { 0% { box-shadow: 0 0 40px 6px rgba(var(--c), .2), 10px -10px 40px -4px rgba(255,255,255,.0); } 50% { box-shadow: 0 0 70px 16px rgba(var(--c), .3), 20px -50px 60px 0 rgba(255,255,255, calc(.25 + .25 * var(--i))); } 100% { box-shadow: 0 0 40px 6px rgba(var(--c), .2), 30px -80px 60px 4px rgba(255,255,255,0); } }
@keyframes h-stream { 0%, 100% { box-shadow: 30px 0 30px -14px rgba(var(--c), 0), -30px 0 30px -14px rgba(var(--c), 0); } 50% { box-shadow: 46px 0 40px -8px rgba(var(--c), calc(.4 + .3 * var(--i))), -30px 0 36px -10px rgba(var(--c), .35); } }
@keyframes h-sweep { to { transform: rotate(360deg); } }
.run .h[data-k=h-sweep] { background: conic-gradient(from 0deg, rgba(var(--c), calc(.35 + .4 * var(--i))), transparent 28%); mix-blend-mode: normal; }
/* Washing drum: wet clothes turning in the machine's window, behind the icon */
@keyframes h-drum { to { transform: rotate(360deg); } }
.run .h[data-k=h-drum] { inset: auto; left: calc(50% - 10px); top: calc(50% - 7px); width: 20px; height: 20px; mix-blend-mode: normal; filter: blur(.8px); opacity: .75;
  background: conic-gradient(from 0deg, transparent 0deg, rgb(var(--c)) 40deg, transparent 100deg, rgb(var(--c)) 160deg, rgb(var(--c)) 200deg, transparent 280deg, rgb(var(--c)) 320deg); }
/* Smart plug arcs: small sparks around the shape, flickering as they turn */
@keyframes h-arcs { 0% { transform: rotate(0); box-shadow: -22px -12px 0 -9px rgba(var(--c), 0), 24px 8px 0 -9px rgba(var(--c), 0); }
  25% { box-shadow: -22px -12px 0 -9px rgba(var(--c), 1), 24px 8px 0 -9px rgba(var(--c), .75); }
  50% { box-shadow: -16px 6px 0 -9px rgba(var(--c), .6), 20px -16px 0 -9px rgba(var(--c), 1); }
  75% { box-shadow: -24px 8px 0 -9px rgba(var(--c), .85), 18px 0 0 -9px rgba(var(--c), .5); }
  100% { transform: rotate(360deg); box-shadow: -22px -12px 0 -9px rgba(var(--c), 0), 24px 8px 0 -9px rgba(var(--c), 0); } }
.run .h[data-k=h-arcs] { mix-blend-mode: normal; }
/* Alarm armed: a radar beam turns inside the shape */
@keyframes h-radar { to { transform: rotate(360deg); } }
.run .h[data-k=h-radar] { inset: 0; mix-blend-mode: normal; background: conic-gradient(from 0deg, transparent 0%, rgba(var(--c), .9) 20%, transparent 40%); }
/* Alarm disarmed: a light sheen passes down the shape */
@keyframes h-sheen { 0% { background-position: 0 150%; opacity: 0; } 20%, 80% { opacity: 1; } 100% { background-position: 0 -50%; opacity: 0; } }
.run .h[data-k=h-sheen] { inset: 0; mix-blend-mode: normal; background: linear-gradient(to bottom, transparent, rgba(255,255,255,.4), transparent) 0 0 / 100% 200% no-repeat; }
/* Alarm triggered: the shape strobes */
@keyframes h-panic { 0% { background-color: rgba(var(--c), .2); box-shadow: 0 0 10px rgba(var(--c), 1); } 100% { background-color: rgba(var(--c), .6); box-shadow: 0 0 50px rgba(var(--c), 1); } }
.run .h[data-k=h-panic] { inset: 0; mix-blend-mode: normal; }
@keyframes h-rays { to { transform: rotate(360deg); } }
.run .h[data-k=h-rays] { background: repeating-conic-gradient(rgba(var(--c), calc(.3 + .35 * var(--i))) 0 7deg, transparent 7deg 26deg);
  -webkit-mask: radial-gradient(circle, transparent 42%, #000 46%, rgba(0,0,0,.6) 60%, transparent 72%); mask: radial-gradient(circle, transparent 42%, #000 46%, rgba(0,0,0,.6) 60%, transparent 72%); }
@keyframes h-rgb { 0% { box-shadow: 0 0 72px 43px rgba(255,0,128,.5); filter: hue-rotate(0); } 100% { box-shadow: 0 0 72px 43px rgba(255,0,128,.5); filter: hue-rotate(360deg); } }
@keyframes h-tv { 0%, 100% { box-shadow: 0 0 72px 47px rgba(var(--c), .4); } 33% { box-shadow: 0 0 72px 47px rgba(255,120,0,.38); } 66% { box-shadow: 0 0 72px 47px rgba(0,200,120,.35); } }

/* Icon */
@keyframes i-glow { 0%, 100% { filter: drop-shadow(0 0 3px rgba(var(--c), .7)); } 50% { filter: drop-shadow(0 0 calc(10px * var(--i)) rgba(var(--c), 1)) brightness(1.15); } }
@keyframes i-flick { 0%, 100% { filter: brightness(1.1) hue-rotate(0); } 20% { filter: brightness(1.45) hue-rotate(-12deg); } 40% { filter: brightness(.9) hue-rotate(8deg); } 60% { filter: brightness(1.5) hue-rotate(-18deg); } 80% { filter: brightness(1.2) hue-rotate(6deg); } }
@keyframes i-hue { to { filter: hue-rotate(360deg) drop-shadow(0 0 6px currentColor); } }
@keyframes i-blink { 0%, 100% { opacity: 1; } 50% { opacity: .35; } }
@keyframes i-breathe { 0%, 100% { transform: scale(1); opacity: .85; } 50% { transform: scale(calc(1 + .15 * var(--i))); opacity: 1; } }
@keyframes i-shake { 0%, 100% { transform: translate(0, 0) rotate(0); } 25% { transform: translate(-3px, 3px) rotate(-5deg); } 50% { transform: translate(3px, -3px) rotate(5deg); } 75% { transform: translate(-3px, -3px) rotate(-5deg); } }
@keyframes i-buzz { 0%, 100% { transform: translate(0); } 50% { transform: translate(1px, -1px); } }

/* The whole banner */
/* Police lights: the banner's tint turns red and blue with the light, fading out across the banner from the icon */
@keyframes c-police { 0%, 49% { background-image: linear-gradient(90deg, rgba(255,30,60, calc(.22 + .12 * var(--i))) 0%, rgba(255,30,60,.08) 55%, rgba(255,30,60,0) 100%); }
  50%, 100% { background-image: linear-gradient(90deg, rgba(40,120,255, calc(.34 + .14 * var(--i))) 0%, rgba(40,120,255,.2) 35%, rgba(40,120,255,.09) 70%, rgba(40,120,255,.03) 100%); } }
/* Fire: warm light rising from the bottom of the banner, flickering */
@keyframes c-blaze { 0%, 100% { opacity: .75; background-position: 0 100%; } 30% { opacity: 1; background-position: 0 92%; } 60% { opacity: .85; background-position: 0 97%; } }
.run .cf[data-k=c-blaze] { background: linear-gradient(0deg, rgba(255,90,0, calc(.28 + .12 * var(--i))) 0%, rgba(255,150,0,.14) 35%, rgba(255,150,0,0) 75%) 0 100% / 100% 130% no-repeat; }
@keyframes c-inferno { 0%, 100% { opacity: .8; background-position: 0 100%, 0 0; } 25% { opacity: 1; background-position: 0 85%, 40px 0; }
  50% { opacity: .9; background-position: 0 95%, 80px 0; } 75% { opacity: 1; background-position: 0 88%, 120px 0; } }
.run .cf[data-k=c-inferno] { background: linear-gradient(0deg, rgba(255,60,0, calc(.38 + .14 * var(--i))) 0%, rgba(255,140,0,.22) 40%, rgba(255,200,0,0) 85%) 0 100% / 100% 140% no-repeat,
  radial-gradient(60px 40px at 50% 100%, rgba(255,120,0,.25), transparent 70%) 0 0 / 160px 100% repeat-x; }
/* Caution: a band of light that scans up and down the banner */
@keyframes c-scanv { 0%, 100% { background-position: 0 -120%; } 50% { background-position: 0 220%; } }
.run .cf[data-k=c-scanv] { background: linear-gradient(180deg, rgba(var(--c),0) 0%, rgba(var(--c), calc(.18 + .14 * var(--i))) 50%, rgba(var(--c),0) 100%) 0 0 / 100% 55% no-repeat; }
@keyframes c-flash { 0%, 100% { background-color: rgba(var(--c), 0); } 50% { background-color: rgba(var(--c), calc(.12 + .14 * var(--i))); } }
/* Shoot: a band of light that shoots across now and then (a pulse) */
/* Printer scan: a laser line sweeps across the banner */
@keyframes c-laser { 0% { background-position: -60% 0; opacity: 0; } 10%, 90% { opacity: 1; } 100% { background-position: 160% 0; opacity: 0; } }
.run .cf[data-k=c-laser] { filter: blur(1.5px);
  background: linear-gradient(100deg, transparent 20%, rgba(var(--c), .35) 44%, rgba(var(--c), .95) 49%, rgba(255,255,255,.8) 50%, rgba(var(--c), .95) 51%, rgba(var(--c), .35) 56%, transparent 80%) 0 0 / 30% 100% no-repeat; }
/* Alarm: the banner fills with the alarm's colour from the shape, and ebbs */
@keyframes c-fill { 0%, 100% { opacity: .1; transform: scale(.8); } 50% { opacity: .6; transform: scale(1.5); } }
.run .cf[data-k=c-fill] { transform-origin: 38px 50%; mix-blend-mode: screen; background: radial-gradient(circle at 38px 50%, rgba(var(--c), .4) 0%, transparent 70%); }
/* Pollen aura: two soft clouds of the level's colour turn slowly behind the banner; faster when the level is higher */
@keyframes c-aura { to { transform: rotate(360deg); } }
.run .cf[data-k=c-pollen]::before { content: ""; position: absolute; left: -50%; top: -250%; width: 200%; height: 600%; z-index: -1; pointer-events: none; opacity: .8;
  background: radial-gradient(circle 150px at 50% 50%, rgba(var(--c), .55), transparent), radial-gradient(circle 130px at 72% 62%, rgba(var(--c), .4), transparent);
  filter: blur(40px); animation: c-aura calc(4s / var(--i) / var(--i)) linear infinite; }
/* Radiation: rounded waves leave the bubble and spread out to the right */
@keyframes c-radiate { 0% { transform: scale(.6); opacity: 0; } 15% { opacity: 1; } 100% { transform: scale(9); opacity: 0; } }
.run .cf[data-k=c-radiate] { transform-origin: 38px 50%;
  background: radial-gradient(circle at 38px 50%, transparent 26px, rgba(var(--c), calc(.2 + .2 * var(--i))) 38px, rgba(var(--c), .08) 50px, transparent 62px); }
@keyframes c-shoot { 0% { background-position: -150% 0; } 100% { background-position: 250% 0; } }
.run .cf[data-k=c-shoot] { background: linear-gradient(105deg, transparent 35%, rgba(var(--c), calc(.12 + .14 * var(--i))) 50%, transparent 65%) 0 0 / 60% 100% no-repeat; }
/* Flow: a gradient that keeps flowing, with no start or end. --fd: 1 = left to right (away from the icon, the
   default), -1 = right to left (towards it) */
@keyframes c-flowgrad { from { background-position: 0 0; } to { background-position: calc(360px * var(--fd, 1)) 0; } }
.run .cf[data-k=c-flowgrad] { background: linear-gradient(90deg, rgba(var(--c), .03), rgba(var(--c), calc(.12 + .12 * var(--i))) 50%, rgba(var(--c), .03)) 0 0 / 360px 100% repeat-x; }
@keyframes c-flow { from { background-position: 0 100%; } to { background-position: 60px 100%; } }
.run .cf[data-k=c-flow] { background: repeating-linear-gradient(90deg, rgba(var(--c), 0) 0 18px, rgba(var(--c), calc(.5 + .4 * var(--i))) 18px 30px, rgba(var(--c), 0) 30px 60px) 0 100% / 100% 3px no-repeat; }
@keyframes c-stripes { from { background-position: 0 0; } to { background-position: 0 24px; } }
.run .cf[data-k=c-stripes] { background: repeating-linear-gradient(0deg, rgba(var(--c), calc(.06 + .08 * var(--i))) 0 6px, transparent 6px 12px); }
/* Liquid: the water (to its level) with two sine-wave surfaces on top, sliding past each other */
.bn[data-fill] .cf { background: none; }
.cf[data-k=c-wave] { --fill: 30%; }
.cf[data-k=c-wave]::before { content: ""; position: absolute; left: 0; right: 0; bottom: 0; height: calc(var(--fill) + 11px);
  background: var(--waveA) 0 0 / 180px 12px repeat-x, var(--waveB) 40px 3px / 130px 9px repeat-x,
  linear-gradient(0deg, rgba(var(--c), .34), rgba(var(--c), .2)) 0 11px / 100% calc(100% - 11px) no-repeat; }
.bn[data-fill] .cf[data-k=c-wave] { --fill: var(--lvl); }
@keyframes c-wave { from { background-position: 0 0, 40px 3px, 0 11px; } to { background-position: 180px 0, -90px 3px, 0 11px; } }
.run .cf[data-k=c-wave] { animation: none !important; }
.run .cf[data-k=c-wave]::before { animation: c-wave calc(var(--wvt, 3s) / var(--sp)) linear infinite; }
@keyframes c-drip { 0% { background-position: 34px -10px; opacity: 0; } 25% { opacity: 1; } 100% { background-position: 34px 110px; opacity: 0; } }
.run .cf[data-k=c-drip] { background: radial-gradient(5px 7px at 50% 50%, rgb(var(--c)) 98%, transparent) 34px 0 / 14px 18px no-repeat; }
@keyframes c-rain { from { background-position: 0 -20px, 10px -36px; } to { background-position: -12px 100px, -2px 84px; } }
.run .cf[data-k=c-rain] { background: radial-gradient(1.6px 4px at 50% 50%, rgba(var(--c), .9) 98%, transparent) 0 0 / 22px 20px,
  radial-gradient(1.4px 3.4px at 50% 50%, rgba(var(--c), .6) 98%, transparent) 0 0 / 30px 26px;
  -webkit-mask: linear-gradient(90deg, #000 0 55%, transparent 80%); mask: linear-gradient(90deg, #000 0 55%, transparent 80%); }
@keyframes c-haze { 0%, 100% { transform: translateX(-8%); opacity: calc(.35 + .3 * var(--i)); } 50% { transform: translateX(8%); opacity: calc(.55 + .35 * var(--i)); } }
.run .cf[data-k=c-haze] { inset: -20%; filter: blur(14px); background: radial-gradient(circle at 25% 60%, rgba(var(--c), .35), transparent 40%), radial-gradient(circle at 60% 30%, rgba(var(--c), .25), transparent 38%), radial-gradient(circle at 85% 70%, rgba(var(--c), .2), transparent 35%); }
@keyframes c-cone { 0%, 100% { transform: rotate(-18deg); } 50% { transform: rotate(18deg); } }
.run .cf[data-k=c-cone] { inset: -20px auto auto 10px; width: 260px; height: 200px; transform-origin: 20px 20px;
  background: conic-gradient(from 100deg at 20px 20px, transparent 0, rgba(var(--c), calc(.18 + .2 * var(--i))) 12deg, rgba(var(--c), .05) 40deg, transparent 52deg); }
@keyframes c-beam { 0%, 100% { opacity: calc(.45 * var(--i)); } 50% { opacity: calc(.6 + .4 * var(--i)); } }
.run .cf[data-k=c-beam] { background: linear-gradient(90deg, rgba(var(--c), .35), rgba(var(--c), .02) 75%); clip-path: polygon(60px 38%, 100% 0, 100% 100%, 60px 62%); }
@keyframes c-tv { 0%, 100% { background-color: rgba(var(--c), .1); } 33% { background-color: rgba(255,120,0,.09); } 66% { background-color: rgba(0,200,120,.08); } }
@keyframes c-scan { from { background-position: 0 -30px; } to { background-position: 0 120px; } }
.run .cf[data-k=c-scan] { background: linear-gradient(180deg, transparent, rgba(var(--c), calc(.18 + .2 * var(--i))) 50%, transparent) 0 0 / 100% 30px no-repeat,
  repeating-linear-gradient(0deg, rgba(var(--c), .05) 0 1px, transparent 1px 3px); }
@keyframes c-eq { 0%, 100% { background-size: 8px 30%, 8px 70%, 8px 45%, 8px 85%, 8px 55%; } 50% { background-size: 8px 80%, 8px 35%, 8px 90%, 8px 40%, 8px 75%; } }
.run .cf[data-k=c-eq] { background: linear-gradient(rgba(var(--c), .4), rgba(var(--c), .4)) right 70px bottom / 8px 40% no-repeat, linear-gradient(rgba(var(--c), .35), rgba(var(--c), .35)) right 58px bottom / 8px 60% no-repeat,
  linear-gradient(rgba(var(--c), .3), rgba(var(--c), .3)) right 46px bottom / 8px 50% no-repeat, linear-gradient(rgba(var(--c), .35), rgba(var(--c), .35)) right 34px bottom / 8px 80% no-repeat, linear-gradient(rgba(var(--c), .3), rgba(var(--c), .3)) right 22px bottom / 8px 55% no-repeat; }
@keyframes c-leds { 0%, 100% { background-image: radial-gradient(circle, rgb(var(--c)) 2px, transparent 3px), radial-gradient(circle, rgba(var(--c), .25) 2px, transparent 3px); } 50% { background-image: radial-gradient(circle, rgba(var(--c), .25) 2px, transparent 3px), radial-gradient(circle, rgb(var(--c)) 2px, transparent 3px); } }
.run .cf[data-k=c-leds] { background-position: right 20px bottom 10px, right 32px bottom 10px; background-size: 24px 8px, 24px 8px; background-repeat: repeat-x; }
.cf[data-k=c-leds] { inset: auto 0 0 auto; width: 120px; height: 20px; }
@keyframes c-pixels { from { background-position: 0 0; } to { background-position: -64px 0; } }
.run .cf[data-k=c-pixels] { inset: auto 10px 8px auto; width: 140px; height: 20px; background: radial-gradient(circle, rgba(var(--c), .8) 1.4px, transparent 2px) 0 0 / 4px 4px;
  -webkit-mask: repeating-linear-gradient(90deg, #000 0 12px, transparent 12px 16px); mask: repeating-linear-gradient(90deg, #000 0 12px, transparent 12px 16px); opacity: .6; }
@keyframes c-bubbles { from { background-position: 30px 110px, 60px 130px, 46px 150px; } to { background-position: 30px -20px, 60px -10px, 46px -30px; } }
.run .cf[data-k=c-bubbles] { background: radial-gradient(circle, transparent 3px, rgba(var(--c), .7) 3.5px, rgba(var(--c), .7) 4.5px, transparent 5px) 30px 110px / 14px 14px no-repeat,
  radial-gradient(circle, transparent 2px, rgba(var(--c), .6) 2.5px, rgba(var(--c), .6) 3.5px, transparent 4px) 60px 130px / 10px 10px no-repeat,
  radial-gradient(circle, transparent 4px, rgba(var(--c), .5) 4.5px, rgba(var(--c), .5) 5.5px, transparent 6px) 46px 150px / 16px 16px no-repeat; }
@keyframes c-swash { 0%, 100% { transform: rotate(-4deg) translateY(4px); } 50% { transform: rotate(4deg) translateY(0); } }
.run .cf[data-k=c-swash] { inset: 60% -10% -20% -10%; border-radius: 40% 40% 0 0; background: rgba(var(--c), calc(.16 + .14 * var(--i))); }
@keyframes c-steam { from { background-position: 40px 60px, 64px 80px; opacity: .9; } to { background-position: 50px -40px, 54px -30px; opacity: .4; } }
.run .cf[data-k=c-steam] { filter: blur(6px); background: radial-gradient(circle, rgba(255,255,255,.35), transparent 60%) 40px 60px / 36px 36px no-repeat, radial-gradient(circle, rgba(255,255,255,.28), transparent 60%) 64px 80px / 28px 28px no-repeat; }
/* Frost: ice crystals growing in from the edges, glinting; a few snowflakes drifting down */
.cf[data-k=c-frost] { box-shadow: inset 0 0 18px rgba(var(--c), .18); }
@keyframes c-frost { 0%, 100% { box-shadow: inset 0 0 16px rgba(var(--c), .2); } 50% { box-shadow: inset 0 0 calc(24px + 24px * var(--i)) rgba(var(--c), .4); } }
.cf[data-k=c-frost]::before { content: ""; position: absolute; inset: 0; background: var(--ice) right center / auto 100% no-repeat; opacity: .55;
  -webkit-mask: linear-gradient(90deg, transparent 15%, #000 70%); mask: linear-gradient(90deg, transparent 15%, #000 70%); transform-origin: 100% 50%; }
@keyframes c-ice { 0%, 100% { opacity: .45; transform: scale(.94); } 50% { opacity: calc(.6 + .35 * var(--i)); transform: scale(1); } }
.run .cf[data-k=c-frost]::before { animation: c-ice calc(3.2s / var(--sp)) ease-in-out infinite; }
.fk { position: absolute; top: -14px; z-index: 3; font-size: var(--sz); color: rgba(235,248,255,.85); opacity: 0; pointer-events: none;
  text-shadow: 0 0 4px rgba(var(--c), .9); }
@keyframes fk-fall { 0% { transform: translate(0, 0) rotate(0); opacity: 0; } 15% { opacity: .9; } 50% { transform: translate(calc(var(--dr) * 1px), 55px) rotate(90deg); }
  85% { opacity: .8; } 100% { transform: translate(calc(var(--dr) * -.5px), 112px) rotate(200deg); opacity: 0; } }
.run .fk { animation: fk-fall calc(var(--t) / var(--sp)) linear infinite; animation-delay: var(--dl); }
.fk { animation: none; }
.bn[data-r=frost-glass] { background-image: linear-gradient(135deg, rgba(var(--c), .2), rgba(255,255,255,.04)); }
@keyframes c-path { from { background-position: 0 0; } to { background-position: 40px 0; } }
.run .cf[data-k=c-path] { background: repeating-linear-gradient(90deg, rgba(var(--c), .35) 0 10px, transparent 10px 20px) 0 85% / 100% 2px no-repeat; }
@keyframes c-build { from { background-size: 100% 0%; } to { background-size: 100% 100%; } }
.run .cf[data-k=c-build] { background: repeating-linear-gradient(0deg, rgba(var(--c), .2) 0 5px, rgba(var(--c), .08) 5px 10px) bottom right / 100% 0% no-repeat;
  -webkit-mask: linear-gradient(90deg, transparent 60%, #000 75%); mask: linear-gradient(90deg, transparent 60%, #000 75%); }
@keyframes c-paper { 0% { background-position: right 30px top -40px; } 60%, 100% { background-position: right 30px top 80px; } }
.run .cf[data-k=c-paper] { background: linear-gradient(rgba(255,255,255,.5), rgba(255,255,255,.5)) right 30px top -40px / 34px 42px no-repeat; border-radius: 3px; }
@keyframes c-air { from { background-position: 0 30%, 30px 60%; } to { background-position: 120px 30%, 150px 60%; } }
.run .cf[data-k=c-air] { background: linear-gradient(90deg, transparent, rgba(var(--c), calc(.3 + .3 * var(--i))), transparent) 0 30% / 80px 2px repeat-x,
  linear-gradient(90deg, transparent, rgba(var(--c), .25), transparent) 30px 60% / 100px 2px repeat-x; }
@keyframes c-shade { 0%, 100% { background-size: 100% 0%; } 50% { background-size: 100% calc(100% * var(--i)); } }
.run .cf[data-k=c-shade] { background: repeating-linear-gradient(180deg, rgba(var(--c), .2) 0 6px, rgba(var(--c), .1) 6px 9px) top / 100% 0% no-repeat; }
@keyframes c-curtain { 0%, 100% { background-size: 50% 100%, 50% 100%; } 50% { background-size: calc(50% - 40% * var(--i)) 100%, calc(50% - 40% * var(--i)) 100%; } }
.run .cf[data-k=c-curtain] { background: repeating-linear-gradient(90deg, rgba(var(--c), .3) 0 4px, rgba(var(--c), .14) 4px 9px) left / 50% 100% no-repeat,
  repeating-linear-gradient(90deg, rgba(var(--c), .3) 0 4px, rgba(var(--c), .14) 4px 9px) right / 50% 100% no-repeat; }
@keyframes c-pollen { from { background-position: 0 100px, 40px 120px, 80px 90px; } to { background-position: 30px -20px, 60px -30px, 110px -10px; } }
.run .cf[data-k=c-pollen] { background: radial-gradient(circle, rgba(var(--c), .8) 2px, transparent 3px) 0 0 / 60px 50px, radial-gradient(circle, rgba(var(--c), .5) 1.5px, transparent 2.5px) 0 0 / 45px 40px,
  radial-gradient(circle, rgba(255,255,255,.35) 1.5px, transparent 2.5px) 0 0 / 70px 46px; }
@keyframes c-hue { to { filter: hue-rotate(360deg); } }
/* Droplets (sprinklers, watering, leaks, ink): each from the icon, up and over, then down, then gone */
.dp { position: absolute; left: 40px; top: 22px; width: 5px; height: 7px; z-index: 3; opacity: 0; pointer-events: none;
  border-radius: 50% 50% 50% 50% / 60% 60% 40% 40%; background: rgb(var(--c)); box-shadow: 0 0 4px rgba(var(--c), .8); }
.dp.fall { left: 30px; top: 50px; width: 5px; height: 8px; }
.dp.rain { left: calc(var(--up) * 1px); top: -8px; }
/* Embers and sparks: glowing specks */
.dp.ember { width: 4px; height: 4px; border-radius: 50%; background: radial-gradient(circle, #fff3b0 0 30%, rgb(255,150,30) 60%, rgba(255,80,0,.0) 100%);
  box-shadow: 0 0 6px 2px rgba(255,110,0,.75); }
.dp.ember:not(.spark) { left: calc(var(--dx) * 1px); top: auto; bottom: 2px; }
@keyframes e-rise { 0% { transform: translate(0, 0) scale(.6); opacity: 0; } 12% { opacity: 1; }
  50% { transform: translate(calc(var(--fall) * .5px), calc(var(--up) * -.5px)) scale(1); }
  100% { transform: translate(calc(var(--fall) * 1px), calc(var(--up) * -1px)) scale(.3); opacity: 0; } }
@keyframes d-arc { 0% { transform: translate(0, 0) scale(.5); opacity: 0; animation-timing-function: ease-out; } 8% { opacity: 1; }
  45% { transform: translate(calc(var(--dx) * .55px), calc(var(--up) * -1px)) scale(1); animation-timing-function: ease-in; }
  100% { transform: translate(calc(var(--dx) * 1px), calc(var(--fall) * 1px)) scale(.8); opacity: 0; } }
@keyframes d-fall { 0% { transform: translate(0, -4px) scaleY(.6); opacity: 0; } 15% { transform: translate(0, 0) scaleY(1.1); opacity: 1; animation-timing-function: ease-in; }
  85% { opacity: 1; } 100% { transform: translate(calc(var(--dx) * 1px), calc(var(--fall) * 1px)) scaleY(1.3); opacity: 0; } }
.run .dp { animation: d-arc calc(var(--t) / var(--sp)) infinite; animation-delay: var(--dl); }
.run .dp.fall { animation-name: d-fall; }
.run .dp.ember:not(.spark) { animation-name: e-rise; animation-timing-function: ease-out; }
.run .cf[data-k=c-hue] { background: linear-gradient(90deg, rgba(255,0,128,.16), rgba(0,200,255,.12), rgba(120,255,0,.12)); }
"""

JS = r"""
const $ = (s) => document.querySelectorAll(s);
const ctl = { run: 'first', prio: 'auto', scheme: 'dark', flow: '1' };
const INT = { critical: 1, warning: .75, info: .5, low: .35 };
const SPD = { critical: 1.2, warning: 1, info: .85, low: .7 };
let timers = [];
const visible = new Set(), seen = new Set();
function play(b) { b.classList.remove('run'); void b.offsetWidth; b.classList.add('run'); seen.add(b); timers.push(setTimeout(() => b.classList.remove('run'), 2000)); }
function apply() {
  document.body.classList.toggle('light', ctl.scheme === 'light');
  document.body.style.setProperty('--fd', ctl.flow);
  timers.forEach(clearTimeout); timers = []; seen.clear();
  for (const b of $('.bn')) {
    const p = ctl.prio === 'auto' ? b.dataset.p : ctl.prio;
    b.style.setProperty('--i', INT[p]); b.style.setProperty('--sp', SPD[p]);
    b.querySelector('.bd').textContent = { critical: 'Critical', warning: 'Warning', info: 'Information', low: 'Low' }[p];
    b.classList.remove('run'); void b.offsetWidth;
    if (ctl.run === 'always') b.classList.add('run');
    else if (ctl.run === 'first' && visible.has(b)) play(b);
  }
}
const io = new IntersectionObserver((es) => es.forEach((e) => {
  if (e.isIntersecting) { visible.add(e.target); if (ctl.run === 'first' && !seen.has(e.target)) play(e.target); }
  else { visible.delete(e.target); seen.delete(e.target); }
}), { threshold: .6 });
$('.bn').forEach((b) => { io.observe(b); b.addEventListener('click', () => { if (ctl.run === 'off') return; if (ctl.run === 'first') play(b); }); });
for (const s of $('select[data-c]')) s.addEventListener('change', () => { ctl[s.dataset.c] = s.value; apply(); });
document.getElementById('replay').addEventListener('click', apply);
apply();
"""


def wave_svg(rgb: str, alpha: float, w: int, h: int) -> str:
    """A tile of a sine-wave surface (filled below) in this colour, as a CSS url()."""
    import urllib.parse
    q = w // 4
    d = f"M0 {h * .5:.1f} Q {q} 0 {2 * q} {h * .5:.1f} T {w} {h * .5:.1f} V {h} H 0 Z"
    svg = f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}"><path d="{d}" fill="rgba({rgb},{alpha})"/></svg>'
    return "url('data:image/svg+xml," + urllib.parse.quote(svg) + "')"


def ice_svg(seed: int) -> str:
    """Ice crystals (branching strokes) along the right and top edges, as a CSS url()."""
    import math
    import random
    import urllib.parse
    rnd = random.Random(seed)
    paths = []
    for _ in range(16):
        x, y = rnd.choice([(rnd.uniform(250, 300), rnd.uniform(0, 100)), (rnd.uniform(80, 300), rnd.uniform(0, 14)), (rnd.uniform(120, 300), rnd.uniform(86, 100))])
        r = rnd.uniform(6, 16)
        a0 = rnd.uniform(0, math.pi / 3)
        for k in range(6):
            a = a0 + k * math.pi / 3
            ex, ey = x + r * math.cos(a), y + r * math.sin(a)
            paths.append(f"M{x:.1f} {y:.1f}L{ex:.1f} {ey:.1f}")
            for f in (.45, .7):
                bx, by = x + r * f * math.cos(a), y + r * f * math.sin(a)
                for side in (-1, 1):
                    b = a + side * math.pi / 4
                    paths.append(f"M{bx:.1f} {by:.1f}L{bx + r * .28 * math.cos(b):.1f} {by + r * .28 * math.sin(b):.1f}")
    svg = ('<svg xmlns="http://www.w3.org/2000/svg" width="300" height="100" viewBox="0 0 300 100">'
           f'<path d="{"".join(paths)}" stroke="rgba(230,248,255,.85)" stroke-width="1" fill="none" stroke-linecap="round"/></svg>')
    return "url('data:image/svg+xml," + urllib.parse.quote(svg) + "')"


FLAKES = [(70, 11, 8, 0, 4.2), (130, 9, -10, 1.3, 5.0), (190, 13, 6, .6, 4.6), (250, 10, -6, 2.1, 5.4), (310, 8, 10, 3.0, 4.8), (360, 12, -8, .3, 5.2)]


def band_of(value: float, bands: list) -> tuple[int, str, str]:
    for i, (upto, name, rgb) in enumerate(bands):
        if value <= upto:
            return i, name, rgb
    return len(bands) - 1, bands[-1][1], bands[-1][2]


PRIO = {"Window": "warning", "Window (tilt)": "warning", "Window (slide)": "warning", "Fire": "critical", "Fire (inferno)": "critical", "Fire (sparks)": "critical", "Fire (flame)": "critical", "Smoke": "critical",
        "Intruder": "critical", "Emergency": "critical", "Warning": "warning", "Caution": "warning", "Nuclear": "critical",
        "Toxic": "critical", "Battery low": "warning", "Voltage": "warning", "Lightning": "warning", "Storm": "warning",
        "Wind": "warning", "Frost": "info", "Heartbeat": "warning", "Success": "info", "Check": "info", "Celebration": "info",
        "Countdown": "info", "Hourglass": "info", "Timer (pulse)": "warning", "Timer (ring)": "info", "Plant": "info", "Alarm armed": "warning", "Alarm disarmed": "info", "Alarm triggered": "critical", "Alarm arming": "warning", "Door": "warning", "Radar": "warning", "Leak": "critical", "Flood": "critical", "Water": "critical", "Volt": "warning", "Battery (3D)": "warning", "Temperature": "warning", "Glass": "info", "Void": "critical"}


def prio_for(fam: str, r: str, extra, name: str = "") -> str:
    if name in PRIO and (fam != "Levels" or not extra):
        return PRIO[name]
    if r in ("ring", "siren", "siren-ring", "drip", "flood"):
        return "critical"
    if r in ("lock", "door", "garage", "garage-lift", "buzz", "signal", "ink", "ink-drop", "frost", "frost-glass", "tank", "radar"):
        return "warning"
    if extra and extra[0] == "level":
        i, _, _ = band_of(extra[1], extra[3])
        frac = i / max(1, len(extra[3]) - 1)
        return "critical" if frac > .75 else "warning" if frac > .4 else "info"
    return "info"


def part_css() -> str:
    """One rule per recipe and part: its keyframes, time (scaled by --sp) and timing."""
    out = []
    sel = {"sh": ".sh", "g": ".g", "h": ".h", "ic": ".ic", "cf": ".cf"}
    for r, parts in R.items():
        for p, spec in parts.items():
            if p == "dp":
                continue
            kf, sec = spec[0], spec[1]
            ease = spec[2] if len(spec) > 2 else "ease-in-out"
            out.append(f".run[data-r={r}] {sel[p]} {{ animation: {kf} calc({sec}s / var(--sp)) {ease} infinite; }}")
        if "cf" in parts and parts["cf"][0] == "c-tv":
            pass
    out.append(".run[data-r=rig] .g { box-shadow: 0 0 24px 6px rgba(255,0,128,.85); }")
    out.append(".run[data-r=rgb] .ic, .run[data-r=rgb-wave] .ic { color: rgb(255,0,128); }")
    return "\n".join(out)


def banner(d: tuple) -> str:
    fam, name, icon, rgb, r, msg, sec, extra = d
    side = inner = ""
    attrs = ""
    if extra and extra[0] == "level":
        _, value, unit, bands = extra
        i, bname, rgb = band_of(value, bands)
        sec = f"{bname}{' · ' + sec if sec else ''}"
        side = f'<div class="val">{value:,}<small>{html.escape(unit)}</small></div>'
        stops = "".join(f'<i style="background:rgb({b[2]})"></i>' for b in bands)
        inner = f'<div class="band">{stops}<b style="left:{(i + .5) / len(bands) * 100:.1f}%"></b></div>'
        if r == "level-wave":
            attrs = f' data-fill style="--lvl:{value}%"'
    elif extra and extra[0] == "fill":
        attrs = f' data-fill style="--lvl:{extra[1]}%"'
    elif extra and extra[0] == "progress":
        inner = f'<div class="prog" style="width:{extra[1]}%"></div>'
        side = f'<div class="prog-t">{html.escape(extra[2])}</div>'
    elif extra and extra[0] == "bars":
        cols = ["0,188,212", "233,30,99", "255,235,59", "90,90,90"] if len(extra[1]) == 4 else ["200,200,200"]
        side = '<div class="bars">' + "".join(
            f'<span class="{"low" if v < 15 else ""}" style="height:{max(8, v)}%;color:rgb({c})"></span>' for v, c in zip(extra[1], cols)) + "</div>"
    style = f"--c:{rgb}"
    if R[r].get("cf", ("",))[0] == "c-wave" and not (extra and extra[0] in ("fill",)) and r != "level-wave":
        style += ";--lvl:" + {"flood": "28%", "drum": "40%", "drum-fast": "38%"}.get(r, "30%")
        attrs += " data-fill"
    if attrs.startswith(" data-fill style="):
        style += ";" + attrs.split('style="')[1].rstrip('"')
        attrs = " data-fill"
    p = prio_for(fam, r, extra, name)
    parts = R[r]
    k = lambda part: f' data-k="{parts[part][0]}"' if part in parts else ""  # noqa: E731
    cf_static = ' style="background-color:rgba(var(--c),.08)"' if "cf" in parts and parts["cf"][0] in ("c-tv",) else ""
    drops = ""
    if "dp" in parts:
        kind = parts["dp"]
        fall = " fall" if kind in ("leak", "ink") else " fall rain" if kind == "water" else " ember spark" if kind == "sparks" else " ember" if kind.startswith("embers") else ""
        drops = "".join(f'<i class="dp{fall}" style="--dx:{dx};--up:{up};--fall:{f};--dl:{dl}s;--t:{t}s"></i>' for dx, up, f, dl, t in DROPS[kind])
    if parts.get("cf", ("",))[0] == "c-wave":
        style += {"drum": ";--wvt:1.6s", "drum-fast": ";--wvt:.7s", "flood": ";--wvt:4s", "tank": ";--wvt:5s"}.get(r, "")
        style += f";--waveA:{wave_svg(rgb, .34, 180, 12)};--waveB:{wave_svg(rgb, .22, 130, 9)}"
    if parts.get("cf", ("",))[0] == "c-frost":
        style += f";--ice:{ice_svg(len(name))}"
        drops += "".join(f'<span class="fk mdi mdi-snowflake" style="left:{x}px;--sz:{sz}px;--dr:{dr};--dl:{dl}s;--t:{t}s"></span>'
                         for x, sz, dr, dl, t in FLAKES)
    return (f'<div class="cell"><div class="bn" data-r="{r}" data-p="{p}"{attrs} style="{style}" title="Tap to play it again">'
            f'<i class="cf"{k("cf")}{cf_static}></i>{drops}'
            f'<div class="sh"><i class="h"{k("h")}></i><i class="g"{k("g")}></i><span class="ic mdi mdi-{icon}"></span></div>'
            f'<div class="tx"><div class="bd"></div><div class="ms">{html.escape(msg)}</div><div class="sc">{html.escape(sec)}</div></div>'
            f'{side}<div class="x mdi mdi-close"></div>{inner}</div>'
            f'<div class="cap">{html.escape(name)} · <code>mdi:{icon}</code> · <code>{r}</code></div></div>')


def build() -> str:
    fams: dict[str, list] = {}
    for d in D:
        fams.setdefault(d[0], []).append(d)
    body = "".join(
        f'<h2>{html.escape(f)} ({len(ds)})</h2><div class="fam">{html.escape(FAMILY_NOTE[f])}</div>'
        f'<div class="grid">{"".join(banner(d) for d in ds)}</div>' for f, ds in fams.items())
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Easy Alerts &amp; Popups: animated designs</title>
<link rel="stylesheet" href="{MDI_CSS}">
<style>{CSS}
{part_css()}</style></head><body>
<div class="top"><h1>Animated banner designs ({len(D)})</h1>
<label>Animate <select data-c="run"><option value="first">First 2 seconds (default)</option><option value="always">Always</option><option value="off">Off</option></select></label>
<label>Priority <select data-c="prio"><option value="auto">Each design's own</option><option value="critical">Critical</option><option value="warning">Warning</option><option value="info">Information</option><option value="low">Low</option></select></label>
<label>Flow <select data-c="flow"><option value="1">Left to right (default)</option><option value="-1">Right to left</option></select></label>
<label>Theme <select data-c="scheme"><option value="dark">Dark</option><option value="light">Light</option></select></label>
<button class="go" id="replay">▶ Play again</button></div>
<div class="note">With "First 2 seconds", each banner plays when it scrolls into view, as it would when it appears on a
screen; tap one to play it again, or choose "Always" to watch them all. Priority sets how lively it is. Icons are
Material Design Icons (needs the internet to load). Our own designs, made to look like Anashost/HA-Animated-cards.</div>
<main>{body}</main><script>{JS}</script></body></html>"""


# ── The card's copy: custom_components/easy_alerts/frontend/easy-alert-designs.js ────────────────────────────
CARD_OUT = Path(__file__).resolve().parents[2] / "custom_components" / "easy_alerts" / "frontend" / "easy-alert-designs.js"
CLASSES = ["bn", "cf", "sh", "g", "h", "ic", "tx", "bd", "ms", "sc", "x", "val", "band", "prog-t", "prog", "bars", "low",
           "dp", "fall", "rain", "ember", "spark", "fk", "run"]
CARD_EXTRA_CSS = r"""
.ead, .ead * { box-sizing: border-box; }
.ead { pointer-events: auto; margin: 0 auto; width: 100%; max-width: 520px; text-align: left; cursor: default;
  font-family: var(--paper-font-body1_-_font-family, Roboto, sans-serif); animation: eac-ov-slidein .3s cubic-bezier(.22,1,.36,1); }
.eac-ov-h-left .ead { margin-left: 0; margin-right: auto; } .eac-ov-h-right .ead { margin-left: auto; margin-right: 0; }
.eac-ov-tap.ead { cursor: pointer; }
.ead-ic ha-icon { --mdc-icon-size: 46px; display: block; } .ead-ic img { width: 46px; height: 46px; object-fit: contain; border-radius: 8px; display: block; }
.ead-ic.ead-emoji { font-size: 40px; }
.ead-fk { --mdc-icon-size: var(--sz); }
button.ead-x { background: none; border: 0; color: inherit; cursor: pointer; padding: 0 2px; font: inherit; font-size: 16px; line-height: 1; }
.ead .eac-ov-bar { z-index: 3; }
.ead-counter { position: relative; z-index: 2; font-size: 11px; font-weight: 600; opacity: .75; padding: 3px 8px; border-radius: 10px; background: rgba(var(--c), .16); }
.ead-img { display: block; max-width: 100%; max-height: 200px; object-fit: contain; border-radius: 8px; margin-top: 6px; }
"""


def card_css() -> str:
    page, banner_css = CSS.split("/* ── The banner:", 1)
    css = "/* ── The banner:" + banner_css + "\n" + part_css()
    css = css.replace("body.light .bn", ".bn.ead-light").replace("body.light .sh .h", ".ead-light .sh .h")
    css = css.replace("background: #1c1f23; color: #e8eaed;", "background: var(--card-background-color, #1c1f23); color: var(--primary-text-color, #e8eaed);")
    css = css.replace("box-shadow: 0 8px 26px rgba(0,0,0,.4); cursor: pointer; }", "box-shadow: 0 8px 26px rgba(0,0,0,.4); }")
    for name in sorted(set(re.findall(r"@keyframes\s+([\w-]+)", css)), key=len, reverse=True):
        css = re.sub(rf"(?<![\w-]){re.escape(name)}(?![\w-])", "ead-" + name, css)
    css = re.sub(r"\.(" + "|".join(sorted(CLASSES, key=len, reverse=True)) + r")(?![\w-])",
                 lambda m: ".ead" if m.group(1) == "bn" else ".ead-" + m.group(1), css)
    css = css.replace(".ead-ic { position: relative; z-index: 2; font-size: 46px;", ".ead-ic { position: relative; z-index: 2; font-size: 46px; display: block;")
    return css + CARD_EXTRA_CSS


def slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", name.lower().replace("₂", "2").replace("°", "")).strip("-")


def card_data() -> dict:
    designs = {"soft": {"n": "Info (no animation)", "f": "Info", "r": "soft", "p": "info", "i": "mdi:information-outline"}}
    for fam, name, icon, rgb, r, msg, sec, extra in D:
        d = {"n": name, "f": fam, "i": f"mdi:{icon}", "c": rgb, "r": r, "m": msg, "s": sec, "p": prio_for(fam, r, extra, name)}
        if extra and extra[0] == "level":
            d["b"] = [[u, n, c] for u, n, c in extra[3]]
            d["u"], d["v"] = extra[2], extra[1]
        elif extra and extra[0] == "fill":
            d["fl"] = extra[1]
        designs[slug(name)] = d
    rk = {"soft": {}}
    for r, parts in R.items():
        rk[r] = {k: ("ead-" + v[0] if k != "dp" else v) for k, v in parts.items() if k in ("g", "h", "cf", "dp")}
    return {"designs": designs, "rk": rk}


CARD_JS = r"""
const INT = { critical: 1, warning: .75, info: .5, low: .35, ok: .5, style: .5, timer: .5 };
const SPD = { critical: 1.2, warning: 1, info: .85, low: .7, ok: .85, style: .85, timer: .85 };
const LVL = { flood: "28%", drum: "40%", "drum-fast": "38%" };
const WVT = { drum: "1.6s", "drum-fast": ".7s", flood: "4s", tank: "5s" };
const esc = (v) => String(v ?? "").replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]));
function bandOf(v, bands) {
  for (let i = 0; i < bands.length; i++) if (v <= bands[i][0]) return [i, bands[i][1], bands[i][2]];
  const l = bands.length - 1; return [l, bands[l][1], bands[l][2]];
}
function waveSvg(rgb, a, w, h) {
  const q = w / 4, d = `M0 ${h * .5} Q ${q} 0 ${2 * q} ${h * .5} T ${w} ${h * .5} V ${h} H 0 Z`;
  return `url('data:image/svg+xml,${encodeURIComponent(`<svg xmlns="http://www.w3.org/2000/svg" width="${w}" height="${h}"><path d="${d}" fill="rgba(${rgb},${a})"/></svg>`)}')`;
}
/** The designs to choose from: [{id, name, family, icon, color}] */
export const designList = () => Object.entries(DESIGNS).map(([id, d]) => ({ id, name: d.n, family: d.f, icon: d.i || "", color: d.c || "", message: d.m || "", secondary: d.s || "", priority: d.p || "info" }));
/**
 * A banner in one of the designs. o: { id, icon (HTML, or "" for the design's own), themeIcon, rgb (the colour when the
 * design has none of its own), msg (HTML), secondary (HTML), badge (HTML), cat, value, animate (first | always | off),
 * flow (left_to_right | right_to_left), dismissible, counter, light }. Returns the element, or null for an unknown design.
 */
export function designToast(o) {
  const D = DESIGNS[o.id];
  if (!D) return null;
  const K = RK[D.r] || {};
  let rgb = D.c || o.rgb || "33,150,243", sec = o.secondary || "", side = "", inner = "", fill = null;
  if (D.b) {
    const v = Number.isFinite(o.value) ? o.value : D.v;
    const [i, bname, c] = bandOf(v, D.b);
    rgb = c;
    if (!sec) sec = esc(bname);
    if (Number.isFinite(o.value)) side = `<div class="ead-val">${esc(o.value.toLocaleString())}<small>${esc(D.u || "")}</small></div>`;
    inner = `<div class="ead-band">${D.b.map((b) => `<i style="background:rgb(${b[2]})"></i>`).join("")}<b style="left:${((i + .5) / D.b.length * 100).toFixed(1)}%"></b></div>`;
    if (D.r === "level-wave") fill = `${Math.max(0, Math.min(100, v))}%`;
  } else if (D.fl != null) {
    fill = `${Number.isFinite(o.value) && o.value >= 0 && o.value <= 100 ? o.value : D.fl}%`;
  }
  let style = `--c:${rgb};--i:${INT[o.cat] ?? .5};--sp:${SPD[o.cat] ?? .85};--fd:${o.flow === "right_to_left" ? -1 : 1}`;
  let attrs = "";
  if (K.cf === "ead-c-wave") {
    style += `;--lvl:${fill || LVL[D.r] || "30%"};--waveA:${waveSvg(rgb, .34, 180, 12)};--waveB:${waveSvg(rgb, .22, 130, 9)}`;
    if (WVT[D.r]) style += `;--wvt:${WVT[D.r]}`;
    attrs = " data-fill";
  }
  let extra = "";
  if (K.dp) {
    const fall = K.dp === "leak" || K.dp === "ink" ? " ead-fall" : K.dp === "water" ? " ead-fall ead-rain" : K.dp === "sparks" ? " ead-ember ead-spark" : K.dp.startsWith("embers") ? " ead-ember" : "";
    extra = DROPS[K.dp].map(([dx, up, f, dl, t]) => `<i class="ead-dp${fall}" style="--dx:${dx};--up:${up};--fall:${f};--dl:${dl}s;--t:${t}s"></i>`).join("");
  }
  if (K.cf === "ead-c-frost") {
    style += `;--ice:${ICE}`;
    extra += FLAKES.map(([x, sz, dr, dl, t]) => `<ha-icon class="ead-fk" icon="mdi:snowflake" style="left:${x}px;--sz:${sz}px;--dr:${dr};--dl:${dl}s;--t:${t}s"></ha-icon>`).join("");
  }
  const k = (part) => (K[part] ? ` data-k="${K[part]}"` : "");
  const tvBg = K.cf === "ead-c-tv" ? ' style="background-color:rgba(var(--c),.08)"' : "";
  const icon = o.icon ? `<span class="ead-ic">${o.icon}</span>`
    : D.i ? `<span class="ead-ic"><ha-icon icon="${D.i}"></ha-icon></span>`
    : o.themeIcon ? `<span class="ead-ic ead-emoji">${o.themeIcon}</span>` : `<span class="ead-ic"><ha-icon icon="mdi:bell"></ha-icon></span>`;
  const el = document.createElement("div");
  el.className = `ead${o.light ? " ead-light" : ""}`;
  el.dataset.r = D.r;
  if (attrs) el.setAttribute("data-fill", "");
  el.setAttribute("style", style);
  el.innerHTML = `<i class="ead-cf"${k("cf")}${tvBg}></i>${extra}` +
    `<div class="ead-sh"><i class="ead-h"${k("h")}></i><i class="ead-g"${k("g")}></i>${icon}</div>` +
    `<div class="ead-tx">${o.badge ? `<div class="ead-bd">${o.badge}</div>` : ""}<div class="ead-ms">${o.msg}</div>${sec ? `<div class="ead-sc">${sec}</div>` : ""}</div>` +
    side + (o.counter ? `<span class="ead-counter">${esc(o.counter)}</span>` : "") +
    (o.dismissible !== false ? `<button class="eac-ov-close ead-x" title="Dismiss">✕</button>` : "") + inner;
  // How long it moves: the first 2 seconds (default), always, or not at all; reduced motion: never (CSS)
  const anim = o.animate || "first";
  if (anim !== "off") {
    el.classList.add("ead-run");
    if (anim === "first") setTimeout(() => el.classList.remove("ead-run"), 2000);
  }
  return el;
}
"""


def build_card() -> str:
    import json
    data = card_data()
    return ("// Easy Alerts & Popups: the animated banner designs (made by tools/designs/make_preview.py: edit that, not this).\n"
            "// Our own designs and CSS, made to look like Anashost/HA-Animated-cards (its code is not used here).\n"
            "// Loaded by easy-alert-card.js the first time a banner with a design is shown.\n"
            f"export const DESIGN_CSS = {json.dumps(card_css())};\n"
            f"export const DESIGNS = {json.dumps(data['designs'], ensure_ascii=False, separators=(',', ':'))};\n"
            f"const RK = {json.dumps(data['rk'], separators=(',', ':'))};\n"
            f"const DROPS = {json.dumps(DROPS, separators=(',', ':'))};\n"
            f"const FLAKES = {json.dumps(FLAKES, separators=(',', ':'))};\n"
            f"const ICE = {json.dumps(ice_svg(7))};\n" + CARD_JS)


CORE = CARD_OUT.parent / "easy-alert-card.js"
PY_META = CARD_OUT.parents[1] / "design_meta.py"
START, END = "// @design-meta-start (made by tools/designs/make_preview.py)", "// @design-meta-end"


def write_meta() -> None:
    """The designs' names, families, icons, colours and priorities: in the card's core (styles need them before the
    designs file loads) and for Home Assistant (an alert's category from its style)."""
    import json
    meta = {k: {x: v[x] for x in ("n", "f", "i", "c", "p") if x in v} for k, v in card_data()["designs"].items()}
    core = CORE.read_text(encoding="utf-8")
    a, b = core.index(START), core.index(END)
    core = core[:a] + START + "\nconst _EAD_META = " + json.dumps(meta, ensure_ascii=False, separators=(",", ":")) + ";\n" + core[b:]
    CORE.write_text(core, encoding="utf-8")
    PY_META.write_text('"""The animated designs\' priorities (made by tools/designs/make_preview.py: edit that, not this)."""\n\n'
                       "DESIGN_PRIORITY = " + json.dumps({k: v.get("p", "info") for k, v in meta.items()}, indent=0) + "\n\n"
                       "# Each design's colour (#rrggbb; level designs take theirs from the value, so they have none), and each\n"
                       "# classic theme's (THEME_META in the card): what add-ons tint with, such as Easy Alerts TV's buttons\n"
                       "DESIGN_COLOR = " + json.dumps({k: "#" + "".join(f"{int(x):02x}" for x in v["c"].split(",")) for k, v in meta.items() if v.get("c")}, indent=0) + "\n"
                       "THEME_COLOR = " + json.dumps(dict(re.findall(r'^  (\w+):\s*\{[^}]*?color: "(#[0-9a-fA-F]{6})"', core[core.index("const THEME_META = {"):core.index("\n};", core.index("const THEME_META = {"))], re.M)), indent=0) + "\n",
                       encoding="utf-8")


if __name__ == "__main__":
    write_meta()
    OUT.write_text(build(), encoding="utf-8")
    print(f"{OUT} ({OUT.stat().st_size // 1024} KB, {len(D)} designs)")
    CARD_OUT.write_text(build_card(), encoding="utf-8")
    print(f"{CARD_OUT} ({CARD_OUT.stat().st_size // 1024} KB)")
