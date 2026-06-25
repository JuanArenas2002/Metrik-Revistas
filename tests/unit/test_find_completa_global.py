"""
Lógica de base multi-fuente de find_completa (sin BD).

Verifica que _buscar_base_otras_fuentes:
  - devuelve None (404) solo si ninguna fuente conoce el ISSN,
  - arma la base desde Latindex cuando no hay SCImago,
  - cae al título de Publindex cuando Latindex/Scopus no tienen,
y que _parse_indizaciones tolera JSON y texto.

Run: python -m unittest tests/unit/test_find_completa_global.py
"""
import unittest

from adapters.outbound.database.postgresql_adapter import PostgreSQLAdapter
from domain.value_objects import IssnNormalizado


class _FakeCur:
    """Cursor falso: fetchone() devuelve en orden las filas preparadas."""

    def __init__(self, rows):
        self._rows = list(rows)

    def execute(self, *args, **kwargs):
        pass

    def fetchone(self):
        return self._rows.pop(0)


class TestBaseOtrasFuentes(unittest.TestCase):
    def setUp(self):
        self.adapter = PostgreSQLAdapter(conn=None)
        self.issn = IssnNormalizado.parse("2145-9444")

    def test_404_si_ninguna_fuente_conoce_el_issn(self):
        cur = _FakeCur([None, None])  # latindex, scopus
        self.assertIsNone(self.adapter._buscar_base_otras_fuentes(cur, self.issn, None))

    def test_base_desde_latindex(self):
        lat = {
            "titulo": "Rev Latindex", "pais": "Colombia",
            "organismo_responsable": "USB", "naturaleza_publicacion": None,
            "indizaciones": None, "derechos_uso": None, "arbitrada": True,
            "notas": None, "frecuencia": "Semestral", "acceso_abierto": True,
            "issn_busqueda": "2145-9444", "issn": None,
        }
        cur = _FakeCur([lat, None])
        r = self.adapter._buscar_base_otras_fuentes(cur, self.issn, None)
        self.assertEqual(r["titulo"], "Rev Latindex")
        self.assertIsNone(r["source_id"])
        self.assertEqual(r["metricas_anuales"], [])
        self.assertEqual(r["pais"], "Colombia")
        self.assertTrue(r["arbitrada"])

    def test_titulo_fallback_a_publindex(self):
        cur = _FakeCur([None, None])
        pub = {"nombre": "Rev Publindex", "issn_print": "2145-9444", "issn_e": None}
        r = self.adapter._buscar_base_otras_fuentes(cur, self.issn, pub)
        self.assertEqual(r["titulo"], "Rev Publindex")
        self.assertEqual(r["issn_print"], "2145-9444")
        self.assertEqual(r["metricas_anuales"], [])

    def test_parse_indizaciones(self):
        self.assertEqual(self.adapter._parse_indizaciones('["DOAJ","Scopus"]'), ["DOAJ", "Scopus"])
        self.assertEqual(self.adapter._parse_indizaciones("DOAJ\nScopus"), ["DOAJ", "Scopus"])
        self.assertIsNone(self.adapter._parse_indizaciones(None))


if __name__ == "__main__":
    unittest.main()
