# Architecture

## Appliance boundary

FFC is independent from TPB9000 because feeder agitation is a periodic mechanical
maintenance function, not a vision decision. Keeping it separate reduces failure
paths, permits either appliance to reboot independently, and lets FFC keep
working without a network.

## Components

`app.py` owns startup, cycle execution, shutdown, and fault containment.
`config.py` converts YAML into immutable typed configuration. `scheduler.py`
contains monotonic deadline calculations. The `hardware/` package expresses all
motor-driver, GPIO, and indicator behavior behind the six-operation abstract
`Hardware` interface.

The state sequence is:

```text
BOOTING -> IDLE -> LIFTING -> HOLDING -> LOWERING -> SUCCESS -> IDLE
                \------------------------------------------/
Any runtime state -> FAULT
Any normal state  -> SHUTDOWN
```

State changes are explicit and logged. There is no inferred actuator position:
version 1 only knows which command it is issuing.

`LIFTING` commands hardware retract because retraction lifts the installed
feeder linkage. `LOWERING` commands hardware extend, returning the feeder to its
fully extended, level dormant position. The hardware layer retains electrical
direction names; the controller owns the mechanical mapping.

## Startup flow

Configuration is loaded first so logging and hardware choices are known. Logging
is then configured, hardware initializes all GPIO outputs LOW, and independent
cycle and heartbeat deadlines are started. The healthy LED is enabled only after
the production implementation verifies the initial LOW state.

Automatic cycle timing uses a monotonic clock. The first deadline is the startup
delay plus a full cycle interval, preventing a reboot from causing immediate
motion.

## Fault handling

Exceptions cross one lifecycle boundary in `run_controller`. That boundary logs
the traceback, requests hardware fault shutdown, returns a non-zero status, and
runs defensive cleanup. Both shutdown and cleanup stop and disable the H-bridge
before releasing GPIO resources.

## Mock and real modes

Mock mode is the default. It records output state and logs every intended action
without importing Raspberry Pi libraries. Tests use this same boundary.

Real mode validates seven present, unique GPIO assignments and constructs
`BTS7960Hardware`. GPIO Zero, with the Raspberry Pi OS pin-factory backend
(preferably `lgpio`), handles low-level access. The rest of the application has
no conditional motor-driver logic.

The documented pin map may be present while mock mode is active; numeric pin
assignments alone do not enable GPIO output. Real mode is enabled only during
supervised hardware commissioning.
