#!/usr/bin/env fish
# Lets you switch the laptop's fan without a password (needed once). It belongs to the system, so this asks for your password.
#   fan.fish            allow it: only the HP or MSI fan switch, and only for administrators of this laptop (group wheel, or sudo on Debian)
#   fan.fish --remove   take the permission back
set root (path dirname (path resolve (status filename)))
set group (contains wheel (id -nG | string split ' '); and echo wheel; or echo sudo)
set rule /etc/udev/rules.d/90-dotfiles-fan.rules

function switch_file
    for h in /sys/class/hwmon/hwmon*
        test "$(cat $h/name 2>/dev/null)" = hp -a -e $h/pwm1_enable; and echo $h/pwm1_enable; and return
    end
    # MSI: there only with the msi-ec driver
    set -l msi /sys/devices/platform/msi-ec/cooler_boost
    test -e $msi; and echo $msi; and return
    return 1
end
set file (switch_file)

if test "$argv[1]" = --remove
    # leave the fan on automatic
    test -n "$file"; and echo (string match -q "*/cooler_boost" $file; and echo off; or echo 2) | sudo tee $file >/dev/null; and sudo chown root:root $file; and sudo chmod 644 $file
    sudo rm -f $rule; and sudo udevadm control --reload
    echo "The permission is gone, and the fan is on automatic."
    exit
end
if test -z "$file"; echo "This laptop does not offer a fan switch to Linux, so nothing was changed." "MSI laptops need this driver first: https://github.com/BeardOverflow/msi-ec"; exit 1; end
if not contains $group (id -nG | string split ' '); echo "Your user is not an administrator, so nothing was changed."; exit 1; end

sed "s/wheel/$group/g" $root/templates/fan.rules | sudo tee $rule >/dev/null; or exit 1
sudo udevadm control --reload
# right now, without a restart
sudo chgrp $group $file; and sudo chmod g+w $file
if test -w $file; echo "Done. The fan switch works now, and after every restart."; else; echo "It should work after a restart."; end
