# Ejemplos Prácticos - Integración Metrik-Revistas

## 📦 Cliente Python Reusable

Crea este archivo en tu servicio principal: `services/metrik_revistas_client.py`

```python
import requests
import httpx
import asyncio
import logging
from typing import Optional, Dict, Any
from urllib.parse import urljoin

logger = logging.getLogger(__name__)


class MetrikRevistasClientSync:
    """
    Cliente síncrono para consumir el microservicio Metrik-Revistas.
    
    Uso:
        client = MetrikRevistasClientSync("http://localhost:8000")
        client.health_check()
        client.trigger_etl_openalex()
    """
    
    def __init__(self, base_url: str = "http://localhost:8000", timeout: int = 10):
        """
        Inicializa el cliente.
        
        Args:
            base_url: URL base del microservicio
            timeout: Timeout en segundos para las peticiones
        """
        self.base_url = base_url
        self.timeout = timeout
        self.session = requests.Session()
    
    def health_check(self) -> Dict[str, Any]:
        """
        Verifica si el servicio Metrik-Revistas está activo.
        
        Returns:
            Dict con status del servicio o error
        """
        try:
            response = self.session.get(
                urljoin(self.base_url, "/"),
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except requests.exceptions.ConnectionError:
            logger.error(f"No se pudo conectar a {self.base_url}")
            return {"error": "Servicio no disponible"}
        except Exception as e:
            logger.error(f"Error en health check: {e}")
            return {"error": str(e)}
    
    def trigger_etl_openalex(self) -> Dict[str, Any]:
        """Inicia ETL de OpenAlex en segundo plano"""
        try:
            response = self.session.post(
                urljoin(self.base_url, "/etl/openalex"),
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error iniciando ETL OpenAlex: {e}")
            return {"error": str(e)}
    
    def trigger_etl_scopus(self) -> Dict[str, Any]:
        """Inicia ETL de Scopus en segundo plano"""
        try:
            response = self.session.post(
                urljoin(self.base_url, "/etl/scopus"),
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error iniciando ETL Scopus: {e}")
            return {"error": str(e)}
    
    def trigger_etl_scimago(self) -> Dict[str, Any]:
        """Inicia ETL de SCImago en segundo plano"""
        try:
            response = self.session.post(
                urljoin(self.base_url, "/etl/scimago"),
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error iniciando ETL SCImago: {e}")
            return {"error": str(e)}
    
    def trigger_etl_latindex(self) -> Dict[str, Any]:
        """Inicia ETL de Latindex en segundo plano"""
        try:
            response = self.session.post(
                urljoin(self.base_url, "/etl/latindex"),
                timeout=self.timeout
            )
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error iniciando ETL Latindex: {e}")
            return {"error": str(e)}
    
    def export_csv(self) -> Optional[bytes]:
        """Exporta datos en formato CSV"""
        try:
            response = self.session.get(
                urljoin(self.base_url, "/export/csv"),
                timeout=self.timeout,
                stream=True
            )
            response.raise_for_status()
            return response.content
        except Exception as e:
            logger.error(f"Error exportando CSV: {e}")
            return None
    
    def close(self):
        """Cierra la sesión"""
        self.session.close()


class MetrikRevistasClientAsync:
    """
    Cliente asíncrono para consumir el microservicio Metrik-Revistas.
    
    Uso:
        async with MetrikRevistasClientAsync("http://localhost:8000") as client:
            await client.health_check()
            await client.trigger_etl_openalex()
    """
    
    def __init__(self, base_url: str = "http://localhost:8000", timeout: int = 10):
        """
        Inicializa el cliente asíncrono.
        
        Args:
            base_url: URL base del microservicio
            timeout: Timeout en segundos para las peticiones
        """
        self.base_url = base_url
        self.timeout = timeout
        self.client = None
    
    async def __aenter__(self):
        self.client = httpx.AsyncClient(timeout=self.timeout)
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.client.aclose()
    
    async def health_check(self) -> Dict[str, Any]:
        """Verifica si el servicio está activo"""
        try:
            response = await self.client.get(urljoin(self.base_url, "/"))
            response.raise_for_status()
            return response.json()
        except httpx.ConnectError:
            logger.error(f"No se pudo conectar a {self.base_url}")
            return {"error": "Servicio no disponible"}
        except Exception as e:
            logger.error(f"Error en health check: {e}")
            return {"error": str(e)}
    
    async def trigger_etl_openalex(self) -> Dict[str, Any]:
        """Inicia ETL de OpenAlex"""
        try:
            response = await self.client.post(urljoin(self.base_url, "/etl/openalex"))
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error iniciando ETL OpenAlex: {e}")
            return {"error": str(e)}
    
    async def trigger_etl_scopus(self) -> Dict[str, Any]:
        """Inicia ETL de Scopus"""
        try:
            response = await self.client.post(urljoin(self.base_url, "/etl/scopus"))
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error iniciando ETL Scopus: {e}")
            return {"error": str(e)}
    
    async def trigger_etl_scimago(self) -> Dict[str, Any]:
        """Inicia ETL de SCImago"""
        try:
            response = await self.client.post(urljoin(self.base_url, "/etl/scimago"))
            response.raise_for_status()
            return response.json()
        except Exception as e:
            logger.error(f"Error iniciando ETL SCImago: {e}")
            return {"error": str(e)}
    
    async def export_csv(self) -> Optional[bytes]:
        """Exporta datos en formato CSV"""
        try:
            response = await self.client.get(urljoin(self.base_url, "/export/csv"))
            response.raise_for_status()
            return response.content
        except Exception as e:
            logger.error(f"Error exportando CSV: {e}")
            return None
```

