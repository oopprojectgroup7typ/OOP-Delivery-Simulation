"""Một điểm trên bản đồ."""

from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Any

from delivery_sim.common.exceptions import InvalidLocationError


@dataclass(frozen=True, eq=False)
class Location:
    """Điểm bất biến. Tọa độ được tính bằng km"""

    id: str
    name: str
    x: float
    y: float

    def __post_init__(self) -> None:
        if not self.id:
            raise InvalidLocationError("Location id must not be empty")
        if not self.name:
            raise InvalidLocationError("Location name must not be empty")
        if not (math.isfinite(self.x) and math.isfinite(self.y)):
            raise InvalidLocationError("Coordinates must be finite numbers")

    def distance_to(self, other: Location) -> float:
        """Khoảng cách Euclid."""
        return math.hypot(self.x - other.x, self.y - other.y)

    def __eq__(self, other: object) -> bool:
        if not isinstance(other, Location):
            return NotImplemented
        return self.id == other.id

    def __hash__(self) -> int:
        return hash(self.id)

    def __lt__(self, other: Location) -> bool:
        return self.id < other.id

    def __str__(self) -> str:
        return f"{self.name} ({self.id}) at ({self.x}, {self.y})"

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> Location:
        """Xây dựng địa điểm từ 1 dict có keys là id, name, x, y"""
        try:
            return cls(
                id=str(data["id"]),
                name=str(data["name"]),
                x=float(data["x"]),
                y=float(data["y"]),
            )
        except KeyError as exc:
            raise InvalidLocationError(f"Missing field: {exc}") from exc

        except (TypeError, ValueError) as exc:
            raise InvalidLocationError(f"Invalid value: {exc}") from exc
