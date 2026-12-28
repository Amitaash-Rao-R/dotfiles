#!/usr/bin/env python3
"""Windows 11 style window snapping for Openbox. No extra packages: it talks to X11 directly.

  snap.py drag                    runs while you drag a title bar, and quits when you let go
  snap.py key left|right|up|down  what Super+arrow does
  snap.py screen left|right       moves the window to the next screen, if there is one
  snap.py dropdown TERMINAL       shows or hides the drop-down terminal
  snap.py desktops N              sets the number of workspaces
"""
import ctypes, os, re, sys, time
from ctypes import POINTER, byref, c_char_p, c_int, c_long, c_ubyte, c_uint, c_ulong, c_void_p

X = ctypes.CDLL("libX11.so.6")
for name, res, args in (
    ("XOpenDisplay", c_void_p, [c_char_p]), ("XDefaultRootWindow", c_ulong, [c_void_p]),
    ("XInternAtom", c_ulong, [c_void_p, c_char_p, c_int]), ("XSync", c_int, [c_void_p, c_int]),
    ("XGetWindowProperty", c_int, [c_void_p, c_ulong, c_ulong, c_long, c_long, c_int, c_ulong, POINTER(c_ulong),
                                   POINTER(c_int), POINTER(c_ulong), POINTER(c_ulong), POINTER(c_void_p)]),
    ("XChangeProperty", c_int, [c_void_p, c_ulong, c_ulong, c_ulong, c_int, c_int, c_void_p, c_int]),
    ("XDeleteProperty", c_int, [c_void_p, c_ulong, c_ulong]), ("XFree", c_int, [c_void_p]),
    ("XSendEvent", c_int, [c_void_p, c_ulong, c_int, c_long, c_void_p]),
    ("XGetGeometry", c_int, [c_void_p, c_ulong, POINTER(c_ulong)] + [POINTER(c_int)] * 2 + [POINTER(c_uint)] * 4),
    ("XTranslateCoordinates", c_int, [c_void_p, c_ulong, c_ulong, c_int, c_int, POINTER(c_int), POINTER(c_int), POINTER(c_ulong)]),
    ("XQueryPointer", c_int, [c_void_p, c_ulong, POINTER(c_ulong), POINTER(c_ulong)] + [POINTER(c_int)] * 4 + [POINTER(c_uint)]),
    ("XGetSelectionOwner", c_ulong, [c_void_p, c_ulong]),
    ("XCreateWindow", c_ulong, [c_void_p, c_ulong, c_int, c_int, c_uint, c_uint, c_uint, c_int, c_uint, c_void_p, c_ulong, c_void_p]),
    ("XMapRaised", c_int, [c_void_p, c_ulong]), ("XUnmapWindow", c_int, [c_void_p, c_ulong]),
    ("XMoveResizeWindow", c_int, [c_void_p, c_ulong, c_int, c_int, c_uint, c_uint]), ("XSetErrorHandler", c_void_p, [c_void_p]),
):
    f = getattr(X, name); f.restype = res; f.argtypes = args

# a window may close while we look at it: ignore that instead of crashing
HANDLER = ctypes.CFUNCTYPE(c_int, c_void_p, c_void_p)(lambda d, e: 0)
X.XSetErrorHandler(ctypes.cast(HANDLER, c_void_p))
D = X.XOpenDisplay(None)
if not D:
    sys.exit("no display")
ROOT = X.XDefaultRootWindow(D)
atom = lambda n: X.XInternAtom(D, n.encode(), 0)
VERT, HORZ, STATE = atom("_NET_WM_STATE_MAXIMIZED_VERT"), atom("_NET_WM_STATE_MAXIMIZED_HORZ"), atom("_NET_WM_STATE")
RESTORE, SNAP, CARDINAL = atom("_DOTFILES_RESTORE"), atom("_DOTFILES_SNAP"), 6
ZONES = ["", "left", "right", "topleft", "topright", "bottomleft", "bottomright"]


