"""Fake PyQGIS objects for standalone unit testing without a live QGIS installation."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional


@dataclass
class FakeField:
    _name: str
    _type_name: str
    _length: int = 0
    _precision: int = 0
    _alias: str = ""
    _comment: str = ""

    def name(self) -> str:
        return self._name

    def typeName(self) -> str:
        return self._type_name

    def type(self) -> str:
        return self._type_name

    def length(self) -> int:
        return self._length

    def precision(self) -> int:
        return self._precision

    def alias(self) -> str:
        return self._alias

    def comment(self) -> str:
        return self._comment


@dataclass
class FakeCRS:
    _authid: str = "EPSG:3405"
    _description: str = "VN-2000 / UTM zone 48N"
    _valid: bool = True
    _is_geographic: bool = False
    _units: str = "meters"
    _proj4: str = "+proj=utm +zone=48 +ellps=WGS84 +units=m +no_defs"

    def isValid(self) -> bool:
        return self._valid

    def authid(self) -> str:
        return self._authid

    def description(self) -> str:
        return self._description

    def isGeographic(self) -> bool:
        return self._is_geographic

    def mapUnits(self) -> str:
        return self._units

    def toProj4(self) -> str:
        return self._proj4


@dataclass
class FakeExtent:
    xmin: float = 0.0
    ymin: float = 0.0
    xmax: float = 0.0
    ymax: float = 0.0
    _empty: bool = False

    def isEmpty(self) -> bool:
        return self._empty

    def isNull(self) -> bool:
        return self._empty

    def xMinimum(self) -> float:
        return self.xmin

    def yMinimum(self) -> float:
        return self.ymin

    def xMaximum(self) -> float:
        return self.xmax

    def yMaximum(self) -> float:
        return self.ymax


@dataclass
class FakeContact:
    name: str = ""
    email: str = ""
    organization: str = ""


@dataclass
class FakeLink:
    name: str = ""
    url: str = ""


@dataclass
class FakeLayerMetadata:
    _title: str = ""
    _abstract: str = ""
    _identifier: str = ""
    _language: str = ""
    _type: str = "dataset"
    _keywords: Dict[str, List[str]] = field(default_factory=dict)
    _licenses: List[str] = field(default_factory=list)
    _contacts: List[FakeContact] = field(default_factory=list)
    _links: List[FakeLink] = field(default_factory=list)

    def title(self) -> str:
        return self._title

    def abstract(self) -> str:
        return self._abstract

    def identifier(self) -> str:
        return self._identifier

    def language(self) -> str:
        return self._language

    def type(self) -> str:
        return self._type

    def keywords(self) -> Dict[str, List[str]]:
        return self._keywords

    def licenses(self) -> List[str]:
        return self._licenses

    def contacts(self) -> List[FakeContact]:
        return self._contacts

    def links(self) -> List[FakeLink]:
        return self._links


@dataclass
class FakeDataProvider:
    _name: str = "ogr"
    _encoding: str = "UTF-8"
    _storage_type: str = "GPKG"
    _has_spatial_index: int = 1

    def name(self) -> str:
        return self._name

    def encoding(self) -> str:
        return self._encoding

    def storageType(self) -> str:
        return self._storage_type

    def hasSpatialIndex(self) -> int:
        return self._has_spatial_index


class FakeVectorLayer:
    def __init__(
        self,
        layer_id: str,
        name: str,
        geom_type: int = 0,
        wkb_type: str = "Point",
        crs: Optional[FakeCRS] = None,
        feature_count: int = 0,
        features: Optional[List[Any]] = None,
        fields: Optional[List[FakeField]] = None,
        aliases: Optional[Dict[int, str]] = None,
        extent: Optional[FakeExtent] = None,
        provider_type: str = "ogr",
        source: str = "data/luoidien.gpkg|layername=tram",
        data_provider: Optional[FakeDataProvider] = None,
        metadata: Optional[FakeLayerMetadata] = None,
        is_valid: bool = True,
        read_only: bool = False,
        is_spatial: bool = True,
    ):
        self._id = layer_id
        self._name = name
        self._geom_type = geom_type
        self._wkb_type = wkb_type
        self._crs = crs if crs is not None else FakeCRS()
        self._feature_count = feature_count
        self._features = features if features is not None else list(range(max(0, feature_count)))
        self._fields = fields if fields is not None else []
        self._aliases = aliases or {}
        self._extent = extent if extent is not None else FakeExtent(600000, 2330000, 625000, 2350000)
        self._provider_type = provider_type
        self._source = source
        self._data_provider = data_provider if data_provider is not None else FakeDataProvider()
        self._metadata = metadata if metadata is not None else FakeLayerMetadata()
        self._is_valid = is_valid
        self._read_only = read_only
        self._is_spatial = is_spatial

    def id(self) -> str:
        return self._id

    def name(self) -> str:
        return self._name

    def type(self) -> int:
        return 0  # VectorLayer

    def geometryType(self) -> int:
        return self._geom_type

    def wkbType(self) -> str:
        return self._wkb_type

    def crs(self) -> FakeCRS:
        return self._crs

    def featureCount(self) -> int:
        return self._feature_count

    def getFeatures(self):
        return iter(self._features)

    def fields(self) -> List[FakeField]:
        return self._fields

    def attributeAlias(self, idx: int) -> str:
        return self._aliases.get(idx, "")

    def extent(self) -> FakeExtent:
        return self._extent

    def providerType(self) -> str:
        return self._provider_type

    def source(self) -> str:
        return self._source

    def dataProvider(self) -> FakeDataProvider:
        return self._data_provider

    def metadata(self) -> FakeLayerMetadata:
        return self._metadata

    def isValid(self) -> bool:
        return self._is_valid

    def readOnly(self) -> bool:
        return self._read_only

    def isSpatial(self) -> bool:
        return self._is_spatial


class FakeRasterLayer:
    def __init__(self, layer_id: str, name: str):
        self._id = layer_id
        self._name = name

    def id(self) -> str:
        return self._id

    def name(self) -> str:
        return self._name

    def type(self) -> int:
        return 1  # RasterLayer


class FakeLayerTreeNode:
    def __init__(self, layer: Any):
        self._layer = layer

    def layer(self) -> Any:
        return self._layer


class FakeLayerTreeRoot:
    def __init__(self, layers: List[Any]):
        self._nodes = [FakeLayerTreeNode(lyr) for lyr in layers]

    def findLayers(self) -> List[FakeLayerTreeNode]:
        return list(self._nodes)


class FakeProject:
    def __init__(
        self,
        title: str = "Bản đồ Lưới điện Bắc Ninh",
        file_name: str = "E:/GIS/BanDoLuoiDienBacNinh.qgz",
        crs: Optional[FakeCRS] = None,
        tree_layers: Optional[List[Any]] = None,
        map_layers: Optional[Dict[str, Any]] = None,
    ):
        self._title = title
        self._file_name = file_name
        self._crs = crs if crs is not None else FakeCRS()
        self._tree_layers = tree_layers or []
        if map_layers is not None:
            self._map_layers = map_layers
        else:
            self._map_layers = {lyr.id(): lyr for lyr in self._tree_layers}

    def title(self) -> str:
        return self._title

    def fileName(self) -> str:
        return self._file_name

    def crs(self) -> FakeCRS:
        return self._crs

    def layerTreeRoot(self) -> FakeLayerTreeRoot:
        return FakeLayerTreeRoot(self._tree_layers)

    def mapLayers(self) -> Dict[str, Any]:
        return self._map_layers


def build_bac_ninh_sample_project() -> FakeProject:
    """Create a realistic fake BanDoLuoiDienBacNinh.qgz project for tests."""
    tram_layer = FakeVectorLayer(
        layer_id="tram_110kv",
        name="TramBienAp_110kV",
        geom_type=0,
        wkb_type="Point",
        crs=FakeCRS("EPSG:3405", "VN-2000 / UTM zone 48N", True, False, "meters"),
        feature_count=12,
        fields=[
            FakeField("ma_tram", "String", 20, 0, _comment="Mã trạm"),
            FakeField("ten_tram", "String", 100, 0),
            FakeField("cong_suat_mva", "Real", 10, 2),
            FakeField("nam_van_hanh", "Integer", 0, 0),
        ],
        aliases={1: "Tên trạm biến áp"},
        extent=FakeExtent(601200.5, 2331000.0, 622450.25, 2348900.75),
        source="D:/BacNinh/BanDoLuoiDienBacNinh.gpkg|layername=TramBienAp_110kV",
        metadata=FakeLayerMetadata(
            _title="Trạm biến áp 110kV tỉnh Bắc Ninh",
            _abstract="Vị trí các trạm biến áp 110kV đang vận hành trên địa bàn Bắc Ninh.",
            _keywords={"tags": ["lưới điện", "110kV", "Bắc Ninh"]},
            _licenses=["Nội bộ EVN NPC"],
            _contacts=[FakeContact(name="Phòng GIS", email="gis@pcbacninh.vn")],
        ),
    )

    duong_day_layer = FakeVectorLayer(
        layer_id="dd_22kv",
        name="DuongDay_22kV",
        geom_type=1,
        wkb_type="MultiLineString",
        crs=FakeCRS("EPSG:3405", "VN-2000 / UTM zone 48N", True, False, "meters"),
        feature_count=85,
        fields=[
            FakeField("ma_tuyen", "String", 30, 0),
            FakeField("chieu_dai_km", "Real", 8, 3),
        ],
        source="D:/BacNinh/BanDoLuoiDienBacNinh.gpkg|layername=DuongDay_22kV",
    )

    huyen_layer = FakeVectorLayer(
        layer_id="huyen_bn",
        name="RanhGioiHuyen_BacNinh",
        geom_type=2,
        wkb_type="Polygon",
        crs=FakeCRS("EPSG:4326", "WGS 84", True, True, "degrees"),
        feature_count=8,
        fields=[
            FakeField("ma_huyen", "String", 10, 0),
            FakeField("ten_huyen", "String", 80, 0),
            FakeField("dien_tich_km2", "Real", 12, 2),
        ],
        source="D:/BacNinh/RanhGioiHuyen.shp",
        data_provider=FakeDataProvider("ogr", "UTF-8", "ESRI Shapefile", 0),
    )

    raster_layer = FakeRasterLayer("basemap_ortho", "AnhHangKhong_BacNinh")

    return FakeProject(
        title="BanDoLuoiDienBacNinh",
        file_name="D:/BacNinh/BanDoLuoiDienBacNinh.qgz",
        tree_layers=[tram_layer, raster_layer, duong_day_layer, huyen_layer],
    )
