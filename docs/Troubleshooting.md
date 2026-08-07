# Troubleshooting

## Basic checks

```sh
hostname
ip addr
ssh pi@ffc.local
ssh pi@192.168.20.202
systemctl status feeder-flow-controller
journalctl -u feeder-flow-controller -f
```

Use `journalctl` first: startup has a named entry for each initialized component,
and uncaught failures include a traceback.

## Feeder is not level while idle

The normal dormant position is actuator fully extended. Version 1 does not sense
or home actuator position at startup. If power or a manual stop interrupted a
cycle, keep the automatic service stopped and manually run a supervised extend
command before returning the appliance to unattended operation.

## Config file missing

Confirm `/opt/feeder-flow-controller/config.yaml` exists and is readable by
`pi`. The service explicitly sets `FFC_CONFIG_PATH` to that file, so it will not
silently use the repository fallback.

## Permission denied writing the log

Confirm the parent directory exists and is owned or writable by `pi`:

```sh
ls -ld /var/log/feeder-flow-controller
ls -l /var/log/feeder-flow-controller/controller.log
```

Console output remains available in journald if file logging cannot be opened.

## GPIO pins not configured

Real mode requires seven unique GPIO assignments. A configuration error lists
missing names or reports duplicates. Confirm BCM numbering against `docs/GPIO.md`.

## Service fails to start

Check that `/opt/feeder-flow-controller/.venv/bin/python` exists, the package was
installed into that environment, the working directory is readable, and the YAML
is valid. Run the same command as the service user:

```sh
sudo -u pi /opt/feeder-flow-controller/.venv/bin/python -m feeder_flow_controller --version
```

## Running in mock mode accidentally

Logs containing `Mock output` confirm mock mode and produce no physical motion.
Real mode selects the BTS7960 and may energize the actuator. Do not change modes
merely to hide mock messages; use real mode only during supervised commissioning.

## GPIO Zero cannot create pins

Confirm GPIO Zero and an appropriate Raspberry Pi OS pin factory are installed,
the service user belongs to the required GPIO group, and no other process owns
the configured pins. The hardware factory imports GPIO Zero only in real mode,
so mock mode remains available for diagnosis.

```sh
dpkg-query -W python3-gpiozero python3-lgpio
/opt/feeder-flow-controller/.venv/bin/python -c "import gpiozero, lgpio"
systemctl show feeder-flow-controller -p Environment
```
