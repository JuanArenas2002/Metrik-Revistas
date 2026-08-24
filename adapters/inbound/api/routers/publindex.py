"""Endpoints Publindex — scraping ETL + consultas."""
import dataclasses
import io
import hashlib
import json
import logging
import time
from typing import List, Optional


from fastapi import APIRouter, BackgroundTasks, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, StreamingResponse


from adapters.inbound.api.schemas import PublindexHomologadasRequest, PublindexScrapeRequest
from adapters.outbound.database.postgresql_adapter import PostgreSQLAdapter
from config.db_pool import get_connection, release_connection
import pandas as pd

from domain.value_objects import FiltrosRevista

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Publindex"])

CATEGORIAS_VALIDAS = ["A1", "A2", "B", "C"]

_MAPA_CACHE: dict = {}
_MAPA_CACHE_TTL = 3600  # 1 hora

_CONTEOS_CACHE: dict = {}
_CONTEOS_TTL = 60  # 1 minuto


def _invalidar_caches_publindex() -> None:
    """Limpia las caches en memoria tras un ETL que cambia clasificaciones.

    Sin esto, /publindex/mapa sigue sirviendo el mapa viejo hasta 1 hora despues
    de una nueva convocatoria y parece que el ETL no hizo nada.
    """
    _MAPA_CACHE.clear()
    _CONTEOS_CACHE.clear()
    logger.info("[PUBLINDEX] caches de mapa y conteos invalidadas")


def _conteos_cache_key(filtros) -> str:
    raw = json.dumps(dataclasses.asdict(filtros), sort_keys=True, default=str)
    return hashlib.md5(raw.encode()).hexdigest()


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
        guardadas = stats.get("guardadas", 0) if isinstance(stats, dict) else 0
        errores = stats.get("errores", 0) if isinstance(stats, dict) else 0
        _invalidar_caches_publindex()
        logger.info(f"ETL_DONE guardadas={guardadas} errores={errores}")
        conn = get_connection()
        try:
            adapter = PostgreSQLAdapter(conn)
            adapter.registrar_log(
                fuente="PUBLINDEX",
                query=f"categorias={','.join(categorias)}",
                estado="exitoso" if errores == 0 else "parcial",
                registros=guardadas,
                mensaje=f"guardadas: {guardadas}, errores: {errores}",
            )
            conn.commit()
        except Exception as log_err:
            logger.warning(f"No se pudo registrar log Publindex: {log_err}")
            try:
                conn.rollback()
            except Exception:
                pass
        finally:
            release_connection(conn)
    except Exception as err:
        logger.error(f"ETL_ERROR: ETL Publindex: {err}")


@router.post("/etl/publindex/scrape")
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
        return JSONResponse(content=jsonable_encoder(adapter.obtener_revistas_publindex(clasificacion)))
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
        return JSONResponse(content=jsonable_encoder(adapter.obtener_historial_revista_publindex(revista_id)))
    except Exception as err:
        logger.error(f"Error obteniendo historial Publindex: {err}")
        raise HTTPException(status_code=500, detail=str(err))
    finally:
        release_connection(conn)


@router.get("/publindex/mapa")
def mapa_issn_clasificacion():
    """Devuelve {issn_sin_guion: clasificacion} para lookup rápido en el cliente."""
    now = time.monotonic()
    if _MAPA_CACHE.get("data") and now - _MAPA_CACHE.get("ts", 0) < _MAPA_CACHE_TTL:
        return _MAPA_CACHE["data"]

    conn = get_connection()
    try:
        adapter = PostgreSQLAdapter(conn)
        data = adapter.obtener_mapa_issn_clasificacion()
        _MAPA_CACHE["data"] = data
        _MAPA_CACHE["ts"] = now
        return data
    except Exception as err:
        logger.error(f"Error obteniendo mapa ISSN-clasificacion: {err}")
        raise HTTPException(status_code=500, detail=str(err))
    finally:
        release_connection(conn)


