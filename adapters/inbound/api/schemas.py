"""Pydantic DTOs para la API."""
from typing import List, Optional

from pydantic import BaseModel


class ScimagoScraperRequest(BaseModel):
    issns: List[str]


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
