"""Tests de use cases de lectura con UoW fake (sin BD)."""
import unittest
from unittest.mock import MagicMock

from domain.use_cases import (
    BuscarRevistasPorNombreUseCase,
    ListarAreasUseCase,
    ListarFrecuenciasUseCase,
    ListarPaisesUseCase,
    ListarTiposUseCase,
    ObtenerRevistaPorIssnUseCase,
)


class FakeUoW:
    def __init__(self, query): self.query = query
    def __enter__(self): return self
    def __exit__(self, *a): return False
    def commit(self): pass
    def rollback(self): pass


class FakeFactory:
    def __init__(self, uow): self._uow = uow
    def __call__(self): return self._uow


class TestBuscarPorNombre(unittest.TestCase):
    def test_devuelve_total_y_resultados(self):
        query = MagicMock()
        query.buscar_por_nombre.return_value = [{"titulo": "A"}, {"titulo": "B"}]
        uc = BuscarRevistasPorNombreUseCase(FakeFactory(FakeUoW(query)))
        out = uc.execute("test")
        self.assertEqual(out["total"], 2)
        self.assertEqual(len(out["resultados"]), 2)
        query.buscar_por_nombre.assert_called_once_with("test", limit=20)


class TestObtenerPorIssn(unittest.TestCase):
    def test_normaliza_issn_antes_de_buscar(self):
        query = MagicMock()
        query.find_completa.return_value = {"titulo": "X"}
        uc = ObtenerRevistaPorIssnUseCase(FakeFactory(FakeUoW(query)))
        out = uc.execute("1234-5678", anio=2024)
        # verifica que se llamo con un IssnNormalizado, no con string crudo
        args, kwargs = query.find_completa.call_args
        from domain.value_objects import IssnNormalizado
        self.assertIsInstance(args[0], IssnNormalizado)
        self.assertEqual(args[0].con_guion, "1234-5678")
        self.assertEqual(args[0].limpio, "12345678")
        self.assertEqual(kwargs["anio"], 2024)
        self.assertEqual(out["titulo"], "X")

    def test_devuelve_none_si_no_existe(self):
        query = MagicMock()
        query.find_completa.return_value = None
        uc = ObtenerRevistaPorIssnUseCase(FakeFactory(FakeUoW(query)))
        self.assertIsNone(uc.execute("0000-0000"))


class TestListados(unittest.TestCase):
    def test_paises(self):
        q = MagicMock(); q.listar_paises.return_value = ["Spain", "Colombia"]
        out = ListarPaisesUseCase(FakeFactory(FakeUoW(q))).execute()
        self.assertEqual(out, {"paises": ["Spain", "Colombia"]})

    def test_tipos(self):
        q = MagicMock(); q.listar_tipos.return_value = ["journal"]
        out = ListarTiposUseCase(FakeFactory(FakeUoW(q))).execute()
        self.assertEqual(out, {"tipos": ["journal"]})

    def test_areas(self):
        q = MagicMock(); q.listar_areas.return_value = [{"id": 1, "nombre": "Bio"}]
        out = ListarAreasUseCase(FakeFactory(FakeUoW(q))).execute()
        self.assertEqual(out, {"areas": [{"id": 1, "nombre": "Bio"}]})

    def test_frecuencias(self):
        q = MagicMock(); q.listar_frecuencias.return_value = ["Mensual"]
        out = ListarFrecuenciasUseCase(FakeFactory(FakeUoW(q))).execute()
        self.assertEqual(out, {"frecuencias": ["Mensual"]})


if __name__ == "__main__":
    unittest.main()
