"""Cây ngoại lệ dùng chung cho toàn bộ hệ thống."""


class DeliverySimError(Exception):
    """Lớp ngoại lệ gốc cho mọi lỗi nghiệp vụ trong hệ thống mô phỏng."""


class MapError(DeliverySimError):
    """Lớp cơ sở cho các lỗi bản đồ và dữ liệu bản đồ."""


class InvalidLocationError(MapError):
    """Địa điểm không hợp lệ hoặc không tồn tại."""


class DuplicateIdError(MapError):
    """Mã định danh bị trùng."""


class InvalidEdgeError(MapError):
    """Cạnh không hợp lệ hoặc không tồn tại."""


class NoPathError(MapError):
    """Không có đường đi giữa 2 địa điểm."""


class MapDataError(MapError):
    """File dữ liệu thiếu, JSON hỏng hoặc thiếu trường."""


class OrderError(DeliverySimError):
    """Dữ liệu đơn, trạng thái hoặc thời điểm giao hàng không hợp lệ."""


class DispatchError(DeliverySimError):
    """Thông số xe, tải trọng hoặc yêu cầu phân công không hợp lệ."""


class SimulationError(DeliverySimError):
    """Ngoại lệ cho các lỗi phát sinh trong quá trình mô phỏng."""

