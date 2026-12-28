#!/usr/bin/env python3
"""Power mode (saver, balanced, performance) and the fan switch of HP and MSI laptops.

  power-mode.py            the button in the bar: prints an icon, and the popup text on the error channel (that is how tint2 reads it)
  power-mode.py menu       choose from a list
  power-mode.py next       next power mode
  power-mode.py fan        fan: automatic / full speed
  power-mode.py fan-state  prints "automatic", "full speed" or "not available"
"""
import glob, os, subprocess, sys
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

NAME, PATH = "org.freedesktop.UPower.PowerProfiles", "/org/freedesktop/UPower/PowerProfiles"
LABEL = {"power-saver": ("Saver", "󰌪"), "balanced": ("Balanced", "󰾅"), "performance": ("Performance", "󰓅")}
FAN = "󰈐"
MSI = "/sys/devices/platform/msi-ec/cooler_boost"      # there only with the msi-ec driver
CHANGED = (os.environ.get("XDG_RUNTIME_DIR") or "/tmp") + "/power-mode-changed"      # touched so the bar looks again


def ask(what, args, kind=None):
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
        return bus.call_sync(NAME, PATH, "org.freedesktop.DBus.Properties", what, args, kind and GLib.VariantType(kind), 0, 5000, None).unpack()
    except GLib.Error:
        return None


def modes():
    """(the mode in use, all modes this laptop has)"""
    got = ask("GetAll", GLib.Variant("(s)", (NAME,)), "(a{sv})")
    if not got:
        return None, []
    have = [p["Profile"] for p in got[0].get("Profiles", [])]
    return got[0].get("ActiveProfile"), [m for m in LABEL if m in have]


def set_mode(mode):
    ask("Set", GLib.Variant("(ssv)", (NAME, "ActiveProfile", GLib.Variant("s", mode))))
    now = modes()[0]
    show(LABEL[mode][0] + " mode" if now == mode else "Power mode could not be changed")


def read(path):
    try:
        with open(path) as f:
            return f.read().strip()
    except OSError:
        return ""


def fan_file():
    for name in glob.glob("/sys/class/hwmon/hwmon*/name"):
        path = os.path.join(os.path.dirname(name), "pwm1_enable")
        if read(name) == "hp" and os.path.exists(path):
            return path
    return MSI if os.path.exists(MSI) else None


def fan_state():
    value = read(fan_file() or "")
    return "not available" if value == "" else "full speed" if value in ("0", "on") else "automatic"


def toggle_fan():
    path = fan_file()
    if not path:
        return show("This laptop has no fan switch")
    if not os.access(path, os.W_OK):
        script = os.path.join(os.path.dirname(os.path.dirname(os.path.realpath(__file__))), "fan.fish").replace(os.path.expanduser("~"), "~")
        return subprocess.run(["notify-send", "The fan needs a one-time permission", f"Run this in a terminal: {script}"])
    full, auto = ("on", "off") if path == MSI else ("0", "2")          # auto = the laptop decides
    want = auto if read(path) == full else full
    try:
        with open(path, "w") as f:
            f.write(want)
    except OSError:
        return show("The fan could not be changed")
    with open(CHANGED, "w"):
        pass
    show("Fan " + fan_state())


def show(text):
    subprocess.run(["dunstify", "-a", "osd", "-t", "1500", "-h", "string:x-dunst-stack-tag:osd", text])


def menu():
    now, have = modes()
    rows = [LABEL[m][0] + ("  (now)" if m == now else "") for m in have]
    fan = fan_state()
    if fan != "not available":
        speed = read(os.path.join(os.path.dirname(fan_file()), "fan1_input"))
        rows.append(f"Fan: {fan}" + (f", {speed} turns/min" if speed not in ("", "0") else ""))
    if not rows:
        return show("Power modes are not available")
    active = ["-a", str(have.index(now)), "-selected-row", str(have.index(now))] if now in have else []
    pick = subprocess.run(["rofi", "-dmenu", "-i", "-p", "Power mode", "-format", "i", "-no-custom", *active, "-theme-str",
                           f"window {{ width: 420px; }} listview {{ lines: {len(rows)}; }}"], input="\n".join(rows), capture_output=True, text=True).stdout.strip()
    if pick.isdigit():
        if int(pick) < len(have):
            set_mode(have[int(pick)])
        else:
            toggle_fan()


def bar():
    last = [None]
    try:                                              # makes the icons of the bar equally wide, see icon-widths.py
        with open(os.path.dirname(os.path.dirname(os.path.realpath(__file__))) + "/.icons") as f:
            space = {s: gaps for s, *gaps in (line.rstrip("\n").split("\t") for line in f)}
    except OSError:
        space = {}

    def draw(*_):
        now, fan = modes()[0], fan_state()
        label, icon = LABEL.get(now, ("not available", LABEL["balanced"][1]))
        text = f"{icon} {FAN}" if fan == "full speed" else icon.join(space.get(icon, ("", "")))
        tip = f"Power mode: {label}" + (f", fan {fan}" if fan != "not available" else "")
        if (text, tip) != last[0]:
            last[0] = text, tip
            sys.stderr.write("\x1b[2J" + tip)
            sys.stderr.flush()
            print(text, flush=True)
        return now is None                            # at login the service may need a moment: try again until it answers

    with open(CHANGED, "a"):
        pass
    if draw():
        GLib.timeout_add_seconds(5, draw)
    keep = []
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SYSTEM)
        bus.signal_subscribe(NAME, "org.freedesktop.DBus.Properties", "PropertiesChanged", PATH, None, 0, lambda *_: draw() and None)
        # the laptop puts the fan back to automatic when it sleeps
        bus.signal_subscribe("org.freedesktop.login1", "org.freedesktop.login1.Manager", "PrepareForSleep", None, None, 0,
                             lambda *a: a[5].unpack()[0] or GLib.timeout_add_seconds(3, lambda: draw() and False))
        keep.append(bus)
    except GLib.Error:
        pass
    watch = Gio.File.new_for_path(CHANGED).monitor_file(0, None)
    watch.connect("changed", lambda *_: draw() and None)
    keep.append(watch)
    loop = GLib.MainLoop()
    GLib.io_add_watch(1, GLib.PRIORITY_DEFAULT, GLib.IOCondition.HUP | GLib.IOCondition.ERR, lambda *_: loop.quit())     # the bar is gone
    loop.run()


what = sys.argv[1] if len(sys.argv) > 1 else "bar"
if what == "bar":
    bar()
elif what == "menu":
    menu()
elif what == "fan":
    toggle_fan()
elif what == "fan-state":
    print(fan_state())
elif what == "next":
    now, have = modes()
    if have:
        set_mode(have[(have.index(now) + 1) % len(have) if now in have else 0])
    else:
        show("Power modes are not available")
