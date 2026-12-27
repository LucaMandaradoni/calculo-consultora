"""`Proyector`: calcula leyendo la empresa, sin modificarla."""

import unittest

from backend.empresa import Empresa
from backend.escenario_simulado import COSTOS, VENTAS, Ajuste, EscenarioSimulado, ProyectorSimulado
from backend.proyector import Proyector


def _empresa():
    return Empresa({
        "id": 1, "nombre": "X", "margen": 50, "rent_neta_deseada_mensual": 1000,
        "moneda_ganancia": "ARS",
        "inflaciones_mensuales": [2.0] * 12, "inflacion_dic_anterior": 2.0,
        "inflaciones_mensuales_reales": [5.0] * 12,
        "unidades_de_negocio": [
            {"id": 1, "nombre": "A", "ventas_pasadas": [1000.0] * 12,
             "modo_costos": "porcentaje", "porcentaje_costo": 40},
            {"id": 2, "nombre": "B", "ventas_pasadas": [500.0] * 12, "costos": [300.0] * 12}],
        "componentes_costo": [{"id": 1, "nombre": "Fletes",
                               "modo_costos": "porcentaje", "porcentaje_costo": 10}],
        "cuentas_contables": [{"id": 1, "nombre": "Alquiler", "gastos_mensuales": [100.0] * 12}],
    })


class TestProyector(unittest.TestCase):

    def setUp(self):
        self.empresa = _empresa()

    def test_no_modifica_la_empresa(self):
        antes, objetivo = self.empresa.to_dict(), dict(self.empresa.proyeccion)
        escenario = EscenarioSimulado({"ajustes": [{"que": "ventas", "valor": -10}]})
        for proyector in (Proyector(self.empresa), ProyectorSimulado(self.empresa, escenario)):
            for unidad in self.empresa.unidades:
                proyector.ventas(unidad)
            for item in self.empresa.items_costo():
                proyector.costos(item)
            proyector.gastos(self.empresa.cuentas_contables[0])
            proyector.objetivo_de_venta()
        self.assertEqual(self.empresa.to_dict(), antes)
        self.assertEqual(self.empresa.proyeccion, objetivo)

    def test_la_empresa_delega_en_el_proyector(self):
        real = self.empresa.escenario_real()
        for inflacion in (None, real):
            proyector = Proyector(self.empresa, inflacion)
            unidad, cuenta = self.empresa.unidades[0], self.empresa.cuentas_contables[0]
            self.assertEqual(self.empresa.proyectar_ventas(unidad, inflacion), proyector.ventas(unidad))
            self.assertEqual(self.empresa.proyectar_gastos(cuenta, inflacion), proyector.gastos(cuenta))
            self.assertEqual(self.empresa.total_ventas_proyectadas(inflacion), proyector.total_ventas())
            for item in self.empresa.items_costo():
                self.assertEqual(self.empresa.proyectar_costos(item, inflacion), proyector.costos(item))

    def test_cada_inflacion_da_su_proyeccion(self):
        unidad = self.empresa.unidades[0]
        proyectada = Proyector(self.empresa).ventas(unidad)
        real = Proyector(self.empresa, self.empresa.escenario_real()).ventas(unidad)
        self.assertEqual(proyectada[1], 1020.0)
        self.assertEqual(real[1], 1050.0)

    def test_simulado_calcula_el_porcentaje_sobre_ventas_ajustadas(self):
        a, b = self.empresa.unidades
        fletes = self.empresa.componentes_costo[0]
        escenario = EscenarioSimulado({})
        escenario.agregar_ajuste(Ajuste(VENTAS, -50, item=a.referencia()))
        escenario.agregar_ajuste(Ajuste(COSTOS, 100, item=fletes.referencia()))
        simulado = ProyectorSimulado(self.empresa, escenario)
        self.assertAlmostEqual(simulado.ventas(a)[0], 510.0)
        self.assertAlmostEqual(simulado.costos(a)[0], 510.0 * 0.4)
        self.assertAlmostEqual(simulado.costos(b)[0], 306.0)        # mes a mes: no cambia
        # Fletes: 10 % de la venta total ajustada, y encima +100 %.
        self.assertAlmostEqual(simulado.costos(fletes)[0], (510.0 + 510.0) * 0.1 * 2)

    def test_el_crecimiento_es_un_porcentaje(self):
        unidad = self.empresa.unidades[0]           # 1000 por mes, inflación 2 %
        for crecimiento, esperado in ((-10, 918.0), (-0.5, 1014.9), (0.5, 1025.1),
                                      (1, 1030.2), (10, 1122.0), (-100, 0.0)):
            unidad.crecimiento = crecimiento
            self.assertAlmostEqual(Proyector(self.empresa).ventas(unidad)[1], esperado,
                                   msg=f"{crecimiento} %")

    def test_inflacion_menor_a_uno_o_negativa(self):
        self.empresa.inflaciones_mensuales = [0.9, -0.5] + [0.0] * 10
        ventas = Proyector(self.empresa).ventas(self.empresa.unidades[0])
        self.assertAlmostEqual(ventas[1], 1009.0)
        self.assertAlmostEqual(ventas[2], 995.0)

    def test_escenario_con_inflacion_no_altera_diciembre_anterior(self):
        simulada = self.empresa.escenario_proyectado().con_puntos_extra([1.0] * 12)
        ventas = Proyector(self.empresa, simulada).ventas(self.empresa.unidades[0])
        self.assertAlmostEqual(ventas[0], 1020.0)   # enero: diciembre anterior, 2 %
        self.assertAlmostEqual(ventas[1], 1030.0)

    def test_sin_margen_no_hay_objetivo(self):
        self.empresa.cambiar_margen(0)
        self.empresa.calcular_proyeccion()
        self.assertEqual(self.empresa.proyeccion["ventas_anuales"], 0)
        self.assertEqual(self.empresa.proyeccion["ventas_mensuales"], [0] * 12)


if __name__ == "__main__":
    unittest.main()
