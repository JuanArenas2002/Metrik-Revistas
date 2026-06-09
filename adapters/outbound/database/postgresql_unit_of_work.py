"""Implementacion concreta de UnitOfWork sobre PostgreSQL."""
import logging
from typing import Callable

from adapters.outbound.database.postgresql_adapter import PostgreSQLAdapter
from config.db_pool import get_connection, release_connection
from domain.repositories.unit_of_work import UnitOfWork, UnitOfWorkFactory

logger = logging.getLogger(__name__)


class PostgreSQLUnitOfWork(UnitOfWork):
    """
    Toma una conexion del pool al entrar. Confirma al salir limpio,
    revierte si hubo excepcion. Devuelve la conexion al pool siempre.
    """

    def __init__(self, conn_provider: Callable = get_connection,
                 conn_releaser: Callable = release_connection):
        self._conn_provider = conn_provider
        self._conn_releaser = conn_releaser
        self.conn = None
        self._adapter: PostgreSQLAdapter = None  # type: ignore

    def __enter__(self) -> "PostgreSQLUnitOfWork":
        self.conn = self._conn_provider()
        try:
            self.conn.autocommit = False
        except Exception:
            self._conn_releaser(self.conn)
            self.conn = self._conn_provider()
            self.conn.autocommit = False
        self._adapter = PostgreSQLAdapter(self.conn)
        # Expongo el MISMO adapter bajo cada puerto (cumple multiples interfaces)
        self.openalex = self._adapter
        self.scopus = self._adapter
        self.scimago = self._adapter
        self.latindex = self._adapter
        self.doaj = self._adapter
        self.issn_portal = self._adapter
        self.logs = self._adapter
        self.query = self._adapter
        return self

    def __exit__(self, exc_type, exc_val, exc_tb) -> None:
        try:
            if exc_type is None:
                self.commit()
            else:
                self.rollback()
                logger.error(f"UnitOfWork rollback por excepcion: {exc_val}")
        finally:
            if self.conn is not None:
                self._conn_releaser(self.conn)
                self.conn = None

    def commit(self) -> None:
        if self.conn is not None:
            self.conn.commit()

    def rollback(self) -> None:
        if self.conn is not None:
            self.conn.rollback()


class PostgreSQLUnitOfWorkFactory(UnitOfWorkFactory):
    """Factory que se inyecta a use cases. Cada llamada crea un UoW nuevo."""

    def __call__(self) -> PostgreSQLUnitOfWork:
        return PostgreSQLUnitOfWork()
