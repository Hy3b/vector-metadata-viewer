"""Formatting and export utilities for extracted vector layer metadata."""

from __future__ import annotations

import csv
import html
import json
from datetime import datetime
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .metadata_extractor import (
    format_attribute_display,
    get_attribute_spec,
    normalize_selected_keys,
)


def get_attribute_label(key: str) -> str:
    """Return the Vietnamese display label for a metadata attribute key."""
    spec = get_attribute_spec(key)
    return spec["label"] if spec else key


def format_attribute_for_table(key: str, record: Dict[str, Any]) -> str:
    """Format a metadata attribute value concisely for table cells and CSV export."""
    if key not in record:
        return ""
    value = record[key]
    if key == "fields":
        if not value:
            return "0 trường"
        parts = [f"{f['name']} ({f['type_display']})" for f in value]
        return f"{len(value)} trường: " + "; ".join(parts)
    return format_attribute_display(key, value)


def build_table_data(
    records: Iterable[Dict[str, Any]], selected_keys: Iterable[str]
) -> Tuple[List[str], List[List[str]]]:
    """Build table headers and rows strictly matching selected attribute keys."""
    keys = normalize_selected_keys(selected_keys)
    headers = [get_attribute_label(k) for k in keys]
    rows: List[List[str]] = []
    for rec in records:
        rows.append([format_attribute_for_table(k, rec) for k in keys])
    return headers, rows


def format_table_as_tsv(
    records: Iterable[Dict[str, Any]], selected_keys: Iterable[str]
) -> str:
    """Format table headers and rows as tab-separated text for clipboard copying."""
    headers, rows = build_table_data(records, selected_keys)
    lines = ["\t".join(h.replace("\n", " ").replace("\t", " ") for h in headers)]
    for row in rows:
        lines.append("\t".join(cell.replace("\n", " ").replace("\t", " ") for cell in row))
    return "\n".join(lines)


def _timestamp_str(generated_at: Optional[datetime] = None) -> str:
    dt = generated_at or datetime.now()
    return dt.strftime("%Y-%m-%d %H:%M:%S")


def _esc(text: Any) -> str:
    return html.escape("" if text is None else str(text), quote=True)


def _render_fields_html_table(fields: List[Dict[str, Any]]) -> str:
    """Render an inner HTML table describing attribute fields of a layer."""
    if not fields:
        return '<div class="muted">Không có trường thuộc tính nào.</div>'

    rows_html = []
    for f in fields:
        alias = f.get("alias") or ""
        comment = f.get("comment") or ""
        note_parts = [p for p in (alias, comment) if p]
        note = " — ".join(note_parts) if note_parts else "—"
        rows_html.append(
            "<tr>"
            f'<td class="num">{_esc(f.get("index", ""))}</td>'
            f'<td><code>{_esc(f.get("name", ""))}</code></td>'
            f'<td>{_esc(f.get("type_display", ""))}</td>'
            f'<td class="num">{_esc(f.get("length", 0))}</td>'
            f'<td class="num">{_esc(f.get("precision", 0))}</td>'
            f'<td>{_esc(note)}</td>'
            "</tr>"
        )

    return (
        f'<div class="fields-summary">Tổng cộng: <strong>{len(fields)}</strong> trường thuộc tính</div>'
        '<table class="fields-table">'
        "<thead><tr>"
        "<th>STT</th><th>Tên trường</th><th>Kiểu dữ liệu</th>"
        "<th>Độ dài</th><th>Độ chính xác</th><th>Alias / Ghi chú</th>"
        "</tr></thead>"
        f"<tbody>{''.join(rows_html)}</tbody>"
        "</table>"
    )


