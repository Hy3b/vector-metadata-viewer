"""Main QGIS plugin class for Vector Metadata Viewer."""

from __future__ import annotations

import os
from typing import Optional

from qgis.PyQt.QtGui import QIcon

from .dialog import VectorMetadataDialog
from .qt_compat import QAction


class VectorMetadataViewerPlugin:
    """QGIS Plugin implementation managing toolbar, menu actions, and dialog lifecycle."""

    MENU_NAME = "&Vector Metadata Viewer"

    def __init__(self, iface):
        self.iface = iface
        self.plugin_dir = os.path.dirname(__file__)
        self.action: Optional[QAction] = None
        self.dialog: Optional[VectorMetadataDialog] = None

    def initGui(self) -> None:
        """Create menu entries and toolbar icons inside the QGIS GUI."""
        icon_path = os.path.join(self.plugin_dir, "icon.png")
        icon = QIcon(icon_path) if os.path.exists(icon_path) else QIcon()

        parent = self.iface.mainWindow() if self.iface is not None else None
        self.action = QAction(icon, "Vector Metadata Viewer", parent)
        self.action.setStatusTip("Đọc và hiển thị metadata các lớp vector trong project")
        self.action.triggered.connect(self.run)

        if self.iface is not None:
            self.iface.addToolBarIcon(self.action)
            if hasattr(self.iface, "addPluginToVectorMenu"):
                self.iface.addPluginToVectorMenu(self.MENU_NAME, self.action)
            else:
                self.iface.addPluginToMenu(self.MENU_NAME, self.action)

    def unload(self) -> None:
        """Remove plugin menu items, toolbar icons, and clean up dialog resources."""
        if self.dialog is not None:
            self.dialog.cleanup()
            self.dialog.close()
            self.dialog.deleteLater()
            self.dialog = None

        if self.iface is not None and self.action is not None:
            self.iface.removeToolBarIcon(self.action)
            if hasattr(self.iface, "removePluginVectorMenu"):
                self.iface.removePluginVectorMenu(self.MENU_NAME, self.action)
            elif hasattr(self.iface, "removePluginMenu"):
                self.iface.removePluginMenu(self.MENU_NAME, self.action)

        self.action = None

    def run(self) -> None:
        """Open (or raise) the Vector Metadata Viewer dialog and refresh layers."""
        if self.dialog is None:
            parent = self.iface.mainWindow() if self.iface is not None else None
            self.dialog = VectorMetadataDialog(iface=self.iface, parent=parent)
        else:
            self.dialog.refresh_layers()

        self.dialog.show()
        self.dialog.raise_()
        self.dialog.activateWindow()
