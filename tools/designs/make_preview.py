#!/usr/bin/env python3
"""Builds the animated-designs preview (Easy Alerts & Popups, roadmap "Banner library and Animated designs" step 3).

Our own designs and CSS, inspired by the look of Anashost/HA-Animated-cards (CC BY-NC-SA 4.0: nothing is copied
from it). One banner per design in the new "Soft" style, grouped by family; controls for how long animations run
(the first 2 seconds by default, always, or off), priority (how lively) and light / dark.

    python3 tools/designs/make_preview.py            → tools/designs/preview.html
"""

from __future__ import annotations

import html
import json
from pathlib import Path

OUT = Path(__file__).with_name("preview.html")

# (family, name, emoji, colour "r,g,b", motion, message, second line, extra)
# extra: None, ("level", value, unit, [(upto, band, "r,g,b"), ...]), ("fill", percent), ("bars", [percents]),
#        ("progress", percent, "time left")
RED, ORANGE, AMBER, YELLOW = "255,82,82", "255,145,0", "255,193,7", "255,214,0"
GREEN, TEAL, CYAN, BLUE = "0,200,83", "29,233,182", "0,229,255", "68,138,255"
PURPLE, PINK, GREY, WHITE = "179,136,255", "255,64,129", "158,158,158", "236,239,241"

T_C = [(16, "Cold", "68,138,255"), (19, "Cool", "0,229,255"), (24, "Comfortable", "0,200,83"),
       (27, "Warm", "255,193,7"), (99, "Hot", "255,82,82")]
T_F = [(61, "Cold", "68,138,255"), (66, "Cool", "0,229,255"), (75, "Comfortable", "0,200,83"),
       (81, "Warm", "255,193,7"), (999, "Hot", "255,82,82")]
HUM = [(30, "Dry", "255,193,7"), (60, "Comfortable", "0,200,83"), (70, "Humid", "0,229,255"), (100, "Wet", "68,138,255")]
AQ_US = [(50, "Good", "0,200,83"), (100, "Moderate", "255,214,0"), (150, "Sensitive", "255,145,0"),
         (200, "Unhealthy", "255,82,82"), (300, "Very unhealthy", "179,136,255"), (999, "Hazardous", "136,14,79")]
AQ_EU = [(20, "Good", "0,200,83"), (40, "Fair", "29,233,182"), (50, "Moderate", "255,214,0"),
         (100, "Poor", "255,145,0"), (150, "Very poor", "255,82,82"), (999, "Extremely poor", "179,136,255")]
AQ_HOME = [(1, "Excellent", "0,200,83"), (2, "Good", "29,233,182"), (3, "Fair", "255,214,0"),
           (4, "Poor", "255,145,0"), (9, "Bad", "255,82,82")]
LUX = [(10, "Dark", "92,107,192"), (100, "Dim", "121,134,203"), (500, "Comfortable", "255,214,0"),
       (2000, "Bright", "255,193,7"), (999999, "Sunlight", "255,145,0")]
POLLEN = [(1, "Low", "0,200,83"), (2, "Moderate", "255,214,0"), (3, "High", "255,145,0"), (9, "Very high", "255,82,82")]
CO2 = [(600, "Fresh", "0,200,83"), (1000, "OK", "29,233,182"), (1500, "Stuffy", "255,193,7"),
       (2500, "High", "255,145,0"), (99999, "Ventilate now", "255,82,82")]
VOC = [(220, "Good", "0,200,83"), (660, "Moderate", "255,214,0"), (2200, "High", "255,145,0"), (99999, "Bad", "255,82,82")]
PRES = [(990, "Low (rain)", "68,138,255"), (1010, "Normal", "0,200,83"), (1025, "High (fair)", "255,193,7"),
        (9999, "Very high", "255,145,0")]
BOIL_C = [(30, "Cold", "68,138,255"), (45, "Warm", "255,193,7"), (99, "Hot", "255,82,82")]
BOIL_F = [(86, "Cold", "68,138,255"), (113, "Warm", "255,193,7"), (999, "Hot", "255,82,82")]

