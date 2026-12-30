"""
`TabAnioPasado`: las tablas del año pasado (ventas, costos y gastos).

`TabCargaDatos` y `TabVentasPasadas` construian estas tres mismas tablas con los
mismos modelos, los mismos lambdas contra el controlador y el mismo CRUD, cada
una por su cuenta. Ahora se arman aca y cada tab agrega lo suyo: la de Carga
suma el panel de parametros, la de Ventas suma el Resumen del año.
"""

from functools import partial

from backend.categoria import COSTOS, GASTOS, VENTAS
from backend.componenteCosto import ComponenteCosto
from backend.pasado_y_real import PASADO
from helpers.calendario import anio_anterior_de
from ui.tablas.costos import TablaCostosModel
from ui.tablas.mensual import TablaMensualModel
from ui.tabs.tab_economica import TabEconomica
from ui.widgets.acciones_items import AccionesDeItems
from ui.widgets.seccion_tabla import SeccionTablaMensual

AYUDA_RENOMBRAR = (
    "💡 Doble clic en el nombre para renombrarlo. Clic derecho sobre una fila para "
    "cortar, copiar, pegar o eliminarla.")

AYUDA_COSTOS = (
    "💡 Doble clic en el nombre para renombrar. Podés cargar los costos mes a mes "
    "o como % de la venta. Con el botón de abajo agregás componentes de costo "
    "que no son unidades de negocio; con clic derecho sobre uno, lo eliminás."
)

AYUDA_GASTOS = (
    "💡 Doble clic en el nombre de una cuenta para renombrarla. La columna "
    "«Prom./mes» es el total anual dividido en 12. Clic derecho sobre una fila "
    "para cortar, copiar, pegar o eliminarla."
)


