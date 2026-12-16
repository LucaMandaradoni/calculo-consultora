from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QLabel,
    QPushButton
)
from ui.helpers.tema import tema


class BarraAccionesTabla(QWidget):
    """
    Botón para dar de alta un ítem. Las bajas ya no tienen botón: se hacen con
    clic derecho sobre la fila (como en Excel), y una pista lo recuerda.
    """

    def __init__(self, texto_crear):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 10, 0, 10)

        self.btn_crear = QPushButton("➕  " + texto_crear)
        self.lbl_pista = QLabel("Clic derecho sobre una fila para cortar, copiar, pegar o eliminar.")

        layout.addWidget(self.btn_crear)
        layout.addSpacing(8)
        layout.addWidget(self.lbl_pista)
        layout.addStretch()

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()

    def _aplicar_tema(self):
        c = tema.c
        comun = "padding: 8px 15px; border-radius: 8px; font-weight: 600;"
        self.btn_crear.setStyleSheet(
            f"QPushButton {{ background: {c['exito_suave']}; color: {c['exito']}; "
            f"border: 1px solid {c['exito']}; {comun} }}"
            f"QPushButton:hover {{ background: {c['exito']}; color: #ffffff; }}"
        )
        self.lbl_pista.setStyleSheet(f"color: {c['texto_ter']}; font-size: 12px;")