D = [
    # ── Security ──
    ("Security", "Doorbell", "🔔", RED, "ring", "Someone is at the front door", "Front door · just now", None),
    ("Security", "Alarm", "🚨", RED, "siren", "Alarm triggered", "Living room motion", None),
    ("Security", "Alarm (round)", "🚨", RED, "siren-ring", "Intruder alarm", "Back door opened while armed", None),
    ("Security", "Alarm panel", "🛡️", GREEN, "shield", "Alarm armed: away", "All doors closed", None),
    ("Security", "Lock", "🔒", GREEN, "lock", "Front door unlocked", "By keypad · 2 min ago", None),
    ("Security", "Open door", "🚪", ORANGE, "door", "Patio door is open", "Open for 5 min", None),
    ("Security", "Garage door", "🚗", ORANGE, "garage", "Garage door is opening", "Left door", None),
    ("Security", "Garage door (lift)", "🅿️", AMBER, "garage-lift", "Garage door open", "Since 21:40", None),
    ("Security", "Motion", "🚶", GREEN, "motion", "Motion in the hallway", "Just now", None),
    ("Security", "Motion sensor", "👁️", GREEN, "radar", "Driveway motion", "Camera 2", None),
    ("Security", "Motion sensor (sweep)", "🏃", TEAL, "sweep", "Someone in the garden", "Back yard", None),
    ("Security", "Vibration", "📳", ORANGE, "buzz", "Vibration on the window", "Office window", None),
    ("Security", "Water leak", "💧", BLUE, "drip", "Water leak under the sink", "Kitchen", None),
    ("Security", "Water leak (flood)", "🌊", BLUE, "flood", "Water on the floor", "Laundry room", None),
    ("Security", "Mailbox", "📬", AMBER, "mail", "The post has arrived", "Mailbox opened 10:42", None),
    # ── Power and devices ──
    ("Power and devices", "Smart plug", "🔌", YELLOW, "current", "Heater plug is on", "1,240 W", None),
    ("Power and devices", "Smart plug (pulse)", "🔌", AMBER, "power-pulse", "Coffee machine on", "860 W", None),
    ("Power and devices", "Plug", "🔌", GREEN, "plug-glow", "Charger plugged in", "12 W", None),
    ("Power and devices", "Charger", "🔋", GREEN, "charge", "Car is charging", "64 % · 7.2 kW", ("fill", 64)),
    ("Power and devices", "Solar panels", "☀️", AMBER, "solar", "Solar is producing", "4.6 kW", None),
    ("Power and devices", "Fan", "🌀", BLUE, "spin", "Bedroom fan is on", "Speed 2", None),
    ("Power and devices", "Fan (turbo)", "🌀", CYAN, "spin-fast", "Fan on high", "Speed 4", None),
    ("Power and devices", "Fan (breeze)", "🌬️", TEAL, "breeze", "Ceiling fan on", "Low", None),
    ("Power and devices", "Heater", "♨️", ORANGE, "heat", "Heater is on", "Office · 21 °C", None),
    ("Power and devices", "Heater (radiant)", "🌡️", RED, "radiant", "Radiator heating", "Bathroom", None),
    ("Power and devices", "Fireplace", "🔥", ORANGE, "flame", "Fireplace is lit", "Living room", None),
    ("Power and devices", "Lamp", "💡", YELLOW, "lamp", "Porch light left on", "Since 06:00", None),
    ("Power and devices", "Lamp (sweep)", "💡", AMBER, "lamp-sweep", "Reading lamp on", "Living room", None),
    ("Power and devices", "LED strip", "💡", PINK, "rgb", "LED strip is on", "Rainbow", None),
    ("Power and devices", "RGB lights", "🌈", PURPLE, "rgb-wave", "Party lights on", "Colour loop", None),
    ("Power and devices", "Projector", "📽️", PURPLE, "beam", "Projector is on", "Theater · HDMI 1", None),
    ("Power and devices", "TV", "📺", BLUE, "screen", "TV is on", "Living room", None),
    ("Power and devices", "TV (scan)", "📺", CYAN, "scanline", "Android TV playing", "Plex", None),
    ("Power and devices", "Speaker", "🔊", PURPLE, "equalizer", "Speaker playing", "Kitchen · Radio", None),
    ("Power and devices", "Router", "📶", CYAN, "signal", "Internet is down", "Router offline 3 min", None),
    ("Power and devices", "Console", "🎮", PURPLE, "controller", "PlayStation is on", "Den", None),
    ("Power and devices", "Game handheld", "🕹️", RED, "joycon", "Switch is on", "Docked", None),
    ("Power and devices", "Gaming PC", "🖥️", PINK, "rig", "Gaming PC is on", "GPU 71 °C", None),
    ("Power and devices", "PC", "💻", BLUE, "hdd", "Office PC is on", "CPU 24 %", None),
    ("Power and devices", "Home server", "🗄️", GREEN, "server", "Server backup running", "38 % done", None),
    ("Power and devices", "LED clock", "⏰", ORANGE, "pixels", "Clock shows a message", "Bin day tomorrow", None),
    # ── Appliances ──
    ("Appliances", "Washing machine", "🫧", BLUE, "drum", "Washer running", "Rinse", ("progress", 62, "32 min left")),
    ("Appliances", "Washing machine (bubbles)", "🫧", CYAN, "bubbles", "The washer is done", "Cotton 40°", None),
    ("Appliances", "Washing machine (spin)", "👕", BLUE, "drum-fast", "Washer spinning", "1,400 rpm", ("progress", 88, "6 min left")),
    ("Appliances", "Dishwasher", "🍽️", TEAL, "swash", "Dishwasher running", "Eco", ("progress", 40, "1 h 10 min left")),
    ("Appliances", "Kettle", "☕", ORANGE, "steam", "Kettle boiled", "100 °C", None),
    ("Appliances", "Fridge", "❄️", CYAN, "frost", "Freezer door open", "−14 °C and rising", None),
    ("Appliances", "Fridge (frosted)", "🧊", CYAN, "frost-glass", "Fridge too warm", "7 °C", None),
    ("Appliances", "Vacuum", "🧹", GREEN, "orbit", "Robot is cleaning", "Kitchen · 12 m²", None),
    ("Appliances", "3D printer", "🖨️", AMBER, "printhead", "Print running", "Layer 112 of 300", ("progress", 37, "2 h 4 min left")),
    ("Appliances", "3D printer (layers)", "🧱", ORANGE, "layers", "Print finished", "Benchy · 1 h 12 min", None),
    ("Appliances", "Printer", "🖨️", BLUE, "paper", "Printing", "3 of 12 pages", None),
    ("Appliances", "Printer ink (colours)", "🎨", PINK, "ink", "Ink is low", "Cyan 8 %", ("bars", [8, 54, 71, 33])),
    ("Appliances", "Printer ink (drops)", "🎨", PURPLE, "ink-drop", "Order ink", "Magenta 5 %", ("bars", [62, 5, 48, 70])),
    ("Appliances", "Printer ink (black)", "🖋️", GREY, "ink", "Black ink low", "11 %", ("bars", [11])),
    ("Appliances", "Water pump", "💧", BLUE, "pump", "Pump running", "Well · 2.1 bar", None),
    ("Appliances", "Sprinkler", "💦", BLUE, "spray", "Sprinklers on", "Front lawn · 8 min", None),
    ("Appliances", "Sprinkler (corner)", "💦", TEAL, "spray-corner", "Watering", "Back garden", None),
    ("Appliances", "Air purifier", "🌬️", TEAL, "airflow", "Purifier on", "Auto · PM2.5 12", None),
    ("Appliances", "Roller shade", "🪟", AMBER, "shade", "Shades closing", "Bedroom", None),
    ("Appliances", "Curtains", "🪟", PURPLE, "curtain", "Curtains opening", "Living room", None),
    # ── Levels ──
    ("Levels", "Temperature (°C)", "🌡️", None, "level", "Living room is warm", "", ("level", 26.4, "°C", T_C)),
    ("Levels", "Temperature (°F)", "🌡️", None, "level", "Living room is warm", "", ("level", 79, "°F", T_F)),
    ("Levels", "Humidity", "💧", None, "level-wave", "Bathroom is humid", "", ("level", 74, "%", HUM)),
    ("Levels", "Air quality (home)", "🍃", None, "level-haze", "Air quality is poor", "", ("level", 4, "", AQ_HOME)),
    ("Levels", "Air quality (EU)", "🏙️", None, "level-haze", "Outdoor air is poor", "Amsterdam", ("level", 72, "AQI", AQ_EU)),
    ("Levels", "Air quality (US)", "🏭", None, "level-haze", "Unhealthy for sensitive groups", "", ("level", 132, "AQI", AQ_US)),
    ("Levels", "CO₂", "🌫️", None, "level-rise", "Open a window", "Office", ("level", 1640, "ppm", CO2)),
    ("Levels", "VOC", "🧪", None, "level-haze", "VOCs are high", "Workshop", ("level", 900, "ppb", VOC)),
    ("Levels", "Pressure", "⏲️", None, "level", "Pressure falling", "Rain likely", ("level", 986, "mbar", PRES)),
    ("Levels", "Light (lux)", "☀️", None, "level-rays", "It's getting dark", "Living room", ("level", 42, "lx", LUX)),
    ("Levels", "Pollen: grass", "🌾", None, "pollen", "Grass pollen high", "Today", ("level", 3, "", POLLEN)),
    ("Levels", "Pollen: trees", "🌳", None, "pollen", "Tree pollen moderate", "Today", ("level", 2, "", POLLEN)),
    ("Levels", "Pollen: weeds", "🌿", None, "pollen", "Weed pollen low", "Today", ("level", 1, "", POLLEN)),
    ("Levels", "Water boiler (°C)", "♨️", None, "boil", "Hot water ready", "Boiler", ("level", 58, "°C", BOIL_C)),
    ("Levels", "Water boiler (°F)", "♨️", None, "boil", "Hot water ready", "Boiler", ("level", 136, "°F", BOIL_F)),
    ("Levels", "Water tank", "🛢️", BLUE, "tank", "Rain tank is low", "18 %", ("fill", 18)),
    ("Levels", "Fuel tank", "⛽", AMBER, "tank", "Heating oil low", "22 %", ("fill", 22)),
]

FAMILY_NOTE = {
    "Security": "The alert's icon moves: rings, flashes, sweeps and shakes. Usually critical or warning.",
    "Power and devices": "Something is on: spin, glow, flow, blink or beam.",
    "Appliances": "Running or done, with a progress bar where there is one.",
    "Levels": "The colour, glow and band follow the value. The colour comes from the band, not the design.",
}

