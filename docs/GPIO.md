# GPIO assignments

FFC uses BCM GPIO numbering in configuration. The corresponding physical
40-pin-header positions are recorded here to make installation and
troubleshooting unambiguous.

| Function | BCM GPIO | Physical Pin | Notes |
|---|---:|---:|---|
| Relay Forward / Lift | GPIO23 | Pin 16 | Drives actuator lift/extend direction through relay input |
| Relay Reverse / Lower | GPIO24 | Pin 18 | Drives actuator lower/retract direction through relay input |
| Green Healthy LED | GPIO17 | Pin 11 | Indicates controller is running/healthy |
| Red Fault LED | GPIO27 | Pin 13 | Indicates controller fault |
| Warning LED | GPIO22 | Pin 15 | Pulses during lift, hold, and lower |
| Signal Ground | GND | Pin 6 | Shared ground between Pi GPIO and relay control side |

## GPIO library

The planned real-hardware implementation will use GPIO Zero. The Raspberry Pi OS
environment will provide the underlying pin factory; `lgpio` is preferred on
modern Raspberry Pi OS when available. Application modules will continue to use
the existing `Hardware` boundary rather than importing GPIO Zero directly.

## Electrical verification required

Real mode must remain disabled until the relay control input has been verified
to:

- accept 3.3 V GPIO logic directly;
- have a documented active-high or active-low trigger polarity;
- remain inactive while GPIO pins are inputs during boot;
- draw no more current than a Raspberry Pi GPIO can safely supply; and
- share only the intended signal-side ground with Pi pin 6.

Relay polarity must be represented explicitly in configuration or the hardware
implementation. It must not be inferred from a bench observation or assumed from
the input labels.

Each discrete LED also requires an appropriate series resistor. LED polarity and
the desired safe boot state must be confirmed before real mode is enabled.
