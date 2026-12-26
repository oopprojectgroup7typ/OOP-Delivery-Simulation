"""Quản lý thời gian mô phỏng theo đơn vị phút."""

from math import isfinite

from delivery_sim.common.exceptions import SimulationError
from delivery_sim.common.mixins import JsonMixin, ReprMixin


class SimulationClock(ReprMixin, JsonMixin):
    """Đồng hồ mô phỏng tiến theo từng bước thời gian cố định."""

    def __init__(self, step_size: float = 1.0, max_time: float | None = None) -> None:
        if not isfinite(step_size) or step_size <= 0:
            raise SimulationError("step_size phải là số hữu hạn lớn hơn 0.")
        if max_time is not None and (not isfinite(max_time) or max_time < 0):
            raise SimulationError("max_time phải là số hữu hạn không âm.")

        self._step_size: float = step_size
        self._max_time: float | None = max_time
        self._current_time: float = 0.0

    @property
    def step_size(self) -> float:
        """Độ dài mỗi bước thời gian (phút)."""
        return self._step_size

    @property
    def max_time(self) -> float | None:
        """Thời gian tối đa của mô phỏng (phút), None nếu không giới hạn."""
        return self._max_time

    def tick(self) -> float:
        """Tăng thời gian mô phỏng thêm một bước và trả về thời điểm mới."""
        if self.is_finished():
            raise SimulationError("Đồng hồ đã đạt thời gian mô phỏng tối đa.")

        next_time = self._current_time + self._step_size
        if self._max_time is not None and next_time > self._max_time:
            self._current_time = self._max_time
        else:
            self._current_time = next_time
        return self._current_time

    def get_time(self) -> float:
        """Trả về thời gian mô phỏng hiện tại (phút)."""
        return self._current_time

    def reset(self) -> None:
        """Đưa đồng hồ mô phỏng về mốc 0."""
        self._current_time = 0.0

    def is_finished(self) -> bool:
        """Kiểm tra đã đến thời gian kết thúc mô phỏng chưa."""
        if self._max_time is None:
            return False

        return self._current_time >= self._max_time
