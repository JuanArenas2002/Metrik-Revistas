import logging
import os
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

    def run_etl(self):
        # traer lista de revistas donde publican autores de la USB
        sources = self.external_source.fetch_journals(self.ror_id)
        if not sources:
            logger.info("No se encontraron revistas")
            return

        guardadas = 0
        errores = 0

        for i, source in enumerate(sources):
            journal_id = source.get("id")
            issn_l = source.get("issn_l")

            if not journal_id:
                continue

            try:
                # si ya existe en bd la saltamos
                if issn_l and self.journal_repo.find_by_issn(issn_l):
                    continue

                details = self.external_source.fetch_metrics(journal_id)
                if not details:
                    errores += 1
                    continue

                saved = self.journal_repo.save(details)
                if saved:
                    guardadas += 1
                    logger.info(f"({i+1}/{len(sources)}) {details.get('display_name')}")
                else:
                    errores += 1

            except Exception as e:
                logger.error(f"Error en {journal_id}: {e}")
                errores += 1

        logger.info(f"Listo - guardadas: {guardadas}, errores: {errores}")

        self.journal_repo.registrar_log(
            fuente="OPENALEX",
            query=self.ror_id,
            estado="exitoso" if errores == 0 else "parcial",
            registros=guardadas,
            mensaje=f"guardadas: {guardadas}, errores: {errores}"
        )