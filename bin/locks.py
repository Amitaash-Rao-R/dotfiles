#!/usr/bin/env python3
"""Shows whether Caps Lock or Num Lock is on.  locks.py caps | num"""
import ctypes, os, sys, time

X = ctypes.CDLL("libX11.so.6")
X.XOpenDisplay.restype = ctypes.c_void_p
for f in (X.XQueryKeymap, X.XkbGetIndicatorState, X.XKeysymToKeycode):
    f.argtypes = None
D = ctypes.c_void_p(X.XOpenDisplay(None))
name, sym, bit = {"caps": ("Caps Lock", 0xFFE5, 1), "num": ("Num Lock", 0xFF7F, 2)}[sys.argv[1]]
X.XKeysymToKeycode.restype = ctypes.c_ubyte
code = X.XKeysymToKeycode(D, ctypes.c_ulong(sym))

# a lock only switches off when the key is let go, so wait for that before reading it
keys = (ctypes.c_ubyte * 32)()
for _ in range(200):
    X.XQueryKeymap(D, keys)
    if not keys[code // 8] >> (code % 8) & 1:
        break
    time.sleep(0.01)
state = ctypes.c_uint()
X.XkbGetIndicatorState(D, ctypes.c_uint(0x100), ctypes.byref(state))
on = bool(state.value & bit)
os.execvp("dunstify", ["dunstify", "-a", "osd", "-t", "1200", "-h", "string:x-dunst-stack-tag:osd",
                       f"{name} {'on' if on else 'off'}"])
