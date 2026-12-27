"""Pure metadata extraction helpers for QGIS vector layers.

Works both inside QGIS (using ``qgis.core``) and in standalone Python tests
with fake/mock layer objects.
"""

from __future__ import annotations

import os
from typing import Any, Dict, Iterable, List, Optional

try:
    from qgis.core import (
        QgsMapLayerType,
        QgsProject,
        QgsUnitTypes,
        QgsVectorLayer,
        QgsWkbTypes,
    )

    HAS_QGIS = True
except ImportError:  # pragma: no cover - exercised in standalone test runs
    QgsMapLayerType = None
    QgsProject = None
    QgsUnitTypes = None
    QgsVectorLayer = None
    QgsWkbTypes = None
    HAS_QGIS = False


METADATA_ATTRIBUTES: List[Dict[str, Any]] = [
    {
        "key": "layer_name",
        "label": "Tên lớp",
        "description": "Tên hiển thị của lớp vector trong bảng Layers của QGIS.",
        "default_selected": True,
        "is_core": True,
    },
    {
        "key": "geometry_type",
        "label": "Kiểu hình học",
        "description": "Loại hình học tổng quát (Điểm/Đường/Vùng) và kiểu WKB chi tiết.",
        "default_selected": True,
        "is_core": True,
    },
    {
        "key": "crs",
        "label": "Hệ tọa độ (CRS)",
        "description": "Mã EPSG/AuthID, mô tả, loại hệ tọa độ và đơn vị đo.",
        "default_selected": True,
        "is_core": True,
    },
    {
        "key": "feature_count",
        "label": "Số đối tượng",
        "description": "Tổng số đối tượng (features) có trong lớp vector.",
        "default_selected": True,
        "is_core": True,
    },
    {
        "key": "fields",
        "label": "Trường thuộc tính & kiểu dữ liệu",
        "description": "Danh sách tên trường, kiểu dữ liệu, độ dài, độ chính xác và alias.",
        "default_selected": True,
        "is_core": True,
    },
    {
        "key": "extent",
        "label": "Phạm vi không gian (Extent)",
        "description": "Tọa độ bao (Xmin, Ymin, Xmax, Ymax) và kích thước vùng phủ.",
        "default_selected": True,
        "is_core": False,
    },
    {
        "key": "source",
        "label": "Nguồn dữ liệu & Provider",
        "description": "Data provider (ogr, postgres, memory...) và đường dẫn/chuỗi nguồn.",
        "default_selected": True,
        "is_core": False,
    },
    {
        "key": "encoding",
        "label": "Bảng mã (Encoding)",
        "description": "Bảng mã ký tự của nguồn dữ liệu thuộc tính (ví dụ UTF-8).",
        "default_selected": False,
        "is_core": False,
    },
    {
        "key": "qgis_metadata",
        "label": "Metadata chuẩn QGIS",
        "description": "Tiêu đề, tóm tắt, từ khóa, bản quyền và liên hệ trong Layer Metadata.",
        "default_selected": False,
        "is_core": False,
    },
    {
        "key": "storage_info",
        "label": "Thông tin lưu trữ & trạng thái",
        "description": "Trạng thái hợp lệ, chỉ đọc, loại lưu trữ và chỉ mục không gian.",
        "default_selected": False,
        "is_core": False,
    },
]

_ATTRIBUTE_INDEX = {item["key"]: idx for idx, item in enumerate(METADATA_ATTRIBUTES)}
_ATTRIBUTE_MAP = {item["key"]: item for item in METADATA_ATTRIBUTES}

_GEOMETRY_CATEGORY_LABELS = {
    "Point": "Điểm",
    "Line": "Đường",
    "Polygon": "Vùng",
    "NoGeometry": "Không hình học",
    "Unknown": "Không xác định",
}

_UNIT_LABELS = {
    "meters": "mét",
    "kilometers": "km",
    "feet": "feet",
    "miles": "dặm",
    "degrees": "độ",
    "unknown": "không xác định",
}


