#!/usr/bin/env -S fish --no-config
# Quick settings in one list. It stays open after a switch, so you can change several things.
set bin (path dirname (path resolve (status filename)))
while true
    set wifi (nmcli -t -f TYPE,STATE,CONNECTION device 2>/dev/null | string replace -rf '^wifi:connected:' '')[1]
    test -n "$wifi"; or set wifi "not connected"
    test (nmcli radio wifi 2>/dev/null; or echo x) = disabled; and set wifi off
    set bt off
    for r in /sys/class/rfkill/*
        test (cat $r/type 2>/dev/null; or echo x) = bluetooth; and test (cat $r/state) = 1; and set bt on
    end
    set quiet (dunstctl is-paused 2>/dev/null)
    test "$quiet" = true; and set notes off; or set notes on
    set mode (powerprofilesctl get 2>/dev/null; or echo unknown)
    # the same names as in the bar
    switch $mode
        case power-saver; set name Saver
        case balanced; set name Balanced
        case performance; set name Performance
        case '*'; set name $mode
    end
    set sound (wpctl get-volume @DEFAULT_AUDIO_SINK@ 2>/dev/null)
    set level (math -s0 (string match -r '[\d.]+' -- $sound; or echo 0) x 100)%
    string match -q '*MUTED*' -- $sound; and set level "$level, muted"
    set rows "Wi-Fi: $wifi" "Bluetooth: $bt" "Volume: $level" "Notifications: $notes" "Power mode: $name" "Fan: $($bin/power-mode.py fan-state)" "Screens" "Power menu"
    switch (printf '%s\n' $rows | rofi -dmenu -i -p Control -format i -no-custom)
        case 0; exec $bin/wifi-menu.fish
        case 1; exec blueman-manager
        case 2; exec pavucontrol
        case 3; dunstctl set-paused toggle
        case 4
            set all (powerprofilesctl list 2>/dev/null | string match -rg '^\W*([a-z-]+):$')
            test (count $all) -gt 0; or continue
            powerprofilesctl set $all[(math (contains -i -- $mode $all; or echo 0) % (count $all) + 1)]
        case 5; $bin/power-mode.py fan
        case 6; exec arandr
        case 7; exec $bin/power.fish
        case '*'; exit
    end
end
