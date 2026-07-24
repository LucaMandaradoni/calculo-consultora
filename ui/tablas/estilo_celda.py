"""
Como se ve y se edita la celda de un mes.

`TablaCostosModel` traia un atributo `estilo = "plano" | "input" | "overlay"` y
un `_data_mes()` de sesenta lineas encadenando `if self.estilo == ...`. Ese
switch sobre un tipo es justo lo que se reemplaza con polimorfismo.

Ademas cada rama estaba duplicada como clase aparte en otro archivo:
  - "overlay" reimplementaba `TablaRealVsProyeccionModel`
  - "input"   reimplementaba `TablaInputRealModel` (que ni siquiera se usaba)
Ahora la regla vive una sola vez y las tres tablas la comparten.
"""

from PySide6.QtCore import Qt

from helpers.calendario import meses_transcurridos
from ui.helpers.celdas import (
    fondo_apagado, fuente_negrita, fuente, texto_apagado, texto_de_dato_real,
)
from ui.helpers.formato import formatear_monto


class EstiloMes:
    """Estilo por defecto: el valor tal cual, editable."""

    #: True si manda por sobre el modo del item (el overlay pinta igual en % que
    #: en mes a mes, porque en % el costo real tambien es un dato real).
    ignora_modo_del_item = False

    def valor(self, tabla, item, mes):
        return tabla.valores_de(item)[mes]

    def valor_visible(self, tabla, item, mes):
        """Valor que entra en los totales de la columna y de la fila."""
        return self.valor(tabla, item, mes)

    def texto(self, tabla, item, mes):
        return formatear_monto(self.valor_visible(tabla, item, mes))

    def valor_edicion(self, tabla, item, mes):
        return self.valor(tabla, item, mes)

    def decoracion(self, tabla, item, mes, role):
        return None


class EstiloDerivado(EstiloMes):
    """
    Modo «% sobre ventas»: el valor sale de un calculo, no se carga a mano.
    Se muestra apagado para que se lea que no es editable.
    """

    def valor_edicion(self, tabla, item, mes):
        return None

    def decoracion(self, tabla, item, mes, role):
        if role == Qt.BackgroundRole:
            return fondo_apagado()
        if role == Qt.ForegroundRole:
            return texto_apagado()
        return None


class EstiloCargaDeReales(EstiloMes):
    """
    Carga de datos reales del año en curso:
      - los meses sin cargar quedan EN BLANCO (no "0")
      - los ya cargados se resaltan en rojo y negrita (es un dato real)
      - los meses que todavia no sucedieron llevan fondo tenue
    """

    def _esta_cargado(self, tabla, item, mes):
        return bool(self.valor(tabla, item, mes))

    def _es_futuro(self, tabla, mes):
        return (mes + 1) > meses_transcurridos(tabla.anio_de_los_datos())

    def texto(self, tabla, item, mes):
        if not self._esta_cargado(tabla, item, mes):
            return ""
        return formatear_monto(self.valor(tabla, item, mes))

    def valor_edicion(self, tabla, item, mes):
        return self.valor(tabla, item, mes) if self._esta_cargado(tabla, item, mes) else 0.0

    def decoracion(self, tabla, item, mes, role):
        cargado = self._esta_cargado(tabla, item, mes)
        if cargado and role == Qt.ForegroundRole:
            return texto_de_dato_real()
        if cargado and role == Qt.FontRole:
            return fuente_negrita()
        if not cargado and role == Qt.BackgroundRole and self._es_futuro(tabla, mes):
            return fondo_apagado()
        return None


class EstiloRealSobreProyectado(EstiloMes):
    """
    Presupuesto real: muestra el dato REAL en rojo cuando esta cargado y, donde
    todavia no lo esta, la PROYECCION en gris como estimacion de fondo.
    """

    ignora_modo_del_item = True

    def _hay_dato_real(self, tabla, item, mes):
        return bool(self.valor(tabla, item, mes))

    def valor_visible(self, tabla, item, mes):
        if self._hay_dato_real(tabla, item, mes):
            return self.valor(tabla, item, mes)
        return tabla.proyectados_de(item)[mes]

    def valor_edicion(self, tabla, item, mes):
        # Se edita el dato real, no la estimacion que se ve de fondo.
        return self.valor(tabla, item, mes)

    def decoracion(self, tabla, item, mes, role):
        es_real = self._hay_dato_real(tabla, item, mes)
        if role == Qt.ForegroundRole:
            return texto_de_dato_real() if es_real else texto_apagado()
        if role == Qt.FontRole:
            return fuente(negrita=es_real)
        return None


PLANO = EstiloMes()
DERIVADO = EstiloDerivado()
CARGA_DE_REALES = EstiloCargaDeReales()
REAL_SOBRE_PROYECTADO = EstiloRealSobreProyectado()

#: Nombres que usan las tabs para elegir el estilo sin importar las clases.
POR_NOMBRE = {
    "plano": PLANO,
    "input": CARGA_DE_REALES,
    "overlay": REAL_SOBRE_PROYECTADO,
}


def estilo_mes(estilo):
    """Acepta un `EstiloMes` o su nombre."""
    if isinstance(estilo, EstiloMes):
        return estilo
    return POR_NOMBRE[estilo]