@router.get("/publindex/conteos-por-clasificacion")
def conteos_por_clasificacion_publindex(
    qs_broad: Optional[str] = Query(None),
    qs_subject: Optional[str] = Query(None),
    asjc_code: Optional[str] = Query(None),
    open_access: Optional[bool] = Query(None),
    tipo: Optional[str] = Query(None),
    frecuencia: Optional[str] = Query(None),
    cobertura_desde: Optional[int] = Query(None),
    cobertura_hasta: Optional[int] = Query(None),
    apc_min: Optional[int] = Query(None),
    apc_max: Optional[int] = Query(None),
    pais: Optional[str] = Query(None),
    cuartil: Optional[str] = Query(None),
    editorial: Optional[str] = Query(None),
):
    """Cuenta revistas en Publindex por clasificación actual aplicando los mismos filtros
    que /revistas/filtrar (excepto publindex_clasificacion). Útil para conteos reactivos."""
    qs_broad_lista = None
    if qs_broad:
        try:
            qs_broad_lista = [int(a.strip()) for a in qs_broad.split(";") if a.strip()]
        except ValueError:
            raise HTTPException(status_code=400, detail="Parametro 'qs_broad' invalido")

    qs_subject_lista = None
    if qs_subject:
        try:
            qs_subject_lista = [int(a.strip()) for a in qs_subject.split(";") if a.strip()]
        except ValueError:
            raise HTTPException(status_code=400, detail="Parametro 'qs_subject' invalido")

    asjc_codes_lista = None
    if asjc_code:
        asjc_codes_lista = [c.strip().zfill(4) for c in asjc_code.split(";") if c.strip()]

    cuartiles_lista = None
    if cuartil:
        cuartiles_lista = [c.strip().upper() for c in cuartil.split(";") if c.strip()]

    filtros = FiltrosRevista(
        qs_broad_ids=qs_broad_lista,
        qs_subject_ids=qs_subject_lista,
        asjc_codes=asjc_codes_lista,
        open_access=open_access,
        tipo=tipo,
        frecuencia=frecuencia,
        cobertura_desde=cobertura_desde,
        cobertura_hasta=cobertura_hasta,
        apc_min=apc_min,
        apc_max=apc_max,
        pais=pais,
        cuartiles=cuartiles_lista,
        editorial=editorial,
    )

    now = time.monotonic()
    key = _conteos_cache_key(filtros)
    cached = _CONTEOS_CACHE.get(key)
    if cached and now - cached["ts"] < _CONTEOS_TTL:
        return cached["data"]

    conn = get_connection()
    try:
        adapter = PostgreSQLAdapter(conn)
        rows = adapter.contar_por_clasificacion_publindex(filtros)
        result = {"conteos": rows}
        _CONTEOS_CACHE[key] = {"data": result, "ts": now}
        if len(_CONTEOS_CACHE) > 500:
            oldest = sorted(_CONTEOS_CACHE.items(), key=lambda x: x[1]["ts"])
            for k, _ in oldest[:100]:
                del _CONTEOS_CACHE[k]
        return result
    except Exception as err:
        logger.error(f"Error calculando conteos Publindex por clasificación: {err}")
        raise HTTPException(status_code=500, detail=str(err))
    finally:
        release_connection(conn)


def _tarea_publindex_homologadas(id_desde: int, id_hasta: int, num_workers: int = 20) -> None:
    import threading
    from adapters.outbound.external_sources.publindex_homologadas_api_scraper import (
        scrape_publindex_homologadas_api,
    )

    # Limitar escrituras simultáneas a 8 para no agotar el pool (max 10 por defecto)
    _db_sem = threading.Semaphore(8)

    def guardar(datos: dict) -> None:
        with _db_sem:
            conn = get_connection()
            try:
                adapter = PostgreSQLAdapter(conn)
                adapter.save_publindex_homologada(datos)
                conn.commit()
            except Exception:
                conn.rollback()
                raise
            finally:
                release_connection(conn)

    try:
        stats = scrape_publindex_homologadas_api(
            id_desde, id_hasta, callback_guardar=guardar, num_workers=num_workers
        )
        guardadas = stats.get("guardadas", 0)
        errores   = stats.get("errores", 0)
        logger.info(f"ETL_DONE guardadas={guardadas} errores={errores}")
        conn = get_connection()
        try:
            adapter = PostgreSQLAdapter(conn)
            adapter.registrar_log(
                fuente="PUBLINDEX_HOMOLOGADAS",
                query=f"id_desde={id_desde} id_hasta={id_hasta}",
                estado="exitoso" if errores == 0 else "parcial",
                registros=guardadas,
                mensaje=f"guardadas: {guardadas}, errores: {errores}",
            )
            conn.commit()
        except Exception as log_err:
            logger.warning(f"No se pudo registrar log homologadas: {log_err}")
            try:
                conn.rollback()
            except Exception:
                pass
        finally:
            release_connection(conn)
    except Exception as err:
        logger.error(f"ETL_ERROR: ETL Publindex Homologadas: {err}")