---

## 🎯 Ejemplos de Uso

### Ejemplo 1: Cliente Síncrono (FastAPI)

En tu servicio principal, crea un endpoint que consumirá Metrik-Revistas:

```python
# main.py de tu servicio principal
from fastapi import FastAPI, BackgroundTasks, HTTPException
from services.metrik_revistas_client import MetrikRevistasClientSync

app = FastAPI()

# Crear cliente reutilizable
METRIK_CLIENT = MetrikRevistasClientSync("http://localhost:8000")

@app.on_event("shutdown")
async def shutdown_event():
    """Cerrar conexiones al apagar"""
    METRIK_CLIENT.close()


@app.get("/health")
def health_check():
    """
    Verifica salud de este servicio y el de Metrik-Revistas
    """
    metrik_status = METRIK_CLIENT.health_check()
    return {
        "servicio_principal": "activo",
        "metrik_revistas": metrik_status
    }


@app.post("/revistas/sincronizar")
async def sincronizar_revistas(etl_type: str = "openalex"):
    """
    Dispara sincronización de revistas desde Metrik-Revistas.
    
    Query params:
        - etl_type: openalex, scopus, scimago, latindex (default: openalex)
    """
    if etl_type == "openalex":
        result = METRIK_CLIENT.trigger_etl_openalex()
    elif etl_type == "scopus":
        result = METRIK_CLIENT.trigger_etl_scopus()
    elif etl_type == "scimago":
        result = METRIK_CLIENT.trigger_etl_scimago()
    elif etl_type == "latindex":
        result = METRIK_CLIENT.trigger_etl_latindex()
    else:
        raise HTTPException(status_code=400, detail="ETL type no válido")
    
    return result


@app.get("/revistas/exportar")
def exportar_revistas():
    """
    Exporta datos de revistas en CSV desde Metrik-Revistas
    """
    csv_data = METRIK_CLIENT.export_csv()
    
    if csv_data is None:
        raise HTTPException(status_code=500, detail="Error al exportar CSV")
    
    return {
        "data": csv_data.decode('utf-8'),
        "formato": "csv"
    }
```

### Uso desde cURL:

```bash
# Health check incluyendo Metrik-Revistas
curl http://localhost:8001/health

# Sincronizar con OpenAlex
curl -X POST http://localhost:8001/revistas/sincronizar?etl_type=openalex

# Sincronizar con Scopus
curl -X POST http://localhost:8001/revistas/sincronizar?etl_type=scopus

# Exportar revistas
curl http://localhost:8001/revistas/exportar > revistas.csv
```

---

### Ejemplo 2: Cliente Asíncrono (Recomendado)

Mejor rendimiento para operaciones concurrentes:

