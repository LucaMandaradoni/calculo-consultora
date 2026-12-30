"""La planilla exportada tiene los mismos números que muestra la app."""

import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from openpyxl import load_workbook
from PySide6.QtWidgets import QApplication, QMainWindow, QMessageBox

from backend.categoria import COSTOS, GASTOS, VENTAS
from backend.empresa import Empresa
from backend.exportar_excel import armar_libro, exportar, nombre_de_archivo
from controladores.empresa_control import EmpresaController
from tests.test_resultados_fijos import EMPRESAS, _leer
from ui.main_window import MainWindow

HOJAS = ["Proyección anual", "Presupuesto económico", "Inflación del rubro", "Inflación Promedio",
         "gastos de la estructura", "presupuesto económico real", "desvíos presp económico", "Gráficos"]
ROJO = "00FF0000"


def _empresas():
    return {nombre: Empresa(_leer(ruta)) for nombre, ruta in EMPRESAS.items()}


def _fila(hoja, nombre, desde=1):
    for fila in range(desde, hoja.max_row + 1):
        if hoja.cell(fila, 1).value == nombre:
            return fila
    raise AssertionError(f"No está la fila «{nombre}» en «{hoja.title}»")


def _meses(hoja, fila):
    return [hoja.cell(fila, columna).value for columna in range(4, 16)]


class TestExportarExcel(unittest.TestCase):
    def assertSerie(self, obtenida, esperada):
        self.assertEqual(len(obtenida), 12)
        for a, b in zip(obtenida, esperada):
            self.assertAlmostEqual(a, b, places=2)

    def test_los_totales_son_los_de_la_app(self):
        control = EmpresaController(gestor=None)
        filas = ((VENTAS, "Facturación estimada total"), (COSTOS, "Total Costos"),
                 (GASTOS, "Total Gastos fijos"))
        for nombre, empresa in _empresas().items():
            libro = armar_libro(empresa)
            for hoja, serie in (("Presupuesto económico", control.serie_proyectada_total),
                                ("presupuesto económico real", control.serie_overlay_total)):
                neta = [0] * 12
                for categoria, rotulo in filas:
                    with self.subTest(empresa=nombre, hoja=hoja, fila=rotulo):
                        esperada = serie(empresa, categoria)
                        fila = _fila(libro[hoja], rotulo)
                        self.assertSerie(_meses(libro[hoja], fila), esperada)
                        self.assertAlmostEqual(libro[hoja].cell(fila, 16).value, sum(esperada), places=2)
                    signo = 1 if categoria is VENTAS else -1
                    neta = [n + signo * v for n, v in zip(neta, esperada)]
                self.assertSerie(_meses(libro[hoja], _fila(libro[hoja], "Rentabilidad Neta")), neta)

    def test_el_objetivo_de_venta_queda_en_la_celda_de_la_original(self):
        for empresa in _empresas().values():
            hoja = armar_libro(empresa)["Proyección anual"]
            objetivo = empresa.proyector().objetivo_de_venta()
            self.assertAlmostEqual(hoja["B23"].value, objetivo["ventas_anuales"])
            self.assertAlmostEqual(hoja["B37"].value + hoja["B39"].value, hoja["B23"].value, places=2)
            self.assertAlmostEqual(hoja["B53"].value + hoja["B55"].value, hoja["B39"].value, places=2)

    def test_en_rojo_solo_lo_cargado(self):
        empresa = _empresas()["empresa_completa"]
        hoja = armar_libro(empresa)["presupuesto económico real"]
        titulo = _fila(hoja, "Venta real mes x mes")
        for unidad in empresa.unidades:
            fila = _fila(hoja, unidad.nombre, titulo)
            rojos = [m for m in range(12) if hoja.cell(fila, 4 + m).font.color.rgb == ROJO]
            self.assertEqual(rojos, unidad.ventas.real.meses_con_dato())

    def test_desvio_positivo_es_favorable(self):
        empresa = _empresas()["empresa_completa"]
        control = EmpresaController(gestor=None)
        hoja = armar_libro(empresa)["desvíos presp económico"]
        for categoria, rotulo, signo in ((VENTAS, "Facturación total", 1), (GASTOS, "Total Gastos fijos", -1)):
            proyectada = control.serie_proyectada_total(empresa, categoria)
            real = control.serie_overlay_total(empresa, categoria)
            self.assertSerie(_meses(hoja, _fila(hoja, rotulo)),
                             [signo * (r - p) for r, p in zip(real, proyectada)])

    def test_se_guarda_con_todas_las_hojas_y_sin_formulas(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "planilla.xlsx")
            exportar(_empresas()["ejemplo_acrilicos"], ruta)
            libro = load_workbook(ruta)
        self.assertEqual(libro.sheetnames, HOJAS)
        for hoja in libro:
            for fila in hoja.iter_rows():
                for celda in fila:
                    self.assertNotEqual(celda.data_type, "f", f"{hoja.title}!{celda.coordinate}")

    def test_empresa_vacia_y_empresa_grande(self):
        vacia = Empresa({"id": 1, "nombre": "Vacía", "margen": 0, "rent_neta_deseada_mensual": 0})
        self.assertEqual(armar_libro(vacia).sheetnames, HOJAS)
        # Mas que los cupos de la original (13 unidades y 45 cuentas).
        grande = Empresa({
            "id": 2, "nombre": "Grande", "margen": 50, "rent_neta_deseada_mensual": 0,
            "unidades_de_negocio": [{"id": i, "nombre": f"Local {i}", "ventas_pasadas": [100] * 12}
                                    for i in range(1, 31)],
            "cuentas_contables": [{"id": i, "nombre": f"Cuenta {i}", "gastos_mensuales": [10] * 12}
                                  for i in range(1, 61)],
        })
        hoja = armar_libro(grande)["Presupuesto económico"]
        self.assertAlmostEqual(hoja.cell(_fila(hoja, "Facturación estimada total"), 16).value, 36000)
        self.assertAlmostEqual(hoja.cell(_fila(hoja, "Total Gastos fijos"), 16).value, 7200)

    def test_inflacion_real_sin_cargar_queda_vacia(self):
        """Un 0 % se leeria como que ese mes no hubo inflacion."""
        empresa = _empresas()["empresa_completa"]
        hoja = armar_libro(empresa)["presupuesto económico real"]
        valores = _meses(hoja, _fila(hoja, "Inflación mensual"))
        self.assertEqual([v is None for v in valores],
                         [v is None for v in empresa.inflaciones_mensuales_reales])

    def test_nombres_raros(self):
        datos = _leer(EMPRESAS["empresa_completa"])
        datos["nombre"] = 'Pérez / Hijos: "2026"?'
        datos["unidades_de_negocio"][0]["nombre"] = "=SUMA(1;2)"
        datos["cuentas_contables"][0]["nombre"] = "Alquiler\x07"
        empresa = Empresa(datos)
        self.assertEqual(nombre_de_archivo(empresa), "Pérez Hijos 2026 - Presupuesto 2026.xlsx")
        hoja = armar_libro(empresa)["Presupuesto económico"]
        self.assertEqual(hoja.cell(_fila(hoja, "=SUMA(1;2)"), 1).data_type, "s")
        _fila(hoja, "Alquiler")


