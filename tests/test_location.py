import pytest

from delivery_sim.common.exceptions import InvalidLocationError
from delivery_sim.map.location import Location


@pytest.fixture
def a() -> Location:
    return Location("L01", "A", 0.0, 0.0)


def test_distance(a: Location) -> None:
    b = Location("L02", "B", 3.0, 4.0)
    assert a.distance_to(b) == 5.0


def test_equality_and_hash(a: Location) -> None:
    same_id = Location("L01", "Other", 9.0, 9.0)
    assert a == same_id
    assert hash(a) == hash(same_id)


def test_sorting() -> None:
    items = [Location("L02", "B", 0, 0), Location("L01", "A", 0, 0)]
    assert [loc.id for loc in sorted(items)] == ["L01", "L02"]


def test_from_dict() -> None:
    loc = Location.from_dict({"id": "L01", "name": "A", "x": 1, "y": 2})
    assert loc.x == 1.0


@pytest.mark.parametrize(
    "data",
    [
        {"id": "", "name": "A", "x": 0, "y": 0},
        {"id": "L01", "name": "", "x": 0, "y": 0},
        {"id": "L01", "name": "A", "x": float("nan"), "y": 0},
        {"id": "L01", "name": "A"},
        {"id": "L01", "name": "A", "x": "abc", "y": 0},
        {"id": "L01", "name": "A", "x": None, "y": 0}
    ],
)
def test_invalid_data(data: dict[str, object]) -> None:
    with pytest.raises(InvalidLocationError):
        Location.from_dict(data)