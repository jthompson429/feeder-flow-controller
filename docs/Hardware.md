# Hardware

## Production motor driver

FFC uses an IBT-2 module based on the BTS7960 H-bridge to drive a two-wire 12 V
linear actuator. The actuator has built-in end-of-travel limit switches. Version
1 does not sense actuator position or detect the end of travel in software; its
configured movement durations intentionally allow the actuator's internal limit
switches to stop motor current at each endpoint.

The Pi and actuator use separate power supplies with a shared control ground.
The BTS7960 VCC logic input is powered by Raspberry Pi physical pin 2 (5 V). Its
motor input is protected by a 5 A inline fuse in the 12 V positive lead. Motor
power wiring, conductor sizing, enclosure protection, and emergency isolation
remain part of the electrical installation and are not controlled by software.
See [GPIO.md](GPIO.md) for the complete control-side assignment.

## Hardware package

All hardware behavior is isolated under `src/feeder_flow_controller/hardware/`:

- `base.py` defines the abstract six-operation `Hardware` contract.
- `factory.py` selects mock or production hardware from configuration.
- `mock.py` logs and records operations without importing Pi libraries.
- `bts7960.py` implements the production H-bridge and status indicators.
- `gpio.py` is the only GPIO Zero integration point.

The application knows only `initialize`, `extend`, `retract`, `stop`, `shutdown`,
and `cleanup`. A future relay, CAN, or GPIO-expander implementation can satisfy
the same contract without changing scheduling or cycle state logic.

## Safe startup

The production implementation configures RPWM, LPWM, R_EN, L_EN, and all three
LED pins as active-high outputs with an initial LOW value. It explicitly drives
all seven outputs LOW, verifies that none reports active, and waits 100 ms before
turning on the healthy status indicator and returning from initialization.

If pin creation or LOW-state verification fails, initialization releases all
created outputs and raises an error. The controller exits non-zero so systemd can
apply its conservative restart policy.

## Motion

Extend state:

| RPWM | LPWM | R_EN | L_EN |
|---:|---:|---:|---:|
| HIGH | LOW | HIGH | HIGH |

Retract state:

| RPWM | LPWM | R_EN | L_EN |
|---:|---:|---:|---:|
| LOW | HIGH | HIGH | HIGH |

Idle/stop state:

| RPWM | LPWM | R_EN | L_EN |
|---:|---:|---:|---:|
| LOW | LOW | LOW | LOW |

Before changing direction, the implementation calls `stop()`, waits
`motion.direction_change_pause_seconds` (1.0 second by default), and then enables
the opposite direction.

For the installed feeder mechanics, actuator direction and feeder motion are
opposite in name: retract lifts the back of the feeder, while extend lowers it
back to level. The controller therefore performs `retract → hold → extend` and
finishes every successful cycle in the fully extended dormant position.

Any internal request or observed state with RPWM and LPWM both HIGH causes an
immediate stop, a CRITICAL log entry, and a `HardwareSafetyError`.

## Shutdown and cleanup

Fault shutdown and cleanup call `stop()` before changing indicators or releasing
GPIO resources. Cleanup then drives every remaining output LOW and closes every
GPIO Zero output. SIGTERM, KeyboardInterrupt, runtime exceptions, systemd stop,
and normal application exit all pass through the controller's defensive cleanup
boundary.

## Mock and production modes

`hardware.mode: mock` is safe on non-Pi computers and remains the recommended
mode until commissioning. It uses no GPIO library and mirrors the production
motion safety rules in memory.

`hardware.mode: real` selects `BTS7960Hardware`. It requires seven present,
unique BCM GPIO assignments and a working GPIO Zero pin factory on the Pi. The
production venv exposes Raspberry Pi OS system packages, and the systemd unit
explicitly selects the OS-provided `lgpio` backend.

## Commissioned timing and validation

The installed actuator reached each built-in limit in approximately 9 seconds
under its operating load. Production commands use 12 seconds in each direction,
providing a three-second operating margin while relying on the actuator's
built-in limit switches at the endpoints. The configured hold remains 35
seconds, during which the bridge is disabled.

Supervised commissioning completed on 2026-08-07 and verified:

- all drive outputs initialize LOW;
- RPWM extends and LPWM retracts;
- retract lifts the feeder and extend returns it to the level dormant position;
- R_EN, L_EN, and the active PWM input measure approximately 3.3 V;
- full extend and retract both take approximately 9 seconds;
- the 12-second/35-second/12-second production cycle completes normally;
- SIGTERM during motion disables the bridge and completes cleanup in under one
  second; and
- the Pi remains stable without reported undervoltage during actuator motion.
