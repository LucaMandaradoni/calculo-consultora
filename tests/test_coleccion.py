"""`Coleccion` y las altas y bajas que se apoyan en ella."""

import unittest

from backend.coleccion import Coleccion, ItemNoEncontrado
from backend.empresa import Empresa
from backend.gestorEmpresa import GestorEmpresas
from backend.item_empresa import ItemIdentificable
from controladores.empresa_control import EmpresaController


def _item(id=None):
    return ItemIdentificable({"id": id, "nombre": f"item {id}"})


class TestColeccion(unittest.TestCase):

    def test_numera_desde_uno_y_sigue_al_maximo(self):
        coleccion = Coleccion()
        self.assertEqual(coleccion.agregar(_item()).id, 1)
        self.assertEqual(coleccion.agregar(_item()).id, 2)
        guardada = Coleccion([_item(72), _item(5)])
        self.assertEqual([i.id for i in guardada], [72, 5])     # conserva lo guardado
        self.assertEqual(guardada.agregar(_item()).id, 73)

    def test_buscar(self):
        coleccion = Coleccion([_item(3), _item(8)])
        self.assertIs(coleccion.buscar(8), coleccion[1])
        with self.assertRaises(ItemNoEncontrado):
            coleccion.buscar(4)

    def test_eliminar(self):
        coleccion = Coleccion([_item(3), _item(8)])
        self.assertTrue(coleccion.eliminar(3))
        self.assertFalse(coleccion.eliminar(3))
        self.assertEqual([i.id for i in coleccion], [8])


class RepoEnMemoria:
    def __init__(self):
        self.veces = 0

    def cargar_empresa(self):
        return []

    def guardar_empresas(self, empresas):
        self.veces += 1


class TestAltasYBajas(unittest.TestCase):

    def setUp(self):
        self.repo = RepoEnMemoria()
        self.control = EmpresaController(GestorEmpresas(self.repo))
        self.empresa = self.control.crear_empresa("X", 50, 0)
        self.avisos = []
        self.control.estructura_empresa_cambiada.connect(lambda: self.avisos.append(1))

    def test_cada_tipo_se_agrega_en_su_coleccion_guarda_y_avisa(self):
        c, e = self.control, self.empresa
        rubro = c.crear_rubro(e.id, "Insumos", 100)
        altas = [
            (e.rubros, rubro),
            (e.unidades, c.crear_unidad(e.id, "Local", [10] * 12, [4] * 12, [])),
            (e.componentes_costo, c.crear_componente_costo(e.id, "Flete")),
            (e.cuentas_contables, c.crear_cuenta_contable(e.id, "Alquiler", [7] * 12)),
            (rubro.elementos, c.crear_elemento(rubro, "Harina", 100, 50, 75)),
        ]
        self.assertEqual(len(self.avisos), len(altas))
        self.assertEqual(self.repo.veces, 1 + len(altas))
        for coleccion, item in altas:
            self.assertEqual(item.id, 1)                # cada una numera por separado
            self.assertIs(coleccion[0], item)
        self.assertEqual(rubro.inflacion_del_rubro(), 50)

        for coleccion, item in altas:
            self.assertTrue(c.eliminar_item(coleccion, item))
            self.assertEqual(len(coleccion), 0)
        self.assertEqual(len(self.avisos), 2 * len(altas))
        self.assertFalse(c.eliminar_item(*altas[0]))    # ya no estaba: no avisa
        self.assertEqual(len(self.avisos), 2 * len(altas))

    def test_componente_nuevo_calcula_sobre_la_venta_total(self):
        self.control.crear_unidad(self.empresa.id, "A", [100] * 12, [], [])
        self.control.crear_unidad(self.empresa.id, "B", [200] * 12, [], [])
        flete = self.control.crear_componente_costo(self.empresa.id, "Flete")
        flete.costos.carga_pasada.usar_porcentaje(10)
        self.assertEqual(flete.costos.pasado[0], 30)

    def test_duplicar_un_escenario_no_comparte_ajustes(self):
        original = self.control.crear_escenario(self.empresa, "Uno")
        self.control.agregar_ajuste(original, "ventas", -10, 0, 11)
        copia = self.control.crear_escenario(self.empresa, "Dos", copiar_de=original)
        self.control.quitar_ajuste(copia, 0)
        self.assertEqual((copia.id, copia.nombre), (2, "Dos"))
        self.assertEqual(len(original.ajustes), 1)

    def test_empresas_y_sus_items_vuelven_iguales_del_json(self):
        self.control.crear_unidad(self.empresa.id, "A", [100] * 12, [], [])
        datos = self.empresa.to_dict()
        self.assertEqual(Empresa(datos).to_dict(), datos)


if __name__ == "__main__":
    unittest.main()
