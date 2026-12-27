"""Generate plugin icon.png and sample BanDoLuoiDienBacNinh_Mau.qgz project."""

from __future__ import annotations

import json
import os
import struct
import uuid
import zipfile
import zlib
from pathlib import Path
from xml.sax.saxutils import escape

ROOT_DIR = Path(__file__).resolve().parent.parent
PLUGIN_DIR = ROOT_DIR / "vector_metadata_viewer"
SAMPLE_DIR = ROOT_DIR / "sample_data"
LAYERS_DIR = SAMPLE_DIR / "layers"


def _write_png(path: Path, width: int, height: int, pixels: bytearray) -> None:
    """Write an RGBA pixel buffer (width*height*4 bytes) to a PNG file using stdlib."""
    raw = bytearray()
    stride = width * 4
    for y in range(height):
        raw.append(0)  # filter type 0
        start = y * stride
        raw.extend(pixels[start : start + stride])

    def chunk(tag: bytes, data: bytes) -> bytes:
        crc = zlib.crc32(tag + data) & 0xFFFFFFFF
        return struct.pack(">I", len(data)) + tag + data + struct.pack(">I", crc)

    ihdr = struct.pack(">IIBBBBB", width, height, 8, 6, 0, 0, 0)
    idat = zlib.compress(bytes(raw), level=9)
    png_bytes = b"".join(
        [
            b"\x89PNG\r\n\x1a\n",
            chunk(b"IHDR", ihdr),
            chunk(b"IDAT", idat),
            chunk(b"IEND", b""),
        ]
    )
    path.write_bytes(png_bytes)


def generate_icon(path: Path) -> None:
    """Create a 64x64 RGBA GIS vector metadata icon."""
    w, h = 64, 64
    buf = bytearray(w * h * 4)

    def blend_pixel(x: int, y: int, r: int, g: int, b: int, a: int = 255) -> None:
        if not (0 <= x < w and 0 <= y < h):
            return
        idx = (y * w + x) * 4
        if a == 255:
            buf[idx : idx + 4] = bytes((r, g, b, 255))
            return
        src_a = a / 255.0
        dst_a = buf[idx + 3] / 255.0
        out_a = src_a + dst_a * (1.0 - src_a)
        if out_a <= 0:
            return
        for c_i, src_c in enumerate((r, g, b)):
            dst_c = buf[idx + c_i]
            buf[idx + c_i] = int((src_c * src_a + dst_c * dst_a * (1.0 - src_a)) / out_a)
        buf[idx + 3] = int(out_a * 255)

    def fill_rounded_rect(x0: int, y0: int, x1: int, y1: int, radius: int, color: tuple) -> None:
        r, g, b, a = color
        r2 = radius * radius
        for y in range(y0, y1):
            for x in range(x0, x1):
                dx = max(0, (x0 + radius) - x, x - (x1 - 1 - radius))
                dy = max(0, (y0 + radius) - y, y - (y1 - 1 - radius))
                if dx * dx + dy * dy <= r2:
                    blend_pixel(x, y, r, g, b, a)

    def fill_circle(cx: int, cy: int, rad: int, color: tuple) -> None:
        r, g, b, a = color
        rad2 = rad * rad
        for y in range(cy - rad, cy + rad + 1):
            for x in range(cx - rad, cx + rad + 1):
                if (x - cx) ** 2 + (y - cy) ** 2 <= rad2:
                    blend_pixel(x, y, r, g, b, a)

    def draw_line(x0: int, y0: int, x1: int, y1: int, thickness: int, color: tuple) -> None:
        steps = max(abs(x1 - x0), abs(y1 - y0), 1) * 2
        for i in range(steps + 1):
            t = i / steps
            px = int(round(x0 + (x1 - x0) * t))
            py = int(round(y0 + (y1 - y0) * t))
            fill_circle(px, py, thickness, color)

    # Background rounded badge (deep blue gradient)
    fill_rounded_rect(2, 2, 62, 62, 12, (29, 78, 216, 255))
    fill_rounded_rect(5, 5, 59, 59, 10, (30, 64, 175, 255))

    # Map / document card on left-center
    fill_rounded_rect(10, 11, 44, 51, 5, (248, 250, 252, 255))

    # Vector polyline & nodes inside card
    draw_line(16, 40, 25, 28, 1, (14, 116, 144, 255))
    draw_line(25, 28, 37, 33, 1, (14, 116, 144, 255))
    fill_circle(16, 40, 3, (239, 68, 68, 255))
    fill_circle(25, 28, 3, (245, 158, 11, 255))
    fill_circle(37, 33, 3, (16, 185, 129, 255))

    # Metadata text lines at top of card
    fill_rounded_rect(15, 16, 38, 19, 1, (59, 130, 246, 255))
    fill_rounded_rect(15, 21, 31, 23, 1, (148, 163, 184, 255))

    # Magnifying glass / inspect badge in bottom-right
    fill_circle(46, 46, 11, (255, 255, 255, 255))
    fill_circle(46, 46, 9, (15, 118, 110, 255))
    fill_circle(46, 46, 6, (236, 253, 245, 255))
    draw_line(53, 53, 59, 59, 2, (255, 255, 255, 255))

    _write_png(path, w, h, buf)


