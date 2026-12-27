"""
Lleva la actualización de la app sin trabar la pantalla: la consulta y la
descarga van en un hilo aparte y avisan con señales. La lógica está en
backend/actualizaciones.py y el cartel en ui/widgets/aviso_actualizacion.py.
"""

import os
import threading

from PySide6.QtCore import QObject, QTimer, Signal

from backend import actualizaciones


class ActualizacionesController(QObject):

    NADA = "nada"
    BUSCANDO = "buscando"
    AL_DIA = "al_dia"               # sólo si el usuario preguntó
    DISPONIBLE = "disponible"
    DESCARGANDO = "descargando"
    ERROR = "error"
    ACTUALIZADA = "actualizada"     # recién reabierta con la versión nueva

    #: Cambió el estado, el porcentaje o el mensaje.
    cambiado = Signal()
    #: El instalador ya está corriendo: hay que cerrar la app.
    cerrar_app = Signal()

    # Llegan desde el hilo de trabajo y se procesan en el de la interfaz.
    _consulta_lista = Signal(object, object)
    _avance = Signal(int)
    _descarga_lista = Signal(object, object)

    def __init__(self, servicio=actualizaciones):
        super().__init__()
        self._servicio = servicio
        self.estado = self.NADA
        self.actualizacion = None
        self.porcentaje = 0
        self.mensaje = ""
        self._pedida_a_mano = False
        self._consulta_lista.connect(self._al_consultar)
        self._avance.connect(self._al_avanzar)
        self._descarga_lista.connect(self._al_descargar)

    @property
    def version(self):
        return self._servicio.version_instalada()

    @property
    def se_instala_sola(self):
        return self._servicio.se_instala_sola()

    @property
    def pagina_descarga(self):
        return self._servicio.PAGINA_ULTIMA

    # ------------------------------------------------------------ al abrir

    def al_abrir(self):
        """Cuenta cómo salió la actualización anterior y busca una nueva."""
        if not self._servicio.esta_compilada():
            return                  # corriendo desde el código: se actualiza con git
        anterior = self._servicio.resultado_anterior()
        if anterior is not None:
            resultado, version = anterior
            if resultado == "ok":
                self._pasar_a(self.ACTUALIZADA, f"Listo: ya tenés la versión {version}.")
            else:
                self._pasar_a(self.ERROR, f"La versión {version} no se llegó a instalar. "
                                          "Tus datos están intactos.")
        # El instalador que reabrió la app puede seguir cerrándose: se borra después.
        QTimer.singleShot(30_000, self._borrar_descarga)
        self.buscar(a_mano=False)

    def _borrar_descarga(self):
        if self.estado != self.DESCARGANDO:
            self._servicio.borrar_descarga()

    # ------------------------------------------------------------ buscar

    def buscar(self, a_mano=True):
        if self.estado in (self.BUSCANDO, self.DESCARGANDO):
            return
        self._pedida_a_mano = a_mano
        if a_mano:
            self._pasar_a(self.BUSCANDO)

        def trabajo():
            try:
                encontrada, error = self._servicio.consultar(), None
            except Exception as e:      # sin internet, GitHub caído, respuesta rara
                encontrada, error = None, e
            self._consulta_lista.emit(encontrada, error)

        self._en_segundo_plano(trabajo)

    def _al_consultar(self, encontrada, error):
        if error is not None:
            self._servicio.anotar_falla(error)
        if self.estado == self.DESCARGANDO:
            return
        if encontrada is not None:
            self.actualizacion = encontrada
            self._pasar_a(self.DISPONIBLE)
            if os.environ.get(actualizaciones.VARIABLE_PRUEBA):
                self.actualizar()
        elif self._pedida_a_mano:
            if error is not None:
                self._pasar_a(self.ERROR, "No se pudo consultar si hay una versión nueva. "
                                          "Revisá la conexión a internet.")
            else:
                self._pasar_a(self.AL_DIA, f"Ya tenés la última versión ({self.version}).")
        # Si fue sola y no hay nada (o no hay internet), no se molesta al usuario.

    # ------------------------------------------------------------ actualizar

    def actualizar(self):
        if self.actualizacion is None or self.estado == self.DESCARGANDO:
            return
        self.porcentaje = 0
        self._pasar_a(self.DESCARGANDO)
        actualizacion = self.actualizacion

        def trabajo():
            try:
                ruta, error = self._servicio.descargar(actualizacion, self._avance.emit), None
            except Exception as e:
                ruta, error = None, e
            self._descarga_lista.emit(ruta, error)

        self._en_segundo_plano(trabajo)

    def _al_avanzar(self, porcentaje):
        self.porcentaje = porcentaje
        self.cambiado.emit()

    def _al_descargar(self, ruta, error):
        if error is None:
            # En el hilo de la interfaz: nadie edita ni guarda mientras se copia.
            from PySide6.QtWidgets import QApplication
            foco = QApplication.focusWidget()
            if foco is not None:
                foco.clearFocus()       # confirma la celda que se estaba editando
            try:
                self._servicio.respaldar_datos(self.actualizacion["version"])
                self._servicio.instalar(ruta, self.actualizacion["version"])
            except Exception as e:
                error = e
        if error is not None:
            texto = (str(error) if isinstance(error, actualizaciones.ErrorActualizacion)
                     else "No se pudo actualizar. Probá de nuevo más tarde.")
            self._pasar_a(self.ERROR, texto)
            return
        self.cerrar_app.emit()

    # ------------------------------------------------------------ varios

    def descartar(self):
        """«Más tarde»: se vuelve a ofrecer la próxima vez que se abra la app."""
        self._pasar_a(self.NADA)

    def _pasar_a(self, estado, mensaje=""):
        self.estado = estado
        self.mensaje = mensaje
        self.cambiado.emit()

    @staticmethod
    def _en_segundo_plano(trabajo):
        threading.Thread(target=trabajo, name="actualizacion", daemon=True).start()
