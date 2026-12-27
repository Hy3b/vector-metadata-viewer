"""QGIS Plugin entrypoint for Vector Metadata Viewer."""


def classFactory(iface):
    """Instantiate VectorMetadataViewerPlugin for QGIS."""
    from .plugin import VectorMetadataViewerPlugin

    return VectorMetadataViewerPlugin(iface)
