"""
Iconos vectoriales (line-style) generados en runtime desde SVG propio.

Se dibujan con QSvgRenderer sobre un QPixmap, así:
  - Se ven nítidos en cualquier DPI (Windows incluido).
  - Se pueden pintar en cualquier color -> siguen el tema (claro/oscuro, sidebar).
  - No dependen de fuentes de emoji del sistema (que en Windows salían como ▯).

Uso:
    from ui.helpers.iconos import icono
    boton.setIcon(icono("plus", "#ffffff"))
    boton.setIconSize(QSize(18, 18))
"""

from PySide6.QtSvg import QSvgRenderer
from PySide6.QtGui import QIcon, QPixmap, QPainter
from PySide6.QtCore import QByteArray, Qt


# Cuerpo interno de cada icono (viewBox 0 0 24 24). Formas geométricas simples.
# Donde hace falta un relleno sólido se usa fill="{color}".
_ICONOS = {
    # marca / empresa
    "building": (
        '<path d="M6 21V4a1 1 0 0 1 1-1h6a1 1 0 0 1 1 1v17"/>'
        '<path d="M14 9h4a1 1 0 0 1 1 1v11"/>'
        '<path d="M3 21h18"/>'
        '<path d="M9 7h1.5M9 11h1.5M9 15h1.5"/>'
    ),
    # navegación
    "database": (
        '<ellipse cx="12" cy="5" rx="7.5" ry="3"/>'
        '<path d="M4.5 5v6c0 1.66 3.36 3 7.5 3s7.5-1.34 7.5-3V5"/>'
        '<path d="M4.5 11v6c0 1.66 3.36 3 7.5 3s7.5-1.34 7.5-3v-6"/>'
    ),
    "barras": (
        '<path d="M3.5 3.5v17h17"/>'
        '<rect x="7" y="12" width="2.6" height="6" rx="1"/>'
        '<rect x="11.7" y="8" width="2.6" height="10" rx="1"/>'
        '<rect x="16.4" y="5" width="2.6" height="13" rx="1"/>'
    ),
    "tendencia": (
        '<polyline points="3 16.5 9 10.5 13 14.5 21 6.5"/>'
        '<polyline points="15.5 6.5 21 6.5 21 12"/>'
    ),
    "documento": (
        '<path d="M14 3H7a2 2 0 0 0-2 2v14a2 2 0 0 0 2 2h10a2 2 0 0 0 2-2V8z"/>'
        '<path d="M14 3v5h5"/>'
        '<path d="M9 13h6M9 17h4"/>'
    ),
    "desvios": (
        '<path d="M3 12h4l3 7 4-14 3 7h4"/>'
    ),
    "porcentaje": (
        '<line x1="19" y1="5" x2="5" y2="19"/>'
        '<circle cx="7.5" cy="7.5" r="2.4"/>'
        '<circle cx="16.5" cy="16.5" r="2.4"/>'
    ),
    "capas": (
        '<path d="M12 2.5 2.5 7 12 11.5 21.5 7 12 2.5Z"/>'
        '<path d="M2.5 12 12 16.5 21.5 12"/>'
        '<path d="M2.5 16.5 12 21 21.5 16.5"/>'
    ),
    # KPIs
    "objetivo": (
        '<circle cx="12" cy="12" r="8.5"/>'
        '<circle cx="12" cy="12" r="4.8"/>'
        '<circle cx="12" cy="12" r="1.5" fill="{color}" stroke="none"/>'
    ),
    "calendario": (
        '<rect x="3.5" y="4.5" width="17" height="16" rx="2"/>'
        '<line x1="3.5" y1="9.5" x2="20.5" y2="9.5"/>'
        '<line x1="8" y1="2.5" x2="8" y2="6"/>'
        '<line x1="16" y1="2.5" x2="16" y2="6"/>'
        '<circle cx="8.5" cy="14" r="0.9" fill="{color}" stroke="none"/>'
        '<circle cx="12" cy="14" r="0.9" fill="{color}" stroke="none"/>'
        '<circle cx="15.5" cy="14" r="0.9" fill="{color}" stroke="none"/>'
    ),
    "billetera": (
        '<rect x="3" y="6" width="18" height="13" rx="2.5"/>'
        '<path d="M3 10.5h18"/>'
        '<circle cx="16.5" cy="14.5" r="1.4" fill="{color}" stroke="none"/>'
    ),
    # utilitarios
    "engranaje": (
        '<circle cx="12" cy="12" r="3.2"/>'
        '<line x1="12" y1="2.5" x2="12" y2="5.4"/>'
        '<line x1="12" y1="18.6" x2="12" y2="21.5"/>'
        '<line x1="2.5" y1="12" x2="5.4" y2="12"/>'
        '<line x1="18.6" y1="12" x2="21.5" y2="12"/>'
        '<line x1="5.2" y1="5.2" x2="7.3" y2="7.3"/>'
        '<line x1="16.7" y1="16.7" x2="18.8" y2="18.8"/>'
        '<line x1="5.2" y1="18.8" x2="7.3" y2="16.7"/>'
        '<line x1="16.7" y1="7.3" x2="18.8" y2="5.2"/>'
    ),
    "chevron-abajo": '<polyline points="6 9.5 12 15.5 18 9.5"/>',
    "chevron-arriba": '<polyline points="6 14.5 12 8.5 18 14.5"/>',
    "chevron-derecha": '<polyline points="9.5 6 15.5 12 9.5 18"/>',
    "mas": '<line x1="12" y1="5" x2="12" y2="19"/><line x1="5" y1="12" x2="19" y2="12"/>',
    "menos": '<line x1="5" y1="12" x2="19" y2="12"/>',
    "tacho": (
        '<polyline points="3.5 6 20.5 6"/>'
        '<path d="M18.5 6v13.5a2 2 0 0 1-2 2h-9a2 2 0 0 1-2-2V6m3 0V4.5a2 2 0 0 1 2-2h3a2 2 0 0 1 2 2V6"/>'
        '<line x1="10" y1="10.5" x2="10" y2="17"/>'
        '<line x1="14" y1="10.5" x2="14" y2="17"/>'
    ),
    "lapiz": (
        '<path d="M4 20h4L18.5 9.5a1.8 1.8 0 0 0-2.5-2.5L5.5 17.5 4 20Z"/>'
        '<line x1="14.5" y1="8.5" x2="17" y2="11"/>'
    ),
    "luna": '<path d="M20.5 13A8.5 8.5 0 1 1 11 3.5 6.6 6.6 0 0 0 20.5 13Z"/>',
    "sol": (
        '<circle cx="12" cy="12" r="4"/>'
        '<line x1="12" y1="2.5" x2="12" y2="4.5"/>'
        '<line x1="12" y1="19.5" x2="12" y2="21.5"/>'
        '<line x1="2.5" y1="12" x2="4.5" y2="12"/>'
        '<line x1="19.5" y1="12" x2="21.5" y2="12"/>'
        '<line x1="5" y1="5" x2="6.4" y2="6.4"/>'
        '<line x1="17.6" y1="17.6" x2="19" y2="19"/>'
        '<line x1="5" y1="19" x2="6.4" y2="17.6"/>'
        '<line x1="17.6" y1="6.4" x2="19" y2="5"/>'
    ),
    "alerta": (
        '<path d="M10.3 3.9 1.9 18a2 2 0 0 0 1.7 3h16.8a2 2 0 0 0 1.7-3L13.7 3.9a2 2 0 0 0-3.4 0Z"/>'
        '<line x1="12" y1="9" x2="12" y2="13.5"/>'
        '<circle cx="12" cy="17" r="0.6" fill="{color}" stroke="none"/>'
    ),
    "descargar": (
        '<path d="M21 15v3.5a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V15"/>'
        '<polyline points="7.5 10.5 12 15 16.5 10.5"/>'
        '<line x1="12" y1="15" x2="12" y2="3.5"/>'
    ),
    "filtros": (
        '<line x1="5" y1="21" x2="5" y2="14"/><line x1="5" y1="10" x2="5" y2="3"/>'
        '<line x1="12" y1="21" x2="12" y2="12"/><line x1="12" y1="8" x2="12" y2="3"/>'
        '<line x1="19" y1="21" x2="19" y2="16"/><line x1="19" y1="12" x2="19" y2="3"/>'
        '<line x1="2.5" y1="14" x2="7.5" y2="14"/>'
        '<line x1="9.5" y1="8" x2="14.5" y2="8"/>'
        '<line x1="16.5" y1="16" x2="21.5" y2="16"/>'
    ),
    "cohete": (
        '<path d="M12 2.5c2.6 2.3 3.5 5.6 3.5 8.5L14 15h-4l-1.5-4c0-2.9.9-6.2 3.5-8.5Z"/>'
        '<circle cx="12" cy="8.5" r="1.3" fill="{color}" stroke="none"/>'
        '<path d="M10 14 7 16v3l2.5-1.8"/>'
        '<path d="M14 14l3 2v3l-2.5-1.8"/>'
    ),
    "ayuda": (
        '<circle cx="12" cy="12" r="9"/>'
        '<path d="M9.2 9.2a2.8 2.8 0 0 1 5.4 1c0 1.8-2.6 2.3-2.6 4"/>'
        '<circle cx="12" cy="17" r="0.6" fill="{color}" stroke="none"/>'
    ),
    "reloj-giro": (
        '<path d="M3.5 12a8.5 8.5 0 1 1 2.6 6.1"/>'
        '<polyline points="3.2 14.5 3.2 18.2 6.9 18.2"/>'
        '<polyline points="12 7.5 12 12 15 13.5"/>'
    ),
}


def svg_str(nombre, color, stroke=1.9):
    cuerpo = _ICONOS[nombre].replace("{color}", color)
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="{stroke}" stroke-linecap="round" '
        f'stroke-linejoin="round">{cuerpo}</svg>'
    )


def pixmap(nombre, color, size=20, stroke=1.9):
    ren = QSvgRenderer(QByteArray(svg_str(nombre, color, stroke).encode("utf-8")))
    dpr = 2
    pm = QPixmap(int(size * dpr), int(size * dpr))
    pm.setDevicePixelRatio(dpr)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing, True)
    ren.render(p)
    p.end()
    return pm


def icono(nombre, color, size=20, stroke=1.9):
    """Devuelve un QIcon del icono `nombre` pintado en `color`."""
    return QIcon(pixmap(nombre, color, size, stroke))
