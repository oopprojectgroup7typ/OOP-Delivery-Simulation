"""Tổng hợp thống kê quãng đường, chi phí, đơn hàng và hiệu suất xe."""

from collections.abc import Iterable
from math import isfinite
from typing import Any

from delivery_sim.common.exceptions import SimulationError
from delivery_sim.common.mixins import ReprMixin
from delivery_sim.logistics.dispatcher import Assignment
from delivery_sim.logistics.order import Order
from delivery_sim.logistics.vehicle import Vehicle


class SimulationStatistics(ReprMixin):
    """Tính toán các chỉ số thống kê từ kết quả điều phối và mô phỏng."""

    def __init__(
        self,
        assignments: Iterable[Assignment],
        orders: Iterable[Order],
        vehicles: Iterable[Vehicle],
        end_time: float = 0.0,
    ) -> None:
        if not isfinite(end_time) or end_time < 0:
            raise SimulationError("Thời điểm kết thúc phải là số hữu hạn không âm.")

        self._assignments: tuple[Assignment, ...] = tuple(assignments)
        self._orders: tuple[Order, ...] = tuple(orders)
        self._vehicles: tuple[Vehicle, ...] = tuple(vehicles)
        self._end_time: float = end_time

    @property
    def end_time(self) -> float:
        """Thời điểm kết thúc mô phỏng (phút)."""
        return self._end_time

    def calculate_total_distance(self) -> float:
        """Tổng quãng đường (km) của tất cả các chuyến đã phân công."""
        return sum(plan.route.distance for plan in self._assignments)

    def calculate_total_cost(self) -> float:
        """Tổng chi phí vận chuyển (VND) của tất cả các chuyến."""
        return sum(plan.cost for plan in self._assignments)

    def count_delivered_orders(self) -> int:
        """Số đơn hàng đã giao thành công."""
        return sum(1 for order in self._orders if order.is_delivered())

    def count_late_orders(self) -> int:
        """Số đơn hàng bị trễ hạn tại thời điểm giao hoặc thời điểm kết thúc."""
        return sum(1 for order in self._orders if order.is_late(self._end_time))

    def count_unassigned_orders(self) -> int:
        """Số đơn hàng chưa được gán vào bất kỳ chuyến nào."""
        assigned_ids = {
            order.order_id for plan in self._assignments for order in plan.orders
        }
        return sum(1 for order in self._orders if order.order_id not in assigned_ids)

    def get_vehicle_statistics(self) -> list[dict[str, Any]]:
        """Thống kê số chuyến, số đơn, quãng đường và chi phí theo từng xe."""
        by_vehicle: dict[str, dict[str, Any]] = {}
        for vehicle in self._vehicles:
            by_vehicle[vehicle.vehicle_id] = {
                "vehicle_id": vehicle.vehicle_id,
                "kind": vehicle.kind(),
                "trips": 0,
                "orders_count": 0,
                "distance_km": 0.0,
                "cost_vnd": 0.0,
            }

        for plan in self._assignments:
            vid = plan.vehicle.vehicle_id
            if vid not in by_vehicle:
                by_vehicle[vid] = {
                    "vehicle_id": vid,
                    "kind": plan.vehicle.kind(),
                    "trips": 0,
                    "orders_count": 0,
                    "distance_km": 0.0,
                    "cost_vnd": 0.0,
                }
            entry = by_vehicle[vid]
            entry["trips"] += 1
            entry["orders_count"] += len(plan.orders)
            entry["distance_km"] += plan.route.distance
            entry["cost_vnd"] += plan.cost

        result: list[dict[str, Any]] = []
        for vid in sorted(by_vehicle):
            entry = by_vehicle[vid]
            result.append(
                {
                    "vehicle_id": entry["vehicle_id"],
                    "kind": entry["kind"],
                    "trips": entry["trips"],
                    "orders_count": entry["orders_count"],
                    "distance_km": round(float(entry["distance_km"]), 2),
                    "cost_vnd": round(float(entry["cost_vnd"]), 2),
                }
            )
        return result

    def generate_summary(self) -> dict[str, Any]:
        """Tạo từ điển tóm tắt chuẩn để truyền cho Report và ConsoleApp."""
        return {
            "end_time_min": self._end_time,
            "total_distance_km": round(self.calculate_total_distance(), 2),
            "total_cost_vnd": round(self.calculate_total_cost(), 2),
            "total_orders": len(self._orders),
            "delivered_orders": self.count_delivered_orders(),
            "late_orders": self.count_late_orders(),
            "unassigned_orders": self.count_unassigned_orders(),
            "vehicles": self.get_vehicle_statistics(),
        }

    def __str__(self) -> str:
        return (
            f"Thống kê: {self.count_delivered_orders()}/{len(self._orders)} đơn giao, "
            f"{self.count_late_orders()} trễ, "
            f"{self.calculate_total_distance():.2f} km, "
            f"{self.calculate_total_cost():,.0f} VND"
        )
