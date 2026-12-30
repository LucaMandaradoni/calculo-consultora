"""
`AnioSiguiente`: el año que viene, para trabajarlo sin cerrar el año en curso.

Es una `Empresa` como cualquier otra (todas las pantallas y el Excel la usan sin
saberlo), que sale de cerrar el año sobre una COPIA:

    1. se copia la empresa;
    2. los meses sin dato real se completan con lo proyectado;
    3. se cierra el año de la copia, con el mismo `Empresa.cerrar_anio()`;
    4. se le aplica lo propio del año siguiente (ver `backend/diferencias.py`).

Como usa el cierre de verdad, lo que se agregue al cierre vale tambien aca. La
empresa solo guarda lo propio: al cargar otro mes real del año en curso, el
siguiente se rearma con ese dato, y al cerrar el año pasa a ser el año en curso.
"""

from copy import deepcopy

from backend import diferencias
from backend.categoria import COSTOS, TODAS
from backend.empresa import Empresa
from backend.pasado_y_real import PASADO, REAL
from helpers.calendario import MESES_DEL_ANIO


def completar_con_lo_proyectado(empresa):
    """
    Carga como real lo proyectado en los meses que no tienen dato. Es el mismo
    criterio del «Cierre estimado» del Tablero (con la inflacion real).

    Devuelve {(categoria, referencia del item): {meses estimados}}.
    """
    proyector = empresa.proyector(empresa.escenario_real())
    # Primero se lee todo: completar una venta cambia los costos en %.
    filas = [(cat, item, cat.serie_real(item), cat.proyectar(proyector, item))
             for cat in TODAS for item in cat.items(empresa)]
    estimados = {}
    for cat, item, real, proyectado in filas:
        meses = {m for m in range(MESES_DEL_ANIO) if not real[m] and proyectado[m]}
        estimados[(cat.nombre, item.referencia())] = meses
        if cat is COSTOS and item.costos.carga_pasada.es_porcentual():
            continue        # sale solo del % de las ventas ya completadas
        for mes in meses:
            cat.datos(item).fijar_mes(REAL, mes, proyectado[mes])
    return estimados


class AnioSiguiente(Empresa):

    es_anio_siguiente = True

    def __init__(self, empresa, aplicar_externos=lambda empresa: None):
        """`aplicar_externos(empresa)` le pone el IPC, el dolar, etc. de su año."""
        self._aplicar_externos = aplicar_externos
        copia = Empresa(dict(deepcopy(empresa.to_dict()), anio_siguiente=None))
        self._estimados = completar_con_lo_proyectado(copia)
        copia.cerrar_anio()
        # Otro id: lo que se pida por id tiene que venir aca y no a la empresa.
        copia.id = f"{empresa.id}-{copia.anio_base}"
        aplicar_externos(copia)
        self._base = deepcopy(copia.to_dict())

        super().__init__(diferencias.aplicar(
            self._base, empresa.cambios_del_anio(copia.anio_base)))
        self.empresa = empresa
        # Los escenarios son los mismos para los dos años (ver `snapshot_anual`).
        self.escenarios = empresa.escenarios
        # Lo que se cree aca no puede repetir el id de algo que despues se cree en
        # el año en curso: numera aparte (2027001, 2027002, ...).
        for coleccion in (self.unidades, self.componentes_costo, self.cuentas_contables):
            coleccion.primer_id = self.anio_base * 1000 + 1
        # De nuevo: lo que viene de afuera manda sobre un cambio viejo.
        aplicar_externos(self)
        self.calcular_proyeccion()

    def anotar_cambios(self):
        """Deja en la empresa lo propio de este año, para que se guarde."""
        self.empresa.anio_siguiente = {
            "anio": self.anio_base,
            "cambios": diferencias.calcular(self._base, self.to_dict()),
        }

    # ------------------------- importes del año en curso -------------------------

    def es_estimado(self, categoria, item, mes):
        """True si ese mes del año en curso todavia no tiene dato real."""
        return mes in self._estimados.get((categoria.nombre, item.referencia()), ())

    def cargar_mes_en_curso(self, datos, mes, valor):
        """
        «Datos {año en curso}» se ve en los dos años y es el mismo dato: cargarlo
        aca es cargar el real de la empresa. Borrarlo (0) vuelve a lo estimado.
        """
        categoria, item = next((cat, i) for cat in TODAS for i in cat.items(self)
                               if cat.datos(i) is datos)
        original = next((i for i in categoria.items(self.empresa)
                         if i.referencia() == item.referencia()), None)
        if original is None:        # solo existe en el año siguiente
            datos.fijar_mes(PASADO, mes, valor)
            return
        categoria.datos(original).fijar_mes(REAL, mes, valor)
        self._releer_anio_en_curso()

    def _releer_anio_en_curso(self):
        """
        Vuelve a tomar los importes del año en curso. Van todos y no solo el que se
        cargo: una venta mueve tambien los costos que se estiman como % de ella.
        Se escriben sobre los mismos items, que son los que muestra la tabla.
        """
        self.anotar_cambios()
        nuevo = AnioSiguiente(self.empresa, self._aplicar_externos)
        self._base, self._estimados = nuevo._base, nuevo._estimados
        for categoria in TODAS:
            items = {i.referencia(): i for i in categoria.items(nuevo)}
            for item in categoria.items(self):
                datos, actual = categoria.datos(item), categoria.datos(items[item.referencia()])
                if categoria is COSTOS:
                    datos.carga_pasada.valores = actual.carga_pasada.valores
                else:
                    datos.pasado = actual.pasado
