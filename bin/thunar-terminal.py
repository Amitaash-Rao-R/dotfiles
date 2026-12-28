#!/usr/bin/env python3
"""Makes "Open Terminal Here" in Thunar use your terminal. Only that one action is changed; your own actions stay.

  thunar-terminal.py alacritty   use this terminal
  thunar-terminal.py --undo      back to Thunar's standard
"""
import os, re, sys

FILE = os.path.expanduser("~/.config/Thunar/uca.xml")
STANDARD = "exo-open --working-directory %f --launch TerminalEmulator"
want = STANDARD if sys.argv[1] == "--undo" else f"""sh -c 'cd "$1" &amp;&amp; exec {sys.argv[1]}' terminal %f"""
source = FILE if os.path.exists(FILE) else "/etc/xdg/Thunar/uca.xml"
if not os.path.exists(source) or source != FILE and want == STANDARD:
    sys.exit()
text = open(source, encoding="utf-8").read()
# (Thunar may write quotes as &apos;)
# Thunar's own action in any of its forms, or the one written here before
known = re.compile(r"<command>(?:exo-open [^<]*TerminalEmulator|xfce4-terminal[^<]*|sh -c [^<]*cd [^<]* exec [^<]* terminal %f)</command>")
new = known.sub(lambda m: f"<command>{want}</command>", text)
if new != text:
    os.makedirs(os.path.dirname(FILE), exist_ok=True)
    with open(FILE + ".new", "w", encoding="utf-8") as f:
        f.write(new)
    os.replace(FILE + ".new", FILE)