def get(win, prop):
    t, fmt, n, left, data = c_ulong(), c_int(), c_ulong(), c_ulong(), c_void_p()
    if X.XGetWindowProperty(D, win, prop, 0, 1024, 0, 0, byref(t), byref(fmt), byref(n), byref(left), byref(data)) or not data:
        return []
    out = list(ctypes.cast(data, POINTER(c_long))[: n.value]) if fmt.value == 32 else []
    X.XFree(data)
    return out


def put(win, prop, values):
    X.XChangeProperty(D, win, prop, CARDINAL, 32, 0, (c_long * len(values))(*values), len(values))


class Message(ctypes.Structure):
    _fields_ = [("type", c_int), ("serial", c_ulong), ("send", c_int), ("display", c_void_p), ("window", c_ulong),
                ("kind", c_ulong), ("format", c_int), ("data", c_long * 5), ("pad", c_long * 12)]


def tell(win, kind, *data):
    m = Message(33, 0, 1, D, win, atom(kind), 32, (c_long * 5)(*(list(data) + [0] * (5 - len(data)))))
    X.XSendEvent(D, ROOT, 0, 0x180000, byref(m))
    X.XSync(D, 0)


def pointer():
    a, b, x, y, i, j, mask = c_ulong(), c_ulong(), c_int(), c_int(), c_int(), c_int(), c_uint()
    X.XQueryPointer(D, ROOT, byref(a), byref(b), byref(x), byref(y), byref(i), byref(j), byref(mask))
    return x.value, y.value, bool(mask.value & 0x100)


def extents(win):
    e = get(win, atom("_NET_FRAME_EXTENTS"))
    return e if len(e) == 4 else [0, 0, 0, 0]


def frame(win):
    r, x, y, w, h, bw, dp, c = c_ulong(), c_int(), c_int(), c_uint(), c_uint(), c_uint(), c_uint(), c_ulong()
    X.XGetGeometry(D, win, byref(r), byref(x), byref(y), byref(w), byref(h), byref(bw), byref(dp))
    X.XTranslateCoordinates(D, win, ROOT, 0, 0, byref(x), byref(y), byref(c))
    l, rr, t, b = extents(win)
    return [x.value - l, y.value - t, w.value + l + rr, h.value + t + b]


def monitors():
    try:
        class Info(ctypes.Structure):
            _fields_ = [("n", c_int), ("x", ctypes.c_short), ("y", ctypes.c_short), ("w", ctypes.c_short), ("h", ctypes.c_short)]
        xi = ctypes.CDLL("libXinerama.so.1")
        xi.XineramaQueryScreens.restype = POINTER(Info)
        xi.XineramaQueryScreens.argtypes = [c_void_p, POINTER(c_int)]
        n = c_int()
        s = xi.XineramaQueryScreens(D, byref(n))
        if n.value:
            return [[s[i].x, s[i].y, s[i].w, s[i].h] for i in range(n.value)]
    except OSError:
        pass
    return [frame(ROOT)]


MONITORS = monitors()


def monitor_at(x, y):
    for m in MONITORS:
        if m[0] <= x < m[0] + m[2] and m[1] <= y < m[1] + m[3]:
            return m
    return MONITORS[0]


def bars_below(m):
    """How much of the bottom of this screen is covered by a bar. The bar is only on the main screen."""
    whole, cut = frame(ROOT), 0
    for w in get(ROOT, atom("_NET_CLIENT_LIST")):
        s = get(w, atom("_NET_WM_STRUT_PARTIAL"))
        if len(s) == 12 and s[3] and s[10] < m[0] + m[2] and s[11] >= m[0]:
            cut = max(cut, m[1] + m[3] - (whole[3] - s[3]))
    return cut


