#!/usr/bin/env python3
"""Workspace numbers for the bar: the one you are on, plus every other one that has a window.

  bar-workspaces.py         started by tint2; draws a small picture and prints its path when something changes
  (it also holds ordinary notifications while something is fullscreen, and hides the outline on top of maximized windows)
  bar-workspaces.py click   switches to the number that was clicked
"""
import ctypes, glob, hashlib, os, re, subprocess, sys, time
from ctypes import POINTER, byref, c_char_p, c_int, c_long, c_ulong, c_void_p

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
CONF = dict(re.findall(r'^set (\w+)\s+"?([^"#\n]+?)"?\s*(?:#.*)?$', "\n".join(
    open(p).read() for p in (ROOT_DIR + "/settings.fish", ROOT_DIR + "/my-settings.fish") if os.path.exists(p)), re.M))
H, W, GAP = int(CONF["bar_height"]) - 10, 34, 6

X = ctypes.CDLL("libX11.so.6")
X.XOpenDisplay.restype, X.XOpenDisplay.argtypes = c_void_p, [c_char_p]
X.XDefaultRootWindow.restype, X.XDefaultRootWindow.argtypes = c_ulong, [c_void_p]
X.XInternAtom.restype, X.XInternAtom.argtypes = c_ulong, [c_void_p, c_char_p, c_int]
X.XGetWindowProperty.argtypes = [c_void_p, c_ulong, c_ulong, c_long, c_long, c_int, c_ulong, POINTER(c_ulong),
                                 POINTER(c_int), POINTER(c_ulong), POINTER(c_ulong), POINTER(c_void_p)]
X.XTranslateCoordinates.argtypes = [c_void_p, c_ulong, c_ulong, c_int, c_int, POINTER(c_int), POINTER(c_int), POINTER(c_ulong)]
X.XFree.argtypes, X.XSelectInput.argtypes = [c_void_p], [c_void_p, c_ulong, c_long]
X.XNextEvent.argtypes, X.XPending.argtypes = [c_void_p, c_void_p], [c_void_p]
X.XSendEvent.argtypes, X.XSync.argtypes = [c_void_p, c_ulong, c_int, c_long, c_void_p], [c_void_p, c_int]
X.XSetErrorHandler.argtypes = [c_void_p]
X.XQueryTree.argtypes = [c_void_p, c_ulong, POINTER(c_ulong), POINTER(c_ulong), POINTER(c_void_p), POINTER(ctypes.c_uint)]
X.XCreateWindow.restype = c_ulong
X.XCreateWindow.argtypes = [c_void_p, c_ulong] + [c_int] * 7 + [c_void_p, c_ulong, c_void_p]
X.XMapRaised.argtypes = X.XDestroyWindow.argtypes = X.XClearWindow.argtypes = [c_void_p, c_ulong]
X.XSetWindowBackground.argtypes = [c_void_p, c_ulong, c_ulong]
IGNORE = ctypes.CFUNCTYPE(c_int, c_void_p, c_void_p)(lambda d, e: 0)   # windows may close while we look at them
X.XSetErrorHandler(ctypes.cast(IGNORE, c_void_p))
D = X.XOpenDisplay(None)
ROOT = X.XDefaultRootWindow(D)
atom = lambda n: X.XInternAtom(D, n.encode(), 0)
CURRENT, CLIENTS, DESKTOP, STATE, SKIP, ACTIVE, FULL = map(atom, (
    "_NET_CURRENT_DESKTOP", "_NET_CLIENT_LIST", "_NET_WM_DESKTOP", "_NET_WM_STATE", "_NET_WM_STATE_SKIP_TASKBAR",
    "_NET_ACTIVE_WINDOW", "_NET_WM_STATE_FULLSCREEN"))
MAX_V, MAX_H, EXTENTS = map(atom, ("_NET_WM_STATE_MAXIMIZED_VERT", "_NET_WM_STATE_MAXIMIZED_HORZ", "_NET_FRAME_EXTENTS"))


