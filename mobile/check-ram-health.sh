#!/bin/sh
# SPDX-License-Identifier: GPL-2.0-only
# Passive measurements for the temporary Evert RAM boot. Never print identifiers.
set -eu
export LC_ALL=C
ram_layout() {
    awk '
        /^transport=/ { t++; ok = ($0 == "transport=userdata-ram-squashfs-read-only" ||
                                  $0 == "transport=usb-ram-squashfs-read-only") }
        /^overlay=/ { o++; ram = ($0 == "overlay=tmpfs") }
        END { exit !(t == 1 && o == 1 && ok && ram) }
    ' "$1"
}
if ! tr '\000' '\n' < /proc/device-tree/compatible | grep -Fxq motorola,evert ||
   ! ram_layout /run/evert-native-netroot/ready ||
   [ "$(findmnt -nro FSTYPE -M /)" != overlay ]; then
    echo 'Expected the temporary Evert RAM system.' >&2
    exit 2
fi

awk '/^MemAvailable:/ {print "available_kib=" $2+0}' /proc/meminfo
awk '/^oom_kill / {print "oom_kills=" $2+0}' /proc/vmstat
awk '/^cpu[0-9]+ / {n++} END {print "online_cpus=" n+0}' /proc/stat
count() {
    label=$1
    shift
    n=0
    for f do
        if [ -d "$f" ]; then n=$((n+1)); fi
    done
    printf '%s=%s\n' "$label" "$n"
}
count frequency_policies /sys/devices/system/cpu/cpufreq/policy*
count cooling_devices /sys/class/thermal/cooling_device*
count idle_states_cpu0 /sys/devices/system/cpu/cpu0/cpuidle/state*
awk '/^-?[0-9]+$/ {if (!n++ || $1>peak) peak=$1}
    END {print "sensor_count=" n+0; if(n) print "peak_millidegrees_c=" peak; else print "peak_millidegrees_c=unknown"}' \
    /sys/class/thermal/thermal_zone*/temp 2>/dev/null || :
number() {
    if value=$(awk 'NR==1 && /^-?[0-9]+$/ {print $1+0}' "$2" 2>/dev/null) && [ -n "$value" ]; then
        printf '%s=%s\n' "$1" "$value"
    else
        printf '%s=unknown\n' "$1"
    fi
}
battery=/sys/class/power_supply/evert-battery
number battery_percent "$battery/capacity"
number battery_decidegrees_c "$battery/temp"
number battery_microvolts "$battery/voltage_now"
number battery_microamps "$battery/current_now"
input=/sys/class/power_supply/evert-usb
number usb_present "$input/present"
number usb_online "$input/online"
status=$(cat "$battery/status" 2>/dev/null || :)
case "$status" in
    Charging) status=charging ;;
    'Not charging') status=not_charging ;;
    Discharging) status=discharging ;;
    Full) status=full ;;
    *) status=unknown ;;
esac
printf 'battery_status=%s\n' "$status"
# The optional Evert kernel snapshot contains estimates. Only expose validated
# numbers from this ABI. Never infer charging from USB or from an estimated step.
estimate() {
    awk '
        BEGIN {
            count=split("v passive online decic soc uv ua stage faults limited command enabled hard soft wd fcc_raw fv_raw icl_raw step busy estimate_khz", keys, " ")
        }
        NR != 1 || NF != count {bad=1; next}
        {
            for (i=1; i<=NF; ++i) {
                if (split($i, p, "=")!=2 || p[2] !~ /^-?[0-9]+$/ || p[1]!=keys[i]) bad=1
                x[p[1]]=p[2]
            }
        }
        END {
            if (bad || x["v"]!="1" || x["passive"]!="1" ||
                x["command"] !~ /^[01]$/ || x["enabled"] !~ /^[01]$/ ||
                x["stage"] !~ /^[0-7]$/ || x["busy"] !~ /^(-1|[0-9][0-9]?|100)$/ ||
                x["estimate_khz"] !~ /^(-1|787200|1113600|1344000|1516800|1670400|1881600|2016000|2150400|2208000)$/ ||
                (x["busy"]=="-1") != (x["estimate_khz"]=="-1")) exit 1
            print "charge_command=" x["command"]
            print "charge_enabled=" x["enabled"]
            print "charge_stage=" x["stage"]
            print "estimated_cpu_target_khz=" (x["estimate_khz"]=="-1" ? "unknown" : x["estimate_khz"])
        }
    ' "$1"
}
if [ -r "$battery/evert_observation" ] && observation=$(estimate "$battery/evert_observation" 2>/dev/null); then
    printf '%s\n' "$observation"
else
    printf '%s\n' charge_command=unknown charge_enabled=unknown charge_stage=unknown estimated_cpu_target_khz=unknown
fi
number backlight_raw /sys/class/backlight/backlight/actual_brightness
number wifi_carrier /sys/class/net/wlan0/carrier
number wifi_carrier_losses /sys/class/net/wlan0/carrier_down_count
for unit in phosh.service systemd-timesyncd.service evert-lan.socket evert-lan.service evert-thermal.service; do
    state=$(systemctl is-active "$unit" 2>/dev/null || :)
    case "$state" in
        active|inactive|activating|deactivating|failed) ;;
        *) state=unknown ;;
    esac
    printf '%s=%s\n' "$unit" "$state"
done
sync=$(timedatectl show -p NTPSynchronized --value 2>/dev/null || :)
case "$sync" in yes|no) ;; *) sync=unknown ;; esac
printf 'ntp_sync=%s\n' "$sync"
n=0
for disk in /sys/block/mmcblk[0-9]; do
    [ -d "$disk" ] || continue
    if [ "$(cat "$disk/ro")" != 1 ] ||
       ! awk 'NF<15 || $5!=0 || $7!=0 || $12!=0 || $14!=0 {bad=1} END {exit (NR!=1 || bad)}' "$disk/stat"; then
        echo 'storage_guard=failed'
        exit 1
    fi
    n=$((n+1))
done
printf 'protected_disks=%s\n' "$n"
[ "$n" -eq 2 ] || exit 1
echo 'storage_guard=passed'