class TabAnioPasado(TabEconomica):
    """Base de las pantallas que editan los datos del año pasado."""

    #: Si las tablas muestran la columna «% Fact.» (sobre la facturacion pasada).
    MUESTRA_PORCENTAJE_FACTURACION = True

    def __init__(self, controller):
        self.acciones = None
        super().__init__(controller)

    def anio_de_las_pestanias(self):
        return anio_anterior_de(self.empresa)

    # ------------------------------- secciones -------------------------------

    def crear_secciones(self):
        self.acciones = AccionesDeItems(self)
        self.seccion_ventas = self._crear_seccion_ventas()
        self.seccion_costos = self._crear_seccion_costos()
        self.seccion_gastos = self._crear_seccion_gastos()
        for categoria, seccion in ((VENTAS, self.seccion_ventas),
                                   (COSTOS, self.seccion_costos),
                                   (GASTOS, self.seccion_gastos)):
            # Sólo se consulta cuando la empresa es un plan.
            seccion.model.es_estimado = lambda item, mes, cat=categoria: (
                self.empresa.es_estimado(cat, item, mes))
        # Pegar más filas de las que hay crea las que faltan.
        for base, seccion, alta in (
            ("Unidad", self.seccion_ventas, self._alta_unidad),
            ("Componente", self.seccion_costos, self.controller.crear_componente_costo),
            ("Cuenta", self.seccion_gastos, self._alta_cuenta),
        ):
            seccion.tabla.agregar_filas = partial(
                self.acciones.agregar_filas, base, seccion, alta)
        return [
            ("📊  Ventas", self.seccion_ventas),
            ("💵  Costos", self.seccion_costos),
            ("🏢  Gastos estructura", self.seccion_gastos),
        ]

    def _facturacion(self):
        if not self.MUESTRA_PORCENTAJE_FACTURACION:
            return None
        return lambda empresa: self.controller.facturacion_anual_pasada(empresa)

    def _crear_seccion_ventas(self):
        controller = self.controller
        return SeccionTablaMensual(
            titulo="Ventas del Año Pasado",
            descripcion=AYUDA_RENOMBRAR,
            model=TablaMensualModel(
                get_items_fn=lambda emp: emp.unidades,
                get_nombre_fn=lambda uni: uni.nombre,
                get_valores_fn=lambda uni: uni.ventas.pasado,
                set_valor_fn=lambda emp, item, mes, val:
                    controller.actualizar_mes(emp, item.ventas, PASADO, mes, val),
                set_nombre_fn=lambda emp, item, nombre:
                    controller.renombrar_item(item, nombre),
                nombre_columna_0="Unidad",
                facturacion_fn=self._facturacion(),
            ),
            acciones=self.acciones.barra("Crear Unidad", self._crear_unidad),
            eliminar=(lambda _unidad: ("Eliminar unidad", True), self._eliminar_unidad),
        )

    def _crear_seccion_costos(self):
        controller = self.controller
        return SeccionTablaMensual(
            titulo="Costos Operativos",
            descripcion=AYUDA_COSTOS,
            model=TablaCostosModel(
                get_items_fn=lambda emp: emp.items_costo(),
                get_nombre_fn=lambda it: it.nombre,
                get_valores_fn=lambda it: it.costos.pasado,
                set_valor_fn=lambda emp, it, mes, val:
                    controller.actualizar_mes(emp, it.costos, PASADO, mes, val),
                set_modo_fn=lambda emp, it, modo:
                    controller.actualizar_modo_costos(emp, it, modo),
                set_porcentaje_fn=lambda emp, it, pct:
                    controller.actualizar_porcentaje_costo(emp, it, pct),
                set_nombre_fn=lambda emp, it, nombre:
                    controller.renombrar_item(it, nombre),
                nombre_columna_0="Unidad / Componente",
                facturacion_fn=self._facturacion(),
            ),
            acciones=self.acciones.barra("Crear componente", self._crear_componente),
            eliminar=(self._opcion_eliminar_costo, self._eliminar_componente),
        )

    def _crear_seccion_gastos(self):
        controller = self.controller
        return SeccionTablaMensual(
            titulo="Gastos de la Estructura",
            descripcion=AYUDA_GASTOS,
            model=TablaMensualModel(
                get_items_fn=lambda emp: emp.cuentas_contables,
                get_nombre_fn=lambda cta: cta.nombre,
                get_valores_fn=lambda cta: cta.gastos.pasado,
                set_valor_fn=lambda emp, item, mes, val:
                    controller.actualizar_mes(emp, item.gastos, PASADO, mes, val),
                set_nombre_fn=lambda emp, item, nombre:
                    controller.renombrar_item(item, nombre),
                nombre_columna_0="Cuenta Contable",
                mostrar_promedio=True,
                porcentaje_sobre_total=True,
            ),
            acciones=self.acciones.barra("Crear Cuenta", self._crear_cuenta),
            eliminar=(lambda _cuenta: ("Eliminar cuenta contable", True), self._eliminar_cuenta),
        )

    # -------------------------------- titulos --------------------------------

    def al_refrescar(self, empresa):
        anio = anio_anterior_de(empresa)
        self.seccion_ventas.set_titulo(f"Ventas del Año Pasado ({anio})")
        self.seccion_costos.set_titulo(f"Costos Operativos ({anio})")
        self.seccion_gastos.set_titulo(f"Gastos de la Estructura ({anio})")

    # ---------------------------------- CRUD ----------------------------------

    def _crear_unidad(self):
        self.acciones.crear(
            "Crear unidades", "Unidad", self.seccion_ventas, self._alta_unidad)

    def _alta_unidad(self, id_empresa, nombre):
        return self.controller.crear_unidad(id_empresa, nombre, [], [], [])

    def _eliminar_unidad(self, unidad):
        self.acciones.eliminar(unidad, self.empresa.unidades, "Eliminar unidad")

    def _crear_cuenta(self):
        self.acciones.crear(
            "Crear cuentas", "Cuenta", self.seccion_gastos, self._alta_cuenta)

    def _alta_cuenta(self, id_empresa, nombre):
        return self.controller.crear_cuenta_contable(id_empresa, nombre, [])

    def _eliminar_cuenta(self, cuenta):
        self.acciones.eliminar(cuenta, self.empresa.cuentas_contables, "Eliminar cuenta contable")

    def _crear_componente(self):
        self.acciones.crear(
            "Crear componentes de costo", "Componente", self.seccion_costos,
            self.controller.crear_componente_costo)

    @staticmethod
    def _opcion_eliminar_costo(item):
        # La tabla de costos mezcla componentes con unidades de negocio: una
        # unidad se da de baja desde Ventas (se lleva sus ventas y sus costos).
        if isinstance(item, ComponenteCosto):
            return ("Eliminar componente de costo", True)
        return ("Eliminar unidad (desde la pestaña Ventas)", False)

    def _eliminar_componente(self, componente):
        if isinstance(componente, ComponenteCosto):
            self.acciones.eliminar(componente, self.empresa.componentes_costo,
                                   "Eliminar componente de costo")
