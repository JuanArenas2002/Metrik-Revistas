"""Endpoints Publindex — scraping ETL + consultas."""
import logging
from typing import List, Optional

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

from adapters.inbound.api.schemas import PublindexScrapeRequest
from adapters.outbound.database.postgresql_adapter import PostgreSQLAdapter
from config.db_pool import get_connection, release_connection

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Publindex"])

from adapters.inbound.api.auth_guard import require_permission
_WRITE = [Depends(require_permission("revistas:write"))]

CATEGORIAS_VALIDAS = ["A1", "A2", "B", "C"]


def _tarea_scrape_publindex(categorias: List[str]) -> None:
    # Importación local: carga Selenium solo cuando se usa
    from adapters.outbound.external_sources.publindex_scraper import scrape_publindex

    def guardar(datos: dict) -> None:
        conn = get_connection()
        try:
            adapter = PostgreSQLAdapter(conn)
            adapter.guardar_revista_publindex(datos)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            release_connection(conn)

    try:
        stats = scrape_publindex(categorias, callback_guardar=guardar)
        logger.info(f"ETL Publindex completado: {stats}")
    except Exception as err:
        logger.error(f"ETL Publindex error: {err}")


@router.post("/etl/publindex/scrape", dependencies=_WRITE)
def trigger_scrape_publindex(
    request: PublindexScrapeRequest,
    background_tasks: BackgroundTasks,
):
    """Inicia el scraping de Publindex en segundo plano. Categorías válidas: A1, A2, B, C."""
    invalidas = [c for c in request.categorias if c not in CATEGORIAS_VALIDAS]
    if invalidas:
        raise HTTPException(
            status_code=400,
            detail=f"Categorías inválidas: {invalidas}. Válidas: {CATEGORIAS_VALIDAS}",
        )
    background_tasks.add_task(_tarea_scrape_publindex, request.categorias)
    return {"mensaje": f"Scraping Publindex iniciado para {request.categorias}"}


@router.get("/publindex/revistas")
def listar_revistas_publindex(clasificacion: Optional[str] = None):
    """Lista las revistas Publindex scrapeadas. Filtrar con ?clasificacion=A1|A2|B|C."""
    conn = get_connection()
    try:
        adapter = PostgreSQLAdapter(conn)
        return adapter.obtener_revistas_publindex(clasificacion)
    except Exception as err:
        logger.error(f"Error listando revistas Publindex: {err}")
        raise HTTPException(status_code=500, detail=str(err))
    finally:
        release_connection(conn)


@router.get("/publindex/revistas/{revista_id}/historial")
def historial_revista_publindex(revista_id: int):
    """Historial de clasificación Publindex de una revista."""
    conn = get_connection()
    try:
        adapter = PostgreSQLAdapter(conn)
        return adapter.obtener_historial_revista_publindex(revista_id)
    except Exception as err:
        logger.error(f"Error obteniendo historial Publindex: {err}")
        raise HTTPException(status_code=500, detail=str(err))
    finally:
        release_connection(conn)
