import sys
import os

ruta_ui = os.path.dirname(os.path.abspath(__file__))
ruta_raiz = os.path.abspath(os.path.join(ruta_ui, '..'))
ruta_backend = os.path.join(ruta_raiz, 'backend')

sys.path.append(ruta_raiz)    # Para poder hacer 'from backend.gestorEmpresa ...'
sys.path.append(ruta_backend) # Para que los archivos de backend se vean entre ellos


from backend.gestorEmpresa import GestorEmpresas
from backend.helpers_json import RepoEmpresa
from controladores.empresa_control import EmpresaController
from ui.main_window import MainWindow

from PySide6.QtWidgets import QApplication


def main():
    app = QApplication(sys.argv)

    repo = RepoEmpresa()
    gestor = GestorEmpresas(repo)
    controller = EmpresaController(gestor)

    window = MainWindow(controller)
    window.show()

    sys.exit(app.exec())


if __name__ == "__main__":
    main()

    