CSS = r"""
:root { color-scheme: dark; }
* { box-sizing: border-box; }
body { margin: 0; font: 14px/1.4 system-ui, -apple-system, "Segoe UI", Roboto, sans-serif;
  background: var(--background, #111418); color: var(--foreground, #e8eaed); }
body.light { background: #f3f4f6; color: #1f2328; }
.top { position: sticky; top: 0; z-index: 5; display: flex; flex-wrap: wrap; gap: 10px 18px; align-items: center;
  padding: 12px 18px; background: inherit; border-bottom: 1px solid rgba(128,128,128,.25); }
.top h1 { font-size: 17px; margin: 0 12px 0 0; font-weight: 600; }
.top label { display: flex; gap: 6px; align-items: center; font-size: 13px; opacity: .9; }
.top select, .top button { font: inherit; font-size: 13px; padding: 5px 10px; border-radius: 8px;
  border: 1px solid rgba(128,128,128,.4); background: transparent; color: inherit; cursor: pointer; }
.top button.go { background: #039be5; border-color: #039be5; color: #fff; }
.note { padding: 10px 18px 0; font-size: 12.5px; opacity: .7; max-width: 1100px; }
main { padding: 6px 18px 40px; }
h2 { font-size: 15px; margin: 26px 0 2px; color: #ffa726; font-weight: 600; }
.fam { font-size: 12.5px; opacity: .65; margin: 0 0 12px; }
.grid { display: grid; grid-template-columns: repeat(auto-fill, minmax(380px, 1fr)); gap: 14px; }
.cell { display: flex; flex-direction: column; gap: 6px; }
.cap { font-size: 11.5px; opacity: .55; padding-left: 4px; }

/* ── The "Soft" banner ── */
.bn { --c: 68,138,255; --i: 1; --s: 1; position: relative; overflow: hidden; display: flex; align-items: center;
  gap: 14px; padding: 12px 14px 12px 12px; border-radius: 16px; min-height: 76px;
  background: linear-gradient(135deg, rgba(var(--c), .16), rgba(var(--c), .05) 60%), #191d23;
  border: 1px solid rgba(var(--c), .28); box-shadow: 0 6px 22px rgba(0,0,0,.35); color: #eef1f4; }
body.light .bn { background: linear-gradient(135deg, rgba(var(--c), .18), rgba(var(--c), .06) 60%), #fff;
  color: #1f2328; box-shadow: 0 4px 14px rgba(0,0,0,.08); }
.ic { position: relative; flex: 0 0 auto; width: 52px; height: 52px; border-radius: 50%;
  display: grid; place-items: center; background: rgba(var(--c), .2); }
.em { font-size: 26px; line-height: 1; display: block; position: relative; z-index: 2; }
.fx, .fx2 { position: absolute; inset: 0; border-radius: 50%; pointer-events: none; }
.tx { flex: 1; min-width: 0; position: relative; z-index: 2; }
.bd { font-size: 10px; letter-spacing: 1.2px; text-transform: uppercase; opacity: .7; color: rgb(var(--c)); font-weight: 600; }
body.light .bd { opacity: .9; }
.ms { font-weight: 600; font-size: 14.5px; margin: 1px 0; }
.sc { font-size: 12px; opacity: .65; }
.x { opacity: .5; font-size: 14px; align-self: flex-start; position: relative; z-index: 2; }
.val { font-weight: 700; font-size: 20px; color: rgb(var(--c)); position: relative; z-index: 2; white-space: nowrap; }
.val small { font-size: 11px; font-weight: 600; opacity: .8; margin-left: 2px; }
.band { position: absolute; left: 0; right: 0; bottom: 0; height: 4px; display: flex; opacity: .85; }
.band i { flex: 1; } .band b { position: absolute; top: -3px; width: 10px; height: 10px; border-radius: 50%;
  background: #fff; box-shadow: 0 0 0 2px rgba(var(--c), 1); transform: translateX(-50%); }
.prog { position: absolute; left: 0; bottom: 0; height: 4px; background: rgb(var(--c)); border-radius: 0 3px 3px 0; }
.prog-t { font-size: 11px; opacity: .7; white-space: nowrap; position: relative; z-index: 2; }
.fill { position: absolute; left: 0; bottom: 0; top: 0; background: linear-gradient(90deg, rgba(var(--c), .22), rgba(var(--c), .1));
  border-right: 2px solid rgba(var(--c), .6); }
.bars { display: flex; gap: 4px; align-items: flex-end; height: 34px; position: relative; z-index: 2; }
.bars span { width: 9px; border-radius: 3px; background: currentColor; display: block; }

/* ── Running ── (each design runs while its banner has .run: the first 2 s, always, or never) */
.run .fx, .run .fx2, .run .em, .run .fill, .run .bars span, .run.bn { animation-duration: calc(var(--d, 1.4s) / var(--s)); animation-iteration-count: infinite; }
@media (prefers-reduced-motion: reduce) { .bn * { animation: none !important; } }

/* Rings and halos */
@keyframes ea-ring { 0% { box-shadow: 0 0 0 0 rgba(var(--c), calc(.75 * var(--i))); } 100% { box-shadow: 0 0 0 calc(18px * var(--i)) rgba(var(--c), 0); } }
@keyframes ea-bell { 0%, 100% { transform: rotate(0); } 15% { transform: rotate(calc(18deg * var(--i))); } 30% { transform: rotate(calc(-16deg * var(--i))); } 45% { transform: rotate(calc(10deg * var(--i))); } 60% { transform: rotate(calc(-6deg * var(--i))); } 75% { transform: rotate(0); } }
.run[data-m=ring] .fx { animation-name: ea-ring; --d: 1.1s; } .run[data-m=ring] .fx2 { animation-name: ea-ring; --d: 1.1s; animation-delay: .35s; }
.run[data-m=ring] .em { animation-name: ea-bell; --d: 1.1s; transform-origin: 50% 10%; }
@keyframes ea-siren { 0%, 49% { background: rgba(255,40,40, calc(.55 * var(--i))); box-shadow: 0 0 calc(22px * var(--i)) rgba(255,40,40,.8); } 50%, 100% { background: rgba(60,110,255, calc(.55 * var(--i))); box-shadow: 0 0 calc(22px * var(--i)) rgba(60,110,255,.8); } }
.run[data-m=siren] .fx { animation-name: ea-siren; --d: .6s; animation-timing-function: steps(1); }
@keyframes ea-flashbg { 0%, 100% { background-color: #191d23; } 50% { background-color: rgba(var(--c), calc(.32 * var(--i))); } }
.run[data-m=siren-ring].bn { animation-name: ea-flashbg; --d: .9s; }
.run[data-m=siren-ring] .fx { animation-name: ea-ring; --d: .9s; }
@keyframes ea-breathe { 0%, 100% { transform: scale(1); opacity: .9; } 50% { transform: scale(calc(1 + .08 * var(--i))); opacity: 1; } }
@keyframes ea-halo { 0%, 100% { box-shadow: 0 0 0 0 rgba(var(--c), .0), 0 0 calc(8px * var(--i)) rgba(var(--c), .35); } 50% { box-shadow: 0 0 0 calc(4px * var(--i)) rgba(var(--c), .25), 0 0 calc(20px * var(--i)) rgba(var(--c), .55); } }
.run[data-m=shield] .em { animation-name: ea-breathe; --d: 2.6s; } .run[data-m=shield] .fx { animation-name: ea-halo; --d: 2.6s; }
@keyframes ea-lock { 0%, 100% { transform: translateX(0); } 20% { transform: translateX(calc(-3px * var(--i))) rotate(-6deg); } 40% { transform: translateX(calc(3px * var(--i))) rotate(6deg); } 60% { transform: translateX(calc(-2px * var(--i))); } 80% { transform: translateY(calc(-2px * var(--i))); } }
.run[data-m=lock] .em { animation-name: ea-lock; --d: 1.3s; } .run[data-m=lock] .fx { animation-name: ea-halo; --d: 1.3s; }
@keyframes ea-door { 0%, 100% { transform: perspective(80px) rotateY(0); } 50% { transform: perspective(80px) rotateY(calc(-45deg * var(--i))); } }
.run[data-m=door] .em { animation-name: ea-door; --d: 2s; transform-origin: 10% 50%; } .run[data-m=door] .fx { animation-name: ea-halo; --d: 2s; }
@keyframes ea-garage { 0%, 100% { clip-path: inset(0 0 0 0); } 50% { clip-path: inset(0 0 calc(70% * var(--i)) 0); } }
.run[data-m=garage] .em { animation-name: ea-garage; --d: 2.2s; } .run[data-m=garage] .fx { animation-name: ea-halo; --d: 2.2s; }
@keyframes ea-lift { 0%, 100% { transform: translateY(0); } 50% { transform: translateY(calc(-6px * var(--i))); } }
@keyframes ea-stripes { from { background-position: 0 0; } to { background-position: 0 12px; } }
.run[data-m=garage-lift] .em { animation-name: ea-lift; --d: 1.8s; }
.run[data-m=garage-lift] .fx { animation-name: ea-stripes; --d: .8s; animation-timing-function: linear; background: repeating-linear-gradient(0deg, rgba(var(--c), .35) 0 3px, transparent 3px 6px); opacity: calc(.6 * var(--i)); }
@keyframes ea-walk { 0%, 100% { transform: translateX(calc(-4px * var(--i))); } 50% { transform: translateX(calc(4px * var(--i))); } }
.run[data-m=motion] .em { animation-name: ea-walk; --d: .9s; } .run[data-m=motion] .fx { animation-name: ea-ring; --d: 1.8s; }
@keyframes ea-spin { to { transform: rotate(360deg); } }
.run[data-m=radar] .fx { animation-name: ea-spin; --d: 1.6s; animation-timing-function: linear;
  background: conic-gradient(from 0deg, rgba(var(--c), calc(.7 * var(--i))), transparent 30%); }
@keyframes ea-sweep { 0% { transform: translateX(-120%); } 100% { transform: translateX(120%); } }
.run[data-m=sweep] .fx { animation-name: ea-sweep; --d: 1.4s; border-radius: 0; inset: 0 -30%;
  background: linear-gradient(90deg, transparent, rgba(var(--c), calc(.55 * var(--i))), transparent); }
.run[data-m=sweep] .ic { overflow: hidden; }
@keyframes ea-buzz { 0%, 100% { transform: translate(0); } 25% { transform: translate(calc(-2px * var(--i)), calc(1px * var(--i))); } 50% { transform: translate(calc(2px * var(--i)), calc(-1px * var(--i))); } 75% { transform: translate(calc(-1px * var(--i)), calc(-1px * var(--i))); } }
.run[data-m=buzz] .em { animation-name: ea-buzz; --d: .18s; } .run[data-m=buzz] .fx { animation-name: ea-halo; --d: .9s; }
@keyframes ea-drip { 0% { transform: translateY(-6px); opacity: 0; } 30% { opacity: 1; } 100% { transform: translateY(calc(26px * var(--i))); opacity: 0; } }
.run[data-m=drip] .fx { animation-name: ea-drip; --d: 1.2s; inset: auto; left: 50%; top: 70%; width: 6px; height: 8px; margin-left: -3px;
  border-radius: 50% 50% 50% 50% / 60% 60% 40% 40%; background: rgb(var(--c)); }
.run[data-m=drip] .fx2 { animation-name: ea-ring; --d: 1.2s; }
@keyframes ea-flood { 0%, 100% { transform: translateY(18px) rotate(0); } 50% { transform: translateY(calc(18px - 8px * var(--i))) rotate(180deg); } }
.run[data-m=flood] .ic { overflow: hidden; }
.run[data-m=flood] .fx { animation-name: ea-flood; --d: 3s; animation-timing-function: linear; inset: -40%; border-radius: 42%; background: rgba(var(--c), .45); }
@keyframes ea-mail { 0% { transform: translateY(-14px); opacity: 0; } 40% { transform: translateY(2px); opacity: 1; } 55% { transform: translateY(-3px); } 70%, 100% { transform: translateY(0); } }
.run[data-m=mail] .em { animation-name: ea-mail; --d: 1.6s; }

/* Power and devices */
@keyframes ea-flow { from { background-position: 0 0; } to { background-position: 40px 0; } }
.run[data-m=current] .fx { animation-name: ea-flow; --d: .8s; animation-timing-function: linear;
  background: repeating-linear-gradient(90deg, rgba(var(--c), .0) 0 8px, rgba(var(--c), calc(.65 * var(--i))) 8px 14px, rgba(var(--c), .0) 14px 20px);
  -webkit-mask: radial-gradient(circle, transparent 54%, #000 56%); mask: radial-gradient(circle, transparent 54%, #000 56%); }
@keyframes ea-glowpulse { 0%, 100% { box-shadow: 0 0 calc(4px * var(--i)) rgba(var(--c), .3); } 50% { box-shadow: 0 0 calc(22px * var(--i)) rgba(var(--c), .9); } }
.run[data-m=power-pulse] .fx { animation-name: ea-glowpulse; --d: 1s; } .run[data-m=power-pulse] .em { animation-name: ea-breathe; --d: 1s; }
.run[data-m=plug-glow] .fx { animation-name: ea-glowpulse; --d: 2.4s; }
@keyframes ea-charge { 0% { clip-path: inset(100% 0 0 0); } 100% { clip-path: inset(0 0 0 0); } }
.run[data-m=charge] .fx { animation-name: ea-charge; --d: 1.6s; background: linear-gradient(0deg, rgba(var(--c), .7), rgba(var(--c), .15)); }
@keyframes ea-fillshine { 0%, 100% { filter: brightness(1); } 50% { filter: brightness(calc(1 + .5 * var(--i))); } }
.run[data-m=charge] .fill { animation-name: ea-fillshine; --d: 1.6s; }
@keyframes ea-rays { to { transform: rotate(360deg); } }
.run[data-m=solar] .fx { animation-name: ea-rays; --d: 6s; animation-timing-function: linear; inset: -6px;
  background: repeating-conic-gradient(rgba(var(--c), calc(.6 * var(--i))) 0 8deg, transparent 8deg 30deg);
  -webkit-mask: radial-gradient(circle, transparent 50%, #000 52%, #000 64%, transparent 66%); mask: radial-gradient(circle, transparent 50%, #000 52%, #000 64%, transparent 66%); }
.run[data-m=solar] .em { animation-name: ea-breathe; --d: 3s; }
.run[data-m=spin] .em { animation-name: ea-spin; --d: 1.2s; animation-timing-function: linear; }
.run[data-m=spin-fast] .em { animation-name: ea-spin; --d: .45s; animation-timing-function: linear; }
.run[data-m=spin-fast] .fx { animation-name: ea-halo; --d: 1s; }
@keyframes ea-stream { 0% { transform: translateX(-10px); opacity: 0; } 50% { opacity: calc(.8 * var(--i)); } 100% { transform: translateX(26px); opacity: 0; } }
.run[data-m=breeze] .em { animation-name: ea-spin; --d: 2.4s; animation-timing-function: linear; }
.run[data-m=breeze] .fx { animation-name: ea-stream; --d: 1.2s; border-radius: 2px; inset: auto; left: 60%; top: 30%; width: 18px; height: 2px; background: rgb(var(--c)); box-shadow: 0 8px 0 rgb(var(--c)), -4px 16px 0 rgb(var(--c)); }
@keyframes ea-heatwave { 0% { transform: translateY(6px) scaleY(.8); opacity: 0; } 40% { opacity: calc(.8 * var(--i)); } 100% { transform: translateY(-18px) scaleY(1.2); opacity: 0; } }
.run[data-m=heat] .fx { animation-name: ea-heatwave; --d: 1.6s; inset: auto; left: 18px; top: 4px; width: 16px; height: 20px; border-radius: 0;
  background: radial-gradient(ellipse at 50% 100%, rgba(var(--c), .9), transparent 70%); }
.run[data-m=heat] .fx2 { animation-name: ea-glowpulse; --d: 1.6s; }
.run[data-m=radiant] .fx { animation-name: ea-glowpulse; --d: 1.8s; } .run[data-m=radiant] .fx2 { animation-name: ea-ring; --d: 1.8s; }
@keyframes ea-flame { 0%, 100% { transform: scale(1) translateY(0); filter: brightness(1); } 25% { transform: scale(calc(1 + .06 * var(--i)), calc(1 - .04 * var(--i))) translateY(1px); filter: brightness(1.15); } 50% { transform: scale(calc(1 - .03 * var(--i)), calc(1 + .08 * var(--i))) translateY(-1px); } 75% { transform: scale(1.02, .98); filter: brightness(1.25); } }
@keyframes ea-ember { 0%, 100% { box-shadow: 0 0 calc(10px * var(--i)) rgba(255,120,0,.45), inset 0 -8px 14px rgba(255,90,0,.35); } 50% { box-shadow: 0 0 calc(22px * var(--i)) rgba(255,150,0,.75), inset 0 -10px 18px rgba(255,140,0,.5); } }
.run[data-m=flame] .em { animation-name: ea-flame; --d: .7s; transform-origin: 50% 90%; } .run[data-m=flame] .fx { animation-name: ea-ember; --d: 1.4s; }
.run[data-m=lamp] .fx { animation-name: ea-glowpulse; --d: 3s; } .run[data-m=lamp] .em { animation-name: ea-fillshine; --d: 3s; }
@keyframes ea-lampsweep { 0%, 100% { transform: rotate(-25deg); } 50% { transform: rotate(25deg); } }
.run[data-m=lamp-sweep] .fx { animation-name: ea-lampsweep; --d: 2.6s; transform-origin: 50% 0; inset: 40% -10px -30px; border-radius: 0 0 50% 50%;
  background: radial-gradient(ellipse at 50% 0, rgba(var(--c), calc(.55 * var(--i))), transparent 70%); }
@keyframes ea-hue { to { filter: hue-rotate(360deg); } }
.run[data-m=rgb] .fx { animation-name: ea-hue; --d: 3s; animation-timing-function: linear; box-shadow: 0 0 calc(18px * var(--i)) rgba(255,64,129,.9); background: rgba(255,64,129,.35); }
.run[data-m=rgb-wave].bn { animation-name: ea-hue; --d: 4s; animation-timing-function: linear; }
.run[data-m=rgb-wave] .fx { animation-name: ea-ring; --d: 1.2s; }
@keyframes ea-beam { 0%, 100% { opacity: calc(.35 * var(--i)); transform: scaleX(.9); } 50% { opacity: calc(.85 * var(--i)); transform: scaleX(1.05); } }
.run[data-m=beam] .fx { animation-name: ea-beam; --d: 2s; inset: 12px auto 12px 46px; width: 120px; border-radius: 0; transform-origin: 0 50%;
  background: linear-gradient(90deg, rgba(var(--c), .7), transparent); clip-path: polygon(0 40%, 100% 0, 100% 100%, 0 60%); z-index: 0; }
.run[data-m=beam] .ic { overflow: visible; }
@keyframes ea-screen { 0%, 100% { box-shadow: 0 0 calc(8px * var(--i)) rgba(var(--c), .4); background: rgba(var(--c), .18); } 33% { box-shadow: 0 0 calc(16px * var(--i)) rgba(255,145,0,.5); background: rgba(255,145,0,.18); } 66% { box-shadow: 0 0 calc(14px * var(--i)) rgba(0,200,83,.5); background: rgba(0,200,83,.16); } }
.run[data-m=screen] .fx { animation-name: ea-screen; --d: 3s; }
@keyframes ea-scan { from { transform: translateY(-100%); } to { transform: translateY(100%); } }
.run[data-m=scanline] .ic { overflow: hidden; }
.run[data-m=scanline] .fx { animation-name: ea-scan; --d: 1.4s; animation-timing-function: linear; border-radius: 0;
  background: linear-gradient(180deg, transparent 40%, rgba(var(--c), calc(.7 * var(--i))) 50%, transparent 60%); }
@keyframes ea-eq1 { 0%, 100% { height: 30%; } 50% { height: 90%; } } @keyframes ea-eq2 { 0%, 100% { height: 80%; } 50% { height: 25%; } }
.run[data-m=equalizer] .fx { animation-name: ea-eq1; --d: .7s; inset: auto; bottom: 8px; left: 12px; width: 5px; height: 40%; border-radius: 2px; background: rgb(var(--c));
  box-shadow: 9px 0 0 rgb(var(--c)), 18px 0 0 rgb(var(--c)), 27px 0 0 rgb(var(--c)); }
.run[data-m=equalizer] .fx2 { animation-name: ea-eq2; --d: .55s; inset: auto; bottom: 8px; left: 16px; width: 5px; height: 60%; border-radius: 2px; background: rgba(var(--c), .7); box-shadow: 18px 0 0 rgba(var(--c), .7); }
.run[data-m=equalizer] .em { opacity: .25; }
@keyframes ea-signal { 0% { box-shadow: 0 0 0 0 rgba(var(--c), .9); opacity: 1; } 100% { box-shadow: 0 0 0 calc(14px * var(--i)) rgba(var(--c), 0); opacity: 1; } }
.run[data-m=signal] .fx { animation-name: ea-signal; --d: 1.4s; } .run[data-m=signal] .fx2 { animation-name: ea-signal; --d: 1.4s; animation-delay: .45s; }
@keyframes ea-blinkdot { 0%, 100% { opacity: .2; } 50% { opacity: 1; } }
.run[data-m=controller] .em { animation-name: ea-buzz; --d: .25s; } .run[data-m=controller] .fx { animation-name: ea-halo; --d: 1.5s; }
.run[data-m=controller] .fx2 { animation-name: ea-blinkdot; --d: .9s; inset: auto; right: 2px; top: 4px; width: 8px; height: 8px; background: rgb(var(--c)); box-shadow: 0 0 8px rgb(var(--c)); }
@keyframes ea-joy { 0%, 49% { box-shadow: -6px 0 calc(12px * var(--i)) rgba(255,64,64,.8), 6px 0 calc(4px * var(--i)) rgba(60,140,255,.3); } 50%, 100% { box-shadow: -6px 0 calc(4px * var(--i)) rgba(255,64,64,.3), 6px 0 calc(12px * var(--i)) rgba(60,140,255,.8); } }
.run[data-m=joycon] .fx { animation-name: ea-joy; --d: 1s; animation-timing-function: steps(1); }
.run[data-m=rig] .fx { animation-name: ea-hue; --d: 2.5s; animation-timing-function: linear; background: conic-gradient(#ff4081, #7c4dff, #00e5ff, #00e676, #ffea00, #ff4081);
  -webkit-mask: radial-gradient(circle, transparent 58%, #000 60%); mask: radial-gradient(circle, transparent 58%, #000 60%); }
@keyframes ea-hdd { 0%, 20%, 40%, 100% { opacity: .15; } 10%, 30%, 70% { opacity: 1; } }
.run[data-m=hdd] .fx { animation-name: ea-hdd; --d: 1.3s; inset: auto; right: 4px; bottom: 6px; width: 7px; height: 7px; background: rgb(var(--c)); box-shadow: 0 0 8px rgb(var(--c)); }
.run[data-m=hdd] .fx2 { animation-name: ea-glowpulse; --d: 3s; }
.run[data-m=server] .fx { animation-name: ea-hdd; --d: 1s; inset: auto; left: 8px; bottom: 6px; width: 5px; height: 5px; background: rgb(var(--c));
  box-shadow: 8px 0 0 rgba(var(--c), .6), 16px 0 0 rgb(var(--c)), 24px 0 0 rgba(var(--c), .4), 32px 0 0 rgb(var(--c)); }
.run[data-m=server] .fx2 { animation-name: ea-blinkdot; --d: .7s; inset: auto; left: 12px; bottom: 14px; width: 5px; height: 5px; background: rgb(255,193,7); }
@keyframes ea-pixels { from { background-position: 0 0; } to { background-position: -32px 0; } }
.run[data-m=pixels] .fx { animation-name: ea-pixels; --d: 1.2s; animation-timing-function: steps(8); border-radius: 8px; inset: 16px 6px;
  background-image: radial-gradient(circle, rgba(var(--c), calc(.9 * var(--i))) 1.4px, transparent 1.8px); background-size: 4px 4px; opacity: .8; }
.run[data-m=pixels] .em { opacity: .3; }

/* Appliances */
.run[data-m=drum] .em { animation-name: ea-spin; --d: 1.4s; animation-timing-function: linear; }
.run[data-m=drum-fast] .em { animation-name: ea-spin; --d: .4s; animation-timing-function: linear; } .run[data-m=drum-fast] .fx { animation-name: ea-buzz; --d: .15s; box-shadow: 0 0 0 2px rgba(var(--c), .35); }
@keyframes ea-bubble { 0% { transform: translateY(10px) scale(.4); opacity: 0; } 30% { opacity: calc(.9 * var(--i)); } 100% { transform: translateY(-22px) scale(1); opacity: 0; } }
.run[data-m=bubbles] .fx { animation-name: ea-bubble; --d: 1.6s; inset: auto; left: 12px; top: 30px; width: 9px; height: 9px; border: 1.5px solid rgb(var(--c)); background: transparent; }
.run[data-m=bubbles] .fx2 { animation-name: ea-bubble; --d: 1.6s; animation-delay: .6s; inset: auto; left: 32px; top: 34px; width: 7px; height: 7px; border: 1.5px solid rgb(var(--c)); }
@keyframes ea-swash { 0%, 100% { transform: rotate(-30deg); } 50% { transform: rotate(30deg); } }
.run[data-m=swash] .ic { overflow: hidden; }
.run[data-m=swash] .fx { animation-name: ea-swash; --d: 1.1s; inset: 50% -20% -40%; border-radius: 40% 40% 0 0; background: rgba(var(--c), calc(.45 * var(--i))); transform-origin: 50% 0; }
@keyframes ea-steam { 0% { transform: translateY(0) scale(.6); opacity: 0; } 30% { opacity: calc(.7 * var(--i)); } 100% { transform: translateY(-24px) scale(1.4); opacity: 0; } }
.run[data-m=steam] .fx { animation-name: ea-steam; --d: 1.8s; inset: auto; left: 18px; top: -2px; width: 14px; height: 14px; background: rgba(236,239,241,.7); filter: blur(3px); }
.run[data-m=steam] .fx2 { animation-name: ea-steam; --d: 1.8s; animation-delay: .7s; inset: auto; left: 26px; top: 0; width: 10px; height: 10px; background: rgba(236,239,241,.6); filter: blur(3px); }
@keyframes ea-frost { 0%, 100% { opacity: .25; transform: scale(.8) rotate(0); } 50% { opacity: calc(1 * var(--i)); transform: scale(1.1) rotate(30deg); } }
.run[data-m=frost] .fx { animation-name: ea-frost; --d: 2s; inset: -4px;
  background: radial-gradient(circle at 20% 25%, #fff 1.2px, transparent 2px), radial-gradient(circle at 80% 30%, #fff 1px, transparent 2px), radial-gradient(circle at 70% 80%, #fff 1.4px, transparent 2px), radial-gradient(circle at 25% 75%, #fff 1px, transparent 2px); }
.run[data-m=frost] .fx2 { animation-name: ea-halo; --d: 2s; }
.frost-glass { backdrop-filter: blur(6px); }
.run[data-m=frost-glass].bn { animation-name: ea-frostbg; --d: 3s; }
@keyframes ea-frostbg { 0%, 100% { box-shadow: 0 6px 22px rgba(0,0,0,.35), inset 0 0 0 0 rgba(var(--c), 0); } 50% { box-shadow: 0 6px 22px rgba(0,0,0,.35), inset 0 0 calc(30px * var(--i)) rgba(var(--c), .25); } }
.run[data-m=frost-glass] .fx { animation-name: ea-frost; --d: 3s; inset: -4px; background: radial-gradient(circle at 30% 30%, #fff 1.2px, transparent 2px), radial-gradient(circle at 70% 60%, #fff 1px, transparent 2px); }
@keyframes ea-orbit { from { transform: rotate(0) translateX(calc(20px * var(--i))) rotate(0); } to { transform: rotate(360deg) translateX(calc(20px * var(--i))) rotate(-360deg); } }
.run[data-m=orbit] .em { animation-name: ea-orbit; --d: 3s; animation-timing-function: linear; font-size: 18px; }
.run[data-m=orbit] .fx { box-shadow: inset 0 0 0 1px rgba(var(--c), .4); }
@keyframes ea-head { 0%, 100% { transform: translateX(-12px); } 50% { transform: translateX(12px); } }
.run[data-m=printhead] .fx { animation-name: ea-head; --d: .9s; inset: auto; left: 22px; top: 14px; width: 8px; height: 6px; border-radius: 2px; background: rgb(var(--c)); box-shadow: 0 0 6px rgb(var(--c)); }
.run[data-m=printhead] .em { opacity: .5; }
@keyframes ea-layers { 0% { clip-path: inset(100% 0 0 0); } 100% { clip-path: inset(0 0 0 0); } }
.run[data-m=layers] .em { animation-name: ea-layers; --d: 2.2s; animation-timing-function: steps(6); }
.run[data-m=layers] .fx { animation-name: ea-halo; --d: 2.2s; }
@keyframes ea-paper { 0% { transform: translateY(-14px); opacity: 0; } 30% { opacity: 1; } 100% { transform: translateY(12px); opacity: 0; } }
.run[data-m=paper] .fx { animation-name: ea-paper; --d: 1.2s; inset: auto; left: 17px; top: 20px; width: 18px; height: 12px; border-radius: 1px; background: #fff; opacity: .9; }
@keyframes ea-inkbar { 0%, 100% { filter: brightness(1); } 50% { filter: brightness(calc(1 + .8 * var(--i))); } }
.run[data-m=ink] .bars span.low { animation-name: ea-inkbar; --d: .8s; }
@keyframes ea-inkdrop { 0% { transform: translateY(-8px) scale(.7); opacity: 0; } 30% { opacity: 1; } 100% { transform: translateY(20px) scale(1); opacity: 0; } }
.run[data-m=ink-drop] .fx { animation-name: ea-inkdrop; --d: 1.2s; inset: auto; left: 22px; top: 18px; width: 8px; height: 10px; border-radius: 50% 50% 50% 50% / 60% 60% 40% 40%; background: rgb(var(--c)); }
.run[data-m=ink-drop] .bars span.low { animation-name: ea-inkbar; --d: .8s; }
@keyframes ea-pump { 0%, 100% { transform: scale(1); } 30% { transform: scale(calc(1 + .14 * var(--i))); } 60% { transform: scale(.96); } }
.run[data-m=pump] .em { animation-name: ea-pump; --d: .9s; } .run[data-m=pump] .fx { animation-name: ea-ring; --d: .9s; }
@keyframes ea-spray { 0% { transform: scale(.3); opacity: 0; } 30% { opacity: calc(.9 * var(--i)); } 100% { transform: scale(1.5); opacity: 0; } }
.run[data-m=spray] .fx { animation-name: ea-spray; --d: 1.3s; inset: -8px;
  background: radial-gradient(circle at 50% 0, rgb(var(--c)) 1.5px, transparent 2.5px) 0 0 / 12px 12px; -webkit-mask: radial-gradient(circle, #000 40%, transparent 72%); mask: radial-gradient(circle, #000 40%, transparent 72%); }
.run[data-m=spray-corner] .fx { animation-name: ea-spray; --d: 1.3s; inset: -14px auto auto -14px; width: 40px; height: 40px;
  background: radial-gradient(circle at 50% 0, rgb(var(--c)) 1.5px, transparent 2.5px) 0 0 / 10px 10px; }
.run[data-m=spray-corner] .em { animation-name: ea-lift; --d: 1.3s; }
@keyframes ea-air { 0% { transform: translateY(10px); opacity: 0; } 40% { opacity: calc(.8 * var(--i)); } 100% { transform: translateY(-22px); opacity: 0; } }
.run[data-m=airflow] .fx { animation-name: ea-air; --d: 1.5s; inset: auto; left: 10px; top: 20px; width: 32px; height: 14px; border-radius: 50%;
  border-top: 2px solid rgb(var(--c)); background: transparent; }
.run[data-m=airflow] .fx2 { animation-name: ea-air; --d: 1.5s; animation-delay: .5s; inset: auto; left: 14px; top: 24px; width: 24px; height: 10px; border-radius: 50%; border-top: 2px solid rgba(var(--c), .7); }
@keyframes ea-shade { 0%, 100% { clip-path: inset(0 0 100% 0); } 50% { clip-path: inset(0 0 calc(100% - 100% * var(--i)) 0); } }
.run[data-m=shade] .ic { overflow: hidden; }
.run[data-m=shade] .fx { animation-name: ea-shade; --d: 2.4s; border-radius: 0; background: repeating-linear-gradient(180deg, rgba(var(--c), .55) 0 4px, rgba(var(--c), .3) 4px 6px); }
@keyframes ea-curtl { 0%, 100% { transform: translateX(0); } 50% { transform: translateX(calc(-14px * var(--i))); } }
@keyframes ea-curtr { 0%, 100% { transform: translateX(0); } 50% { transform: translateX(calc(14px * var(--i))); } }
.run[data-m=curtain] .ic { overflow: hidden; }
.run[data-m=curtain] .fx { animation-name: ea-curtl; --d: 2.4s; inset: 0 50% 0 0; border-radius: 0; background: repeating-linear-gradient(90deg, rgba(var(--c), .6) 0 3px, rgba(var(--c), .35) 3px 6px); }
.run[data-m=curtain] .fx2 { animation-name: ea-curtr; --d: 2.4s; inset: 0 0 0 50%; border-radius: 0; background: repeating-linear-gradient(90deg, rgba(var(--c), .6) 0 3px, rgba(var(--c), .35) 3px 6px); }

/* Levels: the colour is the band's */
.run[data-m=level] .fx { animation-name: ea-halo; --d: 2.4s; }
@keyframes ea-wave { 0%, 100% { transform: translateY(22px) rotate(0); } 50% { transform: translateY(18px) rotate(180deg); } }
.run[data-m=level-wave] .ic { overflow: hidden; }
.run[data-m=level-wave] .fx { animation-name: ea-wave; --d: 4s; animation-timing-function: linear; inset: -50%; border-radius: 42%; background: rgba(var(--c), .4); }
@keyframes ea-haze { 0%, 100% { transform: translateX(-6px); opacity: calc(.3 * var(--i)); } 50% { transform: translateX(6px); opacity: calc(.7 * var(--i)); } }
.run[data-m=level-haze] .fx { animation-name: ea-haze; --d: 3s; inset: -4px; filter: blur(5px); background: radial-gradient(circle at 30% 40%, rgba(var(--c), .9), transparent 60%), radial-gradient(circle at 70% 60%, rgba(var(--c), .7), transparent 55%); }
.run[data-m=level-haze] .fx2 { animation-name: ea-halo; --d: 3s; }
.run[data-m=level-rise] .fx { animation-name: ea-steam; --d: 2s; inset: auto; left: 16px; top: 4px; width: 18px; height: 18px; background: rgba(var(--c), .6); filter: blur(4px); }
.run[data-m=level-rise] .fx2 { animation-name: ea-halo; --d: 2s; }
.run[data-m=level-rays] .fx { animation-name: ea-rays; --d: 8s; animation-timing-function: linear; inset: -6px;
  background: repeating-conic-gradient(rgba(var(--c), calc(.55 * var(--i))) 0 6deg, transparent 6deg 24deg);
  -webkit-mask: radial-gradient(circle, transparent 50%, #000 52%, #000 64%, transparent 66%); mask: radial-gradient(circle, transparent 50%, #000 52%, #000 64%, transparent 66%); }
@keyframes ea-pollen { 0% { transform: translate(0, 8px); opacity: 0; } 40% { opacity: calc(.9 * var(--i)); } 100% { transform: translate(10px, -18px); opacity: 0; } }
.run[data-m=pollen] .fx { animation-name: ea-pollen; --d: 2.2s; inset: auto; left: 10px; top: 26px; width: 5px; height: 5px; background: rgb(var(--c));
  box-shadow: 14px 6px 0 rgba(var(--c), .8), 26px -4px 0 rgba(var(--c), .6); }
.run[data-m=pollen] .fx2 { animation-name: ea-halo; --d: 2.2s; }
.run[data-m=boil] .fx { animation-name: ea-bubble; --d: 1.2s; inset: auto; left: 14px; top: 32px; width: 7px; height: 7px; border: 1.5px solid rgb(var(--c)); }
.run[data-m=boil] .fx2 { animation-name: ea-bubble; --d: 1.2s; animation-delay: .5s; inset: auto; left: 30px; top: 34px; width: 6px; height: 6px; border: 1.5px solid rgb(var(--c)); }
@keyframes ea-slosh { 0%, 100% { transform: skewY(0); } 50% { transform: skewY(calc(3deg * var(--i))); } }
.run[data-m=tank] .fill { animation-name: ea-slosh; --d: 2.4s; transform-origin: 0 100%; }
.run[data-m=tank] .fx { animation-name: ea-halo; --d: 2.4s; }
"""

