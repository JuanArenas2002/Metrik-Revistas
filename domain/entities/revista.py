"""Entidades de dominio para revistas y metricas."""
from dataclasses import dataclass, field
from typing import Any, List, Optional


@dataclass
class MetricaAnual:
    anio: int
    cuartil: Optional[str] = None
    sjr: Optional[float] = None
    h_index: Optional[int] = None
    total_docs: Optional[int] = None
    total_docs_3years: Optional[int] = None
    total_citas_3years: Optional[int] = None
    citas_por_doc: Optional[float] = None
    categorias: Optional[Any] = None


@dataclass
class PeriodoCobertura:
    inicio: int
    fin: Optional[int] = None


@dataclass
class APC:
    valor_usd: Optional[int] = None
    fuente: Optional[str] = None  # 'OpenAlex' | 'DOAJ' | None


@dataclass
class Revista:
    source_id: Optional[str] = None
    titulo: Optional[str] = None
    tipo: Optional[str] = None
    issn_print: Optional[str] = None
    eissn: Optional[str] = None
    editorial: Optional[str] = None
    pais: Optional[str] = None
    region: Optional[str] = None
    open_access: Optional[bool] = None
    open_access_efectivo: Optional[bool] = None
    coverage: Optional[str] = None
    areas_tematicas: Optional[Any] = None
    metricas: List[MetricaAnual] = field(default_factory=list)
    cobertura_periodos: List[PeriodoCobertura] = field(default_factory=list)
    apc: Optional[APC] = None
    apc_openalex: Optional[int] = None
    apc_doaj: Optional[str] = None
    apc_display: Optional[str] = None
    ultima_metrica: Optional[MetricaAnual] = None
    # campos latindex enriquecimiento
    frecuencia: Optional[str] = None
    organismo_responsable: Optional[str] = None
    naturaleza_publicacion: Optional[str] = None
    indizaciones: Optional[Any] = None
    derechos_uso: Optional[str] = None
    arbitrada: Optional[bool] = None
    notas: Optional[str] = None
    # ranking por areas
    coincidencias: Optional[int] = None


@dataclass
class LogExtraccion:
    fuente: str
    query: str
    estado: str
    registros: int = 0
    mensaje: Optional[str] = None


@dataclass
class CambioCampo:
    issn: Optional[str]
    eissn: Optional[str]
    fuente: str
    campo: str
    valor_anterior: Any
    valor_nuevo: Any
