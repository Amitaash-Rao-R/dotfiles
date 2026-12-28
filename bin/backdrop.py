#!/usr/bin/env python3
"""Makes a still picture from the wallpaper, darkened with the theme color: used by the lock and login screens.

  backdrop.py OUT.png WIDTHxHEIGHT BGCOLOR TEXTCOLOR FONT WALLPAPER [BIG TEXT] [SMALL TEXT]
"""
import os, sys
import gi
gi.require_version("Gdk", "3.0")
gi.require_version("Gtk", "3.0")
from gi.repository import GLib, Gtk

out, size, bg, text, font, wall = sys.argv[1:7]
big, small = (sys.argv[7:9] + ["", ""])[:2]
w, h = map(int, size.split("x"))
rgb = ", ".join(str(int(bg[i:i + 2], 16)) for i in (0, 2, 4))
picture = f', url("{GLib.filename_to_uri(wall)}")' if os.path.isfile(wall) else ""
css = Gtk.CssProvider()
css.load_from_data(f"""
#back {{ background-color: #{bg}; background-image: linear-gradient(rgba({rgb}, .72), rgba({rgb}, .72)){picture}; background-size: cover; background-position: center; }}
#big, #small {{ color: #{text}; background: none; font-family: "{font}"; }}
#big {{ font-size: {h // 18}px; font-weight: bold; }}
#small {{ font-size: {h // 48}px; }}
""".encode())
win, stack, back = Gtk.OffscreenWindow(), Gtk.Overlay(), Gtk.Box(name="back")
back.set_size_request(w, h)
stack.add(back)
for name, words, top in ("big", big, 0.22), ("small", small, 0.70):
    label = Gtk.Label(label=words, name=name, halign="center", valign="start", margin_top=int(h * top))
    stack.add_overlay(label)
win.add(stack)
for widget in stack.get_children():
    widget.get_style_context().add_provider(css, 900)
win.show_all()
for _ in range(300):
    while Gtk.events_pending():
        Gtk.main_iteration()
    shot = win.get_pixbuf()
    if shot and shot.get_width() == w and shot.get_height() == h:
        break
    GLib.usleep(10000)
else:
    sys.exit(1)
shot.savev(out + ".new", "png", [], [])
os.chmod(out + ".new", 0o600)
os.replace(out + ".new", out)