def get_attribute_spec(key: str) -> Optional[Dict[str, Any]]:
    """Return metadata attribute specification by key."""
    return _ATTRIBUTE_MAP.get(key)


def get_default_attribute_keys(core_only: bool = False) -> List[str]:
    """Return ordered default attribute keys."""
    if core_only:
        return [item["key"] for item in METADATA_ATTRIBUTES if item["is_core"]]
    return [item["key"] for item in METADATA_ATTRIBUTES if item["default_selected"]]


def normalize_selected_keys(selected_keys: Optional[Iterable[str]]) -> List[str]:
    """Normalize selected attribute keys into canonical METADATA_ATTRIBUTES order."""
    if selected_keys is None:
        return [item["key"] for item in METADATA_ATTRIBUTES]
    seen = set()
    valid = []
    for key in selected_keys:
        if key in _ATTRIBUTE_MAP and key not in seen:
            seen.add(key)
            valid.append(key)
    valid.sort(key=lambda k: _ATTRIBUTE_INDEX[k])
    return valid


def _safe_call(obj: Any, method_name: str, *args, default: Any = None) -> Any:
    """Safely invoke a method or read an attribute if present."""
    if obj is None:
        return default
    attr = getattr(obj, method_name, None)
    if attr is None:
        return default
    try:
        return attr(*args) if callable(attr) else attr
    except Exception:
        return default


def is_vector_layer(layer: Any) -> bool:
    """Return True if the given QGIS layer represents a vector layer."""
    if layer is None:
        return False
    if QgsVectorLayer is not None and isinstance(layer, QgsVectorLayer):
        return True
    layer_type = _safe_call(layer, "type", default=None)
    if QgsMapLayerType is not None:
        vector_enum = getattr(QgsMapLayerType, "VectorLayer", None)
        if vector_enum is not None and layer_type == vector_enum:
            return True
    if layer_type == 0:
        return True
    if getattr(layer, "is_vector", False) is True:
        return True
    return False


def get_project_vector_layers(project: Any) -> List[Any]:
    """Return vector layers from an open project in Layer Tree order."""
    if project is None:
        return []

    ordered_layers: List[Any] = []
    seen_ids = set()

    root = _safe_call(project, "layerTreeRoot", default=None)
    tree_nodes = _safe_call(root, "findLayers", default=None) if root is not None else None
    if tree_nodes:
        for node in tree_nodes:
            layer = _safe_call(node, "layer", default=None)
            if layer is None or not is_vector_layer(layer):
                continue
            layer_id = _safe_call(layer, "id", default=None) or str(id(layer))
            if layer_id not in seen_ids:
                seen_ids.add(layer_id)
                ordered_layers.append(layer)

    map_layers = _safe_call(project, "mapLayers", default=None)
    if isinstance(map_layers, dict):
        for layer_id, layer in map_layers.items():
            if not is_vector_layer(layer):
                continue
            key = _safe_call(layer, "id", default=layer_id) or str(id(layer))
            if key not in seen_ids:
                seen_ids.add(key)
                ordered_layers.append(layer)

    return ordered_layers


def _format_crs_short(crs: Any) -> str:
    """Format a QGIS CRS into a concise string."""
    if crs is None or not _safe_call(crs, "isValid", default=False):
        return "Chưa xác định (Invalid CRS)"
    authid = (_safe_call(crs, "authid", default="") or "").strip()
    description = (_safe_call(crs, "description", default="") or "").strip()
    if authid and description:
        return f"{authid} - {description}"
    return authid or description or "Hợp lệ (không rõ mã)"


def get_project_info(project: Any) -> Dict[str, Any]:
    """Extract summary metadata for the currently open QGIS project."""
    if project is None:
        return {
            "title": "",
            "file_name": "",
            "base_name": "Không có project",
            "crs": "Chưa xác định",
            "total_layers": 0,
            "vector_layer_count": 0,
        }

    title = (_safe_call(project, "title", default="") or "").strip()
    file_name = (_safe_call(project, "fileName", default="") or "").strip()
    base_name = os.path.basename(file_name) if file_name else (title or "Project chưa lưu")
    crs = _safe_call(project, "crs", default=None)
    map_layers = _safe_call(project, "mapLayers", default={}) or {}
    vector_layers = get_project_vector_layers(project)

    return {
        "title": title,
        "file_name": file_name,
        "base_name": base_name,
        "crs": _format_crs_short(crs),
        "total_layers": len(map_layers) if isinstance(map_layers, dict) else len(vector_layers),
        "vector_layer_count": len(vector_layers),
    }


