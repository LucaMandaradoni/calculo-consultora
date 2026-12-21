"""
Datos que vienen de afuera: IPC del INDEC, dolar blue e inflacion del rubro.

Sin servidor propio. Al abrir, la app consulta:

  - IPC mensual (nivel general, variacion % mensual):
      1. API de Series de Tiempo de datos.gob.ar (oficial, gratis, sin clave).
      2. ArgentinaDatos (comunitaria): respaldo, y suele publicar antes que
         datos.gob.ar, que a veces se atrasa algunos meses.
  - Dolar blue (venta):
      1. DolarApi.  2. Bluelytics como respaldo.
  - La PLANILLA DE LA CONSULTORA (Google Sheet publicada como CSV). La carga la
    contadora y PISA a todo lo anterior: inflacion del rubro, y si hace falta
    IPC, IPC proyectado o dolar.

Lo ultimo que trajo cada fuente se guarda en `datos_externos.json` (carpeta de
datos del usuario). Sin internet, o si una fuente falla, se usa esa copia y la
pantalla muestra de que fecha es.

Este modulo no depende de Qt: lo usan el controlador (en un hilo aparte) y los
tests.
"""

import csv
import datetime
import io
import json
import os
import re
import ssl
import unicodedata
import urllib.error
import urllib.request

from helpers.calendario import MESES_DEL_ANIO
from helpers.rutas import carpeta_datos

# ---------------------------------------------------------------- fuentes

URL_INDEC = (
    "https://apis.datos.gob.ar/series/api/series/"
    "?ids=148.3_INIVELNAL_DICI_M_26&representation_mode=percent_change"
    "&limit=36&sort=desc&format=json"
)
URL_ARGENTINADATOS = "https://api.argentinadatos.com/v1/finanzas/indices/inflacion"
URL_DOLARAPI = "https://dolarapi.com/v1/dolares/blue"
URL_BLUELYTICS = "https://api.bluelytics.com.ar/v2/latest"

TIEMPO_ESPERA = 10          # segundos por consulta
MESES_DE_IPC_A_GUARDAR = 36

#: Prioridad: las que estan mas abajo pisan a las de arriba.
FUENTES = [
    # (clave, nombre que ve el usuario)
    ("argentinadatos", "ArgentinaDatos"),
    ("indec", "INDEC (datos.gob.ar)"),
    ("bluelytics", "Bluelytics"),
    ("dolarapi", "DolarApi"),
    ("consultora", "Planilla de la consultora"),
]
NOMBRES_FUENTES = dict(FUENTES)

ARCHIVO_CACHE = "datos_externos.json"
ARCHIVO_CONFIG = "fuentes.json"

CONFIG_POR_DEFECTO = {
    # URL de la Google Sheet de la consultora publicada como CSV
    # (Archivo > Compartir > Publicar en la web > CSV). Vacio = no se usa.
    "planilla_consultora_csv": "",
    # True solo en la copia de la consultora: deja editar a mano la inflacion
    # real y el dolar aunque vengan de afuera. Los clientes lo tienen en False.
    "permitir_editar_inflacion": False,
}


# ---------------------------------------------------------------- config

def _ruta_config_del_programa():
    raiz = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(raiz, "config", ARCHIVO_CONFIG)


def leer_config():
    """
    Config del programa (`config/fuentes.json`, viaja con el instalador) y, si
    existe, la del usuario (`fuentes.json` en su carpeta de datos), que la pisa.
    """
    config = dict(CONFIG_POR_DEFECTO)
    for ruta in (_ruta_config_del_programa(), os.path.join(carpeta_datos(), ARCHIVO_CONFIG)):
        try:
            with open(ruta, "r", encoding="utf-8") as archivo:
                leido = json.load(archivo)
        except (OSError, ValueError):
            continue
        if isinstance(leido, dict):
            config.update({k: v for k, v in leido.items() if k in CONFIG_POR_DEFECTO})
    return config


# ---------------------------------------------------------------- red

def _descargar(url):
    pedido = urllib.request.Request(url, headers={
        "User-Agent": "ConsultoraPro/1.0",
        "Accept": "application/json, text/csv, */*",
    })
    contexto = ssl.create_default_context()
    with urllib.request.urlopen(pedido, timeout=TIEMPO_ESPERA, context=contexto) as resp:
        return resp.read().decode("utf-8-sig")


