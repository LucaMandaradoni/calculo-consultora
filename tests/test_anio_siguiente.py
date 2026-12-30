"""
El año siguiente: se trabaja sin cerrar el año en curso, con las mismas pantallas,
sin tocar lo que es del año en curso, y al cerrar se conserva.
"""

import json
import os
import tempfile
import unittest
from copy import deepcopy

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from backend import diferencias
from backend.categoria import COSTOS, TODAS, VENTAS
from backend.empresa import Empresa
from backend.pasado_y_real import PASADO, REAL
from backend.serie_mensual import SerieMensual
from tests.test_cierre_de_anio import (
    LLENO, NAV, TestCierreConPantallas as ConVentana, VACIO, _control, _datos,
)

HASTA_NOVIEMBRE = [1000.0] * 11 + [0.0]
DICIEMBRE = 11


def _en_curso(empresa):
    """Los datos de la empresa sin lo cargado del año siguiente."""
    datos = deepcopy(empresa.to_dict())
    datos.pop("anio_siguiente", None)
    return datos


class TestAnioSiguiente(unittest.TestCase):

    def setUp(self):
        self.control, self.empresa = _control(
            _datos("completa", HASTA_NOVIEMBRE, HASTA_NOVIEMBRE))
        self.antes = _en_curso(self.empresa)
        self.siguiente = self.control.ver_anio_siguiente(self.empresa)

    def _volver_y_reabrir(self):
        """Vuelve al año en curso, relee todo del disco y entra de nuevo al siguiente."""
        self.control.ver_anio_en_curso(self.empresa)
        guardado = json.loads(self.control.gestor.repo.guardado)[0]
        self.control, self.empresa = _control(guardado)
        self.siguiente = self.control.ver_anio_siguiente(self.empresa)
        return self.siguiente

    def test_completa_los_meses_que_faltan_y_no_toca_el_anio_en_curso(self):
        self.assertEqual(self.siguiente.anio_base, self.empresa.anio_base + 1)
        self.assertEqual(_en_curso(self.empresa), self.antes)
        self.assertTrue(self.siguiente.es_estimado(
            VENTAS, self.siguiente.unidades[0], DICIEMBRE))
        # La base es el «Cierre estimado» del Tablero.
        for categoria in ("ventas", "gastos"):
            estimado = self.control.serie_overlay_total(self.empresa, categoria)
            base = self.control.serie_pasada_total(self.siguiente, categoria)
            for mes in range(12):
                self.assertAlmostEqual(base[mes], estimado[mes], delta=0.05)

    def test_con_todo_cargado_es_igual_a_cerrar_el_anio(self):
        control, empresa = _control(_datos("completa", LLENO, LLENO))
        for item in empresa.items_costo():
            for mes in range(12):
                item.costos.fijar_mes(REAL, mes, 300.0)
        siguiente = control.ver_anio_siguiente(empresa)
        cerrada = Empresa(deepcopy(empresa.to_dict()))
        cerrada.cerrar_anio()
        for categoria in TODAS:
            self.assertEqual(list(siguiente.proyector().total(categoria)),
                             list(cerrada.proyector().total(categoria)))

    def _cargar_de_todo(self):
        """Supuestos, datos reales, un alta y una baja, todo en el año siguiente."""
        s, c = self.siguiente, self.control
        c.actualizar_margen(s, 77)
        c.actualizar_inflacion_mensual(s, 4, 9.5)
        c.actualizar_inflacion_mensual_real(s, 0, 3.5)
        c.actualizar_crecimiento_unidad(s, s.unidades[0], 33)
        c.crear_rubro(s.id, "Rubro nuevo", 10)
        c.actualizar_mes(s, s.unidades[0].ventas, REAL, 0, 4444)
        c.actualizar_mes(s, s.cuentas_contables[0].gastos, REAL, 0, 555)
        c.actualizar_mes(s, s.componentes_costo[0].costos, REAL, 0, 66)
        nueva = c.crear_unidad(s.id, "Local 2027", [], [], [])
        c.actualizar_mes(s, nueva.ventas, PASADO, 2, 800)
        self.baja = s.cuentas_contables[-1].nombre
        c.eliminar_item(s.cuentas_contables, s.cuentas_contables[-1])

    def _comprobar_que_esta_todo(self, empresa):
        self.assertEqual(empresa.margen, 77)
        self.assertEqual(empresa.inflaciones_mensuales[4], 9.5)
        self.assertEqual(empresa.inflaciones_mensuales_reales[0], 3.5)
        self.assertEqual(empresa.unidades[0].crecimiento, 33)
        self.assertEqual(empresa.rubros[-1].nombre, "Rubro nuevo")
        self.assertEqual(empresa.unidades[0].ventas.real[0], 4444)
        self.assertEqual(empresa.cuentas_contables[0].gastos.real[0], 555)
        self.assertEqual(empresa.componentes_costo[0].costos.real[0], 66)
        self.assertEqual(empresa.unidades[-1].nombre, "Local 2027")
        self.assertEqual(empresa.unidades[-1].ventas.pasado[2], 800)
        self.assertNotIn(self.baja, [c.nombre for c in empresa.cuentas_contables])

    def test_lo_que_se_carga_es_solo_de_ese_anio_y_se_guarda(self):
        self._cargar_de_todo()
        self._comprobar_que_esta_todo(self.siguiente)
        self.assertEqual(_en_curso(self.empresa), self.antes)
        self._comprobar_que_esta_todo(self._volver_y_reabrir())
        self.assertEqual(_en_curso(self.empresa), self.antes)

    def test_al_cerrar_el_anio_se_conserva(self):
        self._cargar_de_todo()
        self.control.cerrar_anio(self.empresa)      # mirando todavía el siguiente
        self.assertIsNone(self.control.siguiente_abierto(self.empresa))
        releida = Empresa(json.loads(self.control.gestor.repo.guardado)[0])
        for empresa in (self.empresa, releida):
            self._comprobar_que_esta_todo(empresa)
            self.assertEqual(empresa.anio_base, 2026)
            self.assertIsNone(empresa.anio_siguiente)
            self.assertEqual(empresa.escenarios.to_dict(), self.antes["escenarios"])
            # Se cierra lo real: ni lo del año nuevo ni los meses estimados.
            foto = empresa.historial[-1]
            self.assertEqual((foto["anio"], foto["margen"]), (2025, self.antes["margen"]))
            self.assertEqual(foto["unidades_de_negocio"], self.antes["unidades_de_negocio"])
            self.assertEqual(empresa.unidades[0].ventas.pasado[DICIEMBRE], 0)

    def test_cargar_el_anio_en_curso_desde_cualquiera_de_los_dos_es_lo_mismo(self):
        for categoria, coleccion in ((VENTAS, "unidades"), (TODAS[2], "cuentas_contables")):
            item = getattr(self.siguiente, coleccion)[0]
            original = getattr(self.empresa, coleccion)[0]
            estimado = categoria.datos(item).pasado[DICIEMBRE]
            self.control.actualizar_mes(
                self.siguiente, categoria.datos(item), PASADO, DICIEMBRE, 5000)
            self.assertEqual(categoria.datos(original).real[DICIEMBRE], 5000)
            self.assertEqual(categoria.datos(item).pasado[DICIEMBRE], 5000)
            self.assertFalse(self.siguiente.es_estimado(categoria, item, DICIEMBRE))
            # Rearmarlo da lo mismo que lo que ya se veía.
            # (La foto del año en curso, que no se muestra, no se actualiza sola.)
            visto = dict(_en_curso(self.siguiente), historial=None)
            self.assertEqual(dict(_en_curso(self._volver_y_reabrir()), historial=None), visto)

            item = getattr(self.siguiente, coleccion)[0]
            original = getattr(self.empresa, coleccion)[0]
            self.control.actualizar_mes(
                self.siguiente, categoria.datos(item), PASADO, DICIEMBRE, 0)
            self.assertEqual(categoria.datos(original).real[DICIEMBRE], 0)
            self.assertEqual(categoria.datos(item).pasado[DICIEMBRE], estimado)
            self.assertTrue(self.siguiente.es_estimado(categoria, item, DICIEMBRE))

    def test_lo_que_no_se_toca_sigue_al_anio_en_curso(self):
        self.control.actualizar_margen(self.siguiente, 77)
        self.control.ver_anio_en_curso(self.empresa)
        self.control.actualizar_ganancia(self.empresa, 123456)
        self.control.crear_unidad(self.empresa.id, "Local 2025", [], [], [])
        siguiente = self.control.ver_anio_siguiente(self.empresa)
        self.assertEqual((siguiente.margen, siguiente.rent_neta_deseada_mensual), (77, 123456))
        self.assertEqual(siguiente.unidades[-1].nombre, "Local 2025")

    def test_altas_en_los_dos_anios_no_comparten_id(self):
        self.control.crear_unidad(self.siguiente.id, "Del siguiente", [], [], [])
        self.control.ver_anio_en_curso(self.empresa)
        self.control.crear_unidad(self.empresa.id, "Del actual", [], [], [])
        siguiente = self.control.ver_anio_siguiente(self.empresa)
        ids = [u.id for u in siguiente.unidades]
        self.assertEqual(len(set(ids)), len(ids))
        self.assertLessEqual({"Del siguiente", "Del actual"},
                             {u.nombre for u in siguiente.unidades})

    def test_eliminar_en_el_anio_en_curso_algo_cambiado_en_el_siguiente(self):
        self.control.actualizar_crecimiento_unidad(
            self.siguiente, self.siguiente.unidades[0], 33)
        self.control.ver_anio_en_curso(self.empresa)
        self.control.eliminar_item(self.empresa.unidades, self.empresa.unidades[0])
        siguiente = self.control.ver_anio_siguiente(self.empresa)
        self.assertEqual(len(siguiente.unidades), len(self.empresa.unidades))

    def test_el_historial_no_muestra_el_anio_que_sigue_abierto(self):
        self.assertEqual(self.control.anios_historial(self.siguiente),
                         self.control.anios_historial(self.empresa))

    def test_los_escenarios_son_los_mismos(self):
        nuevo = self.control.crear_escenario(self.siguiente, "Nuevo")
        self.assertIn(nuevo, list(self.empresa.escenarios))

    def test_un_dato_nuevo_queda_cubierto_solo(self):
        """Un campo que hoy no existe se conserva sin anotarlo en ningún lado."""
        base = self.empresa.to_dict()
        base["parametro_nuevo"] = 1
        base["cuentas_contables"][0]["dato_nuevo"] = 1
        propio = deepcopy(base)
        propio["parametro_nuevo"] = 2
        propio["cuentas_contables"][0]["dato_nuevo"] = 2
        self.assertEqual(diferencias.aplicar(base, diferencias.calcular(base, propio)), propio)
        self.assertEqual(diferencias.calcular(base, base), {})

    def test_los_costos_en_porcentaje_siguen_en_porcentaje(self):
        control, empresa = _control(_datos("completa", HASTA_NOVIEMBRE, HASTA_NOVIEMBRE))
        costos = empresa.unidades[0].costos
        costos.carga_pasada.usar_porcentaje(40)
        costos.carga_real.valores = SerieMensual.cero()
        unidad = control.ver_anio_siguiente(empresa).unidades[0]
        self.assertTrue(unidad.costos.carga_pasada.es_porcentual())
        self.assertAlmostEqual(unidad.costos.pasado[DICIEMBRE],
                               unidad.ventas.pasado[DICIEMBRE] * 0.4, places=2)
        siguiente = control.siguiente_abierto(empresa)
        self.assertTrue(siguiente.es_estimado(COSTOS, unidad, DICIEMBRE))

    def test_se_exporta_a_excel(self):
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "siguiente.xlsx")
            self.control.exportar_a_excel(self.siguiente, ruta)
            self.assertGreater(os.path.getsize(ruta), 0)


