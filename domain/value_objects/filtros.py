"""Value objects para filtros y normalizacion de ISSN."""
from dataclasses import dataclass
from typing import List, Optional


@dataclass(frozen=True)
class FiltrosRevista:
    qs_broad_ids: Optional[List[int]] = None
    qs_subject_ids: Optional[List[int]] = None
    asjc_codes: Optional[List[str]] = None
    open_access: Optional[bool] = None
    frecuencia: Optional[str] = None
    tipo: Optional[str] = None
    cobertura_desde: Optional[int] = None
    cobertura_hasta: Optional[int] = None
    apc_min: Optional[int] = None
    apc_max: Optional[int] = None
    pais: Optional[str] = None
    cuartiles: Optional[List[str]] = None
    editorial: Optional[str] = None
    publindex_clasificaciones: Optional[List[str]] = None
    homologada_clasificaciones: Optional[List[str]] = None   # <-- AÑADIR
    limit: int = 50
    offset: int = 0


@dataclass(frozen=True)
class IssnNormalizado:
    """Representa un ISSN en sus dos formas: con y sin guion, padded a 8 digitos."""
    limpio: str
    con_guion: str

    @classmethod
    def parse(cls, raw: str) -> "IssnNormalizado":
        if raw is None:
            raise ValueError("ISSN vacio")
        limpio = raw.replace("-", "").strip().zfill(8)
        con_guion = f"{limpio[:4]}-{limpio[4:]}" if len(limpio) == 8 else limpio
        return cls(limpio=limpio, con_guion=con_guion)
