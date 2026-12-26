"""Điểm chạy mẫu minh họa luồng lập kế hoạch và giao hàng."""

from dataclasses import dataclass

from delivery_sim.logistics.dispatcher import Assignment, Dispatcher
from delivery_sim.logistics.order import Order
from delivery_sim.logistics.vehicle import Drone
from delivery_sim.map.graph import Graph
from delivery_sim.map.location import Location
from delivery_sim.routing.algorithms import CheapestInsertion, NearestNeighbor
from delivery_sim.routing.route_planner import RoutePlanner


@dataclass
class DemoWarehouse:
    """Kho mẫu tối giản phục vụ chạy thử."""

    location: Location
    active: bool = True

    def get_location(self) -> Location:
        return self.location

    def is_available(self) -> bool:
        return self.active

    def can_serve(self, destination: Location) -> bool:
        return True


class DemoMap:
    """Bản đồ mẫu gồm 5 điểm K–A–B–C–W trên một trục."""

    def __init__(self) -> None:
        self._graph = Graph()
        points = [
            Location("K", "Kho K", 0.0, 0.0),
            Location("A", "Điểm A", 2.0, 0.0),
            Location("B", "Điểm B", 5.0, 0.0),
            Location("C", "Điểm C", 8.0, 0.0),
            Location("W", "Kho W", 10.0, 0.0),
        ]
        for point in points:
            self._graph.add_location(point)

        for a, b in [("K", "A"), ("A", "B"), ("B", "C"), ("C", "W")]:
            self._graph.add_edge(a, b)

        self._warehouses = [
            DemoWarehouse(self._graph.get_location("K")),
            DemoWarehouse(self._graph.get_location("W")),
        ]

    def get_graph(self) -> Graph:
        return self._graph

    def get_warehouses(self) -> list[DemoWarehouse]:
        return self._warehouses.copy()


def show_plan(assignments: list[Assignment], unassigned: list[Order]) -> None:
    for plan in assignments:
        print(f"  {plan.vehicle} | {plan.route.distance:g} km | {plan.cost:,.0f} VND")
        for i, stop in enumerate(plan.route):
            time = plan.route.times[i]
            print(
                f"  {time:4g} phút  {stop.location.id}  "
                f"{stop.action} {stop.order.order_id}"
            )
    print("  Đơn chưa phân:", [order.order_id for order in unassigned])


def follow_plan(assignments: list[Assignment]) -> None:
    """Cập nhật vị trí xe và trạng thái đơn theo từng điểm dừng."""
    for plan in assignments:
        for i, stop in enumerate(plan.route):
            now = plan.route.times[i]
            plan.vehicle.move(stop.location)
            if stop.action == "pickup":
                stop.order.set_status(Order.PICKED_UP, now)
            else:
                stop.order.set_status(Order.DELIVERED, now)
            print(f"  {now:4g} phút  {plan.vehicle}  {stop.order}")


def main() -> None:
    manager = DemoMap()
    graph = manager.get_graph()
    vehicles = [Drone("D1", graph.get_location("K"))]
    orders = [
        Order("O1", 1, graph.get_location("A"), (10, 20)),
        Order("O2", 1, graph.get_location("B"), (0, 5)),
    ]

    # Xem trước cả hai phương án mà chưa thay đổi trạng thái.
    planners: list[RoutePlanner] = [NearestNeighbor(), CheapestInsertion()]
    for planner in planners:
        print(type(planner).__name__)
        assignments, unassigned = Dispatcher(manager, planner).assign_orders(
            orders, vehicles
        )
        show_plan(assignments, unassigned)
    print("Sau khi xem thử:", [o.status for o in orders])

    # Chọn phương án xếp được cả hai đơn trong ví dụ này.
    assignments, _ = Dispatcher(manager, CheapestInsertion()).dispatch(orders, vehicles)
    print("Sau khi chốt chuyến:", [o.status for o in orders])
    follow_plan(assignments)
    print("Sau khi giao xong:", [o.status for o in orders])


if __name__ == "__main__":
    main()
