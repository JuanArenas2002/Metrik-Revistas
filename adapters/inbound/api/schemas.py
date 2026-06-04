"""Pydantic DTOs para la API."""
from typing import Any, List, Optional

from pydantic import BaseModel


class ScimagoScraperRequest(BaseModel):
    issns: List[str]


class PublindexScrapeRequest(BaseModel):
    categorias: List[str]


class RevistaResumen(BaseModel):
    source_id: Optional[str] = None
    titulo: Optional[str] = None
    issn_print: Optional[str] = None
    eissn: Optional[str] = None
    editorial: Optional[str] = None
    pais: Optional[str] = None
    areas_tematicas: Optional[List[str]] = None


class BusquedaRevistaResponse(BaseModel):
    total: int
    resultados: List[RevistaResumen]


class UltimaMetrica(BaseModel):
    cuartil: Optional[str] = None
    sjr: Optional[float] = None
    anio: Optional[int] = None


class PeriodoCobertura(BaseModel):
    inicio: Optional[int] = None
    fin: Optional[int] = None


class RevistaFiltrada(BaseModel):
    titulo: Optional[str] = None
    issn_print: Optional[str] = None
    eissn: Optional[str] = None
    tipo: Optional[str] = None
    pais: Optional[str] = None
    editorial: Optional[str] = None
    open_access: Optional[bool] = None
    open_access_efectivo: Optional[bool] = None
    areas_tematicas: Optional[Any] = None
    ultima_metrica: Optional[UltimaMetrica] = None
    cobertura_periodos: Optional[List[PeriodoCobertura]] = None
    apc_openalex: Optional[int] = None
    apc_doaj: Optional[str] = None
    apc_display: Optional[str] = None
    apc_moneda: Optional[str] = None
    apc_precio_original: Optional[float] = None
    coincidencias: Optional[int] = None


class FiltrarRevistasResponse(BaseModel):
    total: int
    count: int
    limit: int
    offset: int
    revistas: List[RevistaFiltrada]
