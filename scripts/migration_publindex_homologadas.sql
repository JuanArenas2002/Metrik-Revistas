-- Tablas para el scraper de revistas homologadas de Publindex
-- (scienti.minciencias.gov.co/publindex/#/revistasHomologadas/detalle/{id})

CREATE TABLE IF NOT EXISTS publindex_homologadas (
    id            SERIAL      PRIMARY KEY,
    homologada_id INTEGER     UNIQUE NOT NULL,
    titulo        TEXT,
    issn_print    VARCHAR(20),
    issn_e        VARCHAR(20),
    extraido_en   TIMESTAMP   DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS publindex_homologadas_historial (
    id            SERIAL      PRIMARY KEY,
    homologada_id INTEGER     NOT NULL REFERENCES publindex_homologadas(homologada_id) ON DELETE CASCADE,
    calificacion  VARCHAR(10),
    vigencia      TEXT,
    sires         TEXT
);

CREATE INDEX IF NOT EXISTS idx_pub_hom_issn_print ON publindex_homologadas(issn_print);
CREATE INDEX IF NOT EXISTS idx_pub_hom_issn_e     ON publindex_homologadas(issn_e);
CREATE INDEX IF NOT EXISTS idx_pub_hom_hist_hid   ON publindex_homologadas_historial(homologada_id);
