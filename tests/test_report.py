import csv
import json
from pathlib import Path
from typing import Any

import pytest

from delivery_sim.common.exceptions import SimulationError
from delivery_sim.simulation.report import Report
from delivery_sim.simulation.statistics import SimulationStatistics


@pytest.fixture
def summary() -> dict[str, Any]:
    return {
        "total_distance_km": 12.5,
        "total_cost_vnd": 80000,
        "total_orders": 3,
        "delivered_orders": 2,
        "late_orders": 1,
        "unassigned_orders": 0,
        "vehicles": [],
    }


@pytest.fixture
def report(summary: dict[str, Any]) -> Report:
    return Report(summary)


@pytest.mark.parametrize(
    "line",
    [
        "total_distance_km: 12.5",
        "total_cost_vnd: 80000",
        "total_orders: 3",
        "delivered_orders: 2",
        "late_orders: 1",
        "unassigned_orders: 0",
    ],
)
def test_generate_contains_metric(report: Report, line: str) -> None:
    assert line in report.generate().splitlines()


def test_generate_skips_vehicles(report: Report) -> None:
    assert "vehicles" not in report.generate()


def test_display_prints_report(
    report: Report, capsys: pytest.CaptureFixture[str]
) -> None:
    report.display()
    assert capsys.readouterr().out == report.generate() + "\n"


def test_export_json(
    report: Report, summary: dict[str, Any], tmp_path: Path
) -> None:
    path = tmp_path / "report.json"
    report.export_json(path)
    assert json.loads(path.read_text(encoding="utf-8")) == summary


def test_export_csv(report: Report, tmp_path: Path) -> None:
    path = tmp_path / "report.csv"
    report.export_csv(path)
    with path.open(encoding="utf-8-sig", newline="") as file:
        rows = list(csv.reader(file))

    assert rows[0] == ["metric", "value"]
    assert ["total_orders", "3"] in rows
    assert all(row[0] != "vehicles" for row in rows)


def test_export_csv_missing_folder(report: Report, tmp_path: Path) -> None:
    with pytest.raises(SimulationError):
        report.export_csv(tmp_path / "missing" / "report.csv")


def test_report_keeps_its_own_copy(
    summary: dict[str, Any], tmp_path: Path
) -> None:
    report = Report(summary)
    summary["total_orders"] = 99
    summary["vehicles"].append("xe moi")  # sửa cả list lồng bên trong

    path = tmp_path / "report.json"
    report.export_json(path)
    saved = json.loads(path.read_text(encoding="utf-8"))

    assert saved["total_orders"] == 3
    assert saved["vehicles"] == []


def test_repr(report: Report) -> None:
    assert repr(report) == "Report(total_orders=3)"


def test_repr_without_total_orders() -> None:
    assert repr(Report({})) == "Report(total_orders=N/A)"


def test_report_from_statistics() -> None:
    statistics = SimulationStatistics([], [], [], end_time=0.0)
    text = Report(statistics.generate_summary()).generate()
    assert "total_orders: 0" in text
    assert "end_time_min: 0.0" in text