#!/bin/sh
set -eu

if [ "$(id -u)" -ne 0 ]; then
    echo "Run this uninstaller with sudo." >&2
    exit 1
fi

systemctl disable --now feeder-flow-controller.service 2>/dev/null || true
rm -f /etc/systemd/system/feeder-flow-controller.service
systemctl daemon-reload
echo "Service removed. /opt/feeder-flow-controller and its logs were retained."
