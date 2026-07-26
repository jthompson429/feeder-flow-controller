#!/bin/sh
set -eu

INSTALL_DIR=/opt/feeder-flow-controller
SERVICE_FILE=/etc/systemd/system/feeder-flow-controller.service

if [ "$(id -u)" -ne 0 ]; then
    echo "Run this installer with sudo." >&2
    exit 1
fi

mkdir -p "$INSTALL_DIR" /var/log/feeder-flow-controller
cp -R README.md pyproject.toml requirements.txt config docs service scripts src "$INSTALL_DIR/"
python3 -m venv "$INSTALL_DIR/.venv"
(
    cd "$INSTALL_DIR"
    .venv/bin/pip install -r requirements.txt
)
cp "$INSTALL_DIR/service/feeder-flow-controller.service" "$SERVICE_FILE"
chown -R pi:pi "$INSTALL_DIR" /var/log/feeder-flow-controller
systemctl daemon-reload
systemctl enable feeder-flow-controller.service
echo "Installed. Review $INSTALL_DIR/config/config.yaml, copy it to $INSTALL_DIR/config.yaml,"
echo "then start with: sudo systemctl start feeder-flow-controller"
