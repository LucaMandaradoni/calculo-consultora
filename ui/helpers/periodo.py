"""
Qué meses muestran las tablas: el año completo o un semestre.

Con montos completos (88.480.169) cada mes necesita ~95 px: los doce meses, el
nombre y el total no entran en una notebook de 1366 px, y el scroll horizontal
con touchpad es incómodo. Mostrando un semestre (6 meses) la tabla entra entera.
La columna «Total» sigue siendo la del AÑO completo.

Un único objeto `periodo` (como `escala` y `tema`) guarda la elección, la
recuerda entre sesiones y avisa con `cambiado`. Se cambia con el selector que
está arriba de cada tabla o con Ctrl+Shift+← / Ctrl+Shift+→.
"""

from datetime import date

from PySide6.QtCore import QObject, Signal

from ui.helpers.tema import _guardar_prefs, _leer_prefs

#: clave -> (texto del selector, meses visibles 0..11)
PERIODOS = {
    "s1": ("Ene–Jun", range(0, 6)),
    "s2": ("Jul–Dic", range(6, 12)),
    "anio": ("Año", range(0, 12)),
}
ORDEN = ("s1", "s2", "anio")


def _por_defecto():
    """El semestre en curso: es el que más se mira y se carga."""
    return "s1" if date.today().month <= 6 else "s2"


class Periodo(QObject):
    cambiado = Signal()

    def __init__(self):
        super().__init__()
        guardado = _leer_prefs().get("periodo_tablas")
        self.clave = guardado if guardado in PERIODOS else _por_defecto()

    def meses(self):
        return set(PERIODOS[self.clave][1])

    def muestra(self, mes):
        return mes in PERIODOS[self.clave][1]

    def set_clave(self, clave):
        if clave not in PERIODOS or clave == self.clave:
            return
        self.clave = clave
        _guardar_prefs({"periodo_tablas": clave})
        self.cambiado.emit()

    def mover(self, delta):
        """Ctrl+Shift+← / →: recorre Ene–Jun, Jul–Dic y Año."""
        indice = (ORDEN.index(self.clave) + delta) % len(ORDEN)
        self.set_clave(ORDEN[indice])


periodo = Periodo()


def aplicar_periodo(modelo, vistas):
    """Oculta en `vistas` las columnas de meses fuera del período elegido."""
    mes_de = getattr(modelo, "mes_de_columna", None)
    if mes_de is None:
        return
    for col in range(modelo.columnCount()):
        mes = mes_de(col)
        oculta = mes is not None and not periodo.muestra(mes)
        for vista in vistas:
            vista.setColumnHidden(col, oculta)