JS = r"""
const $ = (s) => document.querySelectorAll(s);
const ctl = { run: 'first', prio: 'auto', scheme: 'dark' };
const INT = { critical: 1, warning: .75, info: .5, low: .35 };
const SPD = { critical: 1.25, warning: 1, info: .8, low: .7 };
let timers = [];
function apply() {
  document.body.classList.toggle('light', ctl.scheme === 'light');
  timers.forEach(clearTimeout); timers = [];
  for (const b of $('.bn')) {
    const p = ctl.prio === 'auto' ? b.dataset.p : ctl.prio;
    b.style.setProperty('--i', INT[p]); b.style.setProperty('--s', SPD[p]);
    b.querySelector('.bd').textContent = { critical: 'Critical', warning: 'Warning', info: 'Information', low: 'Low' }[p];
    b.classList.remove('run'); void b.offsetWidth;
    if (ctl.run !== 'off') b.classList.add('run');
  }
  if (ctl.run === 'first') { seen.clear(); $('.bn').forEach((b) => { b.classList.remove('run'); if (visible.has(b)) play(b); }); }
}
// "First 2 seconds": each banner plays its 2 seconds when it comes into view (as one would when it appears)
const visible = new Set(), seen = new Set();
function play(b) {
  b.classList.remove('run'); void b.offsetWidth; b.classList.add('run'); seen.add(b);
  timers.push(setTimeout(() => b.classList.remove('run'), 2000));
}
const io = new IntersectionObserver((es) => es.forEach((e) => {
  if (e.isIntersecting) { visible.add(e.target); if (ctl.run === 'first' && !seen.has(e.target)) play(e.target); }
  else { visible.delete(e.target); seen.delete(e.target); }
}), { threshold: .6 });
$('.bn').forEach((b) => io.observe(b));
for (const s of $('select[data-c]')) s.addEventListener('change', () => { ctl[s.dataset.c] = s.value; apply(); });
document.getElementById('replay').addEventListener('click', apply);
for (const b of $('.bn')) b.addEventListener('click', () => { // replay one
  b.classList.remove('run'); void b.offsetWidth; if (ctl.run === 'off') return; b.classList.add('run');
  if (ctl.run === 'first') setTimeout(() => b.classList.remove('run'), 2000);
});
apply();
"""


