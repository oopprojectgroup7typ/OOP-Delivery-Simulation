"""Kiểm tra thêm cạnh, toán tử cộng đồ thị và dữ liệu địa điểm."""

import pytest

from delivery_sim.common.exceptions import InvalidEdgeError, InvalidLocationError
from delivery_sim.map.graph import Graph
from delivery_sim.map.location import Location

LOC_K = Location("K", "Kho K", 0.0, 0.0)
LOC_A = Location("A", "Điểm A", 2.0, 4.0)
LOC_B = Location("B", "Điểm B", 5.0, 3.0)


@pytest.mark.parametrize(
    "bad_distance",
    [float("nan"), float("inf"), float("-inf"), 0.0, -2.5],
) # Chạy hàm 5 lần với 5 giá trị distance không hợp lệ.
def test_invalid_edge_distance(bad_distance: float) -> None:
    graph = Graph()
    graph.add_location(LOC_K) 
    graph.add_location(LOC_A)

    with pytest.raises(InvalidEdgeError):
        graph.add_edge("K", "A", bad_distance)


def test_add_edge_and_str() -> None:
    graph = Graph()
    graph.add_location(LOC_K)
    graph.add_location(LOC_A)
    graph.add_edge("K", "A", 4.5) # Tạo đồ thị gồm K, A và nối cạnh, trọng số 4.5.

    assert "K" in graph and LOC_K in graph
    assert graph.get_distance("K", "A") == 4.5
    assert str(graph) == "Graph(2 locations, 1 edges)"


@pytest.mark.parametrize(
    "bad_data",
    [
        {"id": "   ", "name": "Kho", "x": 0, "y": 0}, # id chỉ có dấu cách.
        {"id": "K", "name": "   ", "x": 0, "y": 0}, # name chỉ có dấu cách.
        {"id": None, "name": "Kho", "x": 0, "y": 0}, # id là None.
        {"id": "K", "name": "Kho", "x": "abc", "y": 0}, # Tọa độ sai.
    ], 
) # Chạy hàm 4 lần với 4 dict lỗi.
def test_invalid_location_dict(bad_data: dict[str, object]) -> None:
    with pytest.raises(InvalidLocationError):
        Location.from_dict(bad_data)


def test_location_total_ordering() -> None:
    assert LOC_A < LOC_B
    assert LOC_A <= LOC_B
    assert LOC_A <= Location("A", "Điểm A", 2.0, 0.0)
    assert LOC_B > LOC_A
    assert LOC_B >= LOC_A
    assert LOC_A.__lt__("A") is NotImplemented # Kiểm tra với kiểu không phải Location


def test_graph_add() -> None:
    first = Graph()
    first.add_location(LOC_K)
    first.add_location(LOC_A)
    first.add_edge("K", "A", 2.0)

    second = Graph()
    second.add_location(LOC_A)
    second.add_location(LOC_B)
    second.add_edge("A", "B", 3.0)

    merged = first + second # Gọi toán tử số học Graph.__add__

    assert len(merged) == 3
    assert merged.shortest_distance("K", "B") == 5.0
    assert len(first) == 2 and "B" not in first # Kiểm tra first không bị biến đổi.
    assert len(second) == 2 and "K" not in second # Kiểm tra second không bị biến đổi. 

    with pytest.raises(TypeError):
        _ = first + 1  # __add__ trả NotImplemented