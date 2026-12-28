#!/usr/bin/env python3
"""Other screens (HDMI, DisplayPort): they switch on when plugged in and act as the last workspace.

  screens.py watch        runs in the background and sleeps until something changes ("watch again" after apply.fish)
  screens.py go           jump to the other screen; with several, to the next one. Without any: the last workspace
  screens.py send         send the active window there
  screens.py home         back to the laptop screen
  screens.py panel        the panel with live pictures of the other screens; drag an app's icon onto one (again = close)

Windows on another screen stay there while you switch workspaces on the laptop.
"watch" also keeps new windows from hiding the last one: that one steps aside a little.
"""
import ctypes, json, os, re, select, signal, socket, subprocess, sys, time
sys.dont_write_bytecode = True
import snap
from snap import D, ROOT, X, atom, byref, c_int, c_long, c_uint, c_ulong, c_void_p, fit, frame, get, middle, pointer, put, tell

HERE = os.path.dirname(os.path.realpath(__file__))
RUN = os.environ.get("XDG_RUNTIME_DIR") or "/tmp"
FLAG = RUN + "/dotfiles-screens"               # exists while another screen is on; remembers names and the mouse position
KNOWN = RUN + "/dotfiles-screens-known"
CURRENT, CLIENTS, STACK, ACTIVE, DESK, WTYPE = map(atom, (
    "_NET_CURRENT_DESKTOP", "_NET_CLIENT_LIST", "_NET_CLIENT_LIST_STACKING", "_NET_ACTIVE_WINDOW", "_NET_WM_DESKTOP", "_NET_WM_WINDOW_TYPE"))
OTHERS = atom("_DOTFILES_SCREENS")             # on the root window: x, y, w, h of every other screen
PINNED, WAS = atom("_DOTFILES_PINNED"), atom("_DOTFILES_WAS_THERE")
PLACED = atom("_DOTFILES_PLACED")
IGNORED = {atom("_NET_WM_WINDOW_TYPE_" + t) for t in ("DOCK", "DESKTOP", "SPLASH", "MENU", "TOOLTIP", "NOTIFICATION")}
ALL = 0xFFFFFFFF
for name, args in (("XSelectInput", [c_void_p, c_ulong, c_long]), ("XNextEvent", [c_void_p, c_void_p]), ("XPending", [c_void_p]),
                   ("XConnectionNumber", [c_void_p]), ("XWarpPointer", [c_void_p, c_ulong, c_ulong, c_int, c_int, c_uint, c_uint, c_int, c_int]),
                   ("XStoreName", [c_void_p, c_ulong, ctypes.c_char_p]), ("XMapWindow", [c_void_p, c_ulong]), ("XDestroyWindow", [c_void_p, c_ulong])):
    getattr(X, name).argtypes = args


def others():
    v = get(ROOT, OTHERS)
    return [v[i:i + 4] for i in range(0, len(v) - 3, 4)]


def inside(m, x, y):
    return m[0] <= x < m[0] + m[2] and m[1] <= y < m[1] + m[3]


def on_other(win, there=None):
    x, y = middle(frame(win))
    return next((m for m in (others() if there is None else there) if inside(m, x, y)), None)


def mouse_on():
    x, y, _ = pointer()
    return next((m for m in others() if inside(m, x, y)), None)


def laptop():
    there = others()
    return next((m for m in snap.MONITORS if m not in there), snap.MONITORS[0])


def desk(win):
    d = get(win, DESK)
    return d[0] & ALL if d else ALL


def now():
    return (get(ROOT, CURRENT) or [0])[0]


def active():
    return (get(ROOT, ACTIVE) or [0])[0]


def last_workspace():
    return (get(ROOT, atom("_NET_NUMBER_OF_DESKTOPS")) or [9])[0] - 1


def hidden(win):
    return (get(win, atom("WM_STATE")) or [1])[0] != 1 and atom("_NET_WM_STATE_HIDDEN") in get(win, snap.STATE)


def real(win):
    return not IGNORED & set(get(win, WTYPE))


