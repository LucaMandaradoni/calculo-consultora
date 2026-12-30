"""Un mes con solo una parte de los datos reales: qué se suma y qué se reclama."""

import copy
import json
import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from backend.categoria import COSTOS
from backend.empresa import Empresa
from backend.pasado_y_real import REAL
from backend.serie_mensual import SerieMensual
from controladores.empresa_control import EmpresaController
from ui.helpers.avisos import texto_aviso_datos_reales_detallado
from ui.tabs.tablero import PRESET_ULTIMO_MES, TabTablero
from ui.tabs.tablero_simple import ESTIMADO

RUTA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "datos", "empresa_completa.json")


class TestDatosRealesAMedias(unittest.TestCase):

    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        with open(RUTA, encoding="utf-8") as archivo:
            datos = json.load(archivo)
        self.empresa = Empresa(copy.deepcopy(datos))
        for item in [*self.empresa.unidades, *self.empresa.cuentas_contables,
                     *self.empresa.componentes_costo]:
            for par in ("ventas", "gastos"):
                if hasattr(item, par):
                    getattr(item, par).real = None
            if hasattr(item, "costos"):
                item.costos.carga_real.valores = SerieMensual.cero()
        self.control = EmpresaController(gestor=None)
        parche = mock.patch.object(EmpresaController, "meses_finalizados",
                                   lambda _s, _e: [0, 1])
        parche.start()
        self.addCleanup(parche.stop)
        # La única venta real del año: $1 en enero, en una sola unidad.
        self.unidad = self.empresa.unidades[0]
        self.unidad.ventas.fijar_mes(REAL, 0, 1)

    def _cargar_enero(self):
        """Carga todo lo que el aviso reclama de enero."""
        for unidad in self.empresa.unidades:
            unidad.ventas.fijar_mes(REAL, 0, 100)
        for item in self.empresa.items_costo():
            if not item.costos.carga_pasada.es_porcentual():
                item.costos.fijar_mes(REAL, 0, 10)
        for cuenta in self.empresa.cuentas_contables:
            cuenta.gastos.fijar_mes(REAL, 0, 5)

    def test_lo_real_no_suma_lo_proyectado_de_las_otras_unidades(self):
        datos = self.control.tablero(self.empresa)
        self.assertEqual(datos["reales"]["ventas"][0], 1)
        self.assertEqual(datos["reales"]["gastos"][0], 0)
        self.assertGreater(datos["series"]["ventas"][0], 1)     # el estimado sí completa
        self.assertIn("ventas", datos["incompletos"][0])
        self.assertIn("gastos", datos["incompletos"][0])

    def test_en_simple_lo_que_paso_y_cierre_estimado(self):
        tab = TabTablero(self.control)
        self.addCleanup(tab.deleteLater)
        tab.refrescar(self.empresa)
        self.assertEqual(tab.en_simple.cascada.ventas, 1)
        self.assertIn("Falta cargar", tab.en_simple.card_plata.lbl_sub.text())
        tab.en_simple.botones_vista[ESTIMADO].click()
        self.assertAlmostEqual(tab.en_simple.cascada.ventas,
                               self.control.facturacion_anual_real(self.empresa))
        # «Último mes» es todo real: también las tarjetas de «Gráfico» y «Detalle».
        tab._aplicar_preset(PRESET_ULTIMO_MES)
        self.assertEqual(tab.en_simple.cascada.ventas, 1)
        self.assertEqual(tab.t_ventas.lbl_valor.text(), "$1")

    def test_una_sola_unidad_cargada_no_da_por_completo_el_mes(self):
        faltantes = self.control.faltantes_datos_reales(self.empresa)
        for clave in ("ventas", "gastos"):
            self.assertEqual(faltantes[clave], [0, 1], clave)
        self.assertEqual(self.control.meses_cargados_en_parte(self.empresa), [0])
        detalle = self.control.detalle_datos_reales_faltantes(self.empresa)
        nombres = [n for items, meses in detalle["ventas"] if 0 in meses for n in items]
        self.assertTrue(nombres)
        self.assertNotIn(self.unidad.nombre, nombres)
        texto = texto_aviso_datos_reales_detallado(faltantes, 2026, detalle)
        self.assertIn(nombres[0], texto)

    def test_con_todo_cargado_no_se_reclama_mas(self):
        self._cargar_enero()
        faltantes = self.control.faltantes_datos_reales(self.empresa)
        for clave in ("ventas", "costos", "gastos"):
            self.assertNotIn(0, faltantes[clave], clave)
        self.assertEqual(self.control.meses_cargados_en_parte(self.empresa), [])
        self.assertEqual(self.control.tablero(self.empresa)["incompletos"], {})

    def test_no_reclama_lo_que_no_se_esperaba(self):
        """Una unidad que en enero no vende no deja el aviso prendido para siempre."""
        self._cargar_enero()
        self.unidad.ventas.pasado = [0.0] + [100.0] * 11
        self.unidad.ventas.fijar_mes(REAL, 0, 0)
        self.assertNotIn(0, self.control.faltantes_datos_reales(self.empresa)["ventas"])

    def test_costos_en_porcentaje_no_se_reclaman(self):
        for item in self.empresa.items_costo():
            item.costos.carga_pasada.usar_porcentaje(30)
        self.assertEqual(
            self.control.items_sin_dato_real(self.empresa, COSTOS, range(12)), {})


if __name__ == "__main__":
    unittest.main()
