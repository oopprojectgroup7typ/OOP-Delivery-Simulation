"""Khởi tạo phương tiện giao hàng theo Factory Pattern."""

from collections.abc import Callable, Mapping
from pathlib import Path

from ..common.exceptions import DispatchError
from ..common.storage import JSONStorage
from ..map.graph import Graph
from ..map.location import Location
from .vehicle import Drone, Motorbike, Truck, Vehicle

VehicleCreator = Callable[[str, Location], Vehicle]


class VehicleFactory:
    """Tạo đúng lớp phương tiện theo tên loại hoặc từ dữ liệu cấu hình."""

    _REGISTRY: dict[str, VehicleCreator] = {
        "motorbike": Motorbike,
        "truck": Truck,
        "drone": Drone,
    }

    @classmethod
    def supported_types(cls) -> tuple[str, ...]:
        """Trả về danh sách tên loại phương tiện đang hỗ trợ."""
        return tuple(cls._REGISTRY)

    @classmethod
    def register(cls, kind: str, creator: VehicleCreator) -> None:
        """Đăng ký thêm loại phương tiện mới mà không cần sửa create_vehicle."""
        key = kind.strip().lower()
        if not key:
            raise DispatchError("Tên loại phương tiện không được để trống")

        if not callable(creator):
            raise DispatchError("Bộ khởi tạo phương tiện phải gọi được")

        if isinstance(creator, type) and not issubclass(creator, Vehicle):
            raise DispatchError("Lớp đăng ký phải kế thừa từ Vehicle")

        cls._REGISTRY[key] = creator

    @classmethod
    def create_vehicle(
        cls, kind: str, vehicle_id: str, position: Location
    ) -> Vehicle:
        """Tạo một phương tiện cụ thể dựa theo tên loại."""
        if not isinstance(kind, str) or not kind.strip():
            raise DispatchError("Loại phương tiện phải là chuỗi khác rỗng")

        key = kind.strip().lower()
        creator = cls._REGISTRY.get(key)
        if creator is None:
            raise DispatchError(f"Loại phương tiện không được hỗ trợ: {kind}")

        return creator(vehicle_id, position)

    @staticmethod
    def _lookup_location(
        locations: Graph | Mapping[str, Location], loc_id: str
    ) -> Location:
        """Tra địa điểm từ Graph hoặc từ điển theo mã."""
        if isinstance(locations, Mapping):
            if loc_id not in locations:
                raise DispatchError(f"Không tìm thấy vị trí phương tiện: {loc_id}")
            return locations[loc_id]
        return locations.get_location(loc_id)

    @classmethod
    def from_dict(
        cls,
        data: Mapping[str, object],
        locations: Graph | Mapping[str, Location],
    ) -> Vehicle:
        """Tạo phương tiện từ dict (vehicle_id, type, position_id)."""
        for field in ("vehicle_id", "type", "position_id"):
            if field not in data:
                raise DispatchError(f"Thiếu trường {field}")

        vehicle_id = data["vehicle_id"]
        vehicle_type = data["type"]
        position_id = data["position_id"]

        if (
            not isinstance(vehicle_id, str)
            or not isinstance(vehicle_type, str)
            or not isinstance(position_id, str)
            or not position_id.strip()
        ):
            raise DispatchError("Thông tin phương tiện không hợp lệ")

        position = cls._lookup_location(locations, position_id.strip())
        return cls.create_vehicle(vehicle_type, vehicle_id, position)

    @classmethod
    def load_from_file(
        cls,
        path: str | Path,
        locations: Graph | Mapping[str, Location],
    ) -> list[Vehicle]:
        """Đọc danh sách phương tiện từ file JSON bằng JSONStorage."""
        with JSONStorage(path) as storage:
            raw = storage.read()

        if not isinstance(raw, list):
            raise DispatchError("Dữ liệu phương tiện trong JSON phải là danh sách")

        vehicles: list[Vehicle] = []
        seen_ids: set[str] = set()
        for item in raw:
            if not isinstance(item, dict):
                raise DispatchError("Mỗi phần tử phương tiện phải là object")
            vehicle = cls.from_dict(item, locations)
            if vehicle.vehicle_id in seen_ids:
                raise DispatchError(f"Trùng ID phương tiện: {vehicle.vehicle_id}")
            seen_ids.add(vehicle.vehicle_id)
            vehicles.append(vehicle)

        return vehicles