# ------------------------------------------------------- lectores (sin red)
#
# Cada lector recibe el texto descargado y devuelve un dict parcial con el
# mismo formato:
#   {"ipc": {"2026-09": 1.9}, "ipc_proyectado": {...},
#    "dolar_blue": {"valor": 1690.0, "fecha": "2026-12-20"},
#    "inflacion_rubro": {"Gastronomía": {"2026": 35.0}}}
# Los porcentajes van en % (1.9 = 1,9 %), como los carga el usuario.

def _ultimos_meses(ipc):
    claves = sorted(ipc)[-MESES_DE_IPC_A_GUARDAR:]
    return {clave: ipc[clave] for clave in claves}


def leer_indec(texto):
    datos = json.loads(texto)
    ipc = {}
    for fecha, valor in datos.get("data", []):
        if valor is None:
            continue
        # La API devuelve la variacion como fraccion (0.0193 = 1,93 %). El INDEC
        # publica con un decimal: se redondea igual para que coincida.
        ipc[str(fecha)[:7]] = round(float(valor) * 100, 1)
    if not ipc:
        raise ValueError("la respuesta no trae datos de IPC")
    return {"ipc": _ultimos_meses(ipc)}


def leer_argentinadatos(texto):
    ipc = {}
    for fila in json.loads(texto):
        if fila.get("valor") is None or not fila.get("fecha"):
            continue
        ipc[str(fila["fecha"])[:7]] = round(float(fila["valor"]), 1)
    if not ipc:
        raise ValueError("la respuesta no trae datos de IPC")
    return {"ipc": _ultimos_meses(ipc)}


def leer_dolarapi(texto):
    datos = json.loads(texto)
    venta = datos.get("venta")
    if not venta:
        raise ValueError("la respuesta no trae el dolar blue")
    return {"dolar_blue": {"valor": float(venta),
                           "fecha": str(datos.get("fechaActualizacion") or "")[:10]}}


def leer_bluelytics(texto):
    datos = json.loads(texto)
    venta = (datos.get("blue") or {}).get("value_sell")
    if not venta:
        raise ValueError("la respuesta no trae el dolar blue")
    return {"dolar_blue": {"valor": float(venta),
                           "fecha": str(datos.get("last_update") or "")[:10]}}


def _normalizar(texto):
    texto = unicodedata.normalize("NFKD", str(texto or "")).encode("ascii", "ignore").decode()
    return re.sub(r"[\s\-]+", "_", texto.strip().lower())


_TIPOS_DE_DATO = {
    "ipc": "ipc", "ipc_real": "ipc", "inflacion": "ipc", "inflacion_real": "ipc",
    "ipc_proyectado": "ipc_proyectado", "inflacion_proyectada": "ipc_proyectado",
    "dolar": "dolar_blue", "dolar_blue": "dolar_blue",
    "inflacion_rubro": "inflacion_rubro", "inflacion_del_rubro": "inflacion_rubro",
    "rubro": "inflacion_rubro",
}

_MESES_TEXTO = {
    "ene": 1, "feb": 2, "mar": 3, "abr": 4, "may": 5, "jun": 6,
    "jul": 7, "ago": 8, "sep": 9, "set": 9, "oct": 10, "nov": 11, "dic": 12,
}


def leer_numero(texto):
    """
    Numero escrito a la argentina o a la inglesa: '2,5', '2.5', '1.690',
    '1.690,50', '2,5 %'. Devuelve None si no hay numero.
    """
    texto = str(texto or "").replace("%", "").replace("$", "").replace(" ", "").strip()
    if not texto:
        return None
    if "," in texto and "." in texto:
        if texto.rfind(",") > texto.rfind("."):
            texto = texto.replace(".", "").replace(",", ".")   # 1.690,50
        else:
            texto = texto.replace(",", "")                     # 1,690.50
    elif "," in texto:
        texto = texto.replace(",", ".")
    elif re.fullmatch(r"-?\d{1,3}(\.\d{3})+", texto):
        texto = texto.replace(".", "")                         # 1.690 = mil seiscientos
    try:
        return float(texto)
    except ValueError:
        return None


