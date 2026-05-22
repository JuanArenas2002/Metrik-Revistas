"""Endpoints de lectura de revistas: filtrar, obtener por ISSN, buscar por nombre."""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query

from adapters.inbound.api.dependencies import (
    get_buscar_uc,
    get_filtrar_uc,
    get_obtener_uc,
)
from adapters.inbound.api.schemas import BusquedaRevistaResponse
from domain.use_cases import (
    BuscarRevistasPorNombreUseCase,
    FiltrarRevistasUseCase,
    ObtenerRevistaPorIssnUseCase,
)
from domain.value_objects import FiltrosRevista

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Revistas"])


@router.get("/revistas/filtrar")
def filtrar_revistas(
    areas: Optional[str] = Query(None, description="IDs de areas separados por punto y coma: 14;4;21"),
    open_access: Optional[bool] = Query(None),
    frecuencia: Optional[str] = Query(None),
    tipo: Optional[str] = Query(None, description="Tipo de publicación: journal, book series, conference and proceedings, trade journal"),
    cobertura_desde: Optional[int] = Query(None),
    cobertura_hasta: Optional[int] = Query(None),
    apc_min: Optional[int] = Query(None),
    apc_max: Optional[int] = Query(None),
    pais: Optional[str] = Query(None),
    cuartil: Optional[str] = Query(None, description="Cuartiles separados por ';': Q1;Q2. Aplica sobre la metrica mas reciente"),
    editorial: Optional[str] = Query(None, description="Substring del nombre de la editorial (case-insensitive)"),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    uc: FiltrarRevistasUseCase = Depends(get_filtrar_uc),
):
    """
    Filtro avanzado de revistas. Todos los parámetros son opcionales y combinables.
    Las áreas se ordenan por jerarquía de coincidencias.
    """
    areas_lista = None
    if areas:
        try:
            areas_lista = [int(a.strip()) for a in areas.split(";") if a.strip()]
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Parametro 'areas' invalido: usar IDs enteros separados por ';' (ej: 14;4;21)",
            )
        if not areas_lista:
            raise HTTPException(status_code=400, detail="Parametro 'areas' vacio")

    cuartiles_lista = None
    if cuartil:
        cuartiles_lista = [c.strip().upper() for c in cuartil.split(";") if c.strip()]
        validos = {"Q1", "Q2", "Q3", "Q4"}
        invalidos = [c for c in cuartiles_lista if c not in validos]
        if invalidos:
            raise HTTPException(
                status_code=400,
                detail=f"Parametro 'cuartil' invalido: {invalidos}. Valores aceptados: Q1, Q2, Q3, Q4 separados por ';'",
            )
        if not cuartiles_lista:
            raise HTTPException(status_code=400, detail="Parametro 'cuartil' vacio")

    filtros = FiltrosRevista(
        areas=areas_lista,
        open_access=open_access,
        frecuencia=frecuencia,
        tipo=tipo,
        cobertura_desde=cobertura_desde,
        cobertura_hasta=cobertura_hasta,
        apc_min=apc_min,
        apc_max=apc_max,
        pais=pais,
        cuartiles=cuartiles_lista,
        editorial=editorial,
        limit=limit,
        offset=offset,
    )
    try:
        return uc.execute(filtros)
    except Exception as err:
        logger.error(f"Error filtrando revistas: {err}")
        raise HTTPException(status_code=500, detail="Error en filtro")


@router.get("/revistas/{issn}", summary="Obtener revista por ISSN")
def get_revista_by_issn(
    issn: str,
    anio: Optional[int] = Query(None, description="Año de publicación del artículo para filtrar métricas"),
    uc: ObtenerRevistaPorIssnUseCase = Depends(get_obtener_uc),
):
    """
    Retorna información y métricas de una revista por ISSN.
    Si se pasa ?anio=YYYY devuelve además metrica_del_anio con los datos
    de ese año (o el más reciente disponible menor o igual al año pedido).
    """
    try:
        revista = uc.execute(issn, anio=anio)
        if not revista:
            raise HTTPException(status_code=404, detail="Revista no encontrada")
        return revista
    except HTTPException:
        raise
    except Exception as err:
        logger.error(f"Error buscando revista {issn}: {err}")
        raise HTTPException(status_code=500, detail="Error interno")


@router.get(
    "/revistas",
    response_model=BusquedaRevistaResponse,
    summary="Buscar revistas por nombre",
    responses={
        200: {"description": "Lista de revistas que coinciden con el término de búsqueda"},
        400: {"description": "El parámetro q debe tener al menos 3 caracteres"},
        500: {"description": "Error interno del servidor"},
    },
)
def buscar_revistas_por_nombre(
    q: str = Query(..., min_length=3, description="Nombre o fragmento del nombre de la revista (mínimo 3 caracteres)"),
    uc: BuscarRevistasPorNombreUseCase = Depends(get_buscar_uc),
):
    """
    Busca revistas cuyo título contenga el texto indicado en `q`.
    Retorna hasta 20 resultados ordenados alfabéticamente por título.
    """
    try:
        return uc.execute(q)
    except Exception as err:
        logger.error(f"Error buscando revistas por nombre '{q}': {err}")
        raise HTTPException(status_code=500, detail="Error interno")
