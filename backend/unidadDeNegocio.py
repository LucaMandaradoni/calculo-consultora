class UnidadDeNegocio:
    def __init__(self, data):
        self.nombre = data.get("nombre")
        self.id = data.get("id")
        self.ventas_pasadas = data.get("ventas_pasadas", [0]*12)
        self.costos = data.get("costos", [0]*12)
        self.ventas_reales = data.get("ventas_reales", [0]*12)


    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "ventas_pasadas": self.ventas_pasadas,
            "costos": self.costos,
            "ventas_reales": self.ventas_reales
        }

    def calcular_porcentaje_costo_sobre_ventas(self):
        return self.costo_total() * 100 / self.ventas_total()


    def costo_total(self):
        return sum(self.costos)


    def ventas_total(self):
        return sum(self.ventas_pasadas)



    def __repr__(self):
        return f"Unidad(nombre='{self.nombre}')"
    
    def nombre_de_tabla(self):
        return "Unidad de Negocio"