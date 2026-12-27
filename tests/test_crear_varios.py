"""Crear varias filas de una vez y pegarles encima una tabla entera de Excel."""

import os
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QLabel

from backend.gestorEmpresa import GestorEmpresas
from controladores.empresa_control import EmpresaController
from ui.helpers import periodo as modulo_periodo
from ui.helpers.escala import escala
from ui.helpers.periodo import periodo
from ui.tabs.datos_anio_pasado import TabDatosAnioPasado
from ui.widgets.dialogo_crear import DialogoCrear, nombres_numerados

app = QApplication.instance() or QApplication([])


class RepoEnMemoria:
    def cargar_empresa(self):
        return []

    def guardar_empresas(self, empresas):
        pass


def tabla_de_excel(filas, columnas=12):
    """Nombre + meses, como la deja Excel en el portapapeles."""
    return "".join(
        "\t".join([f"Fila {f}"] + [f"$ {f}.{m:03d},50" for m in range(1, columnas + 1)]) + "\r\n"
        for f in range(1, filas + 1))


def meses_de(fila, columnas=12):
    return [fila * 1000 + m + 0.5 for m in range(1, columnas + 1)] + [0] * (12 - columnas)


class TestDialogo(unittest.TestCase):

    def test_por_defecto_crea_uno_con_su_nombre(self):
        d = DialogoCrear("Crear", "Unidad")
        self.assertEqual(d.spin_cantidad.value(), 1)
        self.assertFalse(d.boton_crear.isEnabled())
        d.campo_nombre.setText("  Local centro ")
        self.assertTrue(d.boton_crear.isEnabled())
        self.assertEqual(d.nombres(), ["Local centro"])

    def test_varios_se_numeran_con_o_sin_nombre(self):
        d = DialogoCrear("Crear", "Unidad", existentes=["Unidad 2"])
        d.spin_cantidad.setValue(3)
        self.assertTrue(d.boton_crear.isEnabled())
        self.assertEqual(d.nombres(), ["Unidad 1", "Unidad 3", "Unidad 4"])
        d.campo_nombre.setText("Local")
        self.assertEqual(d.nombres(), ["Local 1", "Local 2", "Local 3"])

    def test_numeracion(self):
        self.assertEqual(nombres_numerados("A", 2, ["A 1"]), ["A 2", "A 3"])

    def test_con_mucho_zoom_no_se_corta(self):
        self.addCleanup(setattr, escala, "factor", escala.factor)
        for zoom in (0.7, 1.0, 1.5, 2.2):
            escala.factor = zoom
            d = DialogoCrear("Crear componentes de costo", "Componente")
            d.show()
            for cantidad in (1, 300):
                d.spin_cantidad.setValue(cantidad)
                for _ in range(4):
                    app.processEvents()
                with self.subTest(zoom=zoom, cantidad=cantidad):
                    self.assertLessEqual(d.width(), 1366)
                    self.assertLessEqual(d.height(), 700)
                    for lbl in d.findChildren(QLabel):
                        alto = (lbl.heightForWidth(lbl.width()) if lbl.wordWrap()
                                else lbl.sizeHint().height())
                        self.assertGreaterEqual(lbl.height() + 1, alto, lbl.text())
            d.close()


