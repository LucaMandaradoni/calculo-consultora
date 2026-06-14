# 📊 Cálculo Consultoría - Sistema de Cálculos Empresariales

> Una aplicación moderna para automatizar y simplificar cálculos de consultoría empresarial, reemplazando procesos manuales en hojas de cálculo.

![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Status](https://img.shields.io/badge/status-Active-brightgreen.svg)

---

## 🎯 Descripción

**Cálculo Consultoría** es una solución integral diseñada para profesionales y empresas que necesitan automatizar cálculos complejos de consultoría. Este sistema reemplaza las tradicionales y propensas a errores hojas de cálculo de Excel con una aplicación robusta, intuitiva y escalable.

### ✨ Características Principales

- **Cálculos Automatizados**: Realiza operaciones complejas de forma rápida y confiable
- **Interfaz Intuitiva**: Diseño moderno y fácil de usar para todos los niveles técnicos
- **Gestión de Datos**: Almacenamiento eficiente y recuperación de información
- **Validación Integrada**: Verifica la integridad de datos en tiempo real
- **Reportes Profesionales**: Genera documentos listos para presentar a clientes
- **API Backend**: Arquitectura escalable para futuras integraciones

---

## 📋 Requisitos

### Requisitos del Sistema
- **Python**: 3.8 o superior
- **SO**: Windows, macOS o Linux
- **RAM**: Mínimo 2GB (recomendado 4GB+)
- **Almacenamiento**: 500MB libres

### Dependencias

Todas las dependencias están listadas en `requirements.txt`. Revisa el archivo para ver versiones específicas.

---

## 🚀 Instalación

### 1. Clonar el Repositorio

```bash
git clone https://github.com/LucaMandaradoni/calculo-consultora.git
cd calculo-consultora
```

### 2. Crear un Entorno Virtual (Recomendado)

```bash
# En Windows
python -m venv venv
venv\Scripts\activate

# En macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### 3. Instalar Dependencias

```bash
pip install -r requirements.txt
```

### 4. Ejecutar la Aplicación

```bash
# Opción 1: Usar make (si tienes make instalado)
make run

# Opción 2: Ejecutar directamente
python main.py
```

---

## 📁 Estructura del Proyecto

```
calculo-consultora/
├── main.py                 # Punto de entrada de la aplicación
├── requirements.txt        # Dependencias del proyecto
├── Makefile               # Automatización de comandos
├── .gitignore             # Configuración de Git
│
├── backend/               # Lógica backend y API
│   ├── __init__.py
│   ├── app.py            # Configuración principal
│   ├── routes.py         # Rutas de la API
│   └── ...
│
├── controladores/        # Controladores de negocio
│   ├── __init__.py
│   ├── consultor.py      # Lógica de consultoría
│   ├── calculador.py     # Motores de cálculo
│   └── ...
│
├── helpers/              # Funciones auxiliares
│   ├── __init__.py
│   ├── validadores.py    # Validación de datos
│   ├── formatos.py       # Formateo de salida
│   └── ...
│
├── ui/                   # Interfaz de usuario
│   ├── __init__.py
│   ├── pantallas.py      # Vistas principales
│   ├── widgets.py        # Componentes UI
│   └── ...
│
└── config/               # Configuración
    ├── __init__.py
    ├── settings.py       # Parámetros globales
    └── database.py       # Configuración DB
```

---

## 💻 Uso

### Inicio Rápido

```python
from controladores.calculador import Calculador

# Crear instancia del calculador
calc = Calculador()

# Realizar un cálculo
resultado = calc.calcular_consultoria(
    horas=40,
    tarifa_hora=150,
    impuestos=0.21
)

print(f"Total: ${resultado['total']}")
```

### Ejemplos de Uso

#### Ejemplo 1: Cálculo Simple
```python
from controladores.consultor import ConsultorEmpresarial

consultor = ConsultorEmpresarial()
resultado = consultor.calcular_propuesta(
    servicios=["asesoramiento", "implementación"],
    duracion_meses=3,
    equipo_size=2
)
```

#### Ejemplo 2: Generar Reporte
```python
from controladores.calculador import ReporteGenerator

generador = ReporteGenerator()
reporte = generador.generar_propuesta_cliente(
    cliente_id="CLI001",
    fecha_inicio="2024-01-15"
)
```

---

## 🛠️ Comandos Disponibles

Si tienes `make` instalado, puedes usar estos comandos:

```bash
make run          # Inicia la aplicación
make test         # Ejecuta las pruebas
make install      # Instala dependencias
make clean        # Limpia archivos temporales
make dev          # Ejecuta en modo desarrollo
```

O ejecuta directamente:

```bash
python main.py
```

---

## 🔧 Configuración

### Archivo de Configuración

Edita `config/settings.py` para personalizar:

```python
# Tasas y parámetros
TARIFA_BASE_HORA = 150
IMPUESTO_DEFECTO = 0.21
MARGEN_GANANCIA = 0.30

# Base de datos
DB_PATH = "./data/database.db"

# UI
TEMA_OSCURO = False
IDIOMA = "es"
```

---

## 📊 Características Detalladas

### Backend
- Cálculos precisos con validación de datos
- API RESTful para integraciones
- Gestión de bases de datos
- Logging completo de operaciones

### Controladores
- **Consultor**: Gestiona la lógica de negocios de consultoría
- **Calculador**: Motor de cálculos especializados
- **Reportes**: Generación de documentos profesionales

### Interfaz de Usuario
- Formularios intuitivos
- Validación en tiempo real
- Visualización de resultados clara
- Exportación de datos

---

## 🧪 Testing

Para ejecutar las pruebas unitarias:

```bash
# Ejecutar todas las pruebas
python -m pytest

# Ejecutar pruebas específicas
python -m pytest tests/test_calculador.py -v

# Con cobertura
python -m pytest --cov=./
```

---

## 📈 Casos de Uso

### 1. Propuestas de Consultoría
Calcula automáticamente el costo de propuestas basado en:
- Horas estimadas de trabajo
- Tarifa horaria
- Complejidad del proyecto
- Margen de ganancia

### 2. Análisis de Rentabilidad
Determina la viabilidad financiera de proyectos considerando:
- Costos operacionales
- Ingresos proyectados
- Retorno de inversión (ROI)

### 3. Gestión de Equipos
Calcula:
- Costo por miembro del equipo
- Asignación de recursos
- Presupuesto total del proyecto

### 4. Reportes para Clientes
Genera documentos profesionales con:
- Desglose de costos
- Cronograma de trabajos
- Términos y condiciones

---

## 🐛 Problemas Conocidos y FAQ

### P: La aplicación es lenta
**R**: Asegúrate de tener suficiente RAM disponible. Para proyectos grandes, considera usar la versión de servidor.

### P: Errores de importación
**R**: Verifica que has activado el entorno virtual y instalado `requirements.txt`.

### P: Los cálculos no coinciden con Excel
**R**: Revisa las configuraciones en `config/settings.py`. Algunos parámetros pueden diferir del archivo original.

---

## 🤝 Contribuir

Las contribuciones son bienvenidas. Por favor:

1. Fork el repositorio
2. Crea una rama para tu feature (`git checkout -b feature/AmazingFeature`)
3. Commit tus cambios (`git commit -m 'Add some AmazingFeature'`)
4. Push a la rama (`git push origin feature/AmazingFeature`)
5. Abre un Pull Request

### Guías de Contribución
- Sigue PEP 8 para código Python
- Incluye docstrings en todas las funciones
- Añade tests para nuevas características
- Actualiza la documentación según sea necesario

---

## 📝 Licencia

Este proyecto está bajo la licencia **MIT**. Ver el archivo `LICENSE` para más detalles.

---

## 👨‍💻 Autor

**Luca Mandaradoni**
- GitHub: [@LucaMandaradoni](https://github.com/LucaMandaradoni)
- Email: [tu-email@ejemplo.com]

---

## 🔗 Enlaces Útiles

- [Documentación Completa](./docs/README.md) *(si existe)*
- [Issues](https://github.com/LucaMandaradoni/calculo-consultora/issues)
- [Discussions](https://github.com/LucaMandaradoni/calculo-consultora/discussions)

---

## ✅ Checklist de Implementación

- [x] Calculadora de tarifas
- [x] Generador de reportes
- [x] Interfaz de usuario básica
- [ ] Integración con APIs externas
- [ ] Móvil app (en desarrollo)
- [ ] Sistema de autenticación

---

## 📞 Soporte

Si encuentras problemas:

1. Revisa los [Issues existentes](https://github.com/LucaMandaradoni/calculo-consultora/issues)
2. Crea un nuevo Issue con descripción detallada
3. Incluye versión de Python y SO
4. Adjunta logs si es posible

---

## 🙏 Agradecimientos

- A todos los que han contribuido al proyecto
- A la comunidad Python por las excelentes librerías
- A quienes reportan bugs y sugieren mejoras

---

**Última actualización**: Junio 2024  
**Versión**: 1.0.0
