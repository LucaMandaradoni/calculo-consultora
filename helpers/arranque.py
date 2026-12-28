"""
Red de seguridad del arranque.

1. Errores inesperados: antes, cualquier excepción en la versión instalada
   (sin consola) cerraba la app sin dejar rastro. Ahora se anota el detalle en
   `errores.log` (carpeta de datos del usuario) y se avisa con un cartel, pero
   la app sigue abierta.

2. Prueba de arranque (la usa el workflow de GitHub sobre el .exe ya
   compilado): con la variable CONSULTORA_PRUEBA_ARRANQUE=<nombre> la app
   completa sola el cartel de «Nueva empresa» con ese nombre, exporta esa
   empresa a Excel (`prueba.xlsx`) y se cierra a los pocos segundos.
   Si algo falló, queda en `errores.log` y la prueba lo detecta.
"""

import datetime
import os
import sys
import traceback

from helpers.rutas import carpeta_datos

ARCHIVO_ERRORES = "errores.log"
VARIABLE_PRUEBA = "CONSULTORA_PRUEBA_ARRANQUE"
SEGUNDOS_PRUEBA = 12
ARCHIVO_PRUEBA_EXCEL = "prueba.xlsx"


def ruta_errores():
    return os.path.join(carpeta_datos(), ARCHIVO_ERRORES)


def anotar_error(tipo, valor, tb):
    texto = "".join(traceback.format_exception(tipo, valor, tb))
    try:
        with open(ruta_errores(), "a", encoding="utf-8") as f:
            f.write(f"--- {datetime.datetime.now():%Y-%m-%d %H:%M:%S} ---\n{texto}\n")
    except OSError:
        pass
    if sys.stderr is not None:
        sys.stderr.write(texto)
    return texto


def instalar_manejador_de_errores():
    """Anota y muestra los errores no previstos en vez de cerrar la app."""
    mostrando = []

    def manejador(tipo, valor, tb):
        if issubclass(tipo, KeyboardInterrupt):
            sys.__excepthook__(tipo, valor, tb)
            return
        texto = anotar_error(tipo, valor, tb)
        if en_prueba() or mostrando:
            return
        from PySide6.QtWidgets import QApplication, QMessageBox
        if QApplication.instance() is None:
            return
        mostrando.append(True)
        try:
            caja = QMessageBox(QMessageBox.Warning, "Algo salió mal",
                               "Ocurrió un error inesperado. La app sigue abierta, pero "
                               "conviene guardar lo que estés haciendo.\n\n"
                               f"El detalle quedó en:\n{ruta_errores()}")
            caja.setDetailedText(texto)
            caja.exec()
        finally:
            mostrando.clear()

    sys.excepthook = manejador


def en_prueba():
    return bool(os.environ.get(VARIABLE_PRUEBA))


def _exportar_prueba(app):
    """Que openpyxl haya quedado dentro del ejecutable sólo se ve exportando."""
    for ventana in app.topLevelWidgets():
        empresa = getattr(ventana, "empresa_seleccionada", None)
        if empresa is not None:
            ventana.controller.exportar_a_excel(
                empresa, os.path.join(carpeta_datos(), ARCHIVO_PRUEBA_EXCEL))
            return


def programar_prueba(app):
    """Si se pidió la prueba de arranque, contesta el cartel y cierra la app."""
    nombre = os.environ.get(VARIABLE_PRUEBA)
    if not nombre:
        return
    from PySide6.QtCore import QTimer

    def contestar():
        for ventana in app.topLevelWidgets():
            if hasattr(ventana, "responder_prueba") and ventana.isVisible():
                ventana.responder_prueba(nombre)
                return
        QTimer.singleShot(300, contestar)

    QTimer.singleShot(500, contestar)
    QTimer.singleShot((SEGUNDOS_PRUEBA - 4) * 1000, lambda: _exportar_prueba(app))
    QTimer.singleShot(SEGUNDOS_PRUEBA * 1000, app.quit)
