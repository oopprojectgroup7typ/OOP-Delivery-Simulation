"""Đọc, kiểm tra và ghi cấu hình bản đồ bằng JSON."""

import math
from pathlib import Path
from typing import Any

from delivery_sim.common.exceptions import (
    DuplicateIdError,
    InvalidEdgeError,
    MapDataError,
)
from delivery_sim.common.storage import JSONStorage
from delivery_sim.map.location import Location
from delivery_sim.map.map_manager import MapManager
from delivery_sim.map.warehouse import Warehouse


class MapLoader:
    """Chuyển đổi qua lại giữa file JSON và MapManager."""

    REQUIRED_KEYS: tuple[str, ...] = (
        "distance_unit",
        "locations",
        "edges",
        "warehouses",
    )

    def __str__(self) -> str:
        return "MapLoader(JSON)"

    # ---------- API công khai ----------

    def load(self, path: str | Path) -> MapManager:
        """File -> dict -> MapManager."""
        with JSONStorage(path) as storage:
            data = storage.read()
        return self.from_dict(data)

    def from_dict(self, data: dict[str, Any]) -> MapManager:
        """Kiểm tra dữ liệu rồi tạo MapManager."""
        self.validate(data)
        manager = MapManager()
        locations: dict[str, Location] = {}

        # Thứ tự bắt buộc: địa điểm -> cạnh -> kho
        for item in data["locations"]:
            location = Location.from_dict(item)
            manager.add_location(location)
            locations[location.id] = location

        graph = manager.get_graph()
        for item in data["edges"]:
            # Thiếu distance thì Graph tự tính theo Euclid
            graph.add_edge(item["from"], item["to"], item.get("distance"))

        for item in data["warehouses"]:
            manager.add_warehouse(Warehouse.from_dict(item, locations))

        return manager

    def validate(self, data: dict[str, Any]) -> None:
        """Kiểm tra toàn bộ cấu trúc trước khi tạo đối tượng."""
        self._require(data, self.REQUIRED_KEYS, "map")

        if data["distance_unit"] != "km":
            raise MapDataError("Đơn vị khoảng cách phải là km")

        location_ids = self._validate_locations(data["locations"])
        self._validate_edges(data["edges"], location_ids)
        self._validate_warehouses(data["warehouses"], location_ids)

    def save(self, manager: MapManager, path: str | Path) -> None:
        """MapManager -> dict -> file."""
        graph = manager.get_graph()

        locations = [
            {"id": loc.id, "name": loc.name, "x": loc.x, "y": loc.y}
            for loc in graph
        ]

        edges: list[dict[str, str | float]] = []
        for location in graph:
            for neighbor_id, distance in graph.get_neighbors(location.id).items():
                # Đồ thị vô hướng nên mỗi cạnh chỉ ghi một lần
                if location.id >= neighbor_id:
                    continue

                edge: dict[str, str | float] = {
                    "from": location.id,
                    "to": neighbor_id,
                }
                # Chỉ ghi distance khi khác khoảng cách Euclid
                euclid = location.distance_to(graph.get_location(neighbor_id))
                if not math.isclose(distance, euclid):
                    edge["distance"] = distance
                edges.append(edge)

        warehouses = [
            {
                "warehouse_id": wh.warehouse_id,
                "location_id": wh.location_id,
                "service_radius_km": wh.service_radius_km,
                "available": wh.is_available(),
            }
            for wh in manager.get_warehouses()
        ]

        with JSONStorage(path) as storage:
            storage.write(
                {
                    "distance_unit": "km",
                    "locations": locations,
                    "edges": edges,
                    "warehouses": warehouses,
                }
            )

    @staticmethod
    def _require(
        item: object, keys: tuple[str, ...], where: str
    ) -> dict[str, Any]:
        """Kiểm tra item là object và đủ trường."""
        if not isinstance(item, dict):
            raise MapDataError(f"{where}: phải là object")

        missing = [key for key in keys if key not in item]
        if missing:
            raise MapDataError(f"{where}: thiếu trường {', '.join(missing)}")
        return item

    @staticmethod
    def _is_positive_number(value: object) -> bool:
        """Số hữu hạn lớn hơn 0 (không nhận bool)."""
        return (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
            and value > 0
        )

    def _validate_locations(self, items: object) -> set[str]:
        """Trả về tập ID hợp lệ."""
        if not isinstance(items, list):
            raise MapDataError("locations phải là list")

        location_ids: set[str] = set()
        for index, raw in enumerate(items):
            # Tên và tọa độ do Location tự kiểm tra
            item = self._require(
                raw, ("id", "name", "x", "y"), f"locations[{index}]"
            )
            location_id = item["id"]

            if not isinstance(location_id, str):
                raise MapDataError("Location ID phải là chuỗi")
            if location_id in location_ids:
                raise DuplicateIdError(f"Location ID bị trùng: {location_id}")
            location_ids.add(location_id)

        return location_ids

    def _validate_edges(self, items: object, location_ids: set[str]) -> None:
        if not isinstance(items, list):
            raise MapDataError("edges phải là list")

        # frozenset để coi A-B và B-A là cùng một cạnh
        seen_edges: set[frozenset[str]] = set()
        for index, raw in enumerate(items):
            item = self._require(raw, ("from", "to"), f"edges[{index}]")
            a, b = item["from"], item["to"]

            if not isinstance(a, str) or not isinstance(b, str):
                raise InvalidEdgeError("ID hai đầu cạnh phải là chuỗi")
            if a not in location_ids or b not in location_ids:
                raise InvalidEdgeError("Cạnh chứa điểm không tồn tại")
            if a == b:
                raise InvalidEdgeError("Cạnh không được nối một điểm với chính nó")

            edge = frozenset({a, b})
            if edge in seen_edges:
                raise InvalidEdgeError(f"Cạnh bị trùng: {a} - {b}")
            seen_edges.add(edge)

            if "distance" in item and not self._is_positive_number(item["distance"]):
                raise InvalidEdgeError("Distance phải là số dương, hữu hạn")

    def _validate_warehouses(self, items: object, location_ids: set[str]) -> None:
        if not isinstance(items, list):
            raise MapDataError("warehouses phải là list")

        warehouse_ids: set[str] = set()
        for index, raw in enumerate(items):
            item = self._require(
                raw,
                ("warehouse_id", "location_id", "service_radius_km"),
                f"warehouses[{index}]",
            )
            warehouse_id = item["warehouse_id"]
            location_id = item["location_id"]

            if not isinstance(warehouse_id, str):
                raise MapDataError("Warehouse ID phải là chuỗi")
            
            if warehouse_id in warehouse_ids:
                raise DuplicateIdError(f"Warehouse ID bị trùng: {warehouse_id}")
            warehouse_ids.add(warehouse_id)

            if not isinstance(location_id, str) or location_id not in location_ids:
                raise MapDataError("Kho tham chiếu Location không tồn tại")
            
            if not self._is_positive_number(item["service_radius_km"]):
                raise MapDataError("Service radius phải lớn hơn 0")
            
            # available không bắt buộc, giống Warehouse.from_dict
            if not isinstance(item.get("available", True), bool):
                raise MapDataError("available phải là true hoặc false")