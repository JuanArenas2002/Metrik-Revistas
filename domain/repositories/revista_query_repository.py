"""Puerto: consultas de lectura cross-fuente sobre revistas."""
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Tuple

from domain.value_objects import FiltrosRevista, IssnNormalizado


class RevistaQueryRepository(ABC):
    @abstractmethod
    def find_completa(self, issn: IssnNormalizado, anio: Optional[int] = None) -> Optional[dict]:
        """Datos consolidados de la revista (SCImago + Latindex + cobertura + APC)."""

    @abstractmethod
    def buscar_por_nombre(self, q: str, limit: int = 20) -> List[dict]:
        """Busqueda por titulo (ILIKE)."""

    @abstractmethod
    def filtrar(self, filtros: FiltrosRevista) -> Tuple[int, List[dict]]:
        """Filtro avanzado paginado. Devuelve (total_real, filas_pagina)."""

    @abstractmethod
    def get_cuartiles_batch(
        self, issns: List[IssnNormalizado], anio: int
    ) -> Dict[str, Optional[str]]:
        """Devuelve {issn_limpio: cuartil} para multiples ISSNs en una sola query."""

    @abstractmethod
    def listar_paises(self) -> List[str]:
        ...

    @abstractmethod
    def listar_tipos(self) -> List[str]:
        ...

    @abstractmethod
    def listar_qs_broad_areas(self) -> List[dict]:
        """Las 5 QS Broad Faculty Areas (id, nombre)."""

    @abstractmethod
    def listar_qs_subject_areas(self, broad_id: Optional[int] = None) -> List[dict]:
        """QS Subject Areas (id, nombre, broads). Si `broad_id` viene, filtra."""

    @abstractmethod
    def listar_asjc_codes(self, qs_subject_id: Optional[int] = None) -> List[dict]:
        """ASJC codes (asjc_code, nombre, qs_subjects). Si `qs_subject_id` viene, filtra."""

    @abstractmethod
    def listar_frecuencias(self) -> List[str]:
        ...

    @abstractmethod
    def contar_por_frecuencia(self, filtros: FiltrosRevista) -> List[dict]:
        """Cuenta revistas por frecuencia ignorando el filtro de frecuencia."""

    @abstractmethod
    def contar_por_clasificacion_publindex(self, filtros: FiltrosRevista) -> List[dict]:
        """Cuenta revistas en Publindex por clasificación, ignorando publindex_clasificacion."""

    @abstractmethod
    def listar_cuartiles(self) -> List[str]:
        ...

    @abstractmethod
    def listar_editoriales(self, q: Optional[str] = None, limit: int = 20) -> List[str]:
        """Autocomplete de editoriales. Si q viene, hace ILIKE; sino lista las primeras N."""

    @abstractmethod
    def obtener_publindex_batch(self, issns: List[str]) -> Dict[str, str]:
        """Devuelve {issn_sin_guion: clasificacion_actual} para una lista de ISSNs normalizados."""
