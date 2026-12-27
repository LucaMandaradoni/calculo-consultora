"""
Primer uso: sin empresas guardadas, la ventana abre vacia y recien despues
ofrece crear la primera empresa o cargar el ejemplo de acrilicos.
"""

import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtWidgets import QApplication, QInputDialog, QLabel
except ImportError:  # pragma: no cover - entorno sin Qt
    QApplication = None


class RepoEnMemoria:
    def __init__(self):
        self.guardadas = None

    def cargar_empresa(self):
        return []

    def guardar_empresas(self, empresas):
        self.guardadas = [e.nombre for e in empresas]


@unittest.skipIf(QApplication is None, "PySide6 no disponible")
class TestPrimerUso(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])
        # Las preferencias (tema, zoom) no deben tocar la carpeta real del usuario.
        cls._datos = tempfile.TemporaryDirectory()
        cls._env = mock.patch.dict(os.environ, {"CONSULTORA_DATOS": cls._datos.name})
        cls._env.start()

    @classmethod
    def tearDownClass(cls):
        cls._env.stop()
        cls._datos.cleanup()

    def _abrir_ventana(self):
        from backend.gestorEmpresa import GestorEmpresas
        from controladores.empresa_control import EmpresaController
        from ui.main_window import MainWindow

        repo = RepoEnMemoria()
        ventana = MainWindow(EmpresaController(GestorEmpresas(repo)))
        self.addCleanup(ventana.deleteLater)
        return ventana, repo

    def _contestar_bienvenida(self, ventana, accion):
        from ui.widgets import dialogo_bienvenida

        def exec_falso(dialogo):
            accion(dialogo)
            return dialogo.result()

        with mock.patch.object(dialogo_bienvenida.DialogoBienvenida, "exec", exec_falso):
            ventana.ofrecer_primera_empresa()

    def test_sin_empresas_la_ventana_abre_vacia_sin_preguntar(self):
        with mock.patch.object(QInputDialog, "getText") as pregunta:
            ventana, repo = self._abrir_ventana()
        pregunta.assert_not_called()
        self.assertEqual(ventana.selector_empresa.count(), 0)
        self.assertIsNone(repo.guardadas)

    def test_muestra_el_nombre_de_la_aplicacion(self):
        nombre = "Proyección económica Ainstein & Asociados"
        ventana, _repo = self._abrir_ventana()
        self.assertEqual(ventana.windowTitle(), nombre)
        textos = []
        self._contestar_bienvenida(
            ventana, lambda d: textos.extend(l.text() for l in d.findChildren(QLabel)))
        self.assertIn(f"Bienvenido a {nombre}", textos)

    def test_crear_primera_empresa_no_cierra_la_app(self):
        ventana, repo = self._abrir_ventana()
        self._contestar_bienvenida(ventana, lambda d: d.responder_prueba("Mi Empresa"))
        self.assertEqual(ventana.selector_empresa.count(), 1)
        self.assertEqual(ventana.selector_empresa.currentData().nombre, "Mi Empresa")
        self.assertEqual(repo.guardadas, ["Mi Empresa"])

    def test_cargar_el_ejemplo_de_acrilicos(self):
        ventana, repo = self._abrir_ventana()
        self._contestar_bienvenida(ventana, lambda d: d.boton_ejemplo.click())
        empresa = ventana.selector_empresa.currentData()
        self.assertEqual(empresa.nombre, "Ejemplo acrílicos")
        self.assertTrue(empresa.unidades)
        self.assertEqual(repo.guardadas, ["Ejemplo acrílicos"])

    def test_cancelar_deja_la_app_abierta_sin_empresas(self):
        ventana, repo = self._abrir_ventana()
        self._contestar_bienvenida(ventana, lambda d: d.reject())
        self.assertEqual(ventana.selector_empresa.count(), 0)
        self.assertIsNone(repo.guardadas)
        # Con la ventana vacía, navegar por las páginas no debe romper nada.
        for i in range(ventana.stack.count()):
            ventana._ir_a_pagina(i)

    def test_no_pregunta_si_ya_hay_empresas(self):
        ventana, _repo = self._abrir_ventana()
        ventana.crear_empresa_de_ejemplo_ui()
        with mock.patch("ui.widgets.dialogo_bienvenida.DialogoBienvenida.exec") as exec_:
            ventana.ofrecer_primera_empresa()
        exec_.assert_not_called()


if __name__ == "__main__":
    unittest.main()
