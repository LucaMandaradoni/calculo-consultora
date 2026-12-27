from backend.item_empresa import ItemIdentificable
from backend.pasado_y_real import PasadoYReal
from helpers.calendario import MES_NOVIEMBRE


class CuentaContable(ItemIdentificable):
    """Gasto de la estructura: no depende de las ventas, se paga todos los meses."""

    ETIQUETA = "Cuenta Contable"
    TIPO = "cuenta"

    def __init__(self, data):
        super().__init__(data)
        self.gastos = PasadoYReal(data.get("gastos_mensuales"), data.get("gastos_reales"))

    def to_dict(self):
        datos = super().to_dict()
        datos.update({
            "gastos_mensuales": self.gastos.pasado.lista(),
            "gastos_reales": self.gastos.real.lista(),
        })
        return datos

    def total_anual(self):
        return self.gastos.pasado.total()

    def gasto_mes_noviembre(self):
        """Base de la proyeccion de gastos: el ultimo mes representativo del año."""
        return self.gastos.pasado[MES_NOVIEMBRE]

    def __repr__(self):
        return f"CuentaContable(nombre='{self.nombre}', total={self.total_anual()})"
