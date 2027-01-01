"""Định dạng và xuất báo cáo mô phỏng."""

import csv
from copy import deepcopy
from pathlib import Path
from typing import Any

from delivery_sim.common.exceptions import SimulationError
from delivery_sim.common.storage import JSONStorage


class Report:
    """Báo cáo tạo từ bản tổng hợp của SimulationStatistics."""

    def __init__(self, summary: dict[str, Any]) -> None:
        self._summary = deepcopy(summary)

    def _metrics(self) -> list[tuple[str, Any]]:
        """Các chỉ số chung, không gồm danh sách xe."""
        ds = []
        for key, value in self._summary.items():
            if key != "vehicles":
                ds.append((key, value))
        return ds

    def _vehicles(self) -> list[dict[str, Any]]:
        """Thống kê từng xe, mỗi xe là một dict."""

        vehicles: list[dict[str, Any]] = self._summary.get("vehicles", [])

        return vehicles

    def generate(self) -> str:
        lines = []

        metrics = self._metrics()

        for key, value in metrics:
            line = f"{key}: {value}"
            lines.append(line)

        vehicles = self._vehicles()

        if len(vehicles) > 0:
            lines.append("Theo từng xe:")
            for vehicle in vehicles:
                details = []

                for key, value in vehicle.items():
                    item = f"{key}: {value}"
                    details.append(item)

                detail = ", ".join(details)

                lines.append(f"- {detail}")

        ans = "\n".join(lines)
        return ans

    def display(self) -> None:
        print(self.generate())
        return None

    def export_json(self, path: str | Path) -> None:

        with JSONStorage(path) as storage:
            storage.write(self._summary)

        return None

    def export_csv(self, path: str | Path) -> None:
        """Ghi bảng chỉ số chung, sau đó là bảng theo xe."""
        vehicles = self._vehicles()

        # Gom tên cột của mọi xe, giữ thứ tự xuất hiện
        columns = list(dict.fromkeys(key for item in vehicles for key in item))

        try:
            with Path(path).open(
                "w", newline="", encoding="utf-8-sig"
            ) as file:  # dùng utf-8-sig để Excel nhận dạng UTF-8
                writer = csv.writer(file)
                writer.writerow(["metric", "value"])
                writer.writerows(self._metrics())
                if len(vehicles) > 0:
                    writer.writerow([])  # dòng trống
                    writer.writerow(columns)
                    for item in vehicles:
                        writer.writerow([item.get(c, "") for c in columns])

        except OSError as exc:
            raise SimulationError(f"Không ghi được file {path}: {exc}") from exc

        return None

    def __repr__(self) -> str:
        total_orders = self._summary.get("total_orders", "N/A")
        return f"Report(total_orders={total_orders})"
