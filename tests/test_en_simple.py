"""Las tres respuestas en palabras de Tablero › En simple."""

import os
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication

from backend import indicadores as kpi
from controladores.empresa_control import EmpresaController
from ui.tabs.tablero_simple import (
    ESTIMADO, MIXTO, REAL, PaginaEnSimple, datos_cascada, respuestas,
)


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


class TestCascadaRealOEstimada(unittest.TestCase):
    """«¿Adónde va la plata?» no mezcla real y proyectado sin decirlo."""

    def setUp(self):
        self.real = kpi.indicadores(300, 100, 150)    # neta 50
        self.anio = kpi.indicadores(1200, 400, 600)   # neta 200
        self.contexto = dict(tipo=MIXTO, real=self.real, etiqueta_real="Ene–mar 2026",
                             etiqueta_periodo="Ene–dic 2026",
                             mezcla="3 meses reales + 9 proyectados")

    def test_mixto_real_usa_solo_los_meses_cerrados(self):
        d = datos_cascada(self.anio, REAL, **self.contexto)
        self.assertEqual(d["p"]["neta"], 50)
        self.assertFalse(d["estimado"])
        self.assertIn("Ene–mar 2026, meses cerrados", d["subtitulo"])

    def test_mixto_estimado_usa_todo_y_lo_rotula(self):
        d = datos_cascada(self.anio, ESTIMADO, **self.contexto)
        self.assertEqual(d["p"]["neta"], 200)
        self.assertTrue(d["estimado"])
        self.assertIn("Ene–dic 2026, estimado (3 meses reales + 9 proyectados)", d["subtitulo"])
        self.assertNotEqual(d["titulo"],
                            datos_cascada(self.anio, REAL, **self.contexto)["titulo"])

    def test_con_una_sola_vista_posible_manda_el_periodo(self):
        d = datos_cascada(self.anio, REAL, ESTIMADO, etiqueta_periodo="Ene–dic 2026")
        self.assertTrue(d["estimado"])
        self.assertIn("todo proyectado", d["subtitulo"])
        self.assertFalse(datos_cascada(self.anio, ESTIMADO, REAL)["estimado"])

    def test_avisa_si_un_mes_cerrado_se_completo_con_proyeccion(self):
        aviso = "Faltan datos de gastos (mar): se completaron con la proyección."
        d = datos_cascada(self.anio, REAL, aviso_completado=aviso, **self.contexto)
        self.assertIn(aviso, d["subtitulo"])

    def test_botones_y_vuelta_a_lo_real(self):
        QApplication.instance() or QApplication([])
        pagina = PaginaEnSimple()
        pagina.show()
        pagina.pintar(self.anio, **self.contexto)
        real, estimado = pagina.botones_vista[REAL], pagina.botones_vista[ESTIMADO]
        self.assertTrue(real.isVisible() and real.isChecked())
        self.assertEqual(pagina.cascada.ventas, 300)
        estimado.click()
        self.assertTrue(estimado.isChecked() and not real.isChecked())
        self.assertEqual(pagina.cascada.ventas, 1200)
        # Al irse y volver, abre de nuevo en lo real.
        pagina.hide()
        pagina.show()
        self.assertEqual(pagina.cascada.ventas, 300)
        # Con todo real o todo proyectado no hay nada que elegir.
        pagina.pintar(self.anio, tipo=ESTIMADO, etiqueta_periodo="Ene–dic 2026")
        self.assertFalse(real.isVisible() or estimado.isVisible())
        self.assertTrue(pagina.cascada.estimado)


class TestMesesCompletadosConProyeccion(unittest.TestCase):

    def test_marca_la_categoria_que_falta_en_un_mes_con_ventas(self):
        class Control(EmpresaController):
            def __init__(self):
                pass

            def resumen_series(self, empresa, modo):
                return {"ventas": [100] * 12, "costos": [40] * 12, "gastos": [30] * 12}

            def serie_real_total(self, empresa, categoria):
                cargados = {"ventas": 2, "costos": 2, "gastos": 1}[str(categoria)]
                valor = {"ventas": 100, "costos": 40, "gastos": 30}[str(categoria)]
                return [valor] * cargados + [0] * (12 - cargados)

        datos = Control().tablero(None)
        self.assertEqual(datos["meses_reales"], [0, 1])
        self.assertEqual(datos["completados"], {1: ["gastos"]})


if __name__ == "__main__":
    unittest.main()
