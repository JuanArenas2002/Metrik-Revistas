"""Endpoints de ETL: cada uno dispara un use case en background."""
import logging

from fastapi import APIRouter, BackgroundTasks, Depends, HTTPException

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
from adapters.inbound.api.schemas import ScimagoScraperRequest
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


def _run_uc(uc, *args):
    try:
        uc.execute(*args)
    except Exception as err:
        logger.error(f"ETL fallo: {err}")


@router.post("/openalex")
def trigger_etl_openalex(
    background_tasks: BackgroundTasks,
    uc: EtlOpenAlexUseCase = Depends(get_etl_openalex_uc),
):
    """Dispara el ETL de OpenAlex en segundo plano."""
    background_tasks.add_task(_run_uc, uc)
    return {"mensaje": "ETL de OpenAlex iniciado en segundo plano"}


@router.patch("/openalex/actualizar")
def actualizar_openalex(uc: EtlOpenAlexActualizarUseCase = Depends(get_etl_openalex_actualizar_uc)):
    """Actualiza revistas existentes en OpenAlex y busca nuevas."""
    try:
        resultado = uc.execute()
        return {"status": "ok", **resultado.as_dict()}
    except Exception as err:
        logger.error(f"Error actualizando OpenAlex: {err}")
        raise HTTPException(status_code=500, detail="Error en actualización OpenAlex")


@router.post("/scopus")
def trigger_etl_scopus(
    background_tasks: BackgroundTasks,
    uc: EtlScopusUseCase = Depends(get_etl_scopus_uc),
):
    """Dispara el ETL de Scopus en segundo plano."""
    background_tasks.add_task(_run_uc, uc)
    return {"mensaje": "ETL de Scopus iniciado en segundo plano"}


@router.post("/scimago-excel")
def trigger_etl_scimago(
    background_tasks: BackgroundTasks,
    uc: EtlScimagoUseCase = Depends(get_etl_scimago_uc),
):
    """
    Dispara el ETL de SCImago en segundo plano.
    Extrae cuartiles, SJR y métricas históricas para todas las revistas.
    """
    background_tasks.add_task(_run_uc, uc)
    return {"mensaje": "ETL de SCImago iniciado en segundo plano"}


@router.post("/scimago-scraper")
def trigger_scimago_scraper(
    request: ScimagoScraperRequest,
    background_tasks: BackgroundTasks,
    uc: EtlScimagoScraperUseCase = Depends(get_etl_scimago_scraper_uc),
):
    """
    Scraping directo de scimagojr.com por ISSN(s).
    Body JSON: {"issns": ["1234-5678", "2345-6789"]}
    """
    if not request.issns:
        raise HTTPException(status_code=400, detail="Debe proporcionar al menos un ISSN")
    background_tasks.add_task(_run_uc, uc, request.issns)
    return {
        "mensaje": f"Scraping SCImago iniciado para {len(request.issns)} ISSN(s)",
        "issns": request.issns,
    }


@router.post("/scopus-excel")
def trigger_etl_scopus_excel(
    background_tasks: BackgroundTasks,
    uc: EtlScopusExcelUseCase = Depends(get_etl_scopus_excel_uc),
):
    """Dispara el ETL del Excel de Scopus Mar.2026 en segundo plano."""
    background_tasks.add_task(_run_uc, uc)
    return {"mensaje": "ETL de Scopus Excel iniciado en segundo plano"}


@router.post("/latindex")
def trigger_etl_latindex(
    background_tasks: BackgroundTasks,
    uc: EtlLatindexUseCase = Depends(get_etl_latindex_uc),
):
    """Dispara el ETL de Latindex en segundo plano (scraping por ISSN)."""
    background_tasks.add_task(_run_uc, uc)
    return {"mensaje": "ETL de Latindex iniciado en segundo plano"}


@router.post("/latindex-excel")
def trigger_etl_latindex_excel(
    background_tasks: BackgroundTasks,
    uc: EtlLatindexExcelUseCase = Depends(get_etl_latindex_excel_uc),
):
    """Dispara el ETL del Excel de Latindex en segundo plano."""
    background_tasks.add_task(_run_uc, uc)
    return {"mensaje": "ETL de Latindex Excel iniciado en segundo plano"}


@router.post("/issn-portal")
def trigger_etl_issn_portal(
    background_tasks: BackgroundTasks,
    uc: EtlIssnPortalUseCase = Depends(get_etl_issn_portal_uc),
):
    """Dispara el ETL del portal ISSN en segundo plano."""
    background_tasks.add_task(_run_uc, uc)
    return {"mensaje": "ETL de portal ISSN iniciado en segundo plano"}


@router.patch("/issn-portal/actualizar")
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


@router.post("/doaj-excel")
def etl_doaj(uc: EtlDoajUseCase = Depends(get_etl_doaj_uc)):
    """ETL DOAJ. Extrae revistas del DOAJ y las guarda en la BD."""
    try:
        resultado = uc.execute()
        return {"status": "ok", **resultado.as_dict()}
    except Exception as err:
        logger.error(f"Error ETL DOAJ: {err}")
        raise HTTPException(status_code=500, detail="Error en ETL DOAJ")
