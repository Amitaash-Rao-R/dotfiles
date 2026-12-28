#!/usr/bin/env -S fish --no-config
# Battery in the bar: an icon that follows the charge, and the percentage. Nothing is shown on a computer without one.
# The popup text goes to the error channel (that is how tint2 reads it).
source (path dirname (path dirname (path resolve (status filename))))/settings.fish
set -g dir (path filter -d -- /sys/class/power_supply/BAT*)[1]
test -n "$dir"; or exit
set -g low 15
set -g empty_to_full 󰁺 󰁻 󰁼 󰁽 󰁾 󰁿 󰂀 󰂁 󰂂 󰁹
set -g charging 󰢜 󰂆 󰂇 󰂈 󰢝 󰂉 󰢞 󰂊 󰂋 󰂅
function value; test -r $dir/$argv[1]; and cat $dir/$argv[1] 2>/dev/null; end
function time_left -a state
    # some batteries report energy and power, others charge and current
    contains -- $state Charging Discharging; or return
    set -l now (value energy_now; or value charge_now)
    set -l full (value energy_full; or value charge_full)
    set -l flow (value power_now; or value current_now)
    test -n "$now" -a -n "$full" -a -n "$flow"; or return
    test $flow -gt 0; or return
    set -l amount $now
    test $state = Charging; and set amount (math "max(0, $full - $now)")
    set -l m (math -s0 "$amount * 60 / $flow")
    test $m -gt 0 -a $m -lt 1800; or return
    set -l h (math -s0 "$m / 60")
    set -l text
    test $h -gt 0; and set text "$h h"
    set -l rest (math "$m % 60")
    test $rest -gt 0; and set -a text "$rest min"
    test $state = Charging; and echo "Full in about $text"; or echo "About $text left"
end
function draw
    set -l n (value capacity); set -l state (value status)
    test -n "$n"; or return
    set -l step (math "max(1, min(10, round($n / 10)))")
    set -l icon $empty_to_full[$step]
    set -l color $text
    set -l tip "Battery: $n%"
    switch "$state"
        case Charging; set icon $charging[$step]; set tip "$tip, charging"
        case Full; set tip "Battery: full"
        case "Not charging"; set tip "$tip, plugged in"
        case Discharging
            if test $n -le $low
                set color $warn
                set -q warned; or notify-send -u critical "Battery low" "Plug in the charger"
                set -g warned yes
            end
    end
    test "$state" = Discharging; or set -e warned
    set -l left (time_left "$state")
    test -n "$left"; and set tip "$tip"\n"$left"
    if test "$tip$icon" != "$last"
        set -g last "$tip$icon"
        printf '\x1b[2J%s' "$tip" >&2
        echo "<span foreground=\"#$color\"><span font_family=\"Symbols Nerd Font\">$icon</span> $n%</span>"
    end
end
# redraws when the charger is plugged in or out, and once a minute
while true
    draw
    timeout 60 udevadm monitor --udev --subsystem-match=power_supply 2>/dev/null | while read -l line
        string match -q '*change*' -- $line; and draw
    end
    set -l how $pipestatus[1]
    test $how -eq 124; or sleep 5
end
