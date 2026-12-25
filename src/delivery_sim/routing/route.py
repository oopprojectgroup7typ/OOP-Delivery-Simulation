"""Quản lý điểm dừng và đánh giá lộ trình giao hàng."""

from collections.abc import Iterator
from dataclasses import dataclass
from math import isfinite

from ..common.exceptions import DispatchError, NoPathError
from ..logistics.order import Order
from ..logistics.vehicle import Vehicle
from ..map.graph import Graph
from ..map.location import Location


@dataclass(frozen=True)
class Stop:
    """Biểu diễn một lần lấy hoặc giao hàng tại một địa điểm."""

    order: Order
    location: Location
    action: str

    def is_valid(self, depot: Location) -> bool:
        """Kiểm tra điểm lấy hoặc giao có đúng với đơn hàng không."""
        if self.action == "pickup":
            pickup_location = self.order.pickup_location
            if pickup_location is None:
                pickup_location = depot

            return self.location.id == pickup_location.id

        if self.action == "delivery":
            return self.location.id == self.order.delivery_location.id

        return False


class Route:
    """Lưu các điểm dừng, lịch phục vụ và tổng quãng đường của một chuyến."""

    def __init__(
        self,
        graph: Graph,
        vehicle: Vehicle,
        start: Location,
        departure: float = 0,
        depot: Location | None = None,
    ) -> None:
        """Tạo tuyến trống tại điểm xuất phát."""
        if not isfinite(departure) or departure < 0:
            raise DispatchError("Giờ xuất phát phải là số hữu hạn không âm")

        self._graph = graph
        self._vehicle = vehicle
        self._start = start
        self._depot = start if depot is None else depot
        self._departure = departure

        self._stops: tuple[Stop, ...] = ()
        self._times: tuple[float, ...] = ()
        self._distance = 0.0

    @property
    def vehicle(self) -> Vehicle:
        """Trả về phương tiện thực hiện chuyến đi."""
        return self._vehicle

    @property
    def start(self) -> Location:
        """Trả về địa điểm xuất phát."""
        return self._start

    @property
    def depot(self) -> Location:
        """Trả về kho phục vụ của chuyến đi."""
        return self._depot

    @property
    def departure(self) -> float:
        """Trả về thời điểm xuất phát tính bằng phút."""
        return self._departure

    @property
    def stops(self) -> tuple[Stop, ...]:
        """Trả về các điểm dừng theo thứ tự thực hiện."""
        return self._stops

    @property
    def times(self) -> tuple[float, ...]:
        """Trả về thời điểm lấy hoặc giao hàng tại từng điểm, tính bằng phút."""
        return self._times

    @property
    def distance(self) -> float:
        """Trả về tổng quãng đường tính bằng km."""
        return self._distance

    def __len__(self) -> int:
        """Trả về số điểm dừng của tuyến."""
        return len(self.stops)

    def __iter__(self) -> Iterator[Stop]:
        """Duyệt lần lượt các điểm dừng của tuyến."""
        return iter(self.stops)

    def __contains__(self, stop: object) -> bool:
        """Kiểm tra điểm dừng có thuộc tuyến hay không."""
        return stop in self.stops

    def __str__(self) -> str:
        """Hiển thị mã xe, số điểm dừng và tổng quãng đường."""
        return f"{self.vehicle.vehicle_id}: {len(self)} điểm dừng, {self.distance:g} km"

    def split(
        self, orders: tuple[Order, ...]
    ) -> tuple["Route | None", list[tuple[Stop, ...]]]:
        """Trả về tuyến lấy hàng tại kho và các điểm còn lại của từng đơn."""
        depot_pickups: list[Stop] = []
        remaining: list[tuple[Stop, ...]] = []

        for order in orders:
            pickup_location = order.pickup_location
            if pickup_location is None:
                pickup_location = self._depot

            pickup = Stop(order, pickup_location, "pickup")
            delivery = Stop(order, order.delivery_location, "delivery")

            if pickup_location.id == self.start.id:
                # Đơn đã lấy tại điểm xuất phát chỉ còn một điểm giao.
                depot_pickups.append(pickup)
                remaining.append((delivery,))
            else:
                remaining.append((pickup, delivery))

        initial_route = self.evaluate(tuple(depot_pickups), partial=True)
        return initial_route, remaining

    def _travel_step(self, current: Location, target: Location) -> float | None:
        """Tính quãng đường một chặng, trả về None nếu không có đường hợp lệ."""
        if current.id == target.id:
            return 0.0

        try:
            distance = self.vehicle.travel_distance(self._graph, current, target)
        except NoPathError:
            return None

        if not isfinite(distance) or distance < 0:
            return None

        return distance

    def evaluate(
        self, stops: tuple[Stop, ...], *, partial: bool = False
    ) -> "Route | None":
        """Thử đi theo thứ tự đã cho. Trả về None nếu tuyến không hợp lệ."""
        current_location = self.start
        current_time = self.departure
        total_distance = 0.0
        stop_times: list[float] = []

        current_load = 0.0  # Tổng khối lượng hàng đang trên xe.
        visited_depot = self.start.id == self._depot.id
        left_depot = False  # Xe đã rời kho hoặc bắt đầu giao sau khi lấy tại kho.
        picked_up_ids: set[str] = set()  # Mã các đơn đã lấy, kể cả đơn đã giao.
        orders_on_board: dict[str, Order] = {}  # Mã đơn và đơn hàng còn trên xe.

        for stop in stops:
            if not stop.is_valid(self._depot):
                return None

            step_distance = self._travel_step(current_location, stop.location)
            if step_distance is None:
                return None

            total_distance += step_distance
            current_time += self.vehicle.calculate_travel_time(step_distance)
            current_location = stop.location

            order = stop.order
            order_id = order.order_id
            at_depot = current_location.id == self._depot.id

            # Khi đã rời kho hoặc bắt đầu giao, xe không được lấy thêm hàng tại kho.
            if visited_depot and (not at_depot or stop.action == "delivery"):
                left_depot = True

            if stop.action == "pickup":
                if order_id in picked_up_ids:
                    return None

                if at_depot:
                    if left_depot:
                        return None
                    visited_depot = True

                if not self.vehicle.can_carry(order.weight, current_load):
                    return None

                picked_up_ids.add(order_id)
                orders_on_board[order_id] = order
                current_load += order.weight

            else:
                # Chỉ giao đúng đơn đã được lấy lên xe.
                if orders_on_board.get(order_id) is not order:
                    return None

                earliest, latest = order.delivery_time_range
                if current_time < earliest:
                    current_time = earliest

                if current_time > latest:
                    return None

                del orders_on_board[order_id]
                current_load = max(0.0, current_load - order.weight)

            stop_times.append(current_time)

        # Chỉ tuyến đang lập dở mới còn hàng trên xe.
        if not partial and orders_on_board:
            return None

        # Lưu kết quả riêng để thử nhiều tuyến từ cùng một điểm xuất phát.
        result = Route(
            self._graph, self.vehicle, self.start, self.departure, self._depot
        )
        result._stops = tuple(stops)
        result._times = tuple(stop_times)
        result._distance = total_distance

        return result