def get(win, prop):
    t, fmt, n, left, data = c_ulong(), c_int(), c_ulong(), c_ulong(), c_void_p()
    if X.XGetWindowProperty(D, win, prop, 0, 4096, 0, 0, byref(t), byref(fmt), byref(n), byref(left), byref(data)) or not data:
        return []
    out = list(ctypes.cast(data, POINTER(c_ulong))[: n.value]) if fmt.value == 32 else []
    X.XFree(data)
    return out


def look(watch=False):
    now = (get(ROOT, CURRENT) or [0])[0]
    shown = {now}
    for win in get(ROOT, CLIENTS):
        if watch:
            X.XSelectInput(D, win, 0x400000)
        d = get(win, DESKTOP)
        if d and d[0] < int(CONF["workspaces"]) and SKIP not in get(win, STATE):
            shown.add(d[0])
    other = get(ROOT, atom("_DOTFILES_SCREENS"))   # another screen is plugged in: it is the last workspace
    if other:
        last = int(CONF["workspaces"]) - 1
        shown.add(last)
        win = (get(ROOT, ACTIVE) or [0])[0]
        x, y, c = c_int(), c_int(), c_ulong()
        if win and X.XTranslateCoordinates(D, win, ROOT, 0, 0, byref(x), byref(y), byref(c)) and any(
                other[i] <= x.value + 40 < other[i] + other[i + 2] and other[i + 1] <= y.value < other[i + 1] + other[i + 3]
                for i in range(0, len(other) - 3, 4)):
            now = last
    return now, sorted(shown)


def picture(now, shown):
    size = int(CONF["size_big"]) * 4 / 3
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{len(shown) * (W + GAP) - GAP}" height="{H}">']
    for i, d in enumerate(shown):
        x, on = i * (W + GAP), d == now
        out.append(f'<rect x="{x}" width="{W}" height="{H}" fill="#{CONF["accent" if on else "hover"]}"/>'
                   f'<text x="{x + W / 2}" y="{H / 2 + size * 0.35:.1f}" text-anchor="middle" font-family="{CONF["font"]}" '
                   f'font-weight="bold" font-size="{size:.1f}" fill="#{CONF["on_accent" if on else "text"]}">{d + 1}</text>')
    return "".join(out) + "</svg>"


if sys.argv[1:] == ["click"]:
    now, shown = look()
    i = int(os.environ.get("EXECP_X", "0")) // (W + GAP)
    if 0 <= i < len(shown) and get(ROOT, atom("_DOTFILES_SCREENS")) and shown[i] == int(CONF["workspaces"]) - 1:
        os.execv(ROOT_DIR + "/bin/screens.py", ["screens.py", "go"])
    if 0 <= i < len(shown):
        class Message(ctypes.Structure):
            _fields_ = [("type", c_int), ("serial", c_ulong), ("send", c_int), ("display", c_void_p), ("window", c_ulong),
                        ("kind", c_ulong), ("format", c_int), ("data", c_long * 5), ("pad", c_long * 12)]
        m = Message(33, 0, 1, D, ROOT, CURRENT, 32, (c_long * 5)(shown[i], 0, 0, 0, 0))
        X.XSendEvent(D, ROOT, 0, 0x180000, byref(m))
        X.XSync(D, 0)
    sys.exit()

def hush(full):
    """Hold ordinary notifications while the active window is fullscreen. Volume, brightness and lock keys still show.
    Level 50 is ours; if notifications were turned off by hand the level is 100, and that is left alone."""
    try:
        level = subprocess.run(["dunstctl", "get-pause-level"], capture_output=True, text=True, timeout=2).stdout.strip()
        if full and level == "0":
            subprocess.run(["dunstctl", "set-pause-level", "50"], timeout=2)
        elif not full and level == "50":
            subprocess.run(["dunstctl", "set-pause-level", "0"], timeout=2)
    except (OSError, subprocess.TimeoutExpired):
        pass


