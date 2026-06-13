class ComponenteCosto:
    def __init__(self, data):
        self.nombre = data.get("nombre")
        self.incidencia = data.get("incidencia", 0)
        self.precio_enero = data.get("precio_enero", 0)
        self.precio_diciembre = data.get("precio_diciembre", 0)
        self.id = data.get("id")

    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "incidencia": self.incidencia,
            "precio_enero": self.precio_enero,
            "precio_diciembre": self.precio_diciembre
        }


    def calcular_porcentaje_inflacion(self):
        if self.precio_enero == 0:
            return 0
        inflacion = self.precio_diciembre / self.precio_enero * self.incidencia
        return inflacion

    def cambiarse_nombre(self, nuevo):
        self.nombre = nuevo

class Rubro:

    def __init__(self, data):
        self.nombre = data.get("nombre")
        self.incidencia = data.get("incidencia", 0)
        self.id = data.get("id")
        self.elementos = [ComponenteCosto(e) for e in data.get("elementos", [])]



    def to_dict(self):
        return {
            "id": self.id,
            "nombre": self.nombre,
            "incidencia": self.incidencia,
            "elementos": [el.to_dict() for el in self.elementos] # Llama al to_dict del hijo
        }


    
    def agregar_elemento(self, nombre, id, incidencia, precio_enero, precio_diciembre):
        nuevo_elemento = ComponenteCosto({
            "nombre": nombre,
            "id": id,
            "incidencia": incidencia,
            "precio_enero": precio_enero,
            "precio_diciembre": precio_diciembre
        })
        self.elementos.append(nuevo_elemento)
        return nuevo_elemento
    
    def generar_id(self):
        ids = []
        
        
        for elemento in self.elementos:
            ids.append(elemento.id)
        return max(ids) + 1 if ids else 1



    def eliminar_elemento(self, id_elemento):
        self.elementos = [e for e in self.elementos if e.id != id_elemento]

    def renombrar_elemento(self, id_elemento, nuevo_nombre):
        elemento = next((e for e in self.elementos if e.id == id_elemento), None)
        if elemento:
            # elemento.nombre = nuevo_nombre
            elemento.cambiarse_nombre(nuevo_nombre)


    def total_porcentajes_elementos(self):
        suma = 0
        for elemento in self.elementos:
            suma += elemento.calcular_porcentaje_inflacion()
        return suma
    
    def inflacion_del_rubro(self):
        return self.total_porcentajes_elementos() - 100
    
    def aporte_ponderado(self):
        """Contribución de este rubro a la inflación total: incidencia% × inflación_rubro%."""
        if self.incidencia == 0:
            return 0.0
        return self.inflacion_del_rubro() * (self.incidencia / 100)

    def calcular_inflacion(self):
        return self.aporte_ponderado()
    
    def cambiarse_nombre(self, nuevo):
        self.nombre = nuevo

    def cambiarse_incidencia(self, nuevo):
        self.incidencia = nuevo