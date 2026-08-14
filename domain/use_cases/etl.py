"""Use cases de ETL. Cada record es atomico (UoW por iteracion)."""
import logging
import sys
from dataclasses import dataclass, field
from typing import Optional

from domain.entities import LogExtraccion
from domain.repositories import ExternalSourceService, UnitOfWorkFactory

logger = logging.getLogger(__name__)


@dataclass
class ResultadoEtl:
    guardadas: int = 0
    errores: int = 0
    no_encontradas: int = 0
    issns_no_encontrados: list = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "guardadas": self.guardadas,
            "errores": self.errores,
            "no_encontradas": self.no_encontradas,
            "issns_no_encontrados": self.issns_no_encontrados,
        }


class _BaseEtl:
    def __init__(self, uow_factory: UnitOfWorkFactory, source: ExternalSourceService):
        self._uow_factory = uow_factory
        self._source = source

    def _registrar(self, fuente: str, query: str, resultado: ResultadoEtl, mensaje: str) -> None:
        try:
            with self._uow_factory() as uow:
                uow.logs.registrar(LogExtraccion(
                    fuente=fuente,
                    query=query,
                    estado="exitoso" if resultado.errores == 0 else "parcial",
                    registros=resultado.guardadas,
                    mensaje=mensaje,
                ))
        except Exception as err:
            logger.error(f"no se pudo registrar log {fuente}: {err}")


class EtlOpenAlexUseCase(_BaseEtl):
    """ETL inicial: solo nuevas revistas (deduplica por ISSN)."""

    def execute(self) -> ResultadoEtl:
        sources = self._source.fetch_journals()
        if not sources:
            logger.info("No se encontraron revistas en openalex")
            return ResultadoEtl()

        resultado = ResultadoEtl()
        total = len(sources)
        for i, source in enumerate(sources):
            try:
                if self._procesar_record(i, source, total):
                    resultado.guardadas += 1
            except Exception:
                resultado.errores += 1
                logger.error(f"Error en {source.get('id')}: {sys.exc_info()[1]}")

        logger.info(f"Listo - guardadas: {resultado.guardadas}, errores: {resultado.errores}")
        self._registrar(
            "OPENALEX", "all", resultado,
            f"guardadas: {resultado.guardadas}, errores: {resultado.errores}",
        )
        return resultado

    def _procesar_record(self, i: int, source: dict, total: int) -> bool:
        journal_id = source.get("id")
        issn_l = source.get("issn_l")
        if not journal_id:
            return False
        with self._uow_factory() as uow:
            if issn_l and uow.openalex.find_by_issn(issn_l):
                return False
            details = self._source.fetch_metrics(journal_id)
            if not details:
                raise RuntimeError(f"sin detalles para {journal_id}")
            saved = uow.openalex.save(details)
            if not saved:
                raise RuntimeError(f"save openalex fallido para {journal_id}")
            logger.info(f"({i+1}) {details.get('display_name')}")
        return True


class EtlOpenAlexActualizarUseCase(_BaseEtl):
    """Actualiza records existentes en OpenAlex y agrega nuevos."""

    def execute(self) -> ResultadoEtl:
        sources = self._source.fetch_journals()
        if not sources:
            logger.info("No se encontraron revistas en OpenAlex")
            return ResultadoEtl()

        resultado = ResultadoEtl()
        total = len(sources)
        logger.info(f"Iniciando actualizacion OpenAlex para {total} revistas")
        for i, source in enumerate(sources):
            try:
                if self._procesar(i, source, total):
                    resultado.guardadas += 1
            except Exception:
                resultado.errores += 1
                logger.error(f"Error en {source.get('id')}: {sys.exc_info()[1]}")

        logger.info(f"Actualizacion OpenAlex listo - guardadas: {resultado.guardadas}, errores: {resultado.errores}")
        self._registrar(
            "OPENALEX_ACTUALIZACION", "all", resultado,
            f"guardadas: {resultado.guardadas}, errores: {resultado.errores}",
        )
        return resultado

    def _procesar(self, i: int, source: dict, total: int) -> bool:
        journal_id = source.get("id")
        if not journal_id:
            return False
        details = self._source.fetch_metrics(journal_id)
        if not details:
            raise RuntimeError(f"sin detalles {journal_id}")
        with self._uow_factory() as uow:
            saved = uow.openalex.save(details)
            if not saved:
                raise RuntimeError(f"save openalex fallido {journal_id}")
            logger.info(f"({i+1}/{total}) {details.get('display_name')}")
        return True


