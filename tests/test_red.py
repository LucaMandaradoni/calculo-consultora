"""La conexión segura no depende de certificados vencidos que guarde Windows."""

import ssl
import unittest
from unittest import mock

import certifi

from helpers import red

#: Autoridad de prueba, vencida el 15/09/2025 (como la copia de «ISRG Root X2»
#: que guardaba Windows y cortaba la conexión con GitHub).
VENCIDO = ssl.PEM_cert_to_DER_cert("""-----BEGIN CERTIFICATE-----
MIIBmTCCAT6gAwIBAgIBBzAKBggqhkjOPQQDAjAjMQ8wDQYDVQQKDAZQcnVlYmEx
EDAOBgNVBAMMB1JhaXogWDEwHhcNMjAwOTA0MDAwMDAwWhcNMjUwOTE1MTYwMDAw
WjAjMQ8wDQYDVQQKDAZQcnVlYmExEDAOBgNVBAMMB1JhaXogWDIwWTATBgcqhkjO
PQIBBggqhkjOPQMBBwNCAARx5Ci5Bnr7ejo3G1SgAVdQeCp905NCAcZ2uPf1UijH
cxx94H4b42s8Y0llr+6g6lgyOJqC+3oXE7s13v73CQi1o2MwYTAPBgNVHRMBAf8E
BTADAQH/MA4GA1UdDwEB/wQEAwICBDAdBgNVHQ4EFgQUwmVHlX6Ix+P1R0+F6ADW
uvHauwcwHwYDVR0jBBgwFoAUZ1dEUoe9QTLj0+7UXms13vljAgkwCgYIKoZIzj0E
AwIDSQAwRgIhAN7SKlcRQGwmPU/+ejW4LgofknEWNAat67qpXjbJRoOMAiEAtKGD
o/giddgnHyEGhbE+GG6xKvh16u4+BsRGv8pcUJU=
-----END CERTIFICATE-----
""")


def _uno_vigente():
    contexto = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    contexto.load_verify_locations(certifi.where())
    return next(c for c in contexto.get_ca_certs(binary_form=True) if red._esta_vigente(c))


class TestConexionSegura(unittest.TestCase):

    def _en_windows(self, raices):
        """El contexto que se arma en un Windows con esas raíces guardadas."""
        self.almacenes = []

        def enumerar(almacen):
            self.almacenes.append(almacen)
            return raices

        with mock.patch.object(red.sys, "platform", "win32"), \
                mock.patch.object(ssl, "enum_certificates", enumerar, create=True):
            return red.contexto_seguro()

    def test_descarta_los_vencidos_y_no_mira_los_intermedios(self):
        vigente = _uno_vigente()
        self.assertFalse(red._esta_vigente(VENCIDO))
        contexto = self._en_windows([(VENCIDO, "x509_asn", True), (vigente, "x509_asn", True)])
        cargados = contexto.get_ca_certs(binary_form=True)
        self.assertNotIn(VENCIDO, cargados)
        self.assertIn(vigente, cargados)
        self.assertEqual(self.almacenes, ["ROOT"])

    def test_sin_raices_en_windows_alcanza_con_las_de_la_app(self):
        contexto = self._en_windows([])
        self.assertGreater(contexto.cert_store_stats()["x509_ca"], 50)

    def test_se_sigue_verificando_el_sitio(self):
        for contexto in (self._en_windows([]), red.contexto_seguro()):
            self.assertEqual(contexto.verify_mode, ssl.CERT_REQUIRED)
            self.assertTrue(contexto.check_hostname)


if __name__ == "__main__":
    unittest.main()
