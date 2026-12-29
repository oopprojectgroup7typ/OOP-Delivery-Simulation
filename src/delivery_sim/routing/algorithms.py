"""Hai cách lập tuyến có chung giao diện RoutePlanner."""

from ..logistics.order import Order
from .route import Route, Stop


class NearestNeighbor:
    """Chọn điểm gần nhất trong các điểm tiếp theo còn hợp lệ."""

    def find_nearest(
        self, route: Route, pending: list[tuple[Stop, ...]]
    ) -> tuple[int, Route] | None:
        best = None
        best_distance = float("inf")

        for index, group in enumerate(pending):
            # Chỉ được xét điểm đầu của nhóm để tránh giao trước khi lấy.
            candidate = route.evaluate(route.stops + (group[0],), partial=True)

            if candidate is not None and candidate.distance < best_distance:
                best = (index, candidate)
                best_distance = candidate.distance
        return best

    def plan_route(self, route: Route, orders: tuple[Order, ...]) -> Route | None:
        current, pending = route.split(orders)

        if current is None:
            return None
        
        while pending:
            best = self.find_nearest(current, pending)
            if best is None:
                return None
            
            index, current = best
            if len(pending[index]) == 1:
                pending.pop(index)
            else:
                pending[index] = pending[index][1:]
        
        return current


class CheapestInsertion:
    """Mỗi lần chọn cách chèn một đơn làm tăng tổng km ít nhất."""

    def insertions(
        self, stops: tuple[Stop, ...], group: tuple[Stop, ...], first: int
    ) -> list[tuple[Stop, ...]]:
        """Giữ phần lấy ở kho. Luôn chèn điểm giao sau điểm lấy."""
        choices: list[tuple[Stop, ...]] = []
        for i in range(first, len(stops) + 1):
            candidate = stops[:i] + (group[0],) + stops[i:]

            if len(group) == 1:
                choices.append(candidate)
            else:
                for j in range(i + 1, len(candidate) + 1):
                    choices.append(candidate[:j] + (group[1],) + candidate[j:])
        
        return choices

    def find_best_insertion(
        self, route: Route, pending: list[tuple[Stop, ...]], first: int
    ) -> tuple[int, Route] | None:
        best = None
        best_distance = float("inf")

        for index, group in enumerate(pending):
            for stops in self.insertions(route.stops, group, first):
                candidate = route.evaluate(stops, partial=True)

                if candidate is not None and candidate.distance < best_distance:
                    best = (index, candidate)
                    best_distance = candidate.distance
        
        return best

    def plan_route(self, route: Route, orders: tuple[Order, ...]) -> Route | None:
        current, pending = route.split(orders)
        if current is None:
            return None
        
        first = len(current)

        while pending:
            best = self.find_best_insertion(current, pending, first)
            if best is None:
                return None
            
            index, current = best
            pending.pop(index)

        return current
