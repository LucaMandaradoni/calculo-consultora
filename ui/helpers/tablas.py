"""Ajuste de anchos de columnas para tablas legibles y proporcionadas."""

from PySide6.QtCore import QEvent, QObject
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


class AjustadorDeAnchos(QObject):
    """
    Re-ajusta los anchos cuando la tabla cambia de tamaño o se recargan datos.

    Medir el contenido es de lo más caro de la app (`resizeColumnsToContents()`
    recorre CADA celda), así que se probó agrupar los pedidos con un timer para
    hacer una sola medición por tanda. No dio diferencia medible una vez que los
    valores de las filas quedaron memoizados, así que se dejó el ajuste directo:
    misma velocidad y sin el desfasaje de un ciclo en el ancho de las columnas.
    """

    def __init__(self, tabla, padding=16, min_col=46):
        super().__init__(tabla)
        self.tabla = tabla
        self.padding = padding
        self.min_col = min_col
        tabla.viewport().installEventFilter(self)

    def eventFilter(self, obj, event):
        if event.type() == QEvent.Resize:
            self.programar()
        return False

    def programar(self):
        """Re-mide el contenido y reparte el ancho sobrante."""
        ajustar_anchos_proporcionales(self.tabla, self.padding, self.min_col)


def hacer_tabla_proporcional(tabla, padding=16, min_col=46):
    """
    Configura la tabla para que sus columnas sean legibles (al ancho de su
    contenido) y proporcionadas (el espacio sobrante se reparte parejo), y para
    que se reajusten cuando cambia el tamaño.

    Devuelve el ajustador, para poder pedirle un reajuste tras recargar datos.
    """
    tabla.horizontalHeader().setStretchLastSection(False)
    ajustador = AjustadorDeAnchos(tabla, padding, min_col)
    ajustar_anchos_proporcionales(tabla, padding, min_col)
    return ajustador
