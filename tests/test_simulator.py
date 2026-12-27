"""Unit test cho SimulationClock và Simulator."""

import pytest

from delivery_sim.common.exceptions import SimulationError
from delivery_sim.simulation.clock import SimulationClock
from delivery_sim.simulation.simulator import Simulator


@pytest.fixture
def clock() -> SimulationClock:
    """Tạo đồng hồ mô phỏng mẫu bước 2 phút, tối đa 6 phút."""
    return SimulationClock(step_size=2.0, max_time=6.0)


def test_clock_tick_and_reset(clock: SimulationClock) -> None:
    assert clock.get_time() == 0.0
    assert not clock.is_finished()

    assert clock.tick() == 2.0
    assert clock.tick() == 4.0
    assert clock.tick() == 6.0
    assert clock.is_finished()

    clock.reset()
    assert clock.get_time() == 0.0
    assert not clock.is_finished()


@pytest.mark.parametrize(
    ("step_size", "max_time"),
    [
        (0.0, 10.0),
        (-1.0, 10.0),
        (float("nan"), 10.0),
        (float("inf"), 10.0),
        (1.0, -5.0),
        (1.0, float("nan")),
        (1.0, float("inf")),
    ],
)
def test_clock_invalid_init_raises(step_size: float, max_time: float) -> None:
    with pytest.raises(SimulationError):
        SimulationClock(step_size=step_size, max_time=max_time)


def test_clock_tick_past_max_raises(clock: SimulationClock) -> None:
    clock.tick()
    clock.tick()
    clock.tick()
    with pytest.raises(SimulationError):
        clock.tick()


def test_clock_repr_and_json_mixins(clock: SimulationClock) -> None:
    assert "SimulationClock" in repr(clock)
    data = clock.to_dict()
    assert data["_current_time"] == 0.0
    assert data["_step_size"] == 2.0


def test_simulator_step_without_initialize_raises(clock: SimulationClock) -> None:
    sim = Simulator(clock)
    with pytest.raises(SimulationError):
        sim.step()


def test_simulator_run_and_callback(clock: SimulationClock) -> None:
    recorded_times: list[float] = []
    sim = Simulator(clock, on_step=recorded_times.append)

    stats = sim.run()

    assert recorded_times == [2.0, 4.0, 6.0]
    assert stats["current_time_min"] == 6.0
    assert stats["steps_run"] == 3
    assert stats["completed"] is True
    assert "Simulator" in repr(sim)


def test_simulator_run_without_max_time_raises() -> None:
    sim = Simulator(SimulationClock(step_size=1.0, max_time=None))
    with pytest.raises(SimulationError):
        sim.run()