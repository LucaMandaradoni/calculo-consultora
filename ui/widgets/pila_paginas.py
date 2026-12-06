"""
`PilaPaginas`: como un QStackedWidget, pero que mide SÓLO la página visible.

Un QStackedWidget toma como alto el de su página MÁS ALTA, aunque esté oculta
(y si alguna página tiene texto con salto de línea, el área de scroll le pide
su alto «preferido», no el mínimo). Así, que Desvíos prefiriera 750 px hacía
scrollear a todas las demás páginas, aun a las que les sobraba lugar.

Acá la pila no tiene layout: ubica a mano la página actual ocupando todo su
espacio y declara como mínimo el de esa página. El área de scroll que la
envuelve sólo scrollea cuando la ventana es más baja que ese mínimo.
"""

from PySide6.QtCore import QSize, Signal
from PySide6.QtWidgets import QWidget


class PilaPaginas(QWidget):
    currentChanged = Signal(int)

    def __init__(self):
        super().__init__()
        self._paginas = []
        self._actual = -1

    def addWidget(self, pagina):
        pagina.setParent(self)
        self._paginas.append(pagina)
        if self._actual < 0:
            self._actual = 0
            pagina.setGeometry(self.rect())
            pagina.show()
        else:
            pagina.hide()
        self.updateGeometry()
        return len(self._paginas) - 1

    def count(self):
        return len(self._paginas)

    def widget(self, indice):
        return self._paginas[indice] if 0 <= indice < len(self._paginas) else None

    def currentIndex(self):
        return self._actual

    def currentWidget(self):
        return self.widget(self._actual)

    def setCurrentIndex(self, indice):
        if not 0 <= indice < len(self._paginas) or indice == self._actual:
            return
        anterior = self.currentWidget()
        self._actual = indice
        pagina = self._paginas[indice]
        pagina.setGeometry(self.rect())
        pagina.show()
        if anterior is not None:
            anterior.hide()
        self.updateGeometry()
        self.currentChanged.emit(indice)

    # ------------------------------------------------------------- medidas

    def minimumSizeHint(self):
        pagina = self.currentWidget()
        if pagina is None:
            return QSize(0, 0)
        return pagina.minimumSizeHint().expandedTo(pagina.minimumSize())

    def sizeHint(self):
        return self.minimumSizeHint()

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        pagina = self.currentWidget()
        if pagina is not None:
            pagina.setGeometry(self.rect())

    def event(self, evento):
        # Cuando la página actual cambia de mínimo (p. ej. se despliega el
        # detalle de inflación), la pila tiene que avisar hacia arriba.
        if evento.type() == evento.Type.LayoutRequest:
            self.updateGeometry()
        return super().event(evento)
