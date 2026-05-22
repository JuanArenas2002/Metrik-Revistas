"""Puerto: Unit of Work para transacciones all-or-nothing."""
from abc import ABC, abstractmethod
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from domain.repositories.doaj_repository import DoajRepository
    from domain.repositories.issn_portal_repository import IssnPortalRepository
    from domain.repositories.latindex_repository import LatindexRepository
    from domain.repositories.log_repository import LogRepository
    from domain.repositories.openalex_repository import OpenAlexRepository
    from domain.repositories.revista_query_repository import RevistaQueryRepository
    from domain.repositories.scimago_repository import ScimagoRepository
    from domain.repositories.scopus_repository import ScopusRepository


class UnitOfWork(ABC):
    """
    Contexto transaccional. Todo lo que se haga dentro de `with uow:`
    se confirma al salir limpio o se revierte si hay excepcion.

    Uso:
        with uow_factory() as uow:
            uow.scimago.save(rev)
            uow.scimago.save_anual(metrica)
            uow.logs.registrar(...)
        # commit automatico aqui si todo OK; rollback si hubo excepcion
    """

    # repositorios expuestos como propiedades concretas en la implementacion
    openalex: "OpenAlexRepository"
    scopus: "ScopusRepository"
    scimago: "ScimagoRepository"
    latindex: "LatindexRepository"
    doaj: "DoajRepository"
    issn_portal: "IssnPortalRepository"
    logs: "LogRepository"
    query: "RevistaQueryRepository"

    @abstractmethod
    def __enter__(self) -> "UnitOfWork":
        ...

    @abstractmethod
    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        ...

    @abstractmethod
    def commit(self) -> None:
        ...

    @abstractmethod
    def rollback(self) -> None:
        ...


class UnitOfWorkFactory(ABC):
    """Crea Units of Work. Las inbound layers piden el factory, no el UoW directo."""

    @abstractmethod
    def __call__(self) -> UnitOfWork:
        ...
