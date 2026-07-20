import datetime

from backend.unidadDeNegocio import UnidadDeNegocio
from backend.rubro import Rubro
from backend.cuentaContable import CuentaContable
from backend.componenteCosto import ComponenteCosto
from helpers.helper import*

valor_usd = 0


class Empresa:
    def __init__(self, data):
        self.nombre = data["nombre"]
        self.margen = data["margen"]
        self.rent_neta_deseada_mensual = data["rent_neta_deseada_mensual"]
        self.id = data["id"]


        self.proyeccion = {
            "ventas_mensuales": 0,
            "ventas_anuales":   0,
            "ventas_usd":       0,
            "gasto_anual":      0,
            "rent_bruta":       0
        }

        # Parametros de proyeccion (compartidos por toda la empresa)
        # inflaciones_mensuales: inflacion de cada mes del año proyectado (Ene..Dic)
        # inflacion_dic_anterior: inflacion de diciembre del año anterior (arranca enero)
        self.inflaciones_mensuales = data.get("inflaciones_mensuales", [0.0] * 12)
        self.inflacion_dic_anterior = data.get("inflacion_dic_anterior", 0.0)
        # Inflacion REAL mes a mes (Presupuesto Real). None = todavia no cargada:
        # en ese caso se usa la proyectada. Cuando se carga, "pisa" a la proyectada.
        self.inflaciones_mensuales_reales = data.get("inflaciones_mensuales_reales", [None] * 12)
        self.inflacion_dic_anterior_real = data.get("inflacion_dic_anterior_real", None)
        self.modo_inflacion_rubro = data.get("modo_inflacion_rubro", "calculada")
        self.inflacion_rubro_manual = data.get("inflacion_rubro_manual", 0.0)
        self.cotizacion_dolar = data.get("cotizacion_dolar", 0.0)
        self.moneda_ganancia = data.get("moneda_ganancia", "USD")

        # Gasto mensual: "auto" -> se calcula con noviembre del año pasado;
        # "manual" -> el usuario carga el valor que quiera en gasto_mensual_manual.
        self.modo_gasto_mensual = data.get("modo_gasto_mensual", "auto")
        self.gasto_mensual_manual = data.get("gasto_mensual_manual", 0.0)

        # Calendario de la empresa:
        # anio_base = año que representan las columnas "reales" (ventas/costos/gastos reales).
        # anio_base - 1 = año de ventas_pasadas / costos / gastos_mes_a_mes.
        self.anio_base = data.get("anio_base", datetime.date.today().year)
        # historial: lista de fotos inmutables de años ya cerrados ({"anio": int, ...empresa...}).
        self.historial = data.get("historial", [])

        self.unidades = [UnidadDeNegocio(u) for u in data.get("unidades_de_negocio", [])]
        self.rubros = [Rubro(r) for r in data.get("rubros", [])]
        self.cuentas_contables = [CuentaContable(c) for c in data.get("cuentas_contables", [])]
        # Componentes de costo: entradas extra de la tabla de costos que no son
        # unidades de negocio. Necesitan una referencia a la empresa para el modo %.
        self.componentes_costo = [ComponenteCosto(c) for c in data.get("componentes_costo", [])]
        for comp in self.componentes_costo:
            comp._empresa = self


        self.calcular_proyeccion()



    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "margen": self.margen,
            "rent_neta_deseada_mensual": self.rent_neta_deseada_mensual,
            "inflaciones_mensuales": self.inflaciones_mensuales,
            "inflacion_dic_anterior": self.inflacion_dic_anterior,
            "inflaciones_mensuales_reales": self.inflaciones_mensuales_reales,
            "inflacion_dic_anterior_real": self.inflacion_dic_anterior_real,
            "modo_inflacion_rubro": self.modo_inflacion_rubro,
            "inflacion_rubro_manual": self.inflacion_rubro_manual,
            "cotizacion_dolar": self.cotizacion_dolar,
            "moneda_ganancia": self.moneda_ganancia,
            "modo_gasto_mensual": self.modo_gasto_mensual,
            "gasto_mensual_manual": self.gasto_mensual_manual,
            "anio_base": self.anio_base,
            "historial": self.historial,
            # La empresa le pide a sus hijos que se conviertan a dict
            "unidades_de_negocio": [u.to_dict() for u in self.unidades],
            "rubros": [r.to_dict() for r in self.rubros],
            "cuentas_contables": [c.to_dict() for c in self.cuentas_contables],
            "componentes_costo": [c.to_dict() for c in self.componentes_costo],
        }


    def cambiar_margen(self, valor):
        self.margen = valor


    def cambiar_gasto(self, valor):
        self.gasto_mensual_manual = valor

    def cambiar_modo_gasto(self, modo):
        # modo: "auto" | "manual"
        if modo in ("auto", "manual"):
            self.modo_gasto_mensual = modo

    def cambiar_cotizacion(self, valor):
        self.cotizacion_dolar = valor
    
    def cambiar_renta_deseada(self, valor):
        self.rent_neta_deseada_mensual = valor

    def cambiar_moneda(self, valor):
        self.moneda_ganancia = valor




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

    def agregar_componente_costo(self, nombre, id):
        nuevo = ComponenteCosto({"nombre": nombre, "id": id})
        nuevo._empresa = self
        self.componentes_costo.append(nuevo)
        return nuevo

    def items_costo(self):
        """Todo lo que va como fila en la tabla de costos: unidades + componentes."""
        return self.unidades + self.componentes_costo

    def total_mensual_ventas_pasadas(self):
        totales = [0.0] * 12
        for u in self.unidades:
            vals = u.ventas_pasadas or []
            for m in range(12):
                if m < len(vals):
                    totales[m] += vals[m]
        return totales

    def total_mensual_ventas_reales(self):
        totales = [0.0] * 12
        for u in self.unidades:
            vals = u.ventas_reales or []
            for m in range(12):
                if m < len(vals):
                    totales[m] += vals[m]
        return totales

    def agregar_rubro(self, nombre, id, incidencia):
        nuevo_rubro = Rubro({
            "nombre": nombre,
            "id": id,
            "incidencia": incidencia,
            "elementos": []
        })
        self.rubros.append(nuevo_rubro)
        return nuevo_rubro


    def generar_id(self, lista_item):
        ids = []
        for item in lista_item:
            ids.append(item.id)
        return max(ids) + 1 if ids else 1



    def buscar_item(self, id, lista_items):
        for item in lista_items:
            if item.id == id:
                return item
            
        raise Exception("Item no encontrado")


