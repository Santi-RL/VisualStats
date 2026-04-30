"""
VisualStats - Overlay de estadísticas para escritorio
Un reemplazo moderno para Desktop Overlay Host + RTSS + MSI Afterburner
"""

import sys
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QIcon
from app.ui.overlay import StatsOverlay
from app.ui.tray_icon import TrayIcon, get_icon_path
from app.config import Config


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(False)  # No cerrar al ocultar ventana
    app.setWindowIcon(QIcon(get_icon_path()))
    
    # Cargar configuración
    config = Config()
    
    # Crear overlay
    overlay = StatsOverlay(config)
    overlay.show()
    
    # Cargar visibilidad de elementos guardada
    overlay.load_visibility_settings()
    
    # Crear ícono en el system tray
    tray = TrayIcon(overlay, config)
    
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
