import logging
import os
from dotenv import load_dotenv
from adapters.outbound.external_sources.openalex_adapter import OpenAlexAdapter
from adapters.outbound.database.postgresql_adapter import PostgreSQLJournalRepository
from application.etl_orchestrator import ETLOrchestrator

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")

if __name__ == "__main__":
    openalex = OpenAlexAdapter()
    repo = PostgreSQLJournalRepository()
    repo.conectar()

    etl = ETLOrchestrator(openalex, repo)
    etl.run_etl()

    repo.desconectar()