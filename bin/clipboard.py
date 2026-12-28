#!/usr/bin/env python3
"""Clipboard history (text only).

  clipboard.py watch   runs in the background and remembers the last 50 copied texts
  clipboard.py pick    shows them in a list; the one you choose is copied again

The history lives in memory only, so it is gone after a restart. Password managers can mark
a copied password as secret, and those are never remembered.
Copied text also stays available after the app it came from is closed.
"""
import ctypes, json, os, subprocess, sys
from ctypes import c_char_p, c_int, c_long, c_ulong, c_void_p

FILE = (os.environ.get("XDG_RUNTIME_DIR") or "/tmp") + f"/clipboard-{os.getuid()}.json"
XCLIP = ["xclip", "-selection", "clipboard"]


def load():
    try:
        return json.load(open(FILE))
    except (OSError, ValueError):
        return []


def read(*kind):
    try:
        r = subprocess.run(XCLIP + ["-o", *kind], capture_output=True, timeout=2)
        return r.stdout.decode("utf-8", "replace") if r.returncode == 0 else ""
    except subprocess.TimeoutExpired:
        return ""


if sys.argv[1:] == ["pick"]:
    items = load()
    if not items:
        subprocess.run(["notify-send", "Clipboard is empty", "Copied text will show up here"])
        sys.exit()
    rows = "\n".join(" ".join(t.split())[:200] for t in items)
    r = subprocess.run(["rofi", "-dmenu", "-i", "-p", "Clipboard", "-format", "i"], input=rows, capture_output=True, text=True)
    if r.returncode == 0 and r.stdout.strip().isdigit():
        subprocess.run(XCLIP + ["-i"], input=items[int(r.stdout)], text=True)
    sys.exit()

X, F = ctypes.CDLL("libX11.so.6"), ctypes.CDLL("libXfixes.so.3")
X.XOpenDisplay.restype, X.XOpenDisplay.argtypes = c_void_p, [c_char_p]
X.XDefaultRootWindow.restype, X.XDefaultRootWindow.argtypes = c_ulong, [c_void_p]
X.XInternAtom.restype, X.XInternAtom.argtypes = c_ulong, [c_void_p, c_char_p, c_int]
X.XNextEvent.argtypes = [c_void_p, c_void_p]
F.XFixesSelectSelectionInput.argtypes = [c_void_p, c_ulong, c_ulong, c_ulong]
F.XFixesQueryExtension.argtypes = [c_void_p, c_void_p, c_void_p]
D = X.XOpenDisplay(None)
a, b, event = c_int(), c_int(), (c_long * 24)()
F.XFixesQueryExtension(D, ctypes.byref(a), ctypes.byref(b))
F.XFixesSelectSelectionInput(D, X.XDefaultRootWindow(D), X.XInternAtom(D, b"CLIPBOARD", 0), 7)
os.umask(0o077)
last = ""                                      # what is copied right now, unless it is secret or not text
while True:
    X.XNextEvent(D, event)                     # sleeps until something is copied
    if event[5] & 0xFFFFFFFF:                  # the app that held the copied text was closed: hold it from now on
        if last:
            subprocess.run(XCLIP + ["-i"], input=last, text=True)
        continue
    last = ""
    kinds = read("-t", "TARGETS")
    if "UTF8_STRING" not in kinds or "passwordManagerHint" in kinds:
        continue
    text = last = read("-t", "UTF8_STRING")
    if text.strip() and len(text) < 200000:
        items = [text] + [t for t in load() if t != text]
        with open(FILE + ".new", "w") as f:
            json.dump(items[:50], f)
        os.replace(FILE + ".new", FILE)
