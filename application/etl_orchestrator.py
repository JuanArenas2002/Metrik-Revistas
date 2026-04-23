import logging
import os
import sys
from dotenv import load_dotenv
from domain.repositories.external_source_service import ExternalSourceService
from domain.repositories.journal_repository import JournalRepository

load_dotenv()
logger = logging.getLogger(__name__)


class ETLOrchestrator:

    def __init__(self, external_source: ExternalSourceService, journal_repo: JournalRepository):
        self.external_source = external_source
        self.journal_repo = journal_repo
        self.ror_id = os.getenv("ROR_ID")

    def _procesar_openalex(self, i, source):
        journal_id = source.get("id")
        issn_l = source.get("issn_l")

        if not journal_id:
            return None

        if issn_l and self.journal_repo.find_by_issn(issn_l):
            return None

        details = self.external_source.fetch_metrics(journal_id)
        if not details:
            return False

        saved = self.journal_repo.save(details)
        if saved:
            logger.info(f"({i+1}) {details.get('display_name')}")
            return True
        return False

    def run_etl(self):
        sources = self.external_source.fetch_journals(self.ror_id)
        if not sources:
            logger.info("No se encontraron revistas en openalex")
            return

        guardadas = 0
        errores = 0

        for i, source in enumerate(sources):
            resultado = None
            try:
                resultado = self._procesar_openalex(i, source)
            except Exception:
                exc = sys.exc_info()[1]
                logger.error(f"Error en {source.get('id')}: {exc}")
                errores += 1
                continue

            if resultado is True:
                guardadas += 1
            elif resultado is False:
                errores += 1

        logger.info(f"Listo - guardadas: {guardadas}, errores: {errores}")

        self.journal_repo.registrar_log(
            fuente="OPENALEX",
            query=self.ror_id,
            estado="exitoso" if errores == 0 else "parcial",
            registros=guardadas,
            mensaje=f"guardadas: {guardadas}, errores: {errores}"
        )

    def _procesar_scopus(self, i, source, total):
        issn = source.get("issn")
        if not issn:
            return None

        details = self.external_source.fetch_metrics(issn)
        if not details or not details.get("source_id"):
            return False

        saved = self.journal_repo.save_scopus(details)
        if saved:
            logger.info(f"({i+1}/{total}) {details.get('titulo')}")
            return True
        return False

    def run_etl_scopus(self):
        sources = self.external_source.fetch_journals()
        if not sources:
            logger.info("No se encontraron revistas en Scopus")
            return

        guardadas = 0
        errores = 0
        total = len(sources)

        for i, source in enumerate(sources):
            resultado = None
            try:
                resultado = self._procesar_scopus(i, source, total)
            except Exception:
                exc = sys.exc_info()[1]
                logger.error(f"Error en {source.get('issn')}: {exc}")
                errores += 1
                continue

            if resultado is True:
                guardadas += 1
            elif resultado is False:
                errores += 1

        logger.info(f"Scopus listo - guardadas: {guardadas}, errores: {errores}")

        self.journal_repo.registrar_log(
            fuente="SCOPUS",
            query=str(self.external_source.affiliation_ids),
            estado="exitoso" if errores == 0 else "parcial",
            registros=guardadas,
            mensaje=f"guardadas: {guardadas}, errores: {errores}"
        )

    def _procesar_scimago(self, i, row, total, anio):

        datos = self.external_source.parsear_revista(row, anio)

        if not datos.get("source_id"):
            return False

        saved = self.journal_repo.save_scimago(datos)
        if not saved:
            return False

        guardado_anual = self.journal_repo.save_scimago_anual(datos)
        if guardado_anual:
            logger.info(f"({i+1}/{total}) {datos.get('titulo')}")
            return True

        return False

    def run_etl_scimago(self):
        total_guardadas = 0
        total_errores = 0

        for anio in range(2020, 2026):
            rows = self.external_source.fetch_journals(anio)
            if not rows:
                logger.info(f"No se encontraron revistas en el CSV de SCImago {anio}")
                continue

            guardadas = 0
            errores = 0
            total = len(rows)

            logger.info(f"Procesando {total} filas del CSV {anio}")

            for i, row in enumerate(rows):
                resultado = None
                try:
                    resultado = self._procesar_scimago(i, row, total, anio)
                except Exception:
                    exc = sys.exc_info()[1]
                    logger.error(f"Error en fila {i} ({anio}): {exc}")
                    errores += 1
                    continue

                if resultado is True:
                    guardadas += 1
                elif resultado is False:
                    errores += 1

            logger.info(f"SCImago {anio} listo - guardadas: {guardadas}, errores: {errores}")
            total_guardadas += guardadas
            total_errores += errores

        self.journal_repo.registrar_log(
            fuente="SCIMAGO",
            query="CSV_2020-2025",
            estado="exitoso" if total_errores == 0 else "parcial",
            registros=total_guardadas,
            mensaje=f"guardadas: {total_guardadas}, errores: {total_errores}"
        )