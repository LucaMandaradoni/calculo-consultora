from PySide6.QtWidgets import (
    QWidget,
    QHBoxLayout,
    QPushButton
)
from ui.helpers.estilos import *

# class BarraAccionesTabla(QWidget):

#     def __init__(self, texto_crear, texto_eliminar):
#         super().__init__()

#         layout = QHBoxLayout(self)

#         self.btn_crear = QPushButton(f"+ {texto_crear}")
#         self.btn_eliminar = QPushButton(f"- {texto_eliminar}")

#         layout.addWidget(self.btn_crear)
#         layout.addWidget(self.btn_eliminar)
#         layout.addStretch()

class BarraAccionesTabla(QWidget):
    def __init__(self, texto_crear, texto_eliminar):
        super().__init__()
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 10, 0, 10)
        
        self.btn_crear = QPushButton(texto_crear)
        self.btn_eliminar = QPushButton(texto_eliminar)
        
        common_style = "padding: 8px 15px; border-radius: 8px; font-weight: 600;"
        self.btn_crear.setStyleSheet(f"background: #f0fdf4; color: {COLOR_EXITO}; border: 1px solid #bbf7d0; {common_style}")
        self.btn_eliminar.setStyleSheet(f"background: #fef2f2; color: #ef4444; border: 1px solid #fecaca; {common_style}")
        
        layout.addWidget(self.btn_crear)
        layout.addWidget(self.btn_eliminar)
        layout.addStretch()