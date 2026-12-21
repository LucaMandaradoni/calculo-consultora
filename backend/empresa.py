from backend.coleccion import buscar_por_id, quitar_por_id, siguiente_id
from backend.componenteCosto import ComponenteCosto
from backend.cuentaContable import CuentaContable
from backend.escenario_inflacion import EscenarioInflacion, a_fraccion
from backend.escenario_simulado import EscenarioSimulado
from backend.indicadores import DIAS_VENTA_POR_DEFECTO
from backend.item_empresa import ItemIdentificable
from backend.rubro import Rubro
from backend.serie_mensual import SerieMensual
from backend.unidadDeNegocio import UnidadDeNegocio
from helpers.calendario import MES_DICIEMBRE, MES_NOVIEMBRE, MESES_DEL_ANIO, anio_actual

#: Meses de gasto que se presupuestan por año (12 + medio aguinaldo).
MESES_DE_GASTO_ANUAL = 12.5

MODO_GASTO_AUTO = "auto"
MODO_GASTO_MANUAL = "manual"

MODO_INFLACION_CALCULADA = "calculada"
MODO_INFLACION_MANUAL = "manual"
#: La inflacion del rubro la carga la consultora en su planilla (ver
#: backend/datos_externos.py); la empresa elige de que rubro de actividad es.
MODO_INFLACION_CONSULTORA = "consultora"