# -------- ELIMINACIONES --------

    def eliminar_de_coleccion(self, nombre_coleccion, id_item):

        coleccion = getattr(self, nombre_coleccion, None)

        if coleccion is None:
            return False

        cantidad_original = len(coleccion)

        coleccion[:] = [item for item in coleccion
                        if item.id != id_item]
    
        return len(coleccion) < cantidad_original



    def calcular_proyeccion(self):
        
        if self.margen <= 0:
            self.proyeccion["ventas_mensuales"] = [0]*12
            self.proyeccion["ventas_anuales"] = 0
            return
        
        if not self or self.margen <= 0:
            return
        

        
        gasto_anual = self.gasto_mensual() * 12.5

        if self.moneda_ganancia == "ARS":
            renta_anual_deseada = self.rent_neta_deseada_mensual
        else:  # USD
            renta_anual_deseada = self.rent_neta_deseada_mensual * self.cotizacion_dolar

        

        rent_bruta_anual_necesaria = gasto_anual + renta_anual_deseada

        margen_decimal = self.margen
        if margen_decimal > 1:
            margen_decimal /= 100


        costo_anual = rent_bruta_anual_necesaria * (1.0 / margen_decimal)


        venta_anual_objetivo = costo_anual + rent_bruta_anual_necesaria
        venta_mensual_objetivo = venta_anual_objetivo / 12



        self.proyeccion["ventas_mensuales"] = [venta_mensual_objetivo]*12
        self.proyeccion["ventas_anuales"] = venta_anual_objetivo
        self.proyeccion["ventas_usd"] = venta_anual_objetivo / self.cotizacion_dolar if self.cotizacion_dolar else 0
        self.proyeccion["gasto_anual"] = gasto_anual
        self.proyeccion["rent_bruta"] = rent_bruta_anual_necesaria
        
        

    @staticmethod
    def _a_fraccion(valor):
        """Normaliza un porcentaje a fraccion. Acepta 10 (=10%) o 0.10 indistintamente."""
        return valor / 100 if valor >= 1 else valor

    def inflacion_rubro_efectiva(self):
        """
        Inflacion del rubro a aplicar en la proyeccion, como fraccion.
        Segun el modo elegido por el usuario: calculada (suma de rubros) o manual.
        """
        if self.modo_inflacion_rubro == "manual":
            return self._a_fraccion(self.inflacion_rubro_manual)
        return self._a_fraccion(self.calcular_inflacion_del_rubro())

    def inflaciones_mensuales_normalizadas(self):
        """Inflacion de cada mes del año proyectado (Ene..Dic), como fraccion."""
        inflaciones = self.inflaciones_mensuales or [0.0] * 12
        return [
            self._a_fraccion(inflaciones[i]) if i < len(inflaciones) else 0.0
            for i in range(12)
        ]

    def inflaciones_para_ventas(self):
        """
        Inflacion que aplica a cada mes proyectado de VENTAS/COSTOS (Ene..Dic).
        Cada mes usa la inflacion del mes INMEDIATAMENTE ANTERIOR: enero arranca
        con diciembre del año anterior, febrero usa enero, ..., diciembre usa noviembre.
        """
        infl = self.inflaciones_mensuales_normalizadas()        # Ene..Dic
        dic_anterior = self._a_fraccion(self.inflacion_dic_anterior)
        return [dic_anterior] + infl[0:11]                       # [Dic-ant, Ene..Nov]

    def _factor_acumulado(self, mensuales_normalizadas):
        factores = []
        acumulado = 1.0
        for mensual in mensuales_normalizadas:
            acumulado *= (1 + mensual)
            factores.append(acumulado)
        return factores

    def factor_inflacion_acumulada(self):
        """
        Factor de inflacion mensual COMPUESTO (acumulado), un valor por mes.
        Solo lo usan los GASTOS: arrancan en Enero y acumulan hasta cada mes.
        factor[k] = factor[k-1] * (1 + infl[k]).
        Replica la fila de 'inflacion acumulada' del Excel (3.0, 3.09, 3.2136, ...).
        """
        return self._factor_acumulado(self.inflaciones_mensuales_normalizadas())

    def proyectar_serie(self, base, crecimiento, aplicar_rubro=True, inflaciones=None):
        """
        Nucleo de proyeccion mes a mes para VENTAS y COSTOS.
        La inflacion mensual se aplica POR MES (independiente, NO acumulada),
            proyeccion[mes] = base[mes] * (1+crecimiento) * (1+inflacion_rubro) * (1+inflacion_mes_anterior)
        `inflaciones` permite proyectar con otra serie mensual (p. ej. la REAL).
        """
        base = (base or [0.0] * 12)[:]
        normalizar_largo_12(base)

        rubro = self.inflacion_rubro_efectiva() if aplicar_rubro else 0.0
        crec = self._a_fraccion(crecimiento)
        if inflaciones is None:
            inflaciones = self.inflaciones_para_ventas()

        proyectada = []
        for i in range(12):
            valor = base[i] * (1 + rubro) * (1 + crec) * (1 + inflaciones[i])

            proyectada.append(round(valor, 2))
        return proyectada

    def proyectar_ventas(self, unidad):
        return self.proyectar_serie(unidad.ventas_pasadas, unidad.crecimiento)

    def proyectar_costos(self, item):
        return self.proyectar_serie(item.obtener_costos(), getattr(item, "crecimiento", 0))

    def proyectar_gastos(self, cuenta):
        """
        Gastos proyectados: el gasto de noviembre se infla mes a mes con la
        inflacion acumulada (sin crecimiento ni inflacion del rubro).
        """
        base_mensual = cuenta.gasto_mes_noviembre()
        factores = self.factor_inflacion_acumulada()
        return [round(base_mensual * f, 2) for f in factores]

    # ---- Inflacion REAL efectiva (Presupuesto Real): real donde se cargo, si no la proyectada ----

    def inflaciones_mensuales_reales_efectivas(self):
        """Valor (en %) de cada mes: el real si esta cargado, si no el proyectado."""
        reales = self.inflaciones_mensuales_reales or [None] * 12
        proy = self.inflaciones_mensuales or [0.0] * 12
        efectivas = []
        for i in range(12):
            r = reales[i] if i < len(reales) else None
            p = proy[i] if i < len(proy) else 0.0
            efectivas.append(r if r is not None else p)
        return efectivas

    def _dic_anterior_real_efectivo(self):
        return (self.inflacion_dic_anterior_real
                if self.inflacion_dic_anterior_real is not None
                else self.inflacion_dic_anterior)

    def inflaciones_para_ventas_reales(self):
        infl = [self._a_fraccion(v) for v in self.inflaciones_mensuales_reales_efectivas()]
        dic_anterior = self._a_fraccion(self._dic_anterior_real_efectivo())
        return [dic_anterior] + infl[0:11]

    def factor_inflacion_acumulada_real(self):
        return self._factor_acumulado(
            [self._a_fraccion(v) for v in self.inflaciones_mensuales_reales_efectivas()]
        )

    def proyectar_ventas_real(self, unidad):
        return self.proyectar_serie(unidad.ventas_pasadas, unidad.crecimiento,
                                    inflaciones=self.inflaciones_para_ventas_reales())

    def proyectar_costos_real(self, item):
        return self.proyectar_serie(item.obtener_costos(), getattr(item, "crecimiento", 0),
                                    inflaciones=self.inflaciones_para_ventas_reales())

    def proyectar_gastos_real(self, cuenta):
        base_mensual = cuenta.gasto_mes_noviembre()
        factores = self.factor_inflacion_acumulada_real()
        return [round(base_mensual * f, 2) for f in factores]

    def calcular_venta_proyectada_mes_por_mes(self, unidad, inflaciones_mes_a_mes=None, crecimiento=None):
        """
        Compatibilidad con llamadores existentes. La inflacion mensual y el
        crecimiento ahora se toman de la empresa / unidad, no de los argumentos.
        """
        return self.proyectar_ventas(unidad)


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

            normalizar_largo_12(gastos)

            for i in range(12):
                totales_por_mes[i] += cuenta.gastos_mes_a_mes[i]
        return totales_por_mes

    def gasto_mensual_automatico(self):
        """Gasto mensual derivado: total de gastos de noviembre del año pasado."""
        return (self.total_gastos_fijos())[10]

    def gasto_mensual(self):
        if getattr(self, "modo_gasto_mensual", "auto") == "manual":
            return self.gasto_mensual_manual
        return self.gasto_mensual_automatico()


    def total_anio_pasado(self):
        # return self.unidades.ventas_total()
        return sum(u.ventas_total() for u in self.unidades)


    # -------- CIERRE DE AÑO / HISTORIAL --------

    def snapshot_anual(self):
        """
        Foto inmutable del año en curso (anio_base): todo el estado economico
        excepto el propio historial (para no anidarlo recursivamente).
        Se reconstruye luego con Empresa(snapshot) para renderizar solo lectura.
        """
        d = self.to_dict()
        d.pop("historial", None)
        d["anio"] = self.anio_base
        return d

    def cerrar_anio(self):
        """
        Cierra el ejercicio anio_base: guarda la foto en el historial, mueve los
        datos reales a "año pasado", deja los reales en blanco y avanza un año.
        Cierra UN año por llamada.
        """
        self.historial.append(self.snapshot_anual())

        for u in self.unidades:
            u.ventas_pasadas = (u.ventas_reales or [0] * 12)[:]
            u.ventas_reales = [0] * 12
            # Los costos reales heredados son numeros absolutos: forzamos modo manual
            # para que obtener_costos() los devuelva tal cual (sin recalcular por %).
            u.costos = (getattr(u, "costos_reales", None) or [0] * 12)[:]
            u.modo_costos = "manual"
            u.costos_reales = [0] * 12

        for comp in self.componentes_costo:
            comp.costos = (getattr(comp, "costos_reales", None) or [0] * 12)[:]
            comp.modo_costos = "manual"
            comp.costos_reales = [0] * 12

        for c in self.cuentas_contables:
            c.gastos_mes_a_mes = (getattr(c, "gastos_reales", None) or [0] * 12)[:]
            c.gastos_reales = [0] * 12

        # La inflacion de diciembre del año cerrado es la semilla de enero del nuevo.
        inflaciones = self.inflaciones_mensuales or [0.0] * 12
        if len(inflaciones) >= 12:
            self.inflacion_dic_anterior = inflaciones[11]

        # El año nuevo arranca sin inflacion real cargada.
        self.inflaciones_mensuales_reales = [None] * 12
        self.inflacion_dic_anterior_real = None

        self.anio_base += 1
        self.calcular_proyeccion()

    def cambiarse_nombre(self, nuevo):
        self.nombre = nuevo



        pass

    def __repr__(self):
        return f"Empresa(id={self.id}, nombre='{self.nombre}', unidades={len(self.unidades)})"


