#!/usr/bin/env python3
"""Keeps the popup of a bar icon open while you scroll on it.  hover.py "text"
The bar hides its own popup on every scroll, so this draws the same one in the same place.
osd.fish starts it, and writes newer text to the file below. It quits when the mouse leaves the icon."""
import ctypes as c, fcntl, os, re, sys, time

FILE = (os.environ.get("XDG_RUNTIME_DIR") or "/tmp") + "/bar-hover"
try:
    inx, iny, wide, high = (int(os.environ["EXECP_" + k]) for k in "XYWH")   # the bar says where in the icon the mouse is
except (KeyError, ValueError):
    sys.exit("hover.py is started by the bar")
lock = open(FILE + ".lock", "w")
for _ in range(8):   # the popup of the icon next to it may need a moment to close
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        break
    except OSError:
        time.sleep(0.01)
else:
    sys.exit()   # already open; it reads the file by itself

X, C = c.CDLL("libX11.so.6"), c.CDLL("libcairo.so.2")
P, PC, G = c.CDLL("libpango-1.0.so.0"), c.CDLL("libpangocairo-1.0.so.0"), c.CDLL("libgobject-2.0.so.0")
ptr, num, dbl, xid = c.c_void_p, c.c_int, c.c_double, c.c_ulong
def fn(lib, name, res, *args):
    f = getattr(lib, name); f.restype, f.argtypes = res, args
    return f
class Attr(c.Structure):
    _fields_ = [("bgpix", xid), ("bg", xid), ("bdpix", xid), ("bd", xid), ("bit", num), ("win", num), ("store", num),
                ("planes", xid), ("pixel", xid), ("under", num), ("events", c.c_long), ("no", c.c_long),
                ("override", num), ("cmap", xid), ("cursor", xid)]
class Info(c.Structure):
    _fields_ = [("x", num), ("y", num), ("w", num), ("h", num), ("bw", num), ("depth", num), ("visual", ptr), ("root", xid),
                ("cls", num), ("bit", num), ("win", num), ("store", num), ("planes", xid), ("pixel", xid), ("under", num),
                ("cmap", xid), ("inst", num), ("state", num), ("all", c.c_long), ("your", c.c_long), ("no", c.c_long),
                ("override", num), ("screen", ptr)]
class Rect(c.Structure):
    _fields_ = [("x", num), ("y", num), ("w", num), ("h", num)]

D = fn(X, "XOpenDisplay", ptr, c.c_char_p)(None) or sys.exit("no display")
quiet = c.CFUNCTYPE(num, ptr, ptr)(lambda *_: 0)   # windows may close while we look at them
fn(X, "XSetErrorHandler", ptr, ptr)(quiet)
ROOT = fn(X, "XDefaultRootWindow", xid, ptr)(D)
query = fn(X, "XQueryPointer", num, ptr, xid, *[ptr] * 7)
def mouse():
    r, kid, x, y, a, b, m = xid(), xid(), num(), num(), num(), num(), c.c_uint()
    query(D, ROOT, *map(c.byref, (r, kid, x, y, a, b, m)))
    return x.value, y.value, kid.value
info = fn(X, "XGetWindowAttributes", num, ptr, xid, ptr)
def look(w):
    i = Info()
    return i if info(D, w, c.byref(i)) else None
flush, sync = fn(X, "XFlush", num, ptr), fn(X, "XSync", num, ptr, num)

mx, my, bar = mouse()
left, top = mx - inx, my - iny
panel = look(bar)
if not panel:
    sys.exit()

# the same look as the popups of the bar, taken from its config
conf = open(os.path.expanduser("~/.config/tint2/tint2rc")).read()
def opt(name, text=conf):
    return re.search(rf"^{name} *= *(.*?) *$", text, re.M)[1]
def color(value):
    h, alpha = value.split()
    return [int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)]
style = re.split(r"^rounded *=", conf, flags=re.M)[int(opt("tooltip_background_id"))]
back, edge, line = color(opt("background_color", style)), color(opt("border_color", style)), int(opt("border_width", style))
ink, (padx, pady) = color(opt("tooltip_font_color")), map(int, opt("tooltip_padding").split()[:2])

