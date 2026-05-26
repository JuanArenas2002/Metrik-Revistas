# Guía de Integración - Microservicio Metrik-Revistas

## 📋 Descripción General

**Metrik-Revistas** es un microservicio especializado en la **extracción, transformación y carga (ETL)** de datos de revistas académicas desde múltiples fuentes externas. Proporciona una API REST basada en **FastAPI** que permite consultar y gestionar información de revistas de diferentes proveedores.

### Funcionalidades Principales

- **Extracción de datos** desde múltiples fuentes:
  - OpenAlex
  - Scopus
  - SCImago
  - Latindex
  - ISSN Portal
  - DOAJ
  
- **Almacenamiento** en base de datos PostgreSQL
- **Procesamiento ETL** automatizado
- **API REST** para consumo desde otros microservicios
- **Ejecución en segundo plano** de tareas de extracción

---

## 🔧 Requisitos Previos

### Dependencias del Sistema

- **Python 3.9+**
- **PostgreSQL 12+**
- **pip** (gestor de paquetes de Python)

### Variables de Entorno Necesarias

El microservicio requiere las siguientes variables de entorno (crear archivo `.env`):

```bash
# Base de datos
DATABASE_URL=postgresql://usuario:contraseña@localhost:5432/metrik_revistas

# OpenAlex (API gratuita, obtén tu email en https://openalex.org/)
OPENALEX_EMAIL=tu_email@example.com

# Scopus (requiere API key)
SCOPUS_API_KEY=tu_api_key_scopus

# SCImago (requiere API key)
SCIMAGO_API_KEY=tu_api_key_scimago

# Identificador ROR de la institución
ROR_ID=ror_id_de_tu_institucion

# Puerto de la API (opcional, por defecto 8000)
PORT=8000
```

---

## 📦 Instalación

### Paso 1: Clonar o Descargar el Repositorio

```bash
cd tu_ruta_proyecto
git clone https://github.com/USB/Metrik-Revistas.git
cd Metrik-Revistas
```

### Paso 2: Crear Entorno Virtual

```bash
# En Windows
python -m venv venv
venv\Scripts\activate

# En macOS/Linux
python3 -m venv venv
source venv/bin/activate
```

### Paso 3: Instalar Dependencias

```bash
pip install -r requirements.txt
```

### Paso 4: Configurar Variables de Entorno

Crear archivo `.env` en la raíz del proyecto:

```bash
cp .env.example .env
# Editar .env y llenar los valores reales
```

### Paso 5: Crear Estructura de Base de Datos

```bash
# Ejecutar script SQL para crear tablas
psql -U usuario -d metrik_revistas -f scripts/crear_tablas.sql
```

---

## 🚀 Puesta en Funcionamiento

### Opción 1: Ejecutar API Server

```bash
# Activar entorno virtual (si no lo está)
venv\Scripts\activate

# Ejecutar servidor FastAPI
uvicorn adapters.inbound.api.fastapi_app:app --host 0.0.0.0 --port 8000 --reload
```

La API estará disponible en: `http://localhost:8000`

**Documentación interactiva (Swagger):** `http://localhost:8000/docs`

### Opción 2: Ejecutar ETL Manual

```bash
python main.py
```

---

## 📡 Endpoints Disponibles

### Health Check

```http
GET /
```

**Respuesta:**
```json
{"mensaje": "Metrik-Revistas API activa"}
```

---

### ETL OpenAlex (Async)

```http
POST /etl/openalex
```

**Descripción:** Inicia extracción de revistas desde OpenAlex en segundo plano

**Respuesta:**
```json
{"mensaje": "ETL de OpenAlex iniciado en segundo plano"}
```

---

### ETL Scopus (Async)

```http
POST /etl/scopus
```

**Descripción:** Extrae revistas de autores USB por AF-ID desde Scopus

**Respuesta:**
```json
{"mensaje": "ETL de Scopus iniciado en segundo plano"}
```

---

### ETL SCImago (Async)

```http
POST /etl/scimago
```

**Descripción:** Extrae datos de revistas desde SCImago

**Respuesta:**
```json
{"mensaje": "ETL de SCImago iniciado en segundo plano"}
```

---

### ETL Latindex

```http
POST /etl/latindex
```

**Descripción:** Extrae datos desde Latindex

**Respuesta:**
```json
{"mensaje": "ETL de Latindex iniciado en segundo plano"}
```

---

### ETL Latindex Excel

```http
POST /etl/latindex-excel
Content-Type: multipart/form-data

file: <archivo_excel>
```