def render_html_report(
    project_info: Dict[str, Any],
    records: List[Dict[str, Any]],
    selected_keys: Iterable[str],
    generated_at: Optional[datetime] = None,
) -> str:
    """Render a standalone HTML report showing only the selected metadata attributes."""
    keys = normalize_selected_keys(selected_keys)
    ts = _timestamp_str(generated_at)

    project_name = project_info.get("base_name") or "Không rõ"
    project_crs = project_info.get("crs") or "Chưa xác định"
    project_path = project_info.get("file_name") or "(Project chưa lưu)"

    cards_html = []
    for idx, rec in enumerate(records, start=1):
        title_name = rec.get("layer_name") or rec.get("layer_id") or f"Lớp #{idx}"
        geom_badge = ""
        if "geometry_type" in rec and isinstance(rec["geometry_type"], dict):
            geom_badge = f'<span class="badge">{_esc(rec["geometry_type"].get("display", ""))}</span>'
        count_badge = ""
        if "feature_count" in rec and isinstance(rec["feature_count"], dict):
            count_badge = (
                f'<span class="badge badge-secondary">'
                f'{_esc(rec["feature_count"].get("display", ""))} đối tượng</span>'
            )

        rows_html = []
        for key in keys:
            label = get_attribute_label(key)
            if key == "fields":
                val_html = _render_fields_html_table(rec.get("fields", []))
            else:
                val_html = f'<span>{_esc(format_attribute_display(key, rec.get(key)))}</span>'
            rows_html.append(
                "<tr>"
                f'<td class="attr-label">{_esc(label)}</td>'
                f'<td class="attr-val">{val_html}</td>'
                "</tr>"
            )

        cards_html.append(
            '<section class="layer-card">'
            '<div class="layer-header">'
            f'<h2>{idx}. {_esc(title_name)}</h2>'
            f'<div class="badges">{geom_badge}{count_badge}</div>'
            "</div>"
            '<table class="meta-table">'
            f"<tbody>{''.join(rows_html)}</tbody>"
            "</table>"
            "</section>"
        )

    empty_notice = ""
    if not records:
        empty_notice = '<div class="empty">Chưa có lớp vector nào được chọn để hiển thị.</div>'

    return f"""<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="utf-8" />
<title>Báo cáo Metadata Lớp Vector - {_esc(project_name)}</title>
<style>
  body {{
    font-family: "Segoe UI", Arial, sans-serif;
    font-size: 13px;
    color: #1e293b;
    background: #f8fafc;
    margin: 0;
    padding: 14px;
    line-height: 1.45;
  }}
  .summary {{
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-left: 4px solid #1d4ed8;
    border-radius: 6px;
    padding: 12px 16px;
    margin-bottom: 14px;
  }}
  .summary h1 {{
    margin: 0 0 6px 0;
    font-size: 17px;
    color: #0f172a;
  }}
  .summary-grid {{
    color: #475569;
    font-size: 12px;
  }}
  .layer-card {{
    background: #ffffff;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    margin-bottom: 14px;
    overflow: hidden;
  }}
  .layer-header {{
    background: #eff6ff;
    border-bottom: 1px solid #bfdbfe;
    padding: 10px 14px;
    display: flex;
    justify-content: space-between;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
  }}
  .layer-header h2 {{
    margin: 0;
    font-size: 15px;
    color: #1e3a8a;
  }}
  .badges {{
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }}
  .badge {{
    background: #1d4ed8;
    color: #ffffff;
    padding: 2px 8px;
    border-radius: 12px;
    font-size: 11px;
    font-weight: 600;
  }}
  .badge-secondary {{
    background: #0f766e;
  }}
  .meta-table {{
    width: 100%;
    border-collapse: collapse;
  }}
  .meta-table > tbody > tr > td {{
    border-top: 1px solid #e2e8f0;
    padding: 8px 12px;
    vertical-align: top;
  }}
  .attr-label {{
    width: 210px;
    font-weight: 600;
    color: #334155;
    background: #f8fafc;
  }}
  .attr-val code {{
    background: #f1f5f9;
    padding: 1px 5px;
    border-radius: 3px;
    font-family: Consolas, monospace;
    font-size: 12px;
  }}
  .fields-summary {{
    margin-bottom: 6px;
    color: #334155;
  }}
  .fields-table {{
    width: 100%;
    border-collapse: collapse;
    font-size: 12px;
  }}
  .fields-table th, .fields-table td {{
    border: 1px solid #cbd5e1;
    padding: 5px 8px;
    text-align: left;
  }}
  .fields-table th {{
    background: #f1f5f9;
    color: #1e293b;
  }}
  .fields-table td.num {{
    text-align: right;
    width: 64px;
  }}
  .muted {{
    color: #64748b;
    font-style: italic;
  }}
  .empty {{
    background: #ffffff;
    border: 1px dashed #94a3b8;
    border-radius: 6px;
    padding: 20px;
    text-align: center;
    color: #64748b;
  }}
</style>
</head>
<body>
  <div class="summary">
    <h1>Metadata Các Lớp Dữ Liệu Vector</h1>
    <div class="summary-grid">
      <strong>Project:</strong> {_esc(project_name)} |
      <strong>Đường dẫn:</strong> {_esc(project_path)} |
      <strong>CRS Project:</strong> {_esc(project_crs)}<br/>
      <strong>Số lớp hiển thị:</strong> {len(records)} |
      <strong>Số thuộc tính chọn:</strong> {len(keys)} |
      <strong>Thời gian xuất:</strong> {_esc(ts)}
    </div>
  </div>
  {empty_notice}
  {''.join(cards_html)}
</body>
</html>
"""


def render_json_report(
    project_info: Dict[str, Any],
    records: List[Dict[str, Any]],
    selected_keys: Iterable[str],
    generated_at: Optional[datetime] = None,
) -> str:
    """Serialize extracted metadata records into formatted UTF-8 JSON."""
    keys = normalize_selected_keys(selected_keys)
    filtered_layers: List[Dict[str, Any]] = []
    for rec in records:
        layer_entry: Dict[str, Any] = {"layer_id": rec.get("layer_id", "")}
        for k in keys:
            if k in rec:
                layer_entry[k] = rec[k]
        filtered_layers.append(layer_entry)

    payload = {
        "project": project_info,
        "generated_at": _timestamp_str(generated_at),
        "selected_attributes": [
            {"key": k, "label": get_attribute_label(k)} for k in keys
        ],
        "layer_count": len(filtered_layers),
        "layers": filtered_layers,
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def export_csv(
    filepath: str,
    records: Iterable[Dict[str, Any]],
    selected_keys: Iterable[str],
) -> None:
    """Export metadata table to UTF-8 with BOM CSV file for clean Excel viewing."""
    headers, rows = build_table_data(records, selected_keys)
    with open(filepath, "w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh)
        writer.writerow(headers)
        writer.writerows(rows)


def export_json(
    filepath: str,
    project_info: Dict[str, Any],
    records: List[Dict[str, Any]],
    selected_keys: Iterable[str],
    generated_at: Optional[datetime] = None,
) -> None:
    """Export metadata report to a UTF-8 JSON file."""
    content = render_json_report(project_info, records, selected_keys, generated_at=generated_at)
    with open(filepath, "w", encoding="utf-8") as fh:
        fh.write(content)


def export_html(
    filepath: str,
    project_info: Dict[str, Any],
    records: List[Dict[str, Any]],
    selected_keys: Iterable[str],
    generated_at: Optional[datetime] = None,
) -> None:
    """Export metadata report to a standalone UTF-8 HTML file."""
    content = render_html_report(project_info, records, selected_keys, generated_at=generated_at)
    with open(filepath, "w", encoding="utf-8") as fh:
        fh.write(content)
