"""Pruebas de los datos que vienen de afuera: IPC, dolar blue y planilla de la consultora."""

import json
import os
import tempfile
import unittest
import urllib.error
from unittest import mock

from backend import datos_externos as de
from backend.empresa import Empresa

RESPUESTA_INDEC = json.dumps({"data": [
    ["2026-09-01", 0.01933610203208236],
    ["2026-08-01", 0.016592064235202875],
    ["2025-12-01", 0.0275],
]})
RESPUESTA_ARGENTINADATOS = json.dumps([
    {"fecha": "2026-08-31", "valor": 1.7},
    {"fecha": "2026-10-31", "valor": 2.1},
])
RESPUESTA_DOLARAPI = json.dumps({"moneda": "USD", "casa": "blue", "compra": 1670,
                                 "venta": 1690, "fechaActualizacion": "2026-12-20T18:03:00.000Z"})
RESPUESTA_BLUELYTICS = json.dumps({"blue": {"value_avg": 1680.0, "value_sell": 1700.0},
                                   "last_update": "2026-12-18T19:55:12-03:00"})
PLANILLA = (
    "Dato,Período,Rubro,Valor\n"
    "inflacion_rubro,2025,Gastronomía,\"30,5\"\n"
    "inflacion_rubro,2026,Gastronomía,35\n"
    "inflacion_rubro,2026,Comercio,28\n"
    "IPC,11/2026,,\"2,4\"\n"
    "ipc proyectado,2026-12,,2\n"
    "nota de la contadora,,,\n"
)

URL_PLANILLA = "https://docs.google.com/x/pub?output=csv"


def descargador(respuestas):
    def descargar(url):
        respuesta = respuestas.get(url)
        if isinstance(respuesta, Exception):
            raise respuesta
        if respuesta is None:
            raise urllib.error.URLError("sin red")
        return respuesta
    return descargar


TODAS = {
    de.URL_INDEC: RESPUESTA_INDEC,
    de.URL_ARGENTINADATOS: RESPUESTA_ARGENTINADATOS,
    de.URL_DOLARAPI: RESPUESTA_DOLARAPI,
    de.URL_BLUELYTICS: RESPUESTA_BLUELYTICS,
    URL_PLANILLA: PLANILLA,
}
CONFIG = {"planilla_consultora_csv": URL_PLANILLA, "permitir_editar_inflacion": False}


def empresa(anio=2026, **extra):
    datos = {"id": 1, "nombre": "Prueba", "margen": 50, "rent_neta_deseada_mensual": 0,
             "anio_base": anio}
    datos.update(extra)
    return Empresa(datos)


class TestLectores(unittest.TestCase):

    def test_indec_pasa_la_fraccion_a_porcentaje_con_un_decimal(self):
        ipc = de.leer_indec(RESPUESTA_INDEC)["ipc"]
        self.assertEqual(ipc["2026-09"], 1.9)
        self.assertEqual(ipc["2026-08"], 1.7)

    def test_dolar_toma_el_valor_de_venta(self):
        self.assertEqual(de.leer_dolarapi(RESPUESTA_DOLARAPI)["dolar_blue"]["valor"], 1690.0)
        self.assertEqual(de.leer_bluelytics(RESPUESTA_BLUELYTICS)["dolar_blue"]["valor"], 1700.0)

    def test_numeros_a_la_argentina(self):
        self.assertEqual(de.leer_numero("2,5"), 2.5)
        self.assertEqual(de.leer_numero("2.5"), 2.5)
        self.assertEqual(de.leer_numero("1.690"), 1690.0)
        self.assertEqual(de.leer_numero("1.690,50"), 1690.5)
        self.assertEqual(de.leer_numero("$ 1,690.50"), 1690.5)
        self.assertEqual(de.leer_numero("3,1 %"), 3.1)
        self.assertIsNone(de.leer_numero(""))
        self.assertIsNone(de.leer_numero("abc"))

    def test_periodos(self):
        for texto in ("2026-11", "2026-11-01", "11/2026", "1/11/2026", "nov-2026",
                      "Noviembre 2026", "nov-26"):
            self.assertEqual(de.leer_periodo(texto), "2026-11", texto)
        self.assertIsNone(de.leer_periodo("2026"))
        self.assertIsNone(de.leer_periodo("13/2026"))

    def test_planilla_de_la_consultora(self):
        datos = de.leer_planilla_consultora(PLANILLA)
        self.assertEqual(datos["inflacion_rubro"]["Gastronomía"], {"2025": 30.5, "2026": 35.0})
        self.assertEqual(datos["ipc"], {"2026-11": 2.4})
        self.assertEqual(datos["ipc_proyectado"], {"2026-12": 2.0})

    def test_planilla_sin_columnas_obligatorias(self):
        with self.assertRaises(ValueError):
            de.leer_planilla_consultora("a,b\n1,2\n")


