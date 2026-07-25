from feeder_flow_controller.scheduler import Scheduler


def test_scheduler_waits_startup_delay_and_full_interval() -> None:
    now = [100.0]
    scheduler = Scheduler(30, 10, 60, clock=lambda: now[0])
    scheduler.start()
    now[0] = 1909.9
    assert not scheduler.cycle_due()
    now[0] = 1910.0
    assert scheduler.cycle_due()


def test_heartbeat_is_independent() -> None:
    now = [0.0]
    scheduler = Scheduler(30, 10, 60, clock=lambda: now[0])
    scheduler.start()
    now[0] = 60
    assert scheduler.heartbeat_due()
    assert not scheduler.cycle_due()
