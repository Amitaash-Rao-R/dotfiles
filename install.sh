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
elif command -v apt-get >/dev/null; then
    if ! command -v sudo >/dev/null || ! id -nG | grep -qwE 'sudo|admin|wheel'; then
        echo "Your user may not install programs yet. Run this once, type the root password, then log out, log in and start again:"
        echo "  su -c '/usr/bin/apt-get install -y sudo git && /usr/sbin/usermod -aG sudo $(id -un)' -"
        exit 1
    fi
    sudo apt-get update || exit 1
    want="fish git curl xz-utils ca-certificates"
    # a line with several names means: the first one this version of Debian has
    for line in $(cat "$root/packages-debian.txt"); do
        found=
        for p in $(echo "$line" | tr '|' ' '); do
            if apt-cache policy "$p" 2>/dev/null | grep -q 'Candidate: [^(]'; then found=$p; break; fi
        done
        if [ -n "$found" ]; then want="$want $found"; else echo "Skipped $line: your version of the system doesn't have it."; fi
    done
    sudo DEBIAN_FRONTEND=noninteractive apt-get install -y $want || exit 1
    # Debian has no package for the font with the icons of the bar, so get it from the people who make it
    for font in NerdFontsSymbolsOnly:SymbolsNerdFont JetBrainsMono:JetBrainsMonoNerdFont; do
        to=$HOME/.local/share/fonts/${font%%:*}
        if [ -n "$(ls "$to" 2>/dev/null)" ]; then continue; fi
        echo "Getting the font ${font%%:*} ..."
        tmp=$(mktemp -d)
        if curl -fsSL -o "$tmp/font.tar.xz" "https://github.com/ryanoasis/nerd-fonts/releases/latest/download/${font%%:*}.tar.xz" && tar -xJf "$tmp/font.tar.xz" -C "$tmp"; then
            mkdir -p "$to"; cp "$tmp/${font##*:}-"*.ttf "$to/"
        else
            echo "That did not work. Check the internet connection and run this again, or the bar has no icons."
        fi
        rm -r "$tmp"
    done
    fc-cache >/dev/null 2>&1
else
    echo "Packages can only be installed for you on Arch, CachyOS and Debian. The names in packages-base.txt and packages.txt are Arch's."
    missing=
    for c in fish openbox tint2 rofi dunst alacritty thunar firefox feh scrot i3lock xss-lock xclip nmcli wpctl pactl brightnessctl playerctl notify-send python3; do
        command -v $c >/dev/null || missing="$missing $c"
    done
    if [ -n "$missing" ]; then echo "Not found here:$missing"; fi
    if ! command -v fish >/dev/null; then echo "Install at least fish, then run this again."; exit 1; fi
fi

# without a desktop there is no place yet where apps keep their settings, so open one for a moment
run=
if [ -z "$DBUS_SESSION_BUS_ADDRESS" ] && command -v dbus-run-session >/dev/null; then run=dbus-run-session; fi
$run fish "$root/apply.fish" || exit 1
fish "$root/default-apps.fish"
echo
echo "Ready. If you came from a desktop, log out and pick Openbox on the login screen. If this computer had no desktop yet, restart it."
if [ -f /etc/network/interfaces ] && grep -hE '^[[:space:]]*iface' /etc/network/interfaces /etc/network/interfaces.d/* 2>/dev/null | grep -qvw lo; then
    echo
    echo "One thing about the network: the installer of Debian set yours up in /etc/network/interfaces. It keeps working, but the Wi-Fi menu can't manage it."
    echo "To hand it over, put a # in front of every line there that is not about lo, restart, and pick your Wi-Fi with Super+W (cable connects by itself)."
fi
echo "Put wallpapers in ~/Pictures/Wallpapers. Optional: login.fish for a matching login screen, fan.fish for the fan of HP Victus and MSI laptops."
