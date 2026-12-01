import os
import sys
from PyQt6.QtGui import QAction, QIcon, QPixmap, QPainter, QColor
from PyQt6.QtWidgets import QApplication, QMenu, QSystemTrayIcon

from config import BASE_DIR, STATIONS_PATH, load_settings, load_stations
from hooks import GlobalHooks
from overlay import RadioOverlay
from settings_ui import SettingsDialog
from spotify_launcher import launch_playlist, start_spicetify_bridge


def create_tray_icon() -> QIcon:
    """Use the Justice GTA VI cover as app icon."""
    for name in ("app_icon.png", "app_icon.ico"):
        path = os.path.join(BASE_DIR, "assets", name)
        if os.path.exists(path):
            return QIcon(path)
    # Fallback
    pm = QPixmap(64, 64)
    pm.fill(QColor(20, 20, 25))
    p = QPainter(pm)
    p.setPen(QColor(255, 210, 60))
    p.drawText(pm.rect(), 0x84, "VI")
    p.end()
    return QIcon(pm)


class RadioApp:
    def __init__(self):
        self.app = QApplication(sys.argv)
        self.app.setQuitOnLastWindowClosed(False)

        self.settings = load_settings()
        self.stations = load_stations()

        self.overlay = RadioOverlay()
        self.overlay.set_stations(self.stations)

        self.hooks = GlobalHooks(self.settings["activation_key"])
        self.hooks.activated.connect(self.overlay.show_overlay)
        self.hooks.scrolled.connect(self.overlay.scroll_step)
        self.hooks.deactivated.connect(self._on_release)
        self.hooks.start()
        start_spicetify_bridge()

        # System Tray
        self.tray = QSystemTrayIcon(create_tray_icon(), self.app)
        self.tray.setToolTip("GTA VI Spotify Radio")
        menu = QMenu()

        settings_action = QAction("Paramètres...", menu)
        settings_action.triggered.connect(self._open_settings)
        menu.addAction(settings_action)

        json_action = QAction("Ouvrir stations.json", menu)
        json_action.triggered.connect(lambda: os.startfile(STATIONS_PATH))
        menu.addAction(json_action)

        reload_action = QAction("Recharger la configuration", menu)
        reload_action.triggered.connect(self.reload_config)
        menu.addAction(reload_action)

        menu.addSeparator()
        quit_action = QAction("Quitter", menu)
        quit_action.triggered.connect(self._quit)
        menu.addAction(quit_action)

        self.tray.setContextMenu(menu)
        self.tray.show()

    def _on_release(self) -> None:
        self.overlay.hide_overlay()
        st = self.overlay.current_station()
        if st and st.get("id") != "__cancel__" and st.get("spotify_url"):
            launch_playlist(
                st["spotify_url"],
                auto_play=self.settings.get("auto_play", True),
                restore_focus=self.settings.get("restore_focus", True),
            )

    def _open_settings(self) -> None:
        dlg = SettingsDialog(on_saved_callback=self.reload_config)
        dlg.exec()

    def reload_config(self) -> None:
        self.settings = load_settings()
        self.stations = load_stations()
        self.overlay.set_stations(self.stations)
        self.hooks.set_activation_key(self.settings["activation_key"])

    def _quit(self) -> None:
        self.hooks.stop()
        self.tray.hide()
        self.app.quit()

    def run(self) -> int:
        return self.app.exec()


if __name__ == "__main__":
    sys.exit(RadioApp().run())
