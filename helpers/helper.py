# MESES_NOMBRES = [
#     "enero", "febrero", "marzo", "abril", "mayo", "junio",
#     "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
# ]

MESES_NOMBRES = [
    "ene", "feb", "mar", "abr", "may", "jun",
    "jul", "ago", "sep", "oct", "nov", "dic",
]

def normalizar_largo_12(lista):
    if len(lista) < 12:
        lista = lista + [0.0] * (12 - len(lista))
    return lista