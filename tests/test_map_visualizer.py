



from collections.abc import Iterator
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

import matplotlib.pyplot as plt
import pytest

from delivery_sim.logistics.vehicle import Drone, Motorbike
from delivery_sim.map.location import Location
from delivery_sim.map.map_manager import MapManager
from delivery_sim.map.warehouse import Warehouse
from delivery_sim.visualization.map_visualizer import MapVisualizer

A = Location("A", "Điểm A", 0.0, 0.0)
B = Location("B", "Điểm B", 3.0, 0.0)
C = Location("C", "Điểm C", 3.0, 4.0)


@pytest.fixture(autouse=True)
def no_window() -> Iterator[None]:
    """Dùng backend không cửa sổ và đóng hình sau mỗi test."""
    plt.switch_backend("Agg")
    yield
    plt.close("all")


@pytest.fixture
def visualizer() -> MapVisualizer:
    """A-B-C, kho W1 mở ở A, kho W2 đóng ở C."""
    manager = MapManager()
    for location in (A, B, C):
        manager.add_location(location)
    manager.get_graph().add_edge("A", "B")
    manager.get_graph().add_edge("B", "C")
    manager.add_warehouse(Warehouse("W1", A, 10.0))
    manager.add_warehouse(Warehouse("W2", C, 10.0, available=False))
    return MapVisualizer(manager)


def test_draw_map_content(visualizer: MapVisualizer) -> None:
    visualizer.draw_map()
    axes = visualizer._axes

    assert len(axes.lines) == 2  # mỗi cạnh vẽ một lần
    assert sorted(text.get_text() for text in axes.texts) == ["A", "B", "C"]
    labels = axes.get_legend_handles_labels()[1]
    assert {"Địa điểm", "Kho mở", "Kho đóng"} <= set(labels)


def test_draw_map_twice_does_not_duplicate(visualizer: MapVisualizer) -> None:
    visualizer.draw_map()
    visualizer.draw_map()
    assert len(visualizer._axes.lines) == 2


def test_save_creates_png(visualizer: MapVisualizer, tmp_path: Path) -> None:
    path = tmp_path / "map.png"
    visualizer.draw_map()
    visualizer.save(path)
    assert path.stat().st_size > 0


@pytest.mark.parametrize(
    ("straight", "xs", "ys"),
    [
        (False, [0.0, 3.0, 3.0], [0.0, 0.0, 4.0]),  # đi qua B
        (True, [0.0, 3.0], [0.0, 4.0]),  # drone bay thẳng
    ],
)
def test_draw_one_path(
    visualizer: MapVisualizer,
    straight: bool,
    xs: list[float],
    ys: list[float],
) -> None:
    visualizer._draw_one_path(["A", "C"], "xe", straight=straight)
    line = visualizer._axes.lines[-1]

    assert list(line.get_xdata()) == xs
    assert list(line.get_ydata()) == ys


@pytest.mark.parametrize(
    ("vehicle", "xs"),
    [
        (Motorbike("M1", A), [0.0, 3.0, 3.0]),  # A -> B -> C
        (Drone("D1", A), [0.0, 0.0, 3.0]),  # start, kho, C
    ],
)
def test_draw_routes(
    visualizer: MapVisualizer, vehicle: Drone | Motorbike, xs: list[float]
) -> None:
    # Assignment giả: chỉ có những thuộc tính mà draw_routes dùng
    stop = SimpleNamespace(location=C, action="delivery")
    route = FakeRoute(start=A, depot=A, stops=[stop])
    assignment = SimpleNamespace(route=route, vehicle=vehicle)

    visualizer.draw_routes([assignment])

    lines = {line.get_label(): line for line in visualizer._axes.lines}
    assert list(lines[vehicle.vehicle_id].get_xdata()) == xs


def test_show_calls_pyplot(visualizer: MapVisualizer) -> None:
    with patch.object(plt, "show") as fake_show:
        visualizer.show()
    fake_show.assert_called_once()


def test_repr(visualizer: MapVisualizer) -> None:
    assert repr(visualizer).startswith("MapVisualizer(")


class FakeRoute(SimpleNamespace):
    """Route giả, duyệt được bằng vòng for như Route thật."""

    def __iter__(self) -> Iterator[SimpleNamespace]:
        return iter(self.stops)