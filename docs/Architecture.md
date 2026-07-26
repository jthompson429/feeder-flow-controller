# Architecture

## Appliance boundary

FFC is independent from TPB9000 because feeder agitation is a periodic mechanical
maintenance function, not a vision decision. Keeping it separate reduces failure
paths, permits either appliance to reboot independently, and lets FFC keep
working without a network.

## Components

`app.py` owns startup, cycle execution, shutdown, and fault containment.
`config.py` converts YAML into immutable typed configuration. `scheduler.py`
contains monotonic deadline calculations. `relay.py` and `leds.py` express device
behavior against the narrow digital-output interface in `hardware.py`.

The state sequence is:

```text
BOOTING -> IDLE -> LIFTING -> HOLDING -> LOWERING -> SUCCESS -> IDLE
                \------------------------------------------/
Any runtime state -> FAULT
Any normal state  -> SHUTDOWN
```

State changes are explicit and logged. There is no inferred actuator position:
version 1 only knows which command it is issuing.

## Startup flow

Configuration is loaded first so logging and hardware choices are known. Logging
is then configured, GPIO is initialized, relay outputs are forced off, LEDs are
initialized, and independent cycle and heartbeat deadlines are started. The
healthy LED is enabled only after successful initialization.

Automatic cycle timing uses a monotonic clock. The first deadline is the startup
delay plus a full cycle interval, preventing a reboot from causing immediate
motion.

## Fault handling

Exceptions cross one lifecycle boundary in `run_controller`. That boundary logs
the traceback, tries to turn both relay directions off, requests fault LED state,
returns a non-zero status, and runs defensive cleanup. Each cleanup step is
independent so one failed device action does not prevent the others.

## Mock and real modes

Mock mode is the default. It records output state and logs every intended action
without importing Raspberry Pi libraries. Tests use this same boundary.

Real mode validates that every GPIO pin is assigned, then deliberately reports
that GPIO driving is not implemented in version 1. A later implementation can
replace `RealHardware` without changing scheduler, relay, LED, or application
logic. That implementation will use GPIO Zero, with the Raspberry Pi OS
pin-factory backend (preferably `lgpio`) handling low-level GPIO access.

The documented pin map may be present while mock mode is active; numeric pin
assignments alone do not authorize GPIO output. Relay voltage compatibility,
trigger polarity, and safe boot behavior must be confirmed before real mode is
implemented or enabled.