class EtlScopusUseCase(_BaseEtl):
    def execute(self) -> ResultadoEtl:
        sources = self._source.fetch_journals()
        if not sources:
            logger.info("No se encontraron revistas en Scopus")
            return ResultadoEtl()

        resultado = ResultadoEtl()
        total = len(sources)
        for i, source in enumerate(sources):
            try:
                if self._procesar(i, source, total):
                    resultado.guardadas += 1
            except Exception:
                resultado.errores += 1
                logger.error(f"Error en {source.get('issn')}: {sys.exc_info()[1]}")

        logger.info(f"Scopus listo - guardadas: {resultado.guardadas}, errores: {resultado.errores}")
        query = str(getattr(self._source, "affiliation_ids", "scopus"))
        self._registrar(
            "SCOPUS", query, resultado,
            f"guardadas: {resultado.guardadas}, errores: {resultado.errores}",
        )
        return resultado

    def _procesar(self, i: int, source: dict, total: int) -> bool:
        issn = source.get("issn")
        if not issn:
            return False
        details = self._source.fetch_metrics(issn)
        if not details or not details.get("source_id"):
            raise RuntimeError(f"sin detalles scopus {issn}")
        with self._uow_factory() as uow:
            saved = uow.scopus.save(details)
            if not saved:
                raise RuntimeError(f"save scopus fallido {issn}")
            logger.info(f"({i+1}/{total}) {details.get('titulo')}")
        return True


class EtlScimagoUseCase(_BaseEtl):
    """SCImago: save record + save anual son atomicos (mismo UoW)."""

    ANIOS = range(2018, 2026)

    def execute(self) -> ResultadoEtl:
        total_resultado = ResultadoEtl()
        for anio in self.ANIOS:
            rows = self._source.fetch_journals(anio)
            if not rows:
                logger.info(f"No se encontraron revistas en el CSV de SCImago {anio}")
                continue

            resultado_anio = ResultadoEtl()
            total = len(rows)
            logger.info(f"Procesando {total} filas del CSV {anio}")
            for i, row in enumerate(rows):
                try:
                    if self._procesar(i, row, total, anio):
                        resultado_anio.guardadas += 1
                except Exception:
                    resultado_anio.errores += 1
                    logger.error(f"Error en fila {i} ({anio}): {sys.exc_info()[1]}")

            logger.info(f"SCImago {anio} listo - guardadas: {resultado_anio.guardadas}, errores: {resultado_anio.errores}")
            total_resultado.guardadas += resultado_anio.guardadas
            total_resultado.errores += resultado_anio.errores

        self._registrar(
            "SCIMAGO", "CSV_2018-2025", total_resultado,
            f"guardadas: {total_resultado.guardadas}, errores: {total_resultado.errores}",
        )
        return total_resultado

    def execute_single_year(self, anio: int) -> ResultadoEtl:
        """Procesa solo el CSV del año indicado (para carga manual de archivos)."""
        rows = self._source.fetch_journals(anio)
        if not rows:
            logger.info(f"No se encontraron revistas en el CSV de SCImago {anio}")
            return ResultadoEtl()

        resultado = ResultadoEtl()
        total = len(rows)
        logger.info(f"Procesando {total} filas del CSV {anio}")
        for i, row in enumerate(rows):
            try:
                if self._procesar(i, row, total, anio):
                    resultado.guardadas += 1
            except Exception:
                resultado.errores += 1
                logger.error(f"Error en fila {i} ({anio}): {sys.exc_info()[1]}")

        logger.info(f"SCImago {anio} listo - guardadas: {resultado.guardadas}, errores: {resultado.errores}")
        self._registrar(
            "SCIMAGO", f"CSV_{anio}", resultado,
            f"guardadas: {resultado.guardadas}, errores: {resultado.errores}",
        )
        return resultado

    def _procesar(self, i: int, row, total: int, anio: int) -> bool:
        datos = self._source.parsear_revista(row, anio)
        if not datos.get("source_id"):
            return False
        with self._uow_factory() as uow:
            if not uow.scimago.save_scimago(datos):
                raise RuntimeError(f"save scimago fallido fila {i}")
            if not uow.scimago.save_anual(datos):
                raise RuntimeError(f"save scimago anual fallido fila {i}")
            logger.info(f"({i+1}/{total}) {datos.get('titulo')}")
        return True


