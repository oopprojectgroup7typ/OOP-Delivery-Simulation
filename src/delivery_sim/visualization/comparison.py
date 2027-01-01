"""So sánh các thuật toán định tuyến và vẽ biểu đồ bằng matplotlib."""

import time
from collections.abc import Iterable, Sequence
from dataclasses import dataclass
from pathlib import Path

from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from delivery_sim.common.exceptions import DispatchError
from delivery_sim.logistics.dispatcher import Dispatcher, MapManager
from delivery_sim.logistics.order import Order
from delivery_sim.logistics.vehicle import Vehicle
from delivery_sim.routing.algorithms import CheapestInsertion, NearestNeighbor
from delivery_sim.routing.route_planner import RoutePlanner


@dataclass(frozen=True)
class ComparisonResult:
    """Kết quả chạy thử một cấu hình thuật toán trên cùng tập đơn và xe."""

    name: str
    assigned_orders: int
    unassigned_orders: int
    vehicles_used: int
    total_distance_km: float
    total_cost_vnd: float
    execution_time_ms: float


class AlgorithmComparison:
    """Chạy so sánh NearestNeighbor và CheapestInsertion (có/không 2-opt)."""

    def __init__(self, manager: MapManager) -> None:
        self._manager = manager

    def run_comparison(
        self,
        orders: Iterable[Order],
        vehicles: Iterable[Vehicle],
        now: float = 0.0,
    ) -> list[ComparisonResult]:
        """Chạy cả 4 cấu hình ở chế độ xem trước (không đổi trạng thái đơn/xe)."""
        batch = tuple(orders)
        fleet = tuple(vehicles)

        configs: list[tuple[str, RoutePlanner, bool]] = [
            ("NearestNeighbor", NearestNeighbor(), False),
            ("NearestNeighbor + 2-opt", NearestNeighbor(), True),
            ("CheapestInsertion", CheapestInsertion(), False),
            ("CheapestInsertion + 2-opt", CheapestInsertion(), True),
        ]

        results: list[ComparisonResult] = []
        for name, planner, optimize in configs:
            dispatcher = Dispatcher(self._manager, planner, optimize=optimize)
            start = time.perf_counter()
            plans, unassigned = dispatcher.assign_orders(batch, fleet, now)
            elapsed_ms = (time.perf_counter() - start) * 1000.0

            total_distance = sum(plan.route.distance for plan in plans)
            total_cost = sum(plan.cost for plan in plans)
            results.append(
                ComparisonResult(
                    name=name,
                    assigned_orders=len(batch) - len(unassigned),
                    unassigned_orders=len(unassigned),
                    vehicles_used=len(plans),
                    total_distance_km=round(total_distance, 2),
                    total_cost_vnd=round(total_cost, 2),
                    execution_time_ms=round(elapsed_ms, 3),
                )
            )
        return results

    @staticmethod
    def compare_distance(results: Sequence[ComparisonResult]) -> dict[str, float]:
        """Trả về từ điển tên cấu hình -> tổng quãng đường (km)."""
        return {item.name: item.total_distance_km for item in results}

    @staticmethod
    def compare_cost(results: Sequence[ComparisonResult]) -> dict[str, float]:
        """Trả về từ điển tên cấu hình -> tổng chi phí (VND)."""
        return {item.name: item.total_cost_vnd for item in results}

    @staticmethod
    def compare_execution_time(
        results: Sequence[ComparisonResult],
    ) -> dict[str, float]:
        """Trả về từ điển tên cấu hình -> thời gian chạy (ms)."""
        return {item.name: item.execution_time_ms for item in results}

    @staticmethod
    def format_table(results: Sequence[ComparisonResult]) -> str:
        """Định dạng bảng kết quả so sánh để hiển thị trên console."""
        header = (
            f"{'Thuật toán':<26} | {'Đơn gán':>8} | {'Xe':>3} | "
            f"{'Quãng đường':>11} | {'Chi phí (VND)':>14} | {'TG (ms)':>8}"
        )
        sep = "-" * len(header)
        lines = [header, sep]
        for item in results:
            total = item.assigned_orders + item.unassigned_orders
            ratio = f"{item.assigned_orders}/{total}"
            lines.append(
                f"{item.name:<26} | {ratio:>8} | {item.vehicles_used:>3} | "
                f"{item.total_distance_km:>8.2f} km | "
                f"{item.total_cost_vnd:>14,.0f} | "
                f"{item.execution_time_ms:>8.3f}"
            )
        return "\n".join(lines)

    def plot_comparison(
        self,
        results: Sequence[ComparisonResult],
        save_path: str | Path | None = None,
        show: bool = False,
    ) -> Path | None:
        """Vẽ biểu đồ cột so sánh quãng đường, chi phí và thời gian chạy."""
        if not results:
            raise DispatchError("Chưa có kết quả so sánh để vẽ biểu đồ")

        labels = [item.name.replace(" + ", "\n+ ") for item in results]
        distances = [item.total_distance_km for item in results]
        costs_k = [item.total_cost_vnd / 1000.0 for item in results]
        times_ms = [item.execution_time_ms for item in results]

        if show:
            import matplotlib.pyplot as plt

            fig = plt.figure(figsize=(13, 4.5), dpi=150)
        else:
            fig = Figure(figsize=(13, 4.5), dpi=150)
            FigureCanvasAgg(fig)

        metrics: list[tuple[str, list[float], str, str]] = [
            ("Tổng quãng đường (km)", distances, "#2563eb", "{:.2f}"),
            ("Tổng chi phí (nghìn VND)", costs_k, "#16a34a", "{:.1f}"),
            ("Thời gian chạy (ms)", times_ms, "#d97706", "{:.3f}"),
        ]

        x_positions = list(range(len(labels)))
        for idx, (title, values, color, fmt) in enumerate(metrics, start=1):
            ax = fig.add_subplot(1, 3, idx)
            bars = ax.bar(x_positions, values, color=color, width=0.58)
            ax.set_title(title, fontsize=10, fontweight="bold")
            ax.set_xticks(x_positions)
            ax.set_xticklabels(labels, fontsize=8)
            ax.grid(axis="y", linestyle="--", alpha=0.4)

            peak = max(values) if values else 0.0
            ax.set_ylim(0, peak * 1.2 if peak > 0 else 1.0)
            for bar, val in zip(bars, values, strict=True):
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    bar.get_height(),
                    fmt.format(val),
                    ha="center",
                    va="bottom",
                    fontsize=8,
                )

        fig.suptitle(
            "So sánh thuật toán định tuyến trên cùng bộ dữ liệu",
            fontsize=12,
            fontweight="bold",
        )
        fig.tight_layout()

        output: Path | None = None
        if save_path is not None:
            output = Path(save_path)
            output.parent.mkdir(parents=True, exist_ok=True)
            fig.savefig(output, dpi=150)

        if show:
            import matplotlib.pyplot as plt

            plt.show()
            plt.close(fig)

        return output
