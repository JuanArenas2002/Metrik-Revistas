"""
Composition root de la API.
Solo crea la app, registra routers y maneja ciclo de vida (pool de DB).
Toda la logica vive en domain/use_cases/ y se inyecta via dependencies.py.
"""
import asyncio
import logging

from dotenv import load_dotenv

# Cargar .env ANTES de importar routers/auth_guard/config: auth_guard lee
# JWT_SECRET_KEY al importarse, asi que el .env ya debe estar cargado.
load_dotenv()

from fastapi import Depends, FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import HTTPBearer

from adapters.inbound.api import log_stream
from adapters.inbound.api.routers import etl as etl_router
from adapters.inbound.api.routers import metadatos as metadatos_router
from adapters.inbound.api.routers import proyeccion as proyeccion_router
from adapters.inbound.api.routers import publindex as publindex_router
from adapters.inbound.api.routers import revistas as revistas_router
from config.db_pool import close_pool, get_pool

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")
logger = logging.getLogger(__name__)

# Security scheme: solo documenta el Bearer en OpenAPI y habilita el boton
# "Authorize" de Swagger. auto_error=False => NO valida aqui (de eso se encarga
# auth_middleware); unicamente hace que Swagger adjunte el header Authorization.
bearer_scheme = HTTPBearer(auto_error=False)

app = FastAPI(
    title="Metrik-Revistas API",
    description="Módulo de extracción y gestión de revistas - USB",
    version="2.0.0",
    dependencies=[Depends(bearer_scheme)],
)

# Autenticación: valida el JWT emitido por el auth server central (CONVOCATORIA).
# Se registra ANTES de CORS para que CORS quede como middleware más externo
# (las respuestas 401 llevan headers CORS). Toda ruta no exenta exige token.
from adapters.inbound.api.auth_guard import auth_middleware
app.middleware("http")(auth_middleware)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def _startup() -> None:
    loop = asyncio.get_event_loop()
    await loop.run_in_executor(None, get_pool)  # warm-up en hilo para no bloquear event loop
    log_stream.install(loop)
    logger.info("API iniciada")


@app.on_event("shutdown")
def _shutdown() -> None:
    close_pool()
    logger.info("API detenida, pool cerrado")


@app.get("/")
def root():
    return {"mensaje": "Metrik-Revistas API activa"}


app.include_router(revistas_router.router)
app.include_router(metadatos_router.router)
app.include_router(proyeccion_router.router)
app.include_router(etl_router.router)
app.include_router(publindex_router.router)
