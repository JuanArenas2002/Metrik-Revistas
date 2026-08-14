"""Recarga del Excel de Scopus: el archivo nuevo reemplaza el coverage anterior.

Escenario: una revista con cobertura 1998-2020 pasa a descontinuada/inactiva
en el reporte del mes siguiente. No debe arrastrar el rango viejo.
"""
import unittest
from unittest.mock import MagicMock

from adapters.outbound.database.postgresql_adapter import PostgreSQLAdapter
from adapters.outbound.external_sources.scopus_excel_adapter import ScopusExcelAdapter


def _adapter():
    conn = MagicMock()
    cur = conn.cursor.return_value.__enter__.return_value
    return PostgreSQLAdapter(conn), cur


def _sqls(cur):
    return [c.args[0] for c in cur.execute.call_args_list]


class TestSaveCoverage(unittest.TestCase):

    def test_borra_antes_de_insertar(self):
        adapter, cur = _adapter()
        adapter.save_coverage("12345", "1998-2026")
        sqls = _sqls(cur)
        self.assertIn("DELETE FROM scopus_coverage", sqls[0])
        self.assertEqual(cur.execute.call_args_list[0].args[1], ("12345",))
        self.assertIn("INSERT INTO scopus_coverage", sqls[1])
        self.assertEqual(cur.execute.call_args_list[1].args[1], ("12345", 1998, 2026))

    def test_coverage_vacio_igual_borra(self):
        # revista descontinuada sin coverage: no debe quedarse con el rango del mes pasado
        adapter, cur = _adapter()
        adapter.save_coverage("12345", None)
        sqls = _sqls(cur)
        self.assertEqual(len(sqls), 1)
        self.assertIn("DELETE FROM scopus_coverage", sqls[0])

    def test_sin_source_id_no_toca_nada(self):
        adapter, cur = _adapter()
        self.assertFalse(adapter.save_coverage(None, "1998-2020"))
        cur.execute.assert_not_called()

    def test_varios_rangos(self):
        adapter, cur = _adapter()
        adapter.save_coverage("12345", "1998-2005; 2010; basura")
        params = [c.args[1] for c in cur.execute.call_args_list[1:]]
        self.assertEqual(params, [("12345", 1998, 2005), ("12345", 2010, 2010)])


class TestParseoDescontinuada(unittest.TestCase):

    def test_mes_siguiente_marca_descontinuada_e_inactiva(self):
        fila = {
            "Sourcerecord ID": "12345",
            "Source Title": "Revista X",
            "Active or Inactive": "Inactive",
            "Titles Discontinued by Scopus": "Discontinued by Scopus",
            "Coverage": None,
        }
        datos = ScopusExcelAdapter().parsear_revista(fila)
        self.assertEqual(datos["source_id"], "12345")
        self.assertFalse(datos["activa"])
        self.assertTrue(datos["descontinuada"])
        self.assertIsNone(datos["coverage"])


if __name__ == "__main__":
    unittest.main()