class TestConsultaYCopiaLocal(unittest.TestCase):

    def test_une_las_fuentes_y_la_consultora_pisa(self):
        cache = de.consultar(config=CONFIG, descargar=descargador(TODAS))
        datos = de.DatosExternos(cache, CONFIG)
        # El INDEC pisa a ArgentinaDatos en el mes que tienen los dos...
        self.assertEqual(datos.ipc["2026-08"][0], 1.7)
        self.assertEqual(datos.ipc["2026-08"][1].fuente, "indec")
        # ...ArgentinaDatos completa los meses que datos.gob.ar todavia no subio...
        self.assertEqual(datos.ipc["2026-10"][0], 2.1)
        # ...y la planilla de la consultora pisa a todos.
        self.assertEqual(datos.ipc["2026-11"][1].fuente, "consultora")
        # DolarApi pisa a Bluelytics.
        self.assertEqual(datos.dolar_blue[0], 1690.0)
        self.assertEqual(datos.rubros(), ["Comercio", "Gastronomía"])
        self.assertEqual(datos.fuentes_con_error(), [])

    def test_sin_internet_conserva_la_copia_anterior(self):
        anterior = de.consultar(config=CONFIG, descargar=descargador(TODAS))
        nueva = de.consultar(anterior, CONFIG, descargar=descargador({}))
        datos = de.DatosExternos(nueva, CONFIG)
        self.assertEqual(datos.dolar_blue[0], 1690.0)
        self.assertEqual(datos.ipc["2026-09"][0], 1.9)
        self.assertEqual(len(datos.fuentes_con_error()), 5)
        self.assertIn("sin conexión", datos.fuentes_con_error()[0][1])
        # La fecha que se muestra es la de la ultima consulta que funciono.
        self.assertEqual(datos.ultima_consulta_ok(), de.DatosExternos(anterior).ultima_consulta_ok())

    def test_una_fuente_rota_no_frena_a_las_demas(self):
        respuestas = dict(TODAS)
        respuestas[de.URL_DOLARAPI] = "<html>error</html>"
        datos = de.DatosExternos(de.consultar(config=CONFIG, descargar=descargador(respuestas)))
        self.assertEqual(datos.dolar_blue[0], 1700.0)         # vino de Bluelytics
        self.assertEqual([n for n, _ in datos.fuentes_con_error()], ["DolarApi"])

    def test_sin_planilla_configurada_no_se_consulta(self):
        config = dict(CONFIG, planilla_consultora_csv="")
        cache = de.consultar(config=config, descargar=descargador(TODAS))
        self.assertNotIn("consultora", cache["fuentes"])

    def test_guardar_y_leer_la_copia(self):
        with tempfile.TemporaryDirectory() as carpeta, \
                mock.patch.dict(os.environ, {"CONSULTORA_DATOS": carpeta}):
            self.assertEqual(de.leer_cache(), {"fuentes": {}})
            cache = de.consultar(config=CONFIG, descargar=descargador(TODAS))
            de.guardar_cache(cache)
            self.assertEqual(de.leer_cache(), cache)

    def test_config_del_usuario_pisa_la_del_programa(self):
        with tempfile.TemporaryDirectory() as carpeta, \
                mock.patch.dict(os.environ, {"CONSULTORA_DATOS": carpeta}):
            self.assertFalse(de.leer_config()["permitir_editar_inflacion"])
            with open(os.path.join(carpeta, "fuentes.json"), "w", encoding="utf-8") as f:
                json.dump({"permitir_editar_inflacion": True, "otra": 1}, f)
            config = de.leer_config()
            self.assertTrue(config["permitir_editar_inflacion"])
            self.assertNotIn("otra", config)


