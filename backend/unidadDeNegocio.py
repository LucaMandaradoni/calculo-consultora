class UnidadDeNegocio:
    def __init__(self, data):
        self.nombre = data.get("nombre")
        self.id = data.get("id")
        self.ventas_pasadas = data.get("ventas_pasadas", [0]*12)

        self.costos = data.get("costos", [0]*12)

        self.modo_costos = data.get("modo_costos", "manual")
        self.porcentaje_costo = data.get("porcentaje_costo", 0)


        self.ventas_reales = data.get("ventas_reales", [0]*12)
        # costos reales del año en curso (se cargan mes a mes)
        self.costos_reales = data.get("costos_reales", [0]*12)
        self.crecimiento = data.get("crecimiento", 0)


    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "ventas_pasadas": self.ventas_pasadas,

            "costos": self.costos,
            "modo_costos": self.modo_costos,
            "porcentaje_costo": self.porcentaje_costo,

            "ventas_reales": self.ventas_reales,
            "costos_reales": self.costos_reales,
            "crecimiento": self.crecimiento
        }



    def obtener_costos(self):

        if self.modo_costos == "manual":
            return self.costos

        return [
            venta * self.porcentaje_costo / 100
            for venta in self.ventas_pasadas
        ]

    def usar_costos_manual(self):
        self.modo_costos = "manual"

    def usar_costos_porcentaje(self, porcentaje):
        self.modo_costos = "porcentaje"
        self.porcentaje_costo = porcentaje    


    def costo_total(self):
        return sum(self.costos)


    def ventas_total(self):
        return sum(self.ventas_pasadas)


    def calcular_porcentaje_costo_sobre_ventas(self):
        ventas = self.ventas_total()
        if ventas == 0:
            return 0
        return self.costo_total() * 100 / ventas
    
    
    def __repr__(self):
        return f"Unidad(nombre='{self.nombre}')"
    
    def nombre_de_tabla(self):
        return "Unidad de Negocio"

    