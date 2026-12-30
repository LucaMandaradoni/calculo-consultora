"""
`BannerAviso`: aviso ámbar de UNA línea, con el detalle a pedido.

Antes era un párrafo que listaba mes por mes lo que faltaba cargar y ocupaba
dos o tres renglones arriba de cada tabla. Ahora muestra un resumen corto y un
botón «Ver detalle» (también con el teclado) que despliega la lista completa.
"""

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton

from ui.helpers.escala import escala
from ui.helpers.tema import tema


class BannerAviso(QFrame):
    """
    Se oculta cuando no hay mensaje. Con `ajustar`, la línea corta pasa a más
    renglones si no entra (ventana angosta o mucho zoom).
    """

    def __init__(self, ajustar=False):
        super().__init__()
        self._ajustar = ajustar
        self.setObjectName("BannerAviso")
        self._corto = ""
        self._detalle = ""

        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 6, 8, 6)
        lay.setSpacing(10)
        self.lbl = QLabel()
        self.lbl.setTextInteractionFlags(Qt.TextSelectableByMouse)
        self.btn = QPushButton("Ver detalle")
        self.btn.setCheckable(True)
        self.btn.setCursor(Qt.PointingHandCursor)
        self.btn.toggled.connect(self._pintar_texto)
        lay.addWidget(self.lbl, stretch=1)
        lay.addWidget(self.btn, alignment=Qt.AlignTop)

        tema.cambiado.connect(self._aplicar_tema)
        self._aplicar_tema()
        self.hide()

    def _aplicar_tema(self):
        c = tema.c
        self.setStyleSheet(f"""
            #BannerAviso {{
                background: {c['ambar_suave']};
                border: 1px solid {c['ambar']};
                border-radius: 10px;
            }}
            QLabel {{ color: {c['ambar']}; font-size: {escala.px(13)}px; font-weight: 600;
                background: transparent; border: none; }}
            QPushButton {{ color: {c['ambar']}; background: transparent; border: 1px solid {c['ambar']};
                border-radius: 7px; padding: 2px 10px; font-size: {escala.px(12)}px; font-weight: 600; }}
            QPushButton:focus {{ border-width: 2px; }}
        """)

    def actualizar(self, texto, detalle=None):
        """`texto`: la línea corta. `detalle`: el texto completo (opcional)."""
        self._corto = texto or ""
        self._detalle = detalle or ""
        if not self._corto:
            self.lbl.clear()
            self.hide()
            return
        self.btn.setVisible(bool(self._detalle) and self._detalle != self._corto)
        self._pintar_texto(self.btn.isChecked())
        self.show()

    def _pintar_texto(self, desplegado):
        mostrar_detalle = desplegado and bool(self._detalle)
        self.lbl.setWordWrap(mostrar_detalle or self._ajustar)
        self.lbl.setText(self._detalle if mostrar_detalle else self._corto)
        self.btn.setText("Ocultar" if desplegado else "Ver detalle")
