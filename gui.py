# -*- coding: utf-8 -*-
"""右键管家 PySide6 界面：参考 UI设计_新Key 的浅色卡片风格。"""

from __future__ import annotations

import ctypes
import sys
from pathlib import Path
from typing import Any

from PySide6.QtCore import (
    Property,
    QEasingCurve,
    QParallelAnimationGroup,
    QPointF,
    QPropertyAnimation,
    QRectF,
    QSize,
    Qt,
    QTimer,
    QUrl,
    Signal,
)
from PySide6.QtGui import (
    QColor,
    QDesktopServices,
    QFont,
    QFontMetrics,
    QPainter,
    QPainterPath,
    QPen,
)
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMainWindow,
    QPushButton,
    QScrollArea,
    QSizeGrip,
    QSizePolicy,
    QStackedWidget,
    QVBoxLayout,
    QWidget,
)

import core
from icons import load_icon

C_BG = "#F5F7FB"
C_TEXT = "#1E293B"
C_SUB = "#64748B"
C_MUTED = "#94A3B8"
C_BORDER = "#E7EDF6"
C_PRIMARY = "#2563EB"

PROJECT_URL = "https://github.com/Zeray-World/RightMenuManager"
PROJECT_LINK_TEXT = "项目地址:Zeray-World/RightMenuManager"
CREDIT_TEXT = "--- Zeray制作 求个star!"

ROW_HEIGHT = 78

SOURCE_PALETTE = {
    "传统": ("#EAF1FF", "#2563EB"),
    "新式": ("#F1EBFF", "#7C3AED"),
    "系统": ("#F1F5F9", "#64748B"),
}

GLOBAL_QSS = """
QPushButton { border: none; outline: none; }
QPushButton[variant="nav"] {
    text-align: left; padding: 10px 14px; border-radius: 11px;
    color: #5B6B82; font-size: 14px; background: transparent;
}
QPushButton[variant="nav"]:hover { background: #E6EEFB; color: #1E293B; }
QPushButton[variant="nav"]:checked { background: #DCE8FF; color: #1D4ED8; font-weight: 600; }
QPushButton[variant="primary"] {
    background: #2563EB; color: #FFFFFF; border-radius: 10px;
    padding: 0 18px; font-size: 13px; font-weight: 600;
}
QPushButton[variant="primary"]:hover { background: #1D4ED8; }
QPushButton[variant="primary"]:pressed { background: #1E40AF; }
QPushButton[variant="ghost"] {
    background: #FFFFFF; color: #334155; border: 1px solid #E2E8F0;
    border-radius: 10px; padding: 0 16px; font-size: 13px;
}
QPushButton[variant="ghost"]:hover { background: #F8FAFC; border-color: #CBD5E1; }
QPushButton[variant="soft"] {
    background: #EEF4FF; color: #1D4ED8; border-radius: 10px;
    padding: 0 14px; font-size: 12px; font-weight: 600;
}
QPushButton[variant="soft"]:hover { background: #DCE8FF; }
QPushButton[variant="danger"] {
    background: #FEF2F2; color: #DC2626; border: 1px solid #FECACA;
    border-radius: 10px; padding: 0 14px; font-size: 12px; font-weight: 600;
}
QPushButton[variant="danger"]:hover { background: #FEE2E2; }
QPushButton[variant="amber"] {
    background: #FFF7ED; color: #C2410C; border: 1px solid #FED7AA;
    border-radius: 10px; padding: 0 12px; font-size: 12px; font-weight: 600;
}
QPushButton[variant="amber"]:hover { background: #FFEDD5; }
QPushButton[variant="win"] {
    background: transparent; color: #64748B; border-radius: 8px;
    font-size: 15px; padding: 0;
}
QPushButton[variant="win"]:hover { background: #E3EBF7; color: #1E293B; }
QPushButton[variant="winclose"] {
    background: transparent; color: #64748B; border-radius: 8px;
    font-size: 17px; padding: 0;
}
QPushButton[variant="winclose"]:hover { background: #FEE2E2; color: #DC2626; }
QPushButton[variant="link"] {
    background: transparent; color: #2563EB; border: none;
    font-size: 13px; font-weight: 600; padding: 0 2px; text-align: left;
}
QPushButton[variant="link"]:hover { color: #1D4ED8; }
QLineEdit {
    background: #EEF2F8; border: 1px solid transparent; border-radius: 11px;
    padding: 0 14px; color: #1E293B; font-size: 13px;
    selection-background-color: #BFDBFE;
}
QLineEdit:focus { background: #FFFFFF; border: 1px solid #BFD4FF; }
QWidget#root { background: transparent; }
QFrame#surface {
    background: #F5F7FB; border: 1px solid #D8E2F0; border-radius: 18px;
}
QFrame#sidebar {
    background: #F1F5FB; border: none; border-right: 1px solid #E7EDF6;
    border-top-left-radius: 17px; border-bottom-left-radius: 17px;
}
QSizeGrip { background: transparent; width: 16px; height: 16px; }
QFrame#card { background: #FFFFFF; border: 1px solid #E7EDF6; border-radius: 18px; }
QFrame#statCard { background: #FFFFFF; border: 1px solid #E7EDF6; border-radius: 16px; }
QFrame#pendingBar { background: #FFFFFF; border: 1px solid #E2EAF6; border-radius: 16px; }
QFrame#adminCard { background: #FFFFFF; border: 1px solid #E7EDF6; border-radius: 14px; }
QFrame#banner { background: #FFF7ED; border: 1px solid #FED7AA; border-radius: 12px; }
QFrame#backupCard { background: #FFFFFF; border: 1px solid #E7EDF6; border-radius: 14px; }
"""

DIALOG_QSS = """
QDialog#appDialog { background: #FFFFFF; border: 1px solid #D8E2F0; border-radius: 16px; }
QFrame#dialogCard { background: #F8FAFC; border: 1px solid #EDF2F8; border-radius: 11px; }
QFrame#noteCard { background: #F8FAFC; border: 1px solid #E7EDF6; border-radius: 12px; }
QFrame#warnCard { background: #FFF7ED; border: 1px solid #FED7AA; border-radius: 12px; }
QFrame#errorCard { background: #FEF2F2; border: 1px solid #FECACA; border-radius: 12px; }
"""

SCROLL_QSS = """
QScrollArea { background: transparent; border: none; }
QScrollBar:vertical { background: transparent; width: 8px; margin: 2px; }
QScrollBar::handle:vertical { background: #CBD5E1; border-radius: 4px; min-height: 26px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0px; }
QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical { background: transparent; }
"""


# ---------------------------------------------------------------------------
# 小工具
# ---------------------------------------------------------------------------

def make_label(text: str, px: int = 13, color: str = C_TEXT, bold: bool = False) -> QLabel:
    label = QLabel(text)
    weight = "700" if bold else "400"
    label.setStyleSheet(
        f"color: {color}; font-size: {px}px; font-weight: {weight}; "
        "background: transparent; border: none;"
    )
    return label


def make_button(text: str, variant: str = "ghost", min_h: int = 38) -> QPushButton:
    button = QPushButton(text)
    button.setProperty("variant", variant)
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.setMinimumHeight(min_h)
    return button


def make_link_button(text: str, url: str) -> QPushButton:
    button = QPushButton(text)
    button.setProperty("variant", "link")
    button.setCursor(Qt.CursorShape.PointingHandCursor)
    button.clicked.connect(lambda checked=False, u=url: QDesktopServices.openUrl(QUrl(u)))
    return button


def _setup_dialog(dialog: QDialog) -> None:
    dialog.setObjectName("appDialog")
    dialog.setWindowFlags(Qt.WindowType.Dialog | Qt.WindowType.FramelessWindowHint)
    dialog.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)


def make_tag(source: str) -> QLabel:
    bg, fg = SOURCE_PALETTE.get(source, SOURCE_PALETTE["传统"])
    label = QLabel(source)
    label.setAlignment(Qt.AlignmentFlag.AlignCenter)
    label.setFixedHeight(22)
    label.setStyleSheet(
        f"background: {bg}; color: {fg}; border: none; border-radius: 11px; "
        "padding: 0 10px; font-size: 11px; font-weight: 600;"
    )
    return label


def _apply_shadow(widget: QWidget, blur: int = 28, y: int = 8, alpha: int = 36) -> None:
    effect = QGraphicsDropShadowEffect(widget)
    effect.setBlurRadius(blur)
    effect.setOffset(0, y)
    effect.setColor(QColor(15, 23, 42, alpha))
    widget.setGraphicsEffect(effect)


def _item_action_text(item: core.MenuItem) -> str:
    if item.kind == "verb":
        return "移除传统注册表项"
    if item.kind == "shellex":
        return "屏蔽 Shell 扩展"
    if item.kind == "packaged":
        return "屏蔽新式菜单扩展（写入 Blocked 列表）"
    return "移除"


