"""Bộ điều phối vòng lặp mô phỏng giao hàng theo từng bước thời gian."""

from collections.abc import Callable
from typing import Any

from delivery_sim.common.exceptions import SimulationError
from delivery_sim.common.mixins import ReprMixin
from delivery_sim.simulation.clock import SimulationClock

StepCallback = Callable[[float], None]


class Simulator(ReprMixin):
    """Quản lý quá trình chạy mô phỏng giao hàng."""
    def __init__(
        self,
        clock: SimulationClock,
        on_step: StepCallback | None = None,
    ) -> None:        
        self._clock = clock
        self._on_step = on_step
        self._initialized = False
        self._steps_run = 0
        self._completed = False

    def initialize(self) -> None:
        """Khởi tạo lại trạng thái mô phỏng trước khi chạy."""
        self._clock.reset()
        self._steps_run = 0
        self._completed = False
        self._initialized = True

    def step(self) -> float:
        """Thực hiện một bước mô phỏng và trả về thời gian hiện tại."""
        if not self._initialized:
            raise SimulationError("Cần gọi initialize() trước khi chạy step().")
        if self.is_completed():
            return self._clock.get_time()

        current_time = self._clock.tick()
        self._steps_run += 1

        self.update_vehicles(current_time)
        self.update_orders(current_time)
        self.check_deliveries(current_time)

        if self._on_step is not None:
            self._on_step(current_time)

        if self._clock.is_finished():
            self._completed = True

        return current_time

    def run(self) -> dict[str, Any]:
        """Chạy mô phỏng liên tục cho đến khi hoàn tất và trả về thống kê."""
        if self._clock.max_time is None:
            raise SimulationError("Cần đặt max_time khi chạy run() tự động.")

        if not self._initialized:
            self.initialize()

        while not self.is_completed():
            self.step()

        return self.get_statistics()

    def update_vehicles(self, current_time: float) -> None:
        """Cập nhật vị trí các phương tiện."""
        pass

    def update_orders(self, current_time: float) -> None:
        """Cập nhật trạng thái các đơn hàng."""
        pass


    def check_deliveries(self, current_time: float) -> None:
        """Kiểm tra các đơn hàng đã giao hoặc bị trễ."""
        pass

    def is_completed(self) -> bool:
        """Kiểm tra mô phỏng đã kết thúc hay chưa."""
        return self._completed or self._clock.is_finished()

    def get_statistics(self) -> dict[str, Any]:
        """Trả về tóm tắt cơ bản của lần chạy mô phỏng."""
        return {
            "current_time_min": self._clock.get_time(),
            "steps_run": self._steps_run,
            "completed": self.is_completed(),
        }