class EtlScimagoScraperUseCase(_BaseEtl):
    """Scraping directo de scimagojr.com por ISSN(s)."""

    def execute(self, issns: list) -> dict:
        resultado = ResultadoEtl()
        scrapeados = self._source.scrapear_issns(issns)

        issns_encontrados = set()
        for datos in scrapeados:
            metricas = datos.pop("metricas", [])
            issn_buscado = datos.pop("issn_buscado", None)
            if issn_buscado:
                issns_encontrados.add(str(issn_buscado).replace("-", ""))

            if not datos.get("source_id"):
                resultado.errores += 1
                continue

            try:
                with self._uow_factory() as uow:
                    if not uow.scimago.save_scimago(datos):
                        raise RuntimeError("save scimago fallido")
                    for metrica in metricas:
                        metrica["source_id"] = datos["source_id"]
                        if not uow.scimago.save_anual(metrica):
                            raise RuntimeError(f"save anual fallido {metrica.get('anio')}")
                logger.info(f"Guardado: {datos.get('titulo')} - {len(metricas)} años")
                resultado.guardadas += 1
            except Exception:
                resultado.errores += 1
                logger.error(f"Error scimago scraper {datos.get('source_id')}: {sys.exc_info()[1]}")

        issns_norm = [str(i).replace("-", "") for i in issns]
        resultado.issns_no_encontrados = [i for i in issns_norm if i not in issns_encontrados]
        resultado.no_encontradas = len(resultado.issns_no_encontrados)
        query = ",".join(issns[:10]) + ("..." if len(issns) > 10 else "")
        self._registrar(
            "SCIMAGO_SCRAPER", query, resultado,
            f"guardadas: {resultado.guardadas}, errores: {resultado.errores}, no_encontradas: {resultado.no_encontradas}",
        )
        return resultado.as_dict()


class EtlScopusExcelUseCase(_BaseEtl):
    """Excel Scopus: save + save_coverage atomicos por fila."""

    def execute(self) -> ResultadoEtl:
        rows = self._source.fetch_journals()
        if not rows:
            logger.info("No se encontraron revistas en el Excel de Scopus")
            return ResultadoEtl()

        resultado = ResultadoEtl()
        total = len(rows)
        logger.info(f"Procesando {total} filas del Excel de Scopus")
        for i, row in enumerate(rows):
            try:
                if self._procesar(i, row, total):
                    resultado.guardadas += 1
            except Exception:
                resultado.errores += 1
                logger.error(f"Error en fila {i}: {sys.exc_info()[1]}")

        logger.info(f"Scopus Excel listo - guardadas: {resultado.guardadas}, errores: {resultado.errores}")
        self._registrar(
            "SCOPUS_EXCEL", getattr(self._source, "_filename", None) or "scopus.xlsx", resultado,
            f"guardadas: {resultado.guardadas}, errores: {resultado.errores}",
        )
        return resultado

    def _procesar(self, i: int, row, total: int) -> bool:
        datos = self._source.parsear_revista(row)
        if not datos.get("source_id"):
            return False
        with self._uow_factory() as uow:
            if not uow.scopus.save_excel(datos):
                raise RuntimeError(f"save_excel fallido {datos.get('source_id')}")
            uow.scopus.save_coverage(datos.get("source_id"), datos.get("coverage"))
            logger.info(f"({i+1}/{total}) {datos.get('titulo')}")
        return True


