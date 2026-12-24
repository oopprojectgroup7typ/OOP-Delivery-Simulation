from __future__ import annotations

import heapq
from collections.abc import Iterator
import math

from delivery_sim.common.exceptions import (
    DuplicateIdError,
    InvalidEdgeError,
    InvalidLocationError,
    NoPathError,
)
from delivery_sim.map.location import Location


class Graph:
    def __init__(self) -> None:
        self._locations: dict[str, Location] = {}
        self._adjacency: dict[str, dict[str, float]] = {}

    def __len__(self) -> int:
        return len(self._locations)

    def __contains__(self, loc_id: str) -> bool:
    
        """Kiểm tra theo ID hoặc theo đối tượng Location."""
        if isinstance(loc_id, Location):
            loc_id = loc_id.id
        return loc_id in self._locations


    def __iter__(self) -> Iterator[Location]:
        for loc_id in self._locations:

        #Lấy location theo ID
            location = self._locations[loc_id]

            #trả về từng location
            yield location


    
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
        #a, b là id của 2 địa điểm
        self._validate_location(a)
        self._validate_location(b)

        #2 id giống nhau thì k nối được
        if a == b: 
            raise InvalidEdgeError("Same location, cannot add edge")
        
        if distance is None:
            loc_a = self._locations[a]
            loc_b = self._locations[b]

            distance = loc_a.distance_to(loc_b)


        if not math.isfinite(distance) or distance <= 0:
            raise InvalidEdgeError("Distance must be positive")

        #lưu cạnh vào ds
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
        dist: dict[str, float] = {a: 0.0}
        prev: dict[str, str] = {}
        heap: list[tuple[float, str]] = [(0.0, a)]


        self._validate_location(a)
        self._validate_location(b)

        if a == b:
            return 0.0, [a]



        while heap:
            current_dist, u = heapq.heappop(heap)

            if current_dist > dist[u]:
                continue

            #Tới đích: xây lại đường đi 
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
        """Khoảng cách ngắn nhất từ 2 điểm"""
        distance, _ = self._dijkstra(a, b)
        return distance

    def shortest_path(self, a: str, b: str) -> list[str]:
        """Đường đi ngắn nhất từ 2 điểm"""
        _, path = self._dijkstra(a, b)
        return path

    def remove_edge(self, a: str, b: str) -> None:
        self._validate_location(a)
        self._validate_location(b)


        if b not in self._adjacency[a]:
            raise InvalidEdgeError("No edge")

        #xóa 2 chiều
        del self._adjacency[a][b]

        #Trường hợp xóa a -> c mà vẫn còn c -> a (ví dụ v)
        if a != b:
            del self._adjacency[b][a]
    

        