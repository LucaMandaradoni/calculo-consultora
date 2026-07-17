import os
import json
from backend.empresa import Empresa
from backend.unidadDeNegocio import UnidadDeNegocio

from backend.helpers_json import leer_json, guardar_json, RepoEmpresa
from backend.gestorEmpresa import GestorEmpresas
from backend.rubro import Rubro, ComponenteCosto

def main():

    repo = RepoEmpresa()
    repo.filtrar_empresa(27)

    

if __name__ == "__main__":
    main()