class TestCrearYPegar(unittest.TestCase):

    def setUp(self):
        guardar = mock.patch.object(modulo_periodo, "_guardar_prefs")
        guardar.start()
        self.addCleanup(guardar.stop)
        self.addCleanup(periodo.set_clave, periodo.clave)
        self.control = EmpresaController(GestorEmpresas(RepoEnMemoria()))
        self.empresa = self.control.crear_empresa("Prueba", 0, 0)
        self.control.crear_unidad(self.empresa.id, "Vieja", [7] * 12, [], [])
        self.tab = TabDatosAnioPasado(self.control)
        self.tab.refrescar(self.empresa)
        self.avisos = []
        self.control.estructura_empresa_cambiada.connect(self._refrescar)

    def _refrescar(self):
        self.avisos.append(1)
        self.tab.refrescar(self.empresa)

    def crear(self, metodo, cantidad):
        def responder(dialogo):
            dialogo.spin_cantidad.setValue(cantidad)
            return DialogoCrear.Accepted
        with mock.patch.object(DialogoCrear, "exec", responder):
            getattr(self.tab, metodo)()

    def test_crea_todas_con_un_solo_refresco_y_elige_la_primera(self):
        self.crear("_crear_unidad", 20)
        self.assertEqual(len(self.empresa.unidades), 21)
        self.assertEqual(len(self.avisos), 1)
        actual = self.tab.seccion_ventas.tabla.currentIndex()
        self.assertEqual((actual.row(), actual.column()), (1, 0))

    def test_cancelar_no_crea_nada(self):
        with mock.patch.object(DialogoCrear, "exec", lambda d: DialogoCrear.Rejected):
            self.tab._crear_unidad()
        self.assertEqual(len(self.empresa.unidades), 1)

    def test_pegar_la_tabla_entera_en_cada_seccion(self):
        casos = [
            ("_crear_unidad", "seccion_ventas", lambda: self.empresa.unidades[1:],
             lambda i: i.ventas.pasado),
            ("_crear_componente", "seccion_costos", lambda: self.empresa.componentes_costo,
             lambda i: i.costos.pasado),
            ("_crear_cuenta", "seccion_gastos", lambda: self.empresa.cuentas_contables,
             lambda i: i.gastos.pasado),
        ]
        for vista in ("s1", "s2", "anio"):
            for metodo, seccion, items, serie in casos:
                with self.subTest(vista=vista, tabla=seccion):
                    self.setUp()
                    periodo.set_clave(vista)
                    self.crear(metodo, 5)
                    QApplication.clipboard().setText(tabla_de_excel(5))
                    getattr(self.tab, seccion).tabla.pegar_seleccion()
                    self.assertEqual([i.nombre for i in items()],
                                     [f"Fila {f}" for f in range(1, 6)])
                    for f, item in enumerate(items(), 1):
                        self.assertEqual(list(serie(item)), meses_de(f))
                    self.assertEqual(periodo.clave, "anio")     # se ve todo lo pegado
                    self.assertEqual(list(self.empresa.unidades[0].ventas.pasado), [7] * 12)

    def test_pegar_mas_filas_crea_las_que_faltan(self):
        periodo.set_clave("anio")
        e = self.empresa
        for seccion, items, serie in (
            (self.tab.seccion_ventas, lambda: e.unidades, lambda i: i.ventas.pasado),
            (self.tab.seccion_costos, lambda: e.componentes_costo, lambda i: i.costos.pasado),
            (self.tab.seccion_gastos, lambda: e.cuentas_contables, lambda i: i.gastos.pasado),
        ):
            with self.subTest(tabla=seccion.model.nombre_columna_0):
                if seccion is self.tab.seccion_costos:
                    self.crear("_crear_componente", 2)   # quedan elegidas las nuevas
                elif seccion is self.tab.seccion_gastos:
                    self.crear("_crear_cuenta", 2)
                else:
                    seccion.elegir_item(e.unidades[0])
                total = "TOTAL\t" + "\t".join(["999"] * 12) + "\r\n"
                QApplication.clipboard().setText(tabla_de_excel(8) + "\t\r\n" + total)
                seccion.tabla.pegar_seleccion()
                self.assertEqual([i.nombre for i in items()], [f"Fila {f}" for f in range(1, 9)])
                for f, item in enumerate(items(), 1):
                    self.assertEqual(list(serie(item)), meses_de(f))

    def test_solo_importes_de_mas_crean_filas_numeradas(self):
        periodo.set_clave("anio")
        tabla = self.tab.seccion_ventas.tabla
        tabla.setCurrentIndex(tabla.model().index(0, 1))
        QApplication.clipboard().setText("1\r\n2\r\n3\r\n")
        tabla.pegar_seleccion()
        self.assertEqual([u.nombre for u in self.empresa.unidades],
                         ["Vieja", "Unidad 1", "Unidad 2"])
        self.assertEqual([u.ventas.pasado[0] for u in self.empresa.unidades], [1, 2, 3])

    def test_si_entra_justo_no_crea_nada(self):
        self.tab.seccion_ventas.elegir_item(self.empresa.unidades[0])
        QApplication.clipboard().setText(tabla_de_excel(1))
        self.tab.seccion_ventas.tabla.pegar_seleccion()
        self.assertEqual(len(self.empresa.unidades), 1)

    def test_demasiadas_filas_avisa_y_no_crea(self):
        self.tab.seccion_ventas.elegir_item(self.empresa.unidades[0])
        QApplication.clipboard().setText(tabla_de_excel(400))
        with mock.patch.object(self.tab.acciones, "avisar") as aviso:
            self.tab.seccion_ventas.tabla.pegar_seleccion()
        aviso.assert_called_once()
        self.assertEqual([u.nombre for u in self.empresa.unidades], ["Fila 1"])

    def test_un_semestre_pegado_no_cambia_la_vista(self):
        periodo.set_clave("s1")
        self.crear("_crear_componente", 2)
        QApplication.clipboard().setText(tabla_de_excel(2, columnas=6))
        self.tab.seccion_costos.tabla.pegar_seleccion()
        self.assertEqual(list(self.empresa.componentes_costo[1].costos.pasado), meses_de(2, 6))
        self.assertEqual(periodo.clave, "s1")

    def test_copiar_y_pegar_dentro_de_la_app_respeta_el_semestre(self):
        periodo.set_clave("s1")
        self.crear("_crear_unidad", 1 + 1)
        tabla = self.tab.seccion_ventas.tabla
        tabla.setCurrentIndex(tabla.model().index(0, 0))
        tabla.selectRow(0)                      # incluye «Total» y «% Fact.»
        tabla.copiar_seleccion()
        tabla.setCurrentIndex(tabla.model().index(1, 0))
        tabla.pegar_seleccion()
        self.assertEqual(list(self.empresa.unidades[1].ventas.pasado), [7] * 6 + [0] * 6)
        self.assertEqual(periodo.clave, "s1")

    def test_copiar_un_costo_dentro_de_la_app_lleva_modo_y_porcentaje(self):
        periodo.set_clave("anio")
        self.crear("_crear_componente", 2)
        origen, destino = self.empresa.componentes_costo
        self.control.actualizar_modo_costos(self.empresa, origen, "porcentaje")
        self.control.actualizar_porcentaje_costo(self.empresa, origen, 12.5)
        tabla = self.tab.seccion_costos.tabla
        tabla.selectRow(1)
        tabla.copiar_seleccion()
        tabla.setCurrentIndex(tabla.model().index(2, 0))
        tabla.pegar_seleccion()
        self.assertEqual(destino.costos.carga_pasada.modo, "porcentaje")
        self.assertEqual(destino.costos.carga_pasada.porcentaje, 12.5)


if __name__ == "__main__":
    unittest.main()
