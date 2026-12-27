# ui/helpers/estilos.py
"""
Estilos centralizados y reactivos al tema.

- `estilos_globales()` arma la hoja de estilo GLOBAL (se aplica sobre el
  QApplication en main.py) y cubre casi toda la app de forma reactiva: fondos,
  textos, tablas, inputs, pestañas, scrollbars, combos, menús y diálogos.
- Los builders `estilo_*()` devuelven QSS de componentes puntuales a partir de
  la paleta vigente (`tema.c`), para que cada vista re-aplique en `tema.cambiado`.
- Los `COLOR_*` se mantienen por compatibilidad con modelos de tabla que sólo
  los usan como color de acento de TEXTO (legibles sobre claro y oscuro).
"""

import os

from ui.helpers.tema import tema

# Flechita para el indicador de despliegue de los combos (ruta con / para Qt).
_CHEVRON = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "assets", "chevron_down.svg"
).replace("\\", "/")

# --- Compatibilidad: acentos de texto usados dentro de modelos de tabla ---
COLOR_PRIMARIO = "#6d5df6"
COLOR_PRIMARIO_HOVER = "#5a48e0"
COLOR_TEXTO_PRINCIPAL = "#1b1f33"
COLOR_TEXTO_SECUNDARIO = "#6b7186"
COLOR_BORDE = "#e8eaf3"
COLOR_EXITO = "#16a34a"
COLOR_PELIGRO = "#ef4444"
COLOR_BLANCO = "#ffffff"

FONT_SIZE_TITULO = "18px"
FONT_SIZE_NORMAL = "14px"
FONT_SIZE_SMALL = "12px"


# ------------------------------------------------------------- builders

def estilo_boton_primario(px=int):
    """`px` = escala.px en el contenido que acompaña el zoom."""
    c = tema.c
    return f"""
        QPushButton {{
            background-color: {c['primario']};
            color: {c['sobre_primario']};
            border: none;
            border-radius: 10px;
            padding: {px(10)}px {px(18)}px;
            font-size: {px(14)}px;
            font-weight: 600;
        }}
        QPushButton:hover {{ background-color: {c['primario_hover']}; }}
    """


def estilo_boton_peligro():
    c = tema.c
    return f"""
        QPushButton {{
            background-color: {c['superficie']};
            color: {c['peligro']};
            border: 1px solid {c['peligro']};
            border-radius: 10px;
            padding: 10px 18px;
            font-size: 14px;
            font-weight: 600;
        }}
        QPushButton:hover {{ background-color: {c['peligro_suave']}; }}
    """


def estilo_boton_secundario():
    c = tema.c
    return f"""
        QPushButton {{
            background: {c['superficie']};
            border: 1px solid {c['borde']};
            border-radius: 10px;
            padding: 9px 14px;
            font-size: 13px;
            font-weight: 600;
            color: {c['texto']};
        }}
        QPushButton:hover {{ background: {c['hover']}; border-color: {c['primario']}; }}
    """


def estilo_boton_icono():
    c = tema.c
    return f"""
        QPushButton {{
            background: {c['superficie']};
            border: 1px solid {c['borde']};
            border-radius: 10px;
        }}
        QPushButton:hover {{ background: {c['hover']}; border-color: {c['primario']}; }}
    """


def estilo_input():
    c = tema.c
    return f"""
        QDoubleSpinBox, QSpinBox, QLineEdit {{
            border: 1px solid {c['borde']};
            border-radius: 9px;
            padding: 8px 11px;
            background: {c['input_bg']};
            color: {c['texto']};
            font-size: 13px;
            min-height: 20px;
        }}
        QDoubleSpinBox:focus, QSpinBox:focus, QLineEdit:focus {{ border: 1px solid {c['primario']}; }}
        QDoubleSpinBox:read-only {{ background: {c['superficie_alt']}; color: {c['texto_sec']}; }}
    """


def estilo_combo():
    c = tema.c
    return f"""
        QComboBox {{
            background: {c['input_bg']};
            border: 1px solid {c['borde']};
            border-radius: 10px;
            padding: 8px 12px;
            color: {c['texto']};
            font-size: 14px;
            font-weight: 600;
        }}
        QComboBox::drop-down {{ border: none; width: 22px; }}
    """


# --------------------------------------------------------- QSS global

