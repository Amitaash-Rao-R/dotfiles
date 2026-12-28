"""The panel of screens.py: live pictures of the other screens, and below them the icons of all open windows."""
import os, signal, subprocess, sys
import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import Gdk, GdkPixbuf, GLib, Gtk
import snap
from snap import D, X, atom, byref, c_int, c_ulong, c_void_p, get, pointer
S = sys.modules["__main__"]                    # screens.py
ICON = 40


def text_of(win, prop):
    t, fmt, n, left, data = c_ulong(), c_int(), c_ulong(), c_ulong(), c_void_p()
    X.XGetWindowProperty(D, win, prop, 0, 256, 0, 0, byref(t), byref(fmt), byref(n), byref(left), byref(data))
    out = S.ctypes.string_at(data, n.value) if data else b""
    if data:
        X.XFree(data)
    return out.decode("utf-8", "replace")


def icon_of(win):
    """The picture the app gives its window, or the one of its name in the icon theme."""
    t, fmt, n, left, data = c_ulong(), c_int(), c_ulong(), c_ulong(), c_void_p()
    X.XGetWindowProperty(D, win, atom("_NET_WM_ICON"), 0, 1 << 20, 0, 0, byref(t), byref(fmt), byref(n), byref(left), byref(data))
    best = None
    if data and fmt.value == 32:
        v, i = S.ctypes.cast(data, S.ctypes.POINTER(c_ulong)), 0
        while i + 2 < n.value:
            w, h = v[i], v[i + 1]
            if not 0 < w <= 1024 or not 0 < h <= 1024 or i + 2 + w * h > n.value:
                break
            if not best or (best[0] < ICON < w or w < best[0] and w >= ICON or best[0] < w <= ICON):
                best = w, h, i + 2
            i += 2 + w * h
        if best:
            w, h, at = best
            raw = bytearray()
            for p in v[at:at + w * h]:
                raw += bytes(((p >> 16) & 255, (p >> 8) & 255, p & 255, (p >> 24) & 255))
            best = GdkPixbuf.Pixbuf.new_from_bytes(GLib.Bytes.new(bytes(raw)), GdkPixbuf.Colorspace.RGB, True, 8, w, h, w * 4)
    if data:
        X.XFree(data)
    if best:
        return best.scale_simple(ICON, ICON, GdkPixbuf.InterpType.BILINEAR)
    theme = Gtk.IconTheme.get_default()
    for name in [c for c in text_of(win, 67).lower().split("\0") if c] + ["application-x-executable"]:
        if theme.has_icon(name):
            return theme.load_icon(name, ICON, Gtk.IconLookupFlags.FORCE_SIZE)
    return None


