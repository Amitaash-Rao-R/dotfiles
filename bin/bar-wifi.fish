#!/usr/bin/env -S fish --no-config
# Network icon for the bar. The popup text goes to the error channel (that is how tint2 reads it).
source (path dirname (path resolve (status filename)))/icon.fish
function look
    for d in (nmcli -t -f TYPE,STATE,CONNECTION device 2>/dev/null)
        set d (string split -m2 : -- $d)
        test "$d[1]" = ethernet -a "$d[2]" = connected; and set now 󰈀 "Wired network: connected"; and return
    end
    test (nmcli radio wifi 2>/dev/null; or echo x) = disabled; and set now 󰤮 "Wi-Fi: off"; and return
    set -l w (nmcli -t -f ACTIVE,SIGNAL,SSID device wifi list --rescan no 2>/dev/null | string match 'yes:*')[1]
    test -z "$w"; and set now 󰤯 "Wi-Fi: not connected"; and return
    set w (string split -m2 : -- $w)
    set -l icons 󰤟 󰤢 󰤥 󰤨
    set -l words Weak Fair Good Strong
    set -l i (math "min(4, floor($w[2] / 25) + 1)")
    set now $icons[$i] "Wi-Fi: "(string replace -a '\\:' : -- $w[3])\n"Signal: $words[$i]"
end
function draw
    set -g now
    look
    test "$now" = "$last"; and return
    set -g last "$now"
    printf '\x1b[2J%s' $now[2] >&2
    icon $now[1]
end
# redraws when the network changes, and once a minute for the signal strength
while true
    draw
    timeout 60 nmcli monitor 2>/dev/null | while read -l line; draw; end
    set -l how $pipestatus[1]
    test $how -eq 124; or sleep 5
end
