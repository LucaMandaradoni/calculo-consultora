"""Ventas, costos y gastos se usan igual: `pasado`, `real`, `fijar_mes`, `cerrar_anio`."""

import unittest

from backend.categoria import TODAS
from backend.empresa import Empresa
from backend.gestorEmpresa import GestorEmpresas
from backend.pasado_y_real import PASADO, REAL
from controladores.empresa_control import EmpresaController


class RepoEnMemoria:
    def cargar_empresa(self):
        return [Empresa({
            "id": 1, "nombre": "X", "margen": 50, "rent_neta_deseada_mensual": 0,
            "unidades_de_negocio": [{"id": 1, "nombre": "Local"}],
            "componentes_costo": [{"id": 1, "nombre": "Flete"}],
            "cuentas_contables": [{"id": 1, "nombre": "Alquiler"}]})]

    def guardar_empresas(self, empresas):
        pass


class TestPasadoYReal(unittest.TestCase):

    def setUp(self):
        self.control = EmpresaController(GestorEmpresas(RepoEnMemoria()))
        self.empresa = self.control.obtener_empresas()[0]

    def _cada_dato(self):
        for categoria in TODAS:
            for item in categoria.items(self.empresa):
                yield f"{categoria.nombre} de {item.nombre}", categoria.datos(item)

    def test_cargar_un_mes_y_cerrar_el_anio_es_igual_para_todos(self):
        for nombre, datos in self._cada_dato():
            with self.subTest(nombre):
                self.control.actualizar_mes(self.empresa, datos, PASADO, 2, 100)
                self.control.actualizar_mes(self.empresa, datos, REAL, 3, 250)
                self.assertEqual((datos.pasado[2], datos.pasado[3]), (100, 0))
                self.assertEqual((datos.real[2], datos.real[3]), (0, 250))
        self.empresa.cerrar_anio()
        for nombre, datos in self._cada_dato():
            with self.subTest(nombre):
                self.assertEqual((datos.pasado[2], datos.pasado[3]), (0, 250))
                self.assertTrue(datos.real.esta_vacia())

    def test_el_archivo_guardado_conserva_su_formato(self):
        datos = self.empresa.to_dict()
        self.assertLessEqual({"ventas_pasadas", "ventas_reales", "costos", "costos_reales",
                              "modo_costos", "modo_costos_reales", "porcentaje_costo",
                              "porcentaje_costos_reales"}, set(datos["unidades_de_negocio"][0]))
        self.assertLessEqual({"gastos_mensuales", "gastos_reales"},
                             set(datos["cuentas_contables"][0]))


if __name__ == "__main__":
    unittest.main()