def band_of(value: float, bands: list) -> tuple[int, str, str]:
    for i, (upto, name, rgb) in enumerate(bands):
        if value <= upto:
            return i, name, rgb
    return len(bands) - 1, bands[-1][1], bands[-1][2]


def prio_for(family: str, motion: str, extra) -> str:
    if motion in ("ring", "siren", "siren-ring", "drip", "flood", "lock") or family == "Security" and motion in ("door", "garage", "buzz"):
        return "critical" if motion in ("siren", "siren-ring", "drip", "flood", "ring") else "warning"
    if family == "Levels" and extra and extra[0] == "level":
        i, _, _ = band_of(extra[1], extra[3])
        return ["info", "info", "warning", "warning", "critical", "critical"][min(i, 5)] if len(extra[3]) > 4 else ["info", "warning", "critical", "critical"][min(i, 3)]
    if motion in ("signal", "ink", "ink-drop", "frost", "frost-glass", "tank"):
        return "warning"
    return "info"


def banner(d: tuple) -> str:
    fam, name, emoji, rgb, motion, msg, sec, extra = d
    side, inner = "", ""
    if extra and extra[0] == "level":
        _, value, unit, bands = extra
        i, bname, rgb = band_of(value, bands)
        sec = f"{bname}{' · ' + sec if sec else ''}"
        side = f'<div class="val">{value:,}<small>{html.escape(unit)}</small></div>'.replace(",", ",")
        n = len(bands)
        lo = 0
        stops = "".join(f'<i style="background:rgb({b[2]})"></i>' for b in bands)
        inner = f'<div class="band">{stops}<b style="left:{(i + .5) / n * 100:.1f}%"></b></div>'
    elif extra and extra[0] == "fill":
        inner = f'<div class="fill" style="width:{extra[1]}%"></div>'
    elif extra and extra[0] == "progress":
        inner = f'<div class="prog" style="width:{extra[1]}%"></div>'
        side = f'<div class="prog-t">{html.escape(extra[2])}</div>'
    elif extra and extra[0] == "bars":
        cols = ["0,229,255", "255,64,129", "255,214,0", "120,120,120"] if len(extra[1]) == 4 else ["90,90,90"]
        side = '<div class="bars">' + "".join(
            f'<span class="{"low" if v < 15 else ""}" style="height:{max(8, v)}%;color:rgb({c})"></span>' for v, c in zip(extra[1], cols)) + "</div>"
    p = prio_for(fam, motion, extra)
    glass = " frost-glass" if motion == "frost-glass" else ""
    return (f'<div class="cell"><div class="bn{glass}" data-m="{motion}" data-p="{p}" style="--c:{rgb}" title="Tap to play it again">{inner}'
            f'<div class="ic"><span class="em">{emoji}</span><i class="fx"></i><i class="fx2"></i></div>'
            f'<div class="tx"><div class="bd"></div><div class="ms">{html.escape(msg)}</div>'
            f'<div class="sc">{html.escape(sec)}</div></div>{side}<div class="x">✕</div></div>'
            f'<div class="cap">{html.escape(name)} · <code>{motion}</code></div></div>')


