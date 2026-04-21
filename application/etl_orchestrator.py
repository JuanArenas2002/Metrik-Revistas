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

    def _procesar_scimago_por_source_id(self, i, source_id, total):
        details = self.external_source.fetch_metrics(source_id)
        if not details or not details.get("source_id"):
            return False

        # obtener issn de scopus_records
        scopus_data = self.journal_repo.get_scopus_by_source_id(source_id)
        if scopus_data:
            details["issn"] = scopus_data.get("issn") or scopus_data.get("eissn")

        saved = self.journal_repo.save_scimago(details)
        if saved:
            logger.info(f"({i+1}/{total}) {details.get('titulo')}")
            return True
        return False

    def _procesar_scimago_por_issn(self, i, item, total):
        issns = item.get("issns") or []
        issn_l = item.get("issn_l")
        todos = list(set([issn_l] + issns)) if issn_l else issns

        for issn in todos:
            if not issn:
                continue
            details = self.external_source.fetch_metrics_by_issn(issn)
            if details and details.get("source_id"):
                details["issn"] = issn_l or issn
                saved = self.journal_repo.save_scimago(details)
                if saved:
                    logger.info(f"({i+1}/{total}) {details.get('titulo')} [{issn}]")
                    return True

        return False

    def run_etl_scimago(self):
        guardadas = 0
        errores = 0

        # paso 1: revistas que estan en scopus (buscar por source_id)
        source_ids = self.journal_repo.get_scopus_source_ids()
        logger.info(f"Buscando {len(source_ids)} revistas en SCImago por source_id")

        for i, source_id in enumerate(source_ids):
            resultado = None
            try:
                resultado = self._procesar_scimago_por_source_id(i, source_id, len(source_ids))
            except Exception:
                exc = sys.exc_info()[1]
                logger.error(f"Error en source_id {source_id}: {exc}")
                errores += 1
                continue

            if resultado is True:
                guardadas += 1
            elif resultado is False:
                errores += 1

        # paso 2: revistas que no estan en scopus (buscar por issn)
        issns_sin_scopus = self.journal_repo.get_openalex_issns_sin_scopus()
        logger.info(f"Buscando {len(issns_sin_scopus)} revistas en SCImago por ISSN")

        for i, item in enumerate(issns_sin_scopus):
            resultado = None
            try:
                resultado = self._procesar_scimago_por_issn(i, item, len(issns_sin_scopus))
            except Exception:
                exc = sys.exc_info()[1]
                logger.error(f"Error en issn {item.get('issn_l')}: {exc}")
                errores += 1
                continue

            if resultado is True:
                guardadas += 1
            elif resultado is False:
                errores += 1

        # cerrar el driver de selenium
        if hasattr(self.external_source, '_cerrar_driver'):
            self.external_source._cerrar_driver()

        logger.info(f"SCImago listo - guardadas: {guardadas}, errores: {errores}")

        self.journal_repo.registrar_log(
            fuente="SCIMAGO",
            query="source_id + issn",
            estado="exitoso" if errores == 0 else "parcial",
            registros=guardadas,
            mensaje=f"guardadas: {guardadas}, errores: {errores}"
        )