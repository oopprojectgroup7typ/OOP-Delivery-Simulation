"""Cây ngoại lệ dùng chung cho toàn bộ"""

class DeliverySimError(Exception):
    """Lớp ngoại lệ gốc cho mọi lỗi nghiệp vụ trong hệ thống mô phỏng."""


class MapError(DeliverySimError): #Thư
    """Base class cho bản đồ và lỗi data."""


class InvalidLocationError(MapError): #Thư
    """Địa điểm không hợp lệ hoặc không tồn tại."""


class DuplicateIdError(MapError):
    """ID được dùng nhiều hơn 1 lần (trùng lặp)."""


class InvalidEdgeError(MapError):
    """Cạnh không hợp lệ hoặc không tồn tại."""


class NoPathError(MapError):
    """Không có đường đi giữa 2 địa điểm."""

class MapDataError(MapError):
    """File dữ liệu thiếu, JSON hỏng hoặc thiếu trường."""


# Nhánh lỗi mô phỏng (P)
class SimulationError(DeliverySimError):
    """Ngoại lệ cho các lỗi phát sinh trong quá trình mô phỏng."""



    