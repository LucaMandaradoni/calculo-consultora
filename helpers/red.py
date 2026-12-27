"""
Conexión segura (HTTPS) para las consultas de la app.

Python en Windows sólo conoce los certificados raíz que Windows ya tiene
guardados, y Windows baja cada uno recién la primera vez que otro programa lo
necesita. En una PC donde todavía no bajó el de un sitio, la app no puede
conectarse aunque el navegador sí. Por eso se suman los de `certifi` (la lista
de Mozilla), sin quitar los de Windows: ahí están los de antivirus y empresas
que revisan las conexiones.
"""

import ssl

import certifi


def contexto_seguro():
    contexto = ssl.create_default_context()
    contexto.load_verify_locations(cafile=certifi.where())
    return contexto