def _changed_action_text(change: dict[str, Any]) -> str:
    action = change.get("action")
    if action == "delete_reg_key":
        return "已移除传统注册表项"
    if action == "block_clsid":
        if change.get("kind") == "packaged":
            return "已写入新式菜单屏蔽（Blocked）"
        return "已屏蔽 Shell 扩展"
    if action == "package_disable":
        return "已移除应用包菜单注册（包级禁用）"
    return "已更改"


# ---------------------------------------------------------------------------
# 无边框窗口拖拽条与页头
# ---------------------------------------------------------------------------

class DragBar(QWidget):
    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._drag_offset = None

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            handle = self.window().windowHandle()
            if handle is not None:
                try:
                    if handle.startSystemMove():
                        event.accept()
                        return
                except Exception:
                    pass
            self._drag_offset = (
                event.globalPosition().toPoint() - self.window().frameGeometry().topLeft()
            )
            event.accept()
            return
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event) -> None:
        if self._drag_offset is not None and event.buttons() & Qt.MouseButton.LeftButton:
            self.window().move(event.globalPosition().toPoint() - self._drag_offset)
            event.accept()
            return
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event) -> None:
        self._drag_offset = None
        super().mouseReleaseEvent(event)


class PageHeader(QWidget):
    search_changed = Signal(str)
    refresh_requested = Signal()

    def __init__(
        self,
        title: str,
        subtitle: str,
        show_search: bool = False,
        show_refresh: bool = True,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(5)

        top_row = QHBoxLayout()
        top_row.setContentsMargins(0, 0, 0, 0)
        top_row.setSpacing(10)
        top_row.setAlignment(Qt.AlignmentFlag.AlignBottom)
        self.title_label = make_label(title, 25, C_TEXT, True)
        top_row.addWidget(self.title_label)
        self.credit_label = make_label(CREDIT_TEXT, 16, C_TEXT, True)
        top_row.addWidget(self.credit_label)
        top_row.addStretch(1)
        layout.addLayout(top_row)

        bottom_row = QHBoxLayout()
        bottom_row.setContentsMargins(0, 0, 0, 0)
        bottom_row.setSpacing(10)
        self.subtitle_label = make_label(subtitle, 13, C_SUB)
        bottom_row.addWidget(self.subtitle_label)
        self.link_btn = make_link_button(PROJECT_LINK_TEXT, PROJECT_URL)
        bottom_row.addWidget(self.link_btn)
        bottom_row.addStretch(1)
        self.search_edit: QLineEdit | None = None
        if show_search:
            self.search_edit = QLineEdit()
            self.search_edit.setPlaceholderText("搜索菜单项...")
            self.search_edit.setFixedWidth(190)
            self.search_edit.setFixedHeight(36)
            self.search_edit.textChanged.connect(self.search_changed.emit)
            bottom_row.addWidget(self.search_edit)
        if show_refresh:
            self.refresh_btn = make_button("刷新", "ghost", 36)
            self.refresh_btn.clicked.connect(self.refresh_requested.emit)
            bottom_row.addWidget(self.refresh_btn)
        layout.addLayout(bottom_row)


# ---------------------------------------------------------------------------
# 列表行：自绘卡片 + 动画属性
# ---------------------------------------------------------------------------

class RowWidget(QWidget):
    delete_requested = Signal(str)
    package_requested = Signal(str)

    def __init__(self, item: core.MenuItem, parent: QWidget | None = None):
        super().__init__(parent)
        self.item = item
        self._slide = 0.0
        self._fade = 1.0
        self._hover = False
        self._hover_target = ""
        self._removing = False
        self._match = True
        self._delete_rect = QRectF()
        self._package_rect = QRectF()
        self.setMinimumHeight(0)
        self.setMaximumHeight(ROW_HEIGHT)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Fixed)
        self.setMouseTracking(True)
        self.setToolTip(self._build_tooltip())
        self._icon_pixmap = load_icon(item.icon_path, 34) if item.icon_path else None

    def sizeHint(self) -> QSize:
        return QSize(560, ROW_HEIGHT)

    def minimumSizeHint(self) -> QSize:
        return QSize(0, 0)

    def _build_tooltip(self) -> str:
        lines = [
            self.item.title,
            f"来源：{self.item.source} · {self.item.kind}",
            self.item.subtitle,
        ]
        if self.item.clsid:
            lines.append(f"CLSID：{self.item.clsid}")
        if self.item.packages:
            lines.append("应用包：" + "、".join(p.split("_")[0] for p in self.item.packages))
        if self.item.kind == "packaged" and not self.item.protected:
            lines.append("右侧「包级禁用」可移除该应用包的新式菜单注册")
        return "\n".join(line for line in lines if line)

    def get_slide(self) -> float:
        return self._slide

    def set_slide(self, value: float) -> None:
        self._slide = float(value)
        self.update()

    def get_fade(self) -> float:
        return self._fade

    def set_fade(self, value: float) -> None:
        self._fade = float(value)
        self.update()

    slide = Property(float, get_slide, set_slide)
    fade = Property(float, get_fade, set_fade)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHints(
            QPainter.RenderHint.Antialiasing
            | QPainter.RenderHint.TextAntialiasing
            | QPainter.RenderHint.SmoothPixmapTransform
        )
        painter.setOpacity(max(0.0, min(1.0, self._fade)))
        painter.translate(self._slide, 0.0)
        w = float(self.width())
        h = float(self.height())
        if h <= 1.5 or self._fade <= 0.001:
            return
        card = QRectF(2.0, 5.0, max(0.0, w - 4.0), max(0.0, h - 10.0))
        path = QPainterPath()
        path.addRoundedRect(card, 14.0, 14.0)
        if self._hover and not self.item.protected:
            bg = QColor("#F8FAFF")
            border = QColor("#D6E4FF")
        elif self._hover:
            bg = QColor("#FBFCFE")
            border = QColor("#D9E2EF")
        else:
            bg = QColor("#FFFFFF")
            border = QColor(C_BORDER)
        painter.fillPath(path, bg)
        painter.setPen(QPen(border, 1.0))
        painter.drawPath(path)

        # 左侧图标块：优先显示真实系统图标，失败时退回首字色块
        tile_bg, tile_fg = SOURCE_PALETTE.get(self.item.source, SOURCE_PALETTE["传统"])
        tile = QRectF(18.0, (h - 44.0) / 2.0, 44.0, 44.0)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(tile_bg))
        painter.drawRoundedRect(tile, 12.0, 12.0)
        if self._icon_pixmap is not None and not self._icon_pixmap.isNull():
            icon_size = 32.0
            icon_rect = QRectF(
                tile.center().x() - icon_size / 2.0,
                tile.center().y() - icon_size / 2.0,
                icon_size,
                icon_size,
            )
            painter.drawPixmap(
                icon_rect, self._icon_pixmap, QRectF(self._icon_pixmap.rect())
            )
        else:
            glyph = self.item.title.strip()[:1] or "?"
            font = QFont(self.font())
            font.setPixelSize(18)
            font.setBold(True)
            painter.setFont(font)
            painter.setPen(QColor(tile_fg))
            painter.drawText(tile, Qt.AlignmentFlag.AlignCenter, glyph)

        # 右侧控件（从右往左排）
        right = w - 16.0
        self._delete_rect = QRectF()
        self._package_rect = QRectF()
        if self.item.protected:
            lock_rect = QRectF(right - 28.0, (h - 28.0) / 2.0, 28.0, 28.0)
            self._draw_lock(painter, lock_rect)
            right = lock_rect.left() - 10.0
        else:
            del_rect = QRectF(right - 30.0, (h - 30.0) / 2.0, 30.0, 30.0)
            self._delete_rect = del_rect
            self._draw_delete(painter, del_rect, self._hover_target == "delete")
            right = del_rect.left() - 8.0
            if self.item.kind == "packaged":
                pkg_rect = QRectF(right - 66.0, (h - 26.0) / 2.0, 66.0, 26.0)
                self._package_rect = pkg_rect
                self._draw_package_button(painter, pkg_rect, self._hover_target == "package")
                right = pkg_rect.left() - 10.0

        tag_font = QFont(self.font())
        tag_font.setPixelSize(11)
        tag_font.setBold(True)
        tag_w = QFontMetrics(tag_font).horizontalAdvance(self.item.source) + 20.0
        tag_rect = QRectF(right - tag_w, (h - 22.0) / 2.0, tag_w, 22.0)
        self._draw_tag(painter, tag_rect, self.item.source, tag_font)
        right = tag_rect.left() - 12.0

        text_x = 76.0
        max_text_w = max(40.0, right - text_x)
        title_font = QFont(self.font())
        title_font.setPixelSize(14)
        title_font.setBold(True)
        painter.setFont(title_font)
        painter.setPen(QColor(C_TEXT if not self.item.protected else "#475569"))
        title_text = QFontMetrics(title_font).elidedText(
            self.item.title, Qt.TextElideMode.ElideRight, int(max_text_w)
        )
        painter.drawText(
            QRectF(text_x, 16.0, max_text_w, 22.0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            title_text,
        )
        sub_font = QFont(self.font())
        sub_font.setPixelSize(11)
        painter.setFont(sub_font)
        painter.setPen(QColor(C_SUB))
        sub_text = QFontMetrics(sub_font).elidedText(
            self.item.subtitle, Qt.TextElideMode.ElideRight, int(max_text_w)
        )
        painter.drawText(
            QRectF(text_x, 40.0, max_text_w, 18.0),
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter,
            sub_text,
        )

    @staticmethod
    def _draw_delete(painter: QPainter, rect: QRectF, hover: bool) -> None:
        if hover:
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor("#FEE2E2"))
            painter.drawEllipse(rect)
        pen_color = QColor("#EF4444" if hover else "#94A3B8")
        painter.setPen(QPen(pen_color, 1.8, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        center = rect.center()
        r = 5.0
        painter.drawLine(QPointF(center.x() - r, center.y() - r), QPointF(center.x() + r, center.y() + r))
        painter.drawLine(QPointF(center.x() + r, center.y() - r), QPointF(center.x() - r, center.y() + r))

    @staticmethod
    def _draw_package_button(painter: QPainter, rect: QRectF, hover: bool) -> None:
        painter.setPen(QPen(QColor("#FBBF77" if hover else "#FED7AA"), 1.0))
        painter.setBrush(QColor("#FFEDD5" if hover else "#FFF7ED"))
        painter.drawRoundedRect(rect, 9.0, 9.0)
        font = QFont(painter.font())
        font.setPixelSize(10)
        font.setBold(True)
        painter.setFont(font)
        painter.setPen(QColor("#C2410C"))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, "包级禁用")

    @staticmethod
    def _draw_tag(painter: QPainter, rect: QRectF, source: str, font: QFont) -> None:
        bg, fg = SOURCE_PALETTE.get(source, SOURCE_PALETTE["传统"])
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(bg))
        painter.drawRoundedRect(rect, 11.0, 11.0)
        painter.setFont(font)
        painter.setPen(QColor(fg))
        painter.drawText(rect, Qt.AlignmentFlag.AlignCenter, source)

    @staticmethod
    def _draw_lock(painter: QPainter, rect: QRectF) -> None:
        cx = rect.center().x()
        cy = rect.center().y()
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.setPen(QPen(QColor("#94A3B8"), 1.5))
        painter.drawArc(QRectF(cx - 5.0, cy - 10.0, 10.0, 12.0), 0, 180 * 16)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor("#CBD5E1"))
        painter.drawRoundedRect(QRectF(cx - 6.0, cy - 1.0, 12.0, 9.0), 2.0, 2.0)

    def _hit_test(self, pos: QPointF) -> str:
        if self._removing or self.item.protected:
            return ""
        if self._delete_rect.contains(pos):
            return "delete"
        if self.item.kind == "packaged" and self._package_rect.contains(pos):
            return "package"
        return ""

    def mouseMoveEvent(self, event) -> None:
        hit = self._hit_test(event.position())
        if hit != self._hover_target:
            self._hover_target = hit
            self.setCursor(
                Qt.CursorShape.PointingHandCursor if hit else Qt.CursorShape.ArrowCursor
            )
        if not self._hover:
            self._hover = True
        self.update()
        super().mouseMoveEvent(event)

    def leaveEvent(self, event) -> None:
        self._hover = False
        self._hover_target = ""
        self.setCursor(Qt.CursorShape.ArrowCursor)
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            hit = self._hit_test(event.position())
            if hit == "delete":
                self.delete_requested.emit(self.item.id)
                event.accept()
                return
            if hit == "package":
                self.package_requested.emit(self.item.id)
                event.accept()
                return
        super().mousePressEvent(event)


