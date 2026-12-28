# Openbox setup

A forest green Openbox desktop: bar, launcher, notifications, window snapping, lock screen, and matching colors in GTK and Qt apps.

## Install

On Arch, CachyOS or Debian 13, also without any desktop yet:

    git clone https://github.com/Amitaash-Rao-R/dotfiles.git ~/dotfiles
    ~/dotfiles/install.sh

It installs the packages, writes the config files (your old ones are kept) and sets the default apps. Then restart, or log out and pick Openbox.

On a fresh Debian, `git` is missing and your user may not use `sudo` yet. Run this first, with the root password, then log out and in:

    su -c "/usr/bin/apt-get install -y sudo git && /usr/sbin/usermod -aG sudo $USER" -

`remove.fish` takes everything away again and restores what was there before.

## Files

- `my-settings.fish`: your changes to colors, fonts, sizes, apps. Edit this; updates never touch it.
- `my-keys.fish`: your own shortcuts. Edit this; updates never touch it.
- `settings.fish`, `keys.fish`: the standard values, replaced by updates.
- `update.fish`: gets the newest version from GitHub and applies it. It never commits or pushes.
- `apply.fish`: builds the real config files. Run it after an edit, or press Super+Shift+R.
- `login.fish`: gives the login screen the same look (asks for your password). `login.fish --remove` undoes it.
- `fan.fish`: lets you switch the fan of HP and MSI laptops without a password (asks for it once). MSI needs the [msi-ec](https://github.com/BeardOverflow/msi-ec) driver first. `fan.fish --remove` undoes it.
- `remove.fish`: takes everything away and restores what was there before.
- `install.sh`: installs the packages below and runs `apply.fish`.
- `packages-base.txt`: the desktop itself. `packages.txt`: what this setup adds to it. `packages-debian.txt`: the same for Debian.
- `templates/`: the config files, with @names@ filled in from settings.fish.
- `bin/`: small helpers for window snapping, wallpaper, volume, brightness, screenshots, power menu.
- `autostart.fish`: what starts at login.

`default-apps.fish` sets which app opens music (Rhythmbox), videos (mpv), pictures (gThumb), PDF and e-books (Atril), text (Mousepad) and office files (LibreOffice). Run it once after installing them.

`theme-all.fish` gives every app that can follow a theme the look of `settings.fish`. Run it once; later apps follow by themselves.

Other screens (HDMI, DisplayPort) switch on when plugged in and act as the last workspace: Super+9 goes there, Super+Shift+9 sends a window, Super+1 to 8 come back, Super+P shows the panel.