class _Ventana(QMainWindow):
    """Lo mínimo de la ventana principal para probar el menú."""

    exportar_a_excel_ui = MainWindow.exportar_a_excel_ui

    def __init__(self, empresa):
        super().__init__()
        self.controller = EmpresaController(gestor=None)
        self.selector_empresa = mock.Mock()
        self.selector_empresa.currentData.return_value = empresa
        self.empresa_activa = self.selector_empresa.currentData


class TestMenuExportar(unittest.TestCase):
    def setUp(self):
        self.app = QApplication.instance() or QApplication([])
        self.ventana = _Ventana(_empresas()["empresa_completa"])

    def exportar_en(self, ruta):
        with mock.patch("ui.main_window.QFileDialog.getSaveFileName", return_value=(ruta, "")):
            self.ventana.exportar_a_excel_ui()

    def test_guarda_y_agrega_la_extension(self):
        with tempfile.TemporaryDirectory() as carpeta, mock.patch.object(QMessageBox, "exec"):
            self.exportar_en(os.path.join(carpeta, "mi planilla"))
            self.assertEqual(os.listdir(carpeta), ["mi planilla.xlsx"])

    def test_cancelar_no_escribe(self):
        with mock.patch.object(self.ventana.controller, "exportar_a_excel") as exportar_:
            self.exportar_en("")
        exportar_.assert_not_called()

    def test_avisa_si_la_planilla_esta_abierta_en_excel(self):
        with mock.patch.object(self.ventana.controller, "exportar_a_excel", side_effect=PermissionError), \
                mock.patch.object(QMessageBox, "warning") as aviso:
            self.exportar_en("planilla.xlsx")
        self.assertIn("abierta en Excel", aviso.call_args.args[2])


if __name__ == "__main__":
    unittest.main()
