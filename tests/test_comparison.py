"""Kiểm thử AlgorithmComparison và xuất biểu đồ so sánh matplotlib."""

from pathlib import Path
from unittest.mock import patch

import matplotlib
import pytest

from delivery_sim.common.exceptions import DispatchError
from delivery_sim.logistics.order import Order
from delivery_sim.logistics.vehicle import Drone
from delivery_sim.logistics.vehicle_factory import VehicleFactory
from delivery_sim.map.location import Location
from delivery_sim.map.map_loader import MapLoader
from delivery_sim.map.map_manager import MapManager
from delivery_sim.map.warehouse import Warehouse
from delivery_sim.visualization.comparison import (
    AlgorithmComparison,
    ComparisonResult,
)


def test_comparison_on_sample_data(tmp_path: Path) -> None:
    manager = MapLoader().load("data/map.json")
    graph = manager.get_graph()
    vehicles = VehicleFactory.load_from_file("data/vehicles.json", graph)
    orders = Order.load_from_file("data/orders.json", graph)

    comparison = AlgorithmComparison(manager)
    results = comparison.run_comparison(orders, vehicles)

    assert len(results) == 4
    assert [r.name for r in results] == [
        "NearestNeighbor",
        "NearestNeighbor + 2-opt",
        "CheapestInsertion",
        "CheapestInsertion + 2-opt",
    ]
    # Chế độ so sánh không được thay đổi trạng thái đơn và xe.
    assert all(order.status == Order.PENDING for order in orders)
    assert all(vehicle.is_available() for vehicle in vehicles)

    for res in results:
        assert res.assigned_orders == 12
        assert res.unassigned_orders == 0
        assert res.total_distance_km > 0
        assert res.total_cost_vnd > 0
        assert res.execution_time_ms >= 0

    by_name = {res.name: res for res in results}
    assert (
        by_name["NearestNeighbor + 2-opt"].total_distance_km
        < by_name["NearestNeighbor"].total_distance_km
    )
    assert (
        by_name["CheapestInsertion"].total_distance_km
        < by_name["NearestNeighbor"].total_distance_km
    )

    distances = comparison.compare_distance(results)
    costs = comparison.compare_cost(results)
    times = comparison.compare_execution_time(results)
    assert set(distances) == set(costs) == set(times) == {r.name for r in results}

    table = comparison.format_table(results)
    assert "NearestNeighbor" in table
    assert "CheapestInsertion + 2-opt" in table

    out_png = tmp_path / "charts" / "comparison.png"
    saved = comparison.plot_comparison(results, save_path=out_png, show=False)
    assert saved == out_png
    assert out_png.exists()
    raw = out_png.read_bytes()
    assert raw[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(raw) > 10_000


def test_cheapest_insertion_assigns_more_orders_than_nn() -> None:
    """Trên tuyến K-A-B, CheapestInsertion xếp được 2/2 đơn còn NN chỉ xếp 1/2."""
    manager = MapManager()
    for loc_id, x in [("K", 0.0), ("A", 2.0), ("B", 5.0)]:
        manager.add_location(Location(loc_id, f"Điểm {loc_id}", x, 0.0))
    graph = manager.get_graph()
    graph.add_edge("K", "A")
    graph.add_edge("A", "B")
    manager.add_warehouse(Warehouse("WH1", graph.get_location("K"), 10.0))

    vehicles = [Drone("D1", graph.get_location("K"))]
    orders = [
        Order("O1", 1.0, graph.get_location("A"), (10, 20)),
        Order("O2", 1.0, graph.get_location("B"), (0, 5)),
    ]

    results = AlgorithmComparison(manager).run_comparison(orders, vehicles)
    by_name = {item.name: item for item in results}

    assert by_name["NearestNeighbor"].assigned_orders == 1
    assert by_name["NearestNeighbor"].unassigned_orders == 1
    assert by_name["CheapestInsertion"].assigned_orders == 2
    assert by_name["CheapestInsertion"].unassigned_orders == 0


def test_plot_comparison_empty_raises() -> None:
    manager = MapManager()
    with pytest.raises(DispatchError):
        AlgorithmComparison(manager).plot_comparison([])


def test_plot_comparison_show_uses_pyplot() -> None:
    matplotlib.use("Agg")
    sample = ComparisonResult(
        name="NearestNeighbor",
        assigned_orders=1,
        unassigned_orders=0,
        vehicles_used=1,
        total_distance_km=5.0,
        total_cost_vnd=15000.0,
        execution_time_ms=0.5,
    )
    with patch("matplotlib.pyplot.show") as mock_show:
        result = AlgorithmComparison(MapManager()).plot_comparison([sample], show=True)

    assert result is None
    mock_show.assert_called_once()
