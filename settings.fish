# The standard settings. Updates replace this file.
# To change something, copy its line into my-settings.fish and edit it there: that file is yours and wins over this one.
# After a change press Super+Shift+R.

# ---- colors (forest)
set bg          161c18   # deepest green: bar, terminal, menus
set panel       1f2722   # slightly lighter: title bars, popups
set border      2f3a33   # quiet outlines
set hover       31402f   # item under the mouse
set text        dcd9c8   # cream
set dim         a5b09f   # less important text
set quiet       74836f   # buttons on windows you're not using
set accent      bccfa3   # creamy sage: active things
set on_accent   1a2319   # text on top of the accent
set title       1f2722   # title bar of the active window
set outline     3d4a41   # thin line around the active window (never on top of a maximized one)
set outline_off 2f3a33   # the same around the other windows
set ring        8fa67e   # popup outlines and the snap preview
set warn        e0988a   # low battery, errors

set folder      8fa67e   # folder icons
set folder_back 66785a   # their back flap

# ---- fonts
set font        "Atkinson Hyperlegible"
set font_mono   "JetBrainsMono Nerd Font"
set icons       "Papirus-Dark"
set size_ui     12       # menus, bar, title bars, apps
set size_big    14       # launcher
set size_term   12       # terminal

# ---- windows
set size_title  14       # title bar text; the buttons grow with it
set buttons     right    # window buttons: right or left
set btn_min     d9c08a   # minimize: soft amber
set btn_max     a3bf8c   # maximize: sage
set btn_close   e0988a   # close: soft coral
set btn_icon    1a2319   # the symbols on them
set gap         0        # empty space along the screen edges, in pixels
set border_w    2        # window outline thickness
set grip        0        # extra edge you can grab to resize a window
set edge_lock   no       # yes = windows can never go past the screen edges
set workspaces  9

# ---- popups
set popup_top   56       # distance from the top of the screen, so they don't cover the buttons of a maximized window

# ---- bar
set bar_height  52
set bar_names   0        # 1 = show window names beside the icons
set bar_icon    32       # size of the window icons
set bar_task_w  52       # width of one window button (use about 220 with names)
set clock       "%H:%M"
set clock_tip   "%A, %d %B %Y"

# ---- apps
set terminal    alacritty
set files       thunar
set browser     firefox

# ---- keyboard: holding a key down
set repeat_delay 250     # milliseconds until it starts repeating
set repeat_speed 40      # repeats per second

# ---- touchpad (yes / no)
set tap_to_click    yes
set natural_scroll  yes

# ---- wallpaper folder
set wallpapers  $HOME/Pictures/Wallpapers

# ---- locking
set lock_after  10       # minutes without touching anything before the laptop locks (0 = never; it waits while a video plays)

# ---- your own changes, kept across updates
set -l mine (path dirname (path resolve (status filename)))/my-settings.fish
test -f $mine; and source $mine
