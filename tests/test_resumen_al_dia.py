"""El Resumen (y las otras sub-pestañas) siguen a lo que se edita al lado."""

import copy
import json
import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication

from backend.empresa import Empresa
from backend.gestorEmpresa import GestorEmpresas
from controladores.empresa_control import EmpresaController
from helpers.calendario import MES_NOVIEMBRE, anio_actual
from ui.helpers.formato import formatear_monto
from ui.main_window import NAV, MainWindow
from ui.tablas.columnas import ColumnaCrecimiento, ColumnaPorcentajeCosto

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "empresa_completa.json")

VENTAS, COSTOS, GASTOS, BRUTO, NETA = range(5)
COL_TOTAL = 13


class _RepoEnMemoria:

    def __init__(self, datos):
        self.datos = datos

    def cargar_empresa(self):
        return [Empresa(copy.deepcopy(self.datos))]

    def guardar_empresas(self, _empresas):
        pass


class TestResumenAlDia(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        with open(RUTA, encoding="utf-8") as archivo:
            cls.datos = json.load(archivo)
        # Sin esto la ventana ofrece cerrar el año con un diálogo que bloquea.
        cls.datos["anio_base"] = anio_actual()

    def setUp(self):
        self.control = EmpresaController(GestorEmpresas(_RepoEnMemoria(self.datos)))
        self.empresa = self.control.obtener_empresas()[0]
        self.ventana = MainWindow(self.control)
        self.addCleanup(self._cerrar)

    def _cerrar(self):
        self.app.removeEventFilter(self.ventana)
        self.ventana.close()
        self.ventana.deleteLater()

    def _abrir(self, atributo, seccion):
        self.ventana._ir_a_pagina([attr for _i, _t, attr in NAV].index(atributo))
        pagina = getattr(self.ventana, atributo)
        pagina.tabs.setCurrentWidget(getattr(pagina, seccion))
        return pagina

    def _editar(self, seccion, fila, columna, valor):
        modelo = seccion.model
        self.assertTrue(modelo.setData(modelo.index(fila, columna), valor, Qt.EditRole))

    def _resumen(self, pagina):
        """Lo que se LEE en el Resumen al abrirlo: totales de cada fila."""
        pagina.tabs.setCurrentWidget(pagina.seccion_resumen)
        modelo = pagina.seccion_resumen.model
        return [modelo.index(f, COL_TOTAL).data() for f in range(modelo.rowCount())]

    def _resumen_esperado(self, modo):
        s = self.control.resumen_series(self.empresa, modo)
        v, c, g = (list(s[k]) for k in ("ventas", "costos", "gastos"))
        return [formatear_monto(x) for x in (
            sum(v), sum(c), sum(g),
            sum(a - b for a, b in zip(v, c)),
            sum(a - b - d for a, b, d in zip(v, c, g)))]

    def _probar(self, atributo, modo, seccion, columna_fn, valor, filas_que_cambian):
        pagina = self._abrir(atributo, "seccion_resumen")
        antes = self._resumen(pagina)
        pagina = self._abrir(atributo, seccion)
        widget = getattr(pagina, seccion)
        self._editar(widget, 0, columna_fn(widget.model), valor)
        despues = self._resumen(pagina)
        self.assertEqual(despues, self._resumen_esperado(modo))
        for fila in filas_que_cambian:
            self.assertNotEqual(antes[fila], despues[fila], fila)

    @staticmethod
    def _mes(mes):
        return lambda modelo: next(
            i for i in range(modelo.columnCount()) if modelo.mes_de_columna(i) == mes)

    def test_datos_del_anio_pasado(self):
        for seccion, cambian in (("seccion_gastos", (GASTOS, NETA)),
                                 ("seccion_ventas", (VENTAS, BRUTO, NETA))):
            with self.subTest(seccion):
                self._probar("tab_datos", "pasado", seccion, self._mes(0), 987654, cambian)

    def test_presupuesto_real(self):
        for seccion, cambian in (("seccion_gastos", (GASTOS, NETA)),
                                 ("seccion_ventas", (VENTAS, BRUTO, NETA))):
            with self.subTest(seccion):
                self._probar("tab_presupuesto_real", "real", seccion, self._mes(5),
                             987654, cambian)

    def test_proyeccion_al_cambiar_el_crecimiento(self):
        self._probar("tab_proyecciones", "proyectado", "seccion_ventas",
                     lambda m: m.indice_de(ColumnaCrecimiento), -10.0,
                     (VENTAS, BRUTO, NETA))

    def test_gastos_del_anio_pasado_llegan_a_la_proyeccion(self):
        self._abrir("tab_proyecciones", "seccion_resumen")
        pagina = self._abrir("tab_datos", "seccion_gastos")
        self._editar(pagina.seccion_gastos, 0,
                     self._mes(MES_NOVIEMBRE)(pagina.seccion_gastos.model), 987654)
        self.assertEqual(self._resumen(self._abrir("tab_proyecciones", "seccion_resumen")),
                         self._resumen_esperado("proyectado"))

    def test_costos_en_porcentaje_siguen_a_las_ventas(self):
        """La tabla de Costos también es «vecina»: su % va sobre las ventas."""
        fila = next(i for i, it in enumerate(self.empresa.items_costo())
                    if it.modo_costos == "porcentaje")
        pagina = self._abrir("tab_datos", "seccion_costos")
        modelo = pagina.seccion_costos.model
        self.assertIsNotNone(modelo.indice_de(ColumnaPorcentajeCosto))
        self._abrir("tab_datos", "seccion_ventas")
        for unidad in range(len(self.empresa.unidades)):
            self._editar(pagina.seccion_ventas, unidad, self._mes(0)(pagina.seccion_ventas.model),
                         5_000_000)
        self._abrir("tab_datos", "seccion_costos")
        item = self.empresa.items_costo()[fila]
        self.assertAlmostEqual(modelo.valores_de(item)[0], item.obtener_costos()[0])

    def test_costos_reales_en_porcentaje_siguen_a_las_ventas_reales(self):
        fila, unidad = next((i, u) for i, u in enumerate(self.empresa.unidades)
                            if u.modo_costos_reales == "porcentaje")
        pagina = self._abrir("tab_presupuesto_real", "seccion_costos")
        costos = pagina.seccion_costos.model
        columna = self._mes(5)(costos)
        antes = costos.index(fila, columna).data()
        pagina.tabs.setCurrentWidget(pagina.seccion_ventas)
        self._editar(pagina.seccion_ventas, fila,
                     self._mes(5)(pagina.seccion_ventas.model), 5_000_000)
        pagina.tabs.setCurrentWidget(pagina.seccion_costos)
        self.assertNotEqual(costos.index(fila, columna).data(), antes)
        self.assertEqual(costos.index(fila, columna).data(),
                         formatear_monto(unidad.obtener_costos_reales()[5]))

    def test_eliminar_una_cuenta_actualiza_el_objetivo(self):
        """El objetivo de las tarjetas sale de los gastos: baja si se borra una cuenta."""
        antes = self.control.obtener_ventas_anuales_proyectadas(self.empresa)
        cuenta = max(self.empresa.cuentas_contables, key=lambda c: c.gasto_mes_noviembre())
        self.control.eliminar_de_empresa(self.empresa.id, "cuentas_contables", cuenta.id)
        despues = self.control.obtener_ventas_anuales_proyectadas(self.empresa)
        self.assertLess(despues, antes)


if __name__ == "__main__":
    unittest.main()
