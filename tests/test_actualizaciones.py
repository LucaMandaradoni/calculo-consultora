"""Actualización de la app: qué versión se ofrece, descarga, respaldo y pantalla."""

import hashlib
import io
import os
import tempfile
import unittest
from unittest import mock

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication, QVBoxLayout, QWidget

from backend import actualizaciones as act
from controladores.actualizaciones_control import ActualizacionesController as Control
from ui.helpers.escala import escala
from ui.widgets.aviso_actualizacion import AvisoActualizacion

CONTENIDO = b"instalador" * 1000


def release(**cambios):
    datos = {
        "tag_name": "v1.1.90", "draft": False, "prerelease": False,
        "body": "## Novedades\r\n\r\nTablero más claro\r\n\r\n## Cómo instalar\r\n1. ...",
        "assets": [{"name": act.INSTALADOR, "size": len(CONTENIDO),
                    "digest": "sha256:" + hashlib.sha256(CONTENIDO).hexdigest(),
                    "browser_download_url": act.URL_DESCARGAS + "v1.1.90/" + act.INSTALADOR}],
    }
    datos.update(cambios)
    return datos


class _ConDatos(unittest.TestCase):
    def setUp(self):
        carpeta = tempfile.TemporaryDirectory()
        self.addCleanup(carpeta.cleanup)
        self.datos = carpeta.name
        entorno = mock.patch.dict(os.environ, {"CONSULTORA_DATOS": self.datos})
        entorno.start()
        self.addCleanup(entorno.stop)
        os.environ.pop(act.VARIABLE_PRUEBA, None)

    def escribir(self, nombre, texto):
        with open(os.path.join(self.datos, nombre), "w", encoding="utf-8") as f:
            f.write(texto)


class TestQueVersionSeOfrece(unittest.TestCase):

    def test_compara_por_numero_y_no_por_texto(self):
        self.assertTrue(act.es_mas_nueva("v1.1.100", "1.1.99"))
        self.assertTrue(act.es_mas_nueva("1.2", "1.1.300"))
        self.assertFalse(act.es_mas_nueva("1.1.99", "1.1.99"))
        self.assertFalse(act.es_mas_nueva("2.0.0", "2.0"))
        self.assertFalse(act.es_mas_nueva("cualquiera", "1.0"))
        self.assertFalse(act.es_mas_nueva("1.1.99", ""))

    def test_la_nueva_trae_novedades_y_descarga(self):
        nueva = act.interpretar(release(), "1.1.82")
        self.assertEqual(nueva["version"], "1.1.90")
        self.assertEqual(nueva["novedades"], "Tablero más claro")

    def test_no_se_ofrece_lo_que_no_esta_aprobado_o_no_es_seguro(self):
        ajeno = release()
        ajeno["assets"][0]["browser_download_url"] = "https://otro.sitio/" + act.INSTALADOR
        sin_huella = release()
        sin_huella["assets"][0]["digest"] = None
        for caso in (release(prerelease=True), release(draft=True), release(assets=[]),
                     release(tag_name="v1.1.82"), ajeno, sin_huella):
            self.assertIsNone(act.interpretar(caso, "1.1.82"))


class TestConexion(unittest.TestCase):

    def test_confia_en_los_sitios_aunque_windows_no_tenga_sus_certificados(self):
        import ssl
        from helpers.red import contexto_seguro
        vacio = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)      # como un Windows sin raíces
        with mock.patch("ssl.create_default_context", return_value=vacio):
            contexto = contexto_seguro()
        self.assertGreater(contexto.cert_store_stats()["x509_ca"], 50)
        self.assertEqual(contexto.verify_mode, ssl.CERT_REQUIRED)
        self.assertTrue(contexto.check_hostname)


class TestDescargaYRespaldo(_ConDatos):

    def test_descarga_verificada(self):
        avances = []
        with mock.patch.object(act, "_abrir", return_value=io.BytesIO(CONTENIDO)):
            ruta = act.descargar(act.interpretar(release(), "1.0"), avances.append)
        with open(ruta, "rb") as f:
            self.assertEqual(f.read(), CONTENIDO)
        self.assertEqual(avances[-1], 100)

    def test_descarga_danada_no_deja_instalador(self):
        with mock.patch.object(act, "_abrir", return_value=io.BytesIO(CONTENIDO[:-1])):
            with self.assertRaises(act.ErrorActualizacion):
                act.descargar(act.interpretar(release(), "1.0"))
        self.assertEqual(os.listdir(act.carpeta_actualizacion()), [])

    def test_respaldo_copia_los_datos_y_guarda_los_ultimos(self):
        self.escribir("empresas.json", "mis datos")
        raiz = os.path.join(self.datos, "respaldos")
        # La 1.1.100 es más vieja que la 1.1.99 por fecha, no por nombre.
        for i in range(6):
            os.makedirs(os.path.join(raiz, f"antes-de-1.1.{100 - i}-2026010{i + 1}-120000"))
        destino = act.respaldar_datos("1.2")
        with open(os.path.join(destino, "empresas.json"), encoding="utf-8") as f:
            self.assertEqual(f.read(), "mis datos")
        quedan = os.listdir(raiz)
        self.assertEqual(len(quedan), act.RESPALDOS_A_CONSERVAR)
        self.assertNotIn("antes-de-1.1.100-20260101-120000", quedan)
        self.assertIn(os.path.basename(destino), quedan)

    def test_resultado_al_reabrir(self):
        self.assertIsNone(act.resultado_anterior("1.0"))
        with mock.patch.object(act.subprocess, "Popen") as popen:
            act.instalar("setup.exe", "1.1.90")
        self.assertIn("/ACTUALIZAR=1", popen.call_args.args[0])
        self.assertEqual(act.resultado_anterior("1.1.90"), ("ok", "1.1.90"))
        self.assertIsNone(act.resultado_anterior("1.1.90"))      # se cuenta una sola vez
        with mock.patch.object(act.subprocess, "Popen"):
            act.instalar("setup.exe", "1.1.90")
        self.assertEqual(act.resultado_anterior("1.1.82"), ("fallo", "1.1.90"))


