"""Pruebas del motor de escenarios de simulacion (sin interfaz grafica)."""

import json
import os
import unittest

from backend.categoria import TODAS
from backend.empresa import Empresa
from backend.escenario_simulado import (
    COSTOS, GASTOS, INFLACION, VENTAS, Ajuste, EscenarioSimulado,
    calcular_resultados, estado_de_resultados, referencia,
)
from backend.serie_mensual import SerieMensual


def empresa_de_prueba(costo_porcentual=False):
    unidad = {
        "id": 1, "nombre": "Servicios",
        "ventas_pasadas": [1000.0] * 12, "costos": [400.0] * 12,
    }
    if costo_porcentual:
        unidad.update({"modo_costos": "porcentaje", "porcentaje_costo": 40})
    return Empresa({
        "id": 1, "nombre": "Prueba", "margen": 50, "rent_neta_deseada_mensual": 0,
        "inflaciones_mensuales": [2.0] * 12, "inflacion_dic_anterior": 2.0,
        "unidades_de_negocio": [unidad, {
            "id": 2, "nombre": "Productos",
            "ventas_pasadas": [500.0] * 12, "costos": [300.0] * 12,
        }],
        "componentes_costo": [{"id": 1, "nombre": "Fletes", "costos": [50.0] * 12}],
        "cuentas_contables": [
            {"id": 1, "nombre": "Alquiler", "gastos_mensuales": [100.0] * 12},
            {"id": 2, "nombre": "Sueldos", "gastos_mensuales": [200.0] * 12},
        ],
    })


def proyeccion_actual(empresa):
    """Lo que hoy muestra la pestaña Proyección (camino del controlador)."""
    return {
        cat.nombre: SerieMensual.sumatoria(
            cat.items(empresa), lambda item, cat=cat: cat.proyectar(empresa, item))
        for cat in TODAS
    }


class TestCostoPorcentualPorUnidad(unittest.TestCase):
    """«% sobre ventas» de una unidad usa SUS ventas, como en la planilla."""

    def empresa(self):
        return Empresa({
            "id": 1, "nombre": "Prueba", "margen": 50, "rent_neta_deseada_mensual": 0,
            "inflaciones_mensuales": [2.0] * 12, "inflacion_dic_anterior": 2.0,
            "unidades_de_negocio": [
                {"id": 1, "nombre": "A", "ventas_pasadas": [1000.0] * 12,
                 "modo_costos": "porcentaje", "porcentaje_costo": 40},
                {"id": 2, "nombre": "B", "ventas_pasadas": [500.0] * 12,
                 "modo_costos": "porcentaje", "porcentaje_costo": 40},
            ],
            "componentes_costo": [{"id": 1, "nombre": "Fletes",
                                   "modo_costos": "porcentaje", "porcentaje_costo": 10}],
            "cuentas_contables": [],
        })

    def test_cada_unidad_sobre_sus_ventas(self):
        empresa = self.empresa()
        a, b = empresa.unidades
        costo_a = empresa.proyectar_costos(a)
        costo_b = empresa.proyectar_costos(b)
        self.assertNotAlmostEqual(costo_a.total(), costo_b.total())
        for mes in range(12):
            self.assertAlmostEqual(costo_a[mes], empresa.proyectar_ventas(a)[mes] * 0.4, places=1)
            self.assertAlmostEqual(costo_b[mes], empresa.proyectar_ventas(b)[mes] * 0.4, places=1)

    def test_componente_sobre_ventas_totales(self):
        empresa = self.empresa()
        fletes = empresa.componentes_costo[0]
        total = empresa.total_ventas_proyectadas()
        for mes in range(12):
            self.assertAlmostEqual(empresa.proyectar_costos(fletes)[mes], total[mes] * 0.1, places=1)

    def test_escenario_coincide_con_la_tabla(self):
        empresa = self.empresa()
        esperado = proyeccion_actual(empresa)
        obtenido = calcular_resultados(empresa)
        self.assertAlmostEqual(obtenido[COSTOS].total(), esperado[COSTOS].total(), places=0)


class TestBase(unittest.TestCase):

    def test_sin_ajustes_es_la_proyeccion(self):
        for porcentual in (False, True):
            empresa = empresa_de_prueba(porcentual)
            esperado = proyeccion_actual(empresa)
            obtenido = EscenarioSimulado({"id": 1, "nombre": "x"}).resultados(empresa)
            for clave in (VENTAS, COSTOS, GASTOS):
                for mes in range(12):
                    self.assertAlmostEqual(obtenido[clave][mes], esperado[clave][mes], places=2)

    def test_datos_reales_del_repo(self):
        ruta = os.path.join(os.path.dirname(__file__), "..", "config", "empresas.json")
        if not os.path.exists(ruta):
            self.skipTest("sin config/empresas.json")
        with open(ruta, encoding="utf-8") as f:
            empresas = [Empresa(e) for e in json.load(f)["empresas"]]
        for empresa in empresas:
            esperado = proyeccion_actual(empresa)
            obtenido = calcular_resultados(empresa)
            for clave in (VENTAS, COSTOS, GASTOS):
                self.assertAlmostEqual(obtenido[clave].total(), esperado[clave].total(),
                                       places=0, msg=f"{empresa.nombre} {clave}")


