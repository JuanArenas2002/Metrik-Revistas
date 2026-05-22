"""Endpoints de catalogos para autocompletar filtros: paises, tipos, areas, frecuencias."""
import logging

from fastapi import APIRouter, Depends, HTTPException

from adapters.inbound.api.dependencies import (
    get_listar_areas_uc,
    get_listar_frecuencias_uc,
    get_listar_paises_uc,
    get_listar_tipos_uc,
)
from domain.use_cases import (
    ListarAreasUseCase,
    ListarFrecuenciasUseCase,
    ListarPaisesUseCase,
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


@router.get("/areas")
def get_areas(uc: ListarAreasUseCase = Depends(get_listar_areas_uc)):
    """Retorna todas las áreas temáticas disponibles para el filtro."""
    try:
        return uc.execute()
    except Exception as err:
        logger.error(f"Error obteniendo areas: {err}")
        raise HTTPException(status_code=500, detail="Error obteniendo areas")


@router.get("/frecuencias")
def get_frecuencias(uc: ListarFrecuenciasUseCase = Depends(get_listar_frecuencias_uc)):
    """Retorna las frecuencias de publicación disponibles en latindex_records."""
    try:
        return uc.execute()
    except Exception as err:
        logger.error(f"Error obteniendo frecuencias: {err}")
        raise HTTPException(status_code=500, detail="Error obteniendo frecuencias")
