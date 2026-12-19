import unittest

from backend.empresa import Empresa


def _empresa():
    e = Empresa({"id": 1, "nombre": "X", "margen": 0.3, "rent_neta_deseada_mensual": 0})
    e.agregar_unidad("Local", e.generar_id(e.unidades), [0] * 12, [0] * 12, [0] * 12)
    e.agregar_componente_costo("Flete", e.generar_id(e.componentes_costo))
    return e


class TestRenombrarEnTablaDeCostos(unittest.TestCase):
    def test_unidad_y_componente_comparten_id(self):
        e = _empresa()
        self.assertEqual(e.unidades[0].id, e.componentes_costo[0].id)

    def test_renombrar_componente_no_toca_la_unidad(self):
        e = _empresa()
        comp = e.componentes_costo[0]
        e.buscar_item(comp.id, e.coleccion_de_costo(comp)).cambiarse_nombre("Flete nuevo")
        self.assertEqual(e.unidades[0].nombre, "Local")
        self.assertEqual(comp.nombre, "Flete nuevo")

    def test_renombrar_unidad_desde_costos(self):
        e = _empresa()
        uni = e.unidades[0]
        e.buscar_item(uni.id, e.coleccion_de_costo(uni)).cambiarse_nombre("Local centro")
        self.assertEqual(uni.nombre, "Local centro")
        self.assertEqual(e.componentes_costo[0].nombre, "Flete")

    def test_sobrevive_guardar_y_abrir(self):
        e = _empresa()
        uni = e.unidades[0]
        e.buscar_item(uni.id, e.coleccion_de_costo(uni)).cambiarse_nombre("Local centro")
        otra = Empresa(e.to_dict())
        self.assertEqual(otra.unidades[0].nombre, "Local centro")
        self.assertEqual(otra.componentes_costo[0].nombre, "Flete")


if __name__ == "__main__":
    unittest.main()
