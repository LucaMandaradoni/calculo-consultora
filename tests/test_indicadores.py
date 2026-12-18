"""Pruebas de los KPIs del tablero y del punto de equilibrio (sin interfaz)."""

import unittest

from backend.indicadores import (
    indicadores, indicadores_acumulados, indicadores_del_periodo, indicadores_por_mes,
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


if __name__ == "__main__":
    unittest.main()
