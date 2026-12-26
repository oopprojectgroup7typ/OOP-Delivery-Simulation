"""Đồ thị vô hướng có trọng số biểu diễn bản đồ giao hàng."""

from __future__ import annotations

import heapq
import math
from collections.abc import Iterator

from delivery_sim.common.exceptions import (
    DuplicateIdError,
    InvalidEdgeError,
    InvalidLocationError,
    NoPathError,
)
from delivery_sim.map.location import Location


class Graph:
    """Quản lý các địa điểm và cạnh nối giữa chúng trên bản đồ."""

    def __init__(self) -> None:
        self._locations: dict[str, Location] = {}
        self._adjacency: dict[str, dict[str, float]] = {}

    def __len__(self) -> int:
        return len(self._locations)

    def __contains__(self, loc_id: object) -> bool:
        """Kiểm tra theo ID hoặc theo đối tượng Location."""
        if isinstance(loc_id, Location):
            return loc_id.id in self._locations
        return loc_id in self._locations

    def __iter__(self) -> Iterator[Location]:
        for loc_id in self._locations:
            yield self._locations[loc_id]

    def __str__(self) -> str:
        edge_count = sum(len(neighbors) for neighbors in self._adjacency.values()) // 2
        return f"Graph({len(self._locations)} locations, {edge_count} edges)"

    def __add__(self, other: object) -> Graph:
        """Gộp hai đồ thị thành một đồ thị mới mà không làm thay đổi đồ thị gốc."""
        if not isinstance(other, Graph):
            return NotImplemented

        merged = Graph()
        for loc in self:
            merged.add_location(loc)

        for loc in other:
            if loc.id not in merged:
                merged.add_location(loc)
            else:
                existing = merged.get_location(loc.id)
                if (existing.name, existing.x, existing.y) != (loc.name, loc.x, loc.y):
                    raise DuplicateIdError(loc.id)

        for source in (self, other):
            for a, neighbors in source._adjacency.items():
                for b, dist in neighbors.items():
                    if a < b:
                        merged.add_edge(a, b, dist)

        return merged

    def add_location(self, location: Location) -> None:
        loc_id = location.id
        if loc_id in self._locations:
            raise DuplicateIdError(loc_id)
        self._locations[loc_id] = location
        self._adjacency[loc_id] = {}

    def _validate_location(self, loc_id: str) -> None:
        if loc_id not in self._locations:
            raise InvalidLocationError(loc_id)

    def add_edge(self, a: str, b: str, distance: float | None = None) -> None:
        self._validate_location(a)
        self._validate_location(b)

        if a == b:
            raise InvalidEdgeError("Same location, cannot add edge")

        if distance is None:
            distance = self._locations[a].distance_to(self._locations[b])

        if not math.isfinite(distance) or distance <= 0:
            raise InvalidEdgeError("Distance must be positive")

        self._adjacency[a][b] = distance
        self._adjacency[b][a] = distance

    def get_location(self, loc_id: str) -> Location:
        self._validate_location(loc_id)
        return self._locations[loc_id]

    def get_neighbors(self, loc_id: str) -> dict[str, float]:
        self._validate_location(loc_id)
        return dict(self._adjacency[loc_id])

    def get_distance(self, a: str, b: str) -> float:
        self._validate_location(a)
        self._validate_location(b)
        if b not in self._adjacency[a]:
            raise InvalidEdgeError("No edge")
        return self._adjacency[a][b]

    def _dijkstra(self, a: str, b: str) -> tuple[float, list[str]]:
        self._validate_location(a)
        self._validate_location(b)

        if a == b:
            return 0.0, [a]

        dist: dict[str, float] = {a: 0.0}
        prev: dict[str, str] = {}
        heap: list[tuple[float, str]] = [(0.0, a)]

        while heap:
            current_dist, u = heapq.heappop(heap)

            if current_dist > dist[u]:
                continue

            if u == b:
                path: list[str] = [b]
                while path[-1] != a:
                    path.append(prev[path[-1]])
                path.reverse()
                return current_dist, path

            for v, weight in self._adjacency[u].items():
                new_dist = current_dist + weight
                if new_dist < dist.get(v, float("inf")):
                    dist[v] = new_dist
                    prev[v] = u
                    heapq.heappush(heap, (new_dist, v))

        raise NoPathError(f"No path from {a} to {b}")

    def shortest_distance(self, a: str, b: str) -> float:
        """Khoảng cách ngắn nhất giữa hai địa điểm."""
        distance, _ = self._dijkstra(a, b)
        return distance

    def shortest_path(self, a: str, b: str) -> list[str]:
        """Đường đi ngắn nhất giữa hai địa điểm."""
        _, path = self._dijkstra(a, b)
        return path

    def remove_edge(self, a: str, b: str) -> None:
        self._validate_location(a)
        self._validate_location(b)

        if b not in self._adjacency[a]:
            raise InvalidEdgeError("No edge")

        del self._adjacency[a][b]
        del self._adjacency[b][a]
