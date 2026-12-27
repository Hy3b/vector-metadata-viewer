"""Tests for QGIS plugin entrypoint, lifecycle, and Qt5/Qt6 enum compatibility."""

from __future__ import annotations

import importlib
import sys
import types


def _install_fake_qgis(qt6_scoped: bool = False):
    """Install minimal fake qgis.* modules in sys.modules for testing."""
    qgis_mod = types.ModuleType("qgis")
    pyqt_mod = types.ModuleType("qgis.PyQt")
    qtcore_mod = types.ModuleType("qgis.PyQt.QtCore")
    qtgui_mod = types.ModuleType("qgis.PyQt.QtGui")
    qtwidgets_mod = types.ModuleType("qgis.PyQt.QtWidgets")
    core_mod = types.ModuleType("qgis.core")

    class FakeSignal:
        def __init__(self):
            self.callbacks = []

        def connect(self, cb):
            self.callbacks.append(cb)

        def disconnect(self, cb):
            if cb in self.callbacks:
                self.callbacks.remove(cb)

        def emit(self, *args):
            for cb in list(self.callbacks):
                cb(*args)

    class FakeQt:
        pass

    class FakeAbstractItemView:
        pass

    class FakeHeaderView:
        pass

    if qt6_scoped:
        FakeQt.CheckState = types.SimpleNamespace(Checked=2, Unchecked=0)
        FakeQt.ItemDataRole = types.SimpleNamespace(UserRole=256)
        FakeQt.ItemFlag = types.SimpleNamespace(
            ItemIsUserCheckable=16, ItemIsEnabled=32, ItemIsSelectable=1
        )
        FakeQt.AlignmentFlag = types.SimpleNamespace(AlignLeft=1, AlignTop=32, AlignVCenter=128)
        FakeQt.Orientation = types.SimpleNamespace(Horizontal=1)
        FakeAbstractItemView.EditTrigger = types.SimpleNamespace(NoEditTriggers=0)
        FakeAbstractItemView.SelectionBehavior = types.SimpleNamespace(SelectRows=1)
        FakeHeaderView.ResizeMode = types.SimpleNamespace(
            Stretch=1, ResizeToContents=3, Interactive=0
        )
    else:
        FakeQt.Checked = 2
        FakeQt.Unchecked = 0
        FakeQt.UserRole = 256
        FakeQt.ItemIsUserCheckable = 16
        FakeQt.ItemIsEnabled = 32
        FakeQt.ItemIsSelectable = 1
        FakeQt.AlignLeft = 1
        FakeQt.AlignTop = 32
        FakeQt.AlignVCenter = 128
        FakeQt.Horizontal = 1
        FakeAbstractItemView.NoEditTriggers = 0
        FakeAbstractItemView.SelectRows = 1
        FakeHeaderView.Stretch = 1
        FakeHeaderView.ResizeToContents = 3
        FakeHeaderView.Interactive = 0

    class FakeWidgetBase:
        def __init__(self, *args, **kwargs):
            pass

    class FakeAction:
        def __init__(self, icon, text, parent=None):
            self.icon = icon
            self.text = text
            self.parent = parent
            self.triggered = FakeSignal()
            self.status_tip = ""

        def setStatusTip(self, tip):
            self.status_tip = tip

    class FakeIcon:
        def __init__(self, path=""):
            self.path = path

    qtcore_mod.Qt = FakeQt
    qtgui_mod.QIcon = FakeIcon
    qtgui_mod.QFont = FakeWidgetBase
    qtwidgets_mod.QAbstractItemView = FakeAbstractItemView
    qtwidgets_mod.QHeaderView = FakeHeaderView
    if qt6_scoped:
        qtgui_mod.QAction = FakeAction
    else:
        qtwidgets_mod.QAction = FakeAction

    for widget_name in (
        "QApplication",
        "QCheckBox",
        "QDialog",
        "QFileDialog",
        "QGridLayout",
        "QGroupBox",
        "QHBoxLayout",
        "QLabel",
        "QLineEdit",
        "QListWidget",
        "QListWidgetItem",
        "QMessageBox",
        "QPlainTextEdit",
        "QPushButton",
        "QScrollArea",
        "QSplitter",
        "QTableWidget",
        "QTableWidgetItem",
        "QTabWidget",
        "QTextBrowser",
        "QVBoxLayout",
        "QWidget",
    ):
        setattr(qtwidgets_mod, widget_name, FakeWidgetBase)

    core_mod.QgsProject = types.SimpleNamespace(instance=lambda: None)
    core_mod.QgsVectorLayer = object
    core_mod.QgsMapLayerType = types.SimpleNamespace(VectorLayer=0)
    core_mod.QgsWkbTypes = types.SimpleNamespace(
        PointGeometry=0,
        LineGeometry=1,
        PolygonGeometry=2,
        NullGeometry=4,
        displayString=lambda x: str(x),
        hasZ=lambda x: False,
        hasM=lambda x: False,
    )
    core_mod.QgsUnitTypes = types.SimpleNamespace(toString=lambda x: str(x))

    fake_modules = {
        "qgis": qgis_mod,
        "qgis.PyQt": pyqt_mod,
        "qgis.PyQt.QtCore": qtcore_mod,
        "qgis.PyQt.QtGui": qtgui_mod,
        "qgis.PyQt.QtWidgets": qtwidgets_mod,
        "qgis.core": core_mod,
    }
    return fake_modules


