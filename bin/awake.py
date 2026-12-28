#!/usr/bin/env python3
"""Keeps the screen on and unlocked while a video plays.

Video players and browsers ask the desktop for this over D-Bus (org.freedesktop.ScreenSaver). Openbox does not answer, so this does.
It also covers fullscreen apps that never ask, such as games played with a controller: those count while they make sound.
Locking by hand and closing the lid are not affected.

  awake.py          the program itself, started at login
  awake.py toggle   your own "stay awake" on / off (the cup in the bar); it ends when you log out
  awake.py check    ends with 0 if the running program knows "toggle"

It writes what is going on into the file "awake" in XDG_RUNTIME_DIR, one line per change; bin/bar-awake.fish shows the last one.
"""
import ctypes, os, re, signal, subprocess, sys, time
from ctypes import POINTER, byref, c_char_p, c_int, c_long, c_ulong, c_void_p
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib

OWN = "dotfiles.Awake"                        # our own two buttons on the same service


def tell(method):
    """Ask the running program; None if there is none (or an old one)."""
    try:
        bus = Gio.bus_get_sync(Gio.BusType.SESSION)
        return bus.call_sync("org.freedesktop.ScreenSaver", "/ScreenSaver", OWN, method, None, GLib.VariantType("(b)"), 0, 3000, None).unpack()[0]
    except GLib.Error:
        return None


if sys.argv[1:] == ["check"]:
    sys.exit(tell("IsOn") is None)
