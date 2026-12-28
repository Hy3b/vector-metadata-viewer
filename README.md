# Vector Metadata Viewer — QGIS Plugin

Plugin Python cho **QGIS 3.16+ và QGIS 4.x (hỗ trợ cả Qt5 & Qt6)** giúp đọc, chọn lọc, hiển thị trực quan và xuất metadata của các lớp dữ liệu vector trong QGIS project đang mở (ví dụ `BanDoLuoiDienBacNinh.qgz`).

- **Phiên bản:** `1.0.0`
- **Tương thích:** QGIS `3.16` – `4.99` (`supportsQt6=True`)
- **Danh mục plugin:** `Vector`
- **Repository:** https://github.com/Hy3b/vector-metadata-viewer

---

## Mục lục

- [Tổng quan dự án](#tổng-quan-dự-án)
- [Tính năng chính](#tính-năng-chính)
- [Danh mục thuộc tính metadata](#danh-mục-thuộc-tính-metadata)
- [Kiến trúc & luồng xử lý](#kiến-trúc--luồng-xử-lý)
- [Cấu trúc thư mục](#cấu-trúc-thư-mục)
- [Dữ liệu mẫu](#dữ-liệu-mẫu)
- [Định dạng hiển thị & xuất báo cáo](#định-dạng-hiển-thị--xuất-báo-cáo)
- [Hướng dẫn cài đặt vào QGIS](#hướng-dẫn-cài-đặt-vào-qgis)
- [Hướng dẫn sử dụng & đối chiếu kết quả](#hướng-dẫn-sử-dụng--đối-chiếu-kết-quả)
- [Phát triển, đóng gói & kiểm thử](#phát-triển-đóng-gói--kiểm-thử)
- [Tương thích & xử lý ngoại lệ](#tương-thích--xử-lý-ngoại-lệ)
- [Thông tin thêm](#thông-tin-thêm)

---

## Tổng quan dự án

Trong quá trình quản lý và kiểm tra dữ liệu GIS, việc đối chiếu thông tin kỹ thuật của nhiều lớp vector (kiểu hình học, hệ tọa độ CRS, số lượng đối tượng, cấu trúc bảng thuộc tính, phạm vi không gian, nguồn dữ liệu...) qua từng cửa sổ **Layer Properties** thường tốn thời gian và khó tổng hợp thành báo cáo.

**Vector Metadata Viewer** giải quyết bài toán này bằng cách:
- Tự động thu thập toàn bộ lớp vector từ project QGIS đang mở theo đúng thứ tự bảng **Layers**.
- Cho phép tick chọn linh hoạt **lớp dữ liệu** và **thuộc tính metadata** cần xem.
- Kết xuất đồng thời trên 3 chế độ xem (**Bảng tổng hợp**, **Chi tiết theo lớp HTML**, **JSON**) và hỗ trợ sao chép / xuất tệp **CSV**, **JSON**, **HTML**.
- Tách riêng phần logic trích xuất và định dạng khỏi Qt/QGIS để có thể **kiểm thử tự động hoàn toàn bằng `pytest`** ngay cả khi máy không cài sẵn `qgis.core`.

---

## Tính năng chính

1. **Quản lý và chọn lớp vector thông minh**
   - Tự động lọc chỉ lấy lớp vector (bỏ qua lớp raster và các loại lớp khác), sắp xếp theo đúng thứ tự trong Layer Tree của QGIS (và bổ sung các lớp hợp lệ chưa có trong tree, có khử trùng lặp theo `layer.id()`).
   - Hiển thị nhanh thông tin tóm tắt ngay trên mỗi dòng: `Tên lớp [Loại hình học, Số đối tượng]`.
   - Hỗ trợ **tìm kiếm nhanh** theo tên lớp mà không làm mất trạng thái đã tick chọn của các lớp đang ẩn.
   - Các nút **Chọn tất cả**, **Bỏ chọn** (chỉ tác động lên các lớp đang hiển thị theo bộ lọc tìm kiếm) và **Làm mới danh sách lớp**.
   - Tự động đồng bộ khi người dùng thêm/xóa lớp hoặc mở/xóa project thông qua các signal của `QgsProject` (`layersAdded`, `layersRemoved`, `cleared`, `readProject`) và tự ngắt kết nối an toàn khi đóng hộp thoại hoặc gỡ plugin.

2. **Chọn lọc thuộc tính metadata linh hoạt**
   - Cung cấp **10 thuộc tính metadata** chia làm 2 nhóm: **5 thuộc tính cơ bản** và **5 thuộc tính mở rộng** (7 thuộc tính được chọn sẵn mặc định).
   - Các nút chọn nhanh: **Cơ bản (5)**, **Tất cả**, **Bỏ chọn**.
   - Thứ tự cột/mục luôn được chuẩn hóa theo thứ tự khai báo gốc trong `METADATA_ATTRIBUTES`.

3. **Hiển thị trực quan trên 3 tab**
   - **Bảng tổng hợp (`QTableWidget`)**: bảng nhiều cột đúng theo các thuộc tính đã chọn, tự căn chỉnh độ rộng cột (co giãn đều khi ≤ 4 cột, tương tác và giới hạn tối đa `320px` khi > 4 cột) và chiều cao dòng.
   - **Chi tiết theo lớp (`QTextBrowser`)**: báo cáo HTML dạng thẻ (card) cho từng lớp kèm huy hiệu kiểu hình học, số đối tượng và bảng con chi tiết từng trường thuộc tính (STT, Tên trường, Kiểu dữ liệu, Độ dài, Độ chính xác, Alias / Ghi chú).
   - **JSON (`QPlainTextEdit`)**: dữ liệu JSON định dạng UTF-8 đẹp (`indent=2`, `ensure_ascii=False`) phục vụ kiểm tra tự động hoặc tích hợp hệ thống khác.

4. **Sao chép & xuất báo cáo**
   - **Sao chép**: lấy nội dung tab đang mở (TSV cho Bảng tổng hợp, plain text cho Chi tiết, JSON cho tab JSON) đưa vào clipboard.
   - **Xuất CSV**: mã hóa **UTF-8 with BOM (`utf-8-sig`)** để mở đúng tiếng Việt trực tiếp trên Microsoft Excel.
   - **Xuất JSON**: cấu trúc đầy đủ gồm thông tin project, thời điểm xuất, danh sách thuộc tính đã chọn và dữ liệu từng lớp.
   - **Xuất HTML**: tệp HTML độc lập kèm CSS sẵn, mở trực tiếp bằng trình duyệt.

---

## Danh mục thuộc tính metadata

| STT | Key | Nhãn hiển thị | Nhóm | Chọn mặc định | Nội dung trích xuất |
|---:|---|---|---|:---:|---|
| 1 | `layer_name` | Tên lớp | Cơ bản | ✅ | Tên hiển thị của lớp vector trong bảng Layers của QGIS (mặc định `(Không tên)` nếu rỗng). |
| 2 | `geometry_type` | Kiểu hình học | Cơ bản | ✅ | Nhóm hình học (`Điểm`, `Đường`, `Vùng`, `Không hình học`, `Không xác định`), chuỗi WKB chi tiết (`Point`, `LineString`, `MultiLineString`, `Polygon`...) và cờ `has_z`, `has_m`. |
| 3 | `crs` | Hệ tọa độ (CRS) | Cơ bản | ✅ | Mã AuthID/EPSG, mô tả, phân loại `Địa lý (Geographic)` / `Phép chiếu (Projected)`, đơn vị đo (`mét`, `km`, `độ`, `feet`, `dặm`...) và chuỗi `proj4`. |
| 4 | `feature_count` | Số đối tượng | Cơ bản | ✅ | Tổng số đối tượng trong lớp (định dạng phân tách hàng nghìn bằng dấu `.`); tự động đếm lại qua `getFeatures()` nếu provider trả về `< 0`. |
| 5 | `fields` | Trường thuộc tính & kiểu dữ liệu | Cơ bản | ✅ | Danh sách đầy đủ `index`, `name`, `type_name`, `length`, `precision`, `type_display`, `alias` (ưu tiên `attributeAlias(idx)`) và `comment`. |
| 6 | `extent` | Phạm vi không gian (Extent) | Mở rộng | ✅ | Tọa độ bao `xmin`, `ymin`, `xmax`, `ymax` cùng kích thước `width`, `height` (định dạng gọn không dùng ký hiệu khoa học). |
| 7 | `source` | Nguồn dữ liệu & Provider | Mở rộng | ✅ | Tên provider (`ogr`, `postgres`, `memory`...), `storage_type` và đường dẫn/URI nguồn dữ liệu. |
| 8 | `encoding` | Bảng mã (Encoding) | Mở rộng | ☐ | Bảng mã ký tự từ `dataProvider().encoding()` (ví dụ `UTF-8`). |
| 9 | `qgis_metadata` | Metadata chuẩn QGIS | Mở rộng | ☐ | `title`, `abstract`, `identifier`, `language`, `type`, `keywords`, `licenses`, `contacts`, `links` từ `LayerMetadata`. |
| 10 | `storage_info` | Thông tin lưu trữ & trạng thái | Mở rộng | ☐ | Định dạng lưu trữ (`storage_type`), trạng thái hợp lệ (`isValid`), chỉ đọc (`readOnly`), có không gian (`isSpatial`) và trạng thái chỉ mục không gian (`hasSpatialIndex`). |

---

## Kiến trúc & luồng xử lý

```mermaid
flowchart LR
    A["QGIS (classFactory)"] --> B["plugin.py<br/>VectorMetadataViewerPlugin"]
    B --> C["dialog.py<br/>VectorMetadataDialog"]
    C --> D["metadata_extractor.py<br/>Trích xuất metadata"]
    D --> E["report_formatter.py<br/>Bảng / TSV / HTML / JSON / CSV"]
    E --> C
    F["qt_compat.py<br/>Enum & QAction Qt5/Qt6"] -.-> B
    F -.-> C
```

### Mô tả từng module

| Tệp | Vai trò |
|---|---|
| `vector_metadata_viewer/__init__.py` | Điểm vào chuẩn của QGIS plugin (`classFactory(iface)`). |
| `vector_metadata_viewer/metadata.txt` | Khai báo siêu dữ liệu plugin cho QGIS Plugin Manager (phiên bản, QGIS tối thiểu/tối đa, `supportsQt6=True`, mô tả, icon, repository...). |
| `vector_metadata_viewer/icon.png` | Biểu tượng plugin `64×64` RGBA PNG (được sinh bằng script, không cần thư viện ngoài). |
| `vector_metadata_viewer/qt_compat.py` | Lớp tương thích Qt5 (QGIS 3) & Qt6 (QGIS 4): giải quyết scoped/flat enums (`CheckState`, `ItemDataRole`, `ItemFlag`, `AlignmentFlag`, `Orientation`, `EditTrigger`, `SelectionBehavior`, `ResizeMode`), import `QAction` và hàm `exec_dialog()`. |
| `vector_metadata_viewer/plugin.py` | Quản lý vòng đời plugin (`initGui`, `run`, `unload`), đăng ký icon trên toolbar và mục menu **Vector → Vector Metadata Viewer**. |
| `vector_metadata_viewer/dialog.py` | Giao diện chính `VectorMetadataDialog`, lắng nghe signal của `QgsProject`, lọc/tìm kiếm lớp, chọn thuộc tính, hiển thị 3 tab, sao chép clipboard và xuất tệp. |
| `vector_metadata_viewer/metadata_extractor.py` | Module thuần (không phụ thuộc Qt), chịu trách nhiệm lọc lớp vector, đọc thông tin project và trích xuất 10 thuộc tính metadata an toàn với cơ chế fallback. |
| `vector_metadata_viewer/report_formatter.py` | Chuyển đổi dữ liệu đã trích xuất thành cấu trúc bảng (`build_table_data`), chuỗi TSV (`format_table_as_tsv`), báo cáo HTML độc lập có escape XSS (`render_html_report`), JSON (`render_json_report`) và ghi tệp CSV/JSON/HTML. |
| `scripts/generate_assets.py` | Sinh `icon.png` (bằng `struct` + `zlib` thuần stdlib) và bộ dữ liệu mẫu `sample_data/BanDoLuoiDienBacNinh_Mau.qgz` cùng 4 tệp GeoJSON. |
| `scripts/package_plugin.py` | Kiểm tra hợp lệ `metadata.txt`, xác thực chữ ký PNG của `icon.png`, kiểm tra biên dịch cú pháp (`py_compile`) và đóng gói `dist/vector_metadata_viewer.zip` (loại bỏ `__pycache__` và `.pyc`). |
| `tests/fakes.py` | Bộ đối tượng giả lập (`FakeCRS`, `FakeExtent`, `FakeField`, `FakeVectorLayer`, `FakeRasterLayer`, `FakeProject`, `FakeQgisInterface`, `FakeDialog`...) để kiểm thử không cần cài QGIS. |

---

## Cấu trúc thư mục

```text
vector-metadata-viewer/
├── vector_metadata_viewer/              # Mã nguồn QGIS Plugin
│   ├── __init__.py                      # classFactory(iface)
│   ├── metadata.txt                     # Khai báo plugin cho QGIS Plugin Manager
│   ├── icon.png                         # Biểu tượng plugin (64×64 PNG)
│   ├── qt_compat.py                     # Tương thích Qt5 (QGIS 3) & Qt6 (QGIS 4)
│   ├── metadata_extractor.py            # Trích xuất metadata lớp vector
│   ├── report_formatter.py              # Định dạng Bảng / TSV / HTML / JSON / CSV
│   ├── dialog.py                        # Giao diện người dùng
│   └── plugin.py                        # Vòng đời plugin, menu & toolbar
├── scripts/
│   ├── generate_assets.py               # Tạo icon.png và project mẫu Bắc Ninh
│   └── package_plugin.py                # Kiểm tra hợp lệ & đóng gói file ZIP
├── sample_data/                         # Project mẫu để thử nghiệm
│   ├── BanDoLuoiDienBacNinh_Mau.qgz
│   └── layers/
│       ├── TramBienAp_110kV.geojson
│       ├── DuongDay_110kV.geojson
│       ├── DuongDay_22kV.geojson
│       └── RanhGioiHuyen_BacNinh.geojson
├── tests/                               # Bộ kiểm thử tự động pytest (13 tests)
│   ├── fakes.py
│   ├── test_metadata_extractor.py
│   ├── test_packaging_and_sample.py
│   ├── test_plugin_lifecycle.py
│   └── test_report_formatter.py
├── dist/
│   └── vector_metadata_viewer.zip       # Bản ZIP đóng gói sẵn để cài vào QGIS
├── .gitignore
└── README.md
```

---

## Dữ liệu mẫu

Thư mục `sample_data/` đi kèm project QGIS mẫu **`BanDoLuoiDienBacNinh_Mau.qgz`** (hệ tọa độ `EPSG:4326 - WGS 84`, dữ liệu mô phỏng lưới điện tỉnh Bắc Ninh) gồm 4 lớp vector GeoJSON để dùng thử ngay:

| Tên lớp | Kiểu hình học | Số đối tượng | Các trường thuộc tính |
|---|---|:---:|---|
| `TramBienAp_110kV` | `Point` | 4 | `ma_tram`, `ten_tram`, `cap_dien_ap_kv`, `cong_suat_mva`, `huyen`, `nam_van_hanh` |
| `DuongDay_110kV` | `LineString` | 3 | `ma_tuyen`, `ten_tuyen`, `cap_dien_ap_kv`, `chieu_dai_km`, `loai_day`, `trang_thai` |
| `DuongDay_22kV` | `MultiLineString` | 3 | `ma_xuat_tuyen`, `ten_xuat_tuyen`, `tram_nguon`, `chieu_dai_km`, `so_cot` |
| `RanhGioiHuyen_BacNinh` | `Polygon` | 3 | `ma_huyen`, `ten_huyen`, `dien_tich_km2`, `dan_so` |

---

## Định dạng hiển thị & xuất báo cáo

- **CSV (`metadata_vector.csv`)**: mã hóa `utf-8-sig` (UTF-8 kèm BOM), tiêu đề cột là nhãn tiếng Việt của đúng các thuộc tính đã chọn, các trường thuộc tính trong cột `fields` được gộp dạng `N trường: ten_truong (KieuDuLieu); ...`.
- **HTML (`metadata_vector.html`)**: tệp HTML5 độc lập, toàn bộ dữ liệu được escape bằng `html.escape(..., quote=True)` để tránh lỗi hiển thị hoặc XSS khi tên/mô tả lớp chứa ký tự đặc biệt.
- **JSON (`metadata_vector.json`)**: cấu trúc đầu ra như sau:

```json
{
  "project": {
    "title": "BanDoLuoiDienBacNinh_Mau",
    "file_name": ".../BanDoLuoiDienBacNinh_Mau.qgz",
    "base_name": "BanDoLuoiDienBacNinh_Mau.qgz",
    "crs": "EPSG:4326 - WGS 84",
    "total_layers": 4,
    "vector_layer_count": 4
  },
  "generated_at": "2026-12-28 07:00:00",
  "selected_attributes": [
    { "key": "layer_name", "label": "Tên lớp" },
    { "key": "geometry_type", "label": "Kiểu hình học" }
  ],
  "layer_count": 1,
  "layers": [
    {
      "layer_id": "TramBienAp_110kV_...",
      "layer_name": "TramBienAp_110kV",
      "geometry_type": {
        "geometry_category": "Point",
        "category_label": "Điểm",
        "wkb_type": "Point",
        "has_z": false,
        "has_m": false,
        "display": "Điểm"
      }
    }
  ]
}
```

- **Clipboard (nút `Sao chép`)**: Tab 1 sao chép dạng **TSV** (đã thay ký tự `\n` và `\t` trong ô để dán gọn vào Excel/Google Sheets), Tab 2 sao chép văn bản hiển thị của báo cáo chi tiết, Tab 3 sao chép nguyên văn JSON.

---

## Hướng dẫn cài đặt vào QGIS

### Cách 1: Cài đặt trực tiếp từ tệp ZIP (Khuyên dùng)

1. Tải repository hoặc lấy trực tiếp tệp `dist/vector_metadata_viewer.zip`.
2. Mở phần mềm **QGIS**.
3. Vào menu **Plugins → Manage and Install Plugins...**
4. Chọn tab **Install from ZIP**.
5. Trỏ tới tệp `dist/vector_metadata_viewer.zip` và nhấn **Install Plugin**.
6. Biểu tượng **Vector Metadata Viewer** sẽ xuất hiện trên thanh công cụ và trong menu **Vector → Vector Metadata Viewer**.

### Cách 2: Copy thủ công vào thư mục Plugins của QGIS

Copy toàn bộ thư mục `vector_metadata_viewer/` vào thư mục `python/plugins` của profile QGIS đang dùng:
- **Windows (QGIS 3):** `%APPDATA%\QGIS\QGIS3\profiles\default\python\plugins\vector_metadata_viewer`
- Sau đó mở QGIS → **Plugins → Manage and Install Plugins... → Installed** → tick bật **Vector Metadata Viewer**.

---

## Hướng dẫn sử dụng & đối chiếu kết quả

1. Mở project QGIS cần kiểm tra (ví dụ `BanDoLuoiDienBacNinh.qgz` của bạn, hoặc mở project mẫu `sample_data/BanDoLuoiDienBacNinh_Mau.qgz`).
2. Nhấn biểu tượng **Vector Metadata Viewer** trên thanh công cụ (hoặc **Vector → Vector Metadata Viewer → Vector Metadata Viewer**).
3. Tại khung **1. Chọn lớp dữ liệu vector**: dùng ô tìm kiếm nếu project có nhiều lớp, tick chọn các lớp cần xem.
4. Tại khung **2. Chọn thuộc tính metadata cần hiển thị**: tick chọn các thuộc tính mong muốn (hoặc bấm nhanh **Cơ bản (5)** / **Tất cả**).
5. Nhấn **Hiển thị Metadata** để xem kết quả trên 3 tab (**Bảng tổng hợp**, **Chi tiết theo lớp**, **JSON**).
6. Sử dụng **Sao chép** hoặc **Xuất CSV... / Xuất JSON... / Xuất HTML...** để lưu báo cáo.
7. **Đối chiếu trực tiếp trong QGIS:** nhấp chuột phải vào một lớp trên bảng **Layers** → **Properties → Information** và **Fields** để xác minh tên lớp, Geometry, CRS, Feature count, danh sách trường & kiểu dữ liệu, Extent, Source và Encoding.

---

## Phát triển, đóng gói & kiểm thử

### Clone repository

```powershell
git clone https://github.com/Hy3b/vector-metadata-viewer.git
cd vector-metadata-viewer
```

### Các lệnh thường dùng

```powershell
# 1. Tạo lại icon.png và project mẫu BanDoLuoiDienBacNinh_Mau.qgz (chỉ dùng Python stdlib)
python scripts/generate_assets.py

# 2. Kiểm tra metadata.txt, icon PNG, compile Python và đóng gói dist/vector_metadata_viewer.zip
python scripts/package_plugin.py

# 3. Chạy bộ kiểm thử tự động (yêu cầu pytest)
python -m pytest -v
```

### Phạm vi bộ kiểm thử tự động (13 test cases)

| Tệp test | Số test | Nội dung kiểm thử |
|---|:---:|---|
| `tests/test_metadata_extractor.py` | 5 | Lọc lớp vector & giữ thứ tự Layer Tree/khử trùng lặp; thông tin project rỗng/có dữ liệu; trích xuất đủ 10 thuộc tính trên dữ liệu Bắc Ninh; trích xuất chọn lọc; các ca biên (`Invalid CRS`, `featureCount < 0`, extent rỗng, `NoGeometry`). |
| `tests/test_packaging_and_sample.py` | 2 | Cấu trúc gói `dist/vector_metadata_viewer.zip`, không chứa `__pycache__`/`.pyc`, kiểm tra `metadata.txt`; tính hợp lệ của `BanDoLuoiDienBacNinh_Mau.qgz` và 4 tệp GeoJSON tham chiếu. |
| `tests/test_plugin_lifecycle.py` | 2 | Tương thích enum Qt5 & Qt6 trong `qt_compat.py`; vòng đời plugin `classFactory` → `initGui` → `run` → `unload`. |
| `tests/test_report_formatter.py` | 4 | Khớp cột/dòng bảng theo thuộc tính đã chọn; render HTML chọn lọc & chống XSS; render/xuất JSON, CSV (`utf-8-sig`), HTML; làm sạch ký tự `\n`/`\t` khi xuất TSV. |

---

## Tương thích & xử lý ngoại lệ

- **Hỗ trợ song song Qt5 (QGIS 3) & Qt6 (QGIS 4):** toàn bộ enum và `QAction` đều đi qua `qt_compat.py`, tránh lỗi `AttributeError` khi QGIS chuyển sang PyQt6.
- **Đếm đối tượng dự phòng:** khi provider trả về `featureCount() < 0` hoặc `None`, plugin tự động lặp qua `getFeatures()` để đếm thực tế.
- **An toàn với dữ liệu thiếu/lỗi:** mọi truy cập API QGIS đều bọc qua `_safe_call()` để xử lý êm đẹp các lớp có CRS không hợp lệ, phạm vi không gian rỗng, lớp bảng không có hình học (`NoGeometry`), thiếu `LayerMetadata`, hoặc thiếu `hasSpatialIndex`.
- **Bảo mật hiển thị HTML:** mọi giá trị động đưa vào báo cáo HTML đều được escape qua `html.escape(..., quote=True)`.
- **Không rò rỉ signal:** `VectorMetadataDialog` tự động ngắt kết nối signal của `QgsProject` trong `closeEvent()` và `cleanup()` khi unload plugin.

---

## Thông tin thêm

- **Cấu hình plugin:** chỉnh sửa trong `vector_metadata_viewer/metadata.txt` (lưu ý `author` và `email` hiện đang là giá trị mẫu `GIS Developer` / `developer@example.com`, bạn có thể cập nhật khi phát hành lên QGIS Plugin Repository).
- **Báo lỗi & đóng góp:** tạo issue tại https://github.com/Hy3b/vector-metadata-viewer/issues.
