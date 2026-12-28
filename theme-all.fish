#!/usr/bin/env fish
# Gives every app that can follow a theme the look of settings.fish: colors, font, icons and square corners.
# Run it once. Apps you install later follow by themselves; run it again only if a new one looks wrong.
set root (path dirname (path resolve (status filename)))
set need
type -q qt6ct; or set -a need qt6ct
path is /usr/lib/libQt5Gui.so.5; and not type -q qt5ct; and set -a need qt5ct
if test (count $need) -gt 0
    echo "Qt apps need a small helper to follow your colors: $need"
    begin; if type -q pacman; sudo pacman -S --needed $need; else; sudo apt-get install -y $need; end; end; or begin; echo "Not installed, so Qt apps stay dark grey. The rest continues."; end
end
# Flatpak apps are shut off from your settings, so let them read the theme (read only)
if type -q flatpak
    flatpak override --user --filesystem=xdg-config/gtk-3.0:ro --filesystem=xdg-config/gtk-4.0:ro --filesystem=xdg-data/icons:ro
    and echo "Flatpak apps can read the theme now."
end
$root/apply.fish; or exit
echo
echo "Close and reopen apps to see it. If something was installed just now, log out and back in once."
