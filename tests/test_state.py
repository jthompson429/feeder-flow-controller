from feeder_flow_controller.state import ControllerState, StateTracker


def test_expected_states_exist() -> None:
    assert {state.name for state in ControllerState} == {
        "BOOTING", "IDLE", "LIFTING", "HOLDING", "LOWERING", "SUCCESS", "FAULT", "SHUTDOWN"
    }


def test_state_transition() -> None:
    tracker = StateTracker()
    tracker.transition(ControllerState.IDLE)
    assert tracker.current is ControllerState.IDLE
