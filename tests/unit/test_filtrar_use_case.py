"""
Demuestra testabilidad: use case probado SIN base de datos, solo con UoW fake.
Prueba que FiltrarRevistasUseCase llama al puerto correcto y arma la respuesta.

Run:
    python -m unittest tests/unit/test_filtrar_use_case.py
"""
import unittest
from unittest.mock import MagicMock

from domain.use_cases import (
    FiltrarRevistasUseCase,
    ListarQsBroadAreasUseCase,
    ProyectarCuartilesUseCase,
)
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

    def test_qs_broad_ids_se_pasa_al_puerto(self):
        query = MagicMock()
        query.filtrar.return_value = (3, [{"titulo": "X"}])
        uc = FiltrarRevistasUseCase(FakeUoWFactory(FakeUnitOfWork(query)))

        filtros = FiltrosRevista(qs_broad_ids=[1, 3], limit=10)
        uc.execute(filtros)

        recibido = query.filtrar.call_args.args[0]
        self.assertEqual(recibido.qs_broad_ids, [1, 3])
        self.assertIsNone(recibido.qs_subject_ids)
        self.assertIsNone(recibido.asjc_codes)

    def test_qs_broad_combinado_con_cuartil_y_open_access(self):
        query = MagicMock()
        query.filtrar.return_value = (1, [{"titulo": "Combinada"}])
        uc = FiltrarRevistasUseCase(FakeUoWFactory(FakeUnitOfWork(query)))

        filtros = FiltrosRevista(
            qs_broad_ids=[4],
            cuartiles=["Q1"],
            open_access=True,
        )
        uc.execute(filtros)

        recibido = query.filtrar.call_args.args[0]
        self.assertEqual(recibido.qs_broad_ids, [4])
        self.assertEqual(recibido.cuartiles, ["Q1"])
        self.assertTrue(recibido.open_access)

    def test_qs_broad_ids_none_por_defecto(self):
        # Garantiza retrocompatibilidad: filtros sin qs_broad_ids no rompen nada.
        filtros = FiltrosRevista()
        self.assertIsNone(filtros.qs_broad_ids)
        self.assertIsNone(filtros.qs_subject_ids)
        self.assertIsNone(filtros.asjc_codes)

    def test_cascada_jerarquica_qs_subject_y_asjc_se_pasan_al_puerto(self):
        query = MagicMock()
        query.filtrar.return_value = (1, [{"titulo": "X"}])
        uc = FiltrarRevistasUseCase(FakeUoWFactory(FakeUnitOfWork(query)))

        filtros = FiltrosRevista(
            qs_broad_ids=[1],
            qs_subject_ids=[5, 12],
            asjc_codes=["1204", "2216"],
        )
        uc.execute(filtros)

        recibido = query.filtrar.call_args.args[0]
        self.assertEqual(recibido.qs_broad_ids, [1])
        self.assertEqual(recibido.qs_subject_ids, [5, 12])
        self.assertEqual(recibido.asjc_codes, ["1204", "2216"])


class FiltrarRevistasFactory:
    @staticmethod
    def default() -> FiltrosRevista:
        return FiltrosRevista()


class TestListarQsBroadAreasUseCase(unittest.TestCase):
    def test_devuelve_lista_envuelta_en_diccionario(self):
        query = MagicMock()
        query.listar_qs_broad_areas.return_value = [
            {"id": 1, "nombre": "Arts and Humanities"},
            {"id": 2, "nombre": "Engineering and Technology"},
        ]
        uc = ListarQsBroadAreasUseCase(FakeUoWFactory(FakeUnitOfWork(query)))

        resultado = uc.execute()

        self.assertEqual(len(resultado["qs_broad_areas"]), 2)
        self.assertEqual(resultado["qs_broad_areas"][0]["id"], 1)
        query.listar_qs_broad_areas.assert_called_once_with()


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
