# Đề tài 4 – Mô phỏng giao hàng và kho vận (`delivery_sim`)

Đồ án môn **Phương pháp lập trình hướng đối tượng (Python)** — Lớp **25TNT2**, Năm học **2026 – 2027**, Khoa Công nghệ Thông tin, Trường Đại học Khoa học Tự nhiên.

## Mô tả bài toán

Đề tài mô phỏng hoạt động của một công ty giao hàng: đơn hàng xuất phát từ kho (hoặc điểm lấy riêng), được phân cho phương tiện phù hợp và vận chuyển theo lộ trình do thuật toán định tuyến tính toán trên bản đồ. Bản đồ được biểu diễn dưới dạng **đồ thị có trọng số** (đỉnh là địa điểm, trọng số cạnh là khoảng cách) và được đọc từ file JSON.

Các yêu cầu chính của hệ thống:
- Quản lý nhiều kho xuất phát và các điểm giao trên bản đồ.
- Quản lý ít nhất ba loại phương tiện (`Motorbike`, `Truck`, `Drone`), khác nhau về tải trọng, tốc độ và chi phí mỗi km.
- Phân đơn cho phương tiện bảo đảm ràng buộc tải trọng và khung giờ giao; hỗ trợ đơn lấy và giao (*pickup and delivery*).
- Lập lộ trình bằng hai thuật toán **Nearest Neighbor** và **Cheapest Insertion** (chọn được lúc chạy), cải thiện bằng **2-opt** mà vẫn giữ đúng thứ tự lấy trước, giao sau.
- Mô phỏng theo bước thời gian, theo dõi trạng thái đơn và báo cáo tổng quãng đường, chi phí, số đơn trễ.
- Vẽ lộ trình bằng `matplotlib` và so sánh các thuật toán trên cùng bộ dữ liệu *(Mốc 2)*.

## Danh sách thành viên & phân công

| STT | MSSV | Họ và tên | GitHub | Phần phụ trách |
|---|---|---|---|---|
| 1 | 25122084 | Bùi Thị Uyên Phương | `@btuphuong` | **Mô phỏng và tích hợp hệ thống:** mô phỏng theo bước thời gian; theo dõi vị trí phương tiện và trạng thái đơn; thống kê quãng đường, chi phí, số đơn trễ và xuất báo cáo; vẽ lộ trình bằng `matplotlib`, so sánh thuật toán; giao diện console, tích hợp và kiểm thử tích hợp. |
| 2 | 25122090 | Nguyễn Minh Thư | `@ainthu-pk` | **Bản đồ và quản lý dữ liệu:** địa điểm và đồ thị có trọng số; truy vấn khoảng cách, đường đi ngắn nhất; quản lý nhiều kho xuất phát và tìm kho gần nhất; đọc, ghi và kiểm tra dữ liệu bản đồ JSON; context manager, ngoại lệ bản đồ và kiểm thử. |
| 3 | 25122095 | Ông Thị Kim Yến | `@yenongtk` | **Đơn hàng, phương tiện và định tuyến:** quản lý đơn hàng (gồm pickup-delivery); xe máy, xe tải, drone; phân đơn theo tải trọng, khung giờ giao và kho xuất phát; cài đặt Nearest Neighbor, Cheapest Insertion, cải thiện bằng 2-opt và kiểm thử. |

## Cấu trúc thư mục

```text
.
├── pyproject.toml              # Cấu hình package, Ruff, mypy, pytest
├── README.md                   # Mô tả dự án, hướng dẫn cài đặt và chạy
├── src/delivery_sim/
│   ├── common/                 # Cây ngoại lệ, Mixin (ReprMixin, JsonMixin), JSONStorage
│   ├── map/                    # Location, Graph, Warehouse, MapManager, MapLoader
│   ├── logistics/              # Order, Vehicle (ABC + Motorbike/Truck/Drone), Dispatcher
│   ├── routing/                # Route, Stop, RoutePlanner (Protocol), NearestNeighbor, CheapestInsertion, TwoOptOptimizer
│   ├── simulation/             # SimulationClock, Simulator
│   ├── app/                    # ConsoleApp (giao diện console)
│   └── visualization/          # Trực quan hóa lộ trình & so sánh thuật toán (Mốc 2)
├── tests/                      # Bộ unit test viết bằng pytest
├── data/                       # Dữ liệu mẫu (map.json, vehicles.json, orders.json)
└── docs/                       # Báo cáo tiến độ, Class Diagram
```

## Chuẩn bị môi trường

Yêu cầu **Python 3.12** trở lên. Mở PowerShell tại thư mục gốc chứa `pyproject.toml` (thực hiện một lần trên mỗi máy):

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

## Cách chạy chương trình

Khởi chạy giao diện console của ứng dụng:

```powershell
.\.venv\Scripts\python.exe -m delivery_sim.app.console
```

## Kiểm tra chất lượng mã nguồn & Unit Test

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m ruff check .
& $py -m mypy --strict src
& $py -m pytest -v
& $py -m pytest --cov=src --cov-report=term-missing
```