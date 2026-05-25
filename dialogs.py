from PyQt6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFormLayout,
    QSpinBox,
)


class PreferenceDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Él preferenciák")

        self.boy_rank_spin = QSpinBox()
        self.boy_rank_spin.setMinimum(1)
        self.boy_rank_spin.setMaximum(10_000)
        self.boy_rank_spin.setValue(1)

        self.girl_rank_spin = QSpinBox()
        self.girl_rank_spin.setMinimum(1)
        self.girl_rank_spin.setMaximum(10_000)
        self.girl_rank_spin.setValue(1)

        layout = QFormLayout(self)
        layout.addRow("Fiú preferencia (kisebb = jobb):", self.boy_rank_spin)
        layout.addRow("Lány preferencia (kisebb = jobb):", self.girl_rank_spin)

        self.forbidden_checkbox = QCheckBox("Tiltott él")
        self.forbidden_checkbox.setChecked(False)
        layout.addRow("Él állapota:", self.forbidden_checkbox)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addRow(buttons)

    def values(self):
        return (
            self.boy_rank_spin.value(),
            self.girl_rank_spin.value(),
            self.forbidden_checkbox.isChecked(),
        )