if sys.argv[1:] == ["toggle"]:
    now = tell("Toggle")
    if now is None:                           # not running for some reason: start it, then ask again
        subprocess.Popen([os.path.realpath(__file__)], start_new_session=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(30):
            time.sleep(0.1)
            if tell("IsOn") is not None:
                now = tell("Toggle")
                break
    text = "Stay awake could not be changed" if now is None else "Stay awake on" if now else "Stay awake off"
    subprocess.run(["dunstify", "-a", "osd", "-t", "1500", "-h", "string:x-dunst-stack-tag:osd", text])
    sys.exit()

X = ctypes.CDLL("libX11.so.6")
X.XOpenDisplay.restype, X.XOpenDisplay.argtypes = c_void_p, [c_char_p]
X.XDefaultRootWindow.restype, X.XDefaultRootWindow.argtypes = c_ulong, [c_void_p]
X.XInternAtom.restype, X.XInternAtom.argtypes = c_ulong, [c_void_p, c_char_p, c_int]
X.XGetWindowProperty.argtypes = [c_void_p, c_ulong, c_ulong, c_long, c_long, c_int, c_ulong, POINTER(c_ulong), POINTER(c_int),
                                 POINTER(c_ulong), POINTER(c_ulong), POINTER(c_void_p)]
X.XFree.argtypes = X.XResetScreenSaver.argtypes = [c_void_p]
X.XSync.argtypes = [c_void_p, c_int]
X.XConnectionNumber.argtypes = [c_void_p]
X.XSetErrorHandler.argtypes = [c_void_p]
D = X.XOpenDisplay(None)
if not D:
    sys.exit(1)
quiet = ctypes.CFUNCTYPE(c_int, c_void_p, c_void_p)(lambda *_: 0)      # a window may close while we look at it
X.XSetErrorHandler(quiet)
try:
    S = ctypes.CDLL("libXss.so.1")
    S.XScreenSaverQueryExtension.argtypes = [c_void_p, POINTER(c_int), POINTER(c_int)]
    S.XScreenSaverSuspend.argtypes = [c_void_p, c_int]
    if not S.XScreenSaverQueryExtension(D, byref(c_int()), byref(c_int())):
        S = None
except OSError:
    S = None
ROOT = X.XDefaultRootWindow(D)
ACTIVE, STATE, FULL, CLIENTS, CLASS = (X.XInternAtom(D, n, 0) for n in (
    b"_NET_ACTIVE_WINDOW", b"_NET_WM_STATE", b"_NET_WM_STATE_FULLSCREEN", b"_NET_CLIENT_LIST", b"WM_CLASS"))
X.XGetScreenSaver.argtypes = [c_void_p] + [POINTER(c_int)] * 4

asked = {}            # number we gave out: (who asked, what to call it)
last = [0]
loud, on = "", False  # loud: the name of a fullscreen app with sound, or of mpv
mine = False          # your own "stay awake"
told = None
REPORT = (os.environ.get("XDG_RUNTIME_DIR") or "/tmp") + "/awake"


def report():
    """state, tab, reason: "me", "app" or "off". Written only when it changed."""
    global told
    names = list(dict.fromkeys([what for _, what in asked.values()] + ([loud] if loud else [])))
    seconds = c_int(1)
    X.XGetScreenSaver(D, byref(seconds), byref(c_int()), byref(c_int()), byref(c_int()))
    if mine:
        now = "me\t"
    elif names:
        now = "app\t" + "Kept awake: " + ", ".join(names[:3])
    elif seconds.value == 0:
        now = "never\t"                       # a game switched the timer off by itself, or you set lock_after to 0
    else:
        now = "off\t"
    if now != told:
        told = now
        with open(REPORT, "a") as f:
            f.write(now + "\n")


def words(app, reason):
    """Firefox + video-playing -> Firefox is playing a video"""
    app = re.sub(r"[^\w .+-]", "", os.path.basename(app)).strip()[:30] or "an app"
    app = app[0].upper() + app[1:]
    return app + (" is playing a video" if "video" in reason.lower() else "")


def get(win, prop):
    kind, size, count, left, data = c_ulong(), c_int(), c_ulong(), c_ulong(), c_void_p()
    if X.XGetWindowProperty(D, win, prop, 0, 64, 0, 0, byref(kind), byref(size), byref(count), byref(left), byref(data)) or not data:
        return []
    values = list(ctypes.cast(data, POINTER(c_ulong))[:count.value]) if size.value == 32 else []
    X.XFree(data)
    return values


def update():
    global on
    want = bool(asked) or bool(loud) or mine
    if want != on:
        on = want
        if S:
            S.XScreenSaverSuspend(D, int(on))          # ends by itself if this program stops
        X.XResetScreenSaver(D)                         # start counting from now
        X.XSync(D, 0)
    report()


def is_mpv(win):
    """mpv keeps the screen on by itself without telling anyone, so look for its window."""
    kind, size, count, left, data = c_ulong(), c_int(), c_ulong(), c_ulong(), c_void_p()
    if X.XGetWindowProperty(D, win, CLASS, 0, 64, 0, 0, byref(kind), byref(size), byref(count), byref(left), byref(data)) or not data:
        return False
    name = ctypes.string_at(data, count.value) if size.value == 8 else b""
    X.XFree(data)
    return b"mpv" in name.split(b"\0")


def look():
    global loud
    loud = ""
    full = any(w and FULL in get(w, STATE) for w in get(ROOT, ACTIVE))
    if full or any(is_mpv(w) for w in get(ROOT, CLIENTS)):
        try:
            out = subprocess.run(["pactl", "list", "sink-inputs"], capture_output=True, text=True, timeout=5, env={**os.environ, "LC_ALL": "C"}).stdout
            playing = [part for part in out.split("Sink Input #") if "Corked: no" in part]
            if any('application.name = "mpv"' in part for part in playing):
                loud = "Mpv is playing"
            elif full and playing:
                loud = "fullscreen app with sound"
        except (OSError, subprocess.TimeoutExpired):
            pass
    update()
    if on and not S:
        X.XResetScreenSaver(D)
    X.XSync(D, 0)
    return True


NODE = Gio.DBusNodeInfo.new_for_xml("""<node><interface name="org.freedesktop.ScreenSaver">
<method name="Inhibit"><arg type="s" direction="in"/><arg type="s" direction="in"/><arg type="u" direction="out"/></method>
<method name="UnInhibit"><arg type="u" direction="in"/></method>
<method name="GetActive"><arg type="b" direction="out"/></method>
<method name="SimulateUserActivity"/><method name="Lock"/>
</interface><interface name="dotfiles.Awake">
<method name="Toggle"><arg type="b" direction="out"/></method>
<method name="IsOn"><arg type="b" direction="out"/></method>
</interface></node>""")


def call(bus, sender, path, interface, method, args, reply):
    global mine
    answer = None
    if interface == OWN:
        if method == "Toggle":
            mine = not mine
        answer = GLib.Variant("(b)", (mine,))
    elif method == "Inhibit":
        last[0] += 1
        asked[last[0]] = sender, words(*args.unpack())
        answer = GLib.Variant("(u)", (last[0],))
    elif method == "UnInhibit":
        if asked.get(args.unpack()[0], [None])[0] == sender:
            del asked[args.unpack()[0]]
    elif method == "GetActive":
        answer = GLib.Variant("(b)", (False,))
    elif method == "SimulateUserActivity":
        X.XResetScreenSaver(D)
        X.XSync(D, 0)
    elif method == "Lock":
        subprocess.Popen([os.path.join(os.path.dirname(os.path.realpath(__file__)), "lock.fish")])
    reply.return_value(answer)
    update()


def gone(bus, sender, path, interface, signal, args):
    """An app closed or crashed without taking its request back."""
    name, _, new = args.unpack()
    if not new and name in [who for who, _ in asked.values()]:
        for number in [n for n, (who, _) in asked.items() if who == name]:
            del asked[number]
        update()


def ready(bus, name):
    for path in "/org/freedesktop/ScreenSaver", "/ScreenSaver":
        for part in NODE.interfaces:
            bus.register_object(path, part, call, None, None)
    bus.signal_subscribe("org.freedesktop.DBus", "org.freedesktop.DBus", "NameOwnerChanged", None, None, 0, gone)


if os.path.exists(REPORT):
    os.unlink(REPORT)
loop = GLib.MainLoop()
GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, signal.SIGTERM, loop.quit)
Gio.bus_own_name(Gio.BusType.SESSION, "org.freedesktop.ScreenSaver",
                 Gio.BusNameOwnerFlags.ALLOW_REPLACEMENT | Gio.BusNameOwnerFlags.REPLACE, ready, None, lambda *_: loop.quit())   # the newest one wins


def screen(*_):
    """Logging out closes the screen: stop right then, so the next login does not find this one still around."""
    X.XSync(D, 0)                              # ends the program if the screen is gone
    while X.XPending(D):
        X.XNextEvent(D, ctypes.create_string_buffer(192))
    return True


X.XPending.argtypes = [c_void_p]
X.XNextEvent.argtypes = [c_void_p, c_void_p]
GLib.io_add_watch(X.XConnectionNumber(D), GLib.PRIORITY_DEFAULT, GLib.IOCondition.IN | GLib.IOCondition.HUP | GLib.IOCondition.ERR, screen)
look()
GLib.timeout_add_seconds(10, look)
loop.run()