class TestAjustes(unittest.TestCase):

    def setUp(self):
        self.empresa = empresa_de_prueba()
        self.base = calcular_resultados(self.empresa)

    def escenario(self, *ajustes):
        esc = EscenarioSimulado({"id": 1, "nombre": "x"})
        for a in ajustes:
            esc.agregar_ajuste(a)
        return esc.resultados(self.empresa)

    def test_gastos_menos_10_desde_abril(self):
        r = self.escenario(Ajuste(GASTOS, -10, desde_mes=3))
        for mes in range(12):
            factor = 0.9 if mes >= 3 else 1.0
            self.assertAlmostEqual(r[GASTOS][mes], self.base[GASTOS][mes] * factor, places=6)
        self.assertEqual(r[VENTAS], self.base[VENTAS])

    def test_ajuste_a_una_sola_cuenta(self):
        r = self.escenario(Ajuste(GASTOS, -50, item=referencia("cuenta", 1)))
        alquiler = self.empresa.proyectar_gastos(self.empresa.cuentas_contables[0])
        self.assertAlmostEqual(r[GASTOS].total(), self.base[GASTOS].total() - alquiler.total() / 2)

    def test_ajustes_se_acumulan(self):
        r = self.escenario(Ajuste(VENTAS, -10), Ajuste(VENTAS, -5))
        self.assertAlmostEqual(r[VENTAS].total(), self.base[VENTAS].total() * 0.9 * 0.95)

    def test_costo_porcentual_sigue_a_las_ventas(self):
        empresa = empresa_de_prueba(costo_porcentual=True)
        base = calcular_resultados(empresa)
        esc = EscenarioSimulado({"id": 1, "nombre": "x"})
        esc.agregar_ajuste(Ajuste(VENTAS, -20))
        r = esc.resultados(empresa)
        # Servicios cuesta 40 % de SUS ventas: si bajan 20 %, su costo baja 20 %.
        # Productos y Fletes están en «mes a mes»: no se mueven.
        costo_servicios = empresa.proyectar_costos(empresa.unidades[0]).total()
        self.assertAlmostEqual(base[COSTOS].total() - r[COSTOS].total(),
                               costo_servicios * 0.2, places=1)

    def test_inflacion_suma_puntos(self):
        r = self.escenario(Ajuste(INFLACION, 3))
        empresa = empresa_de_prueba()
        empresa.inflaciones_mensuales = [5.0] * 12
        esperado = calcular_resultados(empresa)
        # La semilla de enero (dic. anterior) no cambia: se compara de febrero en adelante.
        for mes in range(1, 12):
            self.assertAlmostEqual(r[VENTAS][mes], esperado[VENTAS][mes], places=2)
        for mes in range(12):
            self.assertAlmostEqual(r[GASTOS][mes], esperado[GASTOS][mes], places=2)

    def test_estado_de_resultados(self):
        e = estado_de_resultados(self.escenario(Ajuste(COSTOS, -10)))
        self.assertAlmostEqual(e["neta"], e["ventas"] - e["costos"] - e["gastos"])
        self.assertGreater(e["neta"], estado_de_resultados(self.base)["neta"])


class TestPersistencia(unittest.TestCase):

    def test_ida_y_vuelta(self):
        empresa = empresa_de_prueba()
        esc = empresa.agregar_escenario("Recorte")
        esc.agregar_ajuste(Ajuste(GASTOS, -10, desde_mes=3))
        esc.agregar_ajuste(Ajuste(VENTAS, 5, 6, 11, item=referencia("unidad", 2)))
        copia = Empresa(json.loads(json.dumps(empresa.to_dict())))
        self.assertEqual(len(copia.escenarios), 1)
        self.assertEqual(copia.escenarios[0].to_dict(), esc.to_dict())
        self.assertEqual(copia.escenarios[0].resultados(copia), esc.resultados(empresa))

    def test_empresa_vieja_sin_escenarios(self):
        datos = empresa_de_prueba().to_dict()
        datos.pop("escenarios")
        self.assertEqual(Empresa(datos).escenarios, [])

    def test_cierre_de_anio_conserva_escenarios_fuera_del_historial(self):
        empresa = empresa_de_prueba()
        empresa.agregar_escenario("Recorte")
        empresa.cerrar_anio()
        self.assertEqual(len(empresa.escenarios), 1)
        self.assertNotIn("escenarios", empresa.historial[-1])


class TestDescripcion(unittest.TestCase):

    def test_textos(self):
        self.assertEqual(Ajuste(GASTOS, -10, desde_mes=3).describir(),
                         "Gastos de estructura −10 % desde abril")
        self.assertEqual(Ajuste(VENTAS, 5.5).describir(), "Ventas +5,5 % todo el año")
        self.assertEqual(Ajuste(INFLACION, 2, 2, 5).describir(),
                         "Inflación +2 puntos por mes de marzo a junio")
        self.assertEqual(Ajuste(COSTOS, -3, 6, 6, item="unidad:1").describir("Servicios"),
                         "Costos de «Servicios» −3 % solo en julio")


    def test_explicacion_en_lenguaje_simple(self):
        self.assertEqual(Ajuste(GASTOS, -10, desde_mes=3).explicar(),
                         "Los gastos de estructura bajan un 10 % desde abril")
        self.assertEqual(Ajuste(VENTAS, 5.5).explicar(), "Las ventas suben un 5,5 % todo el año")
        self.assertEqual(Ajuste(GASTOS, 20, item="cuenta:2").explicar("Alquiler"),
                         "El gasto «Alquiler» sube un 20 % todo el año")
        self.assertEqual(Ajuste(INFLACION, 2, 2, 5).explicar(),
                         "La inflación es 2 puntos más alta cada mes de marzo a junio "
                         "(si se esperaba 3 %, sería 5 %)")


if __name__ == "__main__":
    unittest.main()