# ---------------------------------------------------------------------------
# 统计卡片 / 暂存条
# ---------------------------------------------------------------------------

class StatCard(QFrame):
    def __init__(
        self,
        label: str,
        glyph: str,
        accent_bg: str,
        accent_fg: str,
        parent: QWidget | None = None,
    ):
        super().__init__(parent)
        self.setObjectName("statCard")
        self.setFixedHeight(88)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 16, 12)
        layout.setSpacing(12)
        icon = QLabel(glyph)
        icon.setFixedSize(42, 42)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet(
            f"background: {accent_bg}; color: {accent_fg}; border: none; border-radius: 12px; "
            "font-size: 17px; font-weight: 700;"
        )
        layout.addWidget(icon)
        text_col = QVBoxLayout()
        text_col.setSpacing(1)
        text_col.addWidget(make_label(label, 11, C_SUB))
        self.value_label = make_label("0", 21, C_TEXT, True)
        text_col.addWidget(self.value_label)
        layout.addLayout(text_col, 1)

    def set_value(self, text: str) -> None:
        self.value_label.setText(str(text))


class PendingBar(QFrame):
    discard_requested = Signal()
    apply_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("pendingBar")
        self.setFixedHeight(64)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(18, 10, 14, 10)
        layout.setSpacing(12)
        dot = QLabel("")
        dot.setFixedSize(10, 10)
        dot.setStyleSheet("background: #2563EB; border: none; border-radius: 5px;")
        layout.addWidget(dot)
        text_col = QVBoxLayout()
        text_col.setSpacing(0)
        self.title_label = make_label("已暂存 0 项更改", 13, C_TEXT, True)
        self.detail_label = make_label("应用前自动备份，可在备份管理恢复", 11, C_SUB)
        text_col.addWidget(self.title_label)
        text_col.addWidget(self.detail_label)
        layout.addLayout(text_col, 1)
        self.discard_btn = make_button("放弃", "ghost", 36)
        self.discard_btn.clicked.connect(self.discard_requested.emit)
        layout.addWidget(self.discard_btn)
        self.apply_btn = make_button("应用更改", "primary", 36)
        self.apply_btn.clicked.connect(self.apply_requested.emit)
        layout.addWidget(self.apply_btn)
        _apply_shadow(self, blur=24, y=6, alpha=30)

    def set_count(self, count: int) -> None:
        self.title_label.setText(f"已暂存 {count} 项更改")


# ---------------------------------------------------------------------------
# 对话框
# ---------------------------------------------------------------------------

class InfoDialog(QDialog):
    def __init__(
        self,
        parent: QWidget | None,
        title: str,
        message: str,
        detail: str = "",
        ok_text: str = "知道了",
    ):
        super().__init__(parent)
        _setup_dialog(self)
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(460)
        self.setStyleSheet(DIALOG_QSS)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)
        layout.addWidget(make_label(title, 18, C_TEXT, True))
        msg = QLabel(message)
        msg.setWordWrap(True)
        msg.setStyleSheet(f"color: {C_SUB}; font-size: 13px; background: transparent; border: none;")
        layout.addWidget(msg)
        if detail:
            box = QFrame()
            box.setObjectName("noteCard")
            bl = QVBoxLayout(box)
            bl.setContentsMargins(14, 10, 14, 10)
            dl = QLabel(detail)
            dl.setWordWrap(True)
            dl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            dl.setStyleSheet(
                f"color: {C_SUB}; font-size: 12px; background: transparent; border: none;"
            )
            bl.addWidget(dl)
            layout.addWidget(box)
        row = QHBoxLayout()
        row.addStretch()
        btn = make_button(ok_text, "primary", 38)
        btn.clicked.connect(self.accept)
        row.addWidget(btn)
        layout.addLayout(row)


class ConfirmDialog(QDialog):
    def __init__(
        self,
        parent: QWidget | None,
        title: str,
        message: str,
        confirm_text: str = "确认",
        confirm_variant: str = "primary",
        detail: str = "",
    ):
        super().__init__(parent)
        _setup_dialog(self)
        self.confirmed = False
        self.setWindowTitle(title)
        self.setModal(True)
        self.setMinimumWidth(490)
        self.setStyleSheet(DIALOG_QSS)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)
        layout.addWidget(make_label(title, 18, C_TEXT, True))
        msg = QLabel(message)
        msg.setWordWrap(True)
        msg.setStyleSheet(f"color: {C_SUB}; font-size: 13px; background: transparent; border: none;")
        layout.addWidget(msg)
        if detail:
            box = QFrame()
            box.setObjectName("noteCard")
            bl = QVBoxLayout(box)
            bl.setContentsMargins(14, 10, 14, 10)
            dl = QLabel(detail)
            dl.setWordWrap(True)
            dl.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            dl.setStyleSheet(
                f"color: {C_SUB}; font-size: 12px; background: transparent; border: none;"
            )
            bl.addWidget(dl)
            layout.addWidget(box)
        bottom = QHBoxLayout()
        bottom.addStretch()
        cancel = make_button("取消", "ghost", 38)
        cancel.clicked.connect(self.reject)
        bottom.addWidget(cancel)
        confirm = make_button(confirm_text, confirm_variant, 38)
        confirm.clicked.connect(self._on_confirm)
        bottom.addWidget(confirm)
        layout.addLayout(bottom)

    def _on_confirm(self) -> None:
        self.confirmed = True
        self.accept()


