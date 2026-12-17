# Đề tài 4 – Mô phỏng giao hàng và kho vận

Nhóm sử dụng Python 3.12 trở lên. Mã Python đặt trong `src/delivery_sim/`, kiểm thử trong `tests/`, dữ liệu mẫu trong `data/` và tài liệu trong `docs/`.

## Chuẩn bị môi trường

Mở PowerShell ở thư mục chứa `pyproject.toml`. Thực hiện một lần trên mỗi máy.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

## Kiểm tra

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py -m ruff check .
& $py -m mypy --strict src
& $py -m pytest -q
```

## Quy ước phối hợp

ID là chuỗi. Khối lượng tính theo kg, khoảng cách theo km, tốc độ theo km/h, giá theo đồng/km và thời gian theo phút từ lúc bắt đầu. Giao đúng phút cuối của khung giờ vẫn được tính là đúng hạn.

Mỗi người phát triển và kiểm tra trên nhánh của mình trước khi đề nghị gộp vào `main`. Ghi rõ thay đổi giao diện dùng chung và cách kiểm tra trong pull request.
