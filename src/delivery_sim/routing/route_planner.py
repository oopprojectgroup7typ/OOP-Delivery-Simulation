"""Giao diện chung cho các thuật toán lập tuyến."""

from typing import Protocol

from ..logistics.order import Order
from .route import Route


class RoutePlanner(Protocol):
    """Lập kế hoạch mà không thay đổi tuyến ban đầu, xe hoặc đơn hàng."""

    def plan_route(self, route: Route, orders: tuple[Order, ...]) -> Route | None:
        """Trả về tuyến phục vụ đủ các đơn hoặc None nếu không tìm được tuyến."""
        pass