def area(x, y):
    """The part of the screen at x, y that the bar does not cover."""
    mx, my, mw, mh = m = monitor_at(x, y)
    if len(MONITORS) > 1:                      # Openbox only tells what is free for all screens together
        return mx, my, mw, mh - bars_below(m)
    desk = (get(ROOT, atom("_NET_CURRENT_DESKTOP")) or [0])[0]
    a = get(ROOT, atom("_NET_WORKAREA"))[desk * 4: desk * 4 + 4]
    if len(a) != 4:
        return mx, my, mw, mh
    x1, y1 = max(mx, a[0]), max(my, a[1])
    return x1, y1, min(mx + mw, a[0] + a[2]) - x1, min(my + mh, a[1] + a[3]) - y1


def rect(zone, x, y):
    ax, ay, aw, ah = area(x, y)
    if zone == "max":
        return [ax, ay, aw, ah]
    w, h = aw // 2, ah // 2
    left, top = "left" in zone, "top" in zone
    full = zone in ("left", "right")
    return [ax if left else ax + w, ay if full or top else ay + h, w if left else aw - w, ah if full else (h if top else ah - h)]


def middle(g):
    return g[0] + g[2] // 2, g[1] + g[3] // 2


def state(win, moving=False):
    s = get(win, STATE)
    if VERT in s and HORZ in s:
        return "max"
    code = (get(win, SNAP) or [0])[0]
    if 0 < code < len(ZONES):
        g = frame(win)
        want = rect(ZONES[code], *middle(g))
        # while it is being dragged the position has already changed, so compare only the size
        if all(abs(a - b) < 40 for a, b in list(zip(g, want))[2 if moving else 0:]):
            return ZONES[code]
        X.XDeleteProperty(D, win, SNAP)      # moved or resized since: no longer snapped
        X.XDeleteProperty(D, win, RESTORE)
    return ""


def maximize(win, on):
    tell(win, "_NET_WM_STATE", int(on), VERT, HORZ, 2)


def place(win, g):
    l, r, t, b = extents(win)
    tell(win, "_NET_MOVERESIZE_WINDOW", 1 | 0xF00 | 0x2000, g[0], g[1], g[2] - l - r, g[3] - t - b)


def wait_unmaximized(win):
    for _ in range(40):
        s = get(win, STATE)
        if VERT not in s and HORZ not in s:
            break
        time.sleep(0.005)
    time.sleep(0.02)


def old_size(win, now):
    """The window's normal position and size, from before it was snapped or maximized."""
    saved = get(win, RESTORE)
    if now == "max":
        maximize(win, False)
        wait_unmaximized(win)
        # the saved size only counts if the window was snapped before it was maximized
        return saved if len(saved) == 4 and get(win, SNAP) else frame(win)
    return saved if len(saved) == 4 else frame(win)


def snap(win, zone, at=None, before=None):
    now = state(win)
    at = at or middle(frame(win))
    normal = before or old_size(win, now)
    if zone == "max":
        X.XDeleteProperty(D, win, SNAP)
        X.XDeleteProperty(D, win, RESTORE)
        place(win, fit(normal, at))
        maximize(win, True)
        return
    if now == "max":
        maximize(win, False)
        wait_unmaximized(win)
    put(win, RESTORE, normal)
    put(win, SNAP, [ZONES.index(zone)])
    place(win, rect(zone, *at))


def fit(g, at):
    """Keep g on the screen that contains the point."""
    ax, ay, aw, ah = area(*at)
    w, h = min(g[2], aw), min(g[3], ah)
    return [min(max(g[0], ax), ax + aw - w), min(max(g[1], ay), ay + ah - h), w, h]


def restore(win):
    now = state(win)
    if now:
        g = old_size(win, now)
        X.XDeleteProperty(D, win, SNAP)
        X.XDeleteProperty(D, win, RESTORE)
        place(win, fit(g, middle(frame(win))))


