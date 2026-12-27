# Vector Metadata Viewer — QGIS Plugin

Plugin Python cho **QGIS 3.16+ và QGIS 4 (hỗ trợ cả Qt5 & Qt6)** giúp đọc, chọn lọc, hiển thị và xuất metadata của các lớp dữ liệu vector trong một QGIS project đang mở (ví dụ `BanDoLuoiDienBacNinh.qgz`).

## Tính năng chính

1. **Chọn lớp dữ liệu vector từ QGIS project đang mở**
   - Tự động liệt kê toàn bộ lớp vector (bỏ qua lớp raster) theo đúng thứ tự bảng **Layers** của QGIS.
   - Hỗ trợ tìm kiếm nhanh theo tên lớp mà không làm mất trạng thái đã tick chọn.
   - Có nút **Chọn tất cả**, **Bỏ chọn**, **Làm mới danh sách lớp** và tự động cập nhật khi thêm/xóa lớp hoặc mở project khác.

2. **Chọn thuộc tính metadata cần hiển thị**
   - 5 thuộc tính cơ bản (**Cơ bản (5)**):
     - **Tên lớp** (`layer_name`)
     - **Kiểu hình học** (`geometry_type`): loại hình học (Điểm/Đường/Vùng/Không hình học) và kiểu WKB chi tiết (`Point`, `LineString`, `MultiLineString`, `Polygon`...).
     - **Hệ tọa độ (CRS)** (`crs`): mã EPSG/AuthID, mô tả, loại hệ tọa độ (Địa lý / Phép chiếu) và đơn vị đo.
     - **Số đối tượng** (`feature_count`): tổng số đối tượng có trong lớp (tự động fallback đếm feature nếu provider trả về `< 0`).
     - **Trường thuộc tính & kiểu dữ liệu** (`fields`): danh sách đầy đủ tên trường, kiểu dữ liệu, độ dài, độ chính xác, alias và ghi chú.
   - 5 thuộc tính mở rộng:
     - **Phạm vi không gian (Extent)** (`extent`)
     - **Nguồn dữ liệu & Provider** (`source`)
     - **Bảng mã (Encoding)** (`encoding`)
     - **Metadata chuẩn QGIS** (`qgis_metadata`)
     - **Thông tin lưu trữ & trạng thái** (`storage_info`)

3. **Hiển thị trực quan & xuất báo cáo kiểm tra**
   - **Tab Bảng tổng hợp**: bảng nhiều cột ứng với đúng các thuộc tính đã chọn.
   - **Tab Chi tiết theo lớp**: báo cáo HTML rõ ràng, kèm bảng chi tiết cấu trúc từng trường thuộc tính.
   - **Tab JSON**: dữ liệu cấu trúc phục vụ kiểm tra tự động hoặc tích hợp.
   - Hỗ trợ **Sao chép** vào clipboard và **Xuất CSV** (UTF-8 BOM mở chuẩn tiếng Việt trên Excel), **Xuất JSON**, **Xuất HTML**.

## Cấu trúc thư mục

```text
e:\PROJECT\GIS\
├── vector_metadata_viewer/      # Mã nguồn QGIS Plugin
│   ├── __init__.py              # classFactory(iface)
│   ├── metadata.txt             # Khai báo plugin cho QGIS Plugin Manager
│   ├── icon.png                 # Biểu tượng plugin (64x64 PNG)
│   ├── qt_compat.py             # Tương thích enum Qt5 (QGIS 3) & Qt6 (QGIS 4)
│   ├── metadata_extractor.py    # Module trích xuất metadata lớp vector
│   ├── report_formatter.py      # Module định dạng Bảng / HTML / JSON / CSV
│   ├── dialog.py                # Giao diện chọn lớp, chọn thuộc tính và hiển thị kết quả
│   └── plugin.py                # Quản lý menu Vector, toolbar và vòng đời plugin
├── scripts/
│   ├── generate_assets.py       # Tạo icon.png và project mẫu BanDoLuoiDienBacNinh_Mau.qgz
│   └── package_plugin.py        # Kiểm tra hợp lệ và đóng gói dist/vector_metadata_viewer.zip
├── sample_data/                 # Project mẫu để thử nghiệm nếu chưa có file gốc
│   ├── BanDoLuoiDienBacNinh_Mau.qgz
│   └── layers/
│       ├── TramBienAp_110kV.geojson
│       ├── DuongDay_110kV.geojson
│       ├── DuongDay_22kV.geojson
│       └── RanhGioiHuyen_BacNinh.geojson
├── tests/                       # Bộ kiểm thử tự động pytest
└── dist/
    └── vector_metadata_viewer.zip
```

