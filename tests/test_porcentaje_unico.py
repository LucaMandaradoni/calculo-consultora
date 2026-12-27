"""
El % de un costo se carga una sola vez, en «Datos», y lo usan la proyección
económica y el presupuesto real.
"""

import unittest

from backend.empresa import Empresa


def _empresa(costo_local=None, costo_flete=None, **otros):
    local = {"id": 1, "nombre": "Local", "ventas_pasadas": [1000] * 12,
             "ventas_reales": [2000, 3000] + [0] * 10,
             "modo_costos": "porcentaje", "porcentaje_costo": 40}
    otra = {"id": 2, "nombre": "Online", "ventas_pasadas": [500] * 12,
            "ventas_reales": [1000] + [0] * 11, "costos": [200] * 12}
    flete = {"id": 1, "nombre": "Flete", "modo_costos": "porcentaje", "porcentaje_costo": 10}
    return Empresa({
        "id": 1, "nombre": "X", "margen": 50, "rent_neta_deseada_mensual": 0,
        "unidades_de_negocio": [{**local, **(costo_local or {})}, otra],
        "componentes_costo": [{**flete, **(costo_flete or {})}], **otros})


class TestUnSoloPorcentaje(unittest.TestCase):

    def test_el_costo_real_se_completa_con_el_porcentaje_de_datos(self):
        e = _empresa()
        self.assertEqual(e.unidades[0].obtener_costos_reales().lista()[:3], [800, 1200, 0])
        # Un componente, sobre las ventas reales de todas las unidades.
        self.assertEqual(e.componentes_costo[0].obtener_costos_reales().lista()[:3], [300, 300, 0])

    def test_cambiarlo_en_datos_cambia_proyeccion_y_real(self):
        e = _empresa()
        local = e.unidades[0]
        local.porcentaje_costo = 50
        self.assertEqual(local.obtener_costos_reales()[0], 1000)
        self.assertEqual(e.proyectar_costos(local)[0], 500)

    def test_en_mes_a_mes_el_real_es_solo_lo_cargado(self):
        e = _empresa()
        e.unidades[1].cargar_costo_real(0, 333)
        self.assertEqual(e.unidades[1].obtener_costos_reales().lista()[:2], [333, 0])

    def test_un_importe_cargado_manda_y_al_borrarlo_vuelve_el_porcentaje(self):
        local = _empresa().unidades[0]
        local.cargar_costo_real(0, 950)
        self.assertEqual(local.obtener_costos_reales().lista()[:2], [950, 1200])
        local.cargar_costo_real(0, 0)
        self.assertEqual(local.obtener_costos_reales()[0], 800)

    def test_confirmar_la_celda_sin_cambiarla_no_la_fija(self):
        local = _empresa().unidades[0]
        local.cargar_costo_real(0, 800.0)
        local.porcentaje_costo = 50
        self.assertEqual(local.obtener_costos_reales()[0], 1000)


class TestArchivosAnteriores(unittest.TestCase):
    """Antes el costo real guardaba su propio modo y su propio %."""

    def test_un_porcentaje_real_distinto_pasa_a_ser_el_de_datos(self):
        e = _empresa({"modo_costos_reales": "porcentaje", "porcentaje_costos_reales": 55,
                      "costos_reales": [7] * 12})
        self.assertEqual(e.unidades[0].obtener_costos_reales().lista()[:3], [800, 1200, 0])

    def test_los_importes_reales_cargados_se_conservan(self):
        e = _empresa({"modo_costos_reales": "manual", "costos_reales": [950] + [0] * 11})
        self.assertEqual(e.unidades[0].obtener_costos_reales().lista()[:2], [950, 1200])

    def test_sin_porcentaje_en_datos_lo_calculado_queda_como_importe(self):
        e = _empresa({"modo_costos": "manual", "costos": [1] * 12,
                      "modo_costos_reales": "porcentaje", "porcentaje_costos_reales": 55})
        self.assertEqual(e.unidades[0].obtener_costos_reales().lista()[:3], [1100, 1650, 0])

    def test_guardar_y_abrir_no_cambia_nada(self):
        e = _empresa()
        e.unidades[0].cargar_costo_real(1, 999)
        otra = Empresa(e.to_dict())
        self.assertEqual(otra.unidades[0].obtener_costos_reales(),
                         e.unidades[0].obtener_costos_reales())
        self.assertEqual(otra.to_dict(), e.to_dict())

    def test_un_anio_ya_cerrado_conserva_sus_numeros(self):
        foto = _empresa({"modo_costos_reales": "porcentaje", "porcentaje_costos_reales": 55},
                        {"modo_costos_reales": "manual", "costos_reales": [70] + [0] * 11},
                        anio=2025)
        self.assertEqual(foto.unidades[0].obtener_costos_reales().redondeada().lista()[:2], [1100, 1650])
        self.assertEqual(foto.componentes_costo[0].obtener_costos_reales().lista()[:2], [70, 0])


class TestCierreDeAnio(unittest.TestCase):

    def test_una_fila_en_porcentaje_sigue_en_porcentaje(self):
        e = _empresa()
        e.cerrar_anio()
        local, flete = e.unidades[0], e.componentes_costo[0]
        self.assertEqual((local.modo_costos, local.porcentaje_costo), ("porcentaje", 40))
        self.assertEqual(local.obtener_costos().lista()[:3], [800, 1200, 0])
        self.assertEqual(flete.obtener_costos().lista()[:3], [300, 300, 0])

    def test_con_importes_cargados_pasan_los_costos_reales_exactos(self):
        e = _empresa()
        e.unidades[0].cargar_costo_real(0, 950)
        e.cerrar_anio()
        self.assertEqual(e.unidades[0].modo_costos, "manual")
        self.assertEqual(e.unidades[0].obtener_costos().lista()[:3], [950, 1200, 0])
        self.assertTrue(e.unidades[0].obtener_costos_reales().esta_vacia())

    def test_el_historial_muestra_los_costos_del_anio_cerrado(self):
        e = _empresa()
        antes = e.unidades[0].obtener_costos_reales()
        e.cerrar_anio()
        self.assertEqual(Empresa(e.historial[-1]).unidades[0].obtener_costos_reales(), antes)


if __name__ == "__main__":
    unittest.main()