def key(win, way):
    now = state(win)
    steps = {
        "left": {"left": "right", "right": "restore", "topright": "topleft", "bottomright": "bottomleft",
                 "topleft": "topright", "bottomleft": "bottomright"},
        "right": {"right": "left", "left": "restore", "topleft": "topright", "bottomleft": "bottomright",
                  "topright": "topleft", "bottomright": "bottomleft"},
        "up": {"left": "topleft", "right": "topright", "bottomleft": "left", "bottomright": "right", "topleft": "max",
               "topright": "max", "max": "max"},
        "down": {"left": "bottomleft", "right": "bottomright", "topleft": "left", "topright": "right", "max": "restore",
                 "bottomleft": "minimize", "bottomright": "minimize", "": "minimize"},
    }[way]
    go = steps.get(now, {"left": "left", "right": "right", "up": "max"}.get(way))
    if go == "restore":
        restore(win)
    elif go == "minimize":
        tell(win, "WM_CHANGE_STATE", 3)
    elif go != now:
        snap(win, go)


class Preview:
    """The see-through box that shows where the window will land."""

    def __init__(self):
        text, here = "", os.path.join(os.path.dirname(os.path.realpath(__file__)), "..")
        for f in ("settings.fish", "my-settings.fish"):
            if os.path.exists(os.path.join(here, f)):
                text += open(os.path.join(here, f)).read() + "\n"
        m = re.findall(r"^set ring\s+([0-9a-fA-F]{6})", text, re.M)
        color = 0xFF000000 | int(m[-1] if m else "8fa67e", 16)
        self.glass = bool(X.XGetSelectionOwner(D, atom("_NET_WM_CM_S0")))
        attr = (c_long * 15)()                 # XSetWindowAttributes: only the two fields named by the mask are used
        attr[1] = color                        # background_pixel
        raw = ctypes.cast(attr, POINTER(c_int))
        raw[22] = 1                            # override_redirect
        self.wins = [X.XCreateWindow(D, ROOT, 0, 0, 1, 1, 0, 0, 1, None, 0x202, attr) for _ in range(1 if self.glass else 4)]
        for w in self.wins:
            put(w, atom("_NET_WM_WINDOW_OPACITY"), [0x55555555])
        self.zone = None

    def show(self, zone, at):
        if zone == self.zone:
            return
        self.zone = zone
        if not zone:
            for w in self.wins:
                X.XUnmapWindow(D, w)
        else:
            x, y, w, h = rect(zone, *at)
            x, y, w, h, t = x + 8, y + 8, w - 16, h - 16, 4
            parts = [(x, y, w, h)] if self.glass else [(x, y, w, t), (x, y + h - t, w, t), (x, y, t, h), (x + w - t, y, t, h)]
            for win, p in zip(self.wins, parts):
                X.XMoveResizeWindow(D, win, *p)
                X.XMapRaised(D, win)
        X.XSync(D, 0)


def zone_at(x, y):
    mx, my, mw, mh = monitor_at(x, y)
    left, right, top = x <= mx + 1, x >= mx + mw - 2, y <= my + 1
    side = "left" if left else "right" if right else ""
    if side:
        if y < my + mh * 0.2:
            return "top" + side
        if y > my + mh * 0.8:
            return "bottom" + side
        return side
    return "max" if top else None


def keep_off_bar(win, g, x, y):
    """While dragging, stop the mouse where the title bar would slip behind the bar. The window body may still go there."""
    mx, my, mw, mh = monitor_at(x, y)
    ax, ay, aw, ah = area(x, y)
    if ay + ah >= my + mh:
        return False
    line = ay + ah - max(extents(win)[2] - (y - g[1]), 0)
    try:
        fixes = ctypes.CDLL("libXfixes.so.3")
        fixes.XFixesCreatePointerBarrier.restype = c_ulong
        fixes.XFixesCreatePointerBarrier.argtypes = [c_void_p, c_ulong] + [c_int] * 6 + [c_void_p]
        fixes.XFixesCreatePointerBarrier(D, ROOT, mx, line, mx + mw, line, 8, 0, None)
        X.XSync(D, 0)
    except (OSError, AttributeError):
        pass
    return True


