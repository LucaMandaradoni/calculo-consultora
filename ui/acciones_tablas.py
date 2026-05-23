from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QPushButton
)

class BarraAccionesTabla(QWidget):

    def __init__(self, texto_crear, texto_eliminar):
        super().__init__()

        layout = QHBoxLayout(self)

        self.btn_crear = QPushButton(f"+ {texto_crear}")
        self.btn_eliminar = QPushButton(f"- {texto_eliminar}")

        layout.addWidget(self.btn_crear)
        layout.addWidget(self.btn_eliminar)
        layout.addStretch()