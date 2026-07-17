import sys
import os

# Raíz del proyecto = carpeta donde vive este main.py.
# La ponemos primera en sys.path para que 'from backend...', 'from ui...' y
# 'from controladores...' resuelvan sin importar desde dónde se ejecute
# (doble clic en Windows, otra carpeta de trabajo, etc.).
RAIZ_PROYECTO = os.path.dirname(os.path.abspath(__file__))
if RAIZ_PROYECTO not in sys.path:
    sys.path.insert(0, RAIZ_PROYECTO)


from backend.gestorEmpresa import GestorEmpresas
from backend.helpers_json import RepoEmpresa
from controladores.empresa_control import EmpresaController
from ui.main_window import MainWindow
from ui.helpers.tema import tema
from ui.helpers.estilos import estilos_globales

from PySide6.QtWidgets import QApplication


def main():
    app = QApplication(sys.argv)

    # Hoja de estilo global reactiva: se re-aplica cada vez que cambia el tema.
    def aplicar_estilos_globales():
        app.setStyleSheet(estilos_globales())

    aplicar_estilos_globales()
    tema.cambiado.connect(aplicar_estilos_globales)

    repo = RepoEmpresa()
    gestor = GestorEmpresas(repo)
    controller = EmpresaController(gestor)

    window = MainWindow(controller)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

    