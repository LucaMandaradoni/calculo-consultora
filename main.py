import sys
import os

# Raíz del proyecto = carpeta donde vive este main.py.
# La ponemos primera en sys.path para que 'from backend...', 'from ui...' y
# 'from controladores...' resuelvan sin importar desde dónde se ejecute
# (doble clic en Windows, otra carpeta de trabajo, etc.).
RAIZ_PROYECTO = os.path.dirname(os.path.abspath(__file__))
if RAIZ_PROYECTO not in sys.path:
    sys.path.insert(0, RAIZ_PROYECTO)


from PySide6.QtWidgets import QApplication
from PySide6.QtCore import Qt, QLocale, QTimer

# Escalado High-DPI: respetar EXACTAMENTE la escala de Windows (125%, 150%, etc.)
# en vez de redondearla. Debe fijarse ANTES de crear el QApplication.
QApplication.setHighDpiScaleFactorRoundingPolicy(
    Qt.HighDpiScaleFactorRoundingPolicy.PassThrough
)

from backend.gestorEmpresa import GestorEmpresas
from backend.helpers_json import RepoEmpresa
from controladores.empresa_control import EmpresaController
from controladores.datos_externos_control import DatosExternosController
from controladores.actualizaciones_control import ActualizacionesController
from backend.actualizaciones import avisar_que_esta_abierta
from ui.main_window import MainWindow
from ui.helpers.tema import tema
from ui.helpers.estilos import estilos_globales
from helpers.arranque import en_prueba, instalar_manejador_de_errores, programar_prueba


def main():
    instalar_manejador_de_errores()
    avisar_que_esta_abierta()
    app = QApplication(sys.argv)
    programar_prueba(app)
    # Números en formato argentino (1.234,56) en todos los campos editables.
    QLocale.setDefault(QLocale(QLocale.Spanish, QLocale.Argentina))

    # Hoja de estilo global reactiva: se re-aplica cada vez que cambia el tema.
    def aplicar_estilos_globales():
        app.setStyleSheet(estilos_globales())

    aplicar_estilos_globales()
    tema.cambiado.connect(aplicar_estilos_globales)

    repo = RepoEmpresa()
    gestor = GestorEmpresas(repo)
    controller = EmpresaController(gestor)
    # IPC, dólar blue e inflación del rubro: primero la copia local (anda sin
    # internet) y, ya con la ventana abierta, la consulta en segundo plano.
    datos_externos = DatosExternosController(controller)
    datos_externos.aplicar_a_todas()

    actualizaciones = ActualizacionesController()
    # El instalador ya está esperando: se cierra para que reemplace los archivos.
    actualizaciones.cerrar_app.connect(app.quit)

    window = MainWindow(controller, datos_externos, actualizaciones)
    # Maximizada: usa toda la pantalla disponible sin importar la resolución ni el
    # nivel de escalado de Windows (evita que quede más grande que la pantalla).
    window.showMaximized()
    # Primer uso: el cartel para crear la empresa sale con la ventana ya abierta.
    QTimer.singleShot(0, window.ofrecer_primera_empresa)
    datos_externos.actualizar()
    if not en_prueba():
        actualizaciones.al_abrir()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

    