# ui/styles.py
from PySide6.QtGui import QColor

# Paleta de Colores Moderna (Tailwind Palette)
COLOR_FONDO = "#f8fafc"
COLOR_PRIMARIO = "#2563eb"      # Azul moderno
COLOR_PRIMARIO_HOVER = "#1d4ed8"
COLOR_TEXTO_PRINCIPAL = "#1e293b"
COLOR_TEXTO_SECUNDARIO = "#64748b"
COLOR_BORDE = "#e2e8f0"
COLOR_EXITO = "#10b981"         # Verde
COLOR_PELIGRO = "#ef4444"      # Rojo
COLOR_BLANCO = "#ffffff"

# Tamaños de fuente recomendados
FONT_SIZE_KPI_VALOR = "28px"
FONT_SIZE_TITULO = "18px"
FONT_SIZE_NORMAL = "14px"
FONT_SIZE_SMALL = "12px"

# Estilos de Componentes Reutilizables (QSS)
ESTILO_BOTON_PRIMARIO = f"""
    QPushButton {{
        background-color: {COLOR_PRIMARIO};
        color: {COLOR_BLANCO};
        border-radius: 10px;
        padding: 10px 20px;
        font-size: {FONT_SIZE_NORMAL};
        font-weight: 600;
    }}
    QPushButton:hover {{ background-color: {COLOR_PRIMARIO_HOVER}; }}
"""

ESTILO_BOTON_PELIGRO = f"""
    QPushButton {{
        background-color: {COLOR_BLANCO};
        color: {COLOR_PELIGRO};
        border: 1px solid #fecaca;
        border-radius: 10px;
        padding: 10px 20px;
        font-size: {FONT_SIZE_NORMAL};
    }}
    QPushButton:hover {{ background-color: #fef2f2; }}
"""

# Hoja de Estilo Global (QSS)
GLOBAL_STYLES = f"""
    QMainWindow {{ background-color: {COLOR_FONDO}; }}
    
    QLabel {{ 
        color: {COLOR_TEXTO_PRINCIPAL}; 
        font-family: 'Segoe UI', system-ui, sans-serif; 
    }}
    
    /* Estilo de las Pestañas */
    QTabWidget::pane {{ 
        border: 1px solid {COLOR_BORDE}; 
        border-radius: 12px; 
        background: {COLOR_BLANCO}; 
        top: -1px; 
    }}
    
    QTabBar::tab {{
        background: transparent;
        color: {COLOR_TEXTO_SECUNDARIO};
        padding: 12px 24px;
        font-size: {FONT_SIZE_NORMAL};
        font-weight: 500;
        border-bottom: 2px solid transparent;
    }}
    
    QTabBar::tab:selected {{
        color: {COLOR_PRIMARIO};
        border-bottom: 2px solid {COLOR_PRIMARIO};
        font-weight: 600;
    }}

    /* Estilo de las Tablas */
    QTableView {{
        border: none;
        background-color: {COLOR_BLANCO};
        selection-background-color: #eff6ff;
        selection-color: {COLOR_PRIMARIO};
        alternate-background-color: #fcfcfd;
        gridline-color: #f1f5f9;
        font-size: {FONT_SIZE_NORMAL};
    }}

    QHeaderView::section {{
        background-color: {COLOR_BLANCO};
        padding: 12px;
        border: none;
        border-bottom: 2px solid {COLOR_BORDE};
        color: {COLOR_TEXTO_SECUNDARIO};
        font-weight: bold;
        font-size: 13px;
        text-transform: uppercase;
    }}
"""