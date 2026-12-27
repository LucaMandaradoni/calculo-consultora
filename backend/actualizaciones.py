"""
Actualización de la app desde los Releases de GitHub (lógica pura, sin Qt).

Cada merge a main publica una versión DE PRUEBA (prerelease). A los clientes
les llega recién cuando Luca la aprueba con el workflow «Publicar a clientes»:
ahí pasa a ser la «latest» del repositorio, que es la única que mira la app.
Ver docs/actualizaciones.md.

Los pasos son: consultar → descargar (y verificar) → respaldar los datos →
lanzar el instalador. La app se cierra, el instalador reemplaza los archivos y
la vuelve a abrir.
"""

import datetime
import glob
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import urllib.request

from helpers.red import contexto_seguro
from helpers.rutas import carpeta_datos, carpeta_programa, ruta_recurso

REPOSITORIO = "LucaMandaradoni/calculo-consultora"
URL_ULTIMA = f"https://api.github.com/repos/{REPOSITORIO}/releases/latest"
URL_DESCARGAS = f"https://github.com/{REPOSITORIO}/releases/download/"
PAGINA_ULTIMA = f"https://github.com/{REPOSITORIO}/releases/latest"
INSTALADOR = "ConsultoraPro_Setup.exe"

#: Sólo para la prueba automática (.github/scripts/probar_actualizacion.ps1):
#: consulta esta dirección en vez de GitHub y actualiza sin preguntar.
VARIABLE_PRUEBA = "CONSULTORA_PRUEBA_ACTUALIZAR"

#: El instalador espera a que se libere antes de pisar los archivos (installer.iss).
NOMBRE_MUTEX = "ConsultoraProAbierta"

RESPALDOS_A_CONSERVAR = 5
TIEMPO_ESPERA = 20


class ErrorActualizacion(Exception):
    """El mensaje está pensado para mostrárselo al usuario."""


# ---------------------------------------------------------------- versión

def version_instalada():
    try:
        with open(ruta_recurso("VERSION"), encoding="utf-8-sig") as f:
            return f.read().strip()
    except OSError:
        return ""


def numeros(version):
    """'v1.1.82' → (1, 1, 82). None si no es una versión."""
    limpia = str(version or "").strip().lstrip("vV")
    if not re.fullmatch(r"\d+(\.\d+)*", limpia):
        return None
    partes = [int(p) for p in limpia.split(".")]
    while partes and partes[-1] == 0:       # 2.0 y 2.0.0 son la misma
        partes.pop()
    return tuple(partes)


def es_mas_nueva(candidata, actual):
    a, b = numeros(candidata), numeros(actual)
    return a is not None and b is not None and a > b


def esta_compilada():
    return bool(getattr(sys, "frozen", False))


def se_instala_sola():
    """
    True si la app se puso con el instalador (que deja su desinstalador al lado).
    La versión portable no tiene qué actualizar: se le ofrece la descarga.
    """
    return (sys.platform.startswith("win") and esta_compilada()
            and os.path.isfile(os.path.join(carpeta_programa(), "unins000.exe")))


# ---------------------------------------------------------------- consulta

def _abrir(url):
    pedido = urllib.request.Request(url, headers={
        "User-Agent": "ConsultoraPro",
        "Accept": "application/vnd.github+json, application/octet-stream, */*",
    })
    return urllib.request.urlopen(pedido, timeout=TIEMPO_ESPERA,
                                  context=contexto_seguro())


def novedades(cuerpo):
    """La sección «## Novedades» del Release, que escribe Luca al aprobarlo."""
    m = re.search(r"^## Novedades[ \t]*\r?\n(.*?)(?=^## |\Z)", cuerpo or "", re.S | re.M)
    return m.group(1).strip() if m else ""


def interpretar(release, actual, exigir_github=True):
    """La actualización disponible como dict, o None si no hay nada más nuevo."""
    version = str(release.get("tag_name") or "").lstrip("vV")
    if release.get("draft") or release.get("prerelease") or not es_mas_nueva(version, actual):
        return None
    archivo = next((a for a in release.get("assets") or []
                    if a.get("name") == INSTALADOR), None)
    if archivo is None:
        return None
    url = str(archivo.get("browser_download_url") or "")
    huella = str(archivo.get("digest") or "")
    if exigir_github and not url.startswith(URL_DESCARGAS):
        return None
    # Sin huella no hay cómo comprobar que bajó bien: no se ofrece.
    if not re.fullmatch(r"sha256:[0-9a-f]{64}", huella):
        return None
    return {"version": version, "url": url, "sha256": huella.split(":")[1],
            "tamanio": int(archivo.get("size") or 0),
            "novedades": novedades(release.get("body"))}


def consultar(actual=None):
    """Pregunta a GitHub por la versión aprobada. Lanza OSError/ValueError si falla."""
    de_prueba = os.environ.get(VARIABLE_PRUEBA)
    with _abrir(de_prueba or URL_ULTIMA) as resp:
        release = json.loads(resp.read().decode("utf-8-sig"))
    return interpretar(release, actual or version_instalada(), exigir_github=not de_prueba)


