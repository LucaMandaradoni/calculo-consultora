"""
Trae los datos de afuera (IPC, dolar blue, planilla de la consultora) sin
trabar la pantalla.

Al abrir la app:
  1. Se aplica enseguida la COPIA LOCAL (lo ultimo que se trajo), asi la app
     funciona igual sin internet.
  2. En un hilo aparte se consultan las fuentes. Cuando terminan, se guarda la
     copia nueva, se aplica a todas las empresas y se refrescan las pantallas.
"""

import threading

from PySide6.QtCore import QObject, Signal

from backend import datos_externos


class DatosExternosController(QObject):

    #: Hay datos nuevos (o la consulta termino, aunque haya fallado).
    actualizado = Signal()
    #: Llega desde el hilo de consulta; se procesa en el hilo de la interfaz.
    _consulta_terminada = Signal(object)

    def __init__(self, empresa_controller, consultar=datos_externos.consultar):
        super().__init__()
        self.empresas = empresa_controller
        empresa_controller.datos_externos = self
        self._consultar = consultar
        self.config = datos_externos.leer_config()
        self.datos = datos_externos.DatosExternos(datos_externos.leer_cache(), self.config)
        self.consultando = False
        self._consulta_terminada.connect(self._al_terminar_consulta)

    # ------------------------------------------------------------ aplicar

    def aplicar_a_todas(self):
        """Aplica los datos vigentes a todas las empresas. True si algo cambio."""
        cambio = False
        for empresa in self.empresas.obtener_empresas():
            if datos_externos.aplicar(empresa, self.datos):
                empresa.calcular_proyeccion()
                cambio = True
        if cambio:
            self.empresas.gestor.guardar_estado()
        self.empresas.rehacer_anios_siguientes()
        return cambio

    def poner_en(self, empresa):
        """Escribe los datos vigentes en `empresa`, sin guardar. True si cambio algo."""
        return datos_externos.aplicar(empresa, self.datos)

    def aplicar_a(self, empresa):
        if self.poner_en(empresa):
            empresa.calcular_proyeccion()
            self.empresas.gestor.guardar_estado()

    # ------------------------------------------------------------ consultar

    def actualizar(self):
        """Lanza la consulta en segundo plano (si no hay una en curso)."""
        if self.consultando:
            return
        self.consultando = True
        self.actualizado.emit()           # para mostrar «Actualizando…»
        cache = self.datos.cache
        config = self.config

        def trabajo():
            try:
                nueva = self._consultar(cache, config)
            except Exception:             # nunca deberia pasar: consultar no lanza
                nueva = cache
            self._consulta_terminada.emit(nueva)

        threading.Thread(target=trabajo, name="datos-externos", daemon=True).start()

    def _al_terminar_consulta(self, cache):
        self.consultando = False
        try:
            datos_externos.guardar_cache(cache)
        except OSError:
            pass
        self.datos = datos_externos.DatosExternos(cache, self.config)
        self.aplicar_a_todas()
        # Siempre se avisa: aunque los numeros no cambien, cambia la fecha del
        # dato y puede que ahora haya rubros de la consultora para elegir.
        self.empresas.estructura_empresa_cambiada.emit()
        self.actualizado.emit()

    # ------------------------------------------------------------ estado

    def texto_estado(self):
        """Linea corta para la barra superior."""
        if self.consultando:
            return "🔄 Actualizando datos…"
        ultima = self.datos.ultima_consulta_ok()
        if ultima is None:
            return "⚠️ Sin datos de IPC y dólar"
        fecha = datos_externos.formatear_fecha(ultima)
        if self.datos.fuentes_con_error():
            return f"⚠️ Datos del {fecha}"
        return f"🌐 Datos al {fecha}"

    def detalle_estado(self):
        lineas = ["IPC del INDEC, dólar blue e inflación del rubro se traen solos al "
                  "abrir la app. Sin internet se usa la última copia.", ""]
        lineas += self.datos.resumen_por_fuente()
        lineas += ["", "Clic para volver a consultar."]
        return "\n".join(lineas)
