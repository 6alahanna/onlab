from __future__ import annotations

from typing import Callable, Dict, List, Optional, Set, Tuple

from PyQt6.QtCore import Qt, pyqtSignal, QRectF
from PyQt6.QtGui import QColor, QBrush
from PyQt6.QtWidgets import QGraphicsScene

from dialogs import PreferenceDialog
from graphics_items import EdgeItem, VertexItem


class GraphScene(QGraphicsScene):
    log_message = pyqtSignal(str)

    MODE_MOVE = "move"
    MODE_ADD_BOY = "add_boy"
    MODE_ADD_GIRL = "add_girl"
    MODE_ADD_EDGE = "add_edge"
    CLICK_TOLERANCE_RADIUS = 22.0

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setSceneRect(0, 0, 1000, 700)
        self.setBackgroundBrush(QBrush(QColor("#FFFFFF")))

        self.mode = self.MODE_MOVE
        self.boy_counter = 0
        self.girl_counter = 0

        self.boys: Dict[int, VertexItem] = {}
        self.girls: Dict[int, VertexItem] = {}
        self.edges: Dict[Tuple[int, int], EdgeItem] = {}

        self.selected_boy_for_edge: Optional[VertexItem] = None
        self.forbidden_edges: Set[Tuple[int, int]] = set()

        # Algoritmus újraindításához: betöltött kiinduló állapot snapshot
        self.initial_snapshot = None

    def set_mode(self, mode: str):
        self.mode = mode
        self.selected_boy_for_edge = None
        if mode == self.MODE_MOVE:
            self.log_message.emit("Mód: Mozgatás/Kijelölés")
        elif mode == self.MODE_ADD_BOY:
            self.log_message.emit("Mód: Fiú hozzáadása")
        elif mode == self.MODE_ADD_GIRL:
            self.log_message.emit("Mód: Lány hozzáadása")
        elif mode == self.MODE_ADD_EDGE:
            self.log_message.emit("Mód: Él húzása (először fiú, majd lány)")

    def clear_graph(self):
        self.clear()
        self.boy_counter = 0
        self.girl_counter = 0
        self.boys.clear()
        self.girls.clear()
        self.edges.clear()
        self.selected_boy_for_edge = None
        self.forbidden_edges.clear()
        self.initial_snapshot = None
        self.log_message.emit("Vászon alaphelyzetbe állítva.")

    def _find_vertex_near(self, scene_pos) -> Optional[VertexItem]:
        # 1) Ha közvetlenül itemre kattintott, azt preferáljuk
        for it in self.items(scene_pos):
            if isinstance(it, VertexItem):
                return it

        # 2) Toleráns környéki keresés
        r = self.CLICK_TOLERANCE_RADIUS
        area = QRectF(scene_pos.x() - r, scene_pos.y() - r, 2 * r, 2 * r)
        candidates = self.items(area)

        best_vertex = None
        best_dist2 = None
        for it in candidates:
            if not isinstance(it, VertexItem):
                continue
            vp = it.scenePos()
            dx = vp.x() - scene_pos.x()
            dy = vp.y() - scene_pos.y()
            d2 = dx * dx + dy * dy
            if d2 <= r * r and (best_dist2 is None or d2 < best_dist2):
                best_dist2 = d2
                best_vertex = it

        return best_vertex

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            scene_pos = event.scenePos()

            if self.mode == self.MODE_ADD_BOY:
                self.add_boy(scene_pos.x(), scene_pos.y())
                event.accept()
                return

            if self.mode == self.MODE_ADD_GIRL:
                self.add_girl(scene_pos.x(), scene_pos.y())
                event.accept()
                return

            if self.mode == self.MODE_ADD_EDGE:
                clicked_vertex = self._find_vertex_near(scene_pos)
                if clicked_vertex:
                    self.handle_edge_click(clicked_vertex)
                    event.accept()
                    return
                # élhúzás módban ha nincs csúcs a közelben, jelezzünk egyértelműen
                self.log_message.emit("Nem találtam csúcsot a kattintás közelében. Kattints a körre vagy közvetlenül mellé.")
                event.accept()
                return

        super().mousePressEvent(event)

    def add_boy(self, x: float, y: float):
        self.boy_counter += 1
        v = VertexItem("boy", self.boy_counter, x, y)
        self.addItem(v)
        self.boys[v.vertex_id] = v
        self.log_message.emit(f"Fiú hozzáadva: F{v.vertex_id}")

    def add_girl(self, x: float, y: float):
        self.girl_counter += 1
        v = VertexItem("girl", self.girl_counter, x, y)
        self.addItem(v)
        self.girls[v.vertex_id] = v
        self.log_message.emit(f"Lány hozzáadva: L{v.vertex_id}")

    def handle_edge_click(self, vertex: VertexItem):
        if vertex.vertex_type == "boy":
            self.selected_boy_for_edge = vertex
            self.log_message.emit(f"Kiválasztott fiú: F{vertex.vertex_id}. Most kattints egy lányra.")
            return

        if vertex.vertex_type == "girl":
            if self.selected_boy_for_edge is None:
                self.log_message.emit("Előbb válassz fiút az élhez.")
                return

            boy = self.selected_boy_for_edge
            girl = vertex
            key = (boy.vertex_id, girl.vertex_id)
            if key in self.edges:
                self.log_message.emit(f"A(z) F{boy.vertex_id}-L{girl.vertex_id} él már létezik.")
                self.selected_boy_for_edge = None
                return

            dialog = PreferenceDialog()
            if dialog.exec():
                boy_rank, girl_rank, is_forbidden = dialog.values()
                edge = EdgeItem(boy, girl, boy_rank, girl_rank)
                self.addItem(edge)
                self.addItem(edge.boy_rank_text)
                self.addItem(edge.girl_rank_text)
                self.edges[key] = edge

                if is_forbidden:
                    edge.set_disabled()
                    self.forbidden_edges.add(key)
                    self.log_message.emit(
                        f"Él létrehozva: F{boy.vertex_id}-L{girl.vertex_id} "
                        f"preferenciák: {boy_rank} | {girl_rank} | állapot: tiltott"
                    )
                else:
                    if key in self.forbidden_edges:
                        self.forbidden_edges.remove(key)
                    self.log_message.emit(
                        f"Él létrehozva: F{boy.vertex_id}-L{girl.vertex_id} "
                        f"preferenciák: {boy_rank} | {girl_rank} | állapot: nem tiltott"
                    )
            else:
                self.log_message.emit("Él létrehozása megszakítva.")

            self.selected_boy_for_edge = None

    def build_algorithm_input(self):
        n = len(self.boys)
        m = len(self.girls)

        INF = float("inf")
        rank_fiu = {i: {j: INF for j in range(1, m + 1)} for i in range(1, n + 1)}
        rank_lany = {j: {i: INF for i in range(1, n + 1)} for j in range(1, m + 1)}

        for (f, l), edge in self.edges.items():
            rank_fiu[f][l] = edge.boy_rank
            rank_lany[l][f] = edge.girl_rank

        F = set(self.forbidden_edges)
        return n, m, rank_fiu, rank_lany, F

    def build_algorithm_input_from_initial(self):
        if self.initial_snapshot is None:
            return self.build_algorithm_input()

        n, m, rank_fiu, rank_lany, forbidden = self.initial_snapshot
        rank_fiu_copy = {i: dict(row) for i, row in rank_fiu.items()}
        rank_lany_copy = {j: dict(row) for j, row in rank_lany.items()}
        return n, m, rank_fiu_copy, rank_lany_copy, set(forbidden)

    def apply_event_disable(self, edge_key: Tuple[int, int], reason: str):
        edge = self.edges.get(edge_key)
        if edge:
            edge.set_disabled()
            self.forbidden_edges.add(edge_key)
            self.log_message.emit(f"A(z) {edge_key} él tiltva: {reason}")

    def reset_edge_styles(self):
        # Minden élet normalizálunk, majd a kiinduló (betöltött) tiltottakat visszaállítjuk tiltottá.
        for edge in self.edges.values():
            edge.set_normal()

        initial_forbidden = set()
        if self.initial_snapshot is not None:
            initial_forbidden = set(self.initial_snapshot[4])

        self.forbidden_edges = set(initial_forbidden)
        for edge_key in initial_forbidden:
            edge = self.edges.get(edge_key)
            if edge:
                edge.set_disabled()

    def highlight_matching(self, pairs: List[Tuple[int, int]]):
        for f, l in pairs:
            edge = self.edges.get((f, l))
            if edge:
                edge.set_matched()

    def load_from_instance(self, n, m, rank_fiu, rank_lany, forbidden_edges=None):
        self.clear_graph()

        if forbidden_edges is None:
            forbidden_edges = set()
        self.forbidden_edges = set(forbidden_edges)

        # Kiinduló állapot eltárolása, hogy minden futás ugyanonnan induljon.
        rank_fiu_copy = {i: dict(row) for i, row in rank_fiu.items()}
        rank_lany_copy = {j: dict(row) for j, row in rank_lany.items()}
        self.initial_snapshot = (
            n,
            m,
            rank_fiu_copy,
            rank_lany_copy,
            set(forbidden_edges),
        )

        # Egyszerű, átlátható kezdeti elrendezés
        left_x = 220
        right_x = 760
        top = 100
        vgap_b = 520 / max(1, n)
        vgap_g = 520 / max(1, m)

        for i in range(1, n + 1):
            y = top + (i - 1) * vgap_b
            self.add_boy(left_x, y)

        for j in range(1, m + 1):
            y = top + (j - 1) * vgap_g
            self.add_girl(right_x, y)

        INF = float("inf")
        created = 0
        for i in range(1, n + 1):
            for j in range(1, m + 1):
                if rank_fiu[i][j] == INF or rank_lany[j][i] == INF:
                    continue

                boy = self.boys[i]
                girl = self.girls[j]
                edge = EdgeItem(boy, girl, int(rank_fiu[i][j]), int(rank_lany[j][i]))
                self.addItem(edge)
                self.addItem(edge.boy_rank_text)
                self.addItem(edge.girl_rank_text)
                self.edges[(i, j)] = edge
                created += 1

                if (i, j) in self.forbidden_edges:
                    edge.set_disabled()

        self.log_message.emit(f"Pálya betöltve: {n} fiú, {m} lány, {created} él.")