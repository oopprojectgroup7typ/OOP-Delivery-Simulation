"""Đọc và ghi file JSON."""
import json
from pathlib import Path
from types import TracebackType
from typing import Any, Literal, Self

from delivery_sim.common.exceptions import MapDataError


class JSONStorage:
    """Context manager cho một file JSON."""

    def __init__(self, path: str | Path) -> None:
        self._path = Path(path)

    def __str__(self) -> str:
        return f"JSONStorage({self._path})"

    def __enter__(self) -> Self:
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        traceback: TracebackType | None,
    ) -> Literal[False]:
        #Đổi lỗi file, lỗi JSON thành lỗi của hệ thống
        #ValueError gồm cả JSON hỏng và sai encoding
        if isinstance(exc, (OSError, ValueError, TypeError)):
            raise MapDataError(f"Lỗi đọc/ghi file {self._path}: {exc}") from exc
        return False

    def read(self) -> Any:
        with self._path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def write(self, data: object) -> None:
        #Chuyển thành chuỗi trước để lỗi dữ liệu không làm hỏng file cũ
        text = json.dumps(data, ensure_ascii=False, indent=2)
        self._path.write_text(text, encoding="utf-8")