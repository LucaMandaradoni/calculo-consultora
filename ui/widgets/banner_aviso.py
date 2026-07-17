from PySide6.QtWidgets import QLabel

from ui.helpers.tema import tema


class BannerAviso(QLabel):
    """Banner de aviso (estilo 'warning'). Se oculta cuando no hay mensaje."""

    def __init__(self):
        super().__init__()
        self.setWordWrap(True)
        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()
        self.hide()

    def _aplicar_tema(self):
        c = tema.c
        self.setStyleSheet(f"""
            QLabel {{
                background: {c['ambar_suave']};
                color: {c['ambar']};
                border: 1px solid {c['ambar']};
                border-radius: 10px;
                padding: 12px 16px;
                font-size: 13px;
                font-weight: 600;
            }}
        """)

    def actualizar(self, texto):
        if texto:
            self.setText(texto)
            self.show()
        else:
            self.clear()
            self.hide()
