"""Formato argentino de montos y selector de semestre de las tablas."""

import os
import tempfile
import unittest

os.environ.setdefault("CONSULTORA_DATOS", tempfile.mkdtemp())
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from ui.helpers.formato import (  # noqa: E402
    formatear_monto, formatear_porcentaje, formatear_precio, parsear_numero,
)
from ui.helpers.periodo import Periodo  # noqa: E402


class TestFormato(unittest.TestCase):

    def test_monto_con_punto_de_miles(self):
        self.assertEqual(formatear_monto(12345678.9), "12.345.678")
        self.assertEqual(formatear_monto(-9230976), "-9.230.976")
        self.assertEqual(formatear_monto(999.99), "999")

    def test_porcentaje_y_precio_con_coma_decimal(self):
        self.assertEqual(formatear_porcentaje(32), "32,0%")
        self.assertEqual(formatear_porcentaje(4.125, decimales=2), "4,12%")
        self.assertEqual(formatear_precio(1234.5), "$1.234,50")

    def test_lo_formateado_se_vuelve_a_leer(self):
        self.assertEqual(parsear_numero(formatear_monto(88480169)), 88480169)
        self.assertEqual(parsear_numero("32,00%"), 32.0)
        self.assertEqual(parsear_numero("$ 88.480.169,48"), 88480169.48)


class TestPeriodo(unittest.TestCase):

    def test_semestres_y_anio(self):
        p = Periodo()
        p.set_clave("s1")
        self.assertEqual(p.meses(), set(range(6)))
        p.mover(1)
        self.assertEqual(p.clave, "s2")
        self.assertEqual(p.meses(), set(range(6, 12)))
        p.mover(1)
        self.assertEqual(p.clave, "anio")
        self.assertEqual(len(p.meses()), 12)
        p.mover(1)
        self.assertEqual(p.clave, "s1")


if __name__ == "__main__":
    unittest.main()
