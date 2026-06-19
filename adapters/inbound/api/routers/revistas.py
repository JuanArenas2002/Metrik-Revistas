"""Endpoints de lectura de revistas: filtrar, obtener por ISSN, buscar por nombre."""
import logging
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse, StreamingResponse

from adapters.inbound.api.dependencies import (
    get_buscar_uc,
    get_contar_por_frecuencia_uc,
    get_exportar_excel_uc,
    get_filtrar_uc,
    get_obtener_uc,
)
from adapters.inbound.api.schemas import BusquedaRevistaResponse
from domain.use_cases import (
    BuscarRevistasPorNombreUseCase,
    ContarPorFrecuenciaUseCase,
    ExportarRevistasExcelUseCase,
    FiltrarRevistasUseCase,
    ObtenerRevistaPorIssnUseCase,
)
from domain.value_objects import FiltrosRevista

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Revistas"])


@router.get("/revistas/filtrar")
def filtrar_revistas(
    qs_broad: Optional[str] = Query(None, description="IDs de QS Broad Faculty Area separados por ';' (ej: 1;3). Lista los IDs en GET /qs-broad"),
    qs_subject: Optional[str] = Query(None, description="IDs de QS Subject Area separados por ';' (ej: 5;12). Lista los IDs en GET /qs-subject"),
    asjc_code: Optional[str] = Query(None, description="ASJC Codes de 4 digitos separados por ';' (ej: 1204;2216). Lista los codes en GET /asjc"),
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
    publindex_clasificacion: Optional[str] = Query(None, description="Clasificaciones Publindex separadas por ';': A1;A2"),
    homologada_clasificacion: Optional[str] = Query(None, description="Calificaciones homologadas Publindex separadas por ';': A1;A2"),
    limit: int = Query(50, le=200),
    offset: int = Query(0),
    uc: FiltrarRevistasUseCase = Depends(get_filtrar_uc),
):
    """
    Filtro avanzado de revistas. Todos los parametros son opcionales y combinables.
    Para clasificacion tematica usar la cascada QS Broad -> QS Subject -> ASJC code.
    """
    qs_broad_lista = None
    if qs_broad:
        try:
            qs_broad_lista = [int(a.strip()) for a in qs_broad.split(";") if a.strip()]
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Parametro 'qs_broad' invalido: usar IDs enteros separados por ';' (ej: 1;3)",
            )
        if not qs_broad_lista:
            raise HTTPException(status_code=400, detail="Parametro 'qs_broad' vacio")

    qs_subject_lista = None
    if qs_subject:
        try:
            qs_subject_lista = [int(a.strip()) for a in qs_subject.split(";") if a.strip()]
        except ValueError:
            raise HTTPException(
                status_code=400,
                detail="Parametro 'qs_subject' invalido: usar IDs enteros separados por ';' (ej: 5;12)",
            )
        if not qs_subject_lista:
            raise HTTPException(status_code=400, detail="Parametro 'qs_subject' vacio")

    asjc_codes_lista = None
    if asjc_code:
        asjc_codes_lista = [c.strip().zfill(4) for c in asjc_code.split(";") if c.strip()]
        invalidos = [c for c in asjc_codes_lista if not (len(c) == 4 and c.isdigit())]
        if invalidos:
            raise HTTPException(
                status_code=400,
                detail=f"Parametro 'asjc_code' invalido: {invalidos}. Deben ser codigos numericos de 4 digitos",
            )
        if not asjc_codes_lista:
            raise HTTPException(status_code=400, detail="Parametro 'asjc_code' vacio")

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

    homologada_clasificaciones_lista = None
    if homologada_clasificacion:
        homologada_clasificaciones_lista = [c.strip().upper() for c in homologada_clasificacion.split(";") if c.strip()]

    try:
        filtros = FiltrosRevista(
            qs_broad_ids=qs_broad_lista,
            qs_subject_ids=qs_subject_lista,
            asjc_codes=asjc_codes_lista,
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
            publindex_clasificaciones=[c.strip().upper() for c in publindex_clasificacion.split(";") if c.strip()] if publindex_clasificacion else None,
            homologada_clasificaciones=homologada_clasificaciones_lista,
            limit=limit,
            offset=offset,
        )
        return JSONResponse(content=jsonable_encoder(uc.execute(filtros)))
    except HTTPException:
        raise
    except Exception as err:
        logger.exception(f"Error filtrando revistas: {err}")
        raise HTTPException(status_code=500, detail=f"Error al filtrar revistas: {err}")


