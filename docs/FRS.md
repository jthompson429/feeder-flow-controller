# Functional Requirements Specification

## Bridge Controller / Feeder Flow Controller v1.0

### Purpose

The controller is an independent embedded appliance responsible solely for
preventing kibble bridging in an outdoor gravity feeder. It operates
independently of TPB9000 and prioritizes simplicity, reliability, and
maintainability.

### Design philosophy

- Perform one task only and operate autonomously.
- Recover automatically from software failures.
- Never guess when an unexpected condition occurs.
- Enter a fault state when unsafe or unknown conditions exist.
- Produce human-readable logs and require minimal maintenance.
- Favor simplicity over cleverness.

### Hardware

- Raspberry Pi Zero 2 W
- IBT-2 motor driver using the BTS7960 H-bridge
- 12 VDC linear actuator with built-in limit switches
- Separate Pi and 12 V motor supplies with a shared control ground
- 5 A inline fuse on the positive 12 V motor feed
- Green healthy/running LED
- Red fault LED
- Amber/orange warning LED pulsing during lift, hold, and lower

### Operating cycle

The dormant actuator position shall be fully extended so the feeder remains
level. The controller shall boot, initialize, enter idle, wait the configured
interval, pulse the warning LED, retract the actuator to lift the feeder back,
hold, extend the actuator to return the feeder level, log success, and return to
idle. Outputs shall be de-energized after each movement.

### Startup behavior

The application shall load configuration, initialize logging and GPIO, initialize
the motor driver and LEDs, start the scheduler and heartbeat, and enter idle.

Representative startup logs are:

```text
Bridge Controller v1.0.0
Configuration Loaded
GPIO Initialized
Motor Driver Initialized
LED Initialized
Scheduler Started
Heartbeat Started
Ready
```

Startup shall not trigger an immediate lift cycle.
Because version 1 has no position sensing, startup shall not assume or restore
position. After interrupted motion, an operator shall restore the fully extended
dormant position before unattended operation resumes.

### Configuration

Production configuration shall live at
`/opt/feeder-flow-controller/config.yaml`. Timing values shall not be hard-coded.
The commissioned actuator movement commands shall default to 12 seconds in each
direction, with endpoint protection provided by the built-in limit switches.

### Logging and heartbeat

Logs shall be human-readable and include startup, cycle events, faults, heartbeat
entries, and successful completion. A `Heartbeat` entry shall be written at the
configured interval.

### Fault handling

If configuration, GPIO, motor driver, logging, initialization, or runtime operation
fails, the controller shall attempt to stop the actuator, turn off the green LED,
turn on the red LED, log the fault, and exit non-zero. systemd may then restart
the service. The actuator shall never be intentionally left energized following
an error.

### Recovery after power loss

The controller shall boot normally and wait for the next scheduled cycle. It
shall not immediately perform a lift cycle.

### Manual commands and service management

The application shall support a manual cycle command. It shall run under systemd
with automatic boot startup, failure restart, journal integration, and graceful
shutdown.

### Out of scope for version 1

OLED displays, position sensing, external limit switches, network APIs, TPB9000
communication, MQTT, cameras, and mobile applications.

### Future enhancements

Possible later work includes an OLED display, enclosure environmental sensing,
motor cycle counts, a network status/configuration interface, fault
notifications, TPB9000 integration, and maintenance statistics.

### Hardware abstraction

The controller shall depend only on the abstract hardware operations
`initialize`, `extend`, `retract`, `stop`, `shutdown`, and `cleanup`. Mock and
BTS7960 implementations shall be selected by a factory. No GPIO access shall
occur outside the hardware package.

Production initialization shall drive RPWM, LPWM, R_EN, L_EN, and all status LED
outputs LOW, verify the LOW state, and wait approximately 100 ms before normal
startup. Stop, shutdown, and cleanup shall drive RPWM, LPWM, R_EN, and L_EN LOW.
RPWM and LPWM shall never be HIGH simultaneously.

### Code quality

Code shall favor readability, focused modules and functions, configured timing,
concise docstrings, and concepts accessible to someone with basic Python
knowledge.
