"""Quản lý một bản đồ và các kho."""

from __future__ import annotations

from delivery_sim.common.exceptions import (
    DuplicateIdError,
    MapDataError,
    NoPathError,
)
from delivery_sim.map.graph import Graph
from delivery_sim.map.location import Location
from delivery_sim.map.warehouse import Warehouse


class MapManager:
    """API chung về bản đồ cho các module khác."""

    def __init__(self) -> None:
        self._graph = Graph()
        self._warehouses: dict[str, Warehouse] = {}

    def add_location(self, location: Location) -> None:
        self._graph.add_location(location)

    def add_warehouse(self, warehouse: Warehouse) -> None:
        warehouse_id = warehouse.warehouse_id
        if warehouse_id in self._warehouses:
            raise DuplicateIdError("Đã tồn tại kho với id này")

        self._graph.get_location(warehouse.location_id)
        self._warehouses[warehouse_id] = warehouse

    def get_warehouse(self, warehouse_id: str) -> Warehouse:
        if warehouse_id not in self._warehouses:
            raise MapDataError(f"Không tìm thấy kho với id {warehouse_id}")
        return self._warehouses[warehouse_id]

    def get_warehouses(self) -> list[Warehouse]:
        """Lấy danh sách các kho hiện có"""
        return list(self._warehouses.values())

    def get_nearest_warehouse(self, destination_id: str) -> Warehouse:
        destination = self._graph.get_location(destination_id)
        candidates: list[tuple[Warehouse, float]] = []
        for warehouse in self._warehouses.values():
            if not warehouse.can_serve(destination):
                continue
            try:
                distance = self._graph.shortest_distance(
                    warehouse.location_id,
                    destination_id,
                )
            except NoPathError:
                continue

            candidates.append((warehouse, distance))

        if not candidates:
            raise NoPathError(f"No warehouse can serve: {destination_id}")

        nearest, _distance = min(candidates, key=lambda item: item[1])
        return nearest

    def get_graph(self) -> Graph:
        return self._graph

    def __repr__(self) -> str:
        warehouse_ids = list(self._warehouses.keys())
        return f"MapManager(graph={self._graph}, warehouses={warehouse_ids})"