def _geometry_category_from_code(geom_type: Any) -> str:
    """Map QgsWkbTypes.GeometryType or string name to canonical category."""
    if geom_type is None:
        return "Unknown"
    if QgsWkbTypes is not None:
        mapping = {
            getattr(QgsWkbTypes, "PointGeometry", 0): "Point",
            getattr(QgsWkbTypes, "LineGeometry", 1): "Line",
            getattr(QgsWkbTypes, "PolygonGeometry", 2): "Polygon",
            getattr(QgsWkbTypes, "NullGeometry", 4): "NoGeometry",
        }
        if geom_type in mapping:
            return mapping[geom_type]
    if isinstance(geom_type, int):
        int_map = {0: "Point", 1: "Line", 2: "Polygon", 4: "NoGeometry"}
        if geom_type in int_map:
            return int_map[geom_type]
    text = str(geom_type).lower()
    if "point" in text:
        return "Point"
    if "line" in text:
        return "Line"
    if "polygon" in text:
        return "Polygon"
    if "null" in text or "nogeometry" in text or "no geometry" in text:
        return "NoGeometry"
    return "Unknown"


def extract_geometry_info(layer: Any) -> Dict[str, Any]:
    """Extract geometry category, WKB type, Z/M flags, and display label."""
    geom_type = _safe_call(layer, "geometryType", default=None)
    wkb_code = _safe_call(layer, "wkbType", default=None)

    wkb_display = ""
    has_z = False
    has_m = False

    if wkb_code is not None and QgsWkbTypes is not None:
        wkb_display = _safe_call(QgsWkbTypes, "displayString", wkb_code, default="") or ""
        has_z = bool(_safe_call(QgsWkbTypes, "hasZ", wkb_code, default=False))
        has_m = bool(_safe_call(QgsWkbTypes, "hasM", wkb_code, default=False))
    elif wkb_code is not None:
        wkb_display = str(wkb_code)
        lower_wkb = wkb_display.lower()
        has_z = lower_wkb.endswith("z") or "zm" in lower_wkb
        has_m = lower_wkb.endswith("m") or "zm" in lower_wkb

    category = _geometry_category_from_code(geom_type)
    if category == "Unknown" and wkb_display:
        category = _geometry_category_from_code(wkb_display)

    category_vi = _GEOMETRY_CATEGORY_LABELS.get(category, "Không xác định")
    if wkb_display and wkb_display.lower() != category.lower():
        display = f"{category_vi} ({wkb_display})"
    else:
        display = category_vi

    return {
        "geometry_category": category,
        "category_label": category_vi,
        "wkb_type": wkb_display or category,
        "has_z": has_z,
        "has_m": has_m,
        "display": display,
    }


def _extract_crs_units(crs: Any) -> str:
    """Extract human-readable CRS map unit name."""
    unit_val = _safe_call(crs, "mapUnits", default=None)
    if unit_val is None:
        return "không xác định"
    unit_str = ""
    if QgsUnitTypes is not None:
        unit_str = _safe_call(QgsUnitTypes, "toString", unit_val, default="") or ""
    if not unit_str:
        unit_str = str(unit_val)
    normalized = unit_str.strip().lower()
    for key, vi_label in _UNIT_LABELS.items():
        if key in normalized:
            return vi_label
    return unit_str.strip() or "không xác định"


