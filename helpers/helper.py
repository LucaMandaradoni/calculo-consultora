def normalizar_largo_12(lista):
    if len(lista) < 12:
        lista = lista + [0.0] * (12 - len(lista))
    return lista