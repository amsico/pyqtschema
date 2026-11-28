from typing import Iterator

from qtpy.QtCore import QPointF, Qt
from qtpy.QtGui import QIcon, QPainter, QPalette, QPen, QPixmap
from qtpy.QtWidgets import QLayoutItem, QWidget, QLayout


def is_concrete_schema(schema: dict) -> bool:
    return "type" in schema


def iter_layout_items(layout) -> Iterator[QLayoutItem]:
    return (layout.itemAt(i) for i in range(layout.count()))


def iter_layout_widgets(layout: QLayout) -> Iterator[QWidget]:
    return (i.widget() for i in iter_layout_items(layout))


def plus_icon(widget: QWidget, size: int = 16) -> QIcon:
    """A "+" icon: the theme icon ``list-add`` if available, otherwise a plus
    drawn in the button-text colour of ``widget`` (QStyle has no plus icon)."""
    icon = QIcon.fromTheme("list-add")
    if not icon.isNull():
        return icon

    pixmap = QPixmap(size, size)
    pixmap.fill(Qt.transparent)
    painter = QPainter(pixmap)
    try:
        painter.setRenderHint(QPainter.Antialiasing)
        pen = QPen(widget.palette().color(QPalette.ButtonText))
        pen.setWidthF(size / 8)
        pen.setCapStyle(Qt.RoundCap)
        painter.setPen(pen)
        margin, middle = size / 5, size / 2
        painter.drawLine(QPointF(margin, middle), QPointF(size - margin, middle))
        painter.drawLine(QPointF(middle, margin), QPointF(middle, size - margin))
    finally:
        painter.end()
    return QIcon(pixmap)
