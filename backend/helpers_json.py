import json
import os
import shutil
import time
from backend.empresa import Empresa
from helpers.rutas import ruta_dato, ruta_recurso

# Los datos viven en la carpeta del usuario (ver helpers/rutas.py): la carpeta
# del programa no se puede escribir cuando esta instalado en Archivos de programa.
path_json = ruta_dato("empresas.json")



def guardar_json(data):
    # Aseguramos que exista la carpeta destino (p. ej. en una instalación nueva en Windows)
    os.makedirs(os.path.dirname(path_json), exist_ok=True)
    # Se escribe a un temporal y se reemplaza: si la app se corta a mitad de
    # camino, el archivo anterior queda entero.
    temporal = path_json + ".tmp"
    with open(temporal, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)
    os.replace(temporal, path_json)

def leer_json():
    try:
        with open(path_json, "r", encoding="utf-8") as f:
            return json.load(f)
    except FileNotFoundError:
        return {"empresas": []}
    except (OSError, ValueError):
        # Archivo ilegible: se guarda una copia antes de arrancar vacio, porque
        # el proximo guardado lo pisaria y se perderian los datos.
        _respaldar_archivo_danado()
        return {"empresas": []}


def _respaldar_archivo_danado():
    try:
        shutil.copy2(path_json, f"{path_json}.danado-{time.strftime('%Y%m%d-%H%M%S')}")
    except OSError:
        pass
    

def leer_empresa_de_ejemplo():
    """La empresa de ejemplo (acrilicos) que viaja con el instalador."""
    with open(ruta_recurso("config", "ejemplo_acrilicos.json"), "r", encoding="utf-8") as f:
        return json.load(f)


class RepoEmpresa:

    def cargar_empresa(self):
        data = leer_json()
        return [Empresa(e) for e in data.get("empresas", [])]

    def guardar_empresas(self, empresas):
        data = {
            "empresas": [e.to_dict() for e in empresas]
        }
        guardar_json(data)


    # def filtrar_empresa(self, id_empresa):
    #     json_entero = leer_json()
    
    #     empresas = json_entero["empresas"]
    #     for e in empresas:
    #         if e["id"] == id_empresa:
    #             print("Json: empresa sacada de json NOMBRE: ", e["nombre"])
    #             return e

    #         raise Exception("JSON: no se pudo hallar empresa con ese id")
    