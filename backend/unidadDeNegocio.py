from backend.item_costo import ItemDeCosto
from backend.serie_mensual import CampoSerie


class UnidadDeNegocio(ItemDeCosto):
    """
    Linea de negocio de la empresa: vende, y esa venta tiene un costo asociado.

    De `ItemDeCosto` hereda todo el manejo de costos (base/real, mes a mes o %).
    Lo propio de una unidad son sus VENTAS, que ademas son la base sobre la que
    se calcula su costo cuando esta en modo "% sobre ventas".
    """

    NOMBRE_POR_DEFECTO = None
    ETIQUETA = "Unidad"

    ventas_pasadas = CampoSerie()
    ventas_reales = CampoSerie()

    def __init__(self, data):
        super().__init__(data)
        self.ventas_pasadas = data.get("ventas_pasadas")
        self.ventas_reales = data.get("ventas_reales")

    def to_dict(self):
        datos = super().to_dict()
        datos.update({
            "ventas_pasadas": self.ventas_pasadas.lista(),
            "ventas_reales": self.ventas_reales.lista(),
        })
        return datos

    # -- el % de costo de una unidad se aplica sobre sus propias ventas --

    def base_ventas_pasadas(self):
        return self.ventas_pasadas

    def base_ventas_reales(self):
        return self.ventas_reales

    def base_ventas_proyectadas(self, empresa, escenario=None):
        return empresa.proyectar_ventas(self, escenario)

    # ------------------------------ ventas ------------------------------

    def ventas_total(self):
        return self.ventas_pasadas.total()

    def calcular_porcentaje_costo_sobre_ventas(self):
        ventas = self.ventas_total()
        if ventas == 0:
            return 0
        return self.costo_total() * 100 / ventas

    def __repr__(self):
        return f"Unidad(nombre='{self.nombre}')"
