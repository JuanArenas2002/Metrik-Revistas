"""
Entrypoint CLI. Ejecuta el ETL inicial de OpenAlex usando los use cases del dominio.

Uso:
    python main.py
"""
import logging

from dotenv import load_dotenv

from adapters.outbound.database.postgresql_unit_of_work import PostgreSQLUnitOfWorkFactory
from adapters.outbound.external_sources.openalex_adapter import OpenAlexAdapter
from domain.use_cases import EtlOpenAlexUseCase

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")
logger = logging.getLogger(__name__)


def main() -> None:
    uow_factory = PostgreSQLUnitOfWorkFactory()
    source = OpenAlexAdapter()
    use_case = EtlOpenAlexUseCase(uow_factory, source)
    resultado = use_case.execute()
    logger.info(f"ETL OpenAlex finalizado: {resultado.as_dict()}")


if __name__ == "__main__":
    main()