def extract_crs_info(layer: Any) -> Dict[str, Any]:
    """Extract Coordinate Reference System details from a vector layer."""
    crs = _safe_call(layer, "crs", default=None)
    if crs is None or not _safe_call(crs, "isValid", default=False):
        return {
            "is_valid": False,
            "authid": "",
            "description": "",
            "is_geographic": None,
            "crs_kind": "Chưa xác định",
            "units": "",
            "proj4": "",
            "display": "Chưa xác định (Invalid CRS)",
        }

    authid = (_safe_call(crs, "authid", default="") or "").strip()
    description = (_safe_call(crs, "description", default="") or "").strip()
    is_geo = bool(_safe_call(crs, "isGeographic", default=False))
    crs_kind = "Địa lý (Geographic)" if is_geo else "Phép chiếu (Projected)"
    units = _extract_crs_units(crs)
    proj4 = (_safe_call(crs, "toProj4", default="") or _safe_call(crs, "toProj", default="") or "").strip()

    head = _format_crs_short(crs)
    display = f"{head} [{crs_kind}, {units}]"

    return {
        "is_valid": True,
        "authid": authid,
        "description": description,
        "is_geographic": is_geo,
        "crs_kind": crs_kind,
        "units": units,
        "proj4": proj4,
        "display": display,
    }


def extract_feature_count(layer: Any) -> Dict[str, Any]:
    """Extract feature count, falling back to feature iteration if provider returns < 0."""
    count = _safe_call(layer, "featureCount", default=None)
    if count is None or (isinstance(count, int) and count < 0):
        features = _safe_call(layer, "getFeatures", default=None)
        if features is not None:
            try:
                count = sum(1 for _ in features)
            except Exception:
                count = None
        else:
            count = None

    if count is None:
        return {"count": None, "display": "Không xác định"}
    return {"count": int(count), "display": f"{int(count):,}".replace(",", ".")}


def _format_field_type_display(type_name: str, length: int, precision: int) -> str:
    """Format a readable attribute field type signature."""
    base = type_name or "Unknown"
    if length and length > 0:
        if precision and precision > 0:
            return f"{base}({length}, {precision})"
        return f"{base}({length})"
    return base


def extract_fields_info(layer: Any) -> List[Dict[str, Any]]:
    """Extract attribute schema details (name, type, length, precision, alias, comment)."""
    fields_obj = _safe_call(layer, "fields", default=None)
    if fields_obj is None:
        return []

    result: List[Dict[str, Any]] = []
    for idx, field in enumerate(fields_obj):
        name = (_safe_call(field, "name", default="") or "").strip()
        type_name = (_safe_call(field, "typeName", default="") or "").strip()
        if not type_name:
            raw_type = _safe_call(field, "type", default="")
            type_name = str(raw_type) if raw_type is not None else "Unknown"

        length = int(_safe_call(field, "length", default=0) or 0)
        precision = int(_safe_call(field, "precision", default=0) or 0)

        alias = (_safe_call(layer, "attributeAlias", idx, default="") or "").strip()
        if not alias:
            alias = (_safe_call(field, "alias", default="") or "").strip()
        comment = (_safe_call(field, "comment", default="") or "").strip()

        result.append(
            {
                "index": idx + 1,
                "name": name,
                "type_name": type_name,
                "length": length,
                "precision": precision,
                "alias": alias,
                "comment": comment,
                "type_display": _format_field_type_display(type_name, length, precision),
            }
        )
    return result


def _format_coord(val: float) -> str:
    """Format a coordinate value cleanly without scientific notation."""
    formatted = f"{val:.6f}".rstrip("0").rstrip(".")
    return "0" if formatted == "-0" or not formatted else formatted


def extract_extent_info(layer: Any) -> Dict[str, Any]:
    """Extract spatial bounding box of a vector layer."""
    extent = _safe_call(layer, "extent", default=None)
    if extent is None or _safe_call(extent, "isEmpty", default=False) or _safe_call(extent, "isNull", default=False):
        return {
            "is_empty": True,
            "xmin": None,
            "ymin": None,
            "xmax": None,
            "ymax": None,
            "width": None,
            "height": None,
            "display": "Rỗng / Không có phạm vi không gian",
        }

    xmin = float(_safe_call(extent, "xMinimum", default=0.0))
    ymin = float(_safe_call(extent, "yMinimum", default=0.0))
    xmax = float(_safe_call(extent, "xMaximum", default=0.0))
    ymax = float(_safe_call(extent, "yMaximum", default=0.0))
    width = xmax - xmin
    height = ymax - ymin
    display = (
        f"X: [{_format_coord(xmin)}, {_format_coord(xmax)}], "
        f"Y: [{_format_coord(ymin)}, {_format_coord(ymax)}]"
    )

    return {
        "is_empty": False,
        "xmin": xmin,
        "ymin": ymin,
        "xmax": xmax,
        "ymax": ymax,
        "width": width,
        "height": height,
        "display": display,
    }


