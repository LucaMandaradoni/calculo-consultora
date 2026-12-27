"""
`GrillaFluida`: tarjetas en fila que, si no entran, pasan a más de una fila.

Con mucho zoom (o en una pantalla chica) seis tarjetas en una sola fila dejan
los números cortados. Acá la cantidad de columnas sale de lo que cada tarjeta
necesita para mostrar su texto entero: 6 → 3 → 2 → 1. El alto también se
ajusta solo, así los textos de varias líneas no se recortan por abajo; lo que no
entra en la pantalla se recorre con el scroll de la página.

`FilaFluida`: lo mismo para una barra con partes de anchos distintos (un título,
un selector, un botón): la que no entra baja al renglón siguiente.
"""

from PySide6.QtCore import QEvent, Signal
from PySide6.QtWidgets import (
    QGridLayout, QHBoxLayout, QSizePolicy, QVBoxLayout, QWidget,
)

from ui.helpers.escala import escala


class GrillaFluida(QWidget):

    def __init__(self, widgets, columnas=(6, 3, 2, 1), espacio=12, ancho_minimo=0):
        """
        `columnas`: cantidades posibles, de mayor a menor. `ancho_minimo`: px sin
        escalar por debajo de los que una tarjeta queda apretada aunque entre.
        """
        super().__init__()
        self.widgets = list(widgets)
        self.opciones = columnas
        self.ancho_minimo = ancho_minimo
        self.columnas = 0
        # El ancho lo pone la página: esta grilla se adapta, nunca la ensancha.
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.grilla = QGridLayout(self)
        self.grilla.setContentsMargins(0, 0, 0, 0)
        self.grilla.setSpacing(espacio)
        self._ubicar(columnas[0])

    def columnas_que_entran(self, ancho):
        necesario = max([escala.px(self.ancho_minimo) if self.ancho_minimo else 0]
                        + [max(w.minimumSizeHint().width(), w.minimumWidth())
                           for w in self.widgets])
        espacio = self.grilla.horizontalSpacing()
        for n in self.opciones:
            if n * necesario + (n - 1) * espacio <= ancho:
                return n
        return self.opciones[-1]

    def acomodar(self):
        columnas = self.columnas_que_entran(self.width())
        if columnas != self.columnas:
            self._ubicar(columnas)
        alto = (self.grilla.heightForWidth(self.width()) if self.grilla.hasHeightForWidth()
                else self.grilla.sizeHint().height())
        if alto != self.height() or alto != self.minimumHeight():
            self.setFixedHeight(alto)

    def _ubicar(self, columnas):
        for widget in self.widgets:
            self.grilla.removeWidget(widget)
        for i, widget in enumerate(self.widgets):
            self.grilla.addWidget(widget, i // columnas, i % columnas)
        for col in range(max(self.opciones)):
            self.grilla.setColumnStretch(col, 1 if col < columnas else 0)
        self.columnas = columnas

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        if evento.oldSize().width() != evento.size().width():
            self.acomodar()

    def showEvent(self, evento):
        super().showEvent(evento)
        self.acomodar()

    def event(self, evento):
        resultado = super().event(evento)
        # Cambió un texto o el zoom: puede entrar otra cantidad de columnas.
        if evento.type() == QEvent.LayoutRequest:
            self.acomodar()
        return resultado


class FilaFluida(QWidget):
    """Partes en un renglón; las que no entran bajan al siguiente."""

    #: El alto cambió (se sumó o se quitó un renglón).
    alto_cambiado = Signal()

    def __init__(self, partes, espacio=9):
        super().__init__()
        self.partes = list(partes)
        self.renglones = []
        self.setSizePolicy(QSizePolicy.Ignored, QSizePolicy.Fixed)
        self.lay = QVBoxLayout(self)
        self.lay.setContentsMargins(0, 0, 0, 0)
        self.lay.setSpacing(espacio)
        self._ubicar([self.partes])

    def renglones_que_entran(self, ancho):
        renglones, usado = [[]], 0
        for parte in self.partes:
            necesario = max(parte.sizeHint().width(), parte.minimumWidth())
            if renglones[-1] and usado + self.lay.spacing() + necesario > ancho:
                renglones.append([])
                usado = 0
            usado += necesario + (self.lay.spacing() if renglones[-1] else 0)
            renglones[-1].append(parte)
        return renglones

    def acomodar(self):
        renglones = self.renglones_que_entran(self.width())
        if renglones != self.renglones:
            self._ubicar(renglones)
        alto = (sum(max(max(p.sizeHint().height(), p.minimumHeight()) for p in r) for r in renglones)
                + self.lay.spacing() * (len(renglones) - 1))
        if alto != self.minimumHeight():
            self.setFixedHeight(alto)
            self.alto_cambiado.emit()

    def _ubicar(self, renglones):
        while self.lay.count():
            fila = self.lay.takeAt(0).layout()
            while fila.count():
                fila.takeAt(0)
            fila.deleteLater()
        for renglon in renglones:
            fila = QHBoxLayout()
            fila.setSpacing(self.lay.spacing())
            for parte in renglon:
                # La última se estira: lo que lleva a la derecha queda contra el borde.
                fila.addWidget(parte, stretch=1 if parte is renglon[-1] else 0)
            self.lay.addLayout(fila)
        self.renglones = renglones

    def resizeEvent(self, evento):
        super().resizeEvent(evento)
        if evento.oldSize().width() != evento.size().width():
            self.acomodar()

    def showEvent(self, evento):
        super().showEvent(evento)
        self.acomodar()

    def event(self, evento):
        resultado = super().event(evento)
        if evento.type() == QEvent.LayoutRequest:
            self.acomodar()
        return resultado
