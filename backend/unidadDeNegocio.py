from backend.item_costo import ItemDeCosto
from backend.pasado_y_real import PasadoYReal


class UnidadDeNegocio(ItemDeCosto):
    """
    Linea de negocio de la empresa: vende, y esa venta tiene un costo asociado.

    De `ItemDeCosto` hereda todo el manejo de costos (base/real, mes a mes o %).
    Lo propio de una unidad son sus VENTAS, que ademas son la base sobre la que
    se calcula su costo cuando esta en modo "% sobre ventas".
    """

    NOMBRE_POR_DEFECTO = None
    ETIQUETA = "Unidad"
    TIPO = "unidad"

    def __init__(self, data):
        super().__init__(data)
        self.ventas = PasadoYReal(data.get("ventas_pasadas"), data.get("ventas_reales"))

    def to_dict(self):
        datos = super().to_dict()
        datos.update({
            "ventas_pasadas": self.ventas.pasado.lista(),
            "ventas_reales": self.ventas.real.lista(),
        })
        return datos

    # -- el % de costo de una unidad se aplica sobre sus propias ventas --

    def base_ventas_pasadas(self):
        return self.ventas.pasado

    def base_ventas_reales(self):
        return self.ventas.real

    def base_ventas_proyectadas(self, proyector):
        return proyector.ventas(self)

    # ------------------------------ ventas ------------------------------

    def ventas_total(self):
        return self.ventas.pasado.total()

    def calcular_porcentaje_costo_sobre_ventas(self):
        ventas = self.ventas_total()
        if ventas == 0:
            return 0
        return self.costo_total() * 100 / ventas

    def __repr__(self):
        return f"Unidad(nombre='{self.nombre}')"
