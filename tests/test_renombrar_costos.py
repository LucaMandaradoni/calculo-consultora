import unittest

from backend.empresa import Empresa
from backend.gestorEmpresa import GestorEmpresas
from controladores.empresa_control import EmpresaController


class RepoEnMemoria:
    def cargar_empresa(self):
        return [Empresa({"id": 1, "nombre": "X", "margen": 0.3, "rent_neta_deseada_mensual": 0})]

    def guardar_empresas(self, empresas):
        pass


class TestRenombrarEnTablaDeCostos(unittest.TestCase):
    """La tabla de costos mezcla unidades y componentes, que comparten ids."""

    def setUp(self):
        self.control = EmpresaController(GestorEmpresas(RepoEnMemoria()))
        self.empresa = self.control.obtener_empresas()[0]
        self.unidad = self.control.crear_unidad(1, "Local", [], [], [])
        self.componente = self.control.crear_componente_costo(1, "Flete")

    def test_unidad_y_componente_comparten_id(self):
        self.assertEqual(self.unidad.id, self.componente.id)

    def test_renombrar_componente_no_toca_la_unidad(self):
        self.control.renombrar_item(self.componente, "Flete nuevo")
        self.assertEqual(self.unidad.nombre, "Local")
        self.assertEqual(self.componente.nombre, "Flete nuevo")

    def test_renombrar_unidad_desde_costos(self):
        self.control.renombrar_item(self.unidad, "Local centro")
        self.assertEqual(self.unidad.nombre, "Local centro")
        self.assertEqual(self.componente.nombre, "Flete")

    def test_un_nombre_vacio_no_cambia_nada(self):
        self.assertFalse(self.control.renombrar_item(self.unidad, "  "))
        self.assertEqual(self.unidad.nombre, "Local")

    def test_sobrevive_guardar_y_abrir(self):
        self.control.renombrar_item(self.unidad, "Local centro")
        otra = Empresa(self.empresa.to_dict())
        self.assertEqual(otra.unidades[0].nombre, "Local centro")
        self.assertEqual(otra.componentes_costo[0].nombre, "Flete")


if __name__ == "__main__":
    unittest.main()
