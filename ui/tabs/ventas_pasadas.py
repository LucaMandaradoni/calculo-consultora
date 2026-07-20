import datetime

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTabWidget, QInputDialog, QMessageBox
)

from ui.tabs.carga_datos import SeccionTablaMensual
from ui.tablas.mensual import TablaMensualModel
from ui.tablas.costos import TablaCostosModel
from ui.widgets.seccion_resumen import SeccionResumen
from ui.widgets.acciones_tablas import BarraAccionesTabla
from backend.componenteCosto import ComponenteCosto


def _anio_pasado():
    return datetime.date.today().year - 1


class TabVentasPasadas(QWidget):
    """
    Vista completa del AÑO PASADO: sub-pestañas de Ventas, Costos y Gastos de
    estructura (editables) más un Resumen con los totales y el resultado bruto y
    la rentabilidad neta del año pasado.
    """

    def __init__(self, controller):
        super().__init__()
        self.controller = controller
        self.empresa = None

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(12)

        self.tabs = QTabWidget()
        self.tabs.setDocumentMode(True)

        # --- Ventas del año pasado ---
        self.acc_unidades = BarraAccionesTabla("Crear Unidad", "Eliminar Unidad")
        self.acc_unidades.btn_crear.clicked.connect(self._crear_unidad)
        self.acc_unidades.btn_eliminar.clicked.connect(self._eliminar_unidad)
        self.seccion_ventas = SeccionTablaMensual(
            titulo="Ventas del Año Pasado",
            descripcion="💡 Doble clic en el nombre de una unidad para renombrarla.",
            model=TablaMensualModel(
                get_items_fn=lambda emp: emp.unidades,
                get_nombre_fn=lambda uni: uni.nombre,
                get_valores_fn=lambda uni: uni.ventas_pasadas,
                set_valor_fn=lambda emp, item, mes, val:
                    controller.actualizar_valor_generico(emp, item, "ventas_pasadas", mes, val),
                set_nombre_fn=lambda emp, item, nombre:
                    controller.renombrar_item(item.id, nombre, self.empresa, self.empresa.unidades),
                nombre_columna_0="Unidad",
                facturacion_fn=lambda emp: controller.facturacion_anual_pasada(emp),
            ),
            acciones=self.acc_unidades,
        )

        # --- Costos del año pasado (unidades + componentes) ---
        self.acc_componentes = BarraAccionesTabla("Crear componente", "Eliminar componente")
        self.acc_componentes.btn_crear.clicked.connect(self._crear_componente)
        self.acc_componentes.btn_eliminar.clicked.connect(self._eliminar_componente)
        self.seccion_costos = SeccionTablaMensual(
            titulo="Costos del Año Pasado",
            descripcion=(
                "💡 Doble clic en el nombre para renombrar. Mes a mes o como % de la "
                "venta. Con los botones de abajo agregás componentes de costo."
            ),
            model=TablaCostosModel(
                get_items_fn=lambda emp: emp.items_costo(),
                get_nombre_fn=lambda it: it.nombre,
                get_valores_fn=lambda it: it.obtener_costos(),
                set_valor_fn=lambda emp, it, mes, val:
                    controller.actualizar_valor_generico(emp, it, "costos", mes, val),
                set_modo_fn=lambda emp, it, modo: controller.actualizar_modo_costos(emp, it, modo),
                set_porcentaje_fn=lambda emp, it, pct: controller.actualizar_porcentaje_costo(emp, it, pct),
                set_nombre_fn=lambda emp, it, nombre:
                    controller.renombrar_item(it.id, nombre, self.empresa, self.empresa.items_costo()),
                nombre_columna_0="Unidad / Componente",
                facturacion_fn=lambda emp: controller.facturacion_anual_pasada(emp),
            ),
            acciones=self.acc_componentes,
        )

        # --- Gastos de estructura del año pasado ---
        self.acc_cuentas = BarraAccionesTabla("Crear Cuenta", "Eliminar Cuenta")
        self.acc_cuentas.btn_crear.clicked.connect(self._crear_cuenta)
        self.acc_cuentas.btn_eliminar.clicked.connect(self._eliminar_cuenta)
        self.seccion_gastos = SeccionTablaMensual(
            titulo="Gastos de la Estructura del Año Pasado",
            descripcion="💡 Doble clic en el nombre de una cuenta para renombrarla.",
            model=TablaMensualModel(
                get_items_fn=lambda emp: emp.cuentas_contables,
                get_nombre_fn=lambda cta: cta.nombre,
                get_valores_fn=lambda cta: cta.gastos_mes_a_mes,
                set_valor_fn=lambda emp, item, mes, val:
                    controller.actualizar_valor_generico(emp, item, "gastos_mes_a_mes", mes, val),
                set_nombre_fn=lambda emp, item, nombre:
                    controller.renombrar_item(item.id, nombre, self.empresa, self.empresa.cuentas_contables),
                nombre_columna_0="Cuenta Contable",
                mostrar_promedio=True,
            ),
            acciones=self.acc_cuentas,
        )

        # --- Resumen del año pasado ---
        self.seccion_resumen = SeccionResumen(
            controller,
            series_fn=lambda emp: controller.resumen_series(emp, "pasado"),
            descripcion=(
                "Estado de resultados del año pasado mes a mes. "
                "Resultado bruto = ventas − costos. "
                "Rentabilidad neta = ventas − costos − gastos de estructura."
            ),
        )

        self.tabs.addTab(self.seccion_ventas, "Ventas")
        self.tabs.addTab(self.seccion_costos, "Costos")
        self.tabs.addTab(self.seccion_gastos, "Gastos estructura")
        self.tabs.addTab(self.seccion_resumen, "Resumen")
        layout.addWidget(self.tabs)

    def refrescar(self, empresa):
        self.empresa = empresa
        ant = _anio_pasado()
        self.tabs.setTabText(0, f"Ventas {ant}")
        self.tabs.setTabText(1, f"Costos {ant}")
        self.tabs.setTabText(2, f"Gastos estructura {ant}")
        self.seccion_ventas.label.setText(f"Ventas del Año Pasado ({ant})")
        self.seccion_costos.label.setText(f"Costos del Año Pasado ({ant})")
        self.seccion_gastos.label.setText(f"Gastos de la Estructura del Año Pasado ({ant})")

        self.seccion_ventas.refrescar(empresa)
        self.seccion_costos.refrescar(empresa)
        self.seccion_gastos.refrescar(empresa)
        self.seccion_resumen.refrescar(empresa)

    # ---- acciones ----

    def _crear_unidad(self):
        if not self.empresa:
            return
        nombre, ok = QInputDialog.getText(self.window(), "Nueva unidad", "Nombre:")
        if ok and nombre:
            self.controller.crear_unidad(self.empresa.id, nombre, [], [], [])

    def _eliminar_unidad(self):
        self._eliminar_seleccion(self.seccion_ventas, "unidades", "unidad")

    def _crear_cuenta(self):
        if not self.empresa:
            return
        nombre, ok = QInputDialog.getText(self.window(), "Nueva cuenta contable", "Nombre:")
        if ok and nombre:
            self.controller.crear_cuenta_contable(self.empresa.id, nombre, [])

    def _eliminar_cuenta(self):
        self._eliminar_seleccion(self.seccion_gastos, "cuentas_contables", "cuenta")

    def _crear_componente(self):
        if not self.empresa:
            return
        nombre, ok = QInputDialog.getText(self.window(), "Nuevo componente de costo", "Nombre:")
        if ok and nombre:
            self.controller.crear_componente_costo(self.empresa.id, nombre)

    def _eliminar_componente(self):
        if not self.empresa:
            return
        item = self.seccion_costos.obtener_item_seleccionado()
        if not isinstance(item, ComponenteCosto):
            QMessageBox.information(
                self.window(), "Eliminar componente",
                "Seleccioná un COMPONENTE de costo (las unidades se eliminan desde Ventas)."
            )
            return
        if self._confirmar(item.nombre):
            self.controller.eliminar_de_empresa(self.empresa.id, "componentes_costo", item.id)

    def _eliminar_seleccion(self, seccion, coleccion, etiqueta):
        if not self.empresa:
            return
        item = seccion.obtener_item_seleccionado()
        if not item:
            QMessageBox.information(self.window(), "Eliminar", f"Seleccioná un/a {etiqueta}.")
            return
        if self._confirmar(item.nombre):
            self.controller.eliminar_de_empresa(self.empresa.id, coleccion, item.id)

    def _confirmar(self, nombre):
        return QMessageBox.question(
            self.window(), "Confirmar eliminación", f"¿Eliminar «{nombre}»?"
        ) == QMessageBox.Yes
