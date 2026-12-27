"""Kiểm thử hai thuật toán lập tuyến và tối ưu 2-opt."""

from delivery_sim.logistics.order import Order
from delivery_sim.logistics.vehicle import Drone
from delivery_sim.map.graph import Graph
from delivery_sim.map.location import Location
from delivery_sim.routing.algorithms import CheapestInsertion, NearestNeighbor
from delivery_sim.routing.optimizer import TwoOptOptimizer
from delivery_sim.routing.route import Route
from delivery_sim.routing.route_planner import RoutePlanner

POSITIONS = {"K": 0.0, "A": 2.0, "B": 5.0, "C": 8.0, "W": 10.0}


def Point(loc_id: str) -> Location:
    return Location(loc_id, f"Điểm {loc_id}", POSITIONS.get(loc_id, 0.0), 0.0)


def make_graph() -> Graph:
    graph = Graph()
    for loc_id in POSITIONS:
        graph.add_location(Point(loc_id))
    for a, b in [("K", "A"), ("A", "B"), ("B", "C"), ("C", "W")]:
        graph.add_edge(a, b)
    return graph


def make_route(departure: float = 0) -> Route:
    start = Point("K")
    return Route(make_graph(), Drone("D", start), start, departure)


def test_known_route() -> None:
    start = make_route()

    # Truyền ngược C -> B -> A vẫn được
    orders = tuple(Order(key, 1, Point(key), (0, 20)) for key in "CBA")
    planners: list[RoutePlanner] = [NearestNeighbor(), CheapestInsertion()]
    for planner in planners:
        route = planner.plan_route(start, orders)
        assert route is not None
        assert [s.location.id for s in route] == list("KKKABC")
        assert route.distance == 8
        assert route.times == (0, 0, 0, 2, 5, 8)

        empty = planner.plan_route(start, ())  # Truyền tập đơn rỗng.
        assert empty is not None and len(empty) == 0 and empty.distance == 0


def test_reuse_capacity() -> None:
    start = make_route()
    first = Order("1", 5, Point("A"), (0, 3))
    second = Order("2", 4, Point("C"), (0, 10), Point("B"))
    planners: list[RoutePlanner] = [NearestNeighbor(), CheapestInsertion()]

    for planner in planners:
        route = planner.plan_route(start, (first, second))
        assert route is not None
        assert [s.location.id for s in route] == list("KABC")
        # Giao đơn tại A trước rồi sang B lấy đơn giao tại C.
        assert route.distance == 8 and route.times == (0, 2, 5, 8)


def test_insertion_deadline() -> None:
    start = make_route()
    early = Order("1", 1, Point("A"), (10, 20))  # Ở A gần hơn
    urgent = Order("2", 1, Point("B"), (0, 5))  # Ở B xa hơn nhưng gấp hơn

    # Chọn A gần nhất trước nên giao B bị trễ.
    assert NearestNeighbor().plan_route(start, (early, urgent)) is None

    # Thử chèn B trước A, giao B phút thứ 5  quay về A phút thứ 8 rồi chờ đến phút 10.
    route = CheapestInsertion().plan_route(start, (early, urgent))
    assert route is not None
    assert route.distance == 8 and route.times == (0, 0, 5, 10)


def test_two_opt_improve() -> None:
    start = make_route()
    # Tạo tuyến lòng vòng K B A C
    orders = tuple(Order(key, 1, Point(key), (0, 30)) for key in "BAC")

    initial, groups = start.split(orders)

    assert initial is not None
    route = start.evaluate(initial.stops + tuple(group[0] for group in groups))
    assert route is not None

    optimized = TwoOptOptimizer().optimize(route)
    # Tuyến cũ không đổi.
    assert route.distance == 14 and route.times == (0, 0, 0, 5, 8, 14)
    # Đảo B - A.
    assert optimized.distance == 8 and optimized.times == (0, 0, 0, 2, 5, 8)
    assert set(optimized) == set(route)


def test_two_opt_pickup_order() -> None:
    order = Order("1", 2, Point("A"), (0, 20), Point("C"))  # Lấy C giao A.
    route = NearestNeighbor().plan_route(make_route(), (order,))

    assert route is not None
    assert route.evaluate(route.stops[::-1]) is None  # Đảo A C là không hợp lệ.
    assert TwoOptOptimizer().optimize(route) is route


def test_two_opt_keeps_deadlines() -> None:
    a = Order("1", 1, Point("A"), (10, 20))
    b = Order("2", 1, Point("B"), (0, 5))
    route = CheapestInsertion().plan_route(make_route(), (a, b))

    assert route is not None
    # Dù đảo thì có đường ngắn hơn nhưng như vậy trễ B, không đảo.
    assert TwoOptOptimizer().optimize(route) is route


def test_same_location_stops() -> None:
    orders = tuple(Order(key, 1, Point("A"), (0, 2)) for key in "12")
    route = NearestNeighbor().plan_route(make_route(), orders)

    assert route is not None
    assert route.distance == 2 and route.times == (0, 0, 2, 2)


def test_two_opt_overload() -> None:
    first = Order("1", 5, Point("C"), (0, 30))  # K -> C.
    second = Order("2", 1, Point("A"), (0, 30), Point("B"))  # B -> A.
    route = NearestNeighbor().plan_route(make_route(), (first, second))

    assert route is not None
    a, b, c, d = route
    assert route.evaluate((a, c, b, d)) is None
    # Ghé B trưóc khi giao C sẽ quá tải, giữ nguyên.
    assert TwoOptOptimizer().optimize(route) is route


def test_impossible_trips() -> None:
    start = make_route()
    planners: list[RoutePlanner] = [NearestNeighbor(), CheapestInsertion()]

    for planner in planners:
        heavy = Order("1", 6, Point("A"), (0, 20))  # Đơn quá tải.
        urgent = Order("2", 1, Point("B"), (0, 4))  # Đơn không kịp giờ.

        assert planner.plan_route(start, (heavy,)) is None
        assert planner.plan_route(start, (urgent,)) is None


class SingleOrderPlanner:
    """Thuật toán mẫu mỗi chuyến chỉ nhận một đơn để kiểm tra RoutePlanner."""

    def plan_route(self, route: Route, orders: tuple[Order, ...]) -> Route | None:
        if len(orders) != 1:
            return None

        initial, remaining = route.split(orders)

        if initial is None:
            return None
        return route.evaluate(initial.stops + remaining[0])


def test_custom_planner() -> None:
    start = make_route()
    order = Order("1", 5, Point("B"), (0, 5))
    heavy = Order("2", 6, Point("B"), (0, 5))

    planner: RoutePlanner = SingleOrderPlanner()
    route = planner.plan_route(start, (order,))

    assert route is not None
    assert route.distance == 5
    assert route.times == (0, 5)
    assert start.stops == ()
    assert order.status == Order.PENDING
    assert planner.plan_route(start, (heavy,)) is None
