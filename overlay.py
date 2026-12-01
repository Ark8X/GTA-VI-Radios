import os
from PyQt6.QtCore import Qt, QRect, QSize
from PyQt6.QtGui import QColor, QFont, QPainter, QPen, QPixmap, QPainterPath
from PyQt6.QtWidgets import QApplication, QWidget

from config import BASE_DIR


class RadioOverlay(QWidget):
    """Transparent top-of-screen GTA VI style radio carousel overlay."""

    VISIBLE_COUNT = 5
    ICON_SIZE = 96
    ICON_GAP = 18
    TOP_MARGIN = 36

    def __init__(self):
        super().__init__()
        self.stations: list[dict] = []
        self.pixmaps: dict[str, QPixmap] = {}
        self.current_index: int = 0

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating, True)

        width = self.VISIBLE_COUNT * self.ICON_SIZE + (self.VISIBLE_COUNT - 1) * self.ICON_GAP + 120
        height = self.ICON_SIZE + 90
        self.setFixedSize(width, height)
        self._reposition()

    def _reposition(self) -> None:
        screen = QApplication.primaryScreen()
        if not screen:
            return
        geo = screen.geometry()
        x = geo.x() + (geo.width() - self.width()) // 2
        y = geo.y() + self.TOP_MARGIN
        self.move(x, y)

    def set_stations(self, stations: list[dict]) -> None:
        cancel_item = {"id": "__cancel__", "name": "Annuler", "icon": "assets/icons/__cancel__.png", "spotify_url": ""}
        self.stations = list(stations) + [cancel_item]
        self.pixmaps.clear()
        for st in self.stations:
            icon_rel = st.get("icon", "")
            if icon_rel:
                full_path = os.path.join(BASE_DIR, icon_rel)
                if os.path.exists(full_path):
                    pm = QPixmap(full_path)
                    if not pm.isNull():
                        # Scale keeping aspect ratio without stretching
                        scaled = pm.scaled(
                            self.ICON_SIZE,
                            self.ICON_SIZE,
                            Qt.AspectRatioMode.KeepAspectRatio,
                            Qt.TransformationMode.SmoothTransformation,
                        )
                        self.pixmaps[st["id"]] = scaled
        if self.stations:
            self.current_index %= len(self.stations)
        self.update()

    def scroll_step(self, delta: int) -> None:
        if not self.stations:
            return
        self.current_index = (self.current_index + delta) % len(self.stations)
        self.update()

    def current_station(self) -> dict | None:
        if not self.stations:
            return None
        return self.stations[self.current_index]

    def show_overlay(self) -> None:
        self._reposition()
        self.show()
        self.raise_()
        self.update()

    def hide_overlay(self) -> None:
        self.hide()

    def paintEvent(self, event) -> None:
        if not self.stations:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing, True)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform, True)

        n = len(self.stations)
        half = self.VISIBLE_COUNT // 2
        total_w = self.VISIBLE_COUNT * self.ICON_SIZE + (self.VISIBLE_COUNT - 1) * self.ICON_GAP
        start_x = (self.width() - total_w) // 2
        y_top = 10

        # Draw 5 visible slots centered on current_index
        for slot in range(self.VISIBLE_COUNT):
            offset = slot - half
            idx = (self.current_index + offset) % n
            st = self.stations[idx]
            x = start_x + slot * (self.ICON_SIZE + self.ICON_GAP)
            rect = QRect(x, y_top, self.ICON_SIZE, self.ICON_SIZE)

            # Slight dim for non-selected stations
            painter.save()
            if offset != 0:
                painter.setOpacity(0.72)

            pm = self.pixmaps.get(st["id"])
            if st["id"] == "__cancel__":
                pm = self.pixmaps.get("__cancel__")
                if pm:
                    px = rect.x() + (rect.width() - pm.width()) // 2
                    py = rect.y() + (rect.height() - pm.height()) // 2
                    painter.drawPixmap(px, py, pm)
                else:
                    painter.fillRect(rect, QColor(45, 42, 48, 190))
                    painter.setPen(QColor(200, 200, 200, 180))
                    painter.setFont(QFont("Segoe UI", 32, QFont.Weight.Normal))
                    painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "✕")
            elif pm:
                px = rect.x() + (rect.width() - pm.width()) // 2
                py = rect.y() + (rect.height() - pm.height()) // 2
                painter.drawPixmap(px, py, pm)
            else:
                painter.fillRect(rect, QColor(30, 30, 35, 220))
                painter.setPen(QColor(255, 255, 255))
                painter.setFont(QFont("Segoe UI", 10, QFont.Weight.Bold))
                painter.drawText(rect, Qt.AlignmentFlag.AlignCenter | Qt.TextFlag.TextWordWrap, st["name"])

            painter.restore()

            # Crisp white border on the active (center) station
            if offset == 0:
                pen = QPen(QColor(255, 255, 255, 255), 3.5)
                painter.setPen(pen)
                painter.drawRect(rect.adjusted(-1, -1, 1, 1))

        # Draw left/right chevrons
        painter.setPen(QColor(255, 255, 255, 220))
        painter.setFont(QFont("Segoe UI", 16, QFont.Weight.Bold))
        painter.drawText(QRect(start_x - 32, y_top, 24, self.ICON_SIZE), Qt.AlignmentFlag.AlignCenter, "<")
        painter.drawText(QRect(start_x + total_w + 8, y_top, 24, self.ICON_SIZE), Qt.AlignmentFlag.AlignCenter, ">")

        # Draw progress bar indicator below icons
        bar_w = 180
        bar_h = 4
        bar_x = (self.width() - bar_w) // 2
        bar_y = y_top + self.ICON_SIZE + 14
        painter.fillRect(QRect(bar_x, bar_y, bar_w, bar_h), QColor(255, 255, 255, 70))
        if n > 0:
            thumb_w = max(14, bar_w // n)
            thumb_x = bar_x + int((bar_w - thumb_w) * (self.current_index / max(1, n - 1)))
            painter.fillRect(QRect(thumb_x, bar_y, thumb_w, bar_h), QColor(255, 255, 255, 240))

        # Draw active station name with subtle shadow
        active_name = self.stations[self.current_index]["name"].upper()
        name_rect = QRect(0, bar_y + 12, self.width(), 34)
        painter.setFont(QFont("Segoe UI", 15, QFont.Weight.Bold))

        painter.setPen(QColor(0, 0, 0, 180))
        painter.drawText(name_rect.translated(1, 2), Qt.AlignmentFlag.AlignCenter, active_name)
        painter.setPen(QColor(255, 255, 255, 255))
        painter.drawText(name_rect, Qt.AlignmentFlag.AlignCenter, active_name)