class TestConPantallas(ConVentana):
    """Reusa la ventana de los tests del cierre."""

    # Los tests heredados ya corren en su archivo.
    test_se_puede_cerrar_y_usar_todas_las_pantallas = None
    test_los_titulos_usan_el_anio_de_la_empresa = None
    test_avisa_si_los_gastos_del_anio_nuevo_quedarian_en_cero = None
    test_una_pantalla_que_falla_no_impide_cerrar = None

    def test_todas_las_pantallas_andan_en_los_dos_anios(self):
        cargas = {"a medias": HASTA_NOVIEMBRE, "todo": LLENO, "nada": VACIO}
        casos = [(nombre, carga) for nombre in ("ejemplo", "completa") for carga in cargas]
        ventana, _ = self._abrir(*(_datos(n, cargas[c], cargas[c]) for n, c in casos))
        for i, (nombre, carga) in enumerate(casos):
            with self.subTest(empresa=nombre, carga=carga):
                self.errores.clear()
                ventana.selector_empresa.setCurrentIndex(i)
                empresa = ventana.selector_empresa.currentData()
                for pagina in range(len(NAV)):      # cambiar de año no cambia de página
                    ventana._ir_a_pagina(pagina)
                    ventana.selector_anio.boton_siguiente.click()
                    self.assertEqual(ventana.empresa_activa().anio_base, 2026)
                    self.assertEqual(ventana.stack.currentIndex(), pagina)
                    ventana.selector_anio.boton_en_curso.click()
                    self.assertIs(ventana.empresa_activa(), empresa)
                ventana.selector_anio.boton_siguiente.click()
                self._recorrer_pantallas(ventana)
                ventana.cerrar_anio_ui()            # cierra la empresa, no el siguiente
                self.assertEqual(empresa.anio_base, 2026)
                self.assertIs(ventana.empresa_activa(), empresa)
                self.assertEqual(ventana.selector_anio.boton_en_curso.text(), "2026")
                self.assertTrue(ventana.selector_anio.boton_en_curso.isChecked())
                self._recorrer_pantallas(ventana)
                self.assertEqual(self.errores, [])

    def test_editar_y_crear_desde_las_tablas(self):
        ventana, empresa = self._abrir(_datos("completa", HASTA_NOVIEMBRE, HASTA_NOVIEMBRE))
        ventana.selector_anio.boton_siguiente.click()
        ventana._ir_a_pagina(1)
        tab = ventana.tab_datos
        modelo = tab.seccion_ventas.model
        columna = next(c for c in range(modelo.columnCount())
                       if modelo.mes_de_columna(c) == DICIEMBRE)
        celda = modelo.index(0, columna)
        self.assertIn("Estimado", celda.data(Qt.ToolTipRole))
        self.assertIsNone(modelo.index(0, columna - 1).data(Qt.ToolTipRole))
        self.assertTrue(modelo.setData(celda, 5000))
        self.assertIsNone(celda.data(Qt.ToolTipRole))
        self.assertEqual(empresa.unidades[0].ventas.real[DICIEMBRE], 5000)

        cantidad = len(empresa.unidades)
        tab.acciones.agregar_filas("Unidad", tab.seccion_ventas, tab._alta_unidad, 2)
        self.assertEqual(len(ventana.empresa_activa().unidades), cantidad + 2)
        tab._eliminar_unidad(ventana.empresa_activa().unidades[0])
        self.assertIn("En 2025 sigue igual", QMessageBox.question.call_args.args[2])
        self.assertEqual(len(ventana.empresa_activa().unidades), cantidad + 1)
        self.assertEqual(len(empresa.unidades), cantidad)
        self.assertEqual(self.errores, [])

    def test_llegan_datos_de_afuera_mirando_el_anio_siguiente(self):
        ventana, _ = self._abrir(_datos("completa", HASTA_NOVIEMBRE, HASTA_NOVIEMBRE))
        ventana.selector_anio.boton_siguiente.click()
        ventana.controller.actualizar_margen(ventana.empresa_activa(), 77)
        externos = ventana.datos_externos
        externos.datos.ipc = {"2025-12": (4.2, "INDEC")}
        externos.aplicar_a_todas()
        ventana.controller.estructura_empresa_cambiada.emit()
        siguiente = ventana.empresa_activa()
        self.assertEqual((siguiente.inflacion_dic_anterior, siguiente.margen), (4.2, 77))
        self.assertTrue(siguiente.es_externo(("proyectada", 0)))
        self.assertEqual(self.errores, [])


if __name__ == "__main__":
    unittest.main()
