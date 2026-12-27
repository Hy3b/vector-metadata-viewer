"""Unit tests for vector_metadata_viewer.metadata_extractor."""

from __future__ import annotations

from tests.fakes import (
    FakeCRS,
    FakeDataProvider,
    FakeExtent,
    FakeField,
    FakeProject,
    FakeRasterLayer,
    FakeVectorLayer,
    build_bac_ninh_sample_project,
)
from vector_metadata_viewer.metadata_extractor import (
    METADATA_ATTRIBUTES,
    extract_layer_metadata,
    extract_selected_metadata,
    get_default_attribute_keys,
    get_project_info,
    get_project_vector_layers,
    is_vector_layer,
)


def test_project_vector_filtering_preserves_order_and_deduplicates():
    project = build_bac_ninh_sample_project()
    # Add duplicate entry in mapLayers to verify deduplication
    tram = project.mapLayers()["tram_110kv"]
    extra_vector = FakeVectorLayer("extra_pt", "CotDien_22kV", geom_type=0, feature_count=40)
    project._map_layers["tram_dup"] = tram
    project._map_layers["extra_pt"] = extra_vector

    layers = get_project_vector_layers(project)
    ids = [lyr.id() for lyr in layers]

    assert ids == ["tram_110kv", "dd_22kv", "huyen_bn", "extra_pt"]
    assert all(is_vector_layer(lyr) for lyr in layers)
    assert not is_vector_layer(FakeRasterLayer("r1", "Basemap"))


def test_get_project_info_and_empty_project():
    project = build_bac_ninh_sample_project()
    info = get_project_info(project)
    assert info["base_name"] == "BanDoLuoiDienBacNinh.qgz"
    assert info["vector_layer_count"] == 3
    assert info["total_layers"] == 4
    assert "EPSG:3405" in info["crs"]

    empty = FakeProject(title="", file_name="", tree_layers=[], map_layers={})
    empty_info = get_project_info(empty)
    assert empty_info["base_name"] == "Project chưa lưu"
    assert empty_info["vector_layer_count"] == 0
    assert get_project_vector_layers(empty) == []


def test_extract_all_metadata_attributes_for_bac_ninh_layers():
    project = build_bac_ninh_sample_project()
    layers = get_project_vector_layers(project)
    records = extract_selected_metadata(layers, [a["key"] for a in METADATA_ATTRIBUTES])

    assert len(records) == 3

    tram = records[0]
    assert tram["layer_name"] == "TramBienAp_110kV"
    assert tram["geometry_type"]["geometry_category"] == "Point"
    assert "Điểm" in tram["geometry_type"]["display"]
    assert tram["crs"]["authid"] == "EPSG:3405"
    assert "Phép chiếu" in tram["crs"]["display"]
    assert "mét" in tram["crs"]["display"]
    assert tram["feature_count"]["count"] == 12
    assert tram["feature_count"]["display"] == "12"

    fields = tram["fields"]
    assert [f["name"] for f in fields] == [
        "ma_tram",
        "ten_tram",
        "cong_suat_mva",
        "nam_van_hanh",
    ]
    assert fields[0]["type_display"] == "String(20)"
    assert fields[1]["alias"] == "Tên trạm biến áp"
    assert fields[2]["type_display"] == "Real(10, 2)"
    assert fields[3]["type_display"] == "Integer"

    assert tram["extent"]["is_empty"] is False
    assert "601200.5" in tram["extent"]["display"]
    assert tram["source"]["provider"] == "ogr"
    assert tram["encoding"] == "UTF-8"
    assert "Trạm biến áp 110kV tỉnh Bắc Ninh" in tram["qgis_metadata"]["display"]
    assert "Định dạng: GPKG" in tram["storage_info"]["display"]
    assert "Chỉ mục không gian: Có" in tram["storage_info"]["display"]

    # Check Polygon & WGS84 layer
    huyen = records[2]
    assert huyen["geometry_type"]["geometry_category"] == "Polygon"
    assert "Vùng" in huyen["geometry_type"]["display"]
    assert huyen["crs"]["authid"] == "EPSG:4326"
    assert "Địa lý" in huyen["crs"]["display"]
    assert "độ" in huyen["crs"]["display"]
    assert "Chỉ mục không gian: Không" in huyen["storage_info"]["display"]


def test_selective_attribute_extraction_includes_only_requested_keys():
    project = build_bac_ninh_sample_project()
    tram = get_project_vector_layers(project)[0]

    core_keys = get_default_attribute_keys(core_only=True)
    assert core_keys == ["layer_name", "geometry_type", "crs", "feature_count", "fields"]

    rec = extract_layer_metadata(tram, ["fields", "layer_name"])
    assert list(rec.keys()) == ["layer_id", "layer_name", "fields"]
    assert "crs" not in rec
    assert "extent" not in rec


def test_edge_cases_invalid_crs_negative_count_empty_extent_no_geometry():
    edge_layer = FakeVectorLayer(
        layer_id="bang_thong_ke",
        name="BangThongKeTram",
        geom_type=4,
        wkb_type="NoGeometry",
        crs=FakeCRS("", "", _valid=False),
        feature_count=-1,
        features=[1, 2, 3, 4, 5],
        fields=[FakeField("id", "Integer64")],
        extent=FakeExtent(_empty=True),
        data_provider=FakeDataProvider("memory", "", "Memory storage", 2),
        is_spatial=False,
        read_only=True,
    )

    rec = extract_layer_metadata(edge_layer)
    assert rec["geometry_type"]["geometry_category"] == "NoGeometry"
    assert "Không hình học" in rec["geometry_type"]["display"]
    assert rec["crs"]["is_valid"] is False
    assert "Chưa xác định" in rec["crs"]["display"]
    assert rec["feature_count"]["count"] == 5
    assert rec["extent"]["is_empty"] is True
    assert rec["encoding"] == "Không xác định"
    assert rec["storage_info"]["spatial_index"] == "Không rõ"
    assert "Chỉ đọc: Có" in rec["storage_info"]["display"]
