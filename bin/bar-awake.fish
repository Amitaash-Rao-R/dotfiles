#!/usr/bin/env -S fish --no-config
# The cup in the bar. bin/awake.py writes what is going on; this only shows its last line.
#   empty dim cup: locks as usual   full cup: an app keeps the laptop awake   full green cup: you do
source (path dirname (path dirname (path resolve (status filename))))/settings.fish
source (path dirname (path resolve (status filename)))/icon.fish
set file (set -q XDG_RUNTIME_DIR; and echo $XDG_RUNTIME_DIR; or echo /tmp)/awake
set usual "Locks after $lock_after minutes. Click to stay awake"
test "$lock_after" = 0; and set usual "Never locks by itself"
function draw -a icon color tip
    printf '\x1b[2J%s' $tip >&2
    icon $icon $color
end
draw 󰛊 $dim $usual
# --pid: stops when the bar does (logging out). -F: keeps following when awake.py makes the file again
set bar (pgrep -n -u (id -u) -x tint2; or echo $fish_pid)
tail -n 1 -s 5 -F --pid=$bar[1] $file 2>/dev/null | while read -d \t -l state why
    switch "$state"
        case me;    draw 󰅶 $accent "Stay awake is on: the laptop will not lock. Click to turn it off"
        case app;   draw 󰅶 $text $why
        case never
            if test "$lock_after" = 0; draw 󰛊 $dim $usual; else; draw 󰅶 $text "Kept awake by a game or app"; end
        case '*';   draw 󰛊 $dim $usual
    end
end
