"""Use cases de lectura. Cada clase orquesta puertos para resolver un caso de uso."""
import dataclasses
import hashlib
import io
import json
import logging
import time
from typing import Optional

import pandas as pd

from domain.repositories import UnitOfWorkFactory
from domain.services import IssnNormalizer
from domain.value_objects import FiltrosRevista

logger = logging.getLogger(__name__)


class FiltrarRevistasUseCase:
    def __init__(self, uow_factory: UnitOfWorkFactory):
        self._uow_factory = uow_factory

    def execute(self, filtros: FiltrosRevista) -> dict:
        with self._uow_factory() as uow:
            total, revistas = uow.query.filtrar(filtros)
        return {
            "total": total,
            "count": len(revistas),
            "limit": filtros.limit,
            "offset": filtros.offset,
            "revistas": revistas,
        }


class ExportarRevistasExcelUseCase:
    MAX_FILAS = 5000

    def __init__(self, uow_factory: UnitOfWorkFactory):
        self._uow_factory = uow_factory

    def execute(self, filtros: FiltrosRevista) -> io.BytesIO:
        exportar_filtros = dataclasses.replace(filtros, limit=self.MAX_FILAS, offset=0)
        with self._uow_factory() as uow:
            _, revistas = uow.query.filtrar(exportar_filtros)
            if not revistas:
                raise ValueError("No hay revistas que coincidan con los filtros aplicados")
            issns_norm = list({
                i.replace("-", "")
                for r in revistas
                for i in (r.get("issn_print") or "", r.get("eissn") or "")
                if i
            })
            publindex_map = uow.query.obtener_publindex_batch(issns_norm)

        filas = []
        for r in revistas:
            metrica = r.get("ultima_metrica") or {}
            ip = (r.get("issn_print") or "").replace("-", "")
            ei = (r.get("eissn") or "").replace("-", "")
            clasif = publindex_map.get(ip) or publindex_map.get(ei)
            fila = {
                "Título": r.get("titulo"),
                "ISSN Print": r.get("issn_print"),
                "eISSN": r.get("eissn"),
                "Tipo": r.get("tipo"),
                "País": r.get("pais"),
                "Editorial": r.get("editorial"),
                "Open Access": r.get("open_access"),
                "Open Access Efectivo": r.get("open_access_efectivo"),
                "Cuartil": metrica.get("cuartil"),
                "SJR": metrica.get("sjr"),
                "Año Métrica": metrica.get("anio"),
                "APC (USD)": r.get("apc_display"),
                "Moneda Original": r.get("apc_moneda"),
                "Precio Original": r.get("apc_precio_original"),
                "Publindex": clasif,
            }
            if r.get("coincidencias") is not None:
                fila["Coincidencias de Áreas"] = r.get("coincidencias")
            filas.append(fila)

        df = pd.DataFrame(filas)
        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Revistas")
        output.seek(0)
        return output


class ObtenerRevistaPorIssnUseCase:
    def __init__(self, uow_factory: UnitOfWorkFactory):
        self._uow_factory = uow_factory

    def execute(self, issn_raw: str, anio: Optional[int] = None) -> Optional[dict]:
        issn = IssnNormalizer.normalize(issn_raw)
        with self._uow_factory() as uow:
            return uow.query.find_completa(issn, anio=anio)


class BuscarRevistasPorNombreUseCase:
    def __init__(self, uow_factory: UnitOfWorkFactory):
        self._uow_factory = uow_factory

    def execute(self, q: str, limit: int = 20) -> dict:
        with self._uow_factory() as uow:
            resultados = uow.query.buscar_por_nombre(q, limit=limit)
        return {"total": len(resultados), "resultados": resultados}


class ListarPaisesUseCase:
    def __init__(self, uow_factory: UnitOfWorkFactory):
        self._uow_factory = uow_factory

    def execute(self) -> dict:
        with self._uow_factory() as uow:
            return {"paises": uow.query.listar_paises()}


class ListarTiposUseCase:
    def __init__(self, uow_factory: UnitOfWorkFactory):
        self._uow_factory = uow_factory

    def execute(self) -> dict:
        with self._uow_factory() as uow:
            return {"tipos": uow.query.listar_tipos()}


class ListarQsBroadAreasUseCase:
    def __init__(self, uow_factory: UnitOfWorkFactory):
        self._uow_factory = uow_factory

    def execute(self) -> dict:
        with self._uow_factory() as uow:
            return {"qs_broad_areas": uow.query.listar_qs_broad_areas()}


class ListarQsSubjectAreasUseCase:
    def __init__(self, uow_factory: UnitOfWorkFactory):
        self._uow_factory = uow_factory

    def execute(self, broad_id: Optional[int] = None) -> dict:
        with self._uow_factory() as uow:
            return {"qs_subject_areas": uow.query.listar_qs_subject_areas(broad_id=broad_id)}


class ListarAsjcCodesUseCase:
    def __init__(self, uow_factory: UnitOfWorkFactory):
        self._uow_factory = uow_factory

    def execute(self, qs_subject_id: Optional[int] = None) -> dict:
        with self._uow_factory() as uow:
            return {"asjc_codes": uow.query.listar_asjc_codes(qs_subject_id=qs_subject_id)}


