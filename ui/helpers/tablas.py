"""Ajuste de anchos de columnas para tablas legibles y proporcionadas."""

from PySide6.QtCore import QObject, QEvent
from PySide6.QtWidgets import QHeaderView


def ajustar_anchos_proporcionales(tabla, padding=16, min_col=46):
    """
    Da a cada columna el ancho de su contenido (encabezado o celda más larga, lo
    que sea mayor) más un pequeño margen, de modo que NADA se corte. Si después de
    eso sobra espacio en el viewport, lo reparte en partes IGUALES entre todas las
    columnas para llenar el ancho sin que una sola quede gigante. Si el contenido
    no entra, deja los anchos de contenido y aparece scroll horizontal.
    """
    header = tabla.horizontalHeader()
    n = header.count()
    if n == 0:
        return

    header.setSectionResizeMode(QHeaderView.Interactive)
    tabla.resizeColumnsToContents()

    anchos = [max(header.sectionSize(i) + padding, min_col) for i in range(n)]
    disponible = tabla.viewport().width()
    total = sum(anchos)

    if total < disponible:
        extra = (disponible - total) // n
        anchos = [a + extra for a in anchos]

    for i, ancho in enumerate(anchos):
        header.resizeSection(i, ancho)


class _AjusteAnchosFilter(QObject):
    """Re-ajusta los anchos cada vez que la tabla cambia de tamaño."""

    def __init__(self, tabla, padding=16, min_col=46):
        super().__init__(tabla)
        self.tabla = tabla
        self.padding = padding
        self.min_col = min_col
        tabla.viewport().installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Resize:
            ajustar_anchos_proporcionales(self.tabla, self.padding, self.min_col)
        return False


def hacer_tabla_proporcional(tabla, padding=16, min_col=46):
    """
    Configura la tabla para que sus columnas sean legibles (al ancho de su
    contenido) y proporcionadas (el espacio sobrante se reparte parejo), y para
    que se reajusten cuando cambia el tamaño. Conviene volver a llamar a
    `ajustar_anchos_proporcionales` después de cargar/refrescar datos.
    """
    tabla.horizontalHeader().setStretchLastSection(False)
    _AjusteAnchosFilter(tabla, padding, min_col)
    ajustar_anchos_proporcionales(tabla, padding, min_col)
