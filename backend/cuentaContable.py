# gastos de la estructura

class CuentaContable:
    def __init__(self, data):
        self.nombre = data.get("nombre", "Sin Nombre")
        self.gastos_mes_a_mes = data.get("gastos_mensuales", [0] * 12)
        # gastos reales del año en curso (se cargan mes a mes)
        self.gastos_reales = data.get("gastos_reales", [0] * 12)
        self.id = data.get("id")

    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "gastos_mensuales": self.gastos_mes_a_mes,
            "gastos_reales": self.gastos_reales
        }

    def total_anual(self):
        return sum(self.gastos_mes_a_mes)

    def gasto_mes(self, mes_indice):
        return self.gastos_mes_a_mes[mes_indice]
    
    def gasto_mes_noviembre(self):
        return self.gastos_mes_a_mes[10]

    def cambiarse_nombre(self, nuevo):
        self.nombre = nuevo

    def __repr__(self):
        return f"CuentaContable(nombre='{self.nombre}', total={self.total_anual()})"
    

    def nombre_de_tabla(self):
        return "Cuenta Contable"
    