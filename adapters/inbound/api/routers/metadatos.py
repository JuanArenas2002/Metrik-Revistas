"""Endpoints de catalogos para autocompletar filtros: paises, tipos, areas, frecuencias."""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from adapters.inbound.api.dependencies import (
    get_listar_asjc_uc,
    get_listar_cuartiles_uc,
    get_listar_editoriales_uc,
    get_listar_frecuencias_uc,
    get_listar_paises_uc,
    get_listar_qs_broad_uc,
    get_listar_qs_subject_uc,
    get_listar_tipos_uc,
)
from domain.use_cases import (
    ListarAsjcCodesUseCase,
    ListarCuartilesUseCase,
    ListarEditorialesUseCase,
    ListarFrecuenciasUseCase,
    ListarPaisesUseCase,
    ListarQsBroadAreasUseCase,
    ListarQsSubjectAreasUseCase,
    ListarTiposUseCase,
)

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Revistas"])


@router.get("/paises")
def get_paises(uc: ListarPaisesUseCase = Depends(get_listar_paises_uc)):
    """Retorna los países disponibles en scimago_records."""
    try:
        return uc.execute()
    except Exception as err:
        logger.error(f"Error obteniendo países: {err}")
        raise HTTPException(status_code=500, detail="Error obteniendo países")


@router.get("/tipos")
def get_tipos(uc: ListarTiposUseCase = Depends(get_listar_tipos_uc)):
    """Retorna los tipos de publicación disponibles en scimago_records."""
    try:
        return uc.execute()
    except Exception as err:
        logger.error(f"Error obteniendo tipos: {err}")
        raise HTTPException(status_code=500, detail="Error obteniendo tipos")


@router.get("/qs-broad")
def get_qs_broad_areas(uc: ListarQsBroadAreasUseCase = Depends(get_listar_qs_broad_uc)):
    """Retorna las 5 QS Broad Faculty Areas (id, nombre) para el filtro avanzado."""
    try:
        return uc.execute()
    except Exception as err:
        logger.error(f"Error obteniendo qs broad areas: {err}")
        raise HTTPException(status_code=500, detail="Error obteniendo qs broad areas")


@router.get("/qs-subject")
def get_qs_subject_areas(
    broad_id: Optional[int] = Query(None, description="Filtrar por ID de QS Broad Faculty Area"),
    uc: ListarQsSubjectAreasUseCase = Depends(get_listar_qs_subject_uc),
):
    """
    QS Subject Areas (granularidad media, ~56 subareas).
    Cada item incluye los Broad a los que pertenece.
    """
    try:
        return uc.execute(broad_id=broad_id)
    except Exception as err:
        logger.error(f"Error obteniendo qs subject areas: {err}")
        raise HTTPException(status_code=500, detail="Error obteniendo qs subject areas")


@router.get("/asjc")
def get_asjc_codes(
    qs_subject_id: Optional[int] = Query(None, description="Filtrar por ID de QS Subject Area"),
    uc: ListarAsjcCodesUseCase = Depends(get_listar_asjc_uc),
):
    """
    Codigos ASJC (4 digitos, ~333). Cada item incluye los QS Subjects asociados.
    """
    try:
        return uc.execute(qs_subject_id=qs_subject_id)
    except Exception as err:
        logger.error(f"Error obteniendo asjc codes: {err}")
        raise HTTPException(status_code=500, detail="Error obteniendo asjc codes")


@router.get("/frecuencias")
def get_frecuencias(uc: ListarFrecuenciasUseCase = Depends(get_listar_frecuencias_uc)):
    """Retorna las frecuencias de publicación disponibles en latindex_records."""
    try:
        return uc.execute()
    except Exception as err:
        logger.error(f"Error obteniendo frecuencias: {err}")
        raise HTTPException(status_code=500, detail="Error obteniendo frecuencias")


@router.get("/cuartiles")
def get_cuartiles(uc: ListarCuartilesUseCase = Depends(get_listar_cuartiles_uc)):
    """Retorna los cuartiles disponibles en scimago_anual (Q1, Q2, Q3, Q4)."""
    try:
        return uc.execute()
    except Exception as err:
        logger.error(f"Error obteniendo cuartiles: {err}")
        raise HTTPException(status_code=500, detail="Error obteniendo cuartiles")


@router.get("/editoriales")
def get_editoriales(
    q: Optional[str] = Query(None, description="Substring para autocomplete (case-insensitive)"),
    limit: int = Query(20, ge=1, le=100, description="Maximo de candidatos (default 20)"),
    uc: ListarEditorialesUseCase = Depends(get_listar_editoriales_uc),
):
    """
    Autocomplete de editoriales.
    - Sin `q`: devuelve las primeras `limit` editoriales en orden alfabetico.
    - Con `q`: filtra por substring case-insensitive, prefijos primero.
    """
    try:
        return uc.execute(q=q, limit=limit)
    except Exception as err:
        logger.error(f"Error obteniendo editoriales: {err}")
        raise HTTPException(status_code=500, detail="Error obteniendo editoriales")
