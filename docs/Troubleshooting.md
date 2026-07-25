# Troubleshooting

## Basic checks

```sh
hostname
ip addr
ssh pi@ffc.local
ssh pi@192.168.1.202
systemctl status feeder-flow-controller
journalctl -u feeder-flow-controller -f
```

Use `journalctl` first: startup has a named entry for each initialized component,
and uncaught failures include a traceback.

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

Real mode requires all five GPIO assignments. A configuration error lists missing
names. Do not invent pin numbers: keep mock mode enabled until wiring is
documented and real GPIO support is completed.

## Service fails to start

Check that `/opt/feeder-flow-controller/.venv/bin/python` exists, the package was
installed into that environment, the working directory is readable, and the YAML
is valid. Run the same command as the service user:

```sh
sudo -u pi /opt/feeder-flow-controller/.venv/bin/python -m feeder_flow_controller --version
```

## Running in mock mode accidentally

Logs containing `Mock output` confirm mock mode. This is expected in version 1
and produces no physical motion. Real mode intentionally refuses to initialize
until GPIO support is implemented; do not switch a deployed unit merely to hide
the mock messages.
