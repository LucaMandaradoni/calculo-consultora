"""
Donde guarda sus datos la app.

Antes los datos (`empresas.json`, `preferencias.json`) se escribian en la
carpeta `config/` al lado del programa. Instalada en «Archivos de programa»,
Windows no deja escribir ahi sin permisos de administrador, asi que los
cambios se perdian (o terminaban en la carpeta virtual de Windows).

Ahora viven en la carpeta de datos del USUARIO:

    Windows:  %APPDATA%\\ConsultoraPro
    macOS:    ~/Library/Application Support/ConsultoraPro
    Linux:    $XDG_DATA_HOME/ConsultoraPro  (o ~/.local/share/ConsultoraPro)

La variable de entorno CONSULTORA_DATOS permite apuntar a otra carpeta (por
ejemplo para probar con una copia de los datos).

La primera vez que se abre la version nueva, si la carpeta del usuario todavia
no tiene un archivo y la carpeta vieja (`config/` junto al programa) si, se
COPIA: el archivo viejo queda intacto como respaldo.
"""

import os
import shutil
import sys

# Nombre de la carpeta, no el que ve el usuario. No cambiarlo: ahí están los
# datos de todas las instalaciones existentes.
NOMBRE_APP = "ConsultoraPro"


def carpeta_programa():
    """Carpeta donde esta instalado el programa (o la raiz del repo en desarrollo)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def carpeta_config_vieja():
    return os.path.join(carpeta_programa(), "config")


def carpeta_datos():
    """Carpeta de datos del usuario (se crea si no existe)."""
    elegida = os.environ.get("CONSULTORA_DATOS")
    if not elegida:
        if sys.platform.startswith("win"):
            raiz = os.environ.get("APPDATA") or os.path.expanduser("~")
        elif sys.platform == "darwin":
            raiz = os.path.expanduser("~/Library/Application Support")
        else:
            raiz = os.environ.get("XDG_DATA_HOME") or os.path.expanduser("~/.local/share")
        elegida = os.path.join(raiz, NOMBRE_APP)
    os.makedirs(elegida, exist_ok=True)
    return elegida


def ruta_dato(nombre_archivo):
    """
    Ruta de un archivo de datos en la carpeta del usuario. Si todavia no existe
    ahi pero si en la carpeta vieja del programa, lo copia (migracion unica).
    """
    destino = os.path.join(carpeta_datos(), nombre_archivo)
    viejo = os.path.join(carpeta_config_vieja(), nombre_archivo)
    if not os.path.exists(destino) and os.path.isfile(viejo):
        try:
            shutil.copy2(viejo, destino)
        except OSError:
            pass
    return destino


def ruta_recurso(*partes):
    """
    Archivo que viaja DENTRO del programa (logos, config/fuentes.json, la empresa
    de ejemplo). En la versión compilada PyInstaller los deja en su carpeta
    interna (sys._MEIPASS); en desarrollo, en la raíz del repo.
    """
    raiz = getattr(sys, "_MEIPASS", None) or carpeta_programa()
    return os.path.join(raiz, *partes)
