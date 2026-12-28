#!/usr/bin/env -S fish --no-config
set root (path dirname (path dirname (path resolve (status filename))))
source $root/settings.fish
rofi -dmenu -i -p Shortcuts -theme-str "window { width: 800px; } element-text { tab-stops: [ 300px ]; } listview { lines: 14; }" < $root/.shortcuts >/dev/null
