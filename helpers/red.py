"""
Conexión segura (HTTPS) para las consultas de la app.

En Windows, `ssl.create_default_context()` confía en todo lo que Windows tiene
guardado, y eso falla en algunas PC aunque el navegador ande bien:

- Windows conserva copias VENCIDAS de certificados intermedios (almacén «CA»).
  OpenSSL prefiere esa copia a la vigente que manda el sitio y corta con
  «certificate has expired». Pasó con GitHub y «ISRG Root X2» (dic 2026): la app
  no ofrecía las actualizaciones.
- Una raíz que Windows todavía no usó puede no estar guardada.

Por eso acá se usan sólo las raíces vigentes de Windows (ahí están las de los
antivirus y empresas que revisan las conexiones) más las de `certifi`, la lista
de Mozilla que viaja con la app. La verificación sigue siendo completa.
"""

import ssl
import sys
import time

import certifi


def contexto_seguro():
    if sys.platform.startswith("win"):
        contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)      # verifica sitio y nombre
        for certificado in _raices_vigentes_de_windows():
            contexto.load_verify_locations(cadata=certificado)
    else:
        contexto = ssl.create_default_context()
    contexto.load_verify_locations(cafile=certifi.where())
    return contexto


def _raices_vigentes_de_windows():
    try:
        guardados = ssl.enum_certificates("ROOT")
    except OSError:
        return []
    return [certificado for certificado, formato, usos in guardados
            if formato == "x509_asn"
            and (usos is True or ssl.Purpose.SERVER_AUTH.oid in usos)
            and _esta_vigente(certificado)]


def _esta_vigente(certificado):
    try:
        lector = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
        lector.load_verify_locations(cadata=certificado)
        return ssl.cert_time_to_seconds(lector.get_ca_certs()[0]["notAfter"]) > time.time()
    except (ssl.SSLError, ValueError, IndexError):
        return False            # ilegible, o no es de una autoridad
