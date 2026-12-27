"""
Resultados de referencia: que reorganizar el codigo no cambie ningun numero.

`datos/resultados_esperados.json` se calculo con el codigo ANTERIOR a separar
`Proyector` de `Empresa`. El test arma dos empresas (el ejemplo de acrilicos y
una inventada que usa todos los modos de costo, componentes, inflacion real y
escenarios), recalcula todo y compara contra ese archivo.

Si un cambio de reglas DEBE mover los numeros, se regenera con:

    python -m tests.test_resultados_fijos
"""

import json
import os
import unittest

from backend.categoria import TODAS
from backend.empresa import Empresa
from controladores.empresa_control import EmpresaController

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATOS = os.path.join(RAIZ, "tests", "datos")
ESPERADOS = os.path.join(DATOS, "resultados_esperados.json")

EMPRESAS = {
    "ejemplo_acrilicos": os.path.join(RAIZ, "config", "ejemplo_acrilicos.json"),
    "empresa_completa": os.path.join(DATOS, "empresa_completa.json"),
}


def _leer(ruta):
    with open(ruta, encoding="utf-8") as archivo:
        return json.load(archivo)


def resultados(empresa):
    """Todo lo que la app calcula para una empresa, como datos de JSON."""
    control = EmpresaController(gestor=None)
    por_item = {
        "ventas": (control.obtener_venta_proyectada, control.obtener_venta_proyectada_real),
        "costos": (control.obtener_costo_proyectado, control.obtener_costo_proyectado_real),
        "gastos": (control.obtener_gasto_proyectado, control.obtener_gasto_proyectado_real),
    }
    salida = {
        "objetivo": empresa.proyeccion,
        "gasto_mensual": empresa.gasto_mensual(),
        "tablero": control.tablero(empresa),
        "resumen": {modo: control.resumen_series(empresa, modo)
                    for modo in ("proyectado", "real", "pasado")},
        "reales": {cat.nombre: control.serie_real_total(empresa, cat) for cat in TODAS},
        "items": {
            cat.nombre: [
                {"nombre": item.nombre,
                 "pasado": cat.serie_pasada(item),
                 "real": cat.serie_real(item),
                 "proyectado": por_item[cat.nombre][0](empresa, item),
                 "proyectado_real": por_item[cat.nombre][1](empresa, item)}
                for item in cat.items(empresa)]
            for cat in TODAS},
        "escenarios": [control.comparar_escenario(empresa, esc) for esc in empresa.escenarios],
        "guardado": empresa.to_dict(),
    }
    # SerieMensual -> lista; claves int -> str, igual que al leer el archivo.
    return json.loads(json.dumps(salida, default=list))


def calcular_todo():
    todo = {}
    for nombre, ruta in EMPRESAS.items():
        empresa = Empresa(_leer(ruta))
        todo[nombre] = {"abierta": resultados(empresa)}
        empresa.cerrar_anio()
        todo[nombre]["con_anio_cerrado"] = resultados(empresa)
    return todo


class TestResultadosFijos(unittest.TestCase):
    maxDiff = None

    def test_los_numeros_no_cambian(self):
        self._comparar(_leer(ESPERADOS), calcular_todo(), "")

    def _comparar(self, esperado, obtenido, camino):
        if isinstance(esperado, dict):
            self.assertEqual(sorted(esperado), sorted(obtenido), camino)
            for clave in esperado:
                self._comparar(esperado[clave], obtenido[clave], f"{camino}/{clave}")
        elif isinstance(esperado, list):
            self.assertEqual(len(esperado), len(obtenido), camino)
            for i, valor in enumerate(esperado):
                self._comparar(valor, obtenido[i], f"{camino}[{i}]")
        elif isinstance(esperado, float):
            self.assertAlmostEqual(esperado, obtenido, places=6, msg=camino)
        else:
            self.assertEqual(esperado, obtenido, camino)


if __name__ == "__main__":
    with open(ESPERADOS, "w", encoding="utf-8") as archivo:
        json.dump(calcular_todo(), archivo, ensure_ascii=False)
        archivo.write("\n")