def estilos_globales():
    c = tema.c
    return f"""
    /* ---- superficies base ---- */
    QMainWindow, QDialog {{ background-color: {c['fondo']}; }}
    QWidget {{ font-family: 'Segoe UI', system-ui, sans-serif; }}
    QMessageBox, QInputDialog {{ background-color: {c['superficie']}; }}
    QLabel {{ color: {c['texto']}; background: transparent; }}
    QToolTip {{
        background: {c['superficie']};
        color: {c['texto']};
        border: 1px solid {c['borde']};
        padding: 6px 8px;
        border-radius: 6px;
    }}

    /* ---- botones por defecto (los no estilizados) ---- */
    QPushButton {{
        background: {c['superficie']};
        color: {c['texto']};
        border: 1px solid {c['borde']};
        border-radius: 9px;
        padding: 8px 14px;
        font-size: 13px;
    }}
    QPushButton:hover {{ background: {c['hover']}; }}
    QPushButton:disabled {{ color: {c['texto_ter']}; }}

    /* ---- inputs ---- */
    QDoubleSpinBox, QSpinBox, QLineEdit {{
        background: {c['input_bg']};
        color: {c['texto']};
        border: 1px solid {c['borde']};
        border-radius: 9px;
        padding: 7px 10px;
        selection-background-color: {c['primario']};
        selection-color: {c['sobre_primario']};
    }}
    QDoubleSpinBox:focus, QSpinBox:focus, QLineEdit:focus {{ border: 1px solid {c['primario']}; }}

    /* ---- combos y sus popups ---- */
    QComboBox {{
        background: {c['input_bg']};
        color: {c['texto']};
        border: 1px solid {c['borde']};
        border-radius: 9px;
        padding: 7px 10px;
    }}
    QComboBox::drop-down {{
        subcontrol-origin: padding; subcontrol-position: center right;
        border: none; width: 24px;
    }}
    QComboBox::down-arrow {{ image: url("{_CHEVRON}"); width: 12px; height: 12px; }}
    QComboBox QAbstractItemView {{
        background: {c['superficie']};
        color: {c['texto']};
        border: 1px solid {c['borde']};
        selection-background-color: {c['seleccion']};
        selection-color: {c['texto']};
        outline: none;
        padding: 2px;
    }}
    QComboBox QAbstractItemView::item {{
        background: {c['superficie']};
        color: {c['texto']};
        min-height: 24px;
        padding: 3px 6px;
    }}
    QComboBox QAbstractItemView::item:selected,
    QComboBox QAbstractItemView::item:hover {{
        background: {c['seleccion']};
        color: {c['texto']};
    }}
    QMenu {{
        background: {c['superficie']};
        color: {c['texto']};
        border: 1px solid {c['borde']};
        padding: 4px;
    }}
    QMenu::item:selected {{ background: {c['seleccion']}; }}

    /* ---- pestañas (subtabs con documentMode) ---- */
    QTabWidget::pane {{
        border: 1px solid {c['borde']};
        border-radius: 12px;
        background: {c['superficie']};
        top: -1px;
    }}
    QTabBar::tab {{
        background: transparent;
        color: {c['texto_sec']};
        padding: 11px 20px;
        font-size: 14px;
        font-weight: 500;
        border-bottom: 2px solid transparent;
    }}
    QTabBar::tab:selected {{
        color: {c['primario']};
        border-bottom: 2px solid {c['primario']};
        font-weight: 600;
    }}
    QTabBar::tab:hover:!selected {{ color: {c['texto']}; }}

    /* ---- tablas ---- */
    QTableView {{
        border: none;
        background-color: {c['superficie']};
        color: {c['texto']};
        alternate-background-color: {c['superficie_alt']};
        gridline-color: {c['borde_suave']};
        selection-background-color: {c['seleccion']};
        selection-color: {c['texto']};
        font-size: 14px;
    }}
    QHeaderView {{ background-color: {c['superficie']}; }}
    QHeaderView::section {{
        background-color: {c['superficie']};
        color: {c['texto_sec']};
        padding: 11px;
        border: none;
        border-bottom: 2px solid {c['borde']};
        font-weight: bold;
        font-size: 12px;
        text-transform: uppercase;
    }}
    QTableCornerButton::section {{ background: {c['superficie']}; border: none; }}

    /* ---- scroll ---- */
    QScrollArea {{ border: none; background: transparent; }}
    QAbstractScrollArea {{ background: transparent; }}
    QScrollBar:vertical {{
        background: transparent; width: 12px; margin: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {c['borde']}; min-height: 30px; border-radius: 5px;
    }}
    QScrollBar::handle:vertical:hover {{ background: {c['texto_ter']}; }}
    QScrollBar:horizontal {{
        background: transparent; height: 12px; margin: 2px;
    }}
    QScrollBar::handle:horizontal {{
        background: {c['borde']}; min-width: 30px; border-radius: 5px;
    }}
    QScrollBar::handle:horizontal:hover {{ background: {c['texto_ter']}; }}
    QScrollBar::add-line, QScrollBar::sub-line {{ width: 0; height: 0; }}
    QScrollBar::add-page, QScrollBar::sub-page {{ background: transparent; }}
    """



def estilos_zoom_contenido():
    """
    Hoja de estilo CHICA con sólo los tamaños que dependen del zoom (fuentes y
    espaciados de tablas y pestañas), a la escala vigente. Se aplica sobre CADA
    PÁGINA del contenido —no sobre toda la app— para que hacer zoom no dispare un
    re-polish de todo el árbol de widgets (que costaba ~2,3 s por paso). Al ir en
    una página, sus reglas le ganan a las del stylesheet global para ese subárbol;
    sólo tocan tamaños, así que los colores del tema siguen viniendo del global.
    """
    from ui.helpers.escala import escala
    px = escala.px
    return f"""
    QTableView {{ font-size: {px(13)}px; }}
    QTableView QComboBox, QTableView QAbstractSpinBox, QTableView QLineEdit {{ font-size: {px(12)}px; }}
    QHeaderView::section {{ font-size: {px(12)}px; padding: {px(8)}px {px(4)}px; }}
    QTabBar::tab {{ font-size: {px(14)}px; padding: {px(8)}px {px(18)}px; }}
    """


# Compat: algunos módulos aún importan estos nombres.
GLOBAL_STYLES = estilos_globales()
ESTILO_BOTON_PRIMARIO = estilo_boton_primario()
ESTILO_BOTON_PELIGRO = estilo_boton_peligro()
