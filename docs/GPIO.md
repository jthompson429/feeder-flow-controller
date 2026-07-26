# GPIO assignments

FFC uses BCM GPIO numbering in configuration. The corresponding physical
40-pin-header positions are recorded here to make installation and
troubleshooting unambiguous.

| Function | BCM GPIO | Physical Pin | Notes |
|---|---:|---:|---|
| BTS7960 RPWM | GPIO23 | Pin 16 | HIGH for actuator extend |
| BTS7960 LPWM | GPIO24 | Pin 18 | HIGH for actuator retract |
| BTS7960 R_EN | GPIO17 | Pin 11 | Right half-bridge enable |
| BTS7960 L_EN | GPIO27 | Pin 13 | Left half-bridge enable |
| Warning LED | GPIO22 | Pin 15 | Pulses during lift, hold, and lower |
| Green Status LED | GPIO5 | Pin 29 | Indicates controller is initialized and healthy |
| Red Fault LED | GPIO6 | Pin 31 | Indicates a controller fault |
| Signal Ground | GND | Pin 6 | Shared ground between Pi and BTS7960 control side |

## GPIO library

The production implementation uses GPIO Zero. The Raspberry Pi OS environment
provides the underlying pin factory; `lgpio` is preferred on modern Raspberry Pi
OS. Only `hardware/gpio.py` imports GPIO Zero. Application modules use the
abstract `Hardware` interface and never manipulate pins.

## Electrical verification required

All seven application-controlled outputs are active-high. During initialization,
GPIO Zero creates each output with an initial LOW value. The implementation then
drives every output LOW again, verifies that none is active, waits approximately
100 ms, and only then reports successful initialization.

The application never drives RPWM and LPWM HIGH together. Both enable inputs are
LOW while idle. A direction reversal first disables PWM and both bridge enables,
waits the configured direction-change pause, and then enables the opposite
direction.

Each discrete LED also requires an appropriate series resistor. LED polarity and
the safe boot state must be verified during commissioning.