class Attributes(ctypes.Structure):
    _fields_ = [("pixmap", c_ulong), ("background", c_ulong), ("border_pixmap", c_ulong), ("border", c_ulong), ("bit", c_int),
                ("win", c_int), ("backing", c_int), ("planes", c_ulong), ("pixel", c_ulong), ("save_under", c_int),
                ("events", c_long), ("no_propagate", c_long), ("override", c_int), ("colormap", c_ulong), ("cursor", c_ulong)]


F = ctypes.CDLL("libXfixes.so.3")
F.XFixesCreateRegion.restype, F.XFixesCreateRegion.argtypes = c_ulong, [c_void_p, c_void_p, c_int]
F.XFixesSetWindowShapeRegion.argtypes = [c_void_p, c_ulong, c_int, c_int, c_int, c_ulong]
F.XFixesQueryExtension(c_void_p(D), byref(c_int()), byref(c_int()))
NOTHING = F.XFixesCreateRegion(D, None, 0)
covers = {}                                    # maximized window: [its frame, the strip over its top outline, color]


def frame_of(win):
    while True:
        root, parent, kids, n = c_ulong(), c_ulong(), c_void_p(), ctypes.c_uint()
        if not X.XQueryTree(D, win, byref(root), byref(parent), byref(kids), byref(n)):
            return 0
        if kids:
            X.XFree(kids)
        if parent.value in (0, root.value):
            return win
        win = parent.value


def cover_tops():
    """Openbox draws the window outline along the top of maximized windows too. Lay a strip in the title color over it."""
    line, active, wanted = int(CONF["border_w"]), (get(ROOT, ACTIVE) or [0])[0], {}
    for win in get(ROOT, CLIENTS) if line else []:
        state = get(win, STATE)
        if MAX_V in state and MAX_H in state and FULL not in state and (get(win, EXTENTS) + [0] * 4)[2] > line:
            wanted[win] = int(CONF["title" if win == active else "bg"], 16)
    for win in [w for w in covers if w not in wanted]:
        X.XDestroyWindow(D, covers.pop(win)[1])
    for win, color in wanted.items():
        frame, strip, painted = covers.get(win, [0, 0, None])
        if not strip or frame_of(win) != frame:
            frame = frame_of(win)
            if not frame or frame == win:
                continue
            # override: Openbox leaves it alone; the empty input shape lets clicks through to the title bar
            strip = X.XCreateWindow(D, frame, 0, 0, 16000, line, 0, 0, 0, None, 0x202, byref(Attributes(background=color, override=1)))
            F.XFixesSetWindowShapeRegion(D, strip, 2, 0, 0, NOTHING)
            X.XMapRaised(D, strip)
        elif painted != color:
            X.XSetWindowBackground(D, strip, color)
            X.XClearWindow(D, strip)
        covers[win] = [frame, strip, color]


folder = os.environ.get("XDG_RUNTIME_DIR") or "/tmp"
for old in glob.glob(folder + "/bar-workspaces-*.svg"):
    os.unlink(old)
X.XSelectInput(D, ROOT, 0x400000)
X.XSync(D, 0)
event, last, was_full = (c_long * 24)(), None, None
while True:
    state = look(watch=True)
    if state != last:
        last, svg = state, picture(*state)
        path = f"{folder}/bar-workspaces-{hashlib.md5(svg.encode()).hexdigest()[:10]}.svg"
        with open(path, "w") as f:
            f.write(svg)
        try:
            print(path, flush=True)
        except BrokenPipeError:                # the bar restarted and has a new helper
            os._exit(0)
    full = any(FULL in get(w, STATE) for w in get(ROOT, ACTIVE) if w)
    if full != was_full:
        was_full = full
        hush(full)
    cover_tops()
    X.XNextEvent(D, event)                     # sleeps until a window or workspace changes
    time.sleep(0.02)
    while X.XPending(D):
        X.XNextEvent(D, event)
