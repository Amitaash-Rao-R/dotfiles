#!/usr/bin/env python3
"""Makes every icon in the bar equally wide.  icon-widths.py SIZE_ICONS SIZE_APPS
Every symbol has its own width, so this measures them with the font of this computer. apply.fish runs it.
It writes the spaces to put on both sides of each symbol to .icons, and prints the padding for the apps button and the power button."""
import ctypes as c, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.realpath(__file__)))
SPACE = 14        # empty space beside the widest symbol, both sides together
SYMBOL = re.compile("[\U000f0000-\U000ffffd\ue000-\uf8ff]")

P, PC, G = c.CDLL("libpango-1.0.so.0"), c.CDLL("libpangocairo-1.0.so.0"), c.CDLL("libgobject-2.0.so.0")
def fn(lib, name, res, *args):
    f = getattr(lib, name); f.restype, f.argtypes = res, args
    return f
ptr = c.c_void_p
ctx = fn(P, "pango_font_map_create_context", ptr, ptr)(fn(PC, "pango_cairo_font_map_get_default", ptr)())
fn(PC, "pango_cairo_context_set_resolution", None, ptr, c.c_double)(ctx, 96)
layout = fn(P, "pango_layout_new", ptr, ptr)(ctx)
set_font = fn(P, "pango_layout_set_font_description", None, ptr, ptr)
set_markup = fn(P, "pango_layout_set_markup", None, ptr, c.c_char_p, c.c_int)
get_size = fn(P, "pango_layout_get_pixel_size", None, ptr, ptr, ptr)
def width(markup, size):
    set_font(layout, fn(P, "pango_font_description_from_string", ptr, c.c_char_p)(f"Symbols Nerd Font {size}".encode()))
    set_markup(layout, markup.encode(), -1)
    w, h = c.c_int(), c.c_int()
    get_size(layout, c.byref(w), c.byref(h))
    return w.value

baseline = fn(P, "pango_layout_get_baseline", c.c_int, ptr)

def gap(pixels, size, symbol):
    """spaces that are exactly this wide and leave the symbol at the same height"""
    if pixels <= 0:
        return ""
    alone = width(symbol, size)
    level = baseline(layout)
    for n in range(1, 9):
        for k in range(2 * int(float(size)), 1, -1):
            text = f'<span size="{k * 512}">{" " * n}</span>'
            if width(text + symbol, size) == alone + pixels and baseline(layout) == level:
                return text
    return ""

icons, apps = sys.argv[1:3]
found = set()
for f in ("bar-light.fish", "bar-volume.fish", "bar-wifi.fish", "bar-awake.fish", "power-mode.py"):
    found |= set(SYMBOL.findall(open(f"{ROOT}/bin/{f}").read()))
buttons = [SYMBOL.search(t)[0] for t in re.findall(r"^button_text = (.*)$", open(f"{ROOT}/templates/tint2rc").read(), re.M)]
sizes = [width(s, n) for s, n in zip(buttons, (apps, icons))]
box = max(max(width(s, icons) for s in found) + SPACE, max(sizes) + 6)
box += (box - sizes[-1]) % 2          # so the same number of pixels fits on both sides of the power symbol
with open(f"{ROOT}/.icons", "w") as out:
    for s in sorted(found):
        need = box - SPACE - width(s, icons)
        print(s, gap(need // 2, icons, s), gap(need - need // 2, icons, s), sep="\t", file=out)
print(*[(box - n) // 2 for n in sizes], sep="\n")
