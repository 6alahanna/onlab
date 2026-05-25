from __future__ import annotations

from typing import List, Optional, Tuple

from PyQt6.QtCore import QPointF, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QPen
from PyQt6.QtWidgets import (
    QGraphicsEllipseItem,
    QGraphicsItem,
    QGraphicsLineItem,
    QGraphicsSimpleTextItem,
)


class VertexItem(QGraphicsEllipseItem):
    RADIUS = 22.0

    def __init__(self, vertex_type: str, vertex_id: int, x: float, y: float):
        super().__init__(
            -self.RADIUS,
            -self.RADIUS,
            self.RADIUS * 2,
            self.RADIUS * 2,
        )
        self.vertex_type = vertex_type  # "boy" or "girl"
        self.vertex_id = vertex_id
        self.edges: List["EdgeItem"] = []

        color = QColor("#4A90E2") if vertex_type == "boy" else QColor("#E94E77")
        self.setBrush(QBrush(color))
        self.setPen(QPen(QColor("#1f1f1f"), 1.5))

        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsMovable, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemSendsGeometryChanges, True)
        self.setFlag(QGraphicsItem.GraphicsItemFlag.ItemIsSelectable, True)

        self.setPos(QPointF(x, y))

        label_prefix = "F" if vertex_type == "boy" else "L"
        self.label = QGraphicsSimpleTextItem(f"{label_prefix}{vertex_id}", self)
        br = self.label.boundingRect()
        self.label.setPos(-br.width() / 2, -br.height() / 2)

    def add_edge(self, edge: "EdgeItem") -> None:
        if edge not in self.edges:
            self.edges.append(edge)

    def itemChange(self, change, value):
        if change == QGraphicsItem.GraphicsItemChange.ItemPositionHasChanged:
            for edge in self.edges:
                edge.update_position()
        return super().itemChange(change, value)


class EdgeItem(QGraphicsLineItem):
    STATE_NORMAL = "normal"
    STATE_DISABLED = "disabled"
    STATE_MATCHED = "matched"

    def __init__(self, boy: VertexItem, girl: VertexItem, boy_rank: int, girl_rank: int):
        super().__init__()
        self.boy = boy
        self.girl = girl
        self.boy_rank = boy_rank
        self.girl_rank = girl_rank
        self.state = self.STATE_NORMAL

        self.setZValue(-1)
        self.setPen(QPen(QColor("#333333"), 2.0))

        self.boy_rank_text = QGraphicsSimpleTextItem(f"{boy_rank}")
        self.girl_rank_text = QGraphicsSimpleTextItem(f"{girl_rank}")
        self.boy_rank_text.setBrush(QBrush(QColor("#1E3A8A")))
        self.girl_rank_text.setBrush(QBrush(QColor("#9D174D")))

        boy.add_edge(self)
        girl.add_edge(self)
        self.update_position()

    def key(self) -> Tuple[int, int]:
        return self.boy.vertex_id, self.girl.vertex_id

    def update_position(self) -> None:
        p1 = self.boy.scenePos()
        p2 = self.girl.scenePos()
        self.setLine(p1.x(), p1.y(), p2.x(), p2.y())

        # Címkék az él MELLÉ kerülnek (nem az élre): normálvektoros eltolással
        dx = p2.x() - p1.x()
        dy = p2.y() - p1.y()
        length = (dx * dx + dy * dy) ** 0.5

        # Egység normálvektor (ha túl rövid az él, fallback)
        if length > 1e-6:
            nx = -dy / length
            ny = dx / length
        else:
            nx, ny = 0.0, -1.0

        offset = 10.0  # közelebb az élhez, de még mellette

        # Fiú címke: fiú végponthoz közel, él mellett
        t_b = 0.14
        bx = p1.x() + dx * t_b + nx * offset
        by = p1.y() + dy * t_b + ny * offset
        br_b = self.boy_rank_text.boundingRect()
        self.boy_rank_text.setPos(bx - br_b.width() / 2, by - br_b.height() / 2)

        # Lány címke: lány végponthoz közel, él másik oldalán
        t_g = 0.86
        gx = p1.x() + dx * t_g - nx * offset
        gy = p1.y() + dy * t_g - ny * offset
        br_g = self.girl_rank_text.boundingRect()
        self.girl_rank_text.setPos(gx - br_g.width() / 2, gy - br_g.height() / 2)

    def set_normal(self) -> None:
        self.state = self.STATE_NORMAL
        self.setVisible(True)
        self.boy_rank_text.setVisible(True)
        self.girl_rank_text.setVisible(True)
        self.setPen(QPen(QColor("#333333"), 2.0))
        self.boy_rank_text.setBrush(QBrush(QColor("#1E3A8A")))
        self.girl_rank_text.setBrush(QBrush(QColor("#9D174D")))

    def set_disabled(self) -> None:
        self.state = self.STATE_DISABLED
        self.setVisible(True)
        self.boy_rank_text.setVisible(True)
        self.girl_rank_text.setVisible(True)
        self.setPen(QPen(QColor("#D0021B"), 2.0, Qt.PenStyle.DashLine))
        self.boy_rank_text.setBrush(QBrush(QColor("#D0021B")))
        self.girl_rank_text.setBrush(QBrush(QColor("#D0021B")))

    def set_matched(self) -> None:
        self.state = self.STATE_MATCHED
        self.setVisible(True)
        self.boy_rank_text.setVisible(True)
        self.girl_rank_text.setVisible(True)
        self.setPen(QPen(QColor("#2E7D32"), 4.0))
        self.boy_rank_text.setBrush(QBrush(QColor("#1B5E20")))
        self.girl_rank_text.setBrush(QBrush(QColor("#1B5E20")))
