#!/bin/bash
# Only the explicitly marked disposable CSH-144 VM may run this script.
# Runtime stops only; delete the task VM after collecting its evidence.
set -euo pipefail
if [[ $(id -u) != 0 ]] || [[ $(cat /etc/cshell-csh144-disposable 2>/dev/null) != CSH-144 ]]; then
    echo 'requires root in the explicitly marked disposable CSH-144 VM' >&2
    exit 1
fi
systemctl list-timers --all --no-pager
mapfile -t timers < <(systemctl list-units --type=timer --all --plain --no-legend | awk '{print $1}')
if ((${#timers[@]})); then
    systemctl stop "${timers[@]}"
fi
systemctl stop cron.service fwupd-refresh.service fwupd.service \
    unattended-upgrades.service ModemManager.service udisks2.service
systemctl list-timers --all --no-pager
systemctl list-units --type=service --state=running --no-pager