def leer_periodo(texto):
    """
    Mes como 'AAAA-MM'. Acepta 2026-11, 2026-11-01, 11/2026, 1/11/2026, nov-2026,
    nov 2026. Devuelve None si no se entiende.
    """
    texto = str(texto or "").strip().lower()
    if not texto:
        return None
    m = re.fullmatch(r"(\d{4})[-/](\d{1,2})(?:[-/]\d{1,2})?", texto)
    if m:
        anio, mes = int(m.group(1)), int(m.group(2))
    else:
        m = re.fullmatch(r"(?:\d{1,2}[-/])?(\d{1,2})[-/](\d{4})", texto)
        if m:
            mes, anio = int(m.group(1)), int(m.group(2))
        else:
            m = re.fullmatch(r"([a-z]{3})[a-z]*\.?[\s\-/]*(\d{2}|\d{4})", texto)
            if not m or m.group(1) not in _MESES_TEXTO:
                return None
            mes, anio = _MESES_TEXTO[m.group(1)], int(m.group(2))
            if anio < 100:
                anio += 2000
    if not 1 <= mes <= 12:
        return None
    return f"{anio:04d}-{mes:02d}"


def leer_planilla_consultora(texto):
    """
    La planilla tiene una fila de titulos y despues una fila por dato:

        dato             | periodo  | rubro        | valor
        inflacion_rubro  | 2026     | Gastronomía  | 35
        ipc              | 2026-11  |              | 2,5
        ipc_proyectado   | 2027-01  |              | 2
        dolar_blue       |          |              | 1690

    Las filas que no se entienden se ignoran (asi la contadora puede dejar notas).
    """
    filas = list(csv.reader(io.StringIO(texto)))
    if not filas:
        raise ValueError("la planilla está vacía")
    titulos = [_normalizar(t) for t in filas[0]]
    faltan = [t for t in ("dato", "valor") if t not in titulos]
    if faltan:
        raise ValueError("a la planilla le faltan las columnas: " + ", ".join(faltan))

    def columna(fila, nombre):
        if nombre not in titulos:
            return ""
        i = titulos.index(nombre)
        return fila[i].strip() if i < len(fila) else ""

    datos = {}
    for fila in filas[1:]:
        tipo = _TIPOS_DE_DATO.get(_normalizar(columna(fila, "dato")))
        valor = leer_numero(columna(fila, "valor"))
        if tipo is None or valor is None:
            continue
        periodo = columna(fila, "periodo")
        if tipo in ("ipc", "ipc_proyectado"):
            mes = leer_periodo(periodo)
            if mes:
                datos.setdefault(tipo, {})[mes] = valor
        elif tipo == "dolar_blue":
            datos["dolar_blue"] = {"valor": valor, "fecha": periodo}
        elif tipo == "inflacion_rubro":
            rubro = columna(fila, "rubro") or "General"
            anio = re.search(r"\d{4}", periodo)
            datos.setdefault("inflacion_rubro", {}).setdefault(rubro, {})[
                anio.group(0) if anio else ""] = valor
    return datos


LECTORES = {
    "indec": (URL_INDEC, leer_indec),
    "argentinadatos": (URL_ARGENTINADATOS, leer_argentinadatos),
    "dolarapi": (URL_DOLARAPI, leer_dolarapi),
    "bluelytics": (URL_BLUELYTICS, leer_bluelytics),
}


# ---------------------------------------------------------------- cache

def ruta_cache():
    return os.path.join(carpeta_datos(), ARCHIVO_CACHE)


def leer_cache():
    try:
        with open(ruta_cache(), "r", encoding="utf-8") as archivo:
            cache = json.load(archivo)
    except (OSError, ValueError):
        return {"fuentes": {}}
    if not isinstance(cache, dict) or not isinstance(cache.get("fuentes"), dict):
        return {"fuentes": {}}
    return cache


def guardar_cache(cache):
    ruta = ruta_cache()
    temporal = ruta + ".tmp"
    with open(temporal, "w", encoding="utf-8") as archivo:
        json.dump(cache, archivo, indent=2, ensure_ascii=False)
    os.replace(temporal, ruta)


def _ahora():
    return datetime.datetime.now().replace(microsecond=0).isoformat()


def consultar(cache=None, config=None, descargar=_descargar):
    """
    Consulta todas las fuentes y devuelve la cache nueva. Una fuente que falla
    conserva lo que habia traido la ultima vez y anota el error.
    `descargar` se inyecta en los tests.
    """
    cache = json.loads(json.dumps(cache or {"fuentes": {}}))   # copia profunda
    config = config or leer_config()
    pedidos = dict(LECTORES)
    url_consultora = (config.get("planilla_consultora_csv") or "").strip()
    if url_consultora:
        pedidos["consultora"] = (url_consultora, leer_planilla_consultora)
    else:
        cache["fuentes"].pop("consultora", None)

    for clave, (url, lector) in pedidos.items():
        anterior = cache["fuentes"].get(clave, {})
        try:
            datos = lector(descargar(url))
        except Exception as error:   # red, formato, lo que sea: se sigue con la copia
            cache["fuentes"][clave] = {**anterior, "error": _describir_error(error),
                                       "ultimo_intento": _ahora()}
        else:
            cache["fuentes"][clave] = {"datos": datos, "consultado": _ahora(),
                                       "ultimo_intento": _ahora(), "error": None}
    return cache