def drag(win):
    now, start = state(win, True), frame(win)
    x, y, down = pointer()
    if now and down:
        # pulling a snapped or maximized window: give it its old size back, under the mouse
        tell(win, "_NET_WM_MOVERESIZE", x, y, 11, 1, 2)
        size = old_size(win, now)
        X.XDeleteProperty(D, win, SNAP)
        X.XDeleteProperty(D, win, RESTORE)
        share = min(max((x - start[0]) / max(start[2], 1), 0), 1)
        x, y, down = pointer()
        ax, ay, aw, ah = area(x, y)
        w, h = min(size[2], aw), min(size[3], ah)
        start = [int(x - w * share), max(ay, y - min(max(y - start[1], 8), 24)), w, h]
        place(win, start)
        time.sleep(0.02)
        # pass the spot we placed it for, so Openbox catches up if the mouse has moved on since
        if pointer()[2]:
            tell(win, "_NET_WM_MOVERESIZE", x, y, 8, 1, 2)
        x, y, down = pointer()
    elif now:
        return
    wall = keep_off_bar(win, start, x, y)
    box, zone = Preview(), None
    while down:
        zone = zone_at(x, y)
        box.show(zone, (x, y))
        time.sleep(0.012)
        x, y, down = pointer()
    box.show(None, None)
    if zone:
        time.sleep(0.04)                       # let Openbox finish its own move first
        snap(win, zone, (x, y), start)
    elif wall:
        time.sleep(0.04)
        g, top = frame(win), extents(win)[2]
        ax, ay, aw, ah = area(x, y)
        if g[1] + top > ay + ah:               # title bar ended up behind the bar: lift it out
            place(win, [g[0], ay + ah - top, g[2], g[3]])


def to_screen(win, way):
    if len(MONITORS) < 2:
        return
    order = sorted(MONITORS)
    i = order.index(monitor_at(*middle(frame(win)))) + (1 if way == "right" else -1)
    if 0 <= i < len(order):
        move_to(win, order[i])


def move_to(win, there):
    g, now = frame(win), state(win)
    here = monitor_at(*middle(g))
    spot = there[0] + there[2] // 2, there[1] + there[3] // 2
    if now == "max":
        g = old_size(win, now)
    moved = fit([g[0] - here[0] + there[0], g[1] - here[1] + there[1], g[2], g[3]], spot)
    if now and now != "max":
        put(win, RESTORE, fit(get(win, RESTORE), spot))
        place(win, rect(now, *spot))
    else:
        place(win, moved)
        if now == "max":
            time.sleep(0.03)
            maximize(win, True)


def dropdown(terminal, active):
    for w in get(ROOT, atom("_NET_CLIENT_LIST")):
        t, fmt, n, left, data = c_ulong(), c_int(), c_ulong(), c_ulong(), c_void_p()
        X.XGetWindowProperty(D, w, 67, 0, 64, 0, 0, byref(t), byref(fmt), byref(n), byref(left), byref(data))   # 67 = WM_CLASS
        name = ctypes.string_at(data, n.value) if data else b""
        if data:
            X.XFree(data)
        if b"dropdown" in name.split(b"\0"):
            if w == active:
                tell(w, "WM_CHANGE_STATE", 3)
            else:
                tell(w, "_NET_ACTIVE_WINDOW", 2)
            return
    os.execvp(terminal, [terminal, "--class", "dropdown,dropdown"])


if __name__ == "__main__":
    win = (get(ROOT, atom("_NET_ACTIVE_WINDOW")) or [0])[0]
    if sys.argv[1:2] == ["dropdown"]:
        dropdown(sys.argv[2], win)
    elif sys.argv[1:2] == ["desktops"]:
        tell(ROOT, "_NET_NUMBER_OF_DESKTOPS", int(sys.argv[2]))
    elif win and len(sys.argv) > 1:
        if sys.argv[1] == "drag":
            drag(win)
        elif sys.argv[1] == "key" and len(sys.argv) > 2:
            key(win, sys.argv[2])
        elif sys.argv[1] == "screen" and len(sys.argv) > 2:
            to_screen(win, sys.argv[2])
    X.XSync(D, 0)