**Descripción:** Carga datos desde archivo Excel de Latindex

---

### ETL ISSN Portal

```http
POST /etl/issn-portal
```

**Descripción:** Extrae datos desde ISSN Portal

**Respuesta:**
```json
{"mensaje": "ETL de ISSN Portal iniciado en segundo plano"}
```

---

### ETL DOAJ

```http
POST /etl/doaj
```

**Descripción:** Extrae datos desde Directory of Open Access Journals

**Respuesta:**
```json
{"mensaje": "ETL de DOAJ iniciado en segundo plano"}
```

---

### Exportar Datos (CSV)

```http
GET /export/csv
```

**Descripción:** Exporta datos de revistas en formato CSV

**Respuesta:** Archivo CSV descargable

---

## 🔗 Integración desde Servicio Principal

### Opción 1: Usando `requests` (Python)

```python
import requests
import json

# URL base del microservicio
METRIK_REVISTAS_URL = "http://localhost:8000"

class MetrikRevistasClient:
    def __init__(self, base_url=METRIK_REVISTAS_URL):
        self.base_url = base_url
    
    def health_check(self):
        """Verifica si el servicio está activo"""
        try:
            response = requests.get(f"{self.base_url}/")
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def trigger_openalex_etl(self):
        """Inicia ETL de OpenAlex"""
        try:
            response = requests.post(f"{self.base_url}/etl/openalex")
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def trigger_scopus_etl(self):
        """Inicia ETL de Scopus"""
        try:
            response = requests.post(f"{self.base_url}/etl/scopus")
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def trigger_scimago_etl(self):
        """Inicia ETL de SCImago"""
        try:
            response = requests.post(f"{self.base_url}/etl/scimago")
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    def export_csv(self):
        """Exporta datos en CSV"""
        try:
            response = requests.get(f"{self.base_url}/export/csv", stream=True)
            return response.content
        except Exception as e:
            return None


# Uso en el servicio principal
if __name__ == "__main__":
    client = MetrikRevistasClient()
    
    # Health check
    print(client.health_check())
    
    # Iniciar ETL
    print(client.trigger_openalex_etl())
    
    # Exportar datos
    csv_data = client.export_csv()
```

---

### Opción 2: Usando `httpx` (Async)

```python
import httpx
import asyncio

class AsyncMetrikRevistasClient:
    def __init__(self, base_url="http://localhost:8000"):
        self.base_url = base_url
        self.client = httpx.AsyncClient()
    
    async def health_check(self):
        """Verifica si el servicio está activo"""
        try:
            response = await self.client.get(f"{self.base_url}/")
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    async def trigger_openalex_etl(self):
        """Inicia ETL de OpenAlex"""
        try:
            response = await self.client.post(f"{self.base_url}/etl/openalex")
            return response.json()
        except Exception as e:
            return {"error": str(e)}
    
    async def close(self):
        """Cierra la conexión del cliente"""
        await self.client.aclose()


# Uso async
async def main():
    client = AsyncMetrikRevistasClient()
    print(await client.health_check())
    print(await client.trigger_openalex_etl())
    await client.close()

# asyncio.run(main())
```

---

### Opción 3: Integración en FastAPI

Si tu servicio principal también usa **FastAPI**, puedes integrarlo así:

```python
from fastapi import FastAPI, BackgroundTasks
import httpx
from contextlib import asynccontextmanager

# Variables globales
METRIK_REVISTAS_URL = "http://localhost:8000"
metrik_client = None

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Inicializar y cerrar recursos"""
    global metrik_client
    metrik_client = httpx.AsyncClient()
    yield
    await metrik_client.aclose()

app = FastAPI(lifespan=lifespan)

@app.post("/revistas/sincronizar")
async def sincronizar_revistas(background_tasks: BackgroundTasks):
    """
    Dispara sincronización de revistas desde el servicio principal
    """
    async def ejecutar_sync():
        try:
            response = await metrik_client.post(
                f"{METRIK_REVISTAS_URL}/etl/openalex",
                timeout=30.0
            )
            print(f"Respuesta Metrik: {response.json()}")
        except Exception as e:
            print(f"Error sincronizando: {e}")
    
    background_tasks.add_task(ejecutar_sync)
    return {"mensaje": "Sincronización iniciada"}

@app.get("/revistas/estado")
async def estado_servicio():
    """
    Verifica el estado del microservicio
    """
    try:
        response = await metrik_client.get(METRIK_REVISTAS_URL)
        return response.json()
    except Exception as e:
        return {"error": f"Servicio no disponible: {e}"}
```