@router.get("/revistas/filtrar/excel", summary="Exportar revistas filtradas a Excel")
def exportar_revistas_excel(
    qs_broad: Optional[str] = Query(None),
    qs_subject: Optional[str] = Query(None),
    asjc_code: Optional[str] = Query(None),
    open_access: Optional[bool] = Query(None),
    frecuencia: Optional[str] = Query(None),
    tipo: Optional[str] = Query(None),
    cobertura_desde: Optional[int] = Query(None),
    cobertura_hasta: Optional[int] = Query(None),
    apc_min: Optional[int] = Query(None),
    apc_max: Optional[int] = Query(None),
    pais: Optional[str] = Query(None),
    cuartil: Optional[str] = Query(None),
    editorial: Optional[str] = Query(None),
    publindex_clasificacion: Optional[str] = Query(None),
    uc: ExportarRevistasExcelUseCase = Depends(get_exportar_excel_uc),
):
    """
    Aplica los mismos filtros que /revistas/filtrar y devuelve un archivo Excel (.xlsx)
    con hasta 5000 resultados para descargar.
    """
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
        frecuencia=frecuencia,
        tipo=tipo,
        cobertura_desde=cobertura_desde,
        cobertura_hasta=cobertura_hasta,
        apc_min=apc_min,
        apc_max=apc_max,
        pais=pais,
        cuartiles=cuartiles_lista,
        editorial=editorial,
        publindex_clasificaciones=[c.strip().upper() for c in publindex_clasificacion.split(";") if c.strip()] if publindex_clasificacion else None,
    )
    try:
        archivo = uc.execute(filtros)
        return StreamingResponse(
            archivo,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={"Content-Disposition": "attachment; filename=revistas_filtradas.xlsx"},
        )
    except ValueError as err:
        raise HTTPException(status_code=400, detail=str(err))
    except Exception as err:
        logger.error(f"Error exportando revistas a Excel: {err}")
        raise HTTPException(status_code=500, detail="Error generando Excel")


@router.get("/revistas/conteos-por-frecuencia", summary="Conteos de revistas por frecuencia")
def conteos_por_frecuencia(
    qs_broad: Optional[str] = Query(None),
    qs_subject: Optional[str] = Query(None),
    asjc_code: Optional[str] = Query(None),
    open_access: Optional[bool] = Query(None),
    tipo: Optional[str] = Query(None),
    cobertura_desde: Optional[int] = Query(None),
    cobertura_hasta: Optional[int] = Query(None),
    apc_min: Optional[int] = Query(None),
    apc_max: Optional[int] = Query(None),
    pais: Optional[str] = Query(None),
    cuartil: Optional[str] = Query(None),
    editorial: Optional[str] = Query(None),
    publindex_clasificacion: Optional[str] = Query(None),
    uc: ContarPorFrecuenciaUseCase = Depends(get_contar_por_frecuencia_uc),
):
    """
    Retorna la cantidad de revistas por frecuencia aplicando los mismos filtros
    que /revistas/filtrar, excepto 'frecuencia'. Útil para mostrar conteos reactivos
    en el dropdown de frecuencia sin el sesgo del filtro propio.
    """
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
        validos = {"Q1", "Q2", "Q3", "Q4"}
        invalidos = [c for c in cuartiles_lista if c not in validos]
        if invalidos:
            raise HTTPException(status_code=400, detail=f"Cuartil invalido: {invalidos}")

    filtros = FiltrosRevista(
        qs_broad_ids=qs_broad_lista,
        qs_subject_ids=qs_subject_lista,
        asjc_codes=asjc_codes_lista,
        open_access=open_access,
        tipo=tipo,
        cobertura_desde=cobertura_desde,
        cobertura_hasta=cobertura_hasta,
        apc_min=apc_min,
        apc_max=apc_max,
        publindex_clasificaciones=[c.strip().upper() for c in publindex_clasificacion.split(";") if c.strip()] if publindex_clasificacion else None,
        pais=pais,
        cuartiles=cuartiles_lista,
        editorial=editorial,
    )
    try:
        return JSONResponse(content=jsonable_encoder(uc.execute(filtros)))
    except Exception as err:
        logger.error(f"Error calculando conteos por frecuencia: {err}")
        raise HTTPException(status_code=500, detail="Error calculando conteos")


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
        return JSONResponse(content=jsonable_encoder(revista))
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