class ApplyConfirmDialog(QDialog):
    def __init__(self, parent: QWidget | None, items: list[core.MenuItem]):
        super().__init__(parent)
        _setup_dialog(self)
        self.setWindowTitle("确认应用更改")
        self.setModal(True)
        self.setMinimumWidth(600)
        self.setStyleSheet(DIALOG_QSS)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)
        layout.addWidget(make_label("确认应用更改", 19, C_TEXT, True))
        sub = QLabel(f"即将关闭以下 {len(items)} 项右键菜单，并在修改前自动备份原始状态。")
        sub.setStyleSheet(f"color: {C_SUB}; font-size: 13px; background: transparent; border: none;")
        layout.addWidget(sub)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setStyleSheet(SCROLL_QSS)
        scroll.viewport().setStyleSheet("background: transparent;")
        scroll.setMaximumHeight(330)
        content = QWidget()
        content.setStyleSheet("background: transparent;")
        cl = QVBoxLayout(content)
        cl.setContentsMargins(0, 0, 6, 0)
        cl.setSpacing(8)
        for mode in ("blank", "file"):
            subset = [it for it in items if it.mode == mode]
            if not subset:
                continue
            cl.addWidget(
                make_label(f"{core.MODE_META[mode]['title']}（{len(subset)}）", 12, C_SUB, True)
            )
            for item in subset:
                row = QFrame()
                row.setObjectName("dialogCard")
                rl = QHBoxLayout(row)
                rl.setContentsMargins(12, 8, 12, 8)
                rl.setSpacing(10)
                rl.addWidget(make_tag(item.source))
                col = QVBoxLayout()
                col.setSpacing(1)
                col.addWidget(make_label(item.title, 13, C_TEXT, True))
                col.addWidget(make_label(_item_action_text(item), 11, C_SUB))
                rl.addLayout(col, 1)
                cl.addWidget(row)
        cl.addStretch()
        scroll.setWidget(content)
        layout.addWidget(scroll)

        note = QFrame()
        note.setObjectName("noteCard")
        nl = QVBoxLayout(note)
        nl.setContentsMargins(14, 10, 14, 10)
        note_lbl = QLabel("备份将保存到程序目录 backups/ 下，可在「备份管理」中随时恢复或删除。")
        note_lbl.setWordWrap(True)
        note_lbl.setStyleSheet(
            f"color: {C_SUB}; font-size: 12px; background: transparent; border: none;"
        )
        nl.addWidget(note_lbl)
        layout.addWidget(note)

        bottom = QHBoxLayout()
        bottom.addStretch()
        cancel = make_button("取消", "ghost", 38)
        cancel.clicked.connect(self.reject)
        bottom.addWidget(cancel)
        confirm = make_button(f"确认关闭 {len(items)} 项", "primary", 38)
        confirm.clicked.connect(self.accept)
        bottom.addWidget(confirm)
        layout.addLayout(bottom)


class ResultDialog(QDialog):
    def __init__(self, parent: QWidget | None, result: core.ApplyResult, admin: bool):
        super().__init__(parent)
        _setup_dialog(self)
        self.result = result
        self.admin = admin
        self.package_request: dict[str, Any] | None = None
        self.restart_request = False
        self.elevate_request = False
        self.setWindowTitle("应用结果")
        self.setModal(True)
        self.setMinimumWidth(620)
        self.setStyleSheet(DIALOG_QSS)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(24, 22, 24, 20)
        layout.setSpacing(12)

        changed = result.changed
        failed = result.failed
        warnings = result.warnings
        partial_changed = any(c.get("partial") for c in changed)
        if changed and not failed and not partial_changed:
            heading = "已应用更改"
        elif changed:
            heading = "部分完成"
        else:
            heading = "未能应用更改"
        layout.addWidget(make_label(heading, 19, C_TEXT, True))

        parts: list[str] = []
        if changed:
            if any(c.get("action") == "package_disable" for c in changed):
                parts.append(f"已禁用 {len(changed)} 个应用包")
            elif partial_changed:
                parts.append(f"已处理 {len(changed)} 项（部分完成）")
            else:
                parts.append(f"已关闭 {len(changed)} 项")
        if result.backup_id:
            parts.append(f"备份 {result.backup_id}（{result.size_text}）")
        if not parts:
            parts.append("没有项目被更改")
        summary = QLabel(" · ".join(parts))
        summary.setWordWrap(True)
        summary.setStyleSheet(
            f"color: {C_SUB}; font-size: 12.5px; background: transparent; border: none;"
        )
        layout.addWidget(summary)

        if changed:
            scroll = QScrollArea()
            scroll.setWidgetResizable(True)
            scroll.setFrameShape(QFrame.Shape.NoFrame)
            scroll.setStyleSheet(SCROLL_QSS)
            scroll.viewport().setStyleSheet("background: transparent;")
            content = QWidget()
            content.setStyleSheet("background: transparent;")
            cl = QVBoxLayout(content)
            cl.setContentsMargins(0, 0, 6, 0)
            cl.setSpacing(8)
            for change in changed:
                row = QFrame()
                row.setObjectName("dialogCard")
                rl = QHBoxLayout(row)
                rl.setContentsMargins(12, 8, 12, 8)
                rl.setSpacing(10)
                rl.addWidget(make_tag(str(change.get("source", "传统"))))
                col = QVBoxLayout()
                col.setSpacing(1)
                col.addWidget(make_label(str(change.get("title", "")), 13, C_TEXT, True))
                desc = _changed_action_text(change)
                if change.get("partial"):
                    desc += " · 部分位置未完成"
                col.addWidget(make_label(desc, 11, C_SUB))
                rl.addLayout(col, 1)
                mode = str(change.get("mode", ""))
                mode_text = core.MODE_META.get(mode, {}).get("title", "应用包") if mode else "应用包"
                rl.addWidget(make_label(mode_text, 11, C_MUTED))
                cl.addWidget(row)
            cl.addStretch()
            scroll.setWidget(content)
            scroll.setMaximumHeight(min(300, 64 * len(changed) + 12))
            layout.addWidget(scroll)

        # 新式菜单提示 + 包级禁用小按钮
        pkg_groups: dict[str, dict[str, Any]] = {}
        for change in changed:
            if (
                change.get("action") == "block_clsid"
                and change.get("kind") == "packaged"
                and change.get("packages")
            ):
                key = str(change.get("title")) + "|" + ",".join(change.get("packages", []))
                pkg_groups[key] = {
                    "title": change.get("title", ""),
                    "packages": list(change.get("packages", [])),
                }
        if pkg_groups:
            notice = QFrame()
            notice.setObjectName("warnCard")
            nl = QVBoxLayout(notice)
            nl.setContentsMargins(14, 12, 14, 12)
            nl.setSpacing(8)
            note_text = QLabel(
                "新式菜单项提示：Windows 11 新式菜单由应用包注入，极少数包可能不响应屏蔽。"
                "请自行在桌面或文件上右击检查；若该项仍出现，可点击下面的小按钮做包级禁用"
                "（同样会先备份，可在备份管理恢复）。"
            )
            note_text.setWordWrap(True)
            note_text.setStyleSheet(
                "color: #9A3412; font-size: 12px; background: transparent; border: none;"
            )
            nl.addWidget(note_text)
            btn_row = QHBoxLayout()
            btn_row.setSpacing(8)
            for group in pkg_groups.values():
                btn = make_button(f"包级禁用：{group['title']}", "amber", 30)
                btn.clicked.connect(
                    lambda checked=False, g=group: self._request_package(g)
                )
                btn_row.addWidget(btn)
            btn_row.addStretch()
            nl.addLayout(btn_row)
            layout.addWidget(notice)

        if failed or warnings:
            box = QFrame()
            box.setObjectName("errorCard" if failed else "warnCard")
            bl = QVBoxLayout(box)
            bl.setContentsMargins(14, 10, 14, 10)
            bl.setSpacing(4)
            lines: list[str] = []
            for fail in failed:
                lines.append(f"· {fail.get('title', '')}：{fail.get('error', '')}")
            for warning in warnings:
                lines.append(f"· {warning}")
            lbl = QLabel("\n".join(lines))
            lbl.setWordWrap(True)
            lbl.setStyleSheet(
                f"color: {'#B91C1C' if failed else '#9A3412'}; font-size: 12px; "
                "background: transparent; border: none;"
            )
            bl.addWidget(lbl)
            layout.addWidget(box)

        if (failed or partial_changed) and not admin:
            hint_row = QHBoxLayout()
            hint_row.addWidget(make_label("部分失败或未完成项需要管理员权限。", 12, C_SUB))
            hint_row.addStretch()
            elev_btn = make_button("以管理员身份重启", "soft", 32)
            elev_btn.clicked.connect(self._request_elevate)
            hint_row.addWidget(elev_btn)
            layout.addLayout(hint_row)

        bottom = QHBoxLayout()
        bottom.setSpacing(10)
        restart_btn = make_button("重启资源管理器", "ghost", 38)
        restart_btn.clicked.connect(self._request_restart)
        bottom.addWidget(restart_btn)
        bottom.addStretch()
        close_btn = make_button("完成", "primary", 38)
        close_btn.clicked.connect(self.accept)
        bottom.addWidget(close_btn)
        layout.addLayout(bottom)

    def _request_package(self, group: dict[str, Any]) -> None:
        self.package_request = group
        self.accept()

    def _request_restart(self) -> None:
        self.restart_request = True
        self.accept()

    def _request_elevate(self) -> None:
        self.elevate_request = True
        self.accept()