ctx = fn(P, "pango_font_map_create_context", ptr, ptr)(fn(PC, "pango_cairo_font_map_get_default", ptr)())
fn(PC, "pango_cairo_context_set_resolution", None, ptr, dbl)(ctx, 96)
layout = fn(P, "pango_layout_new", ptr, ptr)(ctx)
fn(P, "pango_layout_set_font_description", None, ptr, ptr)(
    layout, fn(P, "pango_font_description_from_string", ptr, c.c_char_p)(opt("tooltip_font").encode()))
set_text = fn(P, "pango_layout_set_text", None, ptr, c.c_char_p, num)
extents = fn(P, "pango_layout_get_pixel_extents", None, ptr, ptr, ptr)

def box_x():
    """Where the bar put its own popup for this icon. That one is hidden now but still exists."""
    guess = left + min(wide // 3, 22)
    r, up, kids, n = xid(), xid(), c.POINTER(xid)(), c.c_uint()
    fn(X, "XQueryTree", num, ptr, xid, *[ptr] * 4)(D, ROOT, *map(c.byref, (r, up, kids, n)))
    for w in kids[:n.value]:
        if w >> 21 == bar >> 21 and w != bar:   # made by the same program
            i = look(w)
            if i and i.override and i.y + i.h == panel.y and abs(i.x - guess) <= 12:
                return i.x
    return guess

put = fn(X, "XMoveResizeWindow", num, ptr, xid, num, num, c.c_uint, c.c_uint)
rgb = fn(C, "cairo_set_source_rgb", None, ptr, dbl, dbl, dbl)
area = fn(C, "cairo_rectangle", None, ptr, dbl, dbl, dbl, dbl)
fill, go = fn(C, "cairo_fill", None, ptr), fn(C, "cairo_move_to", None, ptr, dbl, dbl)
show = fn(PC, "pango_cairo_show_layout", None, ptr, ptr)
surface = fn(C, "cairo_xlib_surface_create", ptr, ptr, xid, ptr, num, num)
screen = look(ROOT)
start_x = box_x()
attr = Attr(override=1)
win = fn(X, "XCreateWindow", xid, ptr, xid, num, num, c.c_uint, c.c_uint, c.c_uint, num, c.c_uint, ptr, xid, ptr)(
    D, ROOT, 0, 0, 1, 1, 0, 0, 1, None, 1 << 9, c.byref(attr))
pixmap = fn(X, "XCreatePixmap", xid, ptr, xid, c.c_uint, c.c_uint, c.c_uint)
free, paper = fn(X, "XFreePixmap", num, ptr, xid), fn(X, "XSetWindowBackgroundPixmap", num, ptr, xid, xid)
clear = fn(X, "XClearWindow", num, ptr, xid)

def draw(text):
    set_text(layout, text.encode(), -1)
    ink_box, size = Rect(), Rect()
    extents(layout, c.byref(ink_box), c.byref(size))
    w, h = size.w + 2 * (padx + line), size.h + 2 * (pady + line)
    # drawn off screen first and used as the background of the window, so it never flickers
    pix = pixmap(D, ROOT, w, h, screen.depth)
    s = surface(D, pix, screen.visual, w, h)
    cr = fn(C, "cairo_create", ptr, ptr)(s)
    rgb(cr, *edge); area(cr, 0, 0, w, h); fill(cr)
    rgb(cr, *back); area(cr, line, line, w - 2 * line, h - 2 * line); fill(cr)
    rgb(cr, *ink); go(cr, line + padx, line + pady); show(cr, layout)
    fn(C, "cairo_destroy", None, ptr)(cr); fn(C, "cairo_surface_finish", None, ptr)(s)
    fn(C, "cairo_surface_destroy", None, ptr)(s)
    paper(D, win, pix); free(D, pix)
    put(D, win, max(0, min(start_x, screen.w - w)), panel.y - h, w, h)
    clear(D, win)
    fn(X, "XMapRaised", num, ptr, xid)(D, win)
    flush(D)

old = None
while True:
    try:
        text = open(FILE).read().strip()
    except OSError:
        text = ""
    text = text or (sys.argv[1] if old is None else old)
    if text != old:
        draw(text)
        old = text
    time.sleep(0.03)
    mx, my, _ = mouse()
    if not (left <= mx < left + wide and top <= my < top + high):
        break
