#!/bin/sh
# Sets everything up on a new computer:  git clone ... && ./install.sh
# It is safe to run again. Config files that were there before are kept, and remove.fish puts them back.
root=$(cd "$(dirname "$0")" && pwd)
if [ "$(id -u)" = 0 ]; then echo "Run this as your normal user, not with sudo. It asks for your password when it needs it."; exit 1; fi

if command -v pacman >/dev/null; then
    echo "Updating the system, so that new packages fit ..."
    sudo pacman -Syu --needed fish git || exit 1
    want=
    for p in $(cat "$root/packages-base.txt" "$root/packages.txt"); do
        case $p in libreoffice-*) if command -v libreoffice >/dev/null; then continue; fi;; esac      # the other edition is fine too
        if pacman -Si "$p" >/dev/null 2>&1; then want="$want $p"; else echo "Skipped $p: your repositories don't have it."; fi
    done
    sudo pacman -S --needed $want || exit 1
else
    echo "This is not Arch or CachyOS, so packages can't be installed for you. The names in packages-base.txt and packages.txt are Arch's."
    missing=
    for c in fish openbox tint2 rofi dunst alacritty thunar firefox feh scrot i3lock xss-lock xclip nmcli wpctl pactl brightnessctl playerctl notify-send python3; do
        command -v $c >/dev/null || missing="$missing $c"
    done
    if [ -n "$missing" ]; then echo "Not found here:$missing"; fi
    if ! command -v fish >/dev/null; then echo "Install at least fish, then run this again."; exit 1; fi
fi

fish "$root/apply.fish" || exit 1
fish "$root/default-apps.fish"
echo
echo "Ready. Log out, and pick Openbox on the login screen."
echo "Put wallpapers in ~/Pictures/Wallpapers. Optional: login.fish for a matching login screen, fan.fish for the fan of HP Victus laptops."
