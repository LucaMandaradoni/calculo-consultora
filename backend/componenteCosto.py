# Componente de costo: una entrada de la tabla de costos que NO es una unidad de
# negocio. Da flexibilidad para cargar costos que no dependen de una unidad
# (costos indirectos, generales, etc.). Expone la MISMA interfaz que la tabla de
# costos usa de una unidad, para poder mezclarlos en la misma tabla.
#
# En modo "porcentaje" el % se aplica sobre las VENTAS TOTALES de la empresa
# (suma de todas las unidades), ya que el componente no tiene ventas propias.


class ComponenteCosto:
    def __init__(self, data):
        self.nombre = data.get("nombre", "Componente")
        self.id = data.get("id")

        self.costos = data.get("costos", [0] * 12)
        self.modo_costos = data.get("modo_costos", "manual")
        self.porcentaje_costo = data.get("porcentaje_costo", 0)

        self.costos_reales = data.get("costos_reales", [0] * 12)
        self.modo_costos_reales = data.get("modo_costos_reales", "manual")
        self.porcentaje_costos_reales = data.get("porcentaje_costos_reales", 0)

        self.crecimiento = data.get("crecimiento", 0)

        # Referencia a la empresa para el % sobre ventas totales. NO se serializa.
        self._empresa = None

    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "costos": self.costos,
            "modo_costos": self.modo_costos,
            "porcentaje_costo": self.porcentaje_costo,
            "costos_reales": self.costos_reales,
            "modo_costos_reales": self.modo_costos_reales,
            "porcentaje_costos_reales": self.porcentaje_costos_reales,
            "crecimiento": self.crecimiento,
        }

    # -- base para el modo "% sobre ventas" (ventas totales de la empresa) --

    def _ventas_pasadas_totales(self):
        return self._empresa.total_mensual_ventas_pasadas() if self._empresa else [0] * 12

    def _ventas_reales_totales(self):
        return self._empresa.total_mensual_ventas_reales() if self._empresa else [0] * 12

    # -- misma interfaz que UnidadDeNegocio para la tabla de costos --

    def obtener_costos(self):
        if self.modo_costos == "porcentaje":
            return [v * self.porcentaje_costo / 100 for v in self._ventas_pasadas_totales()]
        return self.costos

    def obtener_costos_reales(self):
        if self.modo_costos_reales == "porcentaje":
            return [v * self.porcentaje_costos_reales / 100 for v in self._ventas_reales_totales()]
        return self.costos_reales

    def usar_costos_manual(self):
        self.modo_costos = "manual"

    def usar_costos_porcentaje(self, porcentaje):
        self.modo_costos = "porcentaje"
        self.porcentaje_costo = porcentaje

    def usar_costos_reales_manual(self):
        self.modo_costos_reales = "manual"

    def usar_costos_reales_porcentaje(self, porcentaje):
        self.modo_costos_reales = "porcentaje"
        self.porcentaje_costos_reales = porcentaje

    def costo_total(self):
        return sum(self.obtener_costos())

    def cambiarse_nombre(self, nuevo):
        self.nombre = nuevo

    def nombre_de_tabla(self):
        return "Componente"

    def __repr__(self):
        return f"ComponenteCosto(nombre='{self.nombre}')"