def extract_source_info(layer: Any) -> Dict[str, Any]:
    """Extract provider name, storage type, and data source URI/path."""
    dp = _safe_call(layer, "dataProvider", default=None)
    provider = (_safe_call(layer, "providerType", default="") or "").strip()
    if not provider and dp is not None:
        provider = (_safe_call(dp, "name", default="") or "").strip()
    storage_type = (_safe_call(dp, "storageType", default="") or "").strip() if dp is not None else ""
    source = (_safe_call(layer, "source", default="") or "").strip()

    prefix = f"[{provider}] " if provider else ""
    display = f"{prefix}{source}" if source else (provider or "Không xác định")

    return {
        "provider": provider or "Không xác định",
        "storage_type": storage_type,
        "source": source,
        "display": display,
    }


def extract_encoding(layer: Any) -> str:
    """Extract character encoding from layer data provider."""
    dp = _safe_call(layer, "dataProvider", default=None)
    encoding = (_safe_call(dp, "encoding", default="") or "").strip() if dp is not None else ""
    return encoding or "Không xác định"


def extract_qgis_metadata(layer: Any) -> Dict[str, Any]:
    """Extract QGIS LayerMetadata fields safely."""
    meta = _safe_call(layer, "metadata", default=None)
    if meta is None:
        return {
            "title": "",
            "abstract": "",
            "identifier": "",
            "language": "",
            "type": "",
            "keywords": {},
            "licenses": [],
            "contacts": [],
            "links": [],
            "display": "Chưa khai báo",
        }

    title = (_safe_call(meta, "title", default="") or "").strip()
    abstract = (_safe_call(meta, "abstract", default="") or "").strip()
    identifier = (_safe_call(meta, "identifier", default="") or "").strip()
    language = (_safe_call(meta, "language", default="") or "").strip()
    meta_type = (_safe_call(meta, "type", default="") or "").strip()

    raw_keywords = _safe_call(meta, "keywords", default={}) or {}
    keywords: Dict[str, List[str]] = {}
    if isinstance(raw_keywords, dict):
        for group, words in raw_keywords.items():
            if words:
                keywords[str(group)] = [str(w) for w in words]

    licenses = [str(x) for x in (_safe_call(meta, "licenses", default=[]) or []) if x]

    contacts = []
    for c in (_safe_call(meta, "contacts", default=[]) or []):
        name = getattr(c, "name", "") or ""
        email = getattr(c, "email", "") or ""
        org = getattr(c, "organization", "") or ""
        if name or email or org:
            contacts.append({"name": name, "email": email, "organization": org})

    links = []
    for link in (_safe_call(meta, "links", default=[]) or []):
        url = getattr(link, "url", "") or ""
        name = getattr(link, "name", "") or ""
        if url or name:
            links.append({"name": name, "url": url})

    parts = []
    if title:
        parts.append(f"Tiêu đề: {title}")
    if abstract:
        short_abs = abstract if len(abstract) <= 100 else abstract[:97] + "..."
        parts.append(f"Tóm tắt: {short_abs}")
    if keywords:
        flat_kw = [w for words in keywords.values() for w in words]
        parts.append(f"Từ khóa: {', '.join(flat_kw)}")
    if licenses:
        parts.append(f"Giấy phép: {', '.join(licenses)}")
    if contacts:
        contact_strs = [c["name"] or c["email"] or c["organization"] for c in contacts]
        parts.append(f"Liên hệ: {', '.join(contact_strs)}")

    display = "; ".join(parts) if parts else "Chưa khai báo"

    return {
        "title": title,
        "abstract": abstract,
        "identifier": identifier,
        "language": language,
        "type": meta_type,
        "keywords": keywords,
        "licenses": licenses,
        "contacts": contacts,
        "links": links,
        "display": display,
    }