---

### Opción 4: Llamadas vía cURL

```bash
# Health check
curl -X GET http://localhost:8000/

# Iniciar ETL OpenAlex
curl -X POST http://localhost:8000/etl/openalex

# Iniciar ETL Scopus
curl -X POST http://localhost:8000/etl/scopus

# Iniciar ETL SCImago
curl -X POST http://localhost:8000/etl/scimago

# Exportar CSV
curl -X GET http://localhost:8000/export/csv -o revistas.csv
```

---

## 🏗️ Arquitectura

```
Metrik-Revistas/
├── adapters/
│   ├── inbound/
│   │   └── api/
│   │       └── fastapi_app.py          # Endpoints de la API
│   └── outbound/
│       ├── database/
│       │   └── postgresql_adapter.py   # Conexión a BD
│       └── external_sources/
│           ├── openalex_adapter.py
│           ├── scopus_adapter.py
│           ├── scimago_adapter.py
│           └── ...
├── application/
│   └── etl_orchestrator.py             # Orquestador de ETLs
├── domain/
│   ├── entities/                        # Modelos de dominio
│   ├── repositories/                    # Interfaces de repositorios
│   └── use_cases/                       # Casos de uso
├── config/
├── scripts/
│   └── crear_tablas.sql                # Schema de BD
└── main.py                              # Punto de entrada
```

**Patrón de Diseño:** Arquitectura Hexagonal (Ports & Adapters)

---

## 🔐 Seguridad

### Recomendaciones

1. **Nunca commit `.env`** - Usar `.env.example` como template
2. **API Key rotation** - Cambiar keys regularmente en proveedores
3. **CORS** - Configurar CORS solo para orígenes de confianza
4. **Rate limiting** - Implementar limitación de peticiones

### Ejemplo de CORS en FastAPI

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "https://tudominio.com"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

---

## 🐛 Troubleshooting

### Problema: Error de conexión a PostgreSQL

```
Error: could not connect to server: Connection refused
```

**Solución:**
- Verificar que PostgreSQL está ejecutándose
- Verificar `DATABASE_URL` en `.env`
- Verificar permisos de usuario

### Problema: API Keys inválidas

```
Error: Invalid API key for OpenAlex/Scopus/etc
```

**Solución:**
- Verificar que la clave está en `.env`
- Validar formato y permisos de la clave
- Obtener nueva clave del proveedor

### Problema: ETL se queda en segundo plano

**Solución:**
- Revisar logs del servidor: `uvicorn` mostrará errores
- Aumentar timeout si es necesario
- Verificar recursos disponibles (RAM, CPU)

---

## 📝 Logs

Los logs se registran en consola con formato:

```
2026-05-06 15:30:45,123 - Información del evento
```

### Configurar nivel de log

En `fastapi_app.py`:

```python
# DEBUG para máxima verbosidad
# INFO para eventos normales  
# WARNING para advertencias
# ERROR para errores solamente

logging.basicConfig(level=logging.DEBUG)
```

---

## 📊 Monitoreo

### Endpoints recomendados para monitoreo

```bash
# Health check (ejecutar cada 30 segundos)
curl -X GET http://localhost:8000/

# Verificar base de datos
# Conectarse directamente a PostgreSQL y verificar tablas
psql -c "SELECT COUNT(*) FROM openalex_records;"
```

---

## 🚀 Despliegue en Producción

### Con Docker

```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

ENV PYTHONUNBUFFERED=1

CMD ["uvicorn", "adapters.inbound.api.fastapi_app:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Con Docker Compose

```yaml
version: '3.8'

services:
  postgres:
    image: postgres:13
    environment:
      POSTGRES_DB: metrik_revistas
      POSTGRES_PASSWORD: tu_contraseña
    ports:
      - "5432:5432"

  metrik-revistas:
    build: .
    ports:
      - "8000:8000"
    environment:
      DATABASE_URL: postgresql://postgres:tu_contraseña@postgres:5432/metrik_revistas
      OPENALEX_EMAIL: tu_email@example.com
    depends_on:
      - postgres
```

### Ejecutar con Docker Compose

```bash
docker-compose up -d
```

---

## 📞 Contacto y Soporte

Para preguntas o problemas:
- Revisar documentación en README.md
- Consultar logs del servicio
- Crear issue en el repositorio

---

## 📅 Versión

- **Versión Actual:** 1.0.0
- **Última Actualización:** 6 de mayo de 2026
- **Autor:** USB Metrik Team