def _write_geojson(path: Path, name: str, features: list) -> None:
    payload = {
        "type": "FeatureCollection",
        "name": name,
        "crs": {
            "type": "name",
            "properties": {"name": "urn:ogc:def:crs:OGC:1.3:CRS84"},
        },
        "features": features,
    }
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8")


def generate_sample_layers() -> list:
    """Create 4 realistic Bac Ninh power-grid GeoJSON layers."""
    LAYERS_DIR.mkdir(parents=True, exist_ok=True)

    tram_features = [
        {
            "type": "Feature",
            "properties": {
                "ma_tram": "TBA_BN01",
                "ten_tram": "Trạm biến áp 110kV Bắc Ninh 1",
                "cap_dien_ap_kv": 110,
                "cong_suat_mva": 126.0,
                "huyen": "TP. Bắc Ninh",
                "nam_van_hanh": 2012,
            },
            "geometry": {"type": "Point", "coordinates": [106.0763, 21.1861]},
        },
        {
            "type": "Feature",
            "properties": {
                "ma_tram": "TBA_TS01",
                "ten_tram": "Trạm biến áp 110kV Từ Sơn",
                "cap_dien_ap_kv": 110,
                "cong_suat_mva": 126.0,
                "huyen": "TP. Từ Sơn",
                "nam_van_hanh": 2015,
            },
            "geometry": {"type": "Point", "coordinates": [105.9612, 21.1165]},
        },
        {
            "type": "Feature",
            "properties": {
                "ma_tram": "TBA_QV01",
                "ten_tram": "Trạm biến áp 110kV Quế Võ",
                "cap_dien_ap_kv": 110,
                "cong_suat_mva": 189.0,
                "huyen": "TX. Quế Võ",
                "nam_van_hanh": 2018,
            },
            "geometry": {"type": "Point", "coordinates": [106.1538, 21.1534]},
        },
        {
            "type": "Feature",
            "properties": {
                "ma_tram": "TBA_YP01",
                "ten_tram": "Trạm biến áp 110kV Yên Phong",
                "cap_dien_ap_kv": 110,
                "cong_suat_mva": 252.0,
                "huyen": "Huyện Yên Phong",
                "nam_van_hanh": 2020,
            },
            "geometry": {"type": "Point", "coordinates": [105.9844, 21.2018]},
        },
    ]
    _write_geojson(LAYERS_DIR / "TramBienAp_110kV.geojson", "TramBienAp_110kV", tram_features)

    dd110_features = [
        {
            "type": "Feature",
            "properties": {
                "ma_tuyen": "DZ110_BN_TS",
                "ten_tuyen": "Đường dây 110kV Bắc Ninh - Từ Sơn",
                "cap_dien_ap_kv": 110,
                "chieu_dai_km": 14.8,
                "loai_day": "ACSR-240/32",
                "trang_thai": "Đang vận hành",
            },
            "geometry": {
                "type": "LineString",
                "coordinates": [[106.0763, 21.1861], [106.0200, 21.1510], [105.9612, 21.1165]],
            },
        },
        {
            "type": "Feature",
            "properties": {
                "ma_tuyen": "DZ110_BN_QV",
                "ten_tuyen": "Đường dây 110kV Bắc Ninh - Quế Võ",
                "cap_dien_ap_kv": 110,
                "chieu_dai_km": 9.6,
                "loai_day": "ACSR-300/39",
                "trang_thai": "Đang vận hành",
            },
            "geometry": {
                "type": "LineString",
                "coordinates": [[106.0763, 21.1861], [106.1150, 21.1700], [106.1538, 21.1534]],
            },
        },
        {
            "type": "Feature",
            "properties": {
                "ma_tuyen": "DZ110_BN_YP",
                "ten_tuyen": "Đường dây 110kV Bắc Ninh - Yên Phong",
                "cap_dien_ap_kv": 110,
                "chieu_dai_km": 11.2,
                "loai_day": "ACSR-240/32",
                "trang_thai": "Đang vận hành",
            },
            "geometry": {
                "type": "LineString",
                "coordinates": [[106.0763, 21.1861], [106.0320, 21.1945], [105.9844, 21.2018]],
            },
        },
    ]
    _write_geojson(LAYERS_DIR / "DuongDay_110kV.geojson", "DuongDay_110kV", dd110_features)

    dd22_features = [
        {
            "type": "Feature",
            "properties": {
                "ma_xuat_tuyen": "XT471_BN1",
                "ten_xuat_tuyen": "Xuất tuyến 22kV 471 Bắc Ninh",
                "tram_nguon": "TBA_BN01",
                "chieu_dai_km": 6.4,
                "so_cot": 82,
            },
            "geometry": {
                "type": "MultiLineString",
                "coordinates": [
                    [[106.0763, 21.1861], [106.0850, 21.1790]],
                    [[106.0850, 21.1790], [106.0935, 21.1740]],
                ],
            },
        },
        {
            "type": "Feature",
            "properties": {
                "ma_xuat_tuyen": "XT473_TS",
                "ten_xuat_tuyen": "Xuất tuyến 22kV 473 Từ Sơn",
                "tram_nguon": "TBA_TS01",
                "chieu_dai_km": 8.1,
                "so_cot": 105,
            },
            "geometry": {
                "type": "MultiLineString",
                "coordinates": [
                    [[105.9612, 21.1165], [105.9720, 21.1230]],
                ],
            },
        },
        {
            "type": "Feature",
            "properties": {
                "ma_xuat_tuyen": "XT475_QV",
                "ten_xuat_tuyen": "Xuất tuyến 22kV 475 Quế Võ",
                "tram_nguon": "TBA_QV01",
                "chieu_dai_km": 9.3,
                "so_cot": 118,
            },
            "geometry": {
                "type": "MultiLineString",
                "coordinates": [
                    [[106.1538, 21.1534], [106.1650, 21.1480]],
                ],
            },
        },
    ]
    _write_geojson(LAYERS_DIR / "DuongDay_22kV.geojson", "DuongDay_22kV", dd22_features)

    huyen_features = [
        {
            "type": "Feature",
            "properties": {
                "ma_huyen": "256",
                "ten_huyen": "Thành phố Bắc Ninh",
                "dien_tich_km2": 82.6,
                "dan_so": 265000,
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [106.03, 21.15],
                        [106.12, 21.15],
                        [106.12, 21.22],
                        [106.03, 21.22],
                        [106.03, 21.15],
                    ]
                ],
            },
        },
        {
            "type": "Feature",
            "properties": {
                "ma_huyen": "261",
                "ten_huyen": "Thành phố Từ Sơn",
                "dien_tich_km2": 61.1,
                "dan_so": 202000,
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [105.92, 21.08],
                        [106.01, 21.08],
                        [106.01, 21.15],
                        [105.92, 21.15],
                        [105.92, 21.08],
                    ]
                ],
            },
        },
        {
            "type": "Feature",
            "properties": {
                "ma_huyen": "259",
                "ten_huyen": "Thị xã Quế Võ",
                "dien_tich_km2": 155.1,
                "dan_so": 218000,
            },
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [106.12, 21.11],
                        [106.23, 21.11],
                        [106.23, 21.19],
                        [106.12, 21.19],
                        [106.12, 21.11],
                    ]
                ],
            },
        },
    ]
    _write_geojson(
        LAYERS_DIR / "RanhGioiHuyen_BacNinh.geojson",
        "RanhGioiHuyen_BacNinh",
        huyen_features,
    )

    return [
        {
            "id": f"TramBienAp_110kV_{uuid.uuid4().hex[:8]}",
            "name": "TramBienAp_110kV",
            "source": "./layers/TramBienAp_110kV.geojson",
            "geometry": "Point",
        },
        {
            "id": f"DuongDay_110kV_{uuid.uuid4().hex[:8]}",
            "name": "DuongDay_110kV",
            "source": "./layers/DuongDay_110kV.geojson",
            "geometry": "Line",
        },
        {
            "id": f"DuongDay_22kV_{uuid.uuid4().hex[:8]}",
            "name": "DuongDay_22kV",
            "source": "./layers/DuongDay_22kV.geojson",
            "geometry": "Line",
        },
        {
            "id": f"RanhGioiHuyen_BacNinh_{uuid.uuid4().hex[:8]}",
            "name": "RanhGioiHuyen_BacNinh",
            "source": "./layers/RanhGioiHuyen_BacNinh.geojson",
            "geometry": "Polygon",
        },
    ]


