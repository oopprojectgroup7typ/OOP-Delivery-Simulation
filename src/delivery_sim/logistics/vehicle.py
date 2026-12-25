"""Quản lý phương tiện giao hàng, tải trọng và chi phí vận chuyển."""

from abc import ABC, abstractmethod
from collections.abc import Iterable
from math import isfinite
from typing import override

from ..common.exceptions import DispatchError
from ..map.graph import Graph
from ..map.location import Location
from .order import Order


class Vehicle(ABC):
    """Lớp cơ sở cho các phương tiện giao hàng."""

    def __init__(
        self,
        vehicle_id: str,
        position: Location,
        *,
        capacity: float,
        speed: float,
        cost_per_km: float,
    ) -> None:
        """Khởi tạo xe tại vị trí ban đầu, chưa nhận đơn nào."""
        vehicle_id = vehicle_id.strip()

        if not vehicle_id:
            raise DispatchError("ID xe không được để trống")

        if not isfinite(capacity) or capacity <= 0:
            raise DispatchError("Tải trọng phải là số hữu hạn lớn hơn 0")

        if not isfinite(speed) or speed <= 0:
            raise DispatchError("Tốc độ phải là số hữu hạn lớn hơn 0")

        if not isfinite(cost_per_km) or cost_per_km < 0:
            raise DispatchError("Đơn giá phải là số hữu hạn không âm")

        self._vehicle_id = vehicle_id
        self._position = position
        self._orders: tuple[Order, ...] = ()
        self._capacity = capacity
        self._speed = speed
        self._cost_per_km = cost_per_km

    @abstractmethod
    def kind(self) -> str:
        """Trả về tên loại phương tiện."""
        pass

    @abstractmethod
    def travel_distance(
        self, graph: Graph, origin: Location, destination: Location
    ) -> float:
        """Tính quãng đường di chuyển giữa hai địa điểm theo km."""
        pass

    @property
    def capacity(self) -> float:
        """Trả về tải trọng tối đa theo kg."""
        return self._capacity

    @property
    def speed(self) -> float:
        """Trả về tốc độ di chuyển theo km/h."""
        return self._speed

    @property
    def cost_per_km(self) -> float:
        """Trả về đơn giá vận chuyển theo đồng/km."""
        return self._cost_per_km

    @property
    def vehicle_id(self) -> str:
        """Trả về mã phương tiện."""
        return self._vehicle_id

    @property
    def orders(self) -> tuple[Order, ...]:
        """Trả về các đơn của chuyến gần nhất."""
        return self._orders

    @property
    def position(self) -> Location:
        """Trả về vị trí hiện tại của xe."""
        return self._position

    def can_carry(self, weight: float, current_load: float = 0) -> bool:
        """Kiểm tra xe có thể chở thêm hàng mà không vượt tải hay không."""
        if not isfinite(weight) or not isfinite(current_load):
            raise DispatchError("Khối lượng và tải hiện tại phải là số hữu hạn")

        return (
            weight >= 0
            and current_load >= 0
            and current_load + weight <= self.capacity + 1e-9
        )

    def calculate_cost(self, distance: float) -> float:
        """Tính chi phí vận chuyển bằng đồng theo quãng đường đi."""
        if not isfinite(distance) or distance < 0:
            raise DispatchError("Khoảng cách phải là số hữu hạn không âm")

        return distance * self.cost_per_km

    def calculate_travel_time(self, distance: float) -> float:
        """Tính thời gian di chuyển theo phút, chưa tính thời gian chờ."""
        if not isfinite(distance) or distance < 0:
            raise DispatchError("Khoảng cách phải là số hữu hạn không âm")

        return distance * 60 / self.speed

    def is_available(self) -> bool:
        """Kiểm tra xe đã rảnh để nhận chuyến mới chưa."""
        for order in self.orders:
            if not order.is_delivered():
                return False

        return True

    def assign_orders(self, orders: Iterable[Order], now: float) -> None:
        """Nhận chuyến và cập nhật trạng thái các đơn đã được phân công."""
        batch = tuple(orders)

        if not isfinite(now) or now < 0:
            raise DispatchError("Thời điểm phân đơn phải là số hữu hạn không âm")

        if not self.is_available() or not batch:
            raise DispatchError("Xe bận hoặc chuyến trống")

        if len({o.order_id for o in batch}) != len(batch):
            raise DispatchError("Trùng ID đơn")

        # Kiểm tra tải tối đa cho các đơn lấy tại kho và tại vị trí hiện tại.
        depot_load = 0.0
        here_load = 0.0
        for order in batch:
            pickup = order.pickup_location

            if order.status != Order.PENDING or not self.can_carry(order.weight):
                raise DispatchError("Đơn đã được nhận hoặc vượt tải")

            if pickup is None:
                depot_load += order.weight
            elif pickup.id == self._position.id:
                here_load += order.weight

        if not self.can_carry(depot_load) or not self.can_carry(here_load):
            raise DispatchError("Quá tải lúc rời kho")

        for order in batch:
            order.set_status(Order.ASSIGNED, now)

        self._orders = batch

    def move(self, location: Location) -> None:
        """Cập nhật vị trí của xe khi đến điểm mới."""
        self._position = location

    @override
    def __str__(self) -> str:
        """Hiển thị loại xe, mã xe và mã địa điểm hiện tại."""
        return f"{self.kind()} {self.vehicle_id} @ {self._position.id}"


class MotorVehicle(Vehicle):
    """Phương tiện cơ giới đường bộ."""

    @override
    def travel_distance(
        self, graph: Graph, origin: Location, destination: Location
    ) -> float:
        """Tính quãng đường đường bộ ngắn nhất giữa hai địa điểm trên đồ thị."""
        return graph.shortest_distance(origin.id, destination.id)

    @override
    def __str__(self) -> str:
        """Hiển thị thông tin xe kèm tải trọng tối đa."""
        return f"{super().__str__()} ({self.capacity:g} kg)"


class Motorbike(MotorVehicle):
    """Xe máy chở tối đa 30 kg."""

    def __init__(self, vehicle_id: str, position: Location) -> None:
        """Khởi tạo xe máy tại vị trí xuất phát."""
        super().__init__(vehicle_id, position, capacity=30, speed=40, cost_per_km=3000)

    @override
    def kind(self) -> str:
        """Trả về tên loại xe máy."""
        return "Motorbike"


class Truck(MotorVehicle):
    """Xe tải chở tối đa 1.000 kg."""

    def __init__(self, vehicle_id: str, position: Location) -> None:
        """Khởi tạo xe tải tại vị trí xuất phát."""
        super().__init__(
            vehicle_id, position, capacity=1000, speed=30, cost_per_km=10000
        )

    @override
    def kind(self) -> str:
        """Trả về tên loại xe tải."""
        return "Truck"


class Drone(Vehicle):
    """Máy bay không người lái chở tối đa 5 kg."""

    def __init__(self, vehicle_id: str, position: Location) -> None:
        """Khởi tạo Drone tại điểm xuất phát."""
        super().__init__(vehicle_id, position, capacity=5, speed=60, cost_per_km=5000)

    @override
    def kind(self) -> str:
        """Trả về tên loại Drone."""
        return "Drone"

    @override
    def travel_distance(
        self, graph: Graph, origin: Location, destination: Location
    ) -> float:
        """Tính khoảng cách bay thẳng giữa hai địa điểm có trên bản đồ."""
        start = graph.get_location(origin.id)
        end = graph.get_location(destination.id)
        return start.distance_to(end)
