"""
El plan del año siguiente: se arma sin cerrar el año, no lo toca, se actualiza
con lo que se carga y al cerrar se conserva.
"""

import json
import os
import tempfile
import unittest
from copy import deepcopy
from unittest import mock

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from backend import supuestos
from backend.categoria import COSTOS, TODAS, VENTAS
from backend.empresa import Empresa
from backend.exportar_excel import nombre_de_archivo
from backend.pasado_y_real import REAL
from backend.serie_mensual import SerieMensual
from tests.test_cierre_de_anio import (
    LLENO, NAV, TestCierreConPantallas as ConVentana, VACIO, _control, _datos,
)
from ui.main_window import PAGINAS_SIN_PLAN

HASTA_NOVIEMBRE = [1000.0] * 11 + [0.0]
DICIEMBRE = 11


def _sin_plan(empresa):
    datos = deepcopy(empresa.to_dict())
    datos.pop("plan_siguiente", None)
    return datos


class TestPlan(unittest.TestCase):

    def setUp(self):
        self.control, self.empresa = _control(
            _datos("completa", HASTA_NOVIEMBRE, HASTA_NOVIEMBRE))

    def _releer(self):
        """La empresa tal como quedó guardada en el disco."""
        return Empresa(json.loads(self.control.gestor.repo.guardado)[0])

    def test_completa_los_meses_que_faltan_y_no_toca_el_anio_en_curso(self):
        antes = _sin_plan(self.empresa)
        plan = self.control.abrir_plan(self.empresa)
        self.assertEqual(plan.anio_base, self.empresa.anio_base + 1)
        self.assertEqual(_sin_plan(self.empresa), antes)
        self.assertIn(DICIEMBRE, plan.meses_estimados())

        # La base del plan es el «Cierre estimado» del Tablero.
        for categoria in ("ventas", "gastos"):
            estimado = self.control.serie_overlay_total(self.empresa, categoria)
            base = self.control.serie_pasada_total(plan, categoria)
            for mes in range(12):
                self.assertAlmostEqual(base[mes], estimado[mes], delta=0.05)
        self.assertGreater(self.control.serie_proyectada_total(plan, "ventas")[DICIEMBRE], 0)

    def test_con_todo_cargado_es_igual_a_cerrar_el_anio(self):
        control, empresa = _control(_datos("completa", LLENO, LLENO))
        for item in empresa.items_costo():
            for mes in range(12):
                item.costos.fijar_mes(REAL, mes, 300.0)
        plan = control.abrir_plan(empresa)
        cerrada = Empresa(deepcopy(empresa.to_dict()))
        cerrada.cerrar_anio()
        self.assertEqual(plan.estimados, {})
        for categoria in TODAS:
            self.assertEqual(list(plan.proyector().total(categoria)),
                             list(cerrada.proyector().total(categoria)))

    def test_editar_el_plan_no_cambia_el_anio_y_se_guarda(self):
        plan = self.control.abrir_plan(self.empresa)
        antes = _sin_plan(self.empresa)
        self.control.actualizar_margen(plan, 77)
        self.control.actualizar_inflacion_mensual(plan, 4, 9.5)
        self.control.actualizar_crecimiento_unidad(plan, plan.unidades[0], 33)
        self.control.crear_rubro(plan.id, "Rubro del plan", 10)
        self.assertEqual(_sin_plan(self.empresa), antes)

        self.control.cerrar_plan(self.empresa)
        control, empresa = _control(self._releer().to_dict())
        plan = control.abrir_plan(empresa)
        self.assertEqual(plan.margen, 77)
        self.assertEqual(plan.inflaciones_mensuales[4], 9.5)
        self.assertEqual(plan.unidades[0].crecimiento, 33)
        self.assertEqual(plan.rubros[-1].nombre, "Rubro del plan")

    def test_un_mes_real_nuevo_actualiza_el_plan(self):
        plan = self.control.abrir_plan(self.empresa)
        self.control.actualizar_margen(plan, 77)
        self.control.cerrar_plan(self.empresa)
        unidad = self.empresa.unidades[0]
        self.control.actualizar_mes(self.empresa, unidad.ventas, REAL, DICIEMBRE, 5000)

        plan = self.control.abrir_plan(self.empresa)
        self.assertEqual(plan.unidades[0].ventas.pasado[DICIEMBRE], 5000)
        self.assertFalse(plan.es_estimado(VENTAS, plan.unidades[0], DICIEMBRE))
        self.assertEqual(plan.margen, 77)

    def test_lo_que_no_se_toca_sigue_al_anio_en_curso(self):
        plan = self.control.abrir_plan(self.empresa)
        self.control.actualizar_margen(plan, 77)
        self.control.cerrar_plan(self.empresa)
        self.control.actualizar_ganancia(self.empresa, 123456)
        plan = self.control.abrir_plan(self.empresa)
        self.assertEqual((plan.margen, plan.rent_neta_deseada_mensual), (77, 123456))

    def test_al_cerrar_el_anio_el_plan_pasa_a_ser_el_anio_en_curso(self):
        escenarios = self.empresa.escenarios.to_dict()
        margen = self.empresa.margen
        plan = self.control.abrir_plan(self.empresa)
        self.control.actualizar_margen(plan, 77)
        self.control.actualizar_crecimiento_unidad(plan, plan.unidades[0], 33)
        self.control.cerrar_anio(self.empresa)          # con el plan todavía abierto

        self.assertIsNone(self.control.plan_abierto(self.empresa))
        for empresa in (self.empresa, self._releer()):
            self.assertEqual(empresa.anio_base, 2026)
            self.assertEqual((empresa.margen, empresa.unidades[0].crecimiento), (77, 33))
            self.assertIsNone(empresa.plan_siguiente)
            self.assertEqual(empresa.escenarios.to_dict(), escenarios)
            # Lo cerrado es lo real: ni supuestos del plan ni meses estimados.
            foto = empresa.historial[-1]
            self.assertEqual((foto["anio"], foto["margen"]), (2025, margen))
            self.assertEqual(foto["unidades_de_negocio"][0]["ventas_reales"][DICIEMBRE], 0)
            self.assertEqual(empresa.unidades[0].ventas.pasado[DICIEMBRE], 0)

    def test_se_puede_empezar_de_nuevo(self):
        plan = self.control.abrir_plan(self.empresa)
        self.control.actualizar_margen(plan, 77)
        plan = self.control.reiniciar_plan(self.empresa)
        self.assertEqual(plan.margen, self.empresa.margen)
        self.assertEqual(self.empresa.supuestos_del_plan(plan.anio_base), {})

    def test_los_escenarios_son_los_mismos(self):
        plan = self.control.abrir_plan(self.empresa)
        nuevo = self.control.crear_escenario(plan, "Del plan")
        self.assertIn(nuevo, list(self.empresa.escenarios))

    def test_un_parametro_nuevo_queda_cubierto_solo(self):
        """Un campo que hoy no existe se guarda en el plan sin anotarlo en ningún lado."""
        base = self.empresa.to_dict()
        base["parametro_nuevo"] = 1
        base["cuentas_contables"][0]["dato_nuevo"] = 1
        plan = deepcopy(base)
        plan["parametro_nuevo"] = 2
        plan["cuentas_contables"][0]["dato_nuevo"] = 2
        self.assertEqual(supuestos.aplicar(base, supuestos.diferencias(base, plan)), plan)
        self.assertEqual(supuestos.diferencias(base, base), {})

    def test_eliminar_un_item_con_supuestos_no_rompe_el_plan(self):
        plan = self.control.abrir_plan(self.empresa)
        self.control.actualizar_crecimiento_unidad(plan, plan.unidades[0], 33)
        self.control.cerrar_plan(self.empresa)
        self.control.eliminar_item(self.empresa.unidades, self.empresa.unidades[0])
        plan = self.control.abrir_plan(self.empresa)
        self.assertEqual(len(plan.unidades), len(self.empresa.unidades))

    def test_exporta_el_plan(self):
        plan = self.control.abrir_plan(self.empresa)
        self.assertIn("Plan 2026", nombre_de_archivo(plan))
        with tempfile.TemporaryDirectory() as carpeta:
            ruta = os.path.join(carpeta, "plan.xlsx")
            self.control.exportar_a_excel(plan, ruta)
            self.assertGreater(os.path.getsize(ruta), 0)

    def test_se_ofrece_desde_octubre_o_si_ya_se_empezo(self):
        for transcurridos, ofrece in ((3, False), (9, False), (10, True), (12, True)):
            with mock.patch("controladores.empresa_control.meses_transcurridos",
                            return_value=transcurridos):
                self.assertEqual(self.control.conviene_planificar(self.empresa), ofrece)
        plan = self.control.abrir_plan(self.empresa)
        self.control.actualizar_margen(plan, 77)
        with mock.patch("controladores.empresa_control.meses_transcurridos", return_value=3):
            self.assertTrue(self.control.conviene_planificar(self.empresa))


