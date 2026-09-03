"""El ETL de Publindex debe invalidar las caches en memoria.

Sin esto, /publindex/mapa sirve las clasificaciones viejas hasta 1 hora despues
de cargar una convocatoria nueva y parece que el ETL no hizo nada.
"""
import sys
import types
import unittest
from unittest.mock import MagicMock

from adapters.inbound.api.routers import publindex as pub


class TestInvalidacionCaches(unittest.TestCase):

    def setUp(self):
        pub._MAPA_CACHE.clear()
        pub._CONTEOS_CACHE.clear()

    def _llenar(self):
        pub._MAPA_CACHE.update({"data": {"00000000": "C"}, "ts": 12345.0})
        pub._CONTEOS_CACHE["clave"] = {"data": {"conteos": []}, "ts": 12345.0}

    def test_helper_limpia_ambas(self):
        self._llenar()
        pub._invalidar_caches_publindex()
        self.assertEqual(pub._MAPA_CACHE, {})
        self.assertEqual(pub._CONTEOS_CACHE, {})

    def test_la_tarea_de_scrape_invalida(self):
        """Corre _tarea_scrape_publindex con el scraper y la BD mockeados."""
        self._llenar()

        # publindex_scraper importa Selenium; se inyecta un doble antes de que
        # la tarea haga su import local.
        falso = types.ModuleType("adapters.outbound.external_sources.publindex_scraper")
        falso.scrape_publindex = lambda categorias, callback_guardar: {"guardadas": 3, "errores": 0}
        clave = "adapters.outbound.external_sources.publindex_scraper"
        original = sys.modules.get(clave)
        sys.modules[clave] = falso

        get_conn, rel_conn = pub.get_connection, pub.release_connection
        pub.get_connection = lambda: MagicMock()
        pub.release_connection = lambda c: None
        try:
            pub._tarea_scrape_publindex(["A1"])
        finally:
            pub.get_connection, pub.release_connection = get_conn, rel_conn
            if original is None:
                del sys.modules[clave]
            else:
                sys.modules[clave] = original

        self.assertEqual(pub._MAPA_CACHE, {}, "el scrape no invalido el mapa")
        self.assertEqual(pub._CONTEOS_CACHE, {}, "el scrape no invalido los conteos")


if __name__ == "__main__":
    unittest.main()
