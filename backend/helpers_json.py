import json
import os
import sys
from backend.empresa import Empresa

# Path absoluto basado en la ubicación de este script

# SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
# path_json = os.path.join(SCRIPT_DIR, "..", "config", "empresas.json")


if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(
        os.path.dirname(os.path.abspath(__file__))
    )

path_json = os.path.join(BASE_DIR, "config", "empresas.json")


# print("Path absoluto:", os.path.abspath(path_json))


def guardar_json(data):
    # Aseguramos que exista la carpeta destino (p. ej. en una instalación nueva en Windows)
    os.makedirs(os.path.dirname(path_json), exist_ok=True)
    # encoding explícito: el default de Windows puede no ser UTF-8
    with open(path_json, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=4)

def leer_json():
    try:
        with open(path_json, "r", encoding="utf-8") as f:
            return json.load(f)
    except:
        return {"empresas": []}
    

class RepoEmpresa:

    def cargar_empresa(self):
        data = leer_json()
        return [Empresa(e) for e in data.get("empresas", [])]

    def guardar_empresas(self, empresas):
        data = {
            "empresas": [e.to_dict() for e in empresas]
        }
        guardar_json(data)





