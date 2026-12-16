import math
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import (
    QPainter,
    QPainterPath,
    QColor,
    QPen,
    QFont,
    QGuiApplication
)
from PySide6.QtWidgets import QWidget


MENU_ITEMS = [
    {"label": "TASK\nVIEW", "action": "TASK_VIEW"},
    {"label": "SHOW\nDESKTOP", "action": "SHOW_DESKTOP"},
    {"label": "MAXIMIZE /\nRESTORE", "action": "MAXIMIZE_RESTORE"},
    {"label": "MINIMIZE", "action": "MINIMIZE"},
    {"label": "LOCK\nSCREEN", "action": "LOCK_SCREEN"},
    {"label": "MUTE\nAUDIO", "action": "MUTE"},
    {"label": "FILE\nEXPLORER", "action": "EXPLORER"},
    {"label": "TASK\nMANAGER", "action": "TASK_MANAGER"}
]


class RadialMenu(QWidget):

    def __init__(self):

        super().__init__()

        # Transparent, frameless, always-on-top overlay.

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint |
            Qt.WindowType.WindowStaysOnTopHint |
            Qt.WindowType.WindowTransparentForInput |
            Qt.WindowType.WindowDoesNotAcceptFocus |
            Qt.WindowType.Tool
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TranslucentBackground,
            True
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_ShowWithoutActivating,
            True
        )

        self.setAttribute(
            Qt.WidgetAttribute.WA_TransparentForMouseEvents,
            True
        )

        self.selected_index = None

        self.setGeometry(
            QGuiApplication.primaryScreen().geometry()
        )

        self.hide()

    # --------------------------------------------------
    # Menu state
    # --------------------------------------------------

    def open_menu(self):

        self.selected_index = None

        self.setGeometry(
            QGuiApplication.primaryScreen().geometry()
        )

        self.showFullScreen()
        self.raise_()

        self.update()

    def close_menu(self):

        self.selected_index = None

        self.hide()

    def set_selected(self, index):

        if self.selected_index != index:

            self.selected_index = index

            self.update()

    # --------------------------------------------------
    # Geometry helpers
    # --------------------------------------------------

    def polar_point(self, cx, cy, radius, angle):

        radians = math.radians(angle)

        return QPointF(
            cx + math.cos(radians) * radius,
            cy + math.sin(radians) * radius
        )

    def create_segment(
        self,
        cx,
        cy,
        inner_radius,
        outer_radius,
        start_angle,
        end_angle
    ):

        path = QPainterPath()

        path.moveTo(
            self.polar_point(
                cx, cy, inner_radius, start_angle
            )
        )

        path.lineTo(
            self.polar_point(
                cx, cy, outer_radius, start_angle
            )
        )

        # Draw the outer arc.

        steps = 20

        for step in range(1, steps + 1):

            angle = start_angle + (
                (end_angle - start_angle)
                * step / steps
            )

            path.lineTo(
                self.polar_point(
                    cx, cy, outer_radius, angle
                )
            )

        path.lineTo(
            self.polar_point(
                cx, cy, inner_radius, end_angle
            )
        )

        # Draw the inner arc in reverse.

        for step in range(steps - 1, -1, -1):

            angle = start_angle + (
                (end_angle - start_angle)
                * step / steps
            )

            path.lineTo(
                self.polar_point(
                    cx, cy, inner_radius, angle
                )
            )

        path.closeSubpath()

        return path

    # --------------------------------------------------
    # Rendering
    # --------------------------------------------------

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.RenderHint.Antialiasing
        )

        width = self.width()
        height = self.height()

        cx = width / 2
        cy = height / 2

        outer_radius = min(
            220,
            min(width, height) * 0.30
        )

        inner_radius = outer_radius * 0.42

        # Draw all eight segments.

        for index, item in enumerate(MENU_ITEMS):

            start_angle = -112.5 + index * 45
            end_angle = start_angle + 42

            path = self.create_segment(
                cx,
                cy,
                inner_radius,
                outer_radius,
                start_angle,
                end_angle
            )

            selected = (
                index == self.selected_index
            )

            if selected:

                fill = QColor(20, 130, 210, 205)
                border = QColor(100, 210, 255, 240)

            else:

                fill = QColor(14, 21, 33, 155)
                border = QColor(160, 190, 220, 100)

            painter.setBrush(fill)

            painter.setPen(
                QPen(border, 1.5)
            )

            painter.drawPath(path)

            # Calculate label position.

            middle_angle = (
                start_angle + end_angle
            ) / 2

            label_radius = (
                inner_radius + outer_radius
            ) / 2

            label_point = self.polar_point(
                cx,
                cy,
                label_radius,
                middle_angle
            )

            painter.setPen(
                QColor(245, 249, 255, 235)
            )

            painter.setFont(
                QFont("Segoe UI", 10, QFont.Weight.DemiBold)
            )

            label_rect = QRectF(
                label_point.x() - 55,
                label_point.y() - 25,
                110,
                50
            )

            painter.drawText(
                label_rect,
                Qt.AlignmentFlag.AlignCenter,
                item["label"]
            )

        # Central circle.

        painter.setBrush(
            QColor(8, 13, 23, 205)
        )

        painter.setPen(
            QPen(QColor(110, 180, 230, 150), 2)
        )

        center_radius = inner_radius - 9

        painter.drawEllipse(
            QPointF(cx, cy),
            center_radius,
            center_radius
        )

        # Central text.

        painter.setPen(
            QColor(235, 245, 255, 245)
        )

        painter.setFont(
            QFont("Segoe UI", 15, QFont.Weight.Bold)
        )

        painter.drawText(
            QRectF(cx - 65, cy - 35, 130, 30),
            Qt.AlignmentFlag.AlignCenter,
            "AIR OS"
        )

        painter.setFont(
            QFont("Segoe UI", 8)
        )

        if self.selected_index is not None:

            selected_label = MENU_ITEMS[
                self.selected_index
            ]["label"].replace("\n", " ")

            center_text = (
                f"{selected_label}\nPINCH TO EXECUTE"
            )

        else:

            center_text = (
                "POINT TO SELECT\nFIST TO CANCEL"
            )

        painter.drawText(
            QRectF(
                cx - 72,
                cy + 2,
                144,
                43
            ),
            Qt.AlignmentFlag.AlignCenter,
            center_text
        )

        painter.end()
