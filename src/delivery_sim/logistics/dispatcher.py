from collections.abc import Iterable
from dataclasses import dataclass
from math import isfinite
from typing import Protocol

from ..common.exceptions import DispatchError
from ..map.graph import Graph
from ..map.location import Location
from ..routing.algorithms import NearestNeighbor
from ..routing.optimizer import TwoOptOptimizer
from ..routing.route import Route
from ..routing.route_planner import RoutePlanner
from .order import Order
from .vehicle import Vehicle


class Warehouse(Protocol):
    """Giao diện kho hàng tối thiểu mà dispatcher cần dùng."""

    def get_location(self) -> Location: 
        pass

    def is_available(self) -> bool:
        pass

    def can_serve(self, destination: Location) -> bool:
        pass


class MapManager(Protocol):
    """Giao diện quản lý bản đồ đồ thị và danh sách kho."""

    def get_graph(self) -> Graph: 
        pass

    def get_warehouses(self) -> Iterable[Warehouse]: 
        pass


@dataclass(frozen=True)
class Assignment:
    """Kết quả phân công gồm kho, danh sách đơn và tuyến của một xe."""

    warehouse: Warehouse
    orders: tuple[Order, ...]
    route: Route

    @property
    def vehicle(self) -> Vehicle:
        return self.route.vehicle

    @property
    def cost(self) -> float:
        return self.vehicle.calculate_cost(self.route.distance)

    def __str__(self) -> str:
        return f"{self.vehicle} | {len(self.orders)} đơn | {self.cost:,.0f} VND"


class Dispatcher:
    """Lập tối đa một chuyến cho mỗi xe rảnh trong một lần phân đơn."""

    def __init__(
        self,
        manager: MapManager,
        planner: RoutePlanner | None = None,
        optimize: bool = True,
    ) -> None:
        self._manager = manager
        self._planner: RoutePlanner = NearestNeighbor() if planner is None else planner
        self._optimizer = TwoOptOptimizer() if optimize else None

    def _can_use_warehouse(
        self, warehouse: Warehouse, orders: tuple[Order, ...]
    ) -> bool:
        """Kiểm tra kho đang mở và phục vụ được tất cả đơn trong chuyến."""
        if not warehouse.is_available():
            return False
        
        for order in orders:
            if not warehouse.can_serve(order.delivery_location):
                return False
            
        return True

    def select_warehouse(
        self,
        vehicle: Vehicle,
        orders: tuple[Order, ...],
        warehouses: tuple[Warehouse, ...],
        now: float = 0,
    ) -> Assignment | None:
        """Chọn kho giúp xe đi hết các đơn với chi phí thấp nhất."""
        graph = self._manager.get_graph()
        best_plan: Assignment | None = None
        best_key: tuple[float, int, str] | None = None

        for warehouse in warehouses:
            if not self._can_use_warehouse(warehouse, orders):
                continue

            depot = warehouse.get_location()
            start = Route(graph, vehicle, vehicle.position, now, depot=depot)
            route = self._planner.plan_route(start, orders)
            
            if route is None or len(route) != 2 * len(orders):
                continue
            if {stop.order for stop in route} != set(orders):
                continue
            if self._optimizer is not None:
                route = self._optimizer.optimize(route)

            plan = Assignment(warehouse, orders, route)

            if depot.id == vehicle.position.id:
                same_place = 0
            else:
                same_place = 1

            key = (plan.cost, same_place, depot.id)

            if best_key is None or key < best_key:
                best_key = key
                best_plan = plan

        return best_plan

    def find_suitable_vehicle(
        self,
        order: Order,
        fleet: tuple[Vehicle, ...],
        warehouses: tuple[Warehouse, ...],
        plans: dict[str, Assignment],
        now: float,
    ) -> Assignment | None:
        """Chọn xe có mức tăng chi phí thấp nhất để ghép thêm đơn."""
        if now > order.delivery_time_range[1]:
            return None

        best_plan: Assignment | None = None
        best_key: tuple[float, int, str] | None = None

        for vehicle in fleet:
            if not vehicle.is_available() or not vehicle.can_carry(order.weight):
                continue

            old = plans.get(vehicle.vehicle_id)
            orders = (old.orders if old else ()) + (order,)
            plan = self.select_warehouse(vehicle, orders, warehouses, now)
            if plan is None:
                continue

            previous_cost = 0.0 if old is None else old.cost
            extra_cost = plan.cost - previous_cost
            same_place = (
                0 if plan.warehouse.get_location().id == vehicle.position.id else 1
            )
            key = (extra_cost, same_place, vehicle.vehicle_id)
            
            if best_key is None or key < best_key:
                best_key = key
                best_plan = plan

        return best_plan

    def assign_orders(
        self, orders: Iterable[Order], vehicles: Iterable[Vehicle], now: float = 0
    ) -> tuple[list[Assignment], list[Order]]:
        """Chỉ lập kế hoạch, dùng để P so sánh thuật toán trên cùng dữ liệu."""
        batch, fleet = tuple(orders), tuple(vehicles)
        if not isfinite(now) or now < 0:
            raise DispatchError("Giờ xuất phát phải là số hữu hạn không âm")
        
        if len({o.order_id for o in batch}) != len(batch):
            raise DispatchError("Trùng ID đơn")
        
        if len({v.vehicle_id for v in fleet}) != len(fleet):
            raise DispatchError("Trùng ID xe")
        
        if any(o.status != Order.PENDING for o in batch):
            raise DispatchError("Chỉ phân đơn đang chờ")
        
        warehouses = tuple(self._manager.get_warehouses())
        plans: dict[str, Assignment] = {}
        unassigned: list[Order] = []
        
        sorted_orders = sorted(
            batch, key=lambda o: (o.delivery_time_range[1], o.order_id)
        )
        
        for order in sorted_orders:
            plan = self.find_suitable_vehicle(order, fleet, warehouses, plans, now)
            if plan is None:
                unassigned.append(order)
            else:
                plans[plan.vehicle.vehicle_id] = plan
        
        return list(plans.values()), unassigned

    def dispatch(
        self, orders: Iterable[Order], vehicles: Iterable[Vehicle], now: float = 0
    ) -> tuple[list[Assignment], list[Order]]:
        """Chốt kế hoạch. P sẽ cập nhật lấy/giao theo thời gian thực tế."""
        assignments, unassigned = self.assign_orders(orders, vehicles, now)
        
        for plan in assignments:
            plan.vehicle.assign_orders(plan.orders, now)
        
        return assignments, unassigned

    def __str__(self) -> str:
        planner_name = type(self._planner).__name__
        return f"Dispatcher({planner_name}, optimize={self._optimizer is not None})"
