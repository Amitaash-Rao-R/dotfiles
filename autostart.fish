#!/usr/bin/env fish
# Started once at login by ~/.config/openbox/autostart
set root (path dirname (path resolve (status filename)))
source $root/settings.fish

# start an app only if it is installed and not already running
function once
    type -q $argv[1]; and not pgrep -x (string sub -l 15 -- $argv[1]) >/dev/null; and command $argv >/dev/null 2>&1 &
end

# locking: before sleep (closing the lid too) and after a while without input; and the clipboard history
function services
    if type -q xset
        xset r rate $repeat_delay $repeat_speed 2>/dev/null
        set -l s (math "$lock_after * 60")
        xset s $s 0 2>/dev/null
        test $s -gt 0; and xset dpms 0 0 (math $s + 60) 2>/dev/null; or xset -dpms 2>/dev/null
    end
    # -l: the laptop waits to sleep until the lock screen is really up
    set -l wait
    type -q i3lock; and set wait -l
    pkill -x xss-lock; and sleep 0.3
    type -q xss-lock; and command xss-lock $wait -- $root/bin/lock.fish >/dev/null 2>&1 &
    pkill -f 'clipboard.py watch'
    # no locking while a video plays. apply.fish keeps the running one, because it knows which apps asked; a login always starts a new one
    if not contains -- --services $argv; or not $root/bin/awake.py check 2>/dev/null
        command $root/bin/awake.py >/dev/null 2>&1 &
        disown 2>/dev/null
    end
    # other screens (HDMI, DisplayPort) switch on when they are plugged in
    command $root/bin/screens.py watch (contains -- --services $argv; and echo again) >/dev/null 2>&1 &
    disown 2>/dev/null
    type -q xclip; and command $root/bin/clipboard.py watch >/dev/null 2>&1 &
    disown 2>/dev/null
end
# touchpad
function touchpad
    type -q xinput; or return
    for id in (xinput list --id-only 2>/dev/null | string match -r '\d+')
        set -l props (xinput list-props $id 2>/dev/null | string collect)
        string match -q '*Tapping Enabled (*' -- $props; or continue
        xinput set-prop $id 'libinput Tapping Enabled' (test $tap_to_click = yes; and echo 1; or echo 0)
        xinput set-prop $id 'libinput Natural Scrolling Enabled' (test $natural_scroll = yes; and echo 1; or echo 0)
    end
end

# dark mode, font and icons for apps that follow the system
function system_look
    type -q gsettings; or return
    gsettings set org.gnome.desktop.interface color-scheme prefer-dark
    gsettings set org.gnome.desktop.interface font-name "$font $size_ui"
    gsettings set org.gnome.desktop.interface gtk-theme Adwaita-dark
    gsettings set org.gnome.desktop.interface icon-theme (test -d $HOME/.local/share/icons/dotfiles; and echo dotfiles; or echo $icons)   # made by apply.fish
end

function bar
    pgrep -x tint2 >/dev/null; or not type -q tint2; and return
    command $root/bin/run-bar.fish >/dev/null 2>&1 &
    disown 2>/dev/null
end

# Openbox can only start the system's own entries with an extra package (PyXDG), so start the useful ones here:
# the notices about restored snapshots
function system_entries
    type -q gio; or return
    for name in $argv
        set -l f /etc/xdg/autostart/$name.desktop
        test -f $f; or continue
        gio launch $f >/dev/null 2>&1 &
        disown 2>/dev/null
    end
end

if contains -- --services $argv
    services --services
    touchpad
    system_look
    bar
    exit
end
services
touchpad

# tell background services which session this is, so "follow the system" finds dark mode
type -q dbus-update-activation-environment; and dbus-update-activation-environment --systemd DISPLAY XAUTHORITY XDG_CURRENT_DESKTOP QT_QPA_PLATFORMTHEME 2>/dev/null
type -q xsetroot; and xsetroot -cursor_name left_ptr

system_look

$root/bin/wallpaper.fish restore
bar
once dunst
# the window that asks for your password; every system has it somewhere else
for agent in /usr/lib/{polkit-gnome,policykit-1-gnome}/polkit-gnome-authentication-agent-1 /usr/libexec/polkit-mate-authentication-agent-1 /usr/lib/*/polkit-mate/polkit-mate-authentication-agent-1 /usr/bin/lxpolkit
    test -x $agent; or continue
    command $agent >/dev/null 2>&1 &
    disown 2>/dev/null
    break
end

# tray icons: wait for the bar, and for anything the system starts by itself
sleep 3
type -q blueman-applet; and not pgrep -f blueman-applet >/dev/null; and command blueman-applet >/dev/null 2>&1 &
disown 2>/dev/null
python3 -c 'import xdg' 2>/dev/null; or system_entries limine-snapper-notify limine-restore-notify