class Empresa(ItemIdentificable):

    ETIQUETA = "Empresa"

    def __init__(self, data):
        super().__init__(data)
        self.margen = data["margen"]
        self.rent_neta_deseada_mensual = data["rent_neta_deseada_mensual"]

        self.proyeccion = {
            "ventas_mensuales": 0,
            "ventas_anuales":   0,
            "ventas_usd":       0,
            "gasto_anual":      0,
            "rent_bruta":       0,
        }

        # Parametros de proyeccion (compartidos por toda la empresa).
        # inflaciones_mensuales: inflacion de cada mes del año proyectado (Ene..Dic)
        # inflacion_dic_anterior: inflacion de diciembre del año anterior (arranca enero)
        self.inflaciones_mensuales = data.get("inflaciones_mensuales", [0.0] * MESES_DEL_ANIO)
        self.inflacion_dic_anterior = data.get("inflacion_dic_anterior", 0.0)
        # Inflacion REAL mes a mes (Presupuesto Real). None = todavia no cargada:
        # en ese caso se usa la proyectada. Cuando se carga, "pisa" a la proyectada.
        self.inflaciones_mensuales_reales = data.get(
            "inflaciones_mensuales_reales", [None] * MESES_DEL_ANIO)
        self.inflacion_dic_anterior_real = data.get("inflacion_dic_anterior_real", None)
        self.modo_inflacion_rubro = data.get("modo_inflacion_rubro", MODO_INFLACION_CALCULADA)
        self.inflacion_rubro_manual = data.get("inflacion_rubro_manual", 0.0)
        self.rubro_actividad = data.get("rubro_actividad", "")
        # Ultimo valor que trajo la planilla de la consultora para ese rubro: se
        # guarda para que la proyeccion de igual aunque no haya internet.
        self.inflacion_rubro_consultora = data.get("inflacion_rubro_consultora", 0.0)
        self.anio_inflacion_rubro_consultora = data.get("anio_inflacion_rubro_consultora", "")
        self.cotizacion_dolar = data.get("cotizacion_dolar", 0.0)
        # False = se usa el dolar blue que se trae solo al abrir la app; True = el
        # cliente desbloqueo el candado y carga su propia cotizacion (no se pisa).
        self.dolar_propio = data.get("dolar_propio", False)
        # Ultimo dolar blue traido de afuera (None si nunca se pudo traer). No se
        # guarda: lo pone `datos_externos.aplicar`. Sirve para volver al automatico.
        self.dolar_automatico = None
        # Que valores vinieron de afuera (IPC, dolar, rubro) y de que fuente. No se
        # guarda: lo arma `datos_externos.aplicar` cada vez que abre la app.
        self.origen_externo = {}
        self.edicion_externa_permitida = False
        self.moneda_ganancia = data.get("moneda_ganancia", "USD")

        # Gasto mensual: "auto" -> se calcula con noviembre del año pasado;
        # "manual" -> el usuario carga el valor que quiera en gasto_mensual_manual.
        self.modo_gasto_mensual = data.get("modo_gasto_mensual", MODO_GASTO_AUTO)
        self.gasto_mensual_manual = data.get("gasto_mensual_manual", 0.0)

        # Para expresar el punto de equilibrio en el día a día (tablero):
        # cuánto compra en promedio cada cliente (0 = no cargado) y cuántos días
        # por mes se vende.
        self.venta_promedio = data.get("venta_promedio", 0.0)
        self.dias_venta_mes = data.get("dias_venta_mes", DIAS_VENTA_POR_DEFECTO)

        # Calendario de la empresa:
        # anio_base = año que representan las columnas "reales" (ventas/costos/gastos).
        # anio_base - 1 = año de ventas_pasadas / costos / gastos_mes_a_mes.
        self.anio_base = data.get("anio_base", anio_actual())
        # historial: lista de fotos inmutables de años ya cerrados ({"anio": int, ...}).
        self.historial = data.get("historial", [])

        self.unidades = [UnidadDeNegocio(u) for u in data.get("unidades_de_negocio", [])]
        self.rubros = [Rubro(r) for r in data.get("rubros", [])]
        self.cuentas_contables = [CuentaContable(c) for c in data.get("cuentas_contables", [])]
        # Los componentes de costo necesitan la empresa para el modo "% sobre ventas",
        # porque su base son las ventas totales y no las de una unidad.
        self.componentes_costo = [ComponenteCosto(c) for c in data.get("componentes_costo", [])]
        for componente in self.componentes_costo:
            componente._empresa = self
        # Escenarios de simulacion: solo guardan ajustes sobre la proyeccion base.
        self.escenarios = [EscenarioSimulado(e) for e in data.get("escenarios", [])]

        self.calcular_proyeccion()

    def to_dict(self):
        datos = super().to_dict()
        datos.update({
            "margen": self.margen,
            "rent_neta_deseada_mensual": self.rent_neta_deseada_mensual,
            "inflaciones_mensuales": self.inflaciones_mensuales,
            "inflacion_dic_anterior": self.inflacion_dic_anterior,
            "inflaciones_mensuales_reales": self.inflaciones_mensuales_reales,
            "inflacion_dic_anterior_real": self.inflacion_dic_anterior_real,
            "modo_inflacion_rubro": self.modo_inflacion_rubro,
            "inflacion_rubro_manual": self.inflacion_rubro_manual,
            "rubro_actividad": self.rubro_actividad,
            "inflacion_rubro_consultora": self.inflacion_rubro_consultora,
            "anio_inflacion_rubro_consultora": self.anio_inflacion_rubro_consultora,
            "cotizacion_dolar": self.cotizacion_dolar,
            "dolar_propio": self.dolar_propio,
            "moneda_ganancia": self.moneda_ganancia,
            "modo_gasto_mensual": self.modo_gasto_mensual,
            "gasto_mensual_manual": self.gasto_mensual_manual,
            "venta_promedio": self.venta_promedio,
            "dias_venta_mes": self.dias_venta_mes,
            "anio_base": self.anio_base,
            "historial": self.historial,
            # La empresa le pide a sus hijos que se conviertan a dict
            "unidades_de_negocio": [u.to_dict() for u in self.unidades],
            "rubros": [r.to_dict() for r in self.rubros],
            "cuentas_contables": [c.to_dict() for c in self.cuentas_contables],
            "componentes_costo": [c.to_dict() for c in self.componentes_costo],
            "escenarios": [e.to_dict() for e in self.escenarios],
        })
        return datos

    # ------------------------------ parametros ------------------------------

    def cambiar_margen(self, valor):
        self.margen = valor

    def cambiar_gasto(self, valor):
        self.gasto_mensual_manual = valor

    def cambiar_modo_gasto(self, modo):
        if modo in (MODO_GASTO_AUTO, MODO_GASTO_MANUAL):
            self.modo_gasto_mensual = modo

    def cambiar_venta_promedio(self, valor):
        self.venta_promedio = max(0.0, float(valor))

    def cambiar_dias_venta_mes(self, dias):
        self.dias_venta_mes = min(31, max(1, int(dias)))

    def cambiar_cotizacion(self, valor):
        self.cotizacion_dolar = valor

    def usar_dolar_propio(self, propio):
        """
        Candado del dolar: True deja cargar una cotizacion propia (la que ya
        estaba queda como punto de partida); False vuelve al dolar blue traido
        de afuera, si alguna vez se pudo traer.
        """
        self.dolar_propio = bool(propio)
        if not self.dolar_propio and self.dolar_automatico is not None:
            self.cotizacion_dolar = self.dolar_automatico

    def cambiar_renta_deseada(self, valor):
        self.rent_neta_deseada_mensual = valor

    def cambiar_moneda(self, valor):
        self.moneda_ganancia = valor

    def cambiar_modo_inflacion_rubro(self, modo):
        self.modo_inflacion_rubro = modo

    def elegir_rubro_consultora(self, rubro):
        self.modo_inflacion_rubro = MODO_INFLACION_CONSULTORA
        self.rubro_actividad = rubro

    def es_externo(self, clave):
        """True si el valor `clave` vino de afuera y el usuario no lo puede editar."""
        if clave == "dolar" and self.dolar_propio:
            return False
        return clave in self.origen_externo and not self.edicion_externa_permitida

    def cambiar_inflacion_rubro_manual(self, valor):
        self.inflacion_rubro_manual = valor

    # -------------------------------- alta ---------------------------------

    def agregar_unidad(self, nombre, id, ventas_pasadas, costos, ventas_reales):
        nueva_unidad = UnidadDeNegocio({
            "nombre": nombre,
            "id": id,
            "ventas_pasadas": ventas_pasadas,
            "costos": costos,
            "ventas_reales": ventas_reales,
        })
        self.unidades.append(nueva_unidad)
        return nueva_unidad

    def agregar_cuenta_contable(self, nombre, id, gastos_pasados):
        nueva_cuenta = CuentaContable({
            "nombre": nombre,
            "id": id,
            "gastos_mensuales": gastos_pasados,
        })
        self.cuentas_contables.append(nueva_cuenta)
        return nueva_cuenta

    def agregar_componente_costo(self, nombre, id):
        nuevo = ComponenteCosto({"nombre": nombre, "id": id})
        nuevo._empresa = self
        self.componentes_costo.append(nuevo)
        return nuevo

    def agregar_rubro(self, nombre, id, incidencia):
        nuevo_rubro = Rubro({
            "nombre": nombre,
            "id": id,
            "incidencia": incidencia,
            "elementos": [],
        })
        self.rubros.append(nuevo_rubro)
        return nuevo_rubro

    def agregar_escenario(self, nombre, ajustes=None):
        nuevo = EscenarioSimulado({
            "nombre": nombre,
            "id": self.generar_id(self.escenarios),
            "ajustes": [a.to_dict() for a in (ajustes or [])],
        })
        self.escenarios.append(nuevo)
        return nuevo

    # ----------------------------- colecciones -----------------------------

    def items_costo(self):
        """Todo lo que va como fila en la tabla de costos: unidades + componentes."""
        return self.unidades + self.componentes_costo

    def coleccion_de_costo(self, item):
        """Lista donde vive una fila de la tabla de costos.

        Unidades y componentes numeran sus ids por separado (ambos empiezan en 1),
        asi que buscar por id en `items_costo()` confunde una unidad con un
        componente. Se decide por identidad del objeto.
        """
        if any(u is item for u in self.unidades):
            return self.unidades
        return self.componentes_costo

    def generar_id(self, lista_item):
        return siguiente_id(lista_item)

    def buscar_item(self, id, lista_items):
        return buscar_por_id(lista_items, id)

    def eliminar_de_coleccion(self, nombre_coleccion, id_item):
        coleccion = getattr(self, nombre_coleccion, None)
        if coleccion is None:
            return False
        return quitar_por_id(coleccion, id_item)

    # ------------------------------- totales -------------------------------

    def total_mensual_ventas_pasadas(self):
        return SerieMensual.sumatoria(self.unidades, lambda u: u.ventas_pasadas)

    def total_mensual_ventas_reales(self):
        return SerieMensual.sumatoria(self.unidades, lambda u: u.ventas_reales)

    def total_gastos_fijos(self):
        return SerieMensual.sumatoria(self.cuentas_contables, lambda c: c.gastos_mes_a_mes)

    def total_anio_pasado(self):
        return sum(u.ventas_total() for u in self.unidades)

    def gasto_mensual_automatico(self):
        """Gasto mensual derivado: total de gastos de noviembre del año pasado."""
        return self.total_gastos_fijos()[MES_NOVIEMBRE]

    def gasto_mensual(self):
        if self.modo_gasto_mensual == MODO_GASTO_MANUAL:
            return self.gasto_mensual_manual
        return self.gasto_mensual_automatico()

    # ------------------------------ inflacion ------------------------------

    def calcular_inflacion_del_rubro(self):
        return sum(r.calcular_inflacion() for r in self.rubros)

    def inflacion_rubro_efectiva(self):
        """
        Inflacion del rubro a aplicar en la proyeccion, como fraccion, segun el
        modo elegido: calculada (suma de rubros), manual o la de la consultora.
        """
        if self.modo_inflacion_rubro == MODO_INFLACION_MANUAL:
            return a_fraccion(self.inflacion_rubro_manual)
        if self.modo_inflacion_rubro == MODO_INFLACION_CONSULTORA:
            return a_fraccion(self.inflacion_rubro_consultora)
        return a_fraccion(self.calcular_inflacion_del_rubro())

    def inflaciones_mensuales_reales_efectivas(self):
        """Valor (en %) de cada mes: el real si esta cargado, si no el proyectado."""
        reales = self.inflaciones_mensuales_reales or [None] * MESES_DEL_ANIO
        proyectadas = [0.0] * MESES_DEL_ANIO
        efectivas = []
        for mes in range(MESES_DEL_ANIO):
            real = reales[mes] if mes < len(reales) else None
            ##proyectada = proyectadas[mes] if mes < len(proyectadas) else 0.0
            proyectada = proyectadas[mes]
            efectivas.append(real if real is not None else proyectada)
        return efectivas

    def dic_anterior_real_efectivo(self):
        if self.inflacion_dic_anterior_real is not None:
            return self.inflacion_dic_anterior_real
        return self.inflacion_dic_anterior

    def escenario_proyectado(self):
        return EscenarioInflacion.proyectado(self)

    def escenario_real(self):
        return EscenarioInflacion.real(self)

    def _escenario(self, escenario):
        return escenario if escenario is not None else self.escenario_proyectado()

    # ------------------------------ proyeccion ------------------------------

    def proyectar_serie(self, base, crecimiento, escenario=None, aplicar_rubro=True):
        """
        Nucleo de proyeccion mes a mes para VENTAS y COSTOS. La inflacion se
        aplica POR MES (independiente, NO acumulada):

            proyeccion[mes] = base[mes]
                              * (1 + inflacion_rubro)
                              * (1 + crecimiento)
                              * (1 + inflacion_del_mes_anterior)
        """
        base = SerieMensual.desde(base)
        inflaciones = self._escenario(escenario).para_ventas()
        rubro = self.inflacion_rubro_efectiva() if aplicar_rubro else 0.0
        crecimiento = a_fraccion(crecimiento)

        return SerieMensual([
            base[mes] * (1 + rubro) * (1 + crecimiento) * (1 + inflaciones[mes])
            for mes in range(MESES_DEL_ANIO)
        ]).redondeada(2)

    def proyectar_ventas(self, unidad, escenario=None):
        return self.proyectar_serie(unidad.ventas_pasadas, unidad.crecimiento, escenario)

    def total_ventas_proyectadas(self, escenario=None):
        """Suma mes a mes de las ventas proyectadas de todas las unidades."""
        return SerieMensual.sumatoria(self.unidades, lambda u: self.proyectar_ventas(u, escenario))

    def proyectar_costos(self, item, escenario=None):
        """
        Costo proyectado de un item, según el modo de su costo del año pasado:

        - «% sobre ventas»: el costo del mes es ese % de la venta proyectada de
          ese mes. Igual que en la planilla: una UNIDAD usa SUS PROPIAS ventas
          proyectadas; un COMPONENTE (sin ventas propias) usa la venta total.
          La venta proyectada ya trae la inflación y el crecimiento, así que el
          costo NO se vuelve a inflar.
        - «mes a mes»: el costo del año pasado se proyecta igual que una venta
          (inflación mensual + del rubro + crecimiento de la unidad).
        """
        if item.costo_base.es_porcentual():
            proyectadas = item.base_ventas_proyectadas(self, escenario)
            return proyectadas.porcentaje_de(item.porcentaje_costo).redondeada(2)
        return self.proyectar_serie(
            item.obtener_costos(), getattr(item, "crecimiento", 0), escenario)

    def proyectar_gastos(self, cuenta, escenario=None):
        """
        Gastos proyectados: el gasto de noviembre se infla mes a mes con la
        inflacion acumulada (sin crecimiento ni inflacion del rubro).
        """
        factores = self._escenario(escenario).factores_acumulados()
        return factores.escalada(cuenta.gasto_mes_noviembre()).redondeada(2)

    def calcular_proyeccion(self):
        """Objetivo de venta que hace falta para cubrir gastos y la renta deseada."""
        if self.margen <= 0:
            self.proyeccion["ventas_mensuales"] = [0] * MESES_DEL_ANIO
            self.proyeccion["ventas_anuales"] = 0
            return

        gasto_anual = self.gasto_mensual() * MESES_DE_GASTO_ANUAL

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
        venta_mensual_objetivo = venta_anual_objetivo / MESES_DEL_ANIO

        self.proyeccion["ventas_mensuales"] = [venta_mensual_objetivo] * MESES_DEL_ANIO
        self.proyeccion["ventas_anuales"] = venta_anual_objetivo
        self.proyeccion["ventas_usd"] = (
            venta_anual_objetivo / self.cotizacion_dolar if self.cotizacion_dolar else 0)
        self.proyeccion["gasto_anual"] = gasto_anual
        self.proyeccion["rent_bruta"] = rent_bruta_anual_necesaria

    # ------------------------- cierre de año / historial -------------------------

    def snapshot_anual(self):
        """
        Foto inmutable del año en curso (anio_base): todo el estado economico
        excepto el propio historial (para no anidarlo recursivamente).
        Se reconstruye luego con Empresa(snapshot) para renderizar solo lectura.
        """
        datos = self.to_dict()
        datos.pop("historial", None)
        # Los escenarios son herramientas de trabajo, no datos del año cerrado:
        # siguen vivos en la empresa y se aplican sobre el año nuevo.
        datos.pop("escenarios", None)
        datos["anio"] = self.anio_base
        return datos

    def cerrar_anio(self):
        """
        Cierra el ejercicio anio_base: guarda la foto en el historial, mueve los
        datos reales a "año pasado", deja los reales en blanco y avanza un año.
        Cierra UN año por llamada.
        """
        self.historial.append(self.snapshot_anual())

        for unidad in self.unidades:
            unidad.ventas_pasadas = unidad.ventas_reales
            unidad.ventas_reales = SerieMensual.cero()
            self._heredar_costos_reales(unidad)

        for componente in self.componentes_costo:
            self._heredar_costos_reales(componente)

        for cuenta in self.cuentas_contables:
            cuenta.gastos_mes_a_mes = cuenta.gastos_reales
            cuenta.gastos_reales = SerieMensual.cero()

        # La inflacion de diciembre del año cerrado es la semilla de enero del nuevo.
        inflaciones = self.inflaciones_mensuales or []
        if len(inflaciones) >= MESES_DEL_ANIO:
            self.inflacion_dic_anterior = inflaciones[MES_DICIEMBRE]

        # El año nuevo arranca sin inflacion real cargada.
        self.inflaciones_mensuales_reales = [None] * MESES_DEL_ANIO
        self.inflacion_dic_anterior_real = None

        self.anio_base += 1
        self.calcular_proyeccion()

    @staticmethod
    def _heredar_costos_reales(item):
        """
        Los costos reales del año que cierra pasan a ser los costos base del
        siguiente. Son numeros absolutos, asi que se fuerza el modo manual para
        que `obtener_costos()` los devuelva tal cual y no los recalcule por %.
        """
        item.costos = item.costos_reales
        item.usar_costos_manual()
        item.costos_reales = SerieMensual.cero()

    def __repr__(self):
        return f"Empresa(id={self.id}, nombre='{self.nombre}', unidades={len(self.unidades)})"