```python
from fastapi import FastAPI, BackgroundTasks
from contextlib import asynccontextmanager
from services.metrik_revistas_client import MetrikRevistasClientAsync
import logging

logger = logging.getLogger(__name__)

# Variables globales
metrik_client = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Gestiona el ciclo de vida de la aplicación"""
    global metrik_client
    
    # Startup
    metrik_client = MetrikRevistasClientAsync("http://localhost:8000")
    await metrik_client.__aenter__()
    
    # Verificar conexión
    status = await metrik_client.health_check()
    logger.info(f"Metrik-Revistas status: {status}")
    
    yield
    
    # Shutdown
    await metrik_client.__aexit__(None, None, None)


app = FastAPI(title="Mi Servicio Principal", lifespan=lifespan)


@app.get("/salud")
async def salud():
    """Verifica salud del servicio y Metrik-Revistas"""
    status = await metrik_client.health_check()
    return {"estado": "ok", "metrik": status}


@app.post("/revistas/sincronizar-async")
async def sincronizar_async(background_tasks: BackgroundTasks, etl: str = "openalex"):
    """
    Sincroniza revistas en background task
    """
    async def ejecutar_etl():
        try:
            if etl == "openalex":
                await metrik_client.trigger_etl_openalex()
            elif etl == "scopus":
                await metrik_client.trigger_etl_scopus()
            elif etl == "scimago":
                await metrik_client.trigger_etl_scimago()
            logger.info(f"ETL {etl} completado")
        except Exception as e:
            logger.error(f"Error en ETL {etl}: {e}")
    
    # Ejecutar en background
    background_tasks.add_task(ejecutar_etl)
    return {"mensaje": f"ETL {etl} iniciado en background"}


@app.get("/revistas/exportar-async")
async def exportar_async():
    """Exporta revistas desde Metrik-Revistas"""
    csv_data = await metrik_client.export_csv()
    
    if not csv_data:
        return {"error": "No se pudo obtener datos"}
    
    return {
        "tamaño_bytes": len(csv_data),
        "lineas_aprox": len(csv_data.split(b"\n"))
    }
```

---

### Ejemplo 3: Integración con Base de Datos Local

Guardar datos de Metrik-Revistas en tu BD:

```python
from fastapi import FastAPI
from sqlalchemy import create_engine, Column, String, Integer, DateTime
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
from services.metrik_revistas_client import MetrikRevistasClientSync
import logging

logger = logging.getLogger(__name__)

# BD local
DATABASE_URL = "sqlite:///./revistas_cache.db"
engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine)
Base = declarative_base()

# Modelo de datos
class RevistaSincronizada(Base):
    __tablename__ = "revistas_sincronizadas"
    
    id = Column(Integer, primary_key=True)
    etl_tipo = Column(String, index=True)  # openalex, scopus, scimago
    fecha_sincronizacion = Column(DateTime, default=datetime.utcnow)
    estado = Column(String)  # success, error
    mensaje = Column(String)

Base.metadata.create_all(engine)

app = FastAPI()
metrik_client = MetrikRevistasClientSync("http://localhost:8000")


@app.post("/revistas/sincronizar-y-guardar")
async def sincronizar_y_guardar(etl_type: str = "openalex"):
    """
    Sincroniza revistas y registra el evento en BD local
    """
    db = SessionLocal()
    
    try:
        # Llamar a Metrik-Revistas
        resultado = None
        if etl_type == "openalex":
            resultado = metrik_client.trigger_etl_openalex()
        elif etl_type == "scopus":
            resultado = metrik_client.trigger_etl_scopus()
        else:
            raise ValueError("ETL type no válido")
        
        # Guardar registro de sincronización
        registro = RevistaSincronizada(
            etl_tipo=etl_type,
            estado="success" if "error" not in resultado else "error",
            mensaje=str(resultado)
        )
        db.add(registro)
        db.commit()
        
        return {
            "etl_type": etl_type,
            "resultado": resultado,
            "guardado": True
        }
    
    except Exception as e:
        # Registrar error
        registro = RevistaSincronizada(
            etl_tipo=etl_type,
            estado="error",
            mensaje=str(e)
        )
        db.add(registro)
        db.commit()
        
        logger.error(f"Error sincronizando: {e}")
        return {"error": str(e)}
    
    finally:
        db.close()


@app.get("/revistas/historial-sincronizaciones")
def obtener_historial():
    """Obtiene historial de sincronizaciones"""
    db = SessionLocal()
    registros = db.query(RevistaSincronizada).all()
    db.close()
    
    return {
        "total": len(registros),
        "registros": [
            {
                "id": r.id,
                "etl_tipo": r.etl_tipo,
                "fecha": r.fecha_sincronizacion,
                "estado": r.estado
            }
            for r in registros
        ]
    }
```

---

