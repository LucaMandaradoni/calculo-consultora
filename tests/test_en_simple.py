"""Las tres respuestas en palabras de Tablero › En simple."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from backend import indicadores as kpi
from ui.tabs.tablero_simple import ESTIMADO, MIXTO, respuestas


class TestRespuestas(unittest.TestCase):

    def test_gana_y_cubre_el_equilibrio(self):
        p = kpi.indicadores(1000, 300, 280)   # bruto 700 (70%), neta 420, PE 400
        u = kpi.indicadores(100, 37, 22)
        r = respuestas(p, u=u, etiqueta_u="Mar")
        self.assertEqual(r["ganancia"]["valor"], "Sí, $420")
        self.assertEqual(r["ganancia"]["color"], "exito")
        self.assertIn("$42 de cada $100", r["ganancia"]["texto"])
        self.assertTrue(r["ganancia"]["pie"].startswith("Mar: $41"))
        self.assertEqual(r["margen"]["valor"], "$70 de cada $100")
        self.assertEqual(r["margen"]["pie"], "Mar: $63 de cada $100")
        self.assertEqual(r["equilibrio"]["valor"], "Sí, y te sobró")
        self.assertIn("2,5 veces", r["equilibrio"]["texto"])

    def test_pierde_plata(self):
        p = kpi.indicadores(1000, 800, 300)   # bruto 200 (20%), neta −100, PE 1500
        r = respuestas(p)
        self.assertEqual(r["ganancia"]["valor"], "No, perdiste $100")
        self.assertEqual(r["ganancia"]["color"], "peligro")
        self.assertEqual(r["equilibrio"]["valor"], "No, faltaron $500")
        self.assertEqual(r["ganancia"]["pie"], "")

    def test_vende_bajo_costo(self):
        p = kpi.indicadores(1000, 1200, 100)
        r = respuestas(p)
        self.assertEqual(r["margen"]["valor"], "Nada")
        self.assertEqual(r["equilibrio"]["valor"], "No")

    def test_mezcla_real_y_proyectado_no_afirma_lo_proyectado(self):
        # Ene–mar real gana poco; el año con la proyección ganaría más.
        real = kpi.indicadores(300, 100, 150)    # neta 50
        anio = kpi.indicadores(1200, 400, 600)   # neta 200
        r = respuestas(anio, tipo=MIXTO, real=real, etiqueta_real="Ene–mar",
                       etiqueta_periodo="Ene–dic")
        self.assertEqual(r["ganancia"]["valor"], "Sí, $50")
        self.assertTrue(r["ganancia"]["texto"].startswith("Ene–mar, meses cerrados: "))
        self.assertIn("Cierre estimado ene–dic", r["ganancia"]["pie"])
        self.assertIn("ganarías $200", r["ganancia"]["pie"])
        self.assertIn("cubrirías los gastos", r["equilibrio"]["pie"])

    def test_mezcla_donde_lo_real_pierde(self):
        real = kpi.indicadores(100, 80, 50)      # neta −30
        anio = kpi.indicadores(1200, 400, 600)
        r = respuestas(anio, tipo=MIXTO, real=real, etiqueta_real="Ene",
                       etiqueta_periodo="Ene–dic")
        self.assertEqual(r["ganancia"]["valor"], "No, perdiste $30")
        self.assertIn("ganarías", r["ganancia"]["pie"])

    def test_todo_proyectado_va_en_condicional(self):
        p = kpi.indicadores(1000, 300, 280)
        r = respuestas(p, tipo=ESTIMADO)
        self.assertEqual(r["ganancia"]["valor"], "Ganarías $420")
        self.assertTrue(r["ganancia"]["texto"].startswith("Estimado (proyección): "))
        self.assertEqual(r["equilibrio"]["valor"], "Sí, cubrirías todo")
        self.assertEqual(r["ganancia"]["pie"], "")

    def test_nombra_el_anio(self):
        p = kpi.indicadores(1000, 300, 280)
        r = respuestas(p, etiqueta_periodo="Ene–mar 2026")
        self.assertTrue(r["ganancia"]["texto"].startswith("Ene–mar 2026: te quedan"))
        r = respuestas(p, tipo=ESTIMADO, etiqueta_periodo="Ene–dic 2026")
        self.assertTrue(r["ganancia"]["texto"].startswith("Estimado ene–dic 2026 (proyección)"))

    def test_sin_ventas(self):
        r = respuestas(kpi.indicadores(0, 0, 50))
        for clave in ("ganancia", "margen", "equilibrio"):
            self.assertEqual(r[clave]["valor"], "Sin ventas")


if __name__ == "__main__":
    unittest.main()
