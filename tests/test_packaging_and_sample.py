"""Tests for packaged plugin ZIP and sample BanDoLuoiDienBacNinh_Mau.qgz project."""

from __future__ import annotations

import configparser
import json
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
DIST_ZIP = ROOT_DIR / "dist" / "vector_metadata_viewer.zip"
SAMPLE_DIR = ROOT_DIR / "sample_data"
SAMPLE_QGZ = SAMPLE_DIR / "BanDoLuoiDienBacNinh_Mau.qgz"


def test_packaged_plugin_zip_structure_and_metadata():
    assert DIST_ZIP.is_file(), f"Missing packaged ZIP: {DIST_ZIP}"

    with zipfile.ZipFile(DIST_ZIP, "r") as zf:
        names = set(zf.namelist())
        expected = {
            "vector_metadata_viewer/__init__.py",
            "vector_metadata_viewer/metadata.txt",
            "vector_metadata_viewer/icon.png",
            "vector_metadata_viewer/qt_compat.py",
            "vector_metadata_viewer/metadata_extractor.py",
            "vector_metadata_viewer/report_formatter.py",
            "vector_metadata_viewer/dialog.py",
            "vector_metadata_viewer/plugin.py",
        }
        assert expected.issubset(names)
        assert not any("__pycache__" in n or n.endswith(".pyc") for n in names)

        meta_text = zf.read("vector_metadata_viewer/metadata.txt").decode("utf-8")
        parser = configparser.ConfigParser()
        parser.read_string(meta_text)
        assert parser["general"]["name"] == "Vector Metadata Viewer"
        assert parser["general"]["supportsQt6"] == "True"
        assert parser["general"]["qgisMinimumVersion"] == "3.16"


def test_sample_qgz_and_geojson_layers():
    assert SAMPLE_QGZ.is_file(), f"Missing sample QGZ: {SAMPLE_QGZ}"

    with zipfile.ZipFile(SAMPLE_QGZ, "r") as zf:
        qgs_files = [n for n in zf.namelist() if n.endswith(".qgs")]
        assert len(qgs_files) == 1
        qgs_xml = zf.read(qgs_files[0]).decode("utf-8")

    root = ET.fromstring(qgs_xml)
    assert root.attrib.get("projectname") == "BanDoLuoiDienBacNinh_Mau"

    datasources = [el.text for el in root.findall("./projectlayers/maplayer/datasource")]
    assert len(datasources) == 4

    for rel_src in datasources:
        layer_path = (SAMPLE_DIR / rel_src).resolve()
        assert layer_path.is_file(), f"Missing referenced layer file: {layer_path}"
        data = json.loads(layer_path.read_text(encoding="utf-8"))
        assert data["type"] == "FeatureCollection"
        assert len(data["features"]) >= 3
        for feat in data["features"]:
            assert feat["geometry"]["type"] in {
                "Point",
                "LineString",
                "MultiLineString",
                "Polygon",
            }
            assert len(feat["properties"]) >= 4
