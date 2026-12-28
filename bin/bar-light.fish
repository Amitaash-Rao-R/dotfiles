#!/usr/bin/env -S fish --no-config
# Sun icon for the bar: screen brightness. Prints an icon, and the popup text on the error channel (that is how tint2 reads it).
source (path dirname (path resolve (status filename)))/icon.fish
set -g bar (pgrep -n -u (id -u) -x tint2; or echo $fish_pid)[1]
function draw
    # the bar is gone (logging out), so stop too, together with the listener below
    if not test -d /proc/$bar; pkill -P $fish_pid -x udevadm; exit; end
    set -l n (brightnessctl -m -c backlight 2>/dev/null | string split ,)[4]
    set n (string trim -c % -- "$n")
    set -l icon 󰃠
    set -l tip "Brightness: $n%"
    if test -z "$n"
        set icon 󰃞; set tip "No screen brightness control"
    else if test $n -lt 34; set icon 󰃞
    else if test $n -lt 67; set icon 󰃟
    end
    test "$icon$tip" = "$last"; and return
    set -g last "$icon$tip"
    printf '\x1b[2J%s' $tip >&2
    icon $icon
end
draw
# the kernel reports every change, whoever makes it, so there is no need to keep checking
while true
    udevadm monitor --udev --subsystem-match=backlight 2>/dev/null | while read -l line
        string match -q '*change*' -- $line; and draw
    end
    sleep 3
    draw
end
