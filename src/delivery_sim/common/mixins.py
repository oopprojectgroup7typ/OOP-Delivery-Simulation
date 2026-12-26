"""Các mixin dùng chung cho nhiều lớp trong hệ thống."""

from typing import Any


class ReprMixin:
    """Tạo chuỗi biểu diễn chuẩn dựa trên thuộc tính của đối tượng."""

    def __repr__(self) -> str:
        attrs = ", ".join(
            f"{key}={value!r}" for key, value in self.__dict__.items()
        )
        return f"{type(self).__name__}({attrs})"


class JsonMixin:
    """Hỗ trợ chuyển đổi đối tượng sang dict để xuất JSON."""

    def to_dict(self) -> dict[str, Any]:
        return dict(self.__dict__)