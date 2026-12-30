"""Quản lý đơn hàng và trạng thái giao hàng."""

from collections.abc import Mapping
from math import isfinite
from pathlib import Path

from ..common.exceptions import OrderError
from ..common.storage import JSONStorage
from ..map.graph import Graph
from ..map.location import Location


class Order:
    """Đơn hàng có điểm lấy, điểm giao và khung giờ nhận hàng."""

    PENDING = "pending"
    ASSIGNED = "assigned"
    PICKED_UP = "picked_up"
    DELIVERED = "delivered"

    def __init__(
        self,
        order_id: str,
        weight: float,
        delivery_location: Location,
        delivery_time_range: tuple[float, float] | list[float],
        pickup_location: Location | None = None,
    ) -> None:
        """Tạo đơn mới ở trạng thái chờ phân công."""
        order_id = order_id.strip()

        if not order_id:
            raise OrderError("ID đơn không được để trống")

        if not isfinite(weight) or weight <= 0:
            raise OrderError("Khối lượng phải là số hữu hạn lớn hơn 0")

        if not isinstance(delivery_time_range, (tuple, list)):
            raise OrderError("Khung giờ giao phải là tuple hoặc list")

        if len(delivery_time_range) != 2:
            raise OrderError("Cần đủ hai mốc thời gian")

        earliest, latest = delivery_time_range
        if (
            not isinstance(earliest, (int, float))
            or not isinstance(latest, (int, float))
            or not isfinite(earliest)
            or not isfinite(latest)
            or earliest < 0
            or earliest > latest
        ):
            raise OrderError("Khung giờ giao không hợp lệ")

        self._order_id = order_id
        self._weight = weight
        self._delivery_time_range = (earliest, latest)
        self._pickup = pickup_location
        self._delivery = delivery_location
        self._status = Order.PENDING
        self._updated_at = 0.0  # Thời điểm đổi trạng thái gần nhất

    @staticmethod
    def _lookup_location(
        locations: Graph | Mapping[str, Location], loc_id: str
    ) -> Location:
        """Tra địa điểm từ Graph hoặc từ điển theo mã."""
        if isinstance(locations, Mapping):
            if loc_id not in locations:
                raise OrderError("Không tìm thấy địa điểm của đơn")
            return locations[loc_id]
        return locations.get_location(loc_id)

    @classmethod
    def from_dict(
        cls, data: dict[str, object], locations: Graph | Mapping[str, Location]
    ) -> "Order":
        """Tạo đơn từ từ điển và tra địa điểm theo mã."""
        for field in ("order_id", "weight", "delivery_id", "time_window"):
            if field not in data:
                raise OrderError(f"Thiếu trường {field}")

        order_id = data["order_id"]
        weight = data["weight"]
        time_window = data["time_window"]
        delivery_id = data["delivery_id"]
        pickup_id = data.get("pickup_id")

        if not isinstance(order_id, str) or not isinstance(weight, (int, float)):
            raise OrderError("ID đơn hoặc khối lượng không hợp lệ")
        if not isinstance(time_window, (tuple, list)) or len(time_window) != 2:
            raise OrderError("Khung giờ giao phải có đúng hai mốc thời gian")

        earliest, latest = time_window
        if not isinstance(earliest, (int, float)) or not isinstance(
            latest, (int, float)
        ):
            raise OrderError("Khung giờ giao không hợp lệ")

        if not isinstance(delivery_id, str) or not delivery_id.strip():
            raise OrderError("ID điểm giao không hợp lệ")

        delivery = cls._lookup_location(locations, delivery_id.strip())
        pickup: Location | None = None
        if pickup_id is not None:
            if not isinstance(pickup_id, str) or not pickup_id.strip():
                raise OrderError("ID điểm lấy không hợp lệ")
            pickup = cls._lookup_location(locations, pickup_id.strip())

        return cls(order_id, weight, delivery, (earliest, latest), pickup)

    @classmethod
    def load_from_file(
        cls,
        path: str | Path,
        locations: Graph | Mapping[str, Location],
    ) -> list["Order"]:
        """Đọc danh sách đơn hàng từ file JSON bằng JSONStorage."""
        with JSONStorage(path) as storage:
            raw = storage.read()

        if not isinstance(raw, list):
            raise OrderError("Dữ liệu đơn hàng trong JSON phải là danh sách")

        orders: list[Order] = []
        seen_ids: set[str] = set()
        for item in raw:
            if not isinstance(item, dict):
                raise OrderError("Mỗi phần tử đơn hàng phải là object")
            order = cls.from_dict(item, locations)
            if order.order_id in seen_ids:
                raise OrderError(f"Trùng ID đơn hàng: {order.order_id}")
            seen_ids.add(order.order_id)
            orders.append(order)

        return orders

    @property
    def order_id(self) -> str:
        """Trả về mã đơn hàng."""
        return self._order_id

    @property
    def status(self) -> str:
        """Trả về trạng thái hiện tại của đơn."""
        return self._status

    @property
    def delivered_at(self) -> float | None:
        """Trả về phút giao thực tế hoặc None nếu chưa giao."""
        return self._updated_at if self.is_delivered() else None

    @property
    def weight(self) -> float:
        """Trả về khối lượng kiện hàng theo kg."""
        return self._weight

    @property
    def pickup_location(self) -> Location | None:
        """Trả về điểm lấy hàng hoặc None nếu lấy tại kho xuất phát."""
        return self._pickup

    @property
    def delivery_location(self) -> Location:
        """Trả về địa điểm giao hàng."""
        return self._delivery

    @property
    def delivery_time_range(self) -> tuple[float, float]:
        """Trả về phút sớm nhất và muộn nhất được phép giao hàng."""
        return self._delivery_time_range

    def set_status(self, status: str, now: float) -> None:
        """Chuyển đơn sang trạng thái kế tiếp và ghi lại thời điểm."""
        transitions = {
            Order.PENDING: Order.ASSIGNED,
            Order.ASSIGNED: Order.PICKED_UP,
            Order.PICKED_UP: Order.DELIVERED,
        }

        if not isfinite(now):
            raise OrderError("Thời gian phải là số hữu hạn")

        if self.is_delivered() or status != transitions[self.status]:
            raise OrderError("Chuyển trạng thái không hợp lệ")

        if now < self._updated_at:
            raise OrderError("Thời gian không thể lùi")

        if status == Order.DELIVERED and now < self._delivery_time_range[0]:
            raise OrderError("Phải chờ đến lúc mở khung giao")

        self._status = status
        self._updated_at = now

    def is_delivered(self) -> bool:
        """Kiểm tra đơn đã giao xong chưa."""
        return self.status == Order.DELIVERED

    def is_late(self, now: float) -> bool:
        """Kiểm tra trễ hạn theo phút giao thực tế hoặc phút hiện tại."""
        check_at = self._updated_at if self.is_delivered() else now

        if not isfinite(check_at):
            raise OrderError("Thời gian phải là số hữu hạn")

        return check_at > self._delivery_time_range[1]

    def __str__(self) -> str:
        """Hiển thị mã đơn, khối lượng và trạng thái."""
        return f"{self.order_id} ({self._weight:g} kg, {self.status})"
