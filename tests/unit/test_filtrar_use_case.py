"""
Demuestra testabilidad: use case probado SIN base de datos, solo con UoW fake.
Prueba que FiltrarRevistasUseCase llama al puerto correcto y arma la respuesta.

Run:
    python -m unittest tests/unit/test_filtrar_use_case.py
"""
import unittest
from unittest.mock import MagicMock

from domain.use_cases import FiltrarRevistasUseCase, ProyectarCuartilesUseCase
from domain.value_objects import FiltrosRevista, IssnNormalizado


class FakeUnitOfWork:
    """UoW falso que actua como context manager y expone un query mockeado."""

    def __init__(self, query_mock):
        self.query = query_mock

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        return False

    def commit(self):
        pass

    def rollback(self):
        pass


class FakeUoWFactory:
    def __init__(self, uow):
        self._uow = uow

    def __call__(self):
        return self._uow


class TestFiltrarRevistasUseCase(unittest.TestCase):

    def test_devuelve_total_count_limit_offset_revistas(self):
        query = MagicMock()
        query.filtrar.return_value = (42, [{"titulo": "A"}, {"titulo": "B"}])
        uow = FakeUnitOfWork(query)
        uc = FiltrarRevistasUseCase(FakeUoWFactory(uow))

        filtros = FiltrosRevista(limit=10, offset=20)
        resultado = uc.execute(filtros)

        self.assertEqual(resultado["total"], 42)
        self.assertEqual(resultado["count"], 2)
        self.assertEqual(resultado["limit"], 10)
        self.assertEqual(resultado["offset"], 20)
        self.assertEqual(len(resultado["revistas"]), 2)
        query.filtrar.assert_called_once_with(filtros)

    def test_total_cero_cuando_no_hay_resultados(self):
        query = MagicMock()
        query.filtrar.return_value = (0, [])
        uc = FiltrarRevistasUseCase(FakeUoWFactory(FakeUnitOfWork(query)))

        resultado = uc.execute(FiltrarRevistasFactory.default())

        self.assertEqual(resultado["total"], 0)
        self.assertEqual(resultado["count"], 0)
        self.assertEqual(resultado["revistas"], [])


class FiltrarRevistasFactory:
    @staticmethod
    def default() -> FiltrosRevista:
        return FiltrosRevista()


class TestProyectarCuartilesUseCase(unittest.TestCase):
    """Verifica que el use case resuelve N+1: una sola llamada batch."""

    def test_una_sola_llamada_batch_aunque_haya_muchos_issns(self):
        csv_bytes = (
            "issn,ano,otro\n"
            "1234-5678,2026,x\n"
            "8765-4321,2026,y\n"
            "1111-2222,2025,z\n"   # ano!=2026, no debe lookupearse
            ",2026,n\n"            # issn vacio, ignorado
        ).encode("utf-8-sig")

        query = MagicMock()
        query.get_cuartiles_batch.return_value = {
            "12345678": "Q1",
            "1234-5678": "Q1",
            "87654321": "Q2",
            "8765-4321": "Q2",
        }
        uc = ProyectarCuartilesUseCase(FakeUoWFactory(FakeUnitOfWork(query)))

        salida = uc.execute(csv_bytes)
        contenido = salida.read().decode("utf-8-sig")

        # exactamente UNA llamada al batch -> no hay N+1
        self.assertEqual(query.get_cuartiles_batch.call_count, 1)
        args, _ = query.get_cuartiles_batch.call_args
        issns_pedidos, anio = args
        # solo se pidieron los 2 ISSNs de filas con ano=2026 y no vacios
        self.assertEqual(len(issns_pedidos), 2)
        self.assertEqual(anio, 2025)
        self.assertTrue(all(isinstance(i, IssnNormalizado) for i in issns_pedidos))

        # CSV resultado tiene la columna 'proyectada' con los cuartiles correctos
        self.assertIn("proyectada", contenido)
        self.assertIn("Q1", contenido)
        self.assertIn("Q2", contenido)


if __name__ == "__main__":
    unittest.main()
