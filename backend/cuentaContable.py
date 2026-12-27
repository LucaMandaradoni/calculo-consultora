from backend.item_empresa import ItemIdentificable
from backend.serie_mensual import CampoSerie
from helpers.calendario import MES_NOVIEMBRE


class CuentaContable(ItemIdentificable):
    """Gasto de la estructura: no depende de las ventas, se paga todos los meses."""

    ETIQUETA = "Cuenta Contable"
    TIPO = "cuenta"

    gastos_mes_a_mes = CampoSerie()
    gastos_reales = CampoSerie()

    def __init__(self, data):
        super().__init__(data)
        self.gastos_mes_a_mes = data.get("gastos_mensuales")
        # gastos reales del año en curso (se cargan mes a mes)
        self.gastos_reales = data.get("gastos_reales")

    def to_dict(self):
        datos = super().to_dict()
        datos.update({
            "gastos_mensuales": self.gastos_mes_a_mes.lista(),
            "gastos_reales": self.gastos_reales.lista(),
        })
        return datos

    def total_anual(self):
        return self.gastos_mes_a_mes.total()

    def gasto_mes(self, mes_indice):
        return self.gastos_mes_a_mes[mes_indice]

    def gasto_mes_noviembre(self):
        """Base de la proyeccion de gastos: el ultimo mes representativo del año."""
        return self.gastos_mes_a_mes[MES_NOVIEMBRE]

    def __repr__(self):
        return f"CuentaContable(nombre='{self.nombre}', total={self.total_anual()})"
