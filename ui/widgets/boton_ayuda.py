"""
`BotonAyuda`: un «?» chico que muestra un texto de ayuda.

Reemplaza a los párrafos explicativos que iban encima de cada tabla y gastaban
dos o tres líneas de alto en cada pantalla. El texto aparece al pasar el cursor
o al activarlo con el teclado (Tab hasta el botón y Espacio), así que sirve
también sin mouse.
"""

from PySide6.QtCore import QPoint, Qt
from PySide6.QtWidgets import QToolButton, QToolTip

from ui.helpers.escala import escala
from ui.helpers.tema import tema


class BotonAyuda(QToolButton):

    def __init__(self, texto=""):
        super().__init__()
        self.setText("?")
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.TabFocus)
        self.set_texto(texto)
        self.clicked.connect(self._mostrar)
        tema.cambiado.connect(self.aplicar_tema)
        self.aplicar_tema()

    def set_texto(self, texto):
        self._texto = texto or ""
        self.setToolTip(self._texto)
        self.setAccessibleDescription(self._texto)
        # Ojo: un widget sin padre ES una ventana; mostrarlo antes de que esté en
        # un layout lo haría aparecer suelto en pantalla.
        if not self._texto:
            self.hide()
        elif self.parent() is not None:
            self.show()

    def _mostrar(self):
        QToolTip.showText(self.mapToGlobal(QPoint(0, self.height())), self._texto, self)

    def aplicar_tema(self):
        c = tema.c
        lado = escala.px(20)
        self.setFixedSize(lado, lado)
        self.setStyleSheet(f"""
            QToolButton {{ background: {c['primario_suave']}; color: {c['primario']};
                border: 1px solid {c['borde']}; border-radius: {lado // 2}px;
                font-size: {escala.px(12)}px; font-weight: 800; padding: 0; }}
            QToolButton:hover, QToolButton:focus {{ border-color: {c['primario']}; }}
        """)
