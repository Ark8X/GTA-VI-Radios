import os
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
)
from pynput import keyboard

from config import STATIONS_PATH, load_settings, load_stations, save_settings, save_stations
from hooks import normalize_key


class SettingsDialog(QDialog):
    """Settings window for activation key and Spotify playlist URLs."""

    def __init__(self, on_saved_callback=None, parent=None):
        super().__init__(parent)
        self.on_saved_callback = on_saved_callback
        self.setWindowTitle("GTA VI Radio — Paramètres")
        self.resize(680, 520)

        self.settings = load_settings()
        self.stations = load_stations()
        self._capturing_key = False
        self._capture_listener = None

        layout = QVBoxLayout(self)

        # Activation key row
        key_row = QHBoxLayout()
        key_row.addWidget(QLabel("Touche d'activation (maintenir) :"))
        self.key_btn = QPushButton(self.settings["activation_key"].upper())
        self.key_btn.setMinimumWidth(140)
        self.key_btn.clicked.connect(self._start_key_capture)
        key_row.addWidget(self.key_btn)
        key_row.addStretch()
        layout.addLayout(key_row)

        # Options
        self.auto_play_cb = QCheckBox("Lancer la lecture automatiquement (Entrée/Espace)")
        self.auto_play_cb.setChecked(self.settings.get("auto_play", True))
        layout.addWidget(self.auto_play_cb)

        self.restore_focus_cb = QCheckBox("Rendre le focus à la fenêtre précédente après lancement")
        self.restore_focus_cb.setChecked(self.settings.get("restore_focus", True))
        layout.addWidget(self.restore_focus_cb)

        # Stations table
        layout.addWidget(QLabel("Stations GTA VI & Playlists Spotify (colle tes liens https://open.spotify.com/playlist/... ou spotify:playlist:...) :"))
        self.table = QTableWidget(len(self.stations), 2)
        self.table.setHorizontalHeaderLabels(["Station", "Lien / URI Playlist Spotify"])
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.ResizeToContents)
        self.table.horizontalHeader().setSectionResizeMode(1, QHeaderView.ResizeMode.Stretch)

        for row, st in enumerate(self.stations):
            name_item = QTableWidgetItem(st["name"])
            name_item.setFlags(name_item.flags() & ~Qt.ItemFlag.ItemIsEditable)
            self.table.setItem(row, 0, name_item)
            self.table.setItem(row, 1, QTableWidgetItem(st.get("spotify_url", "")))

        layout.addWidget(self.table)

        # Bottom buttons
        btn_row = QHBoxLayout()
        open_json_btn = QPushButton("Ouvrir stations.json")
        open_json_btn.clicked.connect(lambda: os.startfile(STATIONS_PATH))
        btn_row.addWidget(open_json_btn)
        btn_row.addStretch()

        save_btn = QPushButton("Enregistrer")
        save_btn.clicked.connect(self._save)
        cancel_btn = QPushButton("Annuler")
        cancel_btn.clicked.connect(self.reject)
        btn_row.addWidget(save_btn)
        btn_row.addWidget(cancel_btn)
        layout.addLayout(btn_row)

    def _start_key_capture(self) -> None:
        if self._capturing_key:
            return
        self._capturing_key = True
        self.key_btn.setText("Appuie sur une touche...")

        def on_press(key):
            name = normalize_key(key)
            self.settings["activation_key"] = name
            self.key_btn.setText(name.upper())
            self._capturing_key = False
            return False  # stop listener

        self._capture_listener = keyboard.Listener(on_press=on_press)
        self._capture_listener.start()

    def _save(self) -> None:
        self.settings["auto_play"] = self.auto_play_cb.isChecked()
        self.settings["restore_focus"] = self.restore_focus_cb.isChecked()
        save_settings(self.settings)

        for row, st in enumerate(self.stations):
            item = self.table.item(row, 1)
            st["spotify_url"] = item.text().strip() if item else ""
        save_stations(self.stations)

        if self.on_saved_callback:
            self.on_saved_callback()
        self.accept()
