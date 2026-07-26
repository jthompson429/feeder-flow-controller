#!/bin/sh
set -eu

INSTALL_DIR=/opt/feeder-flow-controller
SERVICE_FILE=/etc/systemd/system/feeder-flow-controller.service
SOURCE_DIR=$(CDPATH= cd "$(dirname "$0")/.." && pwd)

if [ "$(id -u)" -ne 0 ]; then
    echo "Run this installer with sudo." >&2
    exit 1
fi

if [ "$SOURCE_DIR" = "$INSTALL_DIR" ]; then
    echo "Run the installer from a separate source checkout, not $INSTALL_DIR." >&2
    exit 1
fi

was_active=false
if systemctl is-active --quiet feeder-flow-controller.service; then
    systemctl stop feeder-flow-controller.service
    was_active=true
fi

mkdir -p "$INSTALL_DIR" /var/log/feeder-flow-controller

# Replace only repository-managed directories so deleted or renamed modules do
# not survive an upgrade. Preserve .venv, config.yaml, and config backups.
for managed_dir in config docs service scripts src; do
    rm -rf "$INSTALL_DIR/$managed_dir"
done
cp -R \
    "$SOURCE_DIR/README.md" \
    "$SOURCE_DIR/pyproject.toml" \
    "$SOURCE_DIR/requirements.txt" \
    "$SOURCE_DIR/config" \
    "$SOURCE_DIR/docs" \
    "$SOURCE_DIR/service" \
    "$SOURCE_DIR/scripts" \
    "$SOURCE_DIR/src" \
    "$INSTALL_DIR/"

# Raspberry Pi OS supplies the GPIO Zero pin-factory backends as system
# packages. Expose them inside the application venv without requiring native
# GPIO packages to build from PyPI.
python3 -m venv --system-site-packages "$INSTALL_DIR/.venv"
(
    cd "$INSTALL_DIR"
    .venv/bin/pip install -r requirements.txt
)
cp "$INSTALL_DIR/service/feeder-flow-controller.service" "$SERVICE_FILE"
chown -R pi:pi "$INSTALL_DIR" /var/log/feeder-flow-controller
systemctl daemon-reload
systemctl enable feeder-flow-controller.service
if [ "$was_active" = true ]; then
    systemctl start feeder-flow-controller.service
    echo "Upgrade installed and feeder-flow-controller.service restarted."
else
    echo "Installed. Review $INSTALL_DIR/config/config.yaml, copy it to $INSTALL_DIR/config.yaml,"
    echo "then start with: sudo systemctl start feeder-flow-controller"
fi
