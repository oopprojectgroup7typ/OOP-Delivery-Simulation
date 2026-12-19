"""Cây ngoại lệ dùng chung cho toàn bộ"""


class DeliverySimError(Exception):
    """Lớp ngoại lệ gốc cho mọi lỗi nghiệp vụ trong hệ thống mô phỏng."""


# Nhánh lỗi bản đồ (T)


# Nhánh lỗi đơn hàng / phân phối (Y)


# Nhánh lỗi mô phỏng (P)
class SimulationError(DeliverySimError):
    """Ngoại lệ cho các lỗi phát sinh trong quá trình mô phỏng."""