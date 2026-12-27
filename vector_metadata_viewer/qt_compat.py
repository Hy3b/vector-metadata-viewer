"""Qt5 / Qt6 compatibility helpers for QGIS 3 and QGIS 4 plugins."""

from qgis.PyQt.QtCore import Qt
from qgis.PyQt.QtWidgets import QAbstractItemView, QHeaderView

try:
    from qgis.PyQt.QtGui import QAction
except ImportError:
    from qgis.PyQt.QtWidgets import QAction


def _resolve_enum(owner, scoped_group: str, name: str):
    """Resolve a Qt6 scoped enum with fallback to a Qt5 flat enum."""
    group = getattr(owner, scoped_group, None)
    if group is not None and hasattr(group, name):
        return getattr(group, name)
    return getattr(owner, name)


CHECKED = _resolve_enum(Qt, "CheckState", "Checked")
UNCHECKED = _resolve_enum(Qt, "CheckState", "Unchecked")

USER_ROLE = _resolve_enum(Qt, "ItemDataRole", "UserRole")

ITEM_IS_USER_CHECKABLE = _resolve_enum(Qt, "ItemFlag", "ItemIsUserCheckable")
ITEM_IS_ENABLED = _resolve_enum(Qt, "ItemFlag", "ItemIsEnabled")
ITEM_IS_SELECTABLE = _resolve_enum(Qt, "ItemFlag", "ItemIsSelectable")

ALIGN_LEFT = _resolve_enum(Qt, "AlignmentFlag", "AlignLeft")
ALIGN_TOP = _resolve_enum(Qt, "AlignmentFlag", "AlignTop")
ALIGN_VCENTER = _resolve_enum(Qt, "AlignmentFlag", "AlignVCenter")

HORIZONTAL = _resolve_enum(Qt, "Orientation", "Horizontal")

NO_EDIT_TRIGGERS = _resolve_enum(QAbstractItemView, "EditTrigger", "NoEditTriggers")
SELECT_ROWS = _resolve_enum(QAbstractItemView, "SelectionBehavior", "SelectRows")

RESIZE_STRETCH = _resolve_enum(QHeaderView, "ResizeMode", "Stretch")
RESIZE_TO_CONTENTS = _resolve_enum(QHeaderView, "ResizeMode", "ResizeToContents")
RESIZE_INTERACTIVE = _resolve_enum(QHeaderView, "ResizeMode", "Interactive")


def exec_dialog(dialog) -> int:
    """Execute a Qt dialog safely across Qt5 (exec_) and Qt6 (exec)."""
    if hasattr(dialog, "exec"):
        return dialog.exec()
    return dialog.exec_()