@router.post("/etl/publindex/homologadas")
def trigger_homologadas(
    request: PublindexHomologadasRequest,
    background_tasks: BackgroundTasks,
):
    """Inicia el scraping de revistas homologadas de Publindex en segundo plano."""
    if request.id_desde > request.id_hasta:
        raise HTTPException(status_code=400, detail="id_desde debe ser <= id_hasta")
    num_workers = max(1, min(request.num_workers, 50))
    background_tasks.add_task(_tarea_publindex_homologadas, request.id_desde, request.id_hasta, num_workers)
    return {
        "mensaje": f"Scraping Publindex Homologadas iniciado: IDs {request.id_desde}–{request.id_hasta} ({num_workers} workers)"
    }


@router.get("/publindex/homologadas-mapa")
def mapa_homologadas():
    """Devuelve {issn_sin_guion: calificacion_mas_reciente} para lookup rápido de homologadas."""
    conn = get_connection()
    try:
        adapter = PostgreSQLAdapter(conn)
        return adapter.obtener_mapa_homologadas()
    except Exception as err:
        logger.error(f"Error obteniendo mapa homologadas: {err}")
        raise HTTPException(status_code=500, detail=str(err))
    finally:
        release_connection(conn)


@router.get("/publindex/by-issn/{issn}")
def publindex_por_issn(issn: str, eissn: Optional[str] = Query(None, description="eISSN alternativo para buscar si el issn_print no coincide")):
    """Clasificación Publindex e historial de convocatorias para un ISSN dado.
    Retorna 404 si la revista no está en Publindex."""
    conn = get_connection()
    try:
        adapter = PostgreSQLAdapter(conn)
        resultado = adapter.obtener_publindex_por_issn(issn, eissn=eissn)
        if resultado is None:
            raise HTTPException(status_code=404, detail=f"Revista con ISSN {issn} no encontrada en Publindex")
        return resultado
    except HTTPException:
        raise
    except Exception as err:
        logger.error(f"Error buscando Publindex por ISSN {issn}: {err}")
        raise HTTPException(status_code=500, detail=str(err))
    finally:
        release_connection(conn)


XLSX_MIME = "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"

COLUMNAS_HISTORIAL = {
    "revista": "Revista",
    "clasificacion_actual": "Clasificación actual",
    "convocatoria": "Convocatoria",
    "clasificacion_convocatoria": "Clasificación en la convocatoria",
    "issn": "ISSN",
    "vigencia": "Vigencia",
}


@router.get("/publindex/historial/excel", summary="Exportar historial de convocatorias a Excel")
def exportar_historial_convocatorias_excel():
    """Excel con el historial completo de convocatorias Publindex en la BD.

    Una fila por revista y convocatoria, de la mas reciente a la mas antigua.
    """
    conn = get_connection()
    try:
        adapter = PostgreSQLAdapter(conn)
        filas = adapter.obtener_historial_convocatorias()
        if not filas:
            raise HTTPException(status_code=404, detail="No hay historial de convocatorias en la base de datos")

        df = pd.DataFrame(filas)[list(COLUMNAS_HISTORIAL)].rename(columns=COLUMNAS_HISTORIAL)
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Convocatorias")
        output.seek(0)

        return StreamingResponse(
            output,
            media_type=XLSX_MIME,
            headers={"Content-Disposition": "attachment; filename=publindex_historial_convocatorias.xlsx"},
        )
    except HTTPException:
        raise
    except Exception as err:
        logger.error(f"Error exportando historial de convocatorias: {err}")
        raise HTTPException(status_code=500, detail="Error generando Excel")
    finally:
        release_connection(conn)


@router.get("/publindex/conteos-por-calificacion-homologada")
def conteos_por_calificacion_homologada():
    """Cuenta revistas en publindex_homologadas por calificación (A1, A2, B, C)."""
    conn = get_connection()
    try:
        adapter = PostgreSQLAdapter(conn)
        rows = adapter.contar_por_calificacion_homologadas()
        return {"conteos": rows}
    except Exception as err:
        logger.error(f"Error calculando conteos homologadas por calificación: {err}")
        raise HTTPException(status_code=500, detail=str(err))
    finally:
        release_connection(conn)