def make_room(win):
    """Openbox opens every window in the middle. When one was there already and nobody has moved it, it would be hidden
    exactly behind the new one, so it steps up and to the left, and so does the one behind it. The new window never jumps."""
    if get(win, WTYPE)[:1] not in ([], [atom("_NET_WM_WINDOW_TYPE_NORMAL")]) or {snap.VERT, snap.HORZ} & set(get(win, snap.STATE)):
        return
    x, y, w, h = frame(win)
    ax, ay, _, _ = snap.area(x + w // 2, y + h // 2)
    d, step, moves = desk(win), max(snap.extents(win)[2], 24), []
    behind = [(o, frame(o)) for o in get(ROOT, CLIENTS) if o != win and real(o) and desk(o) in (d, ALL) and not hidden(o) and not snap.VERT in get(o, snap.STATE)]
    while x - step >= ax and y - step >= ay:
        here = [o for o, f in behind if abs(f[0] - x) < 8 and abs(f[1] - y) < 8]
        if not here:
            break
        x, y = x - step, y - step
        moves += [(o, x, y) for o in here]
    for o, a, b in moves:
        tell(o, "_NET_MOVERESIZE_WINDOW", 1 | 0x300 | 0x2000, a, b)


def drop(win, *props):
    for p in props:
        X.XDeleteProperty(D, win, p)


def to_monitor(win, there):
    """Same size, centered; snapped, maximized and fullscreen windows stay that way."""
    full = atom("_NET_WM_STATE_FULLSCREEN")
    was_full = full in get(win, snap.STATE)
    if was_full:
        tell(win, "_NET_WM_STATE", 0, full, 0, 2)
        time.sleep(0.05)
    snap.move_to(win, there)
    if was_full:
        time.sleep(0.05)
        tell(win, "_NET_WM_STATE", 1, full, 0, 2)


def focus_on(m):
    """The top window on that screen, or, when it is empty, a tiny invisible one: so keys never reach the laptop's apps."""
    there, d = others(), now()
    for win in reversed(get(ROOT, STACK)):
        if real(win) and desk(win) in (ALL, d) and not hidden(win) and (on_other(win, there) or laptop()) == m \
                and atom("_NET_WM_STATE_SKIP_TASKBAR") not in get(win, snap.STATE):
            tell(win, "_NET_ACTIVE_WINDOW", 2)
            return
    for win in get(ROOT, atom("_DOTFILES_ANCHORS")):
        x, y, _, _ = frame(win)
        if inside(m, x, y):
            tell(win, "_NET_ACTIVE_WINDOW", 2)


def read_flag():
    try:
        return json.load(open(FLAG))
    except (OSError, ValueError):
        return {}


def enter(m):
    x, y, _ = pointer()
    if not mouse_on():
        info = read_flag()
        info["home"] = [x, y]
        json.dump(info, open(FLAG, "w"))
    X.XWarpPointer(D, 0, ROOT, 0, 0, 0, 0, m[0] + m[2] // 2, m[1] + m[3] // 2)
    X.XSync(D, 0)
    focus_on(m)


def go():
    there = others()
    if not there:
        tell(ROOT, "_NET_CURRENT_DESKTOP", last_workspace())
        return
    here = mouse_on()
    enter(there[(there.index(here) + 1) % len(there)] if here else there[0])


def home():
    if mouse_on():
        m = laptop()
        x, y = read_flag().get("home") or middle(m)
        X.XWarpPointer(D, 0, ROOT, 0, 0, 0, 0, x, y)
        X.XSync(D, 0)
    if others() and (not active() or on_other(active())):
        time.sleep(0.02)                       # the workspace switch comes first
        focus_on(laptop())


def send(win=None):
    win, there = win or active(), others()
    if not win or not real(win):
        return
    if there:
        here = on_other(win, there)
        to_monitor(win, there[(there.index(here) + 1) % len(there)] if here else there[0])
    else:
        tell(win, "_NET_WM_DESKTOP", last_workspace(), 2)


# ---------------------------------------------------------------- watching
def outputs():
    """name -> (connected, [x, y, w, h] or None, label)"""
    out, text = {}, subprocess.run(["xrandr", "--query", "--prop"], capture_output=True, text=True).stdout
    for part in re.split(r"^(?=\S+ (?:connected|disconnected))", text, flags=re.M)[1:]:
        name, how, geo = re.match(r"(\S+) (\w+)(?: primary)?(?: (\d+x\d+\+-?\d+\+-?\d+))?", part).groups()
        area = None
        if geo:
            w, h, x, y = map(int, re.match(r"(\d+)x(\d+)\+(-?\d+)\+(-?\d+)", geo).groups())
            area = [x, y, w, h]
        label = "HDMI" if "HDMI" in name else "DisplayPort" if name.startswith("DP") else name
        edid = "".join(re.findall(r"^\t\t([0-9a-f]{32})$", part, re.M))
        try:                                   # the name the screen gives itself
            raw = bytes.fromhex(edid)
            model = next(raw[i + 5:i + 18] for i in (54, 72, 90, 108) if raw[i:i + 5] == b"\0\0\0\xfc\0")
            label += ": " + model.split(b"\n")[0].decode("ascii", "ignore").strip()
        except (ValueError, StopIteration, IndexError):
            pass
        out[name] = (how == "connected", area, label)
    return out


def built_in(name):
    return re.match(r"(eDP|LVDS|DSI)", name) is not None


class Watcher:
    def __init__(self, again):
        self.known, self.anchors, self.shown = set(), [], None
        if again:
            try:
                self.known = set(json.load(open(KNOWN)))
            except (OSError, ValueError):
                pass
        self.previous, self.side = 0, None     # the active window, and the other screen it was on

    def arrange(self):
        """Switch new screens on, and unplugged ones off."""
        o = outputs()
        if not any(built_in(n) for n in o):
            mine = next((n for n in o if o[n][1]), None)     # a desktop computer: the first screen is the main one
        else:
            mine = next((n for n in o if built_in(n)), None)
        plugged = {n for n in o if o[n][0] and n != mine}
        cmd, edge = ["xrandr"], mine
        lit = [n for n in plugged if o[n][1]]
        if lit:
            edge = max(lit, key=lambda n: o[n][1][0])
        for n in o:
            if n != mine and not o[n][0] and o[n][1]:
                cmd += ["--output", n, "--off"]
        for n in sorted(plugged - self.known):
            if not o[n][1]:
                cmd += ["--output", n, "--auto"] + (["--right-of", edge] if edge else [])
                edge = n
        if len(cmd) > 1:
            subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            o = outputs()
        self.known = plugged
        json.dump(sorted(plugged), open(KNOWN, "w"))
        found = sorted(((o[n][1], o[n][2]) for n in plugged if n in o and o[n][0] and o[n][1]), key=lambda s: s[0])
        # two screens showing the same thing (mirroring) are not a second place to put windows
        base = o[mine][1] if mine in o else None
        found = [f for f in found if not base or f[0][:2] != base[:2]]
        if found != self.shown:
            self.changed(found)

    def changed(self, found):
        before, self.shown = self.shown, found
        snap.MONITORS = snap.monitors()
        if found:
            put(ROOT, OTHERS, [v for area, _ in found for v in area])
            info = read_flag()
            info["screens"] = found
            json.dump(info, open(FLAG, "w"))
        else:
            X.XDeleteProperty(D, ROOT, OTHERS)
            if os.path.exists(FLAG):
                os.unlink(FLAG)
        self.anchor([area for area, _ in found] + ([laptop()] if found else []))
        X.XSync(D, 0)
        time.sleep(0.3)                        # let Openbox take in the new layout
        if found:
            for win in get(ROOT, CLIENTS):     # windows that were there before it was unplugged
                if get(win, WAS):
                    drop(win, WAS)
                    if desk(win) == last_workspace():
                        to_monitor(win, found[0][0])
        self.settle()
        if before is None and not found:
            return
        subprocess.Popen([HERE + "/wallpaper.fish", "restore"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        new = [l for a, l in found if l not in [x for _, x in before or []]]
        if new:
            subprocess.Popen(["notify-send", "Screen connected", f"{', '.join(new)}\nSuper+P shows it, Super+{last_workspace() + 1} goes there"])
        elif before and not found:
            subprocess.Popen(["notify-send", "Screen unplugged", f"Its windows are on workspace {last_workspace() + 1}"])

    def anchor(self, areas):
        for w in self.anchors:
            X.XDestroyWindow(D, w)
        self.anchors = []
        for x, y, w, h in areas:
            a = X.XCreateWindow(D, ROOT, x + w - 1, y + h - 1, 1, 1, 0, 0, 0, None, 0, None)
            X.XChangeProperty(D, a, WTYPE, 4, 32, 0, (c_long * 1)(atom("_NET_WM_WINDOW_TYPE_DESKTOP")), 1)
            X.XChangeProperty(D, a, 40, 41, 32, 0, (c_long * 18)(1, *(x + w - 1, y + h - 1, 1, 1)), 18)   # WM_NORMAL_HINTS: keep this position
            X.XStoreName(D, a, b"empty screen")
            X.XMapWindow(D, a)
            self.anchors.append(a)
        put(ROOT, atom("_DOTFILES_ANCHORS"), self.anchors)

    def settle(self):
        """Windows on another screen show on every workspace; back on the laptop they belong to one again."""
        there = [a for a, _ in self.shown or []]
        for win in get(ROOT, CLIENTS):
            if there:
                X.XSelectInput(D, win, 0x420000)
            mark = get(win, PINNED)
            if not there and not mark or not real(win):
                continue
            d = desk(win)
            if on_other(win, there):
                if d != ALL and mark:          # sent to a laptop workspace with Super+Shift+number
                    drop(win, PINNED)
                    to_monitor(win, laptop())
                elif d != ALL:
                    put(win, PINNED, [1])
                    tell(win, "_NET_WM_DESKTOP", ALL, 2)
            elif mark:
                drop(win, PINNED)
                if not there:
                    put(win, WAS, [1])
                    to_monitor(win, snap.MONITORS[0])
                    tell(win, "_NET_WM_DESKTOP", last_workspace(), 2)
                elif d == ALL:
                    tell(win, "_NET_WM_DESKTOP", now(), 2)
        X.XSync(D, 0)

    def keep_focus(self):
        """The keyboard stays on the screen where the mouse is, when the window you were using goes away
        (closed, minimized, sent to the other side, or left behind on another workspace)."""
        there = [a for a, _ in self.shown or []]
        if not there:
            self.previous = 0
            return
        old, win, here = self.previous, active(), mouse_on()
        gone = old and (old not in get(ROOT, CLIENTS) or hidden(old) or desk(old) not in (ALL, now()) or on_other(old, there) != self.side)
        if gone and (not win or on_other(win, there) != here):
            focus_on(here or laptop())
            X.XSync(D, 0)
            time.sleep(0.03)
            win = active()
        self.previous, self.side = win, on_other(win, there) if win else None

    def newcomers(self, act=True):
        """The mark stays on the window, so it counts as new only once, even when Openbox or this program restarts."""
        for win in get(ROOT, CLIENTS):
            if not get(win, PLACED):
                put(win, PLACED, [1])
                if act:
                    make_room(win)
        X.XSync(D, 0)

    def run(self):
        r = ctypes.CDLL("libXrandr.so.2")
        base, err = c_int(), c_int()
        r.XRRQueryExtension.argtypes = [c_void_p, c_void_p, c_void_p]
        r.XRRSelectInput.argtypes = [c_void_p, c_ulong, c_int]
        r.XRRQueryExtension(D, byref(base), byref(err))
        r.XRRSelectInput(D, ROOT, 1 | 4 | 64)
        X.XSelectInput(D, ROOT, 0x400000)
        # some graphics drivers only tell the kernel that a cable was plugged in
        kernel = socket.socket(socket.AF_NETLINK, socket.SOCK_RAW, 15)
        try:
            kernel.bind((0, 1))
        except OSError:
            pass
        self.newcomers(False)
        self.arrange()
        event = (c_long * 24)()
        while True:
            again = tidy = False
            if not X.XPending(D):
                ready = select.select([X.XConnectionNumber(D), kernel], [], [])[0]
                if kernel in ready:
                    try:
                        again = b"SUBSYSTEM=drm" in kernel.recv(65536)
                    except OSError:
                        pass
            while X.XPending(D):
                X.XNextEvent(D, event)
                kind = event[0] & 0x7F
                if kind == 28 and event[4] == ROOT and event[5] == CLIENTS:
                    self.newcomers()
                if base.value <= kind <= base.value + 1:
                    again = True
                elif self.shown and kind in (22, 28):
                    tidy = True
            if again:
                time.sleep(0.6)                # a cable makes several of these
                self.arrange()
            if tidy:
                self.keep_focus()
                time.sleep(0.03)
                while pointer()[2]:            # wait until dragging is over
                    time.sleep(0.05)
                self.settle()
                self.keep_focus()


def watch(again):
    me = os.getpid()
    for pid in subprocess.run(["pgrep", "-f", r"^\S*python\S* \S*bin/screens\.py watch"], capture_output=True, text=True).stdout.split():
        if int(pid) != me:
            os.kill(int(pid), signal.SIGTERM)
    # ends by itself with the session: X closing the connection stops it
    Watcher(again).run()


if __name__ == "__main__":
    what = sys.argv[1] if len(sys.argv) > 1 else ""
    if what == "watch":
        watch("again" in sys.argv)
    elif what in ("go", "send", "home"):
        {"go": go, "send": send, "home": home}[what]()
        X.XSync(D, 0)
    elif what == "panel":
        import screens_panel
        screens_panel.main()
    else:
        sys.exit(__doc__)