# ---------------------------------------------------------------------------
# 备份管理页
# ---------------------------------------------------------------------------

class BackupCard(QFrame):
    restore_requested = Signal(str)
    delete_requested = Signal(str)

    def __init__(self, info: core.BackupInfo, parent: QWidget | None = None):
        super().__init__(parent)
        self.info = info
        self.setObjectName("backupCard")
        self.setMinimumHeight(86)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 12, 14, 12)
        layout.setSpacing(12)
        icon = QLabel("备")
        icon.setFixedSize(42, 42)
        icon.setAlignment(Qt.AlignmentFlag.AlignCenter)
        icon.setStyleSheet(
            "background: #EAF1FF; color: #2563EB; border: none; border-radius: 12px; "
            "font-size: 16px; font-weight: 700;"
        )
        layout.addWidget(icon)
        col = QVBoxLayout()
        col.setSpacing(2)
        top = QHBoxLayout()
        top.setSpacing(8)
        top.addWidget(make_label(info.created_at or info.id, 13, C_TEXT, True))
        if info.restored_at:
            restored = QLabel("已恢复")
            restored.setAlignment(Qt.AlignmentFlag.AlignCenter)
            restored.setFixedHeight(20)
            restored.setStyleSheet(
                "background: #E8F7F0; color: #059669; border: none; border-radius: 10px; "
                "padding: 0 8px; font-size: 10px; font-weight: 600;"
            )
            top.addWidget(restored)
        top.addStretch()
        col.addLayout(top)
        col.addWidget(make_label(f"{info.item_count} 项更改 · {info.size_text}", 11, C_SUB))
        summary_full = "、".join(info.summary)
        summary_short = summary_full if len(summary_full) <= 64 else summary_full[:63] + "…"
        summary_lbl = make_label(summary_short or "无摘要", 11, C_MUTED)
        summary_lbl.setToolTip(summary_full)
        col.addWidget(summary_lbl)
        layout.addLayout(col, 1)
        restore_btn = make_button("恢复", "soft", 32)
        restore_btn.clicked.connect(
            lambda checked=False, bid=info.id: self.restore_requested.emit(bid)
        )
        delete_btn = make_button("删除", "danger", 32)
        delete_btn.clicked.connect(
            lambda checked=False, bid=info.id: self.delete_requested.emit(bid)
        )
        layout.addWidget(restore_btn)
        layout.addWidget(delete_btn)


class BackupPage(QWidget):
    restore_requested = Signal(str)
    delete_requested = Signal(str)
    refresh_requested = Signal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self._cards: list[BackupCard] = []
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(16)

        self.header = PageHeader(
            "备份管理",
            "每次应用更改都会自动备份，可在此恢复或删除，占用大小自动统计",
            show_search=False,
            show_refresh=True,
        )
        self.header.refresh_requested.connect(self.refresh_requested.emit)
        layout.addWidget(self.header)

        stats_row = QHBoxLayout()
        stats_row.setSpacing(14)
        self.card_count = StatCard("备份数量", "份", "#EAF1FF", "#2563EB")
        self.card_size = StatCard("占用空间", "容", "#F1EBFF", "#7C3AED")
        self.card_recent = StatCard("最近备份", "时", "#E8F7F0", "#059669")
        for card in (self.card_count, self.card_size, self.card_recent):
            stats_row.addWidget(card, 1)
        layout.addLayout(stats_row)

        self.list_card = QFrame()
        self.list_card.setObjectName("card")
        card_layout = QVBoxLayout(self.list_card)
        card_layout.setContentsMargins(16, 14, 16, 14)
        card_layout.setSpacing(10)
        head = QHBoxLayout()
        head.addWidget(make_label("备份记录", 13, C_TEXT, True))
        self.count_label = make_label("共 0 份", 11, C_SUB)
        head.addWidget(self.count_label)
        head.addStretch()
        card_layout.addLayout(head)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setStyleSheet(SCROLL_QSS)
        self.scroll.viewport().setStyleSheet("background: transparent;")
        self.container = QWidget()
        self.container.setStyleSheet("background: transparent;")
        self.list_layout = QVBoxLayout(self.container)
        self.list_layout.setContentsMargins(0, 0, 4, 0)
        self.list_layout.setSpacing(8)

        self.empty_widget = QWidget()
        el = QVBoxLayout(self.empty_widget)
        el.setContentsMargins(0, 50, 0, 50)
        el.setSpacing(8)
        glyph = QLabel("备")
        glyph.setFixedSize(62, 62)
        glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        glyph.setStyleSheet(
            "background: #EEF4FF; color: #2563EB; border: none; border-radius: 20px; "
            "font-size: 20px; font-weight: 700;"
        )
        el.addWidget(glyph, 0, Qt.AlignmentFlag.AlignHCenter)
        empty_title = make_label("还没有备份", 14, C_TEXT, True)
        empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        el.addWidget(empty_title)
        empty_sub = make_label("在菜单页暂存并应用更改后，会自动在这里生成备份", 12, C_SUB)
        empty_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        el.addWidget(empty_sub)
        self.list_layout.addWidget(self.empty_widget)
        self.list_layout.addStretch(1)
        self.scroll.setWidget(self.container)
        card_layout.addWidget(self.scroll, 1)
        layout.addWidget(self.list_card, 1)

    def set_backups(self, infos: list[core.BackupInfo]) -> None:
        for card in self._cards:
            try:
                self.list_layout.removeWidget(card)
                card.setParent(None)
                card.deleteLater()
            except RuntimeError:
                pass
        self._cards = []
        total = sum(b.size_bytes for b in infos)
        self.card_count.set_value(str(len(infos)))
        self.card_size.set_value(core.format_size(total))
        recent = infos[0].created_at[5:16] if infos and infos[0].created_at else "暂无"
        self.card_recent.set_value(recent)
        self.count_label.setText(f"共 {len(infos)} 份")
        for info in infos:
            card = BackupCard(info)
            card.restore_requested.connect(self.restore_requested.emit)
            card.delete_requested.connect(self.delete_requested.emit)
            self.list_layout.insertWidget(self.list_layout.count() - 1, card)
            self._cards.append(card)
        self.empty_widget.setVisible(not infos)


# ---------------------------------------------------------------------------
# 主窗口
# ---------------------------------------------------------------------------

