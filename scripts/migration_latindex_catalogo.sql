-- Migration: tablas latindex_catalogo y latindex_catalogo_indizaciones.
-- Separadas de latindex_records (importación Excel) para no mezclar fuentes.

CREATE TABLE IF NOT EXISTS latindex_catalogo (
    id                      SERIAL PRIMARY KEY,
    folio                   VARCHAR(20) UNIQUE NOT NULL,
    titulo                  VARCHAR(500),
    titulo_abreviado        TEXT,
    pais                    VARCHAR(100),
    pais_revista            VARCHAR(100),
    situacion               VARCHAR(50),
    anio_inicio             INTEGER,
    anio_termino            INTEGER,
    frecuencia              VARCHAR(100),
    otros_titulos           TEXT,
    issn                    VARCHAR(20),
    eissn                   VARCHAR(20),
    idioma                  TEXT,
    tema                    TEXT,
    subtema                 TEXT,
    organismo_responsable   TEXT,
    editorial               TEXT,
    ciudad                  VARCHAR(100),
    estado_provincia        VARCHAR(100),
    correo                  TEXT,
    datos_contacto          TEXT,
    naturaleza_publicacion  TEXT,
    naturaleza_organismo    TEXT,
    derechos_uso            TEXT,
    cargos                  TEXT,
    arbitrada               BOOLEAN,
    acceso_abierto          BOOLEAN,
    centro_acopio           VARCHAR(100),
    fecha_ingreso           VARCHAR(20),
    fecha_modificacion      VARCHAR(20),
    notas                   TEXT,
    titulo_anterior         TEXT,
    titulo_posterior        TEXT,
    url_revista             TEXT,
    en_catalogo             BOOLEAN DEFAULT TRUE,
    extraido_en             TIMESTAMP DEFAULT NOW()
);

-- Catálogo maestro de índices bibliográficos conocidos
CREATE TABLE IF NOT EXISTS latindex_indices (
    id      SERIAL       PRIMARY KEY,
    nombre  TEXT UNIQUE NOT NULL
);

-- Relación many-to-many: revista ↔ índice
CREATE TABLE IF NOT EXISTS latindex_catalogo_indizaciones (
    catalogo_id  INTEGER NOT NULL REFERENCES latindex_catalogo(id) ON DELETE CASCADE,
    indice_id    INTEGER NOT NULL REFERENCES latindex_indices(id)   ON DELETE CASCADE,
    PRIMARY KEY (catalogo_id, indice_id)
);

CREATE INDEX IF NOT EXISTS idx_latcat_issn            ON latindex_catalogo(issn);
CREATE INDEX IF NOT EXISTS idx_latcat_eissn           ON latindex_catalogo(eissn);
CREATE INDEX IF NOT EXISTS idx_latcat_pais            ON latindex_catalogo(pais);
CREATE INDEX IF NOT EXISTS idx_latcat_situacion       ON latindex_catalogo(situacion);
CREATE INDEX IF NOT EXISTS idx_latcat_indiz_catalogo  ON latindex_catalogo_indizaciones(catalogo_id);
CREATE INDEX IF NOT EXISTS idx_latcat_indiz_indice    ON latindex_catalogo_indizaciones(indice_id);