def generate_qgz(layers: list, qgz_path: Path) -> None:
    """Create a valid QGIS 3 .qgz archive containing BanDoLuoiDienBacNinh_Mau.qgs."""
    tree_layers = []
    map_layers = []

    for lyr in layers:
        lid = escape(lyr["id"])
        name = escape(lyr["name"])
        src = escape(lyr["source"])
        geom = escape(lyr["geometry"])

        tree_layers.append(
            f'    <layer-tree-layer id="{lid}" name="{name}" checked="Qt::Checked" '
            f'expanded="1" providerKey="ogr" source="{src}"/>'
        )
        map_layers.append(
            f'    <maplayer type="vector" geometry="{geom}" autoRefreshEnabled="0" readOnly="0">\n'
            f"      <id>{lid}</id>\n"
            f"      <datasource>{src}</datasource>\n"
            f"      <layername>{name}</layername>\n"
            f"      <provider encoding=\"UTF-8\">ogr</provider>\n"
            f"      <srs>\n"
            f"        <spatialrefsys>\n"
            f"          <authid>EPSG:4326</authid>\n"
            f"          <description>WGS 84</description>\n"
            f"        </spatialrefsys>\n"
            f"      </srs>\n"
            f"    </maplayer>"
        )

    qgs_xml = (
        '<!DOCTYPE qgis PUBLIC "http://mrcc.com/qgis.dtd" "SYSTEM">\n'
        '<qgis projectname="BanDoLuoiDienBacNinh_Mau" version="3.34.0-Prizren">\n'
        "  <title>BanDoLuoiDienBacNinh_Mau</title>\n"
        "  <projectCrs>\n"
        "    <spatialrefsys>\n"
        "      <authid>EPSG:4326</authid>\n"
        "      <description>WGS 84</description>\n"
        "    </spatialrefsys>\n"
        "  </projectCrs>\n"
        "  <layer-tree-group>\n"
        + "\n".join(tree_layers)
        + "\n  </layer-tree-group>\n"
        "  <projectlayers>\n"
        + "\n".join(map_layers)
        + "\n  </projectlayers>\n"
        "</qgis>\n"
    )

    SAMPLE_DIR.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(qgz_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("BanDoLuoiDienBacNinh_Mau.qgs", qgs_xml.encode("utf-8"))


def main() -> None:
    icon_path = PLUGIN_DIR / "icon.png"
    generate_icon(icon_path)
    layers = generate_sample_layers()
    qgz_path = SAMPLE_DIR / "BanDoLuoiDienBacNinh_Mau.qgz"
    generate_qgz(layers, qgz_path)
    print(f"Generated icon: {icon_path}")
    print(f"Generated sample project: {qgz_path}")


if __name__ == "__main__":
    main()