def build() -> str:
    fams: dict[str, list] = {}
    for d in D:
        fams.setdefault(d[0], []).append(d)
    body = "".join(
        f'<h2>{html.escape(f)} ({len(ds)})</h2><div class="fam">{html.escape(FAMILY_NOTE[f])}</div>'
        f'<div class="grid">{"".join(banner(d) for d in ds)}</div>' for f, ds in fams.items())
    return f"""<!doctype html><html><head><meta charset="utf-8"><title>Easy Alerts &amp; Popups: animated designs</title>
<style>{CSS}</style></head><body>
<div class="top"><h1>Animated banner designs ({len(D)})</h1>
<label>Animate <select data-c="run"><option value="first">First 2 seconds (default)</option><option value="always">Always</option><option value="off">Off</option></select></label>
<label>Priority <select data-c="prio"><option value="auto">Each design's own</option><option value="critical">Critical</option><option value="warning">Warning</option><option value="info">Information</option><option value="low">Low</option></select></label>
<label>Theme <select data-c="scheme"><option value="dark">Dark</option><option value="light">Light</option></select></label>
<button class="go" id="replay">▶ Play again</button></div>
<div class="note">The new "Soft" banner style, one per design. With "First 2 seconds", each banner plays when it
scrolls into view, as it would when it appears on a screen; tap one to play it again, or choose "Always" to watch them all. Priority sets how lively
it is. Icons here are emoji; in Home Assistant they're the alert's own icon (mdi, emoji or a picture).
Our own designs, inspired by the look of Anashost/HA-Animated-cards.</div>
<main>{body}</main><script>{JS}</script></body></html>"""


if __name__ == "__main__":
    OUT.write_text(build(), encoding="utf-8")
    print(f"{OUT} ({OUT.stat().st_size // 1024} KB, {len(D)} designs)")
