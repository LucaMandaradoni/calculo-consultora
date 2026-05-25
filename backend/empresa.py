

from backend.unidadDeNegocio import UnidadDeNegocio
from backend.rubro import Rubro
from backend.cuentaContable import CuentaContable

valor_usd = 0


class Empresa:
    def __init__(self, data):
        
        self.nombre = data["nombre"]
        self.margen = data["margen"]
        self.rent_neta_deseada_mensual = data["rent_neta_deseada_mensual"]
        self.id = data["id"]

        # self.gasto_mensual = data["gasto_mensual"]        
        # self.dolar_blue = data["dolar_blue"]
        # self.inflacion_del_rubro = data["inflacion_del_rubro"]
        



        self.proyeccion = {
            "ventas_mensuales": 0,
            "ventas_anuales":   0,
            "ventas_usd":       0,
            "gasto_anual":      0,
            "rent_bruta":       0
        }

        self.unidades = [UnidadDeNegocio(u) for u in data.get("unidades_de_negocio", [])]
        self.rubros = [Rubro(r) for r in data.get("rubros", [])]
        self.cuentas_contables = [CuentaContable(c) for c in data.get("cuentas_contables", [])]

        
        self.calcular_proyeccion()



    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "margen": self.margen,
            "rent_neta_deseada_mensual": self.rent_neta_deseada_mensual,
            # La empresa le pide a sus hijos que se conviertan a dict
            "unidades_de_negocio": [u.to_dict() for u in self.unidades],
            "rubros": [r.to_dict() for r in self.rubros],
            "cuentas_contables": [c.to_dict() for c in self.cuentas_contables]
        }


# -------- AGREGAR --------

    def agregar_unidad(self, nombre, id, ventas_pasadas, costos, ventas_reales):
        if costos is None:
            costos = [0] * 12
        nueva_unidad = UnidadDeNegocio({
            "nombre": nombre,
            "id": id,
            "ventas_pasadas": ventas_pasadas,
            "costos": costos,
            "ventas_reales": ventas_reales
        })
        self.unidades.append(nueva_unidad)
        return nueva_unidad


    def agregar_cuenta_contable(self, nombre, id, gastos_pasados):
        if gastos_pasados is None:
            gastos_pasados = [0] * 12
        nueva_cuenta = CuentaContable({
            "nombre": nombre,
            "id": id,
            "gastos_mensuales": gastos_pasados
        })
        self.cuentas_contables.append(nueva_cuenta)
        return nueva_cuenta

    def agregar_rubro(self, nombre, id, incidencia):
        nuevo_rubro = Rubro({
            "nombre": nombre,
            "id": id,
            "incidencia": incidencia,
            "elementos": []
        })
        self.rubros.append(nuevo_rubro)
        return nuevo_rubro


# -------- ELIMINACIONES --------

    def eliminar_de_coleccion(self, nombre_coleccion, id_item):

        coleccion = getattr(self, nombre_coleccion, None)

        if coleccion is None:
            return False

        cantidad_original = len(coleccion)

        coleccion[:] = [item for item in coleccion
                        if item.id != id_item]
    
        return len(coleccion) < cantidad_original


    # def eliminar_unidad(self, id_unidad):
    #     self.unidades = [u for u in self.unidades if u.id != id_unidad]

    # def eliminar_rubro(self, id_rubro):
    #     self.rubros = [r for r in self.rubros if r.id != id_rubro]

    # def eliminar_cuenta_contable(self, id_cuenta):
    #     self.cuentas_contables = [c for c in self.cuentas_contables if c.id != id_cuenta]

# -------- LOGICA DE NEGOCIO --------

    def calcular_proyeccion(self):
        
        if self.margen <= 0:
            self.proyeccion["ventas_mensuales"] = [0]*12
            self.proyeccion["ventas_anuales"] = 0
            return
        
        if not self or self.margen <= 0:
            return
        

        gasto_anual = self.gasto_mensual() * 12.5

        renta_anual_deseada = self.rent_neta_deseada_mensual
        rent_bruta_anual_necesaria = gasto_anual + renta_anual_deseada

        margen_decimal = self.margen
        if margen_decimal > 1:
            margen_decimal /= 100


        costo_anual = rent_bruta_anual_necesaria * (1.0 / margen_decimal)


        venta_anual_objetivo = costo_anual + rent_bruta_anual_necesaria
        venta_mensual_objetivo = venta_anual_objetivo / 12

        # print("ME LLAMARON A PROYECTAR")

        self.proyeccion["ventas_mensuales"] = [venta_mensual_objetivo]*12
        self.proyeccion["ventas_anuales"] = venta_anual_objetivo
        # self.proyeccion["ventas_usd"] = venta_anual_objetivo / self.dolar_blue if self.dolar_blue else 0
        self.proyeccion["gasto_anual"] = gasto_anual
        self.proyeccion["rent_bruta"] = rent_bruta_anual_necesaria
        
        

    def calcular_venta_proyectada_mes_por_mes(self, unidad, inflaciones_mes_a_mes, crecimiento):
        
        ventas_pasadas = unidad.ventas_pasadas or [0] * 12
        ventas_proyectadas = []

        inflacion_rubro = self.calcular_inflacion_del_rubro()

        if inflacion_rubro >= 1:
           inflacion_rubro = inflacion_rubro/100

        if crecimiento >= 1:
            crecimiento = crecimiento/100
            # print("crecimiento ", crecimiento)

        factor_acumulado = 1 + inflacion_rubro

        for i in range(12):
            venta_inflada_rubro = ventas_pasadas[i] * (1 + inflacion_rubro)
            inflacion_del_mes = inflaciones_mes_a_mes[i]
        
            if inflacion_del_mes >= 1:
                inflacion_del_mes = inflacion_del_mes/100
        
            venta_con_inflaciones_aplicadas = venta_inflada_rubro * (1 + inflacion_del_mes)
            venta_proyectada = venta_con_inflaciones_aplicadas * (1 + crecimiento)
            ventas_proyectadas.append(round(venta_proyectada, 2))
        
        return ventas_proyectadas
        

    def buscar_unidad(self, id_unidad):
        for u in self.unidades:
            if u.id == id_unidad:
                return u
        raise Exception("Unidad no encontrada")
        return None


    def calcular_inflacion_del_rubro(self):
        return sum(r.calcular_inflacion() for r in self.rubros)



    def total_gastos_fijos(self):
        totales_por_mes = [0.0] * 12
        for cuenta in self.cuentas_contables:
            
            gastos = cuenta.gastos_mes_a_mes
            if len(gastos) < 12:
                gastos += [0.0] * (12 - len(gastos))

            for i in range(12):
                totales_por_mes[i] += cuenta.gastos_mes_a_mes[i]
        return totales_por_mes

    def gasto_mensual(self):
        return (self.total_gastos_fijos())[10]


    def total_anio_pasado(self):
        # return self.unidades.ventas_total()
        return sum(u.ventas_total() for u in self.unidades)




    def __repr__(self):
        return f"Empresa(id={self.id}, nombre='{self.nombre}', unidades={len(self.unidades)})"