class FakeIface:
    def __init__(self):
        self.toolbar_actions = []
        self.vector_menu_actions = []

    def mainWindow(self):
        return None

    def addToolBarIcon(self, action):
        self.toolbar_actions.append(action)

    def removeToolBarIcon(self, action):
        if action in self.toolbar_actions:
            self.toolbar_actions.remove(action)

    def addPluginToVectorMenu(self, menu_name, action):
        self.vector_menu_actions.append((menu_name, action))

    def removePluginVectorMenu(self, menu_name, action):
        entry = (menu_name, action)
        if entry in self.vector_menu_actions:
            self.vector_menu_actions.remove(entry)


def _with_fake_qgis(monkeypatch, qt6_scoped: bool):
    for mod_name in list(sys.modules):
        if mod_name == "qgis" or mod_name.startswith("qgis.") or mod_name.startswith(
            "vector_metadata_viewer"
        ):
            monkeypatch.delitem(sys.modules, mod_name, raising=False)
    for mod_name, mod_obj in _install_fake_qgis(qt6_scoped=qt6_scoped).items():
        monkeypatch.setitem(sys.modules, mod_name, mod_obj)


def test_qt_compat_qt5_and_qt6_enums(monkeypatch):
    for scoped in (False, True):
        _with_fake_qgis(monkeypatch, qt6_scoped=scoped)
        qt_compat = importlib.import_module("vector_metadata_viewer.qt_compat")
        assert qt_compat.CHECKED == 2
        assert qt_compat.UNCHECKED == 0
        assert qt_compat.USER_ROLE == 256
        assert qt_compat.RESIZE_STRETCH == 1
        assert qt_compat.QAction is not None

        class Dlg5:
            def exec_(self):
                return 42

        class Dlg6:
            def exec(self):
                return 99

        assert qt_compat.exec_dialog(Dlg5()) == 42
        assert qt_compat.exec_dialog(Dlg6()) == 99


def test_plugin_class_factory_init_run_unload(monkeypatch):
    _with_fake_qgis(monkeypatch, qt6_scoped=True)
    pkg = importlib.import_module("vector_metadata_viewer")
    plugin_mod = importlib.import_module("vector_metadata_viewer.plugin")

    class StubDialog:
        def __init__(self, iface=None, parent=None):
            self.iface = iface
            self.refresh_calls = 0
            self.shown = False
            self.cleaned = False
            self.closed = False

        def refresh_layers(self):
            self.refresh_calls += 1

        def show(self):
            self.shown = True

        def raise_(self):
            pass

        def activateWindow(self):
            pass

        def cleanup(self):
            self.cleaned = True

        def close(self):
            self.closed = True

        def deleteLater(self):
            pass

    monkeypatch.setattr(plugin_mod, "VectorMetadataDialog", StubDialog)

    iface = FakeIface()
    plugin = pkg.classFactory(iface)
    plugin.initGui()

    assert len(iface.toolbar_actions) == 1
    assert len(iface.vector_menu_actions) == 1

    plugin.run()
    assert plugin.dialog is not None
    assert plugin.dialog.shown is True

    # Calling run() again refreshes the existing dialog rather than recreating it
    plugin.run()
    assert plugin.dialog.refresh_calls == 1

    plugin.unload()
    assert iface.toolbar_actions == []
    assert iface.vector_menu_actions == []
    assert plugin.dialog is None
