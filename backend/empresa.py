from copy import deepcopy

from backend import supuestos
from backend.categoria import COSTOS, GASTOS, VENTAS
from backend.coleccion import Coleccion
from backend.componenteCosto import ComponenteCosto
from backend.cuentaContable import CuentaContable
from backend.escenario_inflacion import EscenarioInflacion, a_fraccion
from backend.escenario_simulado import EscenarioSimulado
from backend.indicadores import DIAS_VENTA_POR_DEFECTO
from backend.item_empresa import ItemIdentificable
from backend.proyector import Proyector
from backend.rubro import Rubro
from backend.serie_mensual import SerieMensual
from backend.unidadDeNegocio import UnidadDeNegocio
from helpers.calendario import MES_DICIEMBRE, MES_NOVIEMBRE, MESES_DEL_ANIO, anio_actual

MODO_GASTO_AUTO = "auto"
MODO_GASTO_MANUAL = "manual"

MODO_INFLACION_CALCULADA = "calculada"
MODO_INFLACION_MANUAL = "manual"
#: La inflacion del rubro la carga la consultora en su planilla (ver
#: backend/datos_externos.py); la empresa elige de que rubro de actividad es.
MODO_INFLACION_CONSULTORA = "consultora"


class Empresa(ItemIdentificable):

    ETIQUETA = "Empresa"

    #: True solo en `PlanAnual` (backend/plan_anual.py): el año siguiente en borrador.
    es_plan = False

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
        # anio_base = año de los datos reales (`real` en ventas, costos y gastos).
        # anio_base - 1 = año de los datos pasados (`pasado`).
        self.anio_base = data.get("anio_base", anio_actual())
        # historial: lista de fotos inmutables de años ya cerrados ({"anio": int, ...}).
        self.historial = data.get("historial", [])
        # Lo que se cambio en el plan del año siguiente: {"anio", "supuestos"}, o
        # None si no se empezo. El plan en si se rearma (ver backend/plan_anual.py).
        self.plan_siguiente = data.get("plan_siguiente")

        self.unidades = Coleccion(
            UnidadDeNegocio(u) for u in data.get("unidades_de_negocio", []))
        self.rubros = Coleccion(Rubro(r) for r in data.get("rubros", []))
        self.cuentas_contables = Coleccion(
            CuentaContable(c) for c in data.get("cuentas_contables", []))
        # Los componentes de costo necesitan la empresa para el modo "% sobre ventas",
        # porque su base son las ventas totales y no las de una unidad.
        self.componentes_costo = Coleccion(
            ComponenteCosto(c, self) for c in data.get("componentes_costo", []))
        # El % de cada costo es uno solo, el de «Datos». La foto de un año cerrado
        # (trae "anio") se lee tal como se guardo: sus numeros no cambian mas.
        if "anio" not in data:
            for item in self.items_costo():
                item.costos.unificar_porcentaje_con_datos()
        # Escenarios de simulacion: solo guardan ajustes sobre la proyeccion base.
        self.escenarios = Coleccion(EscenarioSimulado(e) for e in data.get("escenarios", []))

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
            "unidades_de_negocio": self.unidades.to_dict(),
            "rubros": self.rubros.to_dict(),
            "cuentas_contables": self.cuentas_contables.to_dict(),
            "componentes_costo": self.componentes_costo.to_dict(),
            "escenarios": self.escenarios.to_dict(),
        })
        if self.plan_siguiente:
            datos["plan_siguiente"] = self.plan_siguiente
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

    def items_costo(self):
        """Todo lo que va como fila en la tabla de costos: unidades + componentes."""
        return [*self.unidades, *self.componentes_costo]

    # ------------------------------- totales -------------------------------

    def total_mensual_ventas_pasadas(self):
        return SerieMensual.sumatoria(self.unidades, lambda u: u.ventas.pasado)

    def total_mensual_ventas_reales(self):
        return SerieMensual.sumatoria(self.unidades, lambda u: u.ventas.real)

    def total_gastos_fijos(self):
        return SerieMensual.sumatoria(self.cuentas_contables, lambda c: c.gastos.pasado)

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

    # ------------------------------ proyeccion ------------------------------
    # El calculo vive en `Proyector`; estos metodos solo delegan.

    def proyector(self, escenario=None):
        """Proyector de esta empresa con la inflacion `escenario` (la proyectada si es None)."""
        return Proyector(self, escenario)

    def proyectar_ventas(self, unidad, escenario=None):
        return self.proyector(escenario).ventas(unidad)

    def total_ventas_proyectadas(self, escenario=None):
        """Suma mes a mes de las ventas proyectadas de todas las unidades."""
        return self.proyector(escenario).total_ventas()

    def proyectar_costos(self, item, escenario=None):
        return self.proyector(escenario).costos(item)

    def proyectar_gastos(self, cuenta, escenario=None):
        return self.proyector(escenario).gastos(cuenta)

    def calcular_proyeccion(self):
        """Actualiza el objetivo de venta que muestran las tarjetas."""
        self.proyeccion.update(self.proyector().objetivo_de_venta())

    # ------------------------- cierre de año / historial -------------------------

    def snapshot_anual(self):
        """
        Foto inmutable del año en curso (anio_base): todo el estado economico
        excepto el propio historial (para no anidarlo recursivamente).
        Se reconstruye luego con Empresa(snapshot) para renderizar solo lectura.
        Es una copia profunda: lo que se edite despues en la empresa no la toca.
        """
        datos = self.to_dict()
        datos.pop("historial", None)
        # Los escenarios son herramientas de trabajo, no datos del año cerrado:
        # siguen vivos en la empresa y se aplican sobre el año nuevo.
        datos.pop("escenarios", None)
        datos.pop("plan_siguiente", None)
        datos["anio"] = self.anio_base
        return deepcopy(datos)

    def cerrar_anio(self):
        """
        Cierra el ejercicio anio_base: guarda la foto en el historial, mueve los
        datos reales a "año pasado", deja los reales en blanco y avanza un año.
        Cierra UN año por llamada.

        Si el año nuevo ya se habia planificado, arranca con esos supuestos.
        """
        self.historial.append(self.snapshot_anual())

        # Primero los costos: los que van en % necesitan las ventas reales.
        for categoria in (COSTOS, VENTAS, GASTOS):
            for item in categoria.items(self):
                categoria.datos(item).cerrar_anio()

        # La inflacion de diciembre del año cerrado es la semilla de enero del nuevo.
        inflaciones = self.inflaciones_mensuales or []
        if len(inflaciones) >= MESES_DEL_ANIO:
            self.inflacion_dic_anterior = inflaciones[MES_DICIEMBRE]

        # El año nuevo arranca sin inflacion real cargada.
        self.inflaciones_mensuales_reales = [None] * MESES_DEL_ANIO
        self.inflacion_dic_anterior_real = None

        self.anio_base += 1
        planeados = self.supuestos_del_plan(self.anio_base)
        self.plan_siguiente = None
        if planeados:
            # Se vuelve a armar desde el dict: asi vale para cualquier parametro.
            Empresa.__init__(self, supuestos.aplicar(self.to_dict(), planeados))
        self.calcular_proyeccion()

    def supuestos_del_plan(self, anio):
        """Lo que se cambio en el plan de `anio` ({} si no hay un plan de ese año)."""
        plan = self.plan_siguiente or {}
        return plan.get("supuestos", {}) if plan.get("anio") == anio else {}

    def __repr__(self):
        return f"Empresa(id={self.id}, nombre='{self.nombre}', unidades={len(self.unidades)})"
