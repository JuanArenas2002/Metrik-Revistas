-- ============================================================
-- Indexes para optimizar GET /revistas/filtrar
-- Apuntan a: subqueries LATERAL, joins de areas, filtros pais/tipo/frecuencia,
-- lookup multi-fuente de open_access y APC.
-- Ejecutar una vez sobre BD productiva.
-- ============================================================

-- LATERAL ultima_metrica: scimago_anual ORDER BY anio DESC LIMIT 1 por source_id
CREATE INDEX IF NOT EXISTS idx_scimago_anual_source_anio_desc
    ON scimago_anual (source_id, anio DESC);

-- LATERAL cobertura: scopus_coverage joineado con scopus_excelmar
CREATE INDEX IF NOT EXISTS idx_scopus_excelmar_issn ON scopus_excelmar (issn);
CREATE INDEX IF NOT EXISTS idx_scopus_excelmar_eissn ON scopus_excelmar (eissn);

-- ranking por areas (JOIN scimago_revista_area + GROUP BY source_id)
CREATE INDEX IF NOT EXISTS idx_scimago_revista_area_source
    ON scimago_revista_area (source_id);
CREATE INDEX IF NOT EXISTS idx_scimago_revista_area_area
    ON scimago_revista_area (area_id);
CREATE INDEX IF NOT EXISTS idx_scimago_revista_area_pair
    ON scimago_revista_area (source_id, area_id);

-- filtros normalizados (TRIM + ILIKE) sobre scimago_records y latindex_records
-- TRIM + ILIKE no usa index directo; estos ayudan al planner como fallback exact-match
CREATE INDEX IF NOT EXISTS idx_scimago_pais_lower
    ON scimago_records (LOWER(TRIM(pais)));
CREATE INDEX IF NOT EXISTS idx_scimago_tipo_lower
    ON scimago_records (LOWER(TRIM(tipo)));
CREATE INDEX IF NOT EXISTS idx_latindex_frecuencia_lower
    ON latindex_records (LOWER(TRIM(frecuencia)));

-- lookup latindex desde scimago.issn_print
CREATE INDEX IF NOT EXISTS idx_latindex_issn_busqueda
    ON latindex_records (issn_busqueda);

-- open_access multi-fuente (DOAJ por pissn/eissn)
CREATE INDEX IF NOT EXISTS idx_doaj_pissn ON doaj_records (pissn);
CREATE INDEX IF NOT EXISTS idx_doaj_eissn ON doaj_records (eissn);

-- APC OpenAlex (apc_usd NOT NULL)
CREATE INDEX IF NOT EXISTS idx_openalex_apc_usd
    ON openalex_records (apc_usd) WHERE apc_usd IS NOT NULL;
CREATE INDEX IF NOT EXISTS idx_issn_index_oa_id
    ON revista_issn_index (openalex_record_id);

-- ============================================================
-- Filtro QS Broad Faculty Area (qs_broad_ids)
-- Cadena: scimago.(issn_print|eissn) -> scopus_excelmar.(issn|eissn)
--         -> revista_asjc -> asjc_qs_subject -> qs_subject_broad
-- ============================================================
-- revista_asjc.PK ya cubre source_id; este es para barrido inverso (por code).
CREATE INDEX IF NOT EXISTS idx_revista_asjc_code
    ON revista_asjc (asjc_code);
-- asjc_qs_subject.PK cubre (asjc_code, qs_subject_id); este es para barrido por subject.
CREATE INDEX IF NOT EXISTS idx_asjc_qs_subject_subject
    ON asjc_qs_subject (qs_subject_id);
-- qs_subject_broad.PK cubre (qs_subject_id, broad_id); este es para barrido por broad.
CREATE INDEX IF NOT EXISTS idx_qs_subject_broad_broad
    ON qs_subject_broad (broad_id);

-- recuerda ANALIZAR despues de crear:
-- ANALYZE scimago_records;
-- ANALYZE scimago_anual;
-- ANALYZE scimago_revista_area;
-- ANALYZE latindex_records;
-- ANALYZE doaj_records;
-- ANALYZE scopus_excelmar;
-- ANALYZE scopus_coverage;
-- ANALYZE openalex_records;
-- ANALYZE revista_asjc;
-- ANALYZE asjc_qs_subject;
-- ANALYZE qs_subject_broad;
