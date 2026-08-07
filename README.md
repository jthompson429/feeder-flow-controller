# Feeder Flow Controller

The Feeder Flow Controller (FFC) is a small embedded appliance that periodically
tilts an outdoor gravity feeder so kibble does not bridge above the outlet. It is
intended to run unattended on a Raspberry Pi Zero 2 W and to be understandable
over SSH without special tooling.

FFC has one job. It is deliberately independent of the TPB9000 vision system and
has no web service, cloud dependency, database, MQTT connection, camera, or
position tracking.

## Hardware

- Raspberry Pi Zero 2 W running 64-bit Raspberry Pi OS (Debian Trixie)
- IBT-2 motor driver using the BTS7960 H-bridge
- 12 VDC, 6-inch linear actuator with built-in limit switches
- Green healthy LED, red fault LED, and amber/orange cycle warning LED

GPIO assignments and power connections reflect the commissioned installation.
Version 1 retains a safe mock implementation for development; assigned pin
numbers do not enable physical outputs while mock mode is selected.

## Runtime behavior

At boot, the service loads configuration, initializes its components, starts
cycle and heartbeat timing, and enters `IDLE`. It does not move the actuator just
because the Pi restarted. The first automatic cycle is scheduled after the
startup quiet period plus one complete configured interval.

The dormant position is fully extended, which keeps the feeder level. A cycle
retracts the actuator to lift the back of the feeder, disables the H-bridge and
holds, then extends the actuator to return the feeder to its level dormant
position. The warning LED pulses for the whole cycle. Both PWM inputs and both
bridge-enable inputs are driven LOW during idle, errors, and shutdown.

Startup does not move or home the actuator. After a power interruption during
motion, an operator must confirm or restore the fully extended position before
returning the appliance to unattended service.

## Development and mock mode

Python 3.11 or newer is recommended:

```sh
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m feeder_flow_controller --version
pytest
```

The repository configuration uses `hardware.mode: mock`, so it is safe to run on
macOS or another non-Pi computer. Intended motor-driver and LED changes are
logged.
The default movement timings are real-world values; shorten them in a separate
development config before exercising a full cycle:

```sh
python -m feeder_flow_controller --config /path/to/dev-config.yaml --cycle-now
```

`--once` waits for the configured startup delay, performs one cycle, and exits.
With no command option, FFC runs continuously.

## Configuration

Configuration lookup order is:

1. `--config PATH`
2. `FFC_CONFIG_PATH`
3. `/opt/feeder-flow-controller/config.yaml`
4. `config/config.yaml`

See [config/config.yaml](config/config.yaml) for every version 1 setting. Real
mode validates all seven unique BCM GPIO assignments and uses the commissioned
BTS7960 implementation. The repository sample remains in mock mode so a fresh
checkout cannot energize hardware without an explicit production decision.

Console logs always go to stderr for journald. File logging is optional. If the
configured file cannot be opened due to permissions, FFC warns and retains
console logging so mock development remains usable.

## Raspberry Pi service

The supplied systemd unit runs as `pi`, starts at boot, restarts after failures
with a five-second delay, sends output to journald, and requests graceful
shutdown with `SIGTERM`. The intended application directory is
`/opt/feeder-flow-controller`.

Deployment details are in [docs/Deployment.md](docs/Deployment.md). The install
script provides a simple starting point:

```sh
sudo ./scripts/install.sh
```

Review and copy the production configuration before starting the service.
The hardware design and commissioning boundary are described in
[docs/Hardware.md](docs/Hardware.md).

## Troubleshooting

Start with:

```sh
systemctl status feeder-flow-controller
journalctl -u feeder-flow-controller -f
```

Heartbeat messages confirm that an idle controller remains alive. Startup and
cycle events are intentionally plain text. See
[docs/Troubleshooting.md](docs/Troubleshooting.md) for network, permission,
configuration, and service checks.
