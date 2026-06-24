"""
Red de seguridad para el parche S-1/S-2/S-3.

Cubre:
  1. Rutas duplicadas (S-2).
  2. Endpoints de escritura protegidos con permiso (S-3).
  3. Lógica de permisos de require_permission.
  4. Importación de auth_guard + round-trip JWT (S-1).
  5. Endpoint /etl/latindex correcto y protegido (S-2).

Sin dependencias nuevas ni base de datos. Ejecutar:
    python -m unittest tests/unit/test_routes_and_auth.py
"""
import types
import unittest

from fastapi import HTTPException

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
_MUTATING = {"POST", "PUT", "PATCH", "DELETE"}


def _api_routes():
    for r in _ALL_ROUTERS:
        for route in r.routes:
            if hasattr(route, "methods") and route.path:
                yield route


def _route_permissions(route):
    """Extrae las strings de permiso capturadas en los closures de require_permission."""
    perms = []
    for dep in getattr(route, "dependencies", []) or []:
        fn = getattr(dep, "dependency", None)
        for cell in getattr(fn, "__closure__", None) or []:
            val = cell.cell_contents
            if isinstance(val, str):
                perms.append(val)
    return perms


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


class TestEndpointsProtegidos(unittest.TestCase):
    def test_escrituras_etl_y_publindex_exigen_permiso(self):
        sin_gate = []
        for route in _api_routes():
            metodos = route.methods & _MUTATING
            if not metodos:
                continue
            if not (route.path.startswith("/etl") or route.path.startswith("/publindex")
                    or route.path == "/revistas/proyectar"):
                continue
            if "revistas:write" not in _route_permissions(route):
                sin_gate.append((tuple(metodos), route.path))
        self.assertEqual(sin_gate, [], f"Escrituras sin permiso revistas:write: {sin_gate}")


class TestRequirePermission(unittest.TestCase):
    def _req(self, **state):
        return types.SimpleNamespace(state=types.SimpleNamespace(**state))

    def _dep(self):
        from adapters.inbound.api.auth_guard import require_permission
        return require_permission("revistas:write")

    def test_sin_usuario_es_401(self):
        with self.assertRaises(HTTPException) as ctx:
            self._dep()(self._req(user_id=None, permissions=set(), is_super_admin=False))
        self.assertEqual(ctx.exception.status_code, 401)

    def test_sin_permiso_es_403(self):
        with self.assertRaises(HTTPException) as ctx:
            self._dep()(self._req(user_id=1, permissions=set(), is_super_admin=False))
        self.assertEqual(ctx.exception.status_code, 403)

    def test_con_permiso_pasa(self):
        self.assertIsNone(
            self._dep()(self._req(user_id=1, permissions={"revistas:write"}, is_super_admin=False))
        )

    def test_super_admin_pasa_sin_permiso(self):
        self.assertIsNone(
            self._dep()(self._req(user_id=1, permissions=set(), is_super_admin=True))
        )


class TestAuthImport(unittest.TestCase):
    def test_importa_y_decodifica_jwt(self):
        # Falla si python-jose no está instalado (S-1).
        from jose import jwt
        import adapters.inbound.api.auth_guard as ag

        original = ag._SECRET
        ag._SECRET = "secreto-de-prueba"
        try:
            token = jwt.encode({"sub": "42"}, ag._SECRET, algorithm=ag._ALGORITHM)
            self.assertEqual(ag._decode(token).get("sub"), "42")
            self.assertIsNone(ag._decode("token.basura.invalido"))
        finally:
            ag._SECRET = original


class TestRutaLatindex(unittest.TestCase):
    def test_latindex_resuelve_al_endpoint_correcto_y_protegido(self):
        rutas = [r for r in etl_router.router.routes
                 if getattr(r, "path", None) == "/etl/latindex"]
        self.assertEqual(len(rutas), 1, "Debe existir exactamente una ruta /etl/latindex")
        self.assertEqual(rutas[0].endpoint.__name__, "trigger_etl_latindex")
        self.assertIn("revistas:write", _route_permissions(rutas[0]))


if __name__ == "__main__":
    unittest.main()