class MainWindow(QMainWindow):
    def __init__(self, admin: bool = False, report: Any = None):
        super().__init__()
        self.admin = admin
        self.report = report
        self.all_items: dict[str, list[core.MenuItem]] = {"blank": [], "file": []}
        self.scan_error = ""
        try:
            self.all_items = core.scan_all()
        except Exception as exc:
            self.scan_error = str(exc)
        self.backups: list[core.BackupInfo] = []
        self.total_backup_bytes = 0
        self.current_mode = "blank"
        self.current_page = ""
        self.pending: dict[str, core.MenuItem] = {}
        self.pending_order: list[str] = []
        self.row_widgets: dict[str, RowWidget] = {}
        self._anim_refs: list[Any] = []

        self._size_grip: QSizeGrip | None = None
        self.setWindowTitle("右键管家")
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint | Qt.WindowType.Window)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, True)
        screen = QApplication.primaryScreen()
        if screen is not None:
            avail = screen.availableGeometry()
            width = min(1160, max(960, avail.width() - 80))
            height = min(740, max(640, avail.height() - 60))
            self.resize(width, height)
            self.setMinimumSize(960, 620)
            self.move(
                avail.center().x() - width // 2,
                avail.center().y() - height // 2,
            )
        else:
            self.resize(1120, 720)
            self.setMinimumSize(960, 620)
        self._build_ui()
        self._refresh_backups()
        self._rebuild_rows()
        self._switch_page("blank")

    # ---------------- 构建 UI ----------------

    def _build_ui(self) -> None:
        root = QWidget()
        root.setObjectName("root")
        self.setCentralWidget(root)
        root_layout = QVBoxLayout(root)
        root_layout.setContentsMargins(0, 0, 0, 0)
        root_layout.setSpacing(0)
        self.surface = QFrame()
        self.surface.setObjectName("surface")
        root_layout.addWidget(self.surface)

        outer = QHBoxLayout(self.surface)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)
        outer.addWidget(self._build_sidebar())

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)

        drag_bar = DragBar(right)
        drag_bar.setFixedHeight(36)
        dl = QHBoxLayout(drag_bar)
        dl.setContentsMargins(28, 10, 14, 0)
        dl.setSpacing(4)
        dl.addWidget(make_label("右键管家", 11, C_MUTED))
        dl.addStretch(1)
        min_btn = QPushButton("—")
        min_btn.setProperty("variant", "win")
        min_btn.setFixedSize(30, 26)
        min_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        min_btn.setToolTip("最小化")
        min_btn.clicked.connect(self.showMinimized)
        close_btn = QPushButton("×")
        close_btn.setProperty("variant", "winclose")
        close_btn.setFixedSize(30, 26)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setToolTip("关闭")
        close_btn.clicked.connect(self.close)
        dl.addWidget(min_btn)
        dl.addWidget(close_btn)
        right_layout.addWidget(drag_bar)

        content = QWidget()
        content_layout = QVBoxLayout(content)
        content_layout.setContentsMargins(28, 4, 28, 20)
        content_layout.setSpacing(0)
        self.stack = QStackedWidget()
        self.menu_page = self._build_menu_page()
        self.backup_page = BackupPage()
        self.backup_page.restore_requested.connect(self._on_restore_backup)
        self.backup_page.delete_requested.connect(self._on_delete_backup)
        self.backup_page.refresh_requested.connect(self._refresh_backups)
        self.stack.addWidget(self.menu_page)
        self.stack.addWidget(self.backup_page)
        content_layout.addWidget(self.stack)
        right_layout.addWidget(content, 1)
        outer.addWidget(right, 1)

        self._size_grip = QSizeGrip(self.surface)
        self._size_grip.setFixedSize(16, 16)
        self._size_grip.raise_()

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        grip = self._size_grip
        if grip is not None and hasattr(self, "surface"):
            grip.move(self.surface.width() - 22, self.surface.height() - 22)
            grip.raise_()

    def _build_sidebar(self) -> QFrame:
        side = QFrame()
        side.setObjectName("sidebar")
        side.setFixedWidth(238)
        sl = QVBoxLayout(side)
        sl.setContentsMargins(18, 20, 18, 16)
        sl.setSpacing(6)

        sl.addWidget(make_label("右键管家", 18, C_TEXT, True))
        sl.addWidget(make_label("MenuFlow · 右键菜单管理", 10, C_MUTED))
        sl.addSpacing(20)

        sl.addWidget(make_label("菜单管理", 10, C_MUTED, True))
        sl.addSpacing(2)
        self.nav_buttons: dict[str, QPushButton] = {}
        for key, label in (("blank", "空白处右键"), ("file", "文件右键")):
            btn = QPushButton(label)
            btn.setProperty("variant", "nav")
            btn.setCheckable(True)
            btn.setCursor(Qt.CursorShape.PointingHandCursor)
            btn.setMinimumHeight(40)
            btn.clicked.connect(lambda checked=False, k=key: self._switch_page(k))
            self.nav_buttons[key] = btn
            sl.addWidget(btn)
        sl.addSpacing(12)
        sl.addWidget(make_label("工具", 10, C_MUTED, True))
        sl.addSpacing(2)
        backup_btn = QPushButton("备份管理")
        backup_btn.setProperty("variant", "nav")
        backup_btn.setCheckable(True)
        backup_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        backup_btn.setMinimumHeight(40)
        backup_btn.clicked.connect(lambda checked=False: self._switch_page("backup"))
        self.nav_buttons["backup"] = backup_btn
        sl.addWidget(backup_btn)
        sl.addStretch(1)

        card = QFrame()
        card.setObjectName("adminCard")
        cl = QVBoxLayout(card)
        cl.setContentsMargins(12, 12, 12, 12)
        cl.setSpacing(7)
        status_row = QHBoxLayout()
        status_row.setSpacing(7)
        dot = QLabel("")
        dot.setFixedSize(8, 8)
        dot_color = "#10B981" if self.admin else "#F59E0B"
        dot.setStyleSheet(f"background: {dot_color}; border: none; border-radius: 4px;")
        status_row.addWidget(dot)
        status_row.addWidget(make_label("管理员模式" if self.admin else "普通权限", 12, C_TEXT, True))
        status_row.addStretch()
        cl.addLayout(status_row)
        hint = make_label(
            "可修改系统级与用户级菜单项" if self.admin else "系统级(HKLM)项需要管理员权限",
            11,
            C_SUB,
        )
        hint.setWordWrap(True)
        cl.addWidget(hint)
        if not self.admin:
            elev_btn = make_button("以管理员身份重启", "soft", 32)
            elev_btn.clicked.connect(self._on_elevate)
            cl.addWidget(elev_btn)
        sl.addWidget(card)
        sl.addSpacing(6)
        version = make_label("右键管家 v1.0", 10, C_MUTED)
        version.setAlignment(Qt.AlignmentFlag.AlignCenter)
        sl.addWidget(version)
        return side

    def _build_menu_page(self) -> QWidget:
        page = QWidget()
        page.setObjectName("menuPage")
        page.setStyleSheet("QWidget#menuPage { background: transparent; }")
        layout = QVBoxLayout(page)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(14)

        if not self.admin:
            banner = QFrame()
            banner.setObjectName("banner")
            bl = QHBoxLayout(banner)
            bl.setContentsMargins(14, 8, 10, 8)
            bl.setSpacing(10)
            bl.addWidget(
                make_label("当前为普通权限：系统级(HKLM)右键项可能无法移除。", 12, "#9A3412")
            )
            bl.addStretch()
            elev_btn = make_button("提权重启", "amber", 28)
            elev_btn.clicked.connect(self._on_elevate)
            bl.addWidget(elev_btn)
            layout.addWidget(banner)

        self.page_header = PageHeader(
            core.MODE_META["blank"]["page_title"],
            core.MODE_META["blank"]["subtitle"],
            show_search=True,
            show_refresh=True,
        )
        self.page_header.search_changed.connect(self._on_search_changed)
        self.page_header.refresh_requested.connect(self._rescan)
        self.search_edit = self.page_header.search_edit
        layout.addWidget(self.page_header)

        stats_row = QHBoxLayout()
        stats_row.setSpacing(14)
        self.stat_cards = {
            "menu": StatCard("菜单项目", "项", "#EAF1FF", "#2563EB"),
            "removable": StatCard("可移除", "删", "#FFF1E6", "#EA580C"),
            "protected": StatCard("系统保护", "护", "#E8F7F0", "#059669"),
            "backup": StatCard("备份占用", "备", "#F1EBFF", "#7C3AED"),
        }
        for card in self.stat_cards.values():
            stats_row.addWidget(card, 1)
        layout.addLayout(stats_row)

        list_card = QFrame()
        list_card.setObjectName("card")
        lc = QVBoxLayout(list_card)
        lc.setContentsMargins(14, 12, 14, 12)
        lc.setSpacing(8)
        list_head = QHBoxLayout()
        list_head.addWidget(make_label("菜单列表", 13, C_TEXT, True))
        self.list_count_label = make_label("共 0 项", 11, C_SUB)
        list_head.addWidget(self.list_count_label)
        list_head.addStretch()
        list_head.addWidget(make_label("点右侧 × 暂存移除，应用前不会改动系统", 11, C_MUTED))
        lc.addLayout(list_head)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setStyleSheet(SCROLL_QSS)
        self.scroll.viewport().setStyleSheet("background: transparent;")
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.rows_container = QWidget()
        self.rows_container.setStyleSheet("background: transparent;")
        self.rows_outer = QVBoxLayout(self.rows_container)
        self.rows_outer.setContentsMargins(0, 0, 4, 0)
        self.rows_outer.setSpacing(0)
        self.rows_layout = QVBoxLayout()
        self.rows_layout.setContentsMargins(0, 0, 0, 0)
        self.rows_layout.setSpacing(0)
        self.rows_outer.addLayout(self.rows_layout)

        self.empty_widget = QWidget()
        el = QVBoxLayout(self.empty_widget)
        el.setContentsMargins(0, 70, 0, 70)
        el.setSpacing(8)
        empty_glyph = QLabel("空")
        empty_glyph.setFixedSize(62, 62)
        empty_glyph.setAlignment(Qt.AlignmentFlag.AlignCenter)
        empty_glyph.setStyleSheet(
            "background: #EEF4FF; color: #64748B; border: none; border-radius: 20px; "
            "font-size: 20px; font-weight: 700;"
        )
        el.addWidget(empty_glyph, 0, Qt.AlignmentFlag.AlignHCenter)
        self.empty_title = make_label("还没有找到右键菜单项", 14, C_TEXT, True)
        self.empty_title.setAlignment(Qt.AlignmentFlag.AlignCenter)
        el.addWidget(self.empty_title)
        self.empty_sub = make_label("", 12, C_SUB)
        self.empty_sub.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.empty_sub.setWordWrap(True)
        el.addWidget(self.empty_sub)
        self.rows_outer.addWidget(self.empty_widget)
        self.rows_outer.addStretch(1)
        self.scroll.setWidget(self.rows_container)
        lc.addWidget(self.scroll, 1)
        layout.addWidget(list_card, 1)

        self.pending_bar = PendingBar()
        self.pending_bar.discard_requested.connect(self._on_discard)
        self.pending_bar.apply_requested.connect(self._on_apply)
        self.pending_bar.setVisible(False)
        layout.addWidget(self.pending_bar)
        return page

    # ---------------- 页面切换与刷新 ----------------

    def _switch_page(self, name: str) -> None:
        previous_page = self.current_page
        if name == "backup":
            self.current_page = "backup"
            for key, btn in self.nav_buttons.items():
                btn.setChecked(key == "backup")
            self.stack.setCurrentWidget(self.backup_page)
            self._refresh_backups()
            return
        self.current_page = name
        for key, btn in self.nav_buttons.items():
            btn.setChecked(key == name)
        self.stack.setCurrentWidget(self.menu_page)
        if name != self.current_mode:
            self.current_mode = name
            meta = core.MODE_META[name]
            self.page_header.title_label.setText(meta["page_title"])
            self.page_header.subtitle_label.setText(meta["subtitle"])
            self.search_edit.blockSignals(True)
            self.search_edit.clear()
            self.search_edit.blockSignals(False)
            self._rebuild_rows(animate=True)
        else:
            if previous_page == "backup":
                self._animate_rows_in(list(self.row_widgets.values()))
            self._update_pending_bar()

    def _active_items(self, mode: str) -> list[core.MenuItem]:
        pending_ids = set(self.pending)
        return [it for it in self.all_items.get(mode, []) if it.id not in pending_ids]

    def _clear_rows(self) -> None:
        for row in list(self.row_widgets.values()):
            try:
                self.rows_layout.removeWidget(row)
                row.setParent(None)
                row.deleteLater()
            except RuntimeError:
                pass
        self.row_widgets.clear()

    def _rebuild_rows(self, animate: bool = False) -> None:
        self._clear_rows()
        rows: list[RowWidget] = []
        for item in self._active_items(self.current_mode):
            row = RowWidget(item)
            row.delete_requested.connect(self._on_delete_requested)
            row.package_requested.connect(self._on_package_requested)
            self.rows_layout.addWidget(row)
            self.row_widgets[item.id] = row
            rows.append(row)
        self._apply_filter()
        self._update_stats()
        self._update_pending_bar()
        if animate and rows:
            self._animate_rows_in(rows)

    def _animate_rows_in(self, rows: list[RowWidget]) -> None:
        for idx, row in enumerate(rows):
            try:
                row._slide = 24.0
                row._fade = 0.0
                row.update()
            except RuntimeError:
                continue
            delay = min(idx, 12) * 24
            QTimer.singleShot(delay, lambda r=row: self._start_row_enter(r))

    def _start_row_enter(self, row: RowWidget) -> None:
        try:
            if row.parent() is None or row._removing:
                return
        except RuntimeError:
            return
        fade = QPropertyAnimation(row, b"fade", row)
        fade.setDuration(250)
        fade.setStartValue(0.0)
        fade.setEndValue(1.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCubic)
        slide = QPropertyAnimation(row, b"slide", row)
        slide.setDuration(280)
        slide.setStartValue(24.0)
        slide.setEndValue(0.0)
        slide.setEasingCurve(QEasingCurve.Type.OutCubic)
        group = QParallelAnimationGroup(row)
        group.addAnimation(fade)
        group.addAnimation(slide)
        row._enter_group = group
        group.start()

    def _on_search_changed(self, _text: str) -> None:
        self._apply_filter()

    def _apply_filter(self) -> None:
        query = self.search_edit.text().strip().lower()
        total = len(self.row_widgets)
        visible = 0
        for row in self.row_widgets.values():
            haystack = f"{row.item.title} {row.item.subtitle} {row.item.source}".lower()
            match = not query or query in haystack
            row._match = match
            row.setVisible(match)
            if match:
                visible += 1
        if query:
            self.list_count_label.setText(f"显示 {visible} / {total} 项")
        else:
            self.list_count_label.setText(f"共 {total} 项")
        self._update_empty_state(visible)

    def _set_empty(self, title: str, sub: str) -> None:
        self.empty_title.setText(title)
        self.empty_sub.setText(sub)

    def _update_empty_state(self, visible: int | None = None) -> None:
        total = len(self.row_widgets)
        if visible is None:
            visible = sum(1 for r in self.row_widgets.values() if getattr(r, "_match", True))
        if total == 0:
            if self.search_edit.text().strip():
                self._set_empty("没有匹配的菜单项", "换个关键词试试")
            elif self.scan_error:
                self._set_empty("扫描菜单项时出错", self.scan_error)
            else:
                self._set_empty("还没有找到右键菜单项", "点击右上角「刷新」重新扫描")
            self.empty_widget.setVisible(True)
        elif visible == 0:
            self._set_empty("没有匹配的菜单项", "换个关键词试试")
            self.empty_widget.setVisible(True)
        else:
            self.empty_widget.setVisible(False)

    def _update_stats(self) -> None:
        pending_ids = set(self.pending)
        mode_items = [
            it for it in self.all_items.get(self.current_mode, []) if it.id not in pending_ids
        ]
        self.stat_cards["menu"].set_value(str(len(mode_items)))
        self.stat_cards["removable"].set_value(
            str(sum(1 for it in mode_items if not it.protected))
        )
        self.stat_cards["protected"].set_value(str(sum(1 for it in mode_items if it.protected)))
        self.stat_cards["backup"].set_value(core.format_size(self.total_backup_bytes))
        self._update_nav_counts()

    def _update_nav_counts(self) -> None:
        pending_ids = set(self.pending)
        for mode in ("blank", "file"):
            count = sum(
                1 for it in self.all_items.get(mode, []) if it.id not in pending_ids
            )
            label = "空白处右键" if mode == "blank" else "文件右键"
            btn = self.nav_buttons.get(mode)
            if btn is not None:
                btn.setText(f"{label}  ·  {count}")
        backup_btn = self.nav_buttons.get("backup")
        if backup_btn is not None:
            backup_btn.setText(f"备份管理  ·  {core.format_size(self.total_backup_bytes)}")

    def _update_pending_bar(self) -> None:
        count = len(self.pending)
        self.pending_bar.set_count(count)
        self.pending_bar.setVisible(count > 0 and self.current_page in ("blank", "file"))

    def _refresh_backups(self) -> None:
        try:
            self.backups = core.list_backups()
        except Exception:
            self.backups = []
        self.total_backup_bytes = sum(b.size_bytes for b in self.backups)
        if hasattr(self, "backup_page"):
            self.backup_page.set_backups(self.backups)
        if hasattr(self, "stat_cards"):
            self.stat_cards["backup"].set_value(core.format_size(self.total_backup_bytes))
            self._update_nav_counts()

    def _rescan(self) -> None:
        try:
            self.all_items = core.scan_all()
            self.scan_error = ""
        except Exception as exc:
            self.scan_error = str(exc)
            self.all_items = {"blank": [], "file": []}
        self._refresh_backups()
        self._rebuild_rows()
        if self.current_page == "backup":
            self._refresh_backups()

    # ---------------- 删除动画与暂存 ----------------

    def _on_delete_requested(self, item_id: str) -> None:
        row = self.row_widgets.get(item_id)
        if row is None or row._removing or row.item.protected:
            return
        item = row.item
        if item.id in self.pending:
            return
        row._removing = True
        enter_group = getattr(row, "_enter_group", None)
        if enter_group is not None:
            try:
                enter_group.stop()
            except RuntimeError:
                pass
            row._enter_group = None
        self.pending[item.id] = item
        self.pending_order.append(item.id)
        self._update_stats()
        self._update_pending_bar()

        row._anim_group = QParallelAnimationGroup(row)

        slide = QPropertyAnimation(row, b"slide", row)
        slide.setDuration(190)
        slide.setStartValue(0.0)
        slide.setEndValue(-float(max(140, row.width() - 8)))
        slide.setEasingCurve(QEasingCurve.Type.OutCubic)

        fade = QPropertyAnimation(row, b"fade", row)
        fade.setDuration(190)
        fade.setStartValue(1.0)
        fade.setEndValue(0.0)
        fade.setEasingCurve(QEasingCurve.Type.OutCubic)

        row._anim_group.addAnimation(slide)
        row._anim_group.addAnimation(fade)

        start_height = row.height() if row.height() > 10 else ROW_HEIGHT
        collapse = QPropertyAnimation(row, b"maximumHeight", row)
        collapse.setDuration(230)
        collapse.setStartValue(int(start_height))
        collapse.setEndValue(0)
        collapse.setEasingCurve(QEasingCurve.Type.InOutCubic)

        row._anim_group.finished.connect(collapse.start)
        collapse.finished.connect(lambda iid=item_id, r=row: self._finish_remove_row(iid, r))
        row._anim_collapse = collapse
        self._anim_refs.append(row._anim_group)
        self._anim_refs.append(collapse)
        row._anim_group.start()

    def _finish_remove_row(self, item_id: str, row: RowWidget) -> None:
        group = getattr(row, "_anim_group", None)
        collapse = getattr(row, "_anim_collapse", None)
        self._anim_refs = [
            anim for anim in self._anim_refs if anim is not group and anim is not collapse
        ]
        try:
            self.rows_layout.removeWidget(row)
            row.setParent(None)
            row.deleteLater()
        except RuntimeError:
            pass
        if self.row_widgets.get(item_id) is row:
            self.row_widgets.pop(item_id, None)
        self._apply_filter()

    def _on_discard(self) -> None:
        if not self.pending:
            return
        self.pending.clear()
        self.pending_order.clear()
        self._rebuild_rows()

    # ---------------- 应用与包级禁用 ----------------

    def _on_apply(self) -> None:
        if not self.pending:
            return
        items = [self.pending[i] for i in self.pending_order if i in self.pending]
        dialog = ApplyConfirmDialog(self, items)
        if dialog.exec() != QDialog.DialogCode.Accepted:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            result = core.apply_changes(items, admin=self.admin)
        except Exception as exc:
            result = core.ApplyResult()
            result.failed.append({"id": "", "title": "应用更改", "error": str(exc)})
        finally:
            QApplication.restoreOverrideCursor()
        self.pending.clear()
        self.pending_order.clear()
        self._rescan()
        self._show_result_loop(result)

    def _show_result_loop(self, result: core.ApplyResult) -> None:
        while True:
            dialog = ResultDialog(self, result, self.admin)
            dialog.exec()
            if dialog.package_request:
                new_result = self._run_package_disable(
                    str(dialog.package_request["title"]),
                    list(dialog.package_request["packages"]),
                )
                if new_result is None:
                    break
                result = new_result
                continue
            if dialog.restart_request:
                self._on_restart_explorer(confirm=False)
                break
            if dialog.elevate_request:
                self._on_elevate()
                break
            break

    def _run_package_disable(
        self, title: str, packages: list[str]
    ) -> core.ApplyResult | None:
        pkg_desc = "、".join(p.split("_")[0] for p in packages)
        dialog = ConfirmDialog(
            self,
            "包级禁用新式菜单",
            f"将对「{title}」执行包级禁用。\n\n将备份并移除该应用包在资源管理器中的菜单注册"
            "（不卸载应用本体）。若应用或系统更新重新注册菜单，菜单项可能再次出现。",
            confirm_text="确认包级禁用",
            confirm_variant="amber",
            detail="涉及应用包：" + pkg_desc,
        )
        if dialog.exec() != QDialog.DialogCode.Accepted or not dialog.confirmed:
            return None
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            result = core.package_disable(title, packages, admin=self.admin)
        except Exception as exc:
            result = core.ApplyResult()
            result.failed.append({"id": "", "title": title, "error": str(exc)})
        finally:
            QApplication.restoreOverrideCursor()
        self._rescan()
        return result

    def _on_package_requested(self, item_id: str) -> None:
        item = next(
            (it for it in self.all_items.get(self.current_mode, []) if it.id == item_id), None
        )
        if item is None or not item.packages:
            return
        result = self._run_package_disable(item.title, item.packages)
        if result is not None:
            self._show_result_loop(result)

    # ---------------- 备份恢复 / 删除 ----------------

    def _on_restore_backup(self, backup_id: str) -> None:
        info = next((b for b in self.backups if b.id == backup_id), None)
        if info is None:
            return
        dialog = ConfirmDialog(
            self,
            "恢复备份",
            f"将恢复备份「{backup_id}」中的 {info.item_count} 项更改。\n"
            "恢复后，被关闭的右键菜单项会重新出现，被屏蔽的扩展会解除屏蔽。",
            confirm_text="确认恢复",
            confirm_variant="primary",
            detail=(info.created_at or "") + f" · {info.size_text}",
        )
        if dialog.exec() != QDialog.DialogCode.Accepted or not dialog.confirmed:
            return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            res = core.restore_backup(backup_id)
        except Exception as exc:
            res = core.RestoreResult(backup_id=backup_id, messages=[str(exc)])
        finally:
            QApplication.restoreOverrideCursor()
        self._rescan()
        detail = "\n".join(res.messages) if res.messages else ""
        if res.restored_items > 0 and not res.messages:
            InfoDialog(
                self,
                "恢复完成",
                f"已从备份「{backup_id}」恢复 {res.restored_items} 项更改，右键菜单已刷新。",
            ).exec()
        elif res.restored_items > 0:
            InfoDialog(
                self,
                "部分恢复",
                f"已恢复 {res.restored_items} 项，但有以下问题：",
                detail=detail,
            ).exec()
        else:
            InfoDialog(
                self,
                "恢复失败",
                "没有项目被恢复。",
                detail=detail or "请确认当前权限是否足够",
            ).exec()

    def _on_delete_backup(self, backup_id: str) -> None:
        dialog = ConfirmDialog(
            self,
            "删除备份",
            f"将永久删除备份「{backup_id}」及其快照文件。\n删除后，这份备份将无法用于恢复。",
            confirm_text="删除备份",
            confirm_variant="danger",
        )
        if dialog.exec() != QDialog.DialogCode.Accepted or not dialog.confirmed:
            return
        ok, msg = core.delete_backup(backup_id)
        self._refresh_backups()
        if not ok:
            InfoDialog(self, "删除失败", msg).exec()

    # ---------------- 其他操作 ----------------

    def _on_restart_explorer(self, confirm: bool = True) -> None:
        if confirm:
            dialog = ConfirmDialog(
                self,
                "重启资源管理器",
                "将关闭并重启 explorer.exe，让右键菜单改动立即生效。\n"
                "已打开的文件夹窗口会关闭，其它程序不受影响。",
                confirm_text="重启资源管理器",
                confirm_variant="primary",
            )
            if dialog.exec() != QDialog.DialogCode.Accepted or not dialog.confirmed:
                return
        QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
        try:
            ok, msg = core.restart_explorer()
        finally:
            QApplication.restoreOverrideCursor()
        InfoDialog(self, "资源管理器已重启" if ok else "重启失败", msg).exec()

    def _on_elevate(self) -> None:
        script = Path(__file__).resolve().parent / "start.py"
        if getattr(sys, "frozen", False):
            exe = sys.executable
            params = ""
        else:
            exe = sys.executable
            params = f'"{script}"'
        try:
            rc = ctypes.windll.shell32.ShellExecuteW(
                None, "runas", exe, params, str(script.parent), 1
            )
        except Exception as exc:
            InfoDialog(self, "提权失败", f"无法请求管理员权限：{exc}").exec()
            return
        if int(rc) > 32:
            self.close()
            app = QApplication.instance()
            if app is not None:
                app.quit()
        else:
            InfoDialog(self, "已取消提权", "未获得管理员权限，可稍后重试。").exec()


def run_app(admin: bool = False, report: Any = None) -> int:
    app = QApplication.instance() or QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setFont(QFont("Microsoft YaHei UI", 10))
    app.setStyleSheet(GLOBAL_QSS)
    window = MainWindow(admin=admin, report=report)
    window.show()
    return app.exec()
