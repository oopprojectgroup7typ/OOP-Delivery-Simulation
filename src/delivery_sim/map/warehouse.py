"""Kho hàng."""

from __future__ import annotations

import math
from collections.abc import Mapping
from typing import Any

from delivery_sim.common.exceptions import (
    InvalidLocationError,
    MapDataError,
)
from delivery_sim.map.location import Location


class Warehouse:
    """Kho đặt tại một Location, có bán kính phục vụ (km)."""

    def __init__(
        self,
        warehouse_id: str,
        location: Location,
        service_radius_km: float,
        available: bool = True,
    ) -> None:
        if warehouse_id == "" or not warehouse_id.strip():
            raise MapDataError("Warehouse id must not be empty")

        self._warehouse_id = warehouse_id
        self._location = location
        self.service_radius_km = service_radius_km  # gắn thông qua setter để validate
        self._available = available

    @property
    def service_radius_km(self) -> float:
        return self._service_radius_km

    @service_radius_km.setter
    def service_radius_km(self, value: float) -> None:

        if value <= 0 or not math.isfinite(value):
            raise MapDataError("Service radius must be finite and positive")

        self._service_radius_km = value

    @property
    def location_id(self) -> str:
        return self._location.id

    def get_location(self) -> Location:
        return self._location

    def is_available(self) -> bool:
        return self._available

    def can_serve(self, destination: Location) -> bool:
        if (
            self.is_available()
            and self._location.distance_to(destination) <= self.service_radius_km
        ):
            return True
        return False

    @classmethod
    def from_dict(
        cls, data: dict[str, Any], locations: Mapping[str, Location]
    ) -> Warehouse:
        try:
            location_id = data["location_id"]
            warehouse_id = data["warehouse_id"]
            radius = data["service_radius_km"]
        except KeyError as exc:
            raise MapDataError(f"Missing warehouse field: {exc}") from exc

        try:
            location = locations[str(location_id)]
        except KeyError as exc:
            raise InvalidLocationError(f"Unknown location: {location_id}") from exc

        available = data.get("available", True)
        if not isinstance(available, bool):
            raise MapDataError("available must be true or false")

        try:
            return cls(str(warehouse_id), location, float(radius), available)
        except (TypeError, ValueError) as exc:
            raise MapDataError(f"Invalid warehouse value: {exc}") from exc

    @property
    def warehouse_id(self) -> str:
        return self._warehouse_id

    def __str__(self) -> str:
        status = "open" if self.is_available() else "closed"
        return f"Warehouse {self._warehouse_id} at {self._location.name} ({status})"
