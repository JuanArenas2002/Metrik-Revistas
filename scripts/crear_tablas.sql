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