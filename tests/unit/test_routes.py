"""
Red de seguridad sobre el ruteo de la API.

Cubre:
  1. Rutas duplicadas.
  2. Endpoint /etl/latindex resuelve al handler correcto.
  3. La API no exige autenticacion (no quedan guards colgados).

Sin dependencias nuevas ni base de datos. Ejecutar:
    python -m unittest tests/unit/test_routes.py
"""
import unittest

from adapters.inbound.api.routers import (
    etl as etl_router,
    metadatos as metadatos_router,
    proyeccion as proyeccion_router,
    publindex as publindex_router,
    revistas as revistas_router,
)

_ALL_ROUTERS = [
    etl_router.router,
    metadatos_router.router,
    proyeccion_router.router,
    publindex_router.router,
    revistas_router.router,
]


def _api_routes():
    for r in _ALL_ROUTERS:
        for route in r.routes:
            if hasattr(route, "methods") and route.path:
                yield route


class TestNoRutasDuplicadas(unittest.TestCase):
    def test_sin_paths_y_metodos_duplicados(self):
        vistos = []
        for route in _api_routes():
            for method in route.methods:
                if method in ("HEAD", "OPTIONS"):
                    continue
                vistos.append((method, route.path))
        duplicados = {x for x in vistos if vistos.count(x) > 1}
        self.assertEqual(duplicados, set(), f"Rutas duplicadas: {duplicados}")


class TestRutaLatindex(unittest.TestCase):
    def test_latindex_resuelve_al_endpoint_correcto(self):
        rutas = [r for r in etl_router.router.routes
                 if getattr(r, "path", None) == "/etl/latindex"]
        self.assertEqual(len(rutas), 1, "Debe existir exactamente una ruta /etl/latindex")
        self.assertEqual(rutas[0].endpoint.__name__, "trigger_etl_latindex")


class TestApiAbierta(unittest.TestCase):
    """La API quedo sin autenticacion: ninguna ruta debe conservar dependencias."""

    def test_ninguna_ruta_tiene_dependencias_de_permiso(self):
        con_deps = [(tuple(r.methods), r.path)
                    for r in _api_routes() if getattr(r, "dependencies", None)]
        self.assertEqual(con_deps, [], f"Rutas con guards remanentes: {con_deps}")

    def test_auth_guard_no_existe(self):
        with self.assertRaises(ImportError):
            __import__("adapters.inbound.api.auth_guard")


if __name__ == "__main__":
    unittest.main()