class TestPlanConPantallas(ConVentana):
    """Reusa la ventana de los tests del cierre, con el plan abierto."""

    # Los tests heredados ya corren en su archivo.
    test_se_puede_cerrar_y_usar_todas_las_pantallas = None
    test_los_titulos_usan_el_anio_de_la_empresa = None
    test_avisa_si_los_gastos_del_anio_nuevo_quedarian_en_cero = None
    test_una_pantalla_que_falla_no_impide_cerrar = None

    def test_todas_las_pantallas_andan_en_el_plan_y_al_volver(self):
        cargas = {"a medias": HASTA_NOVIEMBRE, "todo": LLENO, "nada": VACIO}
        casos = [(nombre, carga) for nombre in ("ejemplo", "completa") for carga in cargas]
        ventana, _ = self._abrir(*(_datos(n, cargas[c], cargas[c]) for n, c in casos))
        for i, (nombre, carga) in enumerate(casos):
            with self.subTest(empresa=nombre, carga=carga):
                self.errores.clear()
                ventana.selector_empresa.setCurrentIndex(i)
                empresa = ventana.selector_empresa.currentData()
                ventana.nav_buttons[-1].click()         # Historial: el plan no la tiene
                ventana.alternar_plan_ui()
                self.assertTrue(ventana.empresa_activa().es_plan)
                self.assertNotIn(NAV[ventana.stack.currentIndex()][2], PAGINAS_SIN_PLAN)
                self.assertFalse(ventana.banner_plan.isHidden())
                self._recorrer_pantallas(ventana)
                for boton, (_, _, attr) in zip(ventana.nav_buttons, NAV):
                    self.assertEqual(boton.isEnabled(), attr not in PAGINAS_SIN_PLAN)

                ventana.alternar_plan_ui()
                self.assertIs(ventana.empresa_activa(), empresa)
                self.assertTrue(ventana.banner_plan.isHidden())
                self._recorrer_pantallas(ventana)
                ventana.alternar_plan_ui()
                ventana.cerrar_anio_ui()                # desde el plan cierra la empresa
                self.assertEqual(empresa.anio_base, 2026)
                self.assertIs(ventana.empresa_activa(), empresa)
                self._recorrer_pantallas(ventana)
                self.assertEqual(self.errores, [])

    def test_los_importes_del_anio_en_curso_no_se_editan_en_el_plan(self):
        ventana, empresa = self._abrir(_datos("completa", HASTA_NOVIEMBRE, HASTA_NOVIEMBRE))
        ventana.alternar_plan_ui()
        ventana._ir_a_pagina(1)
        tab = ventana.tab_datos
        modelo = tab.seccion_ventas.model
        columna = next(c for c in range(modelo.columnCount())
                       if modelo.mes_de_columna(c) == DICIEMBRE)
        celda = modelo.index(0, columna)
        self.assertFalse(modelo.flags(celda) & Qt.ItemIsEditable)
        self.assertFalse(modelo.setData(celda, 5))
        self.assertIn("Estimado", celda.data(Qt.ToolTipRole))
        self.assertIsNone(modelo.index(0, columna - 1).data(Qt.ToolTipRole))

        cantidad = len(empresa.unidades)
        tab.acciones.agregar_filas("Unidad", tab.seccion_ventas, tab._alta_unidad, 2)
        tab._eliminar_unidad(ventana.empresa_activa().unidades[0])
        self.assertEqual(QMessageBox.information.call_count, 2)
        self.assertEqual(len(empresa.unidades), cantidad)
        self.assertEqual(len(ventana.empresa_activa().unidades), cantidad)

    def test_los_costos_en_porcentaje_marcan_los_meses_estimados(self):
        control, empresa = _control(_datos("completa", HASTA_NOVIEMBRE, HASTA_NOVIEMBRE))
        unidad = empresa.unidades[0]
        unidad.costos.carga_pasada.usar_porcentaje(40)
        unidad.costos.carga_real.valores = SerieMensual.cero()
        plan = control.abrir_plan(empresa)
        costo = plan.unidades[0].costos
        self.assertTrue(costo.carga_pasada.es_porcentual())
        self.assertAlmostEqual(costo.pasado[DICIEMBRE],
                               plan.unidades[0].ventas.pasado[DICIEMBRE] * 0.4, places=2)
        self.assertTrue(plan.es_estimado(COSTOS, plan.unidades[0], DICIEMBRE))

    def test_llegan_datos_de_afuera_con_el_plan_abierto(self):
        ventana, empresa = self._abrir(_datos("completa", HASTA_NOVIEMBRE, HASTA_NOVIEMBRE))
        ventana.alternar_plan_ui()
        ventana.controller.actualizar_margen(ventana.empresa_activa(), 77)
        externos = ventana.datos_externos
        externos.datos.ipc = {"2025-12": (4.2, "INDEC")}
        externos.aplicar_a_todas()
        ventana.controller.estructura_empresa_cambiada.emit()
        plan = ventana.empresa_activa()
        self.assertEqual((plan.inflacion_dic_anterior, plan.margen), (4.2, 77))
        self.assertTrue(plan.es_externo(("proyectada", 0)))
        self.assertEqual(self.errores, [])




if __name__ == "__main__":
    unittest.main()
