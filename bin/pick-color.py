#!/usr/bin/env python3
"""Click anywhere on the screen: the color there is copied as #rrggbb. Right-click or Esc cancels."""
import ctypes, subprocess, sys, time
from ctypes import c_char_p, c_int, c_long, c_uint, c_ulong, c_void_p

X = ctypes.CDLL("libX11.so.6")
X.XOpenDisplay.restype, X.XOpenDisplay.argtypes = c_void_p, [c_char_p]
X.XDefaultRootWindow.restype, X.XDefaultRootWindow.argtypes = c_ulong, [c_void_p]
X.XCreateFontCursor.restype, X.XCreateFontCursor.argtypes = c_ulong, [c_void_p, c_uint]
X.XGrabPointer.argtypes = [c_void_p, c_ulong, c_int, c_uint, c_int, c_int, c_ulong, c_ulong, c_ulong]
X.XGrabKeyboard.argtypes = [c_void_p, c_ulong, c_int, c_int, c_int, c_ulong]
X.XNextEvent.argtypes = [c_void_p, c_void_p]
X.XGetImage.restype, X.XGetImage.argtypes = c_void_p, [c_void_p, c_ulong, c_int, c_int, c_uint, c_uint, c_ulong, c_int]
X.XGetPixel.restype, X.XGetPixel.argtypes = c_ulong, [c_void_p, c_int, c_int]
X.XKeysymToKeycode.restype, X.XKeysymToKeycode.argtypes = ctypes.c_ubyte, [c_void_p, c_ulong]
X.XCloseDisplay.argtypes = [c_void_p]
D = X.XOpenDisplay(None)
ROOT, cross = X.XDefaultRootWindow(D), X.XCreateFontCursor(D, 34)
for _ in range(50):                            # the shortcut's own keys may still be held down
    if X.XGrabPointer(D, ROOT, 0, 4, 1, 1, 0, cross, 0) == 0 and X.XGrabKeyboard(D, ROOT, 0, 1, 1, 0) == 0:
        break
    time.sleep(0.02)
else:
    sys.exit("the mouse is busy")
event, esc = (c_long * 24)(), X.XKeysymToKeycode(D, 0xFF1B)
while True:
    X.XNextEvent(D, event)
    ints = ctypes.cast(event, ctypes.POINTER(c_int))
    kind, x, y, detail = ints[0], ints[18], ints[19], ints[21]
    if kind == 2 and detail == esc or kind == 4 and detail == 3:
        sys.exit()
    if kind == 4 and detail == 1:
        break
color = f"#{X.XGetPixel(X.XGetImage(D, ROOT, x, y, 1, 1, 0xFFFFFFFF, 2), 0, 0) & 0xFFFFFF:06x}"
X.XCloseDisplay(D)
subprocess.run(["xclip", "-selection", "clipboard", "-i"], input=color, text=True)
subprocess.run(["notify-send", "Color copied", f"<span foreground='{color}'>███</span>  {color}"])
