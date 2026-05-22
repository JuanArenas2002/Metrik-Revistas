"""Verifica que UnitOfWork hace commit en exito y rollback en excepcion."""
import unittest
from unittest.mock import MagicMock

from adapters.outbound.database.postgresql_unit_of_work import PostgreSQLUnitOfWork


class TestUnitOfWorkAtomicidad(unittest.TestCase):

    def _build_uow(self):
        conn = MagicMock()
        conn.autocommit = True  # se reasigna a False en __enter__
        released = []

        def releaser(c):
            released.append(c)

        uow = PostgreSQLUnitOfWork(
            conn_provider=lambda: conn,
            conn_releaser=releaser,
        )
        return uow, conn, released

    def test_commit_al_salir_limpio(self):
        uow, conn, released = self._build_uow()
        with uow as u:
            self.assertIsNotNone(u.openalex)
            self.assertIs(u.scimago, u.openalex)  # mismo adapter cumple multiples puertos
            self.assertFalse(conn.autocommit)
        conn.commit.assert_called_once()
        conn.rollback.assert_not_called()
        self.assertEqual(released, [conn])

    def test_rollback_al_lanzar_excepcion(self):
        uow, conn, released = self._build_uow()
        with self.assertRaises(RuntimeError):
            with uow:
                raise RuntimeError("fallo logico")
        conn.commit.assert_not_called()
        conn.rollback.assert_called_once()
        self.assertEqual(released, [conn])  # se libera la conexion siempre

    def test_libera_conexion_aunque_commit_falle(self):
        uow, conn, released = self._build_uow()
        conn.commit.side_effect = RuntimeError("bd cayo en commit")
        with self.assertRaises(RuntimeError):
            with uow:
                pass
        self.assertEqual(released, [conn])  # conn devuelta al pool igual


if __name__ == "__main__":
    unittest.main()
