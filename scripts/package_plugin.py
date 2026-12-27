"""Validate and package the Vector Metadata Viewer QGIS plugin into a ZIP archive."""

from __future__ import annotations

import configparser
import py_compile
import zipfile
from pathlib import Path

ROOT_DIR = Path(__file__).resolve().parent.parent
PLUGIN_DIR = ROOT_DIR / "vector_metadata_viewer"
DIST_DIR = ROOT_DIR / "dist"
ZIP_PATH = DIST_DIR / "vector_metadata_viewer.zip"

REQUIRED_METADATA_KEYS = (
    "name",
    "qgisMinimumVersion",
    "description",
    "version",
    "author",
    "email",
    "about",
)


def validate_plugin(plugin_dir: Path = PLUGIN_DIR) -> None:
    """Validate metadata.txt, icon.png, and compile all Python modules."""
    meta_path = plugin_dir / "metadata.txt"
    if not meta_path.is_file():
        raise FileNotFoundError(f"Missing metadata.txt at {meta_path}")

    parser = configparser.ConfigParser()
    parser.read(meta_path, encoding="utf-8")
    if "general" not in parser:
        raise ValueError("metadata.txt is missing [general] section")

    general = parser["general"]
    missing = [k for k in REQUIRED_METADATA_KEYS if not general.get(k, "").strip()]
    if missing:
        raise ValueError(f"metadata.txt missing required keys: {', '.join(missing)}")

    icon_name = general.get("icon", "icon.png").strip()
    icon_path = plugin_dir / icon_name
    if not icon_path.is_file():
        raise FileNotFoundError(f"Missing icon file: {icon_path}")
    if icon_path.read_bytes()[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError(f"Icon is not a valid PNG file: {icon_path}")

    py_files = sorted(plugin_dir.rglob("*.py"))
    if not py_files:
        raise ValueError("No Python files found inside plugin directory")
    for py_file in py_files:
        py_compile.compile(str(py_file), doraise=True)


def build_zip(plugin_dir: Path = PLUGIN_DIR, zip_path: Path = ZIP_PATH) -> Path:
    """Build distributable QGIS plugin ZIP excluding __pycache__ and .pyc files."""
    validate_plugin(plugin_dir)
    zip_path.parent.mkdir(parents=True, exist_ok=True)

    with zipfile.ZipFile(zip_path, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        for file_path in sorted(plugin_dir.rglob("*")):
            if not file_path.is_file():
                continue
            if "__pycache__" in file_path.parts or file_path.suffix == ".pyc":
                continue
            arcname = Path("vector_metadata_viewer") / file_path.relative_to(plugin_dir)
            zf.write(file_path, arcname.as_posix())

    return zip_path


def main() -> None:
    out = build_zip()
    print(f"Packaged plugin successfully: {out}")


if __name__ == "__main__":
    main()
