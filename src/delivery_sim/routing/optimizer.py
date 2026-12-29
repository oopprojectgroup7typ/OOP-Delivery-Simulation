"""Cải thiện lộ trình bằng thuật toán 2-opt."""

from .route import Route, Stop


class TwoOptOptimizer:
    """Tìm tuyến ngắn hơn mà vẫn giữ thứ tự lấy/giao, tải và khung giờ."""

    def reverse_segment(
        self, stops: tuple[Stop, ...], start: int, end: int
    ) -> tuple[Stop, ...]:
        """Đảo ngược đoạn điểm dừng trong khoảng [start, end)."""
        return stops[:start] + stops[start:end][::-1] + stops[end:]

    def improve(self, route: Route) -> Route:
        """Tìm một bước đảo đoạn đầu tiên làm giảm tổng quãng đường."""
        for i in range(len(route) - 1):
            for j in range(i + 2, len(route) + 1):
                stops = self.reverse_segment(route.stops, i, j)
                candidate = route.evaluate(stops)
                
                if candidate is not None and candidate.distance < route.distance - 1e-9:
                    return candidate
                
        return route

    def optimize(self, route: Route) -> Route:
        """Lặp cải thiện đến khi không còn đoạn nào rút ngắn được tuyến."""
        while True:
            improved = self.improve(route)
            
            if improved is route:
                return route
            
            route = improved
