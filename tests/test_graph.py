import pytest

from delivery_sim.common.exceptions import (
    DuplicateIdError,
    InvalidEdgeError,
    InvalidLocationError,
    NoPathError,
)
from delivery_sim.map.graph import Graph
from delivery_sim.map.location import Location


@pytest.fixture
def base_graph() -> Graph:
    """Four locations, no edges."""
    g = Graph()
    g.add_location(Location("A", "A", 0.0, 0.0))
    g.add_location(Location("B", "B", 3.0, 0.0))
    g.add_location(Location("C", "C", 3.0, 4.0))
    g.add_location(Location("D", "D", 10.0, 10.0))
    return g


@pytest.fixture
def graph(base_graph: Graph) -> Graph:
    """A-B (3), B-C (4), A-C (10, overridden). D is isolated."""
    base_graph.add_edge("A", "B")
    base_graph.add_edge("B", "C")
    base_graph.add_edge("A", "C", 10.0)
    return base_graph


# ---------- add_location / get_location ----------


def test_add_duplicate_location(base_graph: Graph) -> None:
    with pytest.raises(DuplicateIdError):
        base_graph.add_location(Location("A", "Again", 1.0, 1.0))


def test_get_location(base_graph: Graph) -> None:
    assert base_graph.get_location("B").x == 3.0


def test_get_unknown_location(base_graph: Graph) -> None:
    with pytest.raises(InvalidLocationError):
        base_graph.get_location("Z")


# ---------- add_edge ----------


def test_edge_default_distance_is_euclid(graph: Graph) -> None:
    assert graph.get_distance("A", "B") == pytest.approx(3.0)
    assert graph.get_distance("B", "C") == pytest.approx(4.0)


def test_edge_distance_override(graph: Graph) -> None:
    assert graph.get_distance("A", "C") == pytest.approx(10.0)


def test_edge_is_undirected(graph: Graph) -> None:
    assert graph.get_distance("B", "A") == graph.get_distance("A", "B")


def test_edge_unknown_location(base_graph: Graph) -> None:
    with pytest.raises(InvalidLocationError):
        base_graph.add_edge("A", "Z")


def test_edge_to_self(base_graph: Graph) -> None:
    with pytest.raises(InvalidEdgeError):
        base_graph.add_edge("A", "A")


@pytest.mark.parametrize(
    "bad_distance",
    [0.0, -1.0, -2.5, float("nan"), float("inf"), float("-inf")],
)
def test_edge_non_positive_distance(base_graph: Graph, bad_distance: float) -> None:
    with pytest.raises(InvalidEdgeError):
        base_graph.add_edge("A", "B", bad_distance)


# ---------- get_neighbors / get_distance ----------


def test_get_neighbors(graph: Graph) -> None:
    neighbors = graph.get_neighbors("B")
    assert set(neighbors) == {"A", "C"}


def test_get_neighbors_returns_copy(graph: Graph) -> None:
    neighbors = graph.get_neighbors("A")
    neighbors["D"] = 99.0
    neighbors.pop("B")
    assert set(graph.get_neighbors("A")) == {"B", "C"}


def test_get_neighbors_unknown_location(graph: Graph) -> None:
    with pytest.raises(InvalidLocationError):
        graph.get_neighbors("Z")


def test_get_distance_without_edge(graph: Graph) -> None:
    with pytest.raises(InvalidEdgeError):
        graph.get_distance("A", "D")


# ---------- shortest_distance / shortest_path ----------


def test_shortest_distance_same_node(graph: Graph) -> None:
    assert graph.shortest_distance("A", "A") == 0.0


def test_shortest_distance_direct_edge(graph: Graph) -> None:
    assert graph.shortest_distance("A", "B") == pytest.approx(3.0)


def test_shortest_distance_prefers_detour(graph: Graph) -> None:
    # Direct A-C is 10, but A-B-C is 3 + 4 = 7.
    assert graph.shortest_distance("A", "C") == pytest.approx(7.0)


def test_shortest_distance_is_symmetric(graph: Graph) -> None:
    assert graph.shortest_distance("C", "A") == pytest.approx(
        graph.shortest_distance("A", "C")
    )


def test_shortest_distance_no_path(graph: Graph) -> None:
    with pytest.raises(NoPathError):
        graph.shortest_distance("A", "D")


@pytest.mark.parametrize(("a", "b"), [("Z", "A"), ("A", "Z")])
def test_shortest_distance_unknown_location(graph: Graph, a: str, b: str) -> None:
    with pytest.raises(InvalidLocationError):
        graph.shortest_distance(a, b)


def test_shortest_path(graph: Graph) -> None:
    assert graph.shortest_path("A", "C") == ["A", "B", "C"]


def test_shortest_path_same_node(graph: Graph) -> None:
    assert graph.shortest_path("A", "A") == ["A"]


def test_shortest_path_no_path(graph: Graph) -> None:
    with pytest.raises(NoPathError):
        graph.shortest_path("A", "D")


# ---------- remove_edge / special methods ----------


def test_remove_edge(graph: Graph) -> None:
    graph.remove_edge("A", "C")
    assert "C" not in graph.get_neighbors("A")
    assert "A" not in graph.get_neighbors("C")
    assert graph.shortest_distance("A", "C") == pytest.approx(7.0)


def test_remove_missing_edge(graph: Graph) -> None:
    with pytest.raises(InvalidEdgeError):
        graph.remove_edge("A", "D")


def test_len_and_contains(graph: Graph) -> None:
    assert len(graph) == 4
    assert "A" in graph
    assert "Z" not in graph
    assert str(graph) == "Graph(4 locations, 3 edges)"


def test_iter_yields_locations(graph: Graph) -> None:
    assert sorted(loc.id for loc in graph) == ["A", "B", "C", "D"]


def test_contains_location(graph: Graph) -> None:
    assert graph.get_location("A") in graph


def test_graph_add() -> None:
    loc_k = Location("K", "Kho K", 0.0, 0.0)
    loc_a = Location("A", "Điểm A", 2.0, 4.0)
    loc_b = Location("B", "Điểm B", 5.0, 3.0)

    first = Graph()
    first.add_location(loc_k)
    first.add_location(loc_a)
    first.add_edge("K", "A", 2.0)

    second = Graph()
    second.add_location(loc_a)
    second.add_location(loc_b)
    second.add_edge("A", "B", 3.0)

    merged = first + second

    assert len(merged) == 3
    assert merged.shortest_distance("K", "B") == 5.0
    assert len(first) == 2 and "B" not in first
    assert len(second) == 2 and "K" not in second

    with pytest.raises(TypeError):
        _ = first + 1


def test_location_total_ordering() -> None:
    loc_a = Location("A", "Điểm A", 2.0, 4.0)
    loc_b = Location("B", "Điểm B", 5.0, 3.0)
    assert loc_a < loc_b
    assert loc_a <= loc_b
    assert loc_a <= Location("A", "Điểm A", 2.0, 0.0)
    assert loc_b > loc_a
    assert loc_b >= loc_a
    assert loc_a.__lt__("A") is NotImplemented
