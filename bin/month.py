#!/usr/bin/env python3
"""A small calendar above the clock. Press the shortcut again, press Esc or click elsewhere to close it."""
import os, signal, subprocess, sys, time
CLOSED = (os.environ.get("XDG_RUNTIME_DIR") or "/tmp") + "/calendar-closed"
# the shortcut (or a click on the clock) takes focus away and closes the calendar first: then this press meant "close"
if os.path.exists(CLOSED) and time.time() - os.path.getmtime(CLOSED) < 0.5:
    sys.exit()
me = subprocess.run(["pgrep", "-f", r"^\S*python\S* \S*bin/month\.py$"], capture_output=True, text=True).stdout.split()
others = [int(p) for p in me if int(p) not in (os.getpid(), os.getppid())]
if others:
    for p in others:
        try:
            os.kill(p, signal.SIGTERM)
        except OSError:
            pass
    sys.exit()
import datetime
import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, Gtk

# the first day of the week, as the system language has it (0 = Monday)
info = dict(l.split("=", 1) for l in subprocess.run(["locale", "-k", "LC_TIME"], capture_output=True, text=True).stdout.splitlines() if "=" in l)
try:
    monday_first = info["week-1stday"] == "19971201"
    first = (int(info["first_weekday"]) - 1 + (0 if monday_first else 6)) % 7
except (KeyError, ValueError):
    first = 0
today = datetime.date.today()
shown = [today.year, today.month]
grid = Gtk.Grid(column_homogeneous=True)
title = Gtk.Label(name="month")


def fill():
    for old in grid.get_children():
        grid.remove(old)
    title.set_text(datetime.date(*shown, 1).strftime("%B %Y"))
    start = datetime.date(*shown, 1)
    start -= datetime.timedelta((start.weekday() - first) % 7)
    days = [start + datetime.timedelta(n) for n in range(42)]      # always six rows, so nothing jumps
    for n, d in enumerate(days):
        if n < 7:
            head = Gtk.Label(label=d.strftime("%a"))
            head.get_style_context().add_class("head")
            grid.attach(head, n, 0, 1, 1)
        day = Gtk.Label(label=str(d.day))
        if d.month != shown[1]:
            day.get_style_context().add_class("other")
        if d == today:
            day.get_style_context().add_class("today")
        grid.attach(day, n % 7, n // 7 + 1, 1, 1)
    grid.show_all()


def turn(by):
    n = shown[0] * 12 + shown[1] - 1 + by
    if 12 <= n < 9998 * 12:
        shown[:] = [n // 12, n % 12 + 1]
        fill()


def key(_, e):
    moves = {Gdk.KEY_Left: -1, Gdk.KEY_Right: 1, Gdk.KEY_Up: -12, Gdk.KEY_Down: 12}
    if e.keyval == Gdk.KEY_Escape:
        Gtk.main_quit()
    elif e.keyval in moves:
        turn(moves[e.keyval])
    elif e.keyval == Gdk.KEY_Home:
        shown[:] = [today.year, today.month]
        fill()
    return True


w = Gtk.Window(title="Calendar", decorated=False, resizable=False, skip_taskbar_hint=True, type_hint=Gdk.WindowTypeHint.UTILITY)
w.set_keep_above(True)
top = Gtk.Box()
for icon, by in (("pan-start-symbolic", -1), ("pan-end-symbolic", 1)):
    b = Gtk.Button.new_from_icon_name(icon, Gtk.IconSize.BUTTON)
    b.set_relief(Gtk.ReliefStyle.NONE)
    b.set_can_focus(False)
    b.connect("clicked", lambda _, n: turn(n), by)
    (top.pack_start if by < 0 else top.pack_end)(b, False, False, 0)
top.set_center_widget(title)
box = Gtk.Box(name="bar-calendar", orientation=Gtk.Orientation.VERTICAL, spacing=6)   # its look is in templates/gtk3.css
box.add(top)
box.add(grid)
w.add(box)
w.add_events(Gdk.EventMask.SCROLL_MASK)
w.connect("scroll-event", lambda _, e: turn({Gdk.ScrollDirection.UP: -1, Gdk.ScrollDirection.DOWN: 1}.get(e.direction, 0)))
fill()
w.connect("destroy", Gtk.main_quit)
w.connect("focus-out-event", lambda *_: (open(CLOSED, "w").close(), Gtk.main_quit()))
w.connect("key-press-event", key)


def place(win, *_):
    d = Gdk.Display.get_default()
    a = (d.get_primary_monitor() or d.get_monitor(0)).get_workarea()
    width, height = win.get_size()
    win.move(a.x + a.width - width - 16, a.y + a.height - height - 16)


w.connect("size-allocate", place)
w.show_all()
w.present()
Gtk.main()