## Hướng dẫn cài đặt vào QGIS

### Cách 1: Cài đặt trực tiếp từ tệp ZIP (Khuyên dùng)
1. Mở phần mềm **QGIS**.
2. Vào menu **Plugins → Manage and Install Plugins...**
3. Chọn tab **Install from ZIP**.
4. Chọn tệp `dist/vector_metadata_viewer.zip` và nhấn **Install Plugin**.
5. Đóng hộp thoại; biểu tượng **Vector Metadata Viewer** sẽ xuất hiện trên thanh công cụ và trong menu **Vector → Vector Metadata Viewer**.

### Cách 2: Copy thủ công vào thư mục Plugins của QGIS
Copy toàn bộ thư mục `vector_metadata_viewer/` vào thư mục plugin của profile QGIS đang dùng:
- **Windows**: `%APPDATA%\QGIS\QGIS3\profiles\default\python\plugins\vector_metadata_viewer`
- Sau đó mở QGIS → **Plugins → Manage and Install Plugins... → Installed** → tick bật **Vector Metadata Viewer**.

## Hướng dẫn sử dụng & kiểm tra kết quả trên QGIS

1. Mở project cần kiểm tra trong QGIS (ví dụ `BanDoLuoiDienBacNinh.qgz` của bạn, hoặc mở project mẫu `sample_data/BanDoLuoiDienBacNinh_Mau.qgz`).
2. Nhấn vào biểu tượng **Vector Metadata Viewer** trên thanh công cụ (hoặc menu **Vector → Vector Metadata Viewer → Vector Metadata Viewer**).
3. Ở khung **1. Chọn lớp dữ liệu vector**, tick chọn các lớp muốn xem (ví dụ `TramBienAp_110kV`, `DuongDay_110kV`, ...).
4. Ở khung **2. Chọn thuộc tính metadata cần hiển thị**, tick chọn các thuộc tính mong muốn (hoặc nhấn **Cơ bản (5)** / **Tất cả**).
5. Nhấn **Hiển thị Metadata** để xem kết quả ở 3 tab (**Bảng tổng hợp**, **Chi tiết theo lớp**, **JSON**).
6. **Kiểm tra đối chiếu kết quả trong QGIS**:
   - Nhấp chuột phải vào một lớp trên bảng Layers → **Properties → Information** và **Fields** để đối chiếu trực tiếp tên lớp, Geometry, CRS, Feature count, danh sách trường & kiểu dữ liệu, Extent, Source và Encoding với kết quả hiển thị trên plugin.
   - Thử bỏ tick một số lớp hoặc thuộc tính rồi nhấn **Hiển thị Metadata** lại để xác nhận plugin chỉ hiển thị đúng phần đã chọn.

## Chạy đóng gói và kiểm thử tự động

```powershell
# 1. Tạo lại icon và dữ liệu project mẫu (nếu cần)
python scripts/generate_assets.py

# 2. Kiểm tra syntax/metadata.txt và đóng gói dist/vector_metadata_viewer.zip
python scripts/package_plugin.py

# 3. Chạy bộ kiểm thử tự động
python -m pytest -v
```