class Panel(Gtk.Window):
    def __init__(self):
        super().__init__(title="Screens", decorated=False, resizable=False, skip_taskbar_hint=True, type_hint=Gdk.WindowTypeHint.UTILITY)
        self.set_keep_above(True)
        self.stick()
        self.connect("destroy", Gtk.main_quit)
        self.connect("key-press-event", lambda _, e: e.keyval == Gdk.KEY_Escape and Gtk.main_quit())
        self.connect("size-allocate", lambda *_: self.put_in_place())
        self.box = Gtk.Box(name="screens", orientation=Gtk.Orientation.VERTICAL, spacing=12)
        self.add(self.box)
        self.pictures, self.last, self.areas, self.icons = [], None, None, {}
        self.refresh()
        self.show_all()
        self.tick = 0
        GLib.timeout_add(125, self.keep_painting)
        GLib.timeout_add(400, self.refresh)

    def put_in_place(self):
        m = S.laptop()
        ax, ay, aw, ah = snap.area(*snap.middle(m))
        w, h = self.get_size()
        spot = ax + (aw - w) // 2, ay + ah - h - 16
        if spot != getattr(self, "spot", None):
            self.spot = spot
            self.move(*spot)

    def windows(self):
        there, out = S.others(), []
        for win in get(S.ROOT, S.CLIENTS):
            if S.real(win) and atom("_NET_WM_STATE_SKIP_TASKBAR") not in get(win, snap.STATE):
                m = S.on_other(win, there)
                name = text_of(win, atom("_NET_WM_NAME")) or text_of(win, 39) or "Window"
                out.append((win, name, there.index(m) if m else -1))
        return out

    def refresh(self):
        areas = S.others()
        if areas != self.areas:
            self.areas, self.last = areas, None
            snap.MONITORS = snap.monitors()
        state = self.windows()
        if state != self.last and not getattr(self, "dragging", False):
            self.last = state
            self.build(state)
        return True

    def build(self, state):
        for c in self.box.get_children():
            self.box.remove(c)
        self.pictures = []
        names = [l for _, l in S.read_flag().get("screens", [])]
        if not self.areas:
            self.box.add(Gtk.Label(label="No other screen is connected.\nPlug one in and it appears here.", justify=Gtk.Justification.CENTER))
        else:
            row = Gtk.Box(spacing=14, halign=Gtk.Align.CENTER)
            wide = {1: 720, 2: 520}.get(len(self.areas), 380)
            for i, a in enumerate(self.areas):
                card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
                spot = Gtk.EventBox(name="picture", visible_window=True)
                image = Gtk.Image()
                spot.add(image)
                size = wide, max(1, wide * a[3] // a[2])
                image.set_size_request(*size)
                spot.connect("button-release-event", lambda _, e, a=a: e.button == 1 and S.enter(a))
                self.accept(spot, lambda win, a=a: S.to_monitor(win, a))
                card.add(spot)
                card.add(Gtk.Label(label=names[i] if i < len(names) else f"Screen {i + 1}"))
                row.add(card)
                self.pictures.append((image, a, size))
            self.box.add(row)
        line = Gtk.EventBox(name="line")
        rows = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.name = Gtk.Label(name="name", ellipsize=3, max_width_chars=60)
        self.idle = "Drag an icon onto the screen. Click the screen to go there." if self.areas else ""
        self.name.set_text(self.idle)
        for i, (win, name, at) in enumerate(state):
            if i % 12 == 0:                    # twelve icons in a line, then the next line
                flow = Gtk.Box(spacing=4, halign=Gtk.Align.CENTER)
                rows.add(flow)
            one = Gtk.EventBox(name="app", visible_window=True)
            if at >= 0:
                one.get_style_context().add_class("there")
            pic = self.icons.get(win) or icon_of(win)
            self.icons[win] = pic
            one.add(Gtk.Image.new_from_pixbuf(pic) if pic else Gtk.Label(label=name[:2]))
            where = f"  (on {names[at].split(':')[0]})" if 0 <= at < len(names) else ""
            one.connect("enter-notify-event", lambda w, _, t=name + where: (self.name.set_text(t), w.get_style_context().add_class("over"))[0])
            one.connect("leave-notify-event", lambda w, _: (self.name.set_text(self.idle), w.get_style_context().remove_class("over"))[0])
            one.drag_source_set(Gdk.ModifierType.BUTTON1_MASK, [Gtk.TargetEntry.new("dotfiles/window", Gtk.TargetFlags.SAME_APP, 0)], Gdk.DragAction.MOVE)
            if pic:
                one.drag_source_set_icon_pixbuf(pic)
            one.connect("drag-begin", lambda *_: setattr(self, "dragging", True))
            one.connect("drag-end", lambda *_: setattr(self, "dragging", False))
            one.connect("drag-data-get", lambda _, c, data, i, t, win=win: data.set(data.get_target(), 8, str(win).encode()))
            flow.add(one)
        line.add(rows)
        # dropping an icon back on the line brings the window back to the laptop
        self.accept(line, lambda win: S.on_other(win) and S.to_monitor(win, S.laptop()))
        self.box.add(line)
        self.box.add(self.name)
        self.box.show_all()
        self.spot = None
        self.paint()

    def accept(self, widget, act):
        widget.drag_dest_set(Gtk.DestDefaults.ALL, [Gtk.TargetEntry.new("dotfiles/window", Gtk.TargetFlags.SAME_APP, 0)], Gdk.DragAction.MOVE)

        def dropped(_, context, x, y, data, info, when):
            win = int(data.get_data() or b"0")
            if win:
                if S.hidden(win):              # a minimized window: show it first
                    S.tell(win, "_NET_ACTIVE_WINDOW", 2)
                    GLib.timeout_add(120, lambda: act(win) and False)
                else:
                    act(win)
            self.dragging = False
        widget.connect("drag-data-received", dropped)

    def keep_painting(self):
        """Eight pictures a second while you are on that screen, two otherwise."""
        self.tick += 1
        if self.tick % 4 == 0 or S.mouse_on():
            self.paint()
        return True

    def paint(self):
        root = Gdk.get_default_root_window()
        x, y, _ = pointer()
        for image, a, (w, h) in self.pictures:
            shot = Gdk.pixbuf_get_from_window(root, *a)
            if not shot:
                continue
            small = shot.scale_simple(w, h, GdkPixbuf.InterpType.BILINEAR)
            if S.inside(a, x, y):              # the mouse is not part of the picture, so mark it
                mx, my = (x - a[0]) * w // a[2], (y - a[1]) * h // a[3]
                mx, my = min(mx, w - 9), min(my, h - 9)
                for color, inset in ((0x161C18FF, 0), (0xDCD9C8FF, 2)):
                    small.new_subpixbuf(mx + inset, my + inset, 9 - 2 * inset, 9 - 2 * inset).fill(color)
            image.set_from_pixbuf(small)
        return True


def main():
    mine = r"^\S*python\S* \S*bin/screens\.py panel$"
    old = [int(p) for p in subprocess.run(["pgrep", "-f", mine], capture_output=True, text=True).stdout.split() if int(p) != os.getpid()]
    for pid in old:
        os.kill(pid, signal.SIGTERM)
    if not old:
        signal.signal(signal.SIGTERM, signal.SIG_DFL)
        Panel()
        Gtk.main()
