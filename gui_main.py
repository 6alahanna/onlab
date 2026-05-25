from __future__ import annotations

from typing import List

from PyQt6.QtCore import QTimer
from PyQt6.QtWidgets import (
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QTextEdit,
    QVBoxLayout,
    QWidget,
    QGraphicsView,
    QFileDialog,
)

from bistabil import INF, get_forbidden_edges, verify_bistable_conjecture, verify_stable_matching
from graph_scene import GraphScene


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Bistabil párosítás - Interaktív vizualizáció")
        self.resize(1300, 780)

        self.scene = GraphScene()
        self.scene.log_message.connect(self.log)

        self.view = QGraphicsView(self.scene)
        self.view.setRenderHints(self.view.renderHints())

        self.log_box = QTextEdit()
        self.log_box.setReadOnly(True)

        self.event_queue = []
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.next_step)

        self._build_ui()
        self._apply_mode_button_style()
        self.set_mode_ui(GraphScene.MODE_MOVE)

    def _build_ui(self):
        root = QWidget()
        self.setCentralWidget(root)

        main_layout = QHBoxLayout(root)

        # Left panel
        left = QWidget()
        left_layout = QVBoxLayout(left)

        left_layout.addWidget(QLabel("Módválasztás"))
        self.btn_add_boy = QPushButton("Fiú hozzáadása")
        self.btn_add_girl = QPushButton("Lány hozzáadása")
        self.btn_add_edge = QPushButton("Él húzása")
        self.btn_move = QPushButton("Mozgatás/Kijelölés")

        for b in (self.btn_add_boy, self.btn_add_girl, self.btn_add_edge, self.btn_move):
            b.setCheckable(True)

        self.btn_add_boy.clicked.connect(lambda: self.set_mode_ui(GraphScene.MODE_ADD_BOY))
        self.btn_add_girl.clicked.connect(lambda: self.set_mode_ui(GraphScene.MODE_ADD_GIRL))
        self.btn_add_edge.clicked.connect(lambda: self.set_mode_ui(GraphScene.MODE_ADD_EDGE))
        self.btn_move.clicked.connect(lambda: self.set_mode_ui(GraphScene.MODE_MOVE))

        left_layout.addWidget(self.btn_add_boy)
        left_layout.addWidget(self.btn_add_girl)
        left_layout.addWidget(self.btn_add_edge)
        left_layout.addWidget(self.btn_move)

        left_layout.addSpacing(12)
        left_layout.addWidget(QLabel("Algoritmus"))

        self.btn_load = QPushButton("Pálya betöltése")
        self.btn_run = QPushButton("Bistabil algoritmus indítása")
        self.btn_run_stable = QPushButton("Csak stabil párosítás keresése")
        self.btn_next = QPushButton("Következő lépés")
        self.btn_play = QPushButton("Lejátszás (végéig)")
        self.btn_reset = QPushButton("Alaphelyzet")

        self.btn_run.setCheckable(True)
        self.btn_run_stable.setCheckable(True)

        self.btn_load.clicked.connect(self.load_instance_file)
        self.btn_run.clicked.connect(self.run_algorithm)
        self.btn_run_stable.clicked.connect(self.run_stable_algorithm)
        self.btn_next.clicked.connect(self.next_step)
        self.btn_play.clicked.connect(self.play_to_end)
        self.btn_reset.clicked.connect(self.reset_all)

        left_layout.addWidget(self.btn_load)
        left_layout.addWidget(self.btn_run)
        left_layout.addWidget(self.btn_run_stable)
        left_layout.addWidget(self.btn_next)
        left_layout.addWidget(self.btn_play)
        left_layout.addWidget(self.btn_reset)

        left_layout.addSpacing(12)
        left_layout.addWidget(QLabel("Állapotnapló"))
        left_layout.addWidget(self.log_box, 1)

        main_layout.addWidget(left, 0)
        main_layout.addWidget(self.view, 1)

    def _apply_mode_button_style(self):
        mode_btn_style = """
        QPushButton {
            padding: 6px 10px;
        }
        QPushButton:checked {
            background-color: #2563EB;
            color: white;
            border: 2px solid #1E40AF;
            font-weight: 600;
        }
        """
        for b in (self.btn_add_boy, self.btn_add_girl, self.btn_add_edge, self.btn_move):
            b.setStyleSheet(mode_btn_style)

        for b in (self.btn_run, self.btn_run_stable):
            b.setStyleSheet(mode_btn_style)

    def set_mode_ui(self, mode: str):
        self.scene.set_mode(mode)
        self.btn_add_boy.setChecked(mode == GraphScene.MODE_ADD_BOY)
        self.btn_add_girl.setChecked(mode == GraphScene.MODE_ADD_GIRL)
        self.btn_add_edge.setChecked(mode == GraphScene.MODE_ADD_EDGE)
        self.btn_move.setChecked(mode == GraphScene.MODE_MOVE)

    def set_algorithm_ui(self, algorithm: str | None):
        self.btn_run.setChecked(algorithm == "bistabil")
        self.btn_run_stable.setChecked(algorithm == "stable")

    def log(self, text: str):
        self.log_box.append(text)

    def run_algorithm(self):
        self.set_algorithm_ui("bistabil")
        self.timer.stop()
        self.scene.reset_edge_styles()
        self.event_queue.clear()

        n, m, rank_fiu, rank_lany, F = self.scene.build_algorithm_input_from_initial()
        if n == 0 or m == 0:
            self.log("Legalább 1 fiú és 1 lány csúcs szükséges.")
            return

        H, valid, events = get_forbidden_edges(n, m, rank_fiu, rank_lany, F)
        self.log(f"Algoritmus lefutott. Tiltott élhalmaz H: {H if H else 'Nincs'}")

        for e in events:
            if e.get("action") == "iteration_start":
                step = e.get("step", "?")
                self.event_queue.append(("log", f"--- Iteráció {step} ---"))
            elif e.get("action") == "disable":
                edge = e.get("edge")
                reason = e.get("reason", "")
                lemma = e.get("lemma", "Ismeretlen lemma")
                rule_point = e.get("rule_point", "?")
                details = e.get("details", "")
                self.event_queue.append(("disable", edge, reason, lemma, rule_point, details))

        is_ok, pairs, message = verify_bistable_conjecture(n, m, rank_fiu, rank_lany, valid)
        self.event_queue.append(("final", is_ok, pairs, message))
        self.log("Lépések előkészítve. Használd a 'Következő lépés' vagy 'Lejátszás' gombot.")

    def run_stable_algorithm(self):
        self.set_algorithm_ui("stable")
        self.timer.stop()
        self.scene.reset_edge_styles()
        self.event_queue.clear()

        n, m, rank_fiu, rank_lany, F = self.scene.build_algorithm_input_from_initial()
        if n == 0 or m == 0:
            self.log("Legalább 1 fiú és 1 lány csúcs szükséges.")
            return

        H, valid, events = get_forbidden_edges(n, m, rank_fiu, rank_lany, F)
        self.log(f"Stabil algoritmus lefutott. Tiltott élhalmaz H: {H if H else 'Nincs'}")

        for e in events:
            if e.get("action") == "iteration_start":
                step = e.get("step", "?")
                self.event_queue.append(("log", f"--- Iteráció {step} ---"))
            elif e.get("action") == "disable":
                edge = e.get("edge")
                reason = e.get("reason", "")
                lemma = e.get("lemma", "Ismeretlen lemma")
                rule_point = e.get("rule_point", "?")
                details = e.get("details", "")
                self.event_queue.append(("disable", edge, reason, lemma, rule_point, details))

        is_ok, pairs, message = verify_stable_matching(n, m, rank_fiu, rank_lany, valid)
        self.event_queue.append(("final_stable", is_ok, pairs, message))
        self.log("Lépések előkészítve a stabil párosításhoz. Használd a 'Következő lépés' vagy 'Lejátszás' gombot.")

    def next_step(self):
        if not self.event_queue:
            self.timer.stop()
            return

        step = self.event_queue.pop(0)
        kind = step[0]

        if kind == "log":
            self.log(step[1])
        elif kind == "disable":
            _, edge_key, reason, lemma, rule_point, details = step
            full_reason = f"[{lemma} | pont: {rule_point}] {reason}"
            if details:
                full_reason += f" Részletek: {details}"
            self.scene.apply_event_disable(edge_key, full_reason)
        elif kind == "final":
            _, is_ok, pairs, message = step
            self.log(message)
            if is_ok:
                self.scene.highlight_matching(pairs)
                self.log(f"Végső bistabil párosítás kijelölve ({len(pairs)} él).")
            else:
                all_edge_keys = set(self.scene.edges.keys())
                self.scene.forbidden_edges = set(all_edge_keys)
                for edge in self.scene.edges.values():
                    edge.set_disabled()
                self.log("Nem találtunk bistabil párosítást, ezért minden él tiltottként lett megjelenítve.")
            self.timer.stop()
        elif kind == "final_stable":
            _, is_ok, pairs, message = step
            self.log(message)
            if is_ok:
                self.scene.highlight_matching(pairs)
                self.log(f"Végső stabil párosítás kijelölve ({len(pairs)} él).")
            else:
                all_edge_keys = set(self.scene.edges.keys())
                self.scene.forbidden_edges = set(all_edge_keys)
                for edge in self.scene.edges.values():
                    edge.set_disabled()
                self.log("Nem találtunk stabil párosítást, ezért minden él tiltottként lett megjelenítve.")
            self.timer.stop()

    def play_steps(self):
        if not self.event_queue:
            self.log("Nincs lejátszható lépés. Előbb indítsd az algoritmust.")
            return
        self.timer.start(700)

    def play_to_end(self):
        self.timer.stop()

        # Ha még nincs előkészített lépéssor, készítsük elő.
        if not self.event_queue:
            self.run_algorithm()

        # Ha továbbra sincs mit játszani, kilépünk.
        if not self.event_queue:
            return

        while self.event_queue:
            self.next_step()

    def reset_all(self):
        self.timer.stop()
        self.event_queue.clear()
        self.scene.clear_graph()
        self.log_box.clear()
        self.set_algorithm_ui(None)
        self.log("Alaphelyzet kész.")

    def load_instance_file(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Bistabil példa betöltése",
            "graphs",
            "Text files (*.txt);;All files (*.*)",
        )
        if not path:
            return

        try:
            with open(path, "r", encoding="utf-8") as f:
                data = f.read().split()

            if not data:
                self.log("A kiválasztott fájl üres.")
                return

            n, m = int(data[0]), int(data[1])
            idx = 2

            rank_fiu = {i: {j: INF for j in range(1, m + 1)} for i in range(1, n + 1)}
            rank_lany = {j: {i: INF for i in range(1, n + 1)} for j in range(1, m + 1)}

            for i in range(1, n + 1):
                k = int(data[idx]); idx += 1
                for rank, lany in enumerate(data[idx:idx + k], start=1):
                    rank_fiu[i][int(lany)] = rank
                idx += k

            for j in range(1, m + 1):
                k = int(data[idx]); idx += 1
                for rank, fiu in enumerate(data[idx:idx + k], start=1):
                    rank_lany[j][int(fiu)] = rank
                idx += k

            forbidden = set()
            if idx < len(data):
                f_count = int(data[idx]); idx += 1
                for _ in range(f_count):
                    forbidden.add((int(data[idx]), int(data[idx + 1])))
                    idx += 2

            self.scene.load_from_instance(n, m, rank_fiu, rank_lany, forbidden)
            self.log(f"Betöltve: {path}")

        except Exception as e:
            self.log(f"Hiba betöltés közben: {e}")
