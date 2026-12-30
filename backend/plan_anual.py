"""
`PlanAnual`: el año siguiente, armado sin cerrar el año en curso.

Es una `Empresa` como cualquier otra (todas las pantallas y el Excel la usan sin
saber que es un plan), que sale de cerrar el año sobre una COPIA:

    1. se copia la empresa;
    2. los meses sin dato real se completan con lo proyectado;
    3. se cierra el año de la copia, con el mismo `Empresa.cerrar_anio()`;
    4. se le aplican los supuestos propios del plan (ver `backend/supuestos.py`).

Como usa el cierre de verdad, lo que se agregue al cierre vale tambien para el
plan. La empresa solo guarda los supuestos: al cargar otro mes real, el plan se
rearma con ese dato, y al cerrar el año los supuestos pasan a la empresa.
"""

from copy import deepcopy

from backend import supuestos
from backend.categoria import COSTOS, TODAS
from backend.empresa import Empresa
from backend.pasado_y_real import REAL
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
        if not meses:
            continue
        estimados[(cat.nombre, item.referencia())] = meses
        if cat is COSTOS and item.costos.carga_pasada.es_porcentual():
            continue        # sale solo del % de las ventas ya completadas
        for mes in meses:
            cat.datos(item).fijar_mes(REAL, mes, proyectado[mes])
    return estimados


class PlanAnual(Empresa):

    es_plan = True

    def __init__(self, empresa, aplicar_externos=lambda empresa: None):
        """`aplicar_externos(empresa)` le pone el IPC, el dolar, etc. de su año."""
        copia = Empresa(dict(deepcopy(empresa.to_dict()), plan_siguiente=None))
        self.estimados = completar_con_lo_proyectado(copia)
        copia.cerrar_anio()
        # Otro id: lo que se pida por id tiene que ir al plan y no a la empresa.
        copia.id = f"plan-{empresa.id}"
        aplicar_externos(copia)
        self._base = deepcopy(copia.to_dict())

        super().__init__(supuestos.aplicar(
            self._base, empresa.supuestos_del_plan(copia.anio_base)))
        self.empresa = empresa
        # Los escenarios son los mismos para los dos años (ver `snapshot_anual`).
        self.escenarios = empresa.escenarios
        # De nuevo: lo que viene de afuera manda sobre un supuesto viejo.
        aplicar_externos(self)
        self.calcular_proyeccion()

    def anotar_supuestos(self):
        """Deja en la empresa lo que se cambio en el plan, para que se guarde."""
        self.empresa.plan_siguiente = {
            "anio": self.anio_base,
            "supuestos": supuestos.diferencias(self._base, self.to_dict()),
        }

    def es_estimado(self, categoria, item, mes):
        """True si ese mes del año en curso todavia no tiene dato real."""
        return mes in self.estimados.get((categoria.nombre, item.referencia()), ())

    def meses_estimados(self):
        """Meses del año en curso con algun dato estimado."""
        return sorted(set().union(*self.estimados.values()))
