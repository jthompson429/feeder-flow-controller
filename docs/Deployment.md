# Deployment

## Development checkout

```sh
git clone https://github.com/jthompson429/feeder-flow-controller.git
cd feeder-flow-controller
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python -m feeder_flow_controller --version
python -m feeder_flow_controller --cycle-now
pytest
```

The sample cycle uses production-like movement durations. Use a separate,
short-timing config when checking it without an actuator.

## Raspberry Pi target

The intended host is `ffc` (`ffc.local`, static address `192.168.1.202`), running
as Linux user `pi` with public-key SSH. Install the application at:

```text
/opt/feeder-flow-controller
```

Create a virtual environment there, install `requirements.txt`, and place the
reviewed production configuration at:

```text
/opt/feeder-flow-controller/config.yaml
```

Ensure user `pi` can read the application/configuration and write the configured
log directory. Version 1 must remain in mock mode until real GPIO support is
implemented and tested.

## systemd

```sh
sudo cp service/feeder-flow-controller.service /etc/systemd/system/
sudo systemctl daemon-reload
sudo systemctl enable feeder-flow-controller
sudo systemctl start feeder-flow-controller
sudo systemctl status feeder-flow-controller
```

Follow logs with:

```sh
journalctl -u feeder-flow-controller -f
```

After configuration or code changes, restart the unit explicitly. A normal
`SIGTERM` shutdown de-energizes outputs and does not trigger systemd's
failure-restart policy.
