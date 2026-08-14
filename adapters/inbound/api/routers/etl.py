"""Endpoints de ETL: cada uno dispara un use case en background."""
import asyncio
import logging
import re

from fastapi import APIRouter, BackgroundTasks, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from adapters.inbound.api import log_stream
from config.db_pool import get_connection, release_connection

from adapters.inbound.api.dependencies import (
    get_etl_doaj_uc,
    get_etl_issn_portal_actualizar_uc,
    get_etl_issn_portal_uc,
    get_etl_latindex_excel_uc,
    get_etl_latindex_uc,
    get_etl_openalex_actualizar_uc,
    get_etl_openalex_uc,
    get_etl_scimago_scraper_uc,
    get_etl_scimago_uc,
    get_etl_scopus_excel_uc,
    get_etl_scopus_uc,
)
from adapters.inbound.api.schemas import LatindexCatalogoRequest, ScimagoScraperRequest
from adapters.outbound.database.postgresql_adapter import PostgreSQLAdapter
from domain.use_cases import (
    EtlDoajUseCase,
    EtlIssnPortalActualizarUseCase,
    EtlIssnPortalUseCase,
    EtlLatindexExcelUseCase,
    EtlLatindexUseCase,
    EtlOpenAlexActualizarUseCase,
    EtlOpenAlexUseCase,
    EtlScimagoScraperUseCase,
    EtlScimagoUseCase,
    EtlScopusExcelUseCase,
    EtlScopusUseCase,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/etl", tags=["ETL"])

from adapters.inbound.api.auth_guard import require_permission
_WRITE = [Depends(require_permission("revistas:write"))]


@router.get("/logs")
async def stream_etl_logs():
    """SSE — transmite en tiempo real los logs del servidor al frontend."""
    q = await log_stream.subscribe()

    async def generator():
        try:
            while True:
                try:
                    msg = await asyncio.wait_for(q.get(), timeout=20)
                    yield f"data: {msg}\n\n"
                except asyncio.TimeoutError:
                    yield "data: __ping__\n\n"
        except asyncio.CancelledError:
            pass
        finally:
            log_stream.unsubscribe(q)

    return StreamingResponse(
        generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.get("/historial")
def historial_etl():
    """Última ejecución registrada en log_extraccion por fuente ETL."""
    conn = get_connection()
    try:
        with conn.cursor() as cur:
            cur.execute("""
                SELECT DISTINCT ON (fuente)
                    fuente, estado, registros, mensaje, ejecutado_en
                FROM log_extraccion
                ORDER BY fuente, ejecutado_en DESC
            """)
            cols = ["fuente", "estado", "registros", "mensaje", "ejecutado_en"]
            rows = [dict(zip(cols, row)) for row in cur.fetchall()]
        return {
            row["fuente"]: {
                "estado": row["estado"],
                "registros": row["registros"],
                "mensaje": row["mensaje"],
                "ejecutado_en": row["ejecutado_en"].isoformat() if row["ejecutado_en"] else None,
            }
            for row in rows
        }
    except Exception as err:
        logger.error(f"Error obteniendo historial ETL: {err}")
        raise HTTPException(status_code=500, detail="Error obteniendo historial ETL")
    finally:
        release_connection(conn)


def _run_uc(uc, *args):
    try:
        resultado = uc.execute(*args)
        g = getattr(resultado, 'guardadas', None)
        e = getattr(resultado, 'errores', None)
        if g is not None:
            logger.info(f"ETL_DONE guardadas={g} errores={e or 0}")
        else:
            logger.info("ETL_DONE")
    except Exception as err:
        logger.error(f"ETL_ERROR: {err}")


def _run_uc_scimago_year(uc, anio: int):
    try:
        resultado = uc.execute_single_year(anio)
        g = getattr(resultado, 'guardadas', None)
        e = getattr(resultado, 'errores', None)
        if g is not None:
            logger.info(f"ETL_DONE guardadas={g} errores={e or 0}")
        else:
            logger.info("ETL_DONE")
    except Exception as err:
        logger.error(f"ETL_ERROR: ETL SCImago {anio}: {err}")


@router.post("/openalex", dependencies=_WRITE)
def trigger_etl_openalex(
    background_tasks: BackgroundTasks,
    uc: EtlOpenAlexUseCase = Depends(get_etl_openalex_uc),
):
    """Dispara el ETL de OpenAlex en segundo plano."""
    background_tasks.add_task(_run_uc, uc)
    return {"mensaje": "ETL de OpenAlex iniciado en segundo plano"}


@router.patch("/openalex/actualizar", dependencies=_WRITE)
def actualizar_openalex(uc: EtlOpenAlexActualizarUseCase = Depends(get_etl_openalex_actualizar_uc)):
    """Actualiza revistas existentes en OpenAlex y busca nuevas."""
    try:
        resultado = uc.execute()
        return {"status": "ok", **resultado.as_dict()}
    except Exception as err:
        logger.error(f"Error actualizando OpenAlex: {err}")
        raise HTTPException(status_code=500, detail="Error en actualización OpenAlex")


@router.post("/scopus", dependencies=_WRITE)
def trigger_etl_scopus(
    background_tasks: BackgroundTasks,
    uc: EtlScopusUseCase = Depends(get_etl_scopus_uc),
):
    """Dispara el ETL de Scopus en segundo plano."""
    background_tasks.add_task(_run_uc, uc)
    return {"mensaje": "ETL de Scopus iniciado en segundo plano"}


@router.post("/scimago-excel", dependencies=_WRITE)
async def trigger_etl_scimago(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    uc: EtlScimagoUseCase = Depends(get_etl_scimago_uc),
):
    """ETL SCImago — recibe un CSV de un año y lo procesa en segundo plano."""
    match = re.search(r'(\d{4})', file.filename or '')
    if not match:
        raise HTTPException(
            status_code=400,
            detail="No se pudo determinar el año. El archivo debe llamarse scimagojr_XXXX.csv",
        )
    anio = int(match.group(1))
    uc._source._content = await file.read()
    background_tasks.add_task(_run_uc_scimago_year, uc, anio)
    return {"mensaje": f"ETL de SCImago {anio} iniciado en segundo plano"}


@router.post("/scimago-scraper", dependencies=_WRITE)
def trigger_scimago_scraper(
    request: ScimagoScraperRequest,
    uc: EtlScimagoScraperUseCase = Depends(get_etl_scimago_scraper_uc),
):
    """
    Scraping directo de scimagojr.com por ISSN(s). Síncrono — devuelve el resultado al terminar.
    Body JSON: {"issns": ["1234-5678", "2345-6789"]}
    """
    if not request.issns:
        raise HTTPException(status_code=400, detail="Debe proporcionar al menos un ISSN")
    try:
        resultado = uc.execute(request.issns)
        logger.info("ETL_DONE")
        return {"status": "ok", **resultado}
    except Exception as err:
        logger.error(f"ETL_ERROR: {err}")
        raise HTTPException(status_code=500, detail=str(err))


@router.post("/scopus-excel", dependencies=_WRITE)
async def trigger_etl_scopus_excel(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    uc: EtlScopusExcelUseCase = Depends(get_etl_scopus_excel_uc),
):
    """ETL Scopus — recibe el Excel y lo procesa en segundo plano."""
    uc._source._content = await file.read()
    uc._source._filename = file.filename
    background_tasks.add_task(_run_uc, uc)
    return {"mensaje": "ETL de Scopus Excel iniciado en segundo plano"}



def _tarea_latindex_catalogo(pais_ids: list) -> None:
    from adapters.outbound.external_sources.latindex_catalogo_scraper import (
        PAISES,
        scrape_latindex_catalogo,
    )

    def guardar(datos: dict) -> None:
        conn = get_connection()
        try:
            adapter = PostgreSQLAdapter(conn)
            adapter.save_latindex_catalogo(datos)
            conn.commit()
        except Exception:
            conn.rollback()
            raise
        finally:
            release_connection(conn)

    try:
        ids = pais_ids or None
        stats = scrape_latindex_catalogo(ids, callback_guardar=guardar)
        g = stats.get("guardadas", 0)
        e = stats.get("errores", 0)
        p = stats.get("paises_procesados", 0)
        logger.info(f"ETL_DONE guardadas={g} errores={e}")
        conn = get_connection()
        try:
            adapter = PostgreSQLAdapter(conn)
            adapter.registrar_log(
                fuente="LATINDEX_CATALOGO",
                query=f"paises={p}",
                estado="exitoso" if e == 0 else "parcial",
                registros=g,
                mensaje=f"guardadas: {g}, errores: {e}, países: {p}",
            )
            conn.commit()
        except Exception as log_err:
            logger.warning(f"No se pudo registrar log Latindex catálogo: {log_err}")
            try:
                conn.rollback()
            except Exception:
                pass
        finally:
            release_connection(conn)
    except Exception as err:
        logger.error(f"ETL_ERROR: ETL Latindex catálogo: {err}")


@router.post("/latindex-catalogo", dependencies=_WRITE)
def trigger_etl_latindex_catalogo(
    request: LatindexCatalogoRequest,
    background_tasks: BackgroundTasks,
):
    """Inicia el scraping del catálogo completo de Latindex en segundo plano."""
    background_tasks.add_task(_tarea_latindex_catalogo, request.paises or [])
    n = len(request.paises) if request.paises else "todos los"
    return {"mensaje": f"Scraping catálogo Latindex iniciado para {n} país/es"}


@router.post("/latindex", dependencies=_WRITE)
def trigger_etl_latindex(
    background_tasks: BackgroundTasks,
    uc: EtlLatindexUseCase = Depends(get_etl_latindex_uc),
):
    """Dispara el ETL de Latindex en segundo plano (scraping por ISSN)."""
    background_tasks.add_task(_run_uc, uc)
    return {"mensaje": "ETL de Latindex iniciado en segundo plano"}


@router.post("/latindex-excel", dependencies=_WRITE)
async def trigger_etl_latindex_excel(
    background_tasks: BackgroundTasks,
    file: UploadFile = File(...),
    uc: EtlLatindexExcelUseCase = Depends(get_etl_latindex_excel_uc),
):
    """ETL Latindex — recibe el Excel y lo procesa en segundo plano."""
    uc._source._content = await file.read()
    background_tasks.add_task(_run_uc, uc)
    return {"mensaje": "ETL de Latindex Excel iniciado en segundo plano"}


@router.post("/issn-portal", dependencies=_WRITE)
def trigger_etl_issn_portal(
    background_tasks: BackgroundTasks,
    uc: EtlIssnPortalUseCase = Depends(get_etl_issn_portal_uc),
):
    """Dispara el ETL del portal ISSN en segundo plano."""
    background_tasks.add_task(_run_uc, uc)
    return {"mensaje": "ETL de portal ISSN iniciado en segundo plano"}


@router.patch("/issn-portal/actualizar", dependencies=_WRITE)
def actualizar_issn_portal(
    uc: EtlIssnPortalActualizarUseCase = Depends(get_etl_issn_portal_actualizar_uc),
):
    """Actualiza registros existentes en portal ISSN y busca nuevos."""
    try:
        resultado = uc.execute()
        return {"status": "ok", **resultado.as_dict()}
    except Exception as err:
        logger.error(f"Error actualizando portal ISSN: {err}")
        raise HTTPException(status_code=500, detail="Error en actualización portal ISSN")


@router.post("/doaj-excel", dependencies=_WRITE)
async def etl_doaj(
    file: UploadFile = File(...),
    uc: EtlDoajUseCase = Depends(get_etl_doaj_uc),
):
    """ETL DOAJ — recibe el CSV y lo procesa de forma síncrona."""
    uc._source._content = await file.read()
    try:
        resultado = uc.execute()
        return {"status": "ok", **resultado.as_dict()}
    except Exception as err:
        logger.error(f"Error ETL DOAJ: {err}")
        raise HTTPException(status_code=500, detail="Error en ETL DOAJ")