def _describir_error(error):
    texto = str(error) or error.__class__.__name__
    if isinstance(error, urllib.error.HTTPError):
        return f"el sitio respondió con error {error.code}"
    if isinstance(error, OSError):
        return "sin conexión o el sitio no respondió"
    return texto[:200]


# ---------------------------------------------------------------- vista unida

class DatosExternos:
    """
    Lo que trajeron todas las fuentes, unido por prioridad. Cada valor recuerda
    de que fuente vino y cuando se consulto, para mostrarlo en pantalla.
    """

    def __init__(self, cache=None, config=None):
        self.cache = cache or {"fuentes": {}}
        self.config = config or dict(CONFIG_POR_DEFECTO)
        self.ipc = {}              # "AAAA-MM" -> (valor, origen)
        self.ipc_proyectado = {}
        self.dolar_blue = None     # (valor, origen)
        self.inflacion_rubro = {}  # rubro -> {"AAAA": (valor, origen)}
        for clave, _nombre in FUENTES:
            fuente = self.cache["fuentes"].get(clave) or {}
            datos = fuente.get("datos")
            if not datos:
                continue
            origen = Origen(clave, fuente.get("consultado"))
            for mes, valor in (datos.get("ipc") or {}).items():
                self.ipc[mes] = (valor, origen)
            for mes, valor in (datos.get("ipc_proyectado") or {}).items():
                self.ipc_proyectado[mes] = (valor, origen)
            if datos.get("dolar_blue"):
                self.dolar_blue = (datos["dolar_blue"]["valor"],
                                   Origen(clave, fuente.get("consultado"),
                                          datos["dolar_blue"].get("fecha")))
            for rubro, por_anio in (datos.get("inflacion_rubro") or {}).items():
                destino = self.inflacion_rubro.setdefault(rubro, {})
                for anio, valor in por_anio.items():
                    destino[anio] = (valor, origen)

    @property
    def permite_editar(self):
        return bool(self.config.get("permitir_editar_inflacion"))

    def rubros(self):
        return sorted(self.inflacion_rubro, key=str.lower)

    def inflacion_de_rubro(self, rubro, anio_proyectado):
        """
        Inflacion del rubro para proyectar `anio_proyectado`: la medida en el año
        anterior; si no esta, la del ultimo año disponible antes de ese.
        Devuelve (valor, origen, anio) o None.
        """
        por_anio = self.inflacion_rubro.get(rubro)
        if not por_anio:
            return None
        candidatos = [a for a in por_anio if a and a.isdigit() and int(a) < anio_proyectado]
        if candidatos:
            anio = max(candidatos, key=int)
        elif "" in por_anio:
            anio = ""
        else:
            anio = max(por_anio)
        valor, origen = por_anio[anio]
        return valor, origen, anio

    # ---- estado para la barra superior ----

    def ultima_consulta_ok(self):
        fechas = [f.get("consultado") for f in self.cache["fuentes"].values() if f.get("consultado")]
        return max(fechas) if fechas else None

    def fuentes_con_error(self):
        return [(NOMBRES_FUENTES.get(clave, clave), f["error"])
                for clave, f in self.cache["fuentes"].items() if f.get("error")]

    def resumen_por_fuente(self):
        """Lineas legibles con el estado de cada fuente."""
        lineas = []
        for clave, nombre in FUENTES:
            fuente = self.cache["fuentes"].get(clave)
            if fuente is None:
                if clave == "consultora":
                    lineas.append(f"• {nombre}: no configurada")
                continue
            consultado = formatear_fecha(fuente.get("consultado")) or "nunca"
            if fuente.get("error"):
                lineas.append(f"• {nombre}: no respondió ({fuente['error']}). "
                              f"Se usa la copia del {consultado}.")
            else:
                lineas.append(f"• {nombre}: al día (consultado {consultado})")
        return lineas


