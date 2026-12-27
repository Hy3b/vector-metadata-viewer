"""Main UI dialog for Vector Metadata Viewer."""

from __future__ import annotations

import os
from datetime import datetime
from typing import Any, Dict, List, Optional

from qgis.PyQt.QtGui import QFont, QIcon
from qgis.PyQt.QtWidgets import (
    QApplication,
    QCheckBox,
    QDialog,
    QFileDialog,
    QGridLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)
from qgis.core import QgsProject

from .metadata_extractor import (
    METADATA_ATTRIBUTES,
    extract_feature_count,
    extract_geometry_info,
    extract_selected_metadata,
    get_default_attribute_keys,
    get_project_info,
    get_project_vector_layers,
)
from .qt_compat import (
    ALIGN_LEFT,
    ALIGN_TOP,
    CHECKED,
    HORIZONTAL,
    ITEM_IS_ENABLED,
    ITEM_IS_SELECTABLE,
    ITEM_IS_USER_CHECKABLE,
    NO_EDIT_TRIGGERS,
    RESIZE_INTERACTIVE,
    RESIZE_STRETCH,
    SELECT_ROWS,
    UNCHECKED,
    USER_ROLE,
)
from .report_formatter import (
    build_table_data,
    export_csv,
    export_html,
    export_json,
    format_table_as_tsv,
    render_html_report,
    render_json_report,
)


