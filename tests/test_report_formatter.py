"""Unit tests for vector_metadata_viewer.report_formatter."""

from __future__ import annotations

import csv
import json
from datetime import datetime

from tests.fakes import FakeField, FakeVectorLayer, build_bac_ninh_sample_project
from vector_metadata_viewer.metadata_extractor import (
    extract_layer_metadata,
    extract_selected_metadata,
    get_project_info,
    get_project_vector_layers,
)
from vector_metadata_viewer.report_formatter import (
    build_table_data,
    export_csv,
    export_html,
    export_json,
    format_table_as_tsv,
    render_html_report,
    render_json_report,
)


def test_build_table_data_matches_selected_keys():
    project = build_bac_ninh_sample_project()
    layers = get_project_vector_layers(project)
    keys = ["layer_name", "geometry_type", "feature_count"]
    records = extract_selected_metadata(layers, keys)

    headers, rows = build_table_data(records, keys)
    assert headers == ["Tên lớp", "Kiểu hình học", "Số đối tượng"]
    assert len(rows) == 3
    assert rows[0][0] == "TramBienAp_110kV"
    assert "Điểm" in rows[0][1]
    assert rows[0][2] == "12"


def test_render_html_report_selective_and_xss_safe():
    xss_layer = FakeVectorLayer(
        layer_id="xss_1",
        name='<script>alert("xss")</script>',
        geom_type=0,
        feature_count=1,
        fields=[FakeField('col"<x>', "String", 50)],
    )
    project_info = {
        "base_name": 'Test & "Project"',
        "file_name": "C:/test/<proj>.qgz",
        "crs": "EPSG:4326 - WGS 84",
    }
    keys = ["layer_name", "fields"]
    records = [extract_layer_metadata(xss_layer, keys)]

    html_doc = render_html_report(
        project_info, records, keys, generated_at=datetime(2026, 12, 15, 19, 30, 0)
    )
    assert "<script>alert" not in html_doc
    assert "&lt;script&gt;alert(&quot;xss&quot;)&lt;/script&gt;" in html_doc
    assert "Test &amp; &quot;Project&quot;" in html_doc
    assert '<table class="fields-table">' in html_doc
    assert "Hệ tọa độ (CRS)" not in html_doc

    # Omit fields table when fields not selected
    no_fields_html = render_html_report(
        project_info,
        [extract_layer_metadata(xss_layer, ["layer_name"])],
        ["layer_name"],
    )
    assert '<table class="fields-table">' not in no_fields_html


def test_render_json_and_export_files(tmp_path):
    project = build_bac_ninh_sample_project()
    project_info = get_project_info(project)
    layers = get_project_vector_layers(project)
    keys = ["layer_name", "geometry_type", "crs", "feature_count", "fields"]
    records = extract_selected_metadata(layers, keys)

    json_text = render_json_report(project_info, records, keys)
    parsed = json.loads(json_text)
    assert parsed["layer_count"] == 3
    assert [a["key"] for a in parsed["selected_attributes"]] == keys
    assert parsed["layers"][0]["layer_name"] == "TramBienAp_110kV"
    assert "extent" not in parsed["layers"][0]

    csv_path = tmp_path / "out.csv"
    json_path = tmp_path / "out.json"
    html_path = tmp_path / "out.html"

    export_csv(str(csv_path), records, keys)
    export_json(str(json_path), project_info, records, keys)
    export_html(str(html_path), project_info, records, keys)

    # Verify UTF-8 BOM on CSV for Excel compatibility
    raw_csv = csv_path.read_bytes()
    assert raw_csv.startswith(b"\xef\xbb\xbf")

    with open(csv_path, "r", encoding="utf-8-sig", newline="") as fh:
        csv_rows = list(csv.reader(fh))
    assert len(csv_rows) == 4  # header + 3 layers
    assert csv_rows[0] == [
        "Tên lớp",
        "Kiểu hình học",
        "Hệ tọa độ (CRS)",
        "Số đối tượng",
        "Trường thuộc tính & kiểu dữ liệu",
    ]
    assert csv_rows[1][0] == "TramBienAp_110kV"

    parsed_file = json.loads(json_path.read_text(encoding="utf-8"))
    assert parsed_file["project"]["base_name"] == "BanDoLuoiDienBacNinh.qgz"
    assert "TramBienAp_110kV" in html_path.read_text(encoding="utf-8")


def test_format_table_as_tsv_sanitizes_newlines_and_tabs():
    layer = FakeVectorLayer(
        layer_id="tsv_1",
        name="Tram\nBien\tAp",
        geom_type=0,
        feature_count=4,
    )
    keys = ["layer_name", "geometry_type", "feature_count"]
    records = [extract_layer_metadata(layer, keys)]
    tsv = format_table_as_tsv(records, keys)
    lines = tsv.split("\n")
    assert len(lines) == 2
    assert lines[0] == "Tên lớp\tKiểu hình học\tSố đối tượng"
    cols = lines[1].split("\t")
    assert len(cols) == 3
    assert cols[0] == "Tram Bien Ap"
    assert cols[2] == "4"