def extract_storage_info(layer: Any) -> Dict[str, Any]:
    """Extract storage format, validity, read-only status, and spatial index status."""
    dp = _safe_call(layer, "dataProvider", default=None)
    is_valid = bool(_safe_call(layer, "isValid", default=False))
    is_read_only = bool(_safe_call(layer, "readOnly", default=False))
    is_spatial = bool(_safe_call(layer, "isSpatial", default=True))
    storage_type = (_safe_call(dp, "storageType", default="") or "").strip() if dp is not None else ""
    has_spatial_index = _safe_call(dp, "hasSpatialIndex", default=None) if dp is not None else None
    if isinstance(has_spatial_index, bool):
        spatial_idx_label = "Có" if has_spatial_index else "Không"
    elif has_spatial_index is not None:
        # QgsFeatureSource.SpatialIndexPresence enum: 0=NotPresent, 1=Present, 2=Unknown
        idx_int = int(has_spatial_index) if isinstance(has_spatial_index, int) else None
        if idx_int == 1:
            spatial_idx_label = "Có"
        elif idx_int == 0:
            spatial_idx_label = "Không"
        else:
            spatial_idx_label = "Không rõ"
    else:
        spatial_idx_label = "Không rõ"

    parts = [
        f"Hợp lệ: {'Có' if is_valid else 'Không'}",
        f"Chỉ đọc: {'Có' if is_read_only else 'Không'}",
        f"Không gian: {'Có' if is_spatial else 'Không'}",
        f"Chỉ mục không gian: {spatial_idx_label}",
    ]
    if storage_type:
        parts.insert(0, f"Định dạng: {storage_type}")

    return {
        "is_valid": is_valid,
        "is_read_only": is_read_only,
        "is_spatial": is_spatial,
        "storage_type": storage_type or "Không xác định",
        "spatial_index": spatial_idx_label,
        "display": " | ".join(parts),
    }


def format_attribute_display(key: str, value: Any) -> str:
    """Return a clean human-readable string for any extracted metadata value."""
    if value is None:
        return "Không xác định"
    if key == "fields":
        if not value:
            return "0 trường"
        summary = ", ".join(f"{f['name']} ({f['type_display']})" for f in value)
        return f"{len(value)} trường: {summary}"
    if isinstance(value, dict) and "display" in value:
        return str(value["display"])
    return str(value)


def extract_layer_metadata(
    layer: Any, selected_keys: Optional[Iterable[str]] = None
) -> Dict[str, Any]:
    """Extract only the selected metadata attributes for a single vector layer."""
    keys = normalize_selected_keys(selected_keys)
    layer_id = (_safe_call(layer, "id", default="") or "") or str(id(layer))
    record: Dict[str, Any] = {"layer_id": layer_id}

    extractors = {
        "layer_name": lambda: (_safe_call(layer, "name", default="") or "").strip() or "(Không tên)",
        "geometry_type": lambda: extract_geometry_info(layer),
        "crs": lambda: extract_crs_info(layer),
        "feature_count": lambda: extract_feature_count(layer),
        "fields": lambda: extract_fields_info(layer),
        "extent": lambda: extract_extent_info(layer),
        "source": lambda: extract_source_info(layer),
        "encoding": lambda: extract_encoding(layer),
        "qgis_metadata": lambda: extract_qgis_metadata(layer),
        "storage_info": lambda: extract_storage_info(layer),
    }

    for key in keys:
        record[key] = extractors[key]()

    return record


def extract_selected_metadata(
    layers: Iterable[Any], selected_keys: Optional[Iterable[str]] = None
) -> List[Dict[str, Any]]:
    """Extract selected metadata attributes for all specified vector layers."""
    keys = normalize_selected_keys(selected_keys)
    return [extract_layer_metadata(layer, keys) for layer in layers]