### Ejemplo 4: Schedule (Ejecutar periódicamente)

Sincronizar automáticamente cada cierto tiempo:

```python
from fastapi import FastAPI
from apscheduler.schedulers.background import BackgroundScheduler
from services.metrik_revistas_client import MetrikRevistasClientSync
import logging

logger = logging.getLogger(__name__)

app = FastAPI()
metrik_client = MetrikRevistasClientSync("http://localhost:8000")

# Crear scheduler
scheduler = BackgroundScheduler()


def tarea_sincronizacion_diaria():
    """Tarea ejecutada diariamente"""
    logger.info("Iniciando sincronización diaria de revistas")
    resultado = metrik_client.trigger_etl_openalex()
    logger.info(f"Resultado: {resultado}")


def tarea_sincronizacion_scopus():
    """Tarea ejecutada cada 7 días"""
    logger.info("Iniciando sincronización de Scopus")
    resultado = metrik_client.trigger_etl_scopus()
    logger.info(f"Resultado: {resultado}")


@app.on_event("startup")
async def startup_event():
    """Configura y inicia el scheduler al arrancar"""
    
    # Sincronizar OpenAlex todos los días a las 2 AM
    scheduler.add_job(
        tarea_sincronizacion_diaria,
        "cron",
        hour=2,
        minute=0,
        id="sync_openalex_daily"
    )
    
    # Sincronizar Scopus cada lunes a las 3 AM
    scheduler.add_job(
        tarea_sincronizacion_scopus,
        "cron",
        day_of_week=0,
        hour=3,
        minute=0,
        id="sync_scopus_weekly"
    )
    
    scheduler.start()
    logger.info("Scheduler iniciado")


@app.on_event("shutdown")
async def shutdown_event():
    """Detiene el scheduler al apagar"""
    scheduler.shutdown()
    logger.info("Scheduler detenido")


# Instala dependencia: pip install apscheduler
```

---

### Ejemplo 5: Health Check con Reintentos

Implementar reintentos automáticos:

```python
import time
from functools import wraps
import logging

logger = logging.getLogger(__name__)


def reintentos(max_intentos=3, delay=2):
    """
    Decorador para reintentar operaciones que fallan
    
    Args:
        max_intentos: Número máximo de intentos
        delay: Segundos a esperar entre intentos
    """
    def decorator(func):
        @wraps(func)
        def wrapper(*args, **kwargs):
            for intento in range(max_intentos):
                try:
                    return func(*args, **kwargs)
                except Exception as e:
                    if intento == max_intentos - 1:
                        logger.error(f"Falló después de {max_intentos} intentos: {e}")
                        raise
                    logger.warning(f"Intento {intento + 1} falló, reintentando en {delay}s...")
                    time.sleep(delay)
        return wrapper
    return decorator


class MetrikRevistasClientConReintentos:
    def __init__(self, base_url: str = "http://localhost:8000"):
        self.base_url = base_url
        self.session = None
    
    @reintentos(max_intentos=3, delay=2)
    def health_check(self):
        """Health check con reintentos automáticos"""
        import requests
        response = requests.get(f"{self.base_url}/")
        response.raise_for_status()
        return response.json()
    
    @reintentos(max_intentos=3, delay=2)
    def trigger_etl_openalex(self):
        """Trigger ETL con reintentos automáticos"""
        import requests
        response = requests.post(f"{self.base_url}/etl/openalex")
        response.raise_for_status()
        return response.json()


# Uso
if __name__ == "__main__":
    client = MetrikRevistasClientConReintentos()
    try:
        print(client.health_check())
    except Exception as e:
        logger.error(f"No se pudo conectar: {e}")
```

---

## 📋 Checklist de Integración

- [ ] Descargar/clonar Metrik-Revistas
- [ ] Crear `.env` con credenciales
- [ ] Instalar dependencias con `pip install -r requirements.txt`
- [ ] Crear tablas en PostgreSQL
- [ ] Iniciar servidor: `uvicorn adapters.inbound.api.fastapi_app:app --port 8000`
- [ ] Verificar http://localhost:8000/docs (Swagger)
- [ ] Copiar cliente a tu servicio principal
- [ ] Implementar endpoints de integración
- [ ] Probar health check
- [ ] Probar trigger de ETLs
- [ ] Implementar manejo de errores
- [ ] Configurar logs
- [ ] Probar en staging
- [ ] Desplegar en producción

