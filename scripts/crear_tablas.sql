-- ============================================================
-- Módulo de Gestión de Revistas Científicas
-- Universidad Simón Bolívar
-- ============================================================

CREATE TABLE IF NOT EXISTS openalex_records (
    id                          SERIAL PRIMARY KEY,
    openalex_id                 VARCHAR(100) UNIQUE,
    issn_l                      VARCHAR(20),
    issn                        JSONB,
    display_name                VARCHAR(500),
    alternate_titles            JSONB,
    country_code                CHAR(2),
    country_name                VARCHAR(100),
    homepage_url                VARCHAR(500),
    is_oa                       BOOLEAN,
    is_in_doaj                  BOOLEAN,
    type                        VARCHAR(50),
    host_organization           VARCHAR(200),
    host_organization_name      VARCHAR(300),
    first_publication_year      INTEGER,
    last_publication_year       INTEGER,
    works_count                 INTEGER,
    cited_by_count              INTEGER,
    h_index                     INTEGER,
    i10_index                   INTEGER,
    mean_citedness_2yr          NUMERIC(10, 4),
    topics                      JSONB,
    counts_by_year              JSONB,
    ods                         JSONB,
    apc_usd                     INTEGER,
    apc_moneda                  VARCHAR(10),
    apc_precio                  NUMERIC(10, 2),
    raw_data                    JSONB,
    extraido_en                 TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_openalex_issn_l ON openalex_records(issn_l);
CREATE INDEX IF NOT EXISTS idx_openalex_display_name ON openalex_records(display_name);
CREATE INDEX IF NOT EXISTS idx_openalex_country ON openalex_records(country_code);

-- Tabla de países para normalización
CREATE TABLE IF NOT EXISTS pais (
    codigo      CHAR(2) PRIMARY KEY,
    nombre_es   VARCHAR(100) NOT NULL,
    nombre_en   VARCHAR(100) NOT NULL
);

INSERT INTO pais (codigo, nombre_es, nombre_en) VALUES
('US', 'Estados Unidos', 'United States'),
('GB', 'Reino Unido', 'United Kingdom'),
('DE', 'Alemania', 'Germany'),
('FR', 'Francia', 'France'),
('NL', 'Países Bajos', 'Netherlands'),
('IT', 'Italia', 'Italy'),
('ES', 'España', 'Spain'),
('CH', 'Suiza', 'Switzerland'),
('CN', 'China', 'China'),
('JP', 'Japón', 'Japan'),
('BR', 'Brasil', 'Brazil'),
('CO', 'Colombia', 'Colombia'),
('MX', 'México', 'Mexico'),
('AR', 'Argentina', 'Argentina'),
('PL', 'Polonia', 'Poland'),
('UA', 'Ucrania', 'Ukraine'),
('AU', 'Australia', 'Australia'),
('CA', 'Canadá', 'Canada'),
('IN', 'India', 'India'),
('PT', 'Portugal', 'Portugal'),
('SE', 'Suecia', 'Sweden'),
('NO', 'Noruega', 'Norway'),
('DK', 'Dinamarca', 'Denmark'),
('FI', 'Finlandia', 'Finland'),
('AT', 'Austria', 'Austria'),
('BE', 'Bélgica', 'Belgium'),
('CZ', 'República Checa', 'Czech Republic'),
('HU', 'Hungría', 'Hungary'),
('RO', 'Rumania', 'Romania'),
('RU', 'Rusia', 'Russia'),
('TR', 'Turquía', 'Turkey'),
('IL', 'Israel', 'Israel'),
('KR', 'Corea del Sur', 'South Korea'),
('ZA', 'Sudáfrica', 'South Africa'),
('CL', 'Chile', 'Chile'),
('PE', 'Perú', 'Peru'),
('VE', 'Venezuela', 'Venezuela'),
('EC', 'Ecuador', 'Ecuador'),
('UY', 'Uruguay', 'Uruguay'),
('CU', 'Cuba', 'Cuba')
ON CONFLICT (codigo) DO NOTHING;

-- Log de extracción
CREATE TABLE IF NOT EXISTS log_extraccion (
    id              SERIAL PRIMARY KEY,
    fuente          VARCHAR(50) NOT NULL,
    query           VARCHAR(200),
    estado          VARCHAR(50),
    registros       INTEGER DEFAULT 0,
    mensaje         TEXT,
    ejecutado_en    TIMESTAMP DEFAULT NOW()
);

-- Tabla espejo para búsqueda por múltiples ISSNs
CREATE TABLE IF NOT EXISTS revista_issn_index (
    issn                VARCHAR(20) PRIMARY KEY,
    openalex_record_id  INTEGER NOT NULL REFERENCES openalex_records(id),
    issn_l              VARCHAR(20),
    display_name        VARCHAR(500)
);

CREATE INDEX IF NOT EXISTS idx_issn_index_oa_id ON revista_issn_index(openalex_record_id);

-- Tabla de registros de Scopus
CREATE TABLE IF NOT EXISTS scopus_records (
    id                  SERIAL PRIMARY KEY,
    source_id           VARCHAR(50) UNIQUE NOT NULL,
    issn                VARCHAR(20),
    eissn               VARCHAR(20),
    titulo              VARCHAR(500),
    editorial           VARCHAR(300),
    cobertura_inicio    INTEGER,
    cobertura_fin       INTEGER,
    open_access         BOOLEAN,
    sjr                 NUMERIC(10,3),
    sjr_anio            INTEGER,
    snip                NUMERIC(10,3),
    snip_anio           INTEGER,
    cite_score          NUMERIC(10,1),
    cite_score_anio     INTEGER,
    areas_tematicas     JSONB,
    datos_anuales       JSONB,
    raw_data            JSONB,
    extraido_en         TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_scopus_issn ON scopus_records(issn);
CREATE INDEX IF NOT EXISTS idx_scopus_eissn ON scopus_records(eissn);

-- Tabla de registros fijos de SCImago
CREATE TABLE IF NOT EXISTS scimago_records (
    id                  SERIAL PRIMARY KEY,
    source_id           VARCHAR(200) UNIQUE NOT NULL,
    titulo              VARCHAR(500),
    tipo                VARCHAR(100),
    issn_print          VARCHAR(20),
    eissn               VARCHAR(20),
    editorial           VARCHAR(300),
    pais                VARCHAR(100),
    region              VARCHAR(100),
    open_access         BOOLEAN,
    coverage            VARCHAR(200),
    areas_tematicas     JSONB,
    extraido_en         TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_scimago_issn_print ON scimago_records(issn_print);
CREATE INDEX IF NOT EXISTS idx_scimago_eissn ON scimago_records(eissn);

-- Tabla de métricas anuales de SCImago
CREATE TABLE IF NOT EXISTS scimago_anual (
    id                  SERIAL PRIMARY KEY,
    source_id           VARCHAR(200) NOT NULL REFERENCES scimago_records(source_id),
    anio                INTEGER NOT NULL,
    cuartil             VARCHAR(5),
    sjr                 NUMERIC(10,3),
    h_index             INTEGER,
    total_docs          INTEGER,
    total_docs_3years   INTEGER,
    total_citas_3years  INTEGER,
    citas_por_doc       NUMERIC(10,3),
    categorias          JSONB,
    UNIQUE(source_id, anio)
);

CREATE INDEX IF NOT EXISTS idx_scimago_anual_source ON scimago_anual(source_id);
CREATE INDEX IF NOT EXISTS idx_scimago_anual_anio ON scimago_anual(anio);

-- Tabla de títulos de Scopus (Excel Mar. 2026)
CREATE TABLE IF NOT EXISTS scopus_excelMar (
    id                   SERIAL PRIMARY KEY,
    source_id            VARCHAR(50) UNIQUE NOT NULL,
    titulo               VARCHAR(500),
    issn                 VARCHAR(20),
    eissn                VARCHAR(20),
    activa               BOOLEAN,
    -- TEXT y no VARCHAR(n): revistas antiguas acumulan decenas de tramos
    -- ("2007-2026; 1995-1997; 1984-1993; ...") y el string crece cada anio
    coverage             TEXT,
    descontinuada_scopus BOOLEAN,
    idiomas              VARCHAR(200),
    medline              BOOLEAN,
    open_access          VARCHAR(50),
    articles_in_press    BOOLEAN,
    source_type          VARCHAR(50),
    editorial            VARCHAR(300),
    asjc_codes           VARCHAR(500),
    areas_tematicas      JSONB,
    extraido_en          TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_scopus_excel_issn ON scopus_excelMar(issn);
CREATE INDEX IF NOT EXISTS idx_scopus_excel_eissn ON scopus_excelMar(eissn);
CREATE INDEX IF NOT EXISTS idx_scopus_excel_source_type ON scopus_excelMar(source_type);

-- Tabla de registros de Latindex
CREATE TABLE IF NOT EXISTS latindex_records (
    id                      SERIAL PRIMARY KEY,
    issn_busqueda           VARCHAR(20) UNIQUE,
    folio                   VARCHAR(20),
    titulo                  VARCHAR(500),
    pais                    VARCHAR(100),
    situacion               VARCHAR(50),
    anio_inicio             INTEGER,
    anio_termino            INTEGER,
    frecuencia              VARCHAR(100),
    otros_titulos           VARCHAR(500),
    issn                    VARCHAR(20),
    idioma                  VARCHAR(200),
    tema                    VARCHAR(200),
    subtema                 VARCHAR(200),
    organismo_responsable   VARCHAR(500),
    editorial               VARCHAR(300),
    ciudad                  VARCHAR(100),
    estado_provincia        VARCHAR(100),
    correo                  VARCHAR(200),
    datos_contacto          VARCHAR(300),
    naturaleza_publicacion  VARCHAR(200),
    naturaleza_organismo    VARCHAR(200),
    indizaciones            TEXT,
    derechos_uso            VARCHAR(300),
    cargos                  VARCHAR(300),
    arbitrada               BOOLEAN,
    acceso_abierto          BOOLEAN,
    centro_acopio           VARCHAR(100),
    fecha_ingreso           VARCHAR(20),
    fecha_modificacion      VARCHAR(20),
    extraido_en             TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_latindex_issn ON latindex_records(issn);
CREATE INDEX IF NOT EXISTS idx_latindex_folio ON latindex_records(folio);

-- Tabla de cobertura de Scopus Excel
CREATE TABLE IF NOT EXISTS scopus_coverage (
    id          SERIAL PRIMARY KEY,
    source_id   VARCHAR(50) NOT NULL REFERENCES scopus_excelMar(source_id),
    anio_inicio INTEGER,
    anio_fin    INTEGER,
    UNIQUE(source_id, anio_inicio, anio_fin)
);

CREATE INDEX IF NOT EXISTS idx_scopus_coverage_source ON scopus_coverage(source_id);
CREATE INDEX IF NOT EXISTS idx_scopus_coverage_anios ON scopus_coverage(anio_inicio, anio_fin);

CREATE TABLE IF NOT EXISTS issn_portal_records (
    id                  SERIAL PRIMARY KEY,
    issn_busqueda       VARCHAR(20) UNIQUE,
    issn                VARCHAR(20),
    issn_l              VARCHAR(20),
    titulo              VARCHAR(500),
    tipo                VARCHAR(100),
    frecuencia          VARCHAR(100),
    fechas_publicacion  VARCHAR(100),
    estado              VARCHAR(50),
    pais                VARCHAR(100),
    idioma              VARCHAR(200),
    subjects            TEXT,
    archival_status     TEXT,
    fecha_creacion      VARCHAR(20),
    fecha_modificacion  VARCHAR(20),
    centro_responsable  VARCHAR(100),
    extraido_en         TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS fuente_cobertura (
    id              SERIAL PRIMARY KEY,
    issn_busqueda   VARCHAR(20) NOT NULL REFERENCES issn_portal_records(issn_busqueda),
    nombre          VARCHAR(100),
    url             VARCHAR(500),
    UNIQUE(issn_busqueda, nombre)
);

CREATE INDEX IF NOT EXISTS idx_issn_portal_issn ON issn_portal_records(issn);
CREATE INDEX IF NOT EXISTS idx_fuente_cobertura_issn ON fuente_cobertura(issn_busqueda);

CREATE TABLE IF NOT EXISTS doaj_records (
    id                      SERIAL PRIMARY KEY,
    doaj_id                 VARCHAR(100) UNIQUE,
    eissn                   VARCHAR(20),
    pissn                   VARCHAR(20),
    titulo                  VARCHAR(500),
    editorial               VARCHAR(300),
    pais                    VARCHAR(100),
    idiomas                 TEXT,
    subjects                TEXT,
    licencia                VARCHAR(100),
    tiene_apc               BOOLEAN,
    apc_max                 JSONB,
    apc_url                 VARCHAR(500),
    anio_inicio_oa          INTEGER,
    tipo_revision           VARCHAR(200),
    keywords                TEXT,
    created_date            VARCHAR(30),
    last_updated            VARCHAR(30),
    extraido_en             TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_doaj_eissn ON doaj_records(eissn);
CREATE INDEX IF NOT EXISTS idx_doaj_pissn ON doaj_records(pissn);

CREATE TABLE IF NOT EXISTS revistas_logs (
    id              SERIAL PRIMARY KEY,
    issn            VARCHAR(20),
    eissn           VARCHAR(20),
    fuente          VARCHAR(50),
    campo           VARCHAR(100),
    valor_anterior  TEXT,
    valor_nuevo     TEXT,
    fecha_cambio    TIMESTAMP DEFAULT NOW()
);

CREATE INDEX IF NOT EXISTS idx_revistas_logs_issn ON revistas_logs(issn);

-- ============================================================
-- TABLAS: Publindex – revistas científicas clasificadas
-- ============================================================

CREATE TABLE IF NOT EXISTS publindex_revistas (
    id                   SERIAL      PRIMARY KEY,
    nombre               TEXT        NOT NULL,
    email                TEXT,
    url_web              TEXT,
    clasificacion_actual VARCHAR(5),
    fecha_extraccion     TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT uq_publindex_revista_nombre UNIQUE (nombre)
);

CREATE TABLE IF NOT EXISTS publindex_issns (
    id         SERIAL PRIMARY KEY,
    revista_id INT    NOT NULL REFERENCES publindex_revistas(id) ON DELETE CASCADE,
    issn       TEXT   NOT NULL,
    CONSTRAINT uq_publindex_issn UNIQUE (revista_id, issn)
);

CREATE TABLE IF NOT EXISTS publindex_instituciones (
    id         SERIAL PRIMARY KEY,
    revista_id INT    NOT NULL REFERENCES publindex_revistas(id) ON DELETE CASCADE,
    nombre     TEXT   NOT NULL,
    CONSTRAINT uq_publindex_institucion UNIQUE (revista_id, nombre)
);

CREATE TABLE IF NOT EXISTS publindex_historial (
    id            SERIAL      PRIMARY KEY,
    revista_id    INT         NOT NULL REFERENCES publindex_revistas(id) ON DELETE CASCADE,
    ibn           TEXT,
    clasificacion VARCHAR(10),
    issn          TEXT,
    vigencia      TEXT
);

CREATE INDEX IF NOT EXISTS idx_publindex_clasificacion ON publindex_revistas(clasificacion_actual);
CREATE INDEX IF NOT EXISTS idx_publindex_issns_revista ON publindex_issns(revista_id);
CREATE INDEX IF NOT EXISTS idx_publindex_inst_revista  ON publindex_instituciones(revista_id);
CREATE INDEX IF NOT EXISTS idx_publindex_hist_revista  ON publindex_historial(revista_id);
CREATE INDEX IF NOT EXISTS idx_revistas_logs_eissn ON revistas_logs(eissn);
CREATE INDEX IF NOT EXISTS idx_revistas_logs_fuente ON revistas_logs(fuente);