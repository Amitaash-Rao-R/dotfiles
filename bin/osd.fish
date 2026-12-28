#!/usr/bin/env -S fish --no-config
# osd.fish volume up|down|mute  |  mic mute  |  light up|down  |  touchpad on|off
function show -a title value
    # the bar only makes sense for levels, so on/off messages come without one
    set -l bar
    test -n "$value"; and set bar -h int:value:$value
    dunstify -a osd -t 1200 -h string:x-dunst-stack-tag:osd $bar "$title"
end
# scrolling on a bar icon: keep the popup of that icon open too, with the new value
function hover -a text
    set -l run $XDG_RUNTIME_DIR
    test -n "$run"; or set run /tmp
    echo $text > $run/bar-hover
    set -q EXECP_X; or return
    set -l helper (path dirname (status filename))/hover.py
    $helper $text &
end
switch "$argv[1]"
    case volume
        switch $argv[2]
            case up;   wpctl set-mute @DEFAULT_AUDIO_SINK@ 0; wpctl set-volume -l 1 @DEFAULT_AUDIO_SINK@ 5%+
            case down; wpctl set-volume @DEFAULT_AUDIO_SINK@ 5%-
            case mute; wpctl set-mute @DEFAULT_AUDIO_SINK@ toggle
        end
        set v (wpctl get-volume @DEFAULT_AUDIO_SINK@)
        set n (math -s0 (string match -r '[\d.]+' -- $v) x 100)
        if string match -q '*MUTED*' -- $v; hover "Volume: muted"; show "Volume: muted"
        else; hover "Volume: $n%"; show "Volume: $n%" $n; end
    case mic
        wpctl set-mute @DEFAULT_AUDIO_SOURCE@ toggle
        string match -q '*MUTED*' -- (wpctl get-volume @DEFAULT_AUDIO_SOURCE@); and show "Microphone off"; or show "Microphone on"
    case touchpad
        show "Touchpad $argv[2]"
    case light
        set n (brightnessctl -m -c backlight | string split , | string trim -c %)[4]
        if test $argv[2] = up; brightnessctl -q -c backlight set 5%+
        # never lower than 1%, or the screen could go completely black
        else if test "$n" -le 6; brightnessctl -q -c backlight set 1%
        else; brightnessctl -q -c backlight set 5%-; end
        set n (brightnessctl -m -c backlight | string split ,)[4]
        hover "Brightness: $n"
        show "Brightness: $n" (string trim -c % -- $n)
end