def anotar_falla(error):
    """
    Deja el último error de consulta en actualizacion/ultima-falla.txt: cuando la
    app busca sola no molesta con un cartel, y sin esto no quedaba ningún rastro.
    """
    try:
        with open(os.path.join(carpeta_actualizacion(), "ultima-falla.txt"), "w",
                  encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now():%Y-%m-%d %H:%M:%S}  "
                    f"versión {version_instalada()}\n{error!r}\n")
    except OSError:
        pass


# ---------------------------------------------------------------- descarga

def carpeta_actualizacion():
    carpeta = os.path.join(carpeta_datos(), "actualizacion")
    os.makedirs(carpeta, exist_ok=True)
    return carpeta


def descargar(actualizacion, avance=lambda porcentaje: None):
    """Baja el instalador y comprueba que llegó entero. Devuelve su ruta."""
    destino = os.path.join(carpeta_actualizacion(), INSTALADOR)
    parcial = destino + ".parcial"
    huella, bajado, ultimo = hashlib.sha256(), 0, -1
    try:
        with _abrir(actualizacion["url"]) as resp, open(parcial, "wb") as f:
            while True:
                bloque = resp.read(256 * 1024)
                if not bloque:
                    break
                f.write(bloque)
                huella.update(bloque)
                bajado += len(bloque)
                if actualizacion["tamanio"]:
                    porcentaje = min(100, bajado * 100 // actualizacion["tamanio"])
                    if porcentaje != ultimo:
                        ultimo = porcentaje
                        avance(porcentaje)
        if huella.hexdigest() != actualizacion["sha256"]:
            raise ErrorActualizacion("La descarga llegó incompleta o dañada. Probá de nuevo.")
        os.replace(parcial, destino)
    except OSError as error:
        raise ErrorActualizacion(
            "No se pudo descargar la versión nueva. Revisá la conexión a internet "
            "y probá de nuevo.") from error
    finally:
        _borrar(parcial)
    return destino


# ---------------------------------------------------------------- respaldo

def respaldar_datos(version_nueva):
    """
    Copia los datos del usuario a respaldos/antes-de-<versión>-<fecha>/ y deja
    sólo los últimos. Si no se puede copiar, no se actualiza.
    """
    origen = carpeta_datos()
    raiz = os.path.join(origen, "respaldos")
    momento = datetime.datetime.now().strftime("%Y%m%d-%H%M%S")
    destino = os.path.join(raiz, f"antes-de-{version_nueva}-{momento}")
    try:
        os.makedirs(destino, exist_ok=True)
        for ruta in glob.glob(os.path.join(glob.escape(origen), "*.json")):
            shutil.copy2(ruta, destino)
    except OSError as error:
        raise ErrorActualizacion(
            "No se pudo hacer la copia de seguridad de los datos, así que no se "
            "actualizó nada.") from error
    copias = sorted(glob.glob(os.path.join(glob.escape(raiz), "antes-de-*")),
                    key=lambda c: c[-len(momento):])
    for vieja in copias[:-RESPALDOS_A_CONSERVAR]:
        shutil.rmtree(vieja, ignore_errors=True)
    return destino


# ---------------------------------------------------------------- instalación

def _ruta_pendiente():
    return os.path.join(carpeta_actualizacion(), "pendiente.json")


def instalar(ruta_instalador, version):
    """Lanza el instalador y vuelve enseguida: la app tiene que cerrarse ya."""
    carpeta = carpeta_actualizacion()
    entorno = dict(os.environ)
    # La app que reabre el instalador hereda este entorno: sin esto, PyInstaller
    # la tomaría por un proceso hijo de la versión vieja.
    entorno["PYINSTALLER_RESET_ENVIRONMENT"] = "1"
    try:
        with open(_ruta_pendiente(), "w", encoding="utf-8") as f:
            json.dump({"version": version}, f)
        subprocess.Popen(
            [ruta_instalador, "/SILENT", "/NORESTART", "/ACTUALIZAR=1",
             "/LOG=" + os.path.join(carpeta, "instalacion.log")],
            env=entorno, cwd=carpeta, close_fds=True)
    except OSError as error:
        _borrar(_ruta_pendiente())
        raise ErrorActualizacion("Windows no dejó abrir el instalador.") from error


def resultado_anterior(actual=None):
    """
    Al abrir: ¿cómo terminó la actualización que se había lanzado?
    ("ok", versión), ("fallo", versión) o None si no había ninguna.
    """
    try:
        with open(_ruta_pendiente(), encoding="utf-8") as f:
            version = str(json.load(f)["version"])
    except (OSError, ValueError, KeyError, TypeError):
        return None
    finally:
        _borrar(_ruta_pendiente())
    return ("fallo" if es_mas_nueva(version, actual or version_instalada()) else "ok"), version


def borrar_descarga():
    _borrar(os.path.join(carpeta_actualizacion(), INSTALADOR))


def _borrar(ruta):
    try:
        os.remove(ruta)
    except OSError:
        pass


_mutex = None


def avisar_que_esta_abierta():
    """Mientras viva este proceso, el instalador sabe que tiene que esperar."""
    global _mutex
    if sys.platform.startswith("win") and _mutex is None:
        import ctypes
        _mutex = ctypes.windll.kernel32.CreateMutexW(None, False, NOMBRE_MUTEX)
