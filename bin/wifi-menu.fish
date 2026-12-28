#!/usr/bin/env -S fish --no-config
# Pick a Wi-Fi network from a list.
function pick; rofi -dmenu -i $argv; end
function ask; rofi -dmenu -password -p "$argv" -theme-str 'entry { placeholder: "Type the password, then press Enter"; } listview { enabled: false; }' </dev/null; end
function done_; notify-send "Connected to $go"; exit; end
if test (nmcli radio wifi) = disabled
    test (echo "Turn Wi-Fi on" | pick -p Wi-Fi) = "Turn Wi-Fi on"; and nmcli radio wifi on
    exit
end
# show what is already known at once; searching takes seconds, so that goes on behind it, for the next time
set fields -t -f IN-USE,SIGNAL,SSID device wifi list
set found (nmcli $fields --rescan no)
test (count $found) -gt 0; or set found (nmcli $fields)
nmcli device wifi rescan >/dev/null 2>&1 &
set seen; set rows
# the network in use first, then the strongest; a network with several senders is listed once
for line in (string match -r '^\*.*' -- $found) (string match -rv '^\*' -- $found | sort -t : -k 2,2 -rn)
    set -l part (string split -m 2 : -- $line)
    set -l n (string replace -a '\\:' : -- $part[3] | string replace -a '\\\\' '\\')
    test -n "$n"; or continue
    contains -- $n $seen; and continue
    set -a seen $n
    set -l icon 󰤟
    if test $part[2] -ge 75; set icon 󰤨; else if test $part[2] -ge 50; set icon 󰤥; else if test $part[2] -ge 25; set icon 󰤢; end
    set -l text (string replace -a '&' '&amp;' -- $n | string replace -a '<' '&lt;')
    test "$part[1]" = '*'; and set text "<b>$text</b>  (connected)"
    set -a rows "<span font_family=\"Symbols Nerd Font\">$icon</span>   $text"
end
set -a seen "Turn Wi-Fi off" "Network settings"
set at (printf '%s\n' $rows "Turn Wi-Fi off" "Network settings" | pick -p Wi-Fi -markup-rows -no-custom -format i)
test -n "$at"; or exit
set -g go $seen[(math $at + 1)]
switch "$go"
    case ''; exit
    case "Turn Wi-Fi off"; nmcli radio wifi off; exit
    case "Network settings"; nm-connection-editor; exit
end

if contains -- $go (nmcli -t -f NAME connection show | string replace -a '\\:' :)
    nmcli connection up id $go >/dev/null 2>&1; and done_
    # known network, but it did not work: the saved password may be wrong, so offer to replace it
    set pw (ask "New password"); or exit
    test -n "$pw"; or exit
    nmcli connection modify id $go wifi-sec.key-mgmt wpa-psk wifi-sec.psk $pw >/dev/null 2>&1
    nmcli connection up id $go >/dev/null 2>&1; and done_
else
    set pw (ask Password); or exit
    if test -n "$pw"
        nmcli device wifi connect $go password $pw >/dev/null 2>&1; and done_
    else
        nmcli device wifi connect $go >/dev/null 2>&1; and done_
    end
    # do not keep a network that never worked, or its wrong password would be used again
    nmcli connection delete id $go >/dev/null 2>&1
end
notify-send -u critical "Could not connect to $go" "Check the password and try again"