class ListarFrecuenciasUseCase:
    def __init__(self, uow_factory: UnitOfWorkFactory):
        self._uow_factory = uow_factory

    def execute(self) -> dict:
        with self._uow_factory() as uow:
            return {"frecuencias": uow.query.listar_frecuencias()}


class ContarPorFrecuenciaUseCase:
    _cache: dict = {}   # compartido entre instancias (stateless use case)
    _TTL = 60           # segundos

    def __init__(self, uow_factory: UnitOfWorkFactory):
        self._uow_factory = uow_factory

    @staticmethod
    def _cache_key(filtros: FiltrosRevista) -> str:
        data = {
            "qs_broad_ids": filtros.qs_broad_ids,
            "qs_subject_ids": filtros.qs_subject_ids,
            "asjc_codes": filtros.asjc_codes,
            "open_access": filtros.open_access,
            "tipo": filtros.tipo,
            "cobertura_desde": filtros.cobertura_desde,
            "cobertura_hasta": filtros.cobertura_hasta,
            "apc_min": filtros.apc_min,
            "apc_max": filtros.apc_max,
            "pais": filtros.pais,
            "cuartiles": filtros.cuartiles,
            "editorial": filtros.editorial,
            "publindex_clasificaciones": filtros.publindex_clasificaciones,
        }
        raw = json.dumps(data, sort_keys=True, default=str)
        return hashlib.md5(raw.encode()).hexdigest()

    def execute(self, filtros: FiltrosRevista) -> dict:
        key = self._cache_key(filtros)
        cached = self._cache.get(key)
        if cached and time.monotonic() - cached["ts"] < self._TTL:
            return cached["data"]

        with self._uow_factory() as uow:
            result = {"conteos": uow.query.contar_por_frecuencia(filtros)}

        self._cache[key] = {"data": result, "ts": time.monotonic()}

        # evitar crecimiento ilimitado: descarta las 100 entradas más viejas
        if len(self._cache) > 500:
            oldest = sorted(self._cache.items(), key=lambda x: x[1]["ts"])
            for k, _ in oldest[:100]:
                del self._cache[k]

        return result


class ListarCuartilesUseCase:
    def __init__(self, uow_factory: UnitOfWorkFactory):
        self._uow_factory = uow_factory

    def execute(self) -> dict:
        with self._uow_factory() as uow:
            return {"cuartiles": uow.query.listar_cuartiles()}


class ListarEditorialesUseCase:
    def __init__(self, uow_factory: UnitOfWorkFactory):
        self._uow_factory = uow_factory

    def execute(self, q: Optional[str] = None, limit: int = 20) -> dict:
        with self._uow_factory() as uow:
            return {"editoriales": uow.query.listar_editoriales(q=q, limit=limit)}


class ProyectarCuartilesUseCase:
    """
    Recibe CSV. Para filas con ano=2026 proyecta cuartil consultando SCImago 2025.
    Resuelve N+1: usa get_cuartiles_batch (una sola query para todos los ISSNs).
    """

    ANIO_OBJETIVO = 2026
    ANIO_FUENTE = 2025

    def __init__(self, uow_factory: UnitOfWorkFactory):
        self._uow_factory = uow_factory

    def execute(self, contenido_csv: bytes) -> io.BytesIO:
        df = pd.read_csv(io.BytesIO(contenido_csv), encoding="utf-8-sig")

        issns_objetivo = []
        for _, row in df.iterrows():
            ano_val = self._safe_int(row.get("ano"))
            issn_val = row.get("issn")
            issn_raw = str(issn_val).strip() if pd.notna(issn_val) else ""
            if ano_val == self.ANIO_OBJETIVO and issn_raw:
                issns_objetivo.append(IssnNormalizer.normalize(issn_raw))

        mapa_cuartiles = {}
        if issns_objetivo:
            with self._uow_factory() as uow:
                mapa_cuartiles = uow.query.get_cuartiles_batch(issns_objetivo, self.ANIO_FUENTE)

        def resolver(row):
            ano_val = self._safe_int(row.get("ano"))
            if ano_val != self.ANIO_OBJETIVO:
                return None
            issn_val = row.get("issn")
            issn_raw = str(issn_val).strip() if pd.notna(issn_val) else ""
            if not issn_raw:
                return None
            normalizado = IssnNormalizer.normalize(issn_raw)
            return mapa_cuartiles.get(normalizado.limpio) or mapa_cuartiles.get(normalizado.con_guion)

        df["proyectada"] = df.apply(resolver, axis=1)

        df["ano"] = df["ano"].apply(
            lambda x: str(int(float(x))) if pd.notna(x) and str(x).strip() != "" else ""
        )
        output = io.BytesIO()
        df.to_csv(output, index=False, encoding="utf-8-sig")
        output.seek(0)
        return output

    @staticmethod
    def _safe_int(value) -> Optional[int]:
        try:
            return int(float(str(value).strip()))
        except (TypeError, ValueError):
            return None
