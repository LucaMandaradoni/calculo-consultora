"""
Sistema de tema claro / oscuro para toda la app.

Un único objeto `tema` (singleton) guarda el modo actual y expone la paleta de
colores vigente en `tema.c` (un dict rol -> color). Cuando el usuario cambia de
modo, `tema.alternar()` reescribe la paleta, persiste la preferencia y emite la
señal `cambiado`, a la que se conectan las vistas para re-aplicar sus estilos.

La barra lateral (sidebar) usa una paleta oscura CONSTANTE en ambos modos: es la
identidad de marca (como en el diseño de referencia). Sólo el área de contenido
cambia entre claro y oscuro.
"""

import os
import sys
import json

from PySide6.QtCore import QObject, Signal


# --------------------------------------------------------------- persistencia

if getattr(sys, "frozen", False):
    _BASE_DIR = os.path.dirname(sys.executable)
else:
    _BASE_DIR = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

_PATH_PREFS = os.path.join(_BASE_DIR, "config", "preferencias.json")


def _leer_prefs():
    try:
        with open(_PATH_PREFS, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def _guardar_prefs(data):
    """
    Persiste `data` MEZCLANDO con lo que ya haya (no pisa el resto de las
    preferencias): así el tema y el zoom conviven en el mismo archivo sin
    borrarse entre sí.
    """
    try:
        actuales = _leer_prefs()
        actuales.update(data)
        os.makedirs(os.path.dirname(_PATH_PREFS), exist_ok=True)
        with open(_PATH_PREFS, "w", encoding="utf-8") as f:
            json.dump(actuales, f, indent=4)
    except Exception:
        pass


# ------------------------------------------------------------------- paletas

# Barra lateral: navy profundo, idéntica en claro y oscuro (marca).
_SIDEBAR = {
    "side_bg":            "#171334",
    "side_bg_alt":        "#221d4d",   # caja del selector / hover del selector
    "side_borde":         "#2d2860",
    "side_texto":         "#b8b7d6",   # ítems de nav inactivos
    "side_texto_activo":  "#ffffff",
    "side_label":         "#7c79a8",   # "EMPRESA ACTIVA", "Tema"
    "side_hover":         "#231f49",
    "side_activo":        "#6d5df6",   # pill del ítem activo
    "side_marca":         "#ffffff",   # "Consultora"
    "side_acento":        "#9c8dff",   # "BIZ-T"
    "side_promo_1":       "#6d5df6",   # gradiente tarjeta promo
    "side_promo_2":       "#8b5cf6",
}

_CLARO = {
    "fondo":          "#f5f6fb",
    "superficie":     "#ffffff",
    "superficie_alt": "#f8f9fd",
    "texto":          "#1b1f33",
    "texto_sec":      "#6b7186",
    "texto_ter":      "#9aa0b4",
    "borde":          "#e8eaf3",
    "borde_suave":    "#f1f2f8",
    "primario":       "#6d5df6",
    "primario_hover": "#5a48e0",
    "primario_suave": "#eeecfe",
    "sobre_primario": "#ffffff",
    "exito":          "#16a34a",
    "exito_suave":    "#e7f7ee",
    "ambar":          "#d98b0b",
    "ambar_suave":    "#fdf1dd",
    "peligro":        "#ef4444",
    "peligro_suave":  "#fdecec",
    "input_bg":       "#ffffff",
    "hover":          "#f2f3f9",
    "seleccion":      "#eeecfe",
    "sombra":         28,               # alpha (0..255) de la sombra de las cards
}

_OSCURO = {
    "fondo":          "#0f0e24",
    "superficie":     "#1a1836",
    "superficie_alt": "#211f42",
    "texto":          "#ecedf7",
    "texto_sec":      "#a1a4c2",
    "texto_ter":      "#757996",
    "borde":          "#2b2952",
    "borde_suave":    "#242248",
    "primario":       "#8073f9",
    "primario_hover": "#6f61f2",
    "primario_suave": "#2a2760",
    "sobre_primario": "#ffffff",
    "exito":          "#34d399",
    "exito_suave":    "#15321f",
    "ambar":          "#fbbf24",
    "ambar_suave":    "#3a2c12",
    "peligro":        "#f87171",
    "peligro_suave":  "#3a1f22",
    "input_bg":       "#211f42",
    "hover":          "#26244c",
    # Selección más clara que la superficie para que la fila elegida se distinga
    # (antes casi se confundía con el fondo). El recuadro de acento del delegate
    # marca además la celda actual.
    "seleccion":      "#3b3480",
    "sombra":         90,
}


class Tema(QObject):
    cambiado = Signal()

    def __init__(self):
        super().__init__()
        modo = _leer_prefs().get("tema", "claro")
        self.modo = modo if modo in ("claro", "oscuro") else "claro"
        self.c = self._construir()

    def _construir(self):
        base = _OSCURO if self.modo == "oscuro" else _CLARO
        return {**_SIDEBAR, **base}

    def es_oscuro(self):
        return self.modo == "oscuro"

    def set_modo(self, modo):
        if modo not in ("claro", "oscuro") or modo == self.modo:
            return
        self.modo = modo
        self.c = self._construir()
        _guardar_prefs({"tema": self.modo})
        self.cambiado.emit()

    def alternar(self):
        self.set_modo("claro" if self.modo == "oscuro" else "oscuro")


# Singleton global
tema = Tema()
