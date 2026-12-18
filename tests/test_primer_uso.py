"""
Primer uso: sin empresas guardadas, la app pide el nombre de la primera empresa
al construir la ventana. Antes se cerraba con AttributeError porque el selector
de empresas todavia no estaba asignado cuando se agregaba la empresa nueva.
"""

import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

try:
    from PySide6.QtWidgets import QApplication, QInputDialog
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

    def _abrir_ventana(self, respuesta):
        from backend.gestorEmpresa import GestorEmpresas
        from controladores.empresa_control import EmpresaController
        from ui.main_window import MainWindow

        repo = RepoEnMemoria()
        with mock.patch.object(QInputDialog, "getText", return_value=respuesta):
            ventana = MainWindow(EmpresaController(GestorEmpresas(repo)))
        self.addCleanup(ventana.deleteLater)
        return ventana, repo

    def test_crear_primera_empresa_no_cierra_la_app(self):
        ventana, repo = self._abrir_ventana(("Mi Empresa", True))
        self.assertEqual(ventana.selector_empresa.count(), 1)
        self.assertEqual(ventana.selector_empresa.currentData().nombre, "Mi Empresa")
        self.assertEqual(repo.guardadas, ["Mi Empresa"])

    def test_cancelar_primera_empresa_abre_sin_empresas(self):
        ventana, repo = self._abrir_ventana(("", False))
        self.assertEqual(ventana.selector_empresa.count(), 0)
        self.assertIsNone(repo.guardadas)


if __name__ == "__main__":
    unittest.main()
