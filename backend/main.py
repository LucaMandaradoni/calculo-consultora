import os
import json
from backend.empresa import Empresa
from backend.unidadDeNegocio import UnidadDeNegocio

from backend.helpers_json import leer_json, guardar_json, RepoEmpresa
from backend.gestorEmpresa import GestorEmpresas
from backend.rubro import Rubro, ComponenteCosto

def main():

    # prueba1
    # empresa = Empresa("new", [])    
    # print(empresa.encontrarEmpresaPorId(10))


    # prueba2
    # empresa = agregar_empresa("LUKI STRIKE", 0.3, 100000, 500000, 1400)
    # print("Empresa creada:", empresa)
    # unidad = agregar_unidad_negocio(
    #     "MI EMPRESA",
    #     "Nueva Unidad",
    #     [100,200,300,400,500,600,700,800,900,1000,1100,1200]
    # )
    # print("Unidad creada:", unidad)

 
    # prueba3
    # empresa_data = encontrarEmpresaPorId(9)
    # if not empresa_data:
    #     print("Empresa no encontrada")
    #     return
    # unidad = encontrar_unidad_por_id(25)
    # if not unidad:
    #     print("Unidad no encontrada")
    #     return
    # empresa = Empresa(empresa_data)
    # inflacionMesAMes = [0.1] * 12
    # simulacion = 0
    # res = empresa.calcular_inflacion_proyectada(
    #     unidad,
    #     inflacionMesAMes,
    #     simulacion
    # )
    # print(res)


    # prueba4
    # empresas = cargar_empresas()
    # empresa = buscar_empresa(empresas, 22)
    # if not empresa:
    #     print("Empresa no encontrada")
    #     return
    # unidad = buscar_unidad(empresa, 41)
    # if not unidad:
    #     print("Unidad no encontrada")
    #     return
    # print("EMPRESA ", empresa.nombre, "\n UNIDAD ", unidad.nombre, "VENTAS ", unidad.ventasPasadas())
    # inflacion = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8, 0.9, 1.0, 0, 0] 
    # res = empresa.calcular_venta_proyectada_mes_por_mes(
    #     unidad,
    #     inflacion,
    #     37
    # )
    # print(res)


    # prueba5
    # gestor = GestorEmpresas()
    # mi_empresa = gestor.crear_nueva_empresa("Apple", 0.3, 5000)
    # gestor.crear_unidad_para_empresa(mi_empresa.id, "Venta de iPhone", [100]*12)
    # print(mi_empresa)

    hola = 1

    # prueba6
    # gestor = GestorEmpresas()
    # print("hay ", len(gestor.empresas)," cargadas en el json")
    # mi_empresa = gestor.crear_nueva_empresa("Apple", 0.3, 5000)
    # gestor.crear_unidad_para_empresa(mi_empresa.id, "super unidad", [12] * 12)
    # print("hay ", len(gestor.empresas)," cargadas en el json")

    # prueba7
    # gestor = GestorEmpresas()
    # empresa = gestor.buscar_empresa(22) # Buscamos por ID
    # rubro1 = gestor.crear_rubro_para_empresa(empresa.id, "VERDULERIA", 84)
    # rubro2 = gestor.crear_rubro_para_empresa(empresa.id, "CARNICERIA", 16)
    # elem1 = gestor.crear_elemento_para_rubro(rubro1.id, "zanahoria", 12.5, 1, 3)
    # elem2 = gestor.crear_elemento_para_rubro(rubro1.id, "papa", 25, 1, 3)
    # elem3 = gestor.crear_elemento_para_rubro(rubro1.id, "cebolla", 12.5, 1, 3)
    # elem4 = gestor.crear_elemento_para_rubro(rubro1.id, "tomate", 50, 1, 3)
    # gestor.guardar_todo_el_json()

    # prueba8
    # gestor = GestorEmpresas()
    # empresa = gestor.buscar_empresa(22)
    # gastos_sueldos = [1000, 1100, 1200, 1200, 1300, 1500, 1500, 1600, 1700, 1800, 2000, 2200]
    # gastos_alquiler = [500] * 12
    # gestor.crear_cuenta_contable_para_empresa(22, "Sueldos Administrativos", gastos_sueldos)
    # gestor.crear_cuenta_contable_para_empresa(22, "Alquiler Oficina", gastos_alquiler)
    # gestor.guardar_todo_el_json()
    # total_junio = sum(c.gasto_mes(5) for c in empresa.cuentas_contables)
    # print(f"Gasto total real en Junio: {total_junio}")    
    # print(f"GASTO MENSUAL ES: ", empresa.gasto_mensual())

    
    # prueba 9
    # gestor = GestorEmpresas()
    # empresa = gestor.buscar_empresa(22)
    # ventas = [1000, 1100, 1200, 1200, 1300, 1500, 1500, 1600, 1700, 1800, 2000, 2200]
    # costos = [99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99, 99]
    # gestor.crear_unidad_para_empresa(22, "UNIDAD COSTOSA", ventas, costos)
    # gestor.guardar_todo_el_json()



    # prueba 10 : creacion de todas las clases en una empresa

    # repo = RepoEmpresa()
    # gestor = GestorEmpresas(repo)
    # empresa = gestor.crear_nueva_empresa("twitter", 0.91, 10000000)
    # ventas = [1] * 12
    # costos = [2] * 12
    # ventas_reales = [3] * 12
    # gastos = [4] * 12
    # gestor.crear_unidad_para_empresa(empresa.id, "publicidad", ventas, costos, ventas_reales)
    # gestor.crear_cuenta_contable_para_empresa(empresa.id, "sueldo elon", gastos)
    # rubro = gestor.crear_rubro_para_empresa(empresa.id, "servicio internet", 99)
    # gestor.crear_elemento_para_rubro(rubro.id, "WIFI", 95, 1, 3)
    
    

    # repo = RepoEmpresa()
    # gestor = GestorEmpresas(repo)

    # gestor.eliminar_empresa(23) #borro twitter
    # gestor.eliminar_elemento(1, 4)  # borro tomate
    # gestor.eliminar_cuenta_contable(23, 1) #borro sueldos

if __name__ == "__main__":
    main()