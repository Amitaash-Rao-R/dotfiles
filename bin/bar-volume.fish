#!/usr/bin/env -S fish --no-config
# Speaker icon for the bar. Prints an icon, and the popup text on the error channel (that is how tint2 reads it).
source (path dirname (path resolve (status filename)))/icon.fish
set -g bar (pgrep -n -u (id -u) -x tint2; or echo $fish_pid)[1]
function draw
    # the bar is gone (logging out), so stop too, together with the listener below
    if not test -d /proc/$bar; pkill -P $fish_pid -x pactl; exit; end
    set -l v (wpctl get-volume @DEFAULT_AUDIO_SINK@ 2>/dev/null)
    set -l n (math -s0 (string match -r '[\d.]+' -- $v; or echo 0) x 100)
    set -l icon 󰕾
    set -l tip "Volume: $n%"
    if test -z "$v"
        set icon 󰝟; set tip "No sound device"
    else if string match -q '*MUTED*' -- $v
        set icon 󰝟; set tip "Volume: muted"
    else if test $n -lt 34; set icon 󰕿
    else if test $n -lt 67; set icon 󰖀
    end
    test "$icon$tip" = "$last"; and return
    set -g last "$icon$tip"
    printf '\x1b[2J%s' $tip >&2
    icon $icon
end
draw
# wait for changes instead of checking all the time
while true
    pactl subscribe 2>/dev/null | while read -l line
        string match -qr 'sink|server' -- $line; and draw
    end
    sleep 3
    draw
end
