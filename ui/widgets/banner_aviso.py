from PySide6.QtWidgets import QLabel


class BannerAviso(QLabel):
    """Banner de aviso (estilo 'warning'). Se oculta cuando no hay mensaje."""

    def __init__(self):
        super().__init__()
        self.setWordWrap(True)
        self.setStyleSheet("""
            QLabel {
                background: #fffbeb;
                color: #92400e;
                border: 1px solid #fcd34d;
                border-radius: 10px;
                padding: 12px 16px;
                font-size: 13px;
                font-weight: 600;
            }
        """)
        self.hide()

    def actualizar(self, texto):
        if texto:
            self.setText(texto)
            self.show()
        else:
            self.clear()
            self.hide()