class Origen:
    """De donde salio un valor: para el tooltip y para bloquear la edicion."""

    def __init__(self, fuente, consultado, fecha_dato=None):
        self.fuente = fuente
        self.consultado = consultado
        self.fecha_dato = fecha_dato

    @property
    def nombre(self):
        return NOMBRES_FUENTES.get(self.fuente, self.fuente)

    def describir(self):
        texto = f"Dato de {self.nombre}"
        if self.fecha_dato:
            texto += f" del {formatear_fecha(self.fecha_dato)}"
        if self.consultado:
            texto += f" (consultado el {formatear_fecha(self.consultado)})"
        return texto

    def __eq__(self, otro):
        return isinstance(otro, Origen) and vars(self) == vars(otro)

    def __repr__(self):
        return f"Origen({self.fuente}, {self.consultado})"


def formatear_fecha(iso):
    """'2026-12-20T16:02:11' -> '20/12/2026 16:02'; '2026-12-20' -> '20/12/2026'."""
    if not iso:
        return ""
    try:
        if "T" in iso:
            fecha = datetime.datetime.fromisoformat(iso[:19])
            return fecha.strftime("%d/%m/%Y %H:%M")
        return datetime.date.fromisoformat(iso[:10]).strftime("%d/%m/%Y")
    except ValueError:
        return iso


# ------------------------------------------------------ aplicar a una empresa

def _clave_mes(anio, mes):
    return f"{anio:04d}-{mes + 1:02d}"


def aplicar(empresa, datos):
    """
    Escribe en la empresa los valores que vinieron de afuera y anota en
    `empresa.origen_externo` cuales son, para que la pantalla los bloquee.

    Claves de `origen_externo`:
        ("real", casillero), ("proyectada", casillero)  casillero 0 = dic anterior
        "dolar", "rubro"
    Devuelve True si cambio algun numero.
    """
    anio = empresa.anio_base
    origenes = {}
    cambio = False

    def poner(atributo, valor):
        nonlocal cambio
        if getattr(empresa, atributo) != valor:
            setattr(empresa, atributo, valor)
            cambio = True

    # IPC real: los meses del año en curso y diciembre del anterior.
    reales = list(empresa.inflaciones_mensuales_reales or [])
    reales += [None] * (MESES_DEL_ANIO - len(reales))
    for mes in range(MESES_DEL_ANIO):
        dato = datos.ipc.get(_clave_mes(anio, mes))
        if dato:
            reales[mes] = dato[0]
            origenes[("real", mes + 1)] = dato[1]
    poner("inflaciones_mensuales_reales", reales)

    dic_anterior = datos.ipc.get(_clave_mes(anio - 1, 11))
    if dic_anterior:
        # Diciembre pasado ya es un dato conocido: vale tanto para arrancar la
        # proyeccion como para el presupuesto real.
        poner("inflacion_dic_anterior_real", dic_anterior[0])
        poner("inflacion_dic_anterior", dic_anterior[0])
        origenes[("real", 0)] = dic_anterior[1]
        origenes[("proyectada", 0)] = dic_anterior[1]

    # IPC proyectado: solo si la consultora lo carga en su planilla.
    proyectadas = list(empresa.inflaciones_mensuales or [])
    proyectadas += [0.0] * (MESES_DEL_ANIO - len(proyectadas))
    for mes in range(MESES_DEL_ANIO):
        dato = datos.ipc_proyectado.get(_clave_mes(anio, mes))
        if dato:
            proyectadas[mes] = dato[0]
            origenes[("proyectada", mes + 1)] = dato[1]
    poner("inflaciones_mensuales", proyectadas)

    if datos.dolar_blue:
        empresa.dolar_automatico = datos.dolar_blue[0]
        origenes["dolar"] = datos.dolar_blue[1]
        # Con el candado abierto el cliente usa su propia cotizacion: no se pisa.
        if not empresa.dolar_propio:
            poner("cotizacion_dolar", datos.dolar_blue[0])

    if empresa.modo_inflacion_rubro == "consultora":
        encontrado = datos.inflacion_de_rubro(empresa.rubro_actividad, anio)
        if encontrado:
            valor, origen, anio_dato = encontrado
            poner("inflacion_rubro_consultora", valor)
            origenes["rubro"] = origen
            empresa.anio_inflacion_rubro_consultora = anio_dato

    empresa.origen_externo = origenes
    empresa.edicion_externa_permitida = datos.permite_editar
    return cambio
