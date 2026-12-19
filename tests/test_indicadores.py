"""Pruebas de los KPIs del tablero y del punto de equilibrio (sin interfaz)."""

import unittest

from backend.empresa import Empresa
from backend.indicadores import (
    cascada, de_cada_100, equilibrio_en_el_dia_a_dia, indicadores,
    indicadores_acumulados, indicadores_del_periodo, indicadores_por_mes,
)


def series(ventas, costos, gastos):
    return {"ventas": ventas, "costos": costos, "gastos": gastos}


class TestIndicadores(unittest.TestCase):

    def test_margenes_y_punto_de_equilibrio(self):
        r = indicadores(1000.0, 600.0, 300.0)
        self.assertAlmostEqual(r["bruto"], 400.0)
        self.assertAlmostEqual(r["margen_bruto"], 0.4)
        self.assertAlmostEqual(r["neta"], 100.0)
        self.assertAlmostEqual(r["margen_neto"], 0.1)
        # 300 / 0,4 = 750: con esa venta el margen bruto paga justo los gastos.
        self.assertAlmostEqual(r["equilibrio"], 750.0)
        self.assertAlmostEqual(r["cobertura"], 1000 / 750)

    def test_con_la_venta_de_equilibrio_la_ganancia_da_cero(self):
        r = indicadores(1000.0, 600.0, 300.0)
        venta = r["equilibrio"]
        costo = venta * (1 - r["margen_bruto"])
        self.assertAlmostEqual(indicadores(venta, costo, 300.0)["neta"], 0.0)

    def test_coincide_con_el_markup_si_los_costos_son_precio_mas_markup(self):
        # Markup 50 % sobre el costo -> margen = 0,5 / 1,5 = 33,3 %.
        r = indicadores(1500.0, 1000.0, 200.0)
        self.assertAlmostEqual(r["margen_bruto"], 0.5 / 1.5)
        self.assertAlmostEqual(r["equilibrio"], 200.0 / (0.5 / 1.5))

    def test_sin_margen_no_hay_equilibrio(self):
        self.assertIsNone(indicadores(1000.0, 1000.0, 100.0)["equilibrio"])
        self.assertIsNone(indicadores(1000.0, 1200.0, 100.0)["equilibrio"])
        sin_ventas = indicadores(0.0, 0.0, 100.0)
        self.assertIsNone(sin_ventas["equilibrio"])
        self.assertIsNone(sin_ventas["margen_bruto"])
        self.assertIsNone(sin_ventas["cobertura"])

    def test_periodo_suma_los_meses_y_no_promedia_margenes(self):
        s = series([1000.0, 2000.0] + [0.0] * 10,
                   [500.0, 1600.0] + [0.0] * 10,
                   [300.0, 300.0] + [0.0] * 10)
        r = indicadores_del_periodo(s, 0, 1)
        self.assertAlmostEqual(r["ventas"], 3000.0)
        self.assertAlmostEqual(r["margen_bruto"], 900.0 / 3000.0)
        self.assertAlmostEqual(r["equilibrio"], 600.0 / 0.3)

    def test_por_mes_y_acumulado(self):
        s = series([1000.0] * 12, [600.0] * 12, [300.0] * 12)
        por_mes = indicadores_por_mes(s)
        self.assertEqual(len(por_mes), 12)
        self.assertAlmostEqual(por_mes[5]["equilibrio"], 750.0)
        acum = indicadores_acumulados(s, 2, 4)
        self.assertEqual(len(acum), 3)
        self.assertAlmostEqual(acum[0]["ventas"], 1000.0)
        self.assertAlmostEqual(acum[2]["ventas"], 3000.0)
        self.assertAlmostEqual(acum[2]["equilibrio"], 2250.0)



class TestEnSimple(unittest.TestCase):
    """Los mismos números que las calculadoras de ejemplo de la contadora."""

    def setUp(self):
        # Mes con margen de contribución 35 % y $1.330.000 de fijos (con sueldo).
        self.p = indicadores(4_200_000.0, 2_730_000.0, 1_330_000.0)

    def test_de_cada_100(self):
        self.assertAlmostEqual(de_cada_100(self.p["bruto"], self.p["ventas"]), 35.0)
        self.assertAlmostEqual(de_cada_100(self.p["costos"], self.p["ventas"]), 65.0)
        self.assertIsNone(de_cada_100(10.0, 0.0))

    def test_cascada_suma_lo_que_queda(self):
        pasos = cascada(self.p)
        self.assertEqual([c for c, _v, _t in pasos],
                         ["ventas", "costos", "bruto", "gastos", "neta"])
        self.assertAlmostEqual(pasos[0][1] + pasos[1][1], pasos[2][1])
        self.assertAlmostEqual(pasos[2][1] + pasos[3][1], pasos[4][1])
        self.assertAlmostEqual(pasos[4][1], 140_000.0)

    def test_equilibrio_por_dia_y_en_cantidad_de_ventas(self):
        r = equilibrio_en_el_dia_a_dia(self.p, 1, 26, 15_000.0)
        self.assertAlmostEqual(r["por_mes"], 3_800_000.0)
        self.assertAlmostEqual(r["por_dia"], 3_800_000.0 / 26)
        self.assertAlmostEqual(r["ventas_mes"], 3_800_000.0 / 15_000)  # 253,3 → 254
        self.assertAlmostEqual(r["ventas_dia"], 3_800_000.0 / 15_000 / 26)
        self.assertAlmostEqual(r["actual_por_dia"], 4_200_000.0 / 26)

    def test_periodo_de_varios_meses_se_lleva_a_un_mes_promedio(self):
        anio = indicadores(4_200_000.0 * 12, 2_730_000.0 * 12, 1_330_000.0 * 12)
        r = equilibrio_en_el_dia_a_dia(anio, 12, 26, 0.0)
        self.assertAlmostEqual(r["por_mes"], 3_800_000.0)
        self.assertIsNone(r["ventas_mes"])
        self.assertIsNone(r["ventas_dia"])

    def test_sin_margen_no_hay_equilibrio_en_el_dia_a_dia(self):
        p = indicadores(1000.0, 1000.0, 100.0)
        self.assertIsNone(equilibrio_en_el_dia_a_dia(p, 1, 26, 10.0))

    def test_la_empresa_guarda_venta_promedio_y_dias(self):
        datos = {"nombre": "X", "id": 1, "margen": 30, "rent_neta_deseada_mensual": 0}
        empresa = Empresa(datos)
        self.assertEqual(empresa.venta_promedio, 0.0)
        self.assertEqual(empresa.dias_venta_mes, 26)
        empresa.cambiar_venta_promedio(15000)
        empresa.cambiar_dias_venta_mes(20)
        copia = Empresa(empresa.to_dict())
        self.assertEqual(copia.venta_promedio, 15000.0)
        self.assertEqual(copia.dias_venta_mes, 20)


if __name__ == "__main__":
    unittest.main()