class EtlLatindexUseCase(_BaseEtl):
    """Latindex (scraping por ISSN). Toma ISSNs faltantes en latindex que existen en scopus excel."""

    def execute(self) -> ResultadoEtl:
        with self._uow_factory() as uow:
            pares = uow.scopus.listar_issns_pendientes_latindex()
        if not pares:
            logger.info("No se encontraron ISSNs en scopus_excelMar")
            return ResultadoEtl()

        resultado = ResultadoEtl()
        total = len(pares)
        logger.info(f"Iniciando ETL Latindex para {total} ISSNs")
        for i, par in enumerate(pares):
            try:
                outcome = self._procesar(i, par, total)
                if outcome is True:
                    resultado.guardadas += 1
                elif outcome is None:
                    resultado.no_encontradas += 1
            except Exception:
                resultado.errores += 1
                logger.error(f"Error en par {par}: {sys.exc_info()[1]}")

        logger.info(f"Latindex listo - guardadas: {resultado.guardadas}, no encontradas: {resultado.no_encontradas}, errores: {resultado.errores}")
        self._registrar(
            "LATINDEX", "scopus_excelMar", resultado,
            f"guardadas: {resultado.guardadas}, no encontradas: {resultado.no_encontradas}, errores: {resultado.errores}",
        )
        return resultado

    def _procesar(self, i: int, par, total: int):
        issn, eissn = par
        datos = {}
        if issn:
            datos = self._source.fetch_metrics(issn) or {}
        if not datos and eissn:
            datos = self._source.fetch_metrics(eissn) or {}
        if not datos:
            return None
        with self._uow_factory() as uow:
            if not uow.latindex.save(datos):
                raise RuntimeError("save latindex fallido")
            logger.info(f"({i+1}/{total}) {datos.get('titulo')}")
        return True


class EtlLatindexExcelUseCase(_BaseEtl):
    def execute(self) -> ResultadoEtl:
        rows = self._source.fetch_journals()
        if not rows:
            logger.info("No se encontraron revistas en el Excel de Latindex")
            return ResultadoEtl()

        resultado = ResultadoEtl()
        total = len(rows)
        logger.info(f"Procesando {total} filas del Excel de Latindex")
        for i, row in enumerate(rows):
            try:
                if self._procesar(i, row, total):
                    resultado.guardadas += 1
            except Exception:
                resultado.errores += 1
                logger.error(f"Error en fila {i}: {sys.exc_info()[1]}")

        logger.info(f"Latindex Excel listo - guardadas: {resultado.guardadas}, errores: {resultado.errores}")
        self._registrar(
            "LATINDEX_EXCEL", "latindex_completo.xlsx", resultado,
            f"guardadas: {resultado.guardadas}, errores: {resultado.errores}",
        )
        return resultado

    def _procesar(self, i: int, row, total: int) -> bool:
        datos = self._source.parsear_revista(row)
        if not datos.get("issn_busqueda"):
            if not datos.get("folio"):
                return False
            datos["issn_busqueda"] = f"FOLIO-{datos.get('folio')}"
        with self._uow_factory() as uow:
            if not uow.latindex.save(datos):
                raise RuntimeError("save latindex fallido")
            logger.info(f"({i+1}/{total}) {datos.get('titulo')}")
        return True