class TestAplicarALaEmpresa(unittest.TestCase):

    def setUp(self):
        self.datos = de.DatosExternos(
            de.consultar(config=CONFIG, descargar=descargador(TODAS)), CONFIG)

    def test_ipc_real_dolar_y_diciembre_anterior(self):
        e = empresa(inflaciones_mensuales_reales=[5.0] + [None] * 11)
        self.assertTrue(de.aplicar(e, self.datos))
        self.assertEqual(e.inflaciones_mensuales_reales[7], 1.7)     # agosto
        self.assertEqual(e.inflaciones_mensuales_reales[10], 2.4)    # noviembre (consultora)
        self.assertEqual(e.inflaciones_mensuales_reales[0], 5.0)     # enero: sin dato, queda
        self.assertIsNone(e.inflaciones_mensuales_reales[11])
        self.assertEqual(e.inflacion_dic_anterior_real, 2.8)         # dic 2025
        self.assertEqual(e.inflacion_dic_anterior, 2.8)
        self.assertEqual(e.inflaciones_mensuales[11], 2.0)           # proyectado de la consultora
        self.assertEqual(e.cotizacion_dolar, 1690.0)
        self.assertTrue(e.es_externo(("real", 8)))
        self.assertTrue(e.es_externo("dolar"))
        self.assertFalse(e.es_externo(("real", 1)))
        # Aplicar otra vez no cambia nada.
        self.assertFalse(de.aplicar(e, self.datos))

    def test_dolar_propio_no_se_pisa_y_se_puede_volver_al_automatico(self):
        e = empresa()
        de.aplicar(e, self.datos)
        e.usar_dolar_propio(True)
        self.assertFalse(e.es_externo("dolar"))       # candado abierto: se edita
        e.cambiar_cotizacion(1500.0)
        de.aplicar(e, self.datos)                     # volver a abrir la app
        self.assertEqual(e.cotizacion_dolar, 1500.0)
        self.assertEqual(e.dolar_automatico, 1690.0)
        copia = Empresa(e.to_dict())
        self.assertTrue(copia.dolar_propio)
        e.usar_dolar_propio(False)
        self.assertEqual(e.cotizacion_dolar, 1690.0)
        self.assertTrue(e.es_externo("dolar"))

    def test_la_copia_de_la_consultora_puede_editar(self):
        datos = de.DatosExternos(self.datos.cache, dict(CONFIG, permitir_editar_inflacion=True))
        e = empresa()
        de.aplicar(e, datos)
        self.assertFalse(e.es_externo("dolar"))

    def test_inflacion_del_rubro_de_la_consultora_usa_la_del_anio_anterior(self):
        e = empresa(anio=2027)
        e.elegir_rubro_consultora("Gastronomía")
        de.aplicar(e, self.datos)
        self.assertEqual(e.inflacion_rubro_consultora, 35.0)
        self.assertAlmostEqual(e.inflacion_rubro_efectiva(), 0.35)
        e2 = empresa(anio=2026)
        e2.elegir_rubro_consultora("Gastronomía")
        de.aplicar(e2, self.datos)
        self.assertEqual(e2.inflacion_rubro_consultora, 30.5)

    def test_se_guarda_y_sigue_valiendo_sin_internet(self):
        e = empresa(anio=2027)
        e.elegir_rubro_consultora("Comercio")
        de.aplicar(e, self.datos)
        copia = Empresa(e.to_dict())
        de.aplicar(copia, de.DatosExternos())   # sin datos de afuera
        self.assertEqual(copia.rubro_actividad, "Comercio")
        self.assertAlmostEqual(copia.inflacion_rubro_efectiva(), 0.28)
        self.assertEqual(copia.cotizacion_dolar, 1690.0)
        self.assertEqual(copia.origen_externo, {})


if __name__ == "__main__":
    unittest.main()
