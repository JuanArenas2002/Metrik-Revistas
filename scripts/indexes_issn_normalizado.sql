-- ============================================================
-- Índices funcionales para JOIN normalizado de ISSNs
-- Problema: latindex guarda "1234-5678" y scimago "12345678"
-- (o al revés). REPLACE quita los guiones en ambos lados.
-- Con estos índices PostgreSQL usa index scan en vez de seqscan.
-- Ejecutar UNA vez sobre la BD productiva, luego reiniciar backend.
-- ============================================================

CREATE INDEX IF NOT EXISTS idx_latindex_issn_normalized
    ON latindex_records (REPLACE(issn, '-', ''));

CREATE INDEX IF NOT EXISTS idx_latindex_issn_busqueda_normalized
    ON latindex_records (REPLACE(issn_busqueda, '-', ''));

CREATE INDEX IF NOT EXISTS idx_scimago_issn_print_normalized
    ON scimago_records (REPLACE(issn_print, '-', ''));

-- Scopus: guarda ISSNs sin guión, scimago con guión
CREATE INDEX IF NOT EXISTS idx_scopus_excelmar_issn_normalized
    ON scopus_excelmar (REPLACE(issn, '-', ''));

CREATE INDEX IF NOT EXISTS idx_scopus_excelmar_eissn_normalized
    ON scopus_excelmar (REPLACE(eissn, '-', ''));

CREATE INDEX IF NOT EXISTS idx_scimago_eissn_normalized
    ON scimago_records (REPLACE(eissn, '-', ''));

CREATE INDEX IF NOT EXISTS idx_publindex_issns_issn_norm
    ON publindex_issns(REPLACE(issn, '-', ''));

-- ANALYZE después de crear índices para que el planner los use de inmediato
ANALYZE latindex_records;
ANALYZE scimago_records;
ANALYZE scopus_excelmar;
ANALYZE publindex_issns;
