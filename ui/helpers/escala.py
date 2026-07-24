"""
Zoom del área de contenido.

Un único objeto `escala` (singleton) guarda el factor de zoom y expone `px(n)`
para convertir cualquier medida en píxeles a su tamaño escalado. Los estilos que
quieran acompañar el zoom leen sus tamaños de fuente y sus espaciados a través de
`escala.px(...)` y se re-aplican cuando `escala` emite `cambiado`.

El zoom NO toca la barra lateral: es sólo del contenido (tablas, paneles, KPIs).
Arranca en 1.0 (la pantalla como se ve hoy) y se recuerda entre sesiones.
"""

from PySide6.QtCore import QObject, Signal

from ui.helpers.tema import _guardar_prefs, _leer_prefs

FACTOR_MINIMO = 0.7
FACTOR_MAXIMO = 2.2
PASO = 0.1
FACTOR_POR_DEFECTO = 1.0


class Escala(QObject):
    #: Se emite cada vez que cambia el zoom; las vistas re-aplican sus estilos.
    cambiado = Signal()

    def __init__(self):
        super().__init__()
        guardado = _leer_prefs().get("zoom", FACTOR_POR_DEFECTO)
        self.factor = self._acotar(self._numero(guardado, FACTOR_POR_DEFECTO))

    # --------------------------------- lectura ---------------------------------

    def px(self, medida):
        """Convierte una medida en px a su valor escalado (entero, mínimo 1)."""
        return max(1, round(medida * self.factor))

    def porcentaje(self):
        return round(self.factor * 100)

    def en_el_maximo(self):
        return self.factor >= FACTOR_MAXIMO - 1e-9

    def en_el_minimo(self):
        return self.factor <= FACTOR_MINIMO + 1e-9

    # -------------------------------- escritura --------------------------------

    def aumentar(self):
        self._fijar(self.factor + PASO)

    def disminuir(self):
        self._fijar(self.factor - PASO)

    def restablecer(self):
        self._fijar(FACTOR_POR_DEFECTO)

    def set_porcentaje(self, porcentaje):
        self._fijar(porcentaje / 100)

    # -------------------------------- internos ---------------------------------

    def _fijar(self, factor):
        factor = self._acotar(factor)
        if abs(factor - self.factor) < 1e-9:
            return
        self.factor = factor
        _guardar_prefs({"zoom": round(factor, 3)})
        self.cambiado.emit()

    @staticmethod
    def _acotar(factor):
        return max(FACTOR_MINIMO, min(FACTOR_MAXIMO, factor))

    @staticmethod
    def _numero(valor, por_defecto):
        try:
            return float(valor)
        except (TypeError, ValueError):
            return por_defecto


# Singleton global
escala = Escala()