class VectorMetadataDialog(QDialog):
    """Dialog allowing users to select vector layers, metadata fields, and inspect/export results."""

    def __init__(self, iface: Any = None, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.iface = iface
        self._layers_by_id: Dict[str, Any] = {}
        self._attr_checkboxes: Dict[str, QCheckBox] = {}
        self._current_project_info: Dict[str, Any] = {}
        self._current_records: List[Dict[str, Any]] = []
        self._current_keys: List[str] = []
        self._signals_connected = False

        self.setWindowTitle("Vector Metadata Viewer - Xem Metadata Lớp Vector")
        self.setMinimumSize(980, 650)

        icon_path = os.path.join(os.path.dirname(__file__), "icon.png")
        if os.path.exists(icon_path):
            self.setWindowIcon(QIcon(icon_path))

        self._build_ui()
        self._connect_project_signals()
        self.refresh_layers()

    def _build_ui(self) -> None:
        root_layout = QVBoxLayout(self)
        root_layout.setContentsMargins(10, 10, 10, 10)
        root_layout.setSpacing(8)

        # Top project banner
        top_bar = QHBoxLayout()
        self.project_label = QLabel("Project: Đang tải...")
        project_font = QFont()
        project_font.setBold(True)
        self.project_label.setFont(project_font)
        top_bar.addWidget(self.project_label, 1)

        self.btn_refresh = QPushButton("Làm mới danh sách lớp")
        self.btn_refresh.clicked.connect(self.refresh_layers)
        top_bar.addWidget(self.btn_refresh)
        root_layout.addLayout(top_bar)

        # Main horizontal splitter
        splitter = QSplitter(HORIZONTAL)
        root_layout.addWidget(splitter, 1)

        # Left pane: layer selection + metadata attribute selection
        left_widget = QWidget()
        left_layout = QVBoxLayout(left_widget)
        left_layout.setContentsMargins(0, 0, 4, 0)
        left_layout.setSpacing(8)

        # Group 1: Layer selection
        layers_group = QGroupBox("1. Chọn lớp dữ liệu vector")
        layers_layout = QVBoxLayout(layers_group)
        layers_layout.setSpacing(6)

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Tìm kiếm theo tên lớp...")
        self.search_input.textChanged.connect(self._filter_layer_list)
        layers_layout.addWidget(self.search_input)

        self.layer_list = QListWidget()
        self.layer_list.itemChanged.connect(self._update_layer_selection_count)
        layers_layout.addWidget(self.layer_list, 1)

        layer_btn_row = QHBoxLayout()
        self.btn_select_all_layers = QPushButton("Chọn tất cả")
        self.btn_select_all_layers.clicked.connect(self.select_all_layers)
        self.btn_clear_layers = QPushButton("Bỏ chọn")
        self.btn_clear_layers.clicked.connect(self.clear_all_layers)
        self.layer_count_label = QLabel("Đã chọn: 0 / 0 lớp")
        layer_btn_row.addWidget(self.btn_select_all_layers)
        layer_btn_row.addWidget(self.btn_clear_layers)
        layer_btn_row.addStretch(1)
        layer_btn_row.addWidget(self.layer_count_label)
        layers_layout.addLayout(layer_btn_row)

        left_layout.addWidget(layers_group, 3)

        # Group 2: Metadata attribute selection
        attrs_group = QGroupBox("2. Chọn thuộc tính metadata cần hiển thị")
        attrs_outer = QVBoxLayout(attrs_group)
        attrs_outer.setSpacing(6)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        attrs_container = QWidget()
        attrs_grid = QGridLayout(attrs_container)
        attrs_grid.setContentsMargins(6, 6, 6, 6)
        attrs_grid.setSpacing(6)

        for idx, spec in enumerate(METADATA_ATTRIBUTES):
            cb = QCheckBox(spec["label"])
            cb.setToolTip(spec["description"])
            cb.setChecked(bool(spec["default_selected"]))
            self._attr_checkboxes[spec["key"]] = cb
            row = idx // 2
            col = idx % 2
            attrs_grid.addWidget(cb, row, col)

        scroll.setWidget(attrs_container)
        attrs_outer.addWidget(scroll, 1)

        attr_btn_row = QHBoxLayout()
        self.btn_core_attrs = QPushButton("Cơ bản (5)")
        self.btn_core_attrs.setToolTip(
            "Chọn 5 thuộc tính cơ bản: Tên lớp, Kiểu hình học, Hệ tọa độ, Số đối tượng, Trường thuộc tính"
        )
        self.btn_core_attrs.clicked.connect(self.select_core_attributes)

        self.btn_all_attrs = QPushButton("Tất cả")
        self.btn_all_attrs.clicked.connect(self.select_all_attributes)

        self.btn_clear_attrs = QPushButton("Bỏ chọn")
        self.btn_clear_attrs.clicked.connect(self.clear_all_attributes)

        attr_btn_row.addWidget(self.btn_core_attrs)
        attr_btn_row.addWidget(self.btn_all_attrs)
        attr_btn_row.addWidget(self.btn_clear_attrs)
        attr_btn_row.addStretch(1)
        attrs_outer.addLayout(attr_btn_row)

        left_layout.addWidget(attrs_group, 2)

        # Primary action button
        self.btn_display = QPushButton("Hiển thị Metadata")
        self.btn_display.setMinimumHeight(36)
        self.btn_display.setStyleSheet(
            "QPushButton {"
            "  background-color: #1d4ed8; color: white; font-weight: bold;"
            "  border-radius: 4px; padding: 6px 14px;"
            "}"
            "QPushButton:hover { background-color: #1e40af; }"
        )
        self.btn_display.clicked.connect(self.display_metadata)
        left_layout.addWidget(self.btn_display)

        splitter.addWidget(left_widget)

        # Right pane: Metadata result tabs
        right_widget = QWidget()
        right_layout = QVBoxLayout(right_widget)
        right_layout.setContentsMargins(4, 0, 0, 0)
        right_layout.setSpacing(6)

        results_group = QGroupBox("3. Kết quả Metadata")
        results_inner = QVBoxLayout(results_group)

        self.tabs = QTabWidget()

        # Tab 1: Summary table
        self.table_widget = QTableWidget()
        self.table_widget.setEditTriggers(NO_EDIT_TRIGGERS)
        self.table_widget.setSelectionBehavior(SELECT_ROWS)
        self.table_widget.setAlternatingRowColors(True)
        self.table_widget.setWordWrap(True)
        self.tabs.addTab(self.table_widget, "Bảng tổng hợp")

        # Tab 2: Detailed HTML view
        self.detail_browser = QTextBrowser()
        self.detail_browser.setOpenExternalLinks(False)
        self.tabs.addTab(self.detail_browser, "Chi tiết theo lớp")

        # Tab 3: JSON view
        self.json_view = QPlainTextEdit()
        self.json_view.setReadOnly(True)
        mono = QFont("Consolas")
        mono.setStyleHint(QFont.StyleHint.Monospace if hasattr(QFont, "StyleHint") else QFont.Monospace)
        mono.setPointSize(9)
        self.json_view.setFont(mono)
        self.tabs.addTab(self.json_view, "JSON")

        results_inner.addWidget(self.tabs, 1)
        right_layout.addWidget(results_group, 1)

        splitter.addWidget(right_widget)
        splitter.setSizes([380, 620])

        # Bottom status & export actions
        bottom_bar = QHBoxLayout()
        self.status_label = QLabel("Chọn lớp và thuộc tính rồi nhấn 'Hiển thị Metadata'.")
        bottom_bar.addWidget(self.status_label, 1)

        self.btn_copy = QPushButton("Sao chép")
        self.btn_copy.clicked.connect(self.copy_current_result)
        bottom_bar.addWidget(self.btn_copy)

        self.btn_export_csv = QPushButton("Xuất CSV...")
        self.btn_export_csv.clicked.connect(lambda: self.export_results("csv"))
        bottom_bar.addWidget(self.btn_export_csv)

        self.btn_export_json = QPushButton("Xuất JSON...")
        self.btn_export_json.clicked.connect(lambda: self.export_results("json"))
        bottom_bar.addWidget(self.btn_export_json)

        self.btn_export_html = QPushButton("Xuất HTML...")
        self.btn_export_html.clicked.connect(lambda: self.export_results("html"))
        bottom_bar.addWidget(self.btn_export_html)

        self.btn_close = QPushButton("Đóng")
        self.btn_close.clicked.connect(self.close)
        bottom_bar.addWidget(self.btn_close)

        root_layout.addLayout(bottom_bar)

    def _connect_project_signals(self) -> None:
        if self._signals_connected:
            return
        project = QgsProject.instance()
        if project is None:
            return
        for sig_name in ("layersAdded", "layersRemoved", "cleared", "readProject"):
            sig = getattr(project, sig_name, None)
            if sig is not None and hasattr(sig, "connect"):
                sig.connect(self.refresh_layers)
        self._signals_connected = True

    def _disconnect_project_signals(self) -> None:
        if not self._signals_connected:
            return
        project = QgsProject.instance()
        if project is not None:
            for sig_name in ("layersAdded", "layersRemoved", "cleared", "readProject"):
                sig = getattr(project, sig_name, None)
                if sig is not None and hasattr(sig, "disconnect"):
                    try:
                        sig.disconnect(self.refresh_layers)
                    except (TypeError, RuntimeError):
                        pass
        self._signals_connected = False

    def showEvent(self, event) -> None:
        self._connect_project_signals()
        super().showEvent(event)

    def closeEvent(self, event) -> None:
        self._disconnect_project_signals()
        super().closeEvent(event)

    def cleanup(self) -> None:
        """Release project signal handlers before plugin unload."""
        self._disconnect_project_signals()

    def refresh_layers(self, *args) -> None:
        """Reload vector layers from the active QGIS project while preserving checked IDs."""
        previously_checked = set(self.get_selected_layer_ids())
        previous_ids = set(self._layers_by_id.keys())
        previous_project_file = self._current_project_info.get("file_name", "")
        had_existing_items = self.layer_list.count() > 0

        project = QgsProject.instance()
        self._current_project_info = get_project_info(project)
        vector_layers = get_project_vector_layers(project)

        self.project_label.setText(
            f"Project: {self._current_project_info['base_name']} | "
            f"Lớp vector: {len(vector_layers)} / {self._current_project_info['total_layers']} lớp"
        )

        self._layers_by_id = {}
        self.layer_list.blockSignals(True)
        self.layer_list.clear()

        for layer in vector_layers:
            layer_id = layer.id()
            self._layers_by_id[layer_id] = layer

            geom_info = extract_geometry_info(layer)
            count_info = extract_feature_count(layer)
            label = f"{layer.name()} [{geom_info['category_label']}, {count_info['display']} đối tượng]"

            item = QListWidgetItem(label)
            item.setFlags(ITEM_IS_USER_CHECKABLE | ITEM_IS_ENABLED | ITEM_IS_SELECTABLE)
            item.setData(USER_ROLE, layer_id)
            item.setToolTip(layer.source() or layer.name())

            if had_existing_items and layer_id in previous_ids:
                should_check = layer_id in previously_checked
            else:
                should_check = True
            item.setCheckState(CHECKED if should_check else UNCHECKED)
            self.layer_list.addItem(item)

        self.layer_list.blockSignals(False)
        self._filter_layer_list(self.search_input.text())
        self._update_layer_selection_count()

        current_ids = set(self._layers_by_id.keys())
        project_changed = (
            previous_project_file != self._current_project_info.get("file_name", "")
            or (had_existing_items and not (previous_ids & current_ids))
        )

        if not vector_layers:
            self._show_empty_project_message()
        elif not had_existing_items or project_changed:
            self.display_metadata(silent=True)

    def _show_empty_project_message(self) -> None:
        self._current_records = []
        self._current_keys = []
        self.table_widget.clear()
        self.table_widget.setRowCount(0)
        self.table_widget.setColumnCount(0)
        self.detail_browser.setHtml(
            "<p style='font-family: Segoe UI, Arial; padding: 12px; color: #475569;'>"
            "<b>Không tìm thấy lớp dữ liệu vector nào trong QGIS project hiện tại.</b><br/>"
            "Hãy mở một project (ví dụ <code>BanDoLuoiDienBacNinh.qgz</code>) hoặc thêm lớp vector vào QGIS, "
            "sau đó nhấn <i>Làm mới danh sách lớp</i>."
            "</p>"
        )
        self.json_view.setPlainText("{}")
        self.status_label.setText("Project hiện tại chưa có lớp dữ liệu vector.")

    def _filter_layer_list(self, query: str) -> None:
        text = (query or "").strip().lower()
        for idx in range(self.layer_list.count()):
            item = self.layer_list.item(idx)
            layer_id = item.data(USER_ROLE)
            layer = self._layers_by_id.get(layer_id)
            name = (layer.name() if layer is not None else item.text()).lower()
            item.setHidden(bool(text) and text not in name)

    def _update_layer_selection_count(self, *args) -> None:
        total = self.layer_list.count()
        selected = len(self.get_selected_layer_ids())
        self.layer_count_label.setText(f"Đã chọn: {selected} / {total} lớp")

    def get_selected_layer_ids(self) -> List[str]:
        """Return ordered layer IDs currently checked in the list."""
        ids: List[str] = []
        for idx in range(self.layer_list.count()):
            item = self.layer_list.item(idx)
            if item.checkState() == CHECKED:
                layer_id = item.data(USER_ROLE)
                if layer_id:
                    ids.append(layer_id)
        return ids

    def get_selected_layers(self) -> List[Any]:
        """Return ordered vector layer objects currently checked."""
        return [
            self._layers_by_id[lid]
            for lid in self.get_selected_layer_ids()
            if lid in self._layers_by_id
        ]

    def get_selected_attribute_keys(self) -> List[str]:
        """Return canonical ordered keys of checked metadata attributes."""
        return [
            spec["key"]
            for spec in METADATA_ATTRIBUTES
            if self._attr_checkboxes[spec["key"]].isChecked()
        ]

    def select_all_layers(self) -> None:
        self.layer_list.blockSignals(True)
        for idx in range(self.layer_list.count()):
            item = self.layer_list.item(idx)
            if not item.isHidden():
                item.setCheckState(CHECKED)
        self.layer_list.blockSignals(False)
        self._update_layer_selection_count()

    def clear_all_layers(self) -> None:
        self.layer_list.blockSignals(True)
        for idx in range(self.layer_list.count()):
            item = self.layer_list.item(idx)
            if not item.isHidden():
                item.setCheckState(UNCHECKED)
        self.layer_list.blockSignals(False)
        self._update_layer_selection_count()

    def select_core_attributes(self) -> None:
        core_keys = set(get_default_attribute_keys(core_only=True))
        for key, cb in self._attr_checkboxes.items():
            cb.setChecked(key in core_keys)

    def select_all_attributes(self) -> None:
        for cb in self._attr_checkboxes.values():
            cb.setChecked(True)

    def clear_all_attributes(self) -> None:
        for cb in self._attr_checkboxes.values():
            cb.setChecked(False)

    def display_metadata(self, checked: bool = False, silent: bool = False) -> None:
        """Extract selected metadata attributes for selected layers and update all views."""
        selected_layers = self.get_selected_layers()
        selected_keys = self.get_selected_attribute_keys()

        if not selected_layers:
            if not silent:
                QMessageBox.warning(
                    self,
                    "Chưa chọn lớp dữ liệu",
                    "Vui lòng chọn ít nhất một lớp dữ liệu vector để hiển thị metadata.",
                )
            return

        if not selected_keys:
            if not silent:
                QMessageBox.warning(
                    self,
                    "Chưa chọn thuộc tính",
                    "Vui lòng chọn ít nhất một thuộc tính metadata cần hiển thị.",
                )
            return

        now = datetime.now()
        records = extract_selected_metadata(selected_layers, selected_keys)
        self._current_records = records
        self._current_keys = selected_keys

        # 1. Populate summary table
        headers, rows = build_table_data(records, selected_keys)
        self.table_widget.clear()
        self.table_widget.setColumnCount(len(headers))
        self.table_widget.setRowCount(len(rows))
        self.table_widget.setHorizontalHeaderLabels(headers)

        for r_idx, row_vals in enumerate(rows):
            for c_idx, val in enumerate(row_vals):
                cell = QTableWidgetItem(val)
                cell.setTextAlignment(ALIGN_LEFT | ALIGN_TOP)
                cell.setToolTip(val)
                self.table_widget.setItem(r_idx, c_idx, cell)

        header = self.table_widget.horizontalHeader()
        for c_idx in range(len(headers)):
            mode = RESIZE_STRETCH if len(headers) <= 4 else RESIZE_INTERACTIVE
            header.setSectionResizeMode(c_idx, mode)
        if len(headers) > 4:
            self.table_widget.resizeColumnsToContents()
            for c_idx in range(len(headers)):
                if self.table_widget.columnWidth(c_idx) > 320:
                    self.table_widget.setColumnWidth(c_idx, 320)
        self.table_widget.resizeRowsToContents()

        # 2. Populate detailed HTML view
        html_doc = render_html_report(
            self._current_project_info, records, selected_keys, generated_at=now
        )
        self.detail_browser.setHtml(html_doc)

        # 3. Populate JSON view
        json_doc = render_json_report(
            self._current_project_info, records, selected_keys, generated_at=now
        )
        self.json_view.setPlainText(json_doc)

        self.status_label.setText(
            f"Đang hiển thị {len(records)} lớp × {len(selected_keys)} thuộc tính metadata."
        )

    def copy_current_result(self) -> None:
        """Copy the active tab's content (TSV table / HTML / JSON) to system clipboard."""
        if not self._current_records:
            QMessageBox.information(
                self, "Chưa có dữ liệu", "Chưa có kết quả metadata nào để sao chép."
            )
            return

        tab_idx = self.tabs.currentIndex()
        if tab_idx == 0:
            text = format_table_as_tsv(self._current_records, self._current_keys)
        elif tab_idx == 1:
            text = self.detail_browser.toPlainText()
        else:
            text = self.json_view.toPlainText()

        clipboard = QApplication.clipboard()
        if clipboard is not None:
            clipboard.setText(text)
            self.status_label.setText("Đã sao chép kết quả vào clipboard.")

    def export_results(self, fmt: str) -> None:
        """Prompt for destination path and export metadata results as CSV, JSON, or HTML."""
        if not self._current_records or not self._current_keys:
            QMessageBox.warning(
                self,
                "Chưa có dữ liệu",
                "Vui lòng nhấn 'Hiển thị Metadata' trước khi xuất tệp.",
            )
            return

        filters = {
            "csv": ("Xuất Metadata ra CSV", "metadata_vector.csv", "CSV Files (*.csv)"),
            "json": ("Xuất Metadata ra JSON", "metadata_vector.json", "JSON Files (*.json)"),
            "html": ("Xuất Metadata ra HTML", "metadata_vector.html", "HTML Files (*.html)"),
        }
        title, default_name, file_filter = filters[fmt]
        filepath, _ = QFileDialog.getSaveFileName(self, title, default_name, file_filter)
        if not filepath:
            return

        try:
            if fmt == "csv":
                export_csv(filepath, self._current_records, self._current_keys)
            elif fmt == "json":
                export_json(
                    filepath,
                    self._current_project_info,
                    self._current_records,
                    self._current_keys,
                )
            elif fmt == "html":
                export_html(
                    filepath,
                    self._current_project_info,
                    self._current_records,
                    self._current_keys,
                )
            self.status_label.setText(f"Đã xuất thành công: {filepath}")
            QMessageBox.information(
                self, "Xuất thành công", f"Đã lưu tệp metadata tại:\n{filepath}"
            )
        except OSError as exc:
            QMessageBox.critical(
                self, "Lỗi xuất tệp", f"Không thể ghi tệp:\n{exc}"
            )