class ServicioFalso:
    PAGINA_ULTIMA = act.PAGINA_ULTIMA

    def __init__(self):
        self.pasos = []
        self.fallas = []
        self.respuesta = act.interpretar(release(), "1.1.82")
        self.falla = None
        self.anterior = None

    def version_instalada(self): return "1.1.82"
    def se_instala_sola(self): return True
    def esta_compilada(self): return True
    def resultado_anterior(self): return self.anterior
    def borrar_descarga(self): self.pasos.append("borrar")
    def anotar_falla(self, error): self.fallas.append(error)

    def consultar(self):
        if isinstance(self.respuesta, Exception):
            raise self.respuesta
        return self.respuesta

    def _paso(self, nombre):
        if self.falla == nombre:
            raise act.ErrorActualizacion(f"falló {nombre}")
        self.pasos.append(nombre)

    def descargar(self, _actualizacion, avance):
        avance(50)
        self._paso("descargar")
        return "setup.exe"

    def respaldar_datos(self, _version): self._paso("respaldar")
    def instalar(self, _ruta, _version): self._paso("instalar")


class TestControl(_ConDatos):

    def setUp(self):
        super().setUp()
        self.app = QApplication.instance() or QApplication([])
        # Los trabajos corren en el momento, sin hilos.
        hilo = mock.patch.object(Control, "_en_segundo_plano", staticmethod(lambda t: t()))
        hilo.start()
        self.addCleanup(hilo.stop)
        self.servicio = ServicioFalso()
        self.control = Control(self.servicio)
        self.cierres = []
        self.control.cerrar_app.connect(lambda: self.cierres.append(True))

    def test_respalda_antes_de_instalar_y_despues_cierra(self):
        self.control.al_abrir()
        self.assertEqual(self.control.estado, Control.DISPONIBLE)
        self.assertEqual(self.servicio.pasos, [])        # nada sin permiso
        self.control.actualizar()
        self.assertEqual(self.servicio.pasos, ["descargar", "respaldar", "instalar"])
        self.assertEqual(self.cierres, [True])

    def test_si_algo_falla_no_instala_ni_cierra(self):
        self.control.al_abrir()
        for paso in ("descargar", "respaldar", "instalar"):
            self.servicio.falla = paso
            self.servicio.pasos.clear()
            self.control.actualizar()
            self.assertEqual(self.control.estado, Control.ERROR)
            self.assertEqual(self.control.mensaje, f"falló {paso}")
            self.assertNotIn("instalar", self.servicio.pasos)
        self.assertEqual(self.cierres, [])

    def test_sin_internet_no_molesta_salvo_que_se_pregunte(self):
        self.servicio.respuesta = OSError("sin red")
        self.control.al_abrir()
        self.assertEqual(self.control.estado, Control.NADA)
        self.assertEqual(len(self.servicio.fallas), 1)      # pero queda anotado
        self.control.buscar()
        self.assertEqual(self.control.estado, Control.ERROR)

    def test_avisa_si_la_anterior_no_se_instalo(self):
        self.servicio.anterior = ("fallo", "1.1.90")
        self.servicio.respuesta = None
        self.control.al_abrir()
        self.assertEqual(self.control.estado, Control.ERROR)
        self.assertIn("1.1.90", self.control.mensaje)

    def test_el_cartel_entra_con_mucho_zoom(self):
        self.addCleanup(setattr, escala, "factor", escala.factor)
        pagina = QWidget()
        self.addCleanup(pagina.deleteLater)
        lay = QVBoxLayout(pagina)
        aviso = AvisoActualizacion(self.control)
        lay.addWidget(aviso)
        lay.addStretch()
        self.assertFalse(aviso.isVisibleTo(pagina))
        self.control.al_abrir()
        # 792 px es lo que le queda en la ventana más chica que se permite (900,
        # menos la barra colapsada y los márgenes), con el zoom al máximo.
        for zoom, ancho in ((1.0, 1200), (2.2, 1200), (2.2, 792)):
            escala.factor = zoom
            aviso._aplicar_tema()
            pagina.resize(ancho, 640)
            pagina.show()
            for estado in (Control.DISPONIBLE, Control.DESCARGANDO):
                self.control._pasar_a(estado)
                for _ in range(5):
                    self.app.processEvents()
                with self.subTest(zoom=zoom, ancho=ancho, estado=estado):
                    self.assertTrue(aviso.isVisible())
                    self.assertEqual(pagina.width(), ancho)      # no estira la ventana
                    self.assertGreaterEqual(aviso.lbl.height(),
                                            aviso.lbl.heightForWidth(aviso.lbl.width()))
                    for boton in (aviso.btn_actualizar, aviso.btn_cerrar):
                        if boton.isVisible():
                            self.assertGreaterEqual(boton.width(), boton.sizeHint().width())
                            derecha = boton.mapTo(aviso, boton.rect().topRight()).x()
                            self.assertLess(derecha, aviso.width())
        self.control.descartar()
        self.assertFalse(aviso.isVisible())


if __name__ == "__main__":
    unittest.main()
