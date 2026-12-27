"""
Cerrar el año con la ventana real, en cualquier estado de carga.

Recorre TODAS las pantallas de `NAV` después de cada cierre, así que una pantalla
nueva queda cubierta sola, sin tocar este archivo.
"""

import json
import os
import re
import sys
import tempfile
import traceback
import unittest
from copy import deepcopy
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLabel, QMessageBox, QTabWidget

from backend.empresa import Empresa
from backend.gestorEmpresa import GestorEmpresas
from controladores.datos_externos_control import DatosExternosController
from controladores.empresa_control import EmpresaController
from ui.main_window import NAV, MainWindow

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
EMPRESAS = {
    "ejemplo": os.path.join(RAIZ, "config", "ejemplo_acrilicos.json"),
    "completa": os.path.join(RAIZ, "tests", "datos", "empresa_completa.json"),
}

LLENO = [1000.0] * 12
VACIO = [0.0] * 12
HASTA_SEPTIEMBRE = [1000.0] * 9 + [0.0] * 3

#: Lo que cerrar el año SÍ cambia. Todo otro dato de la empresa pasa igual; si uno
#: nuevo tiene que reiniciarse al cerrar, se agrega acá y en `Empresa.cerrar_anio`.
CAMBIA_AL_CERRAR = {
    "anio_base", "historial", "unidades_de_negocio", "componentes_costo",
    "cuentas_contables", "inflacion_dic_anterior", "inflacion_dic_anterior_real",
    "inflaciones_mensuales_reales",
}


def _datos(nombre, ventas=None, gastos=None):
    with open(EMPRESAS[nombre], encoding="utf-8") as archivo:
        datos = json.load(archivo)
    datos["anio_base"] = 2025
    for unidad in datos["unidades_de_negocio"]:
        if ventas is not None:
            unidad["ventas_reales"] = list(ventas)
    for cuenta in datos["cuentas_contables"]:
        if gastos is not None:
            cuenta["gastos_reales"] = list(gastos)
    return datos


class RepoEnMemoria:
    """Guarda como el repositorio real, pero sin tocar el disco."""

    def __init__(self, empresas):
        self.guardado = json.dumps(empresas)

    def cargar_empresa(self):
        return [Empresa(d) for d in json.loads(self.guardado)]

    def guardar_empresas(self, empresas):
        self.guardado = json.dumps([e.to_dict() for e in empresas])


def _control(*datos):
    for i, d in enumerate(datos, start=1):
        d["id"] = i
    control = EmpresaController(GestorEmpresas(RepoEnMemoria(datos)))
    return control, control.obtener_empresas()[0]