class EtlIssnPortalUseCase(_BaseEtl):
    """Portal ISSN: solo ISSNs no presentes en issn_portal_records aun."""

    def execute(self) -> ResultadoEtl:
        with self._uow_factory() as uow:
            issns = uow.issn_portal.listar_issns_sin_portal()
        if not issns:
            logger.info("No se encontraron ISSNs pendientes para portal ISSN")
            return ResultadoEtl()

        resultado = ResultadoEtl()
        total = len(issns)
        logger.info(f"Iniciando ETL portal ISSN para {total} ISSNs")
        for i, issn in enumerate(issns):
            try:
                outcome = self._procesar(i, issn, total)
                if outcome is True:
                    resultado.guardadas += 1
                elif outcome is None:
                    resultado.no_encontradas += 1
            except Exception:
                resultado.errores += 1
                logger.error(f"Error en ISSN {issn}: {sys.exc_info()[1]}")

        logger.info(f"Portal ISSN listo - guardadas: {resultado.guardadas}, no encontradas: {resultado.no_encontradas}, errores: {resultado.errores}")
        self._registrar(
            "ISSN_PORTAL", "todos_issns", resultado,
            f"guardadas: {resultado.guardadas}, no encontradas: {resultado.no_encontradas}, errores: {resultado.errores}",
        )
        return resultado

    def _procesar(self, i: int, issn: str, total: int):
        datos = self._source.fetch_metrics(issn)
        if not datos:
            return None
        with self._uow_factory() as uow:
            if not uow.issn_portal.save(datos):
                raise RuntimeError(f"save issn_portal fallido {issn}")
            logger.info(f"({i+1}/{total}) {datos.get('titulo')}")
        return True


class EtlIssnPortalActualizarUseCase(_BaseEtl):
    def execute(self) -> ResultadoEtl:
        with self._uow_factory() as uow:
            issns = uow.issn_portal.listar_issns_sin_portal()
        if not issns:
            logger.info("No se encontraron ISSNs para actualizar en portal ISSN")
            return ResultadoEtl()

        resultado = ResultadoEtl()
        total = len(issns)
        logger.info(f"Iniciando actualizacion portal ISSN para {total} ISSNs")
        for i, issn in enumerate(issns):
            try:
                outcome = self._procesar(i, issn, total)
                if outcome is True:
                    resultado.guardadas += 1
                elif outcome is None:
                    resultado.no_encontradas += 1
            except Exception:
                resultado.errores += 1
                logger.error(f"Error en ISSN {issn}: {sys.exc_info()[1]}")

        logger.info(f"Actualizacion portal ISSN listo - guardadas: {resultado.guardadas}, no encontradas: {resultado.no_encontradas}, errores: {resultado.errores}")
        self._registrar(
            "ISSN_PORTAL_ACTUALIZACION", "todos_issns", resultado,
            f"guardadas: {resultado.guardadas}, no encontradas: {resultado.no_encontradas}, errores: {resultado.errores}",
        )
        return resultado

    def _procesar(self, i: int, issn: str, total: int):
        datos = self._source.fetch_metrics(issn)
        if not datos:
            return None
        with self._uow_factory() as uow:
            if not uow.issn_portal.save(datos):
                raise RuntimeError(f"save issn_portal fallido {issn}")
            logger.info(f"({i+1}/{total}) {datos.get('titulo')}")
        return True


class EtlDoajUseCase(_BaseEtl):
    def execute(self) -> ResultadoEtl:
        rows = self._source.fetch_journals()
        if not rows:
            logger.info("No se encontraron revistas en DOAJ")
            return ResultadoEtl()

        resultado = ResultadoEtl()
        total = len(rows)
        logger.info(f"Procesando {total} revistas de DOAJ")
        for i, row in enumerate(rows):
            try:
                if self._procesar(i, row, total):
                    resultado.guardadas += 1
            except Exception:
                resultado.errores += 1
                logger.error(f"Error en fila {i}: {sys.exc_info()[1]}")

        logger.info(f"DOAJ listo - guardadas: {resultado.guardadas}, errores: {resultado.errores}")
        self._registrar(
            "DOAJ", "all", resultado,
            f"guardadas: {resultado.guardadas}, errores: {resultado.errores}",
        )
        return resultado

    def _procesar(self, i: int, row, total: int) -> bool:
        datos = self._source.parsear_revista(row)
        if not datos.get("doaj_id"):
            if i < 3:
                logger.error(f"doaj_id vacio en fila {i}: {datos}")
            return False
        with self._uow_factory() as uow:
            if not uow.doaj.save(datos):
                raise RuntimeError(f"save doaj fallido {datos.get('doaj_id')}")
            logger.info(f"({i+1}/{total}) {datos.get('titulo')}")
        return True