class TestCierreConPantallas(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        carpeta = tempfile.TemporaryDirectory()
        cls.addClassCleanup(carpeta.cleanup)
        entorno = mock.patch.dict(os.environ, {"CONSULTORA_DATOS": carpeta.name})
        entorno.start()
        cls.addClassCleanup(entorno.stop)

    def setUp(self):
        # Qt no propaga los errores de sus señales: los manda a sys.excepthook.
        self.errores = []
        for parche in (
            mock.patch.object(sys, "excepthook", lambda *error: self.errores.append(
                "".join(traceback.format_exception(*error)))),
            mock.patch.object(QMessageBox, "question", return_value=QMessageBox.Yes),
            mock.patch.object(QMessageBox, "information"),
        ):
            parche.start()
            self.addCleanup(parche.stop)

    def _abrir(self, *datos):
        control, empresa = _control(*datos)
        # Que la ventana no ofrezca sola el cierre: lo pide cada test.
        with mock.patch("controladores.empresa_control.anio_actual", return_value=2025):
            ventana = MainWindow(control, DatosExternosController(control))
        ventana._cierre_ofrecido.update(e.id for e in control.obtener_empresas())
        self.addCleanup(ventana.deleteLater)
        return ventana, empresa

    def _recorrer_pantallas(self, ventana):
        for boton in ventana.nav_buttons:
            boton.click()
            self.app.processEvents()

    def test_se_puede_cerrar_y_usar_todas_las_pantallas(self):
        cargas = {
            "sin tocar": (None, None),
            "todo cargado": (LLENO, LLENO),
            "ventas sin gastos": (LLENO, VACIO),
            "sin gastos en noviembre": (LLENO, HASTA_SEPTIEMBRE),
            "gastos sin ventas": (VACIO, LLENO),
            "nada cargado": (VACIO, VACIO),
        }
        # Una sola ventana con todos los casos: abrirla es lo que más tarda.
        casos = [(nombre, carga) for nombre in EMPRESAS for carga in cargas]
        ventana, _ = self._abrir(*(_datos(nombre, *cargas[carga]) for nombre, carga in casos))
        self.assertEqual(len(ventana.nav_buttons), len(NAV))
        for i, (nombre, carga) in enumerate(casos):
            with self.subTest(empresa=nombre, carga=carga):
                self.errores.clear()
                ventana.selector_empresa.setCurrentIndex(i)
                empresa = ventana.selector_empresa.currentData()
                for anio in (2025, 2026):       # dos cierres seguidos
                    ventana.cerrar_anio_ui()
                    self.assertEqual(empresa.anio_base, anio + 1)
                    self._recorrer_pantallas(ventana)
                self.assertEqual(self.errores, [])

    def test_los_titulos_usan_el_anio_de_la_empresa(self):
        """Y no el del reloj: tras cerrar, la empresa puede ir adelante del calendario."""
        datos = _datos("ejemplo", LLENO, LLENO)
        datos["anio_base"] = 2040
        ventana, _ = self._abrir(datos)
        ventana.cerrar_anio_ui()                    # queda en 2041, con 2040 de pasado
        self._recorrer_pantallas(ventana)

        textos = [etiqueta.text() for etiqueta in ventana.findChildren(QLabel)]
        for pestanias in ventana.findChildren(QTabWidget):
            textos += [pestanias.tabText(i) for i in range(pestanias.count())]
        for grafico in ("graf_ventas", "graf_costos", "graf_gastos"):
            textos.append(getattr(ventana.tab_graficos, grafico).chart_view.chart().title())
        ventana._mostrar_guia()
        textos.append(QMessageBox.information.call_args.args[2])

        ajenos = [t for t in textos
                  if set(re.findall(r"\b20\d\d\b", t)) - {"2040", "2041"}]
        self.assertEqual(ajenos, [])
        self.assertTrue(any("Datos 2040" in t for t in textos))
        self.assertTrue(any("Ventas 2041" in t for t in textos))

    def test_avisa_si_los_gastos_del_anio_nuevo_quedarian_en_cero(self):
        for gastos, avisa in ((HASTA_SEPTIEMBRE, True), (LLENO, False)):
            with self.subTest(avisa=avisa):
                ventana, _ = self._abrir(_datos("ejemplo", LLENO, gastos))
                ventana.cerrar_anio_ui()
                texto = QMessageBox.question.call_args.args[2]
                self.assertEqual("no tiene gastos cargados" in texto, avisa)

    def test_una_pantalla_que_falla_no_impide_cerrar(self):
        ventana, empresa = self._abrir(_datos("ejemplo", LLENO, LLENO))
        pagina = getattr(ventana, NAV[ventana.stack.currentIndex()][2])
        with mock.patch.object(pagina, "refrescar", side_effect=RuntimeError("pantalla rota")):
            ventana.cerrar_anio_ui()
        self.assertEqual(empresa.anio_base, 2026)
        self.assertEqual(len(self.errores), 1)          # se anota, no se esconde
        self.assertIn("pantalla rota", self.errores[0])
        QMessageBox.information.assert_called_once()


class TestCierreDeDatos(unittest.TestCase):

    def test_solo_cambia_lo_que_tiene_que_cambiar(self):
        empresa = Empresa(_datos("completa"))
        antes = deepcopy(empresa.to_dict())
        empresa.cerrar_anio()
        despues = empresa.to_dict()
        distintos = {clave for clave in despues if despues[clave] != antes[clave]}
        self.assertLessEqual(distintos, CAMBIA_AL_CERRAR)
        self.assertTrue(antes["escenarios"])
        self.assertEqual(despues["escenarios"], antes["escenarios"])

    def test_si_el_cierre_falla_la_empresa_queda_como_estaba(self):
        control, empresa = _control(_datos("completa"))
        antes, guardado = deepcopy(empresa.to_dict()), control.gestor.repo.guardado
        # Falla al final del ensayo, con todos los datos ya movidos.
        with mock.patch.object(Empresa, "calcular_proyeccion",
                               side_effect=[None, RuntimeError("dato roto")]):
            with self.assertRaises(RuntimeError):
                control.cerrar_anio(empresa)
        self.assertEqual(empresa.to_dict(), antes)
        self.assertEqual(control.gestor.repo.guardado, guardado)

    def test_el_historial_no_cambia_al_editar_el_anio_nuevo(self):
        empresa = Empresa(_datos("completa"))
        empresa.cerrar_anio()
        foto = deepcopy(empresa.historial[-1])
        empresa.inflaciones_mensuales[0] = 99.0
        self.assertEqual(empresa.historial[-1], foto)


if __name__ == "__main__":
    unittest.main()
