# 09. Diccionario de datos

> Generado el 2026-10-28 a partir del DDL versionado (no de la base viva). Fuentes: `scripts/crear_tablas.sql`, `scripts/migration_latindex_catalogo.sql`, `scripts/migration_publindex_homologadas.sql`, `scripts/cargar_qs_asjc.py`, más los `ALTER` de `scripts/migration_latindex_catalogo_fix_lengths*.sql`.
> **Estado: Verificado contra DDL / Pendiente de validar contra la base productiva.** Las columnas marcadas ⚠ las usa el código pero no están en el DDL (ver [08_bases_datos.md](08_bases_datos.md#3-divergencias-entre-ddl-y-código)).
> No contiene registros ni valores reales.

Tablas documentadas: **29**.

| # | Tabla | Columnas | Script de origen |
|---|---|---|---|
| 1 | [`openalex_records`](#openalex_records) | 29 | `scripts/crear_tablas.sql` |
| 2 | [`pais`](#pais) | 3 | `scripts/crear_tablas.sql` |
| 3 | [`log_extraccion`](#log_extraccion) | 7 | `scripts/crear_tablas.sql` |
| 4 | [`revista_issn_index`](#revista_issn_index) | 4 | `scripts/crear_tablas.sql` |
| 5 | [`scopus_records`](#scopus_records) | 19 | `scripts/crear_tablas.sql` |
| 6 | [`scimago_records`](#scimago_records) | 13 | `scripts/crear_tablas.sql` |
| 7 | [`scimago_anual`](#scimago_anual) | 11 | `scripts/crear_tablas.sql` |
| 8 | [`scopus_excelmar`](#scopus_excelmar) | 17 | `scripts/crear_tablas.sql` |
| 9 | [`latindex_records`](#latindex_records) | 31 | `scripts/crear_tablas.sql` |
| 10 | [`scopus_coverage`](#scopus_coverage) | 4 | `scripts/crear_tablas.sql` |
| 11 | [`issn_portal_records`](#issn_portal_records) | 17 | `scripts/crear_tablas.sql` |
| 12 | [`fuente_cobertura`](#fuente_cobertura) | 4 | `scripts/crear_tablas.sql` |
| 13 | [`doaj_records`](#doaj_records) | 19 | `scripts/crear_tablas.sql` |
| 14 | [`revistas_logs`](#revistas_logs) | 8 | `scripts/crear_tablas.sql` |
| 15 | [`publindex_revistas`](#publindex_revistas) | 6 | `scripts/crear_tablas.sql` |
| 16 | [`publindex_issns`](#publindex_issns) | 3 | `scripts/crear_tablas.sql` |
| 17 | [`publindex_instituciones`](#publindex_instituciones) | 3 | `scripts/crear_tablas.sql` |
| 18 | [`publindex_historial`](#publindex_historial) | 6 | `scripts/crear_tablas.sql` |
| 19 | [`latindex_catalogo`](#latindex_catalogo) | 37 | `scripts/migration_latindex_catalogo.sql` |
| 20 | [`latindex_indices`](#latindex_indices) | 2 | `scripts/migration_latindex_catalogo.sql` |
| 21 | [`latindex_catalogo_indizaciones`](#latindex_catalogo_indizaciones) | 2 | `scripts/migration_latindex_catalogo.sql` |
| 22 | [`publindex_homologadas`](#publindex_homologadas) | 6 | `scripts/migration_publindex_homologadas.sql` |
| 23 | [`publindex_homologadas_historial`](#publindex_homologadas_historial) | 5 | `scripts/migration_publindex_homologadas.sql` |
| 24 | [`qs_broad_faculty_area`](#qs_broad_faculty_area) | 2 | `scripts/cargar_qs_asjc.py` |
| 25 | [`qs_subject_area`](#qs_subject_area) | 2 | `scripts/cargar_qs_asjc.py` |
| 26 | [`asjc_classification`](#asjc_classification) | 2 | `scripts/cargar_qs_asjc.py` |
| 27 | [`qs_subject_broad`](#qs_subject_broad) | 2 | `scripts/cargar_qs_asjc.py` |
| 28 | [`asjc_qs_subject`](#asjc_qs_subject) | 2 | `scripts/cargar_qs_asjc.py` |
| 29 | [`revista_asjc`](#revista_asjc) | 2 | `scripts/cargar_qs_asjc.py` |

## openalex_records

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `openalex_id` | VARCHAR(100) | SÍ |  |  |  | UNIQUE | Pendiente de validar | |
| `issn_l` | VARCHAR(20) | SÍ |  |  |  |  | ISSN-L (enlazante) | |
| `issn` | JSONB | SÍ |  |  |  |  | ISSN (formato según fuente: con o sin guion) | |
| `display_name` | VARCHAR(500) | SÍ |  |  |  |  | Título de la revista (OpenAlex) | |
| `alternate_titles` | JSONB | SÍ |  |  |  |  | Pendiente de validar | |
| `country_code` | CHAR(2) | SÍ |  |  |  |  | Pendiente de validar | |
| `country_name` | VARCHAR(100) | SÍ |  |  |  |  | Pendiente de validar | |
| `homepage_url` | VARCHAR(500) | SÍ |  |  |  |  | Pendiente de validar | |
| `is_oa` | BOOLEAN | SÍ |  |  |  |  | Pendiente de validar | |
| `is_in_doaj` | BOOLEAN | SÍ |  |  |  |  | Pendiente de validar | |
| `type` | VARCHAR(50) | SÍ |  |  |  |  | Pendiente de validar | |
| `host_organization` | VARCHAR(200) | SÍ |  |  |  |  | Pendiente de validar | |
| `host_organization_name` | VARCHAR(300) | SÍ |  |  |  |  | Pendiente de validar | |
| `first_publication_year` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `last_publication_year` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `works_count` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `cited_by_count` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `h_index` | INTEGER | SÍ |  |  |  |  | Índice H | |
| `i10_index` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `mean_citedness_2yr` | NUMERIC(10, 4) | SÍ |  |  |  |  | Pendiente de validar | |
| `topics` | JSONB | SÍ |  |  |  |  | Pendiente de validar | |
| `counts_by_year` | JSONB | SÍ |  |  |  |  | Pendiente de validar | |
| `ods` | JSONB | SÍ |  |  |  |  | Objetivos de Desarrollo Sostenible (OpenAlex sustainable_development_goals) | |
| `apc_usd` | INTEGER | SÍ |  |  |  |  | APC en USD reportado por OpenAlex | |
| `apc_moneda` | VARCHAR(10) | SÍ |  |  |  |  | Moneda original del APC (OpenAlex apc_prices[0]) | |
| `apc_precio` | NUMERIC(10, 2) | SÍ |  |  |  |  | Precio original del APC en su moneda | |
| `raw_data` | JSONB | SÍ |  |  |  |  | Respuesta completa de la fuente (JSON) | |
| `extraido_en` | TIMESTAMP | SÍ |  |  | NOW() |  | Fecha/hora de la última extracción o actualización del registro | |

## pais

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `codigo` | CHAR(2) | NO | SÍ |  |  |  | Pendiente de validar | |
| `nombre_es` | VARCHAR(100) | NO |  |  |  |  | Pendiente de validar | |
| `nombre_en` | VARCHAR(100) | NO |  |  |  |  | Pendiente de validar | |

## log_extraccion

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `fuente` | VARCHAR(50) | NO |  |  |  |  | Nombre lógico de la fuente/ETL | |
| `query` | VARCHAR(200) | SÍ |  |  |  |  | Pendiente de validar | |
| `estado` | VARCHAR(50) | SÍ |  |  |  |  | Estado (log: exitoso|parcial) | |
| `registros` | INTEGER | SÍ |  |  | 0 |  | Cantidad de registros guardados | |
| `mensaje` | TEXT | SÍ |  |  |  |  | Resumen de la ejecución | |
| `ejecutado_en` | TIMESTAMP | SÍ |  |  | NOW() |  | Fecha/hora de ejecución | |

## revista_issn_index

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `issn` | VARCHAR(20) | NO | SÍ |  |  |  | ISSN (formato según fuente: con o sin guion) | |
| `openalex_record_id` | INTEGER | NO |  | openalex_records.id |  |  | Pendiente de validar | |
| `issn_l` | VARCHAR(20) | SÍ |  |  |  |  | ISSN-L (enlazante) | |
| `display_name` | VARCHAR(500) | SÍ |  |  |  |  | Título de la revista (OpenAlex) | |

## scopus_records

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `source_id` | VARCHAR(50) | NO |  |  |  | UNIQUE | Identificador de la revista en la fuente (Scopus/SCImago) | |
| `issn` | VARCHAR(20) | SÍ |  |  |  |  | ISSN (formato según fuente: con o sin guion) | |
| `eissn` | VARCHAR(20) | SÍ |  |  |  |  | ISSN electrónico | |
| `titulo` | VARCHAR(500) | SÍ |  |  |  |  | Título de la revista | |
| `editorial` | VARCHAR(300) | SÍ |  |  |  |  | Editorial / publisher | |
| `cobertura_inicio` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `cobertura_fin` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `open_access` | BOOLEAN | SÍ |  |  |  |  | Indicador de acceso abierto según la fuente | |
| `sjr` | NUMERIC(10,3) | SÍ |  |  |  |  | SCImago Journal Rank | |
| `sjr_anio` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `snip` | NUMERIC(10,3) | SÍ |  |  |  |  | Pendiente de validar | |
| `snip_anio` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `cite_score` | NUMERIC(10,1) | SÍ |  |  |  |  | Pendiente de validar | |
| `cite_score_anio` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `areas_tematicas` | JSONB | SÍ |  |  |  |  | Áreas temáticas de la fuente (JSON) | |
| `datos_anuales` | JSONB | SÍ |  |  |  |  | Pendiente de validar | |
| `raw_data` | JSONB | SÍ |  |  |  |  | Respuesta completa de la fuente (JSON) | |
| `extraido_en` | TIMESTAMP | SÍ |  |  | NOW() |  | Fecha/hora de la última extracción o actualización del registro | |

## scimago_records

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `source_id` | VARCHAR(200) | NO |  |  |  | UNIQUE | Identificador de la revista en la fuente (Scopus/SCImago) | |
| `titulo` | VARCHAR(500) | SÍ |  |  |  |  | Título de la revista | |
| `tipo` | VARCHAR(100) | SÍ |  |  |  |  | Pendiente de validar | |
| `issn_print` | VARCHAR(20) | SÍ |  |  |  |  | ISSN impreso | |
| `eissn` | VARCHAR(20) | SÍ |  |  |  |  | ISSN electrónico | |
| `editorial` | VARCHAR(300) | SÍ |  |  |  |  | Editorial / publisher | |
| `pais` | VARCHAR(100) | SÍ |  |  |  |  | País de la revista (texto de la fuente) | |
| `region` | VARCHAR(100) | SÍ |  |  |  |  | Pendiente de validar | |
| `open_access` | BOOLEAN | SÍ |  |  |  |  | Indicador de acceso abierto según la fuente | |
| `coverage` | VARCHAR(200) | SÍ |  |  |  |  | Cobertura en texto ('2007-2026; 1995-1997') | |
| `areas_tematicas` | JSONB | SÍ |  |  |  |  | Áreas temáticas de la fuente (JSON) | |
| `extraido_en` | TIMESTAMP | SÍ |  |  | NOW() |  | Fecha/hora de la última extracción o actualización del registro | |

## scimago_anual

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `source_id` | VARCHAR(200) | NO |  | scimago_records.source_id |  |  | Identificador de la revista en la fuente (Scopus/SCImago) | |
| `anio` | INTEGER | NO |  |  |  |  | Año de la métrica | |
| `cuartil` | VARCHAR(5) | SÍ |  |  |  |  | Cuartil SJR (Q1–Q4) | |
| `sjr` | NUMERIC(10,3) | SÍ |  |  |  |  | SCImago Journal Rank | |
| `h_index` | INTEGER | SÍ |  |  |  |  | Índice H | |
| `total_docs` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `total_docs_3years` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `total_citas_3years` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `citas_por_doc` | NUMERIC(10,3) | SÍ |  |  |  |  | Pendiente de validar | |
| `categorias` | JSONB | SÍ |  |  |  |  | Pendiente de validar | |

Restricciones de tabla: `UNIQUE(source_id, anio)`

## scopus_excelmar

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `source_id` | VARCHAR(50) | NO |  |  |  | UNIQUE | Identificador de la revista en la fuente (Scopus/SCImago) | |
| `titulo` | VARCHAR(500) | SÍ |  |  |  |  | Título de la revista | |
| `issn` | VARCHAR(20) | SÍ |  |  |  |  | ISSN (formato según fuente: con o sin guion) | |
| `eissn` | VARCHAR(20) | SÍ |  |  |  |  | ISSN electrónico | |
| `activa` | BOOLEAN | SÍ |  |  |  |  | Pendiente de validar | |
| `coverage` | TEXT | SÍ |  |  |  |  | Cobertura en texto ('2007-2026; 1995-1997') | |
| `descontinuada_scopus` | BOOLEAN | SÍ |  |  |  |  | Pendiente de validar | |
| `idiomas` | VARCHAR(200) | SÍ |  |  |  |  | Pendiente de validar | |
| `medline` | BOOLEAN | SÍ |  |  |  |  | Pendiente de validar | |
| `open_access` | VARCHAR(50) | SÍ |  |  |  |  | Indicador de acceso abierto según la fuente | |
| `articles_in_press` | BOOLEAN | SÍ |  |  |  |  | Pendiente de validar | |
| `source_type` | VARCHAR(50) | SÍ |  |  |  |  | Pendiente de validar | |
| `editorial` | VARCHAR(300) | SÍ |  |  |  |  | Editorial / publisher | |
| `asjc_codes` | VARCHAR(500) | SÍ |  |  |  |  | Códigos ASJC separados por ';' (fuente para cascada QS) | |
| `areas_tematicas` | JSONB | SÍ |  |  |  |  | Áreas temáticas de la fuente (JSON) | |
| `extraido_en` | TIMESTAMP | SÍ |  |  | NOW() |  | Fecha/hora de la última extracción o actualización del registro | |

## latindex_records

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `issn_busqueda` | VARCHAR(20) | SÍ |  |  |  | UNIQUE | ISSN usado como clave de búsqueda/upsert (o 'FOLIO-<n>' en Latindex Excel) | |
| `folio` | VARCHAR(20) | SÍ |  |  |  |  | Folio Latindex | |
| `titulo` | VARCHAR(500) | SÍ |  |  |  |  | Título de la revista | |
| `pais` | VARCHAR(100) | SÍ |  |  |  |  | País de la revista (texto de la fuente) | |
| `situacion` | VARCHAR(50) | SÍ |  |  |  |  | Pendiente de validar | |
| `anio_inicio` | INTEGER | SÍ |  |  |  |  | Año de inicio | |
| `anio_termino` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `frecuencia` | VARCHAR(100) | SÍ |  |  |  |  | Periodicidad de publicación | |
| `otros_titulos` | VARCHAR(500) | SÍ |  |  |  |  | Pendiente de validar | |
| `issn` | VARCHAR(20) | SÍ |  |  |  |  | ISSN (formato según fuente: con o sin guion) | |
| `idioma` | VARCHAR(200) | SÍ |  |  |  |  | Pendiente de validar | |
| `tema` | VARCHAR(200) | SÍ |  |  |  |  | Pendiente de validar | |
| `subtema` | VARCHAR(200) | SÍ |  |  |  |  | Pendiente de validar | |
| `organismo_responsable` | VARCHAR(500) | SÍ |  |  |  |  | Pendiente de validar | |
| `editorial` | VARCHAR(300) | SÍ |  |  |  |  | Editorial / publisher | |
| `ciudad` | VARCHAR(100) | SÍ |  |  |  |  | Pendiente de validar | |
| `estado_provincia` | VARCHAR(100) | SÍ |  |  |  |  | Pendiente de validar | |
| `correo` | VARCHAR(200) | SÍ |  |  |  |  | Correo de contacto publicado por la fuente (dato de contacto institucional) | |
| `datos_contacto` | VARCHAR(300) | SÍ |  |  |  |  | Pendiente de validar | |
| `naturaleza_publicacion` | VARCHAR(200) | SÍ |  |  |  |  | Pendiente de validar | |
| `naturaleza_organismo` | VARCHAR(200) | SÍ |  |  |  |  | Pendiente de validar | |
| `indizaciones` | TEXT | SÍ |  |  |  |  | Pendiente de validar | |
| `derechos_uso` | VARCHAR(300) | SÍ |  |  |  |  | Pendiente de validar | |
| `cargos` | VARCHAR(300) | SÍ |  |  |  |  | Pendiente de validar | |
| `arbitrada` | BOOLEAN | SÍ |  |  |  |  | Pendiente de validar | |
| `acceso_abierto` | BOOLEAN | SÍ |  |  |  |  | Indicador de acceso abierto (Latindex) | |
| `centro_acopio` | VARCHAR(100) | SÍ |  |  |  |  | Pendiente de validar | |
| `fecha_ingreso` | VARCHAR(20) | SÍ |  |  |  |  | Pendiente de validar | |
| `fecha_modificacion` | VARCHAR(20) | SÍ |  |  |  |  | Pendiente de validar | |
| `extraido_en` | TIMESTAMP | SÍ |  |  | NOW() |  | Fecha/hora de la última extracción o actualización del registro | |
| ⚠ `titulo_abreviado` | ? | ? | | | | | Usada por `postgresql_adapter.py` | **No está en el DDL**; existe solo si se creó a mano en la BD |
| ⚠ `pais_revista` | ? | ? | | | | | Usada por `postgresql_adapter.py` | **No está en el DDL**; existe solo si se creó a mano en la BD |
| ⚠ `notas` | ? | ? | | | | | Usada por `postgresql_adapter.py` | **No está en el DDL**; existe solo si se creó a mano en la BD |
| ⚠ `titulo_anterior` | ? | ? | | | | | Usada por `postgresql_adapter.py` | **No está en el DDL**; existe solo si se creó a mano en la BD |
| ⚠ `titulo_posterior` | ? | ? | | | | | Usada por `postgresql_adapter.py` | **No está en el DDL**; existe solo si se creó a mano en la BD |

## scopus_coverage

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `source_id` | VARCHAR(50) | NO |  | scopus_excelmar.source_id |  |  | Identificador de la revista en la fuente (Scopus/SCImago) | |
| `anio_inicio` | INTEGER | SÍ |  |  |  |  | Año de inicio | |
| `anio_fin` | INTEGER | SÍ |  |  |  |  | Año fin del tramo de cobertura | |

Restricciones de tabla: `UNIQUE(source_id, anio_inicio, anio_fin)`

## issn_portal_records

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `issn_busqueda` | VARCHAR(20) | SÍ |  |  |  | UNIQUE | ISSN usado como clave de búsqueda/upsert (o 'FOLIO-<n>' en Latindex Excel) | |
| `issn` | VARCHAR(20) | SÍ |  |  |  |  | ISSN (formato según fuente: con o sin guion) | |
| `issn_l` | VARCHAR(20) | SÍ |  |  |  |  | ISSN-L (enlazante) | |
| `titulo` | VARCHAR(500) | SÍ |  |  |  |  | Título de la revista | |
| `tipo` | VARCHAR(100) | SÍ |  |  |  |  | Pendiente de validar | |
| `frecuencia` | VARCHAR(100) | SÍ |  |  |  |  | Periodicidad de publicación | |
| `fechas_publicacion` | VARCHAR(100) | SÍ |  |  |  |  | Pendiente de validar | |
| `estado` | VARCHAR(50) | SÍ |  |  |  |  | Estado (log: exitoso|parcial) | |
| `pais` | VARCHAR(100) | SÍ |  |  |  |  | País de la revista (texto de la fuente) | |
| `idioma` | VARCHAR(200) | SÍ |  |  |  |  | Pendiente de validar | |
| `subjects` | TEXT | SÍ |  |  |  |  | Pendiente de validar | |
| `archival_status` | TEXT | SÍ |  |  |  |  | Pendiente de validar | |
| `fecha_creacion` | VARCHAR(20) | SÍ |  |  |  |  | Pendiente de validar | |
| `fecha_modificacion` | VARCHAR(20) | SÍ |  |  |  |  | Pendiente de validar | |
| `centro_responsable` | VARCHAR(100) | SÍ |  |  |  |  | Pendiente de validar | |
| `extraido_en` | TIMESTAMP | SÍ |  |  | NOW() |  | Fecha/hora de la última extracción o actualización del registro | |

## fuente_cobertura

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `issn_busqueda` | VARCHAR(20) | NO |  | issn_portal_records.issn_busqueda |  |  | ISSN usado como clave de búsqueda/upsert (o 'FOLIO-<n>' en Latindex Excel) | |
| `nombre` | VARCHAR(100) | SÍ |  |  |  |  | Nombre | |
| `url` | VARCHAR(500) | SÍ |  |  |  |  | Pendiente de validar | |
| ⚠ `fuente_id` | ? | ? | | | | | Usada por `postgresql_adapter.py` | **No está en el DDL**; existe solo si se creó a mano en la BD |

Restricciones de tabla: `UNIQUE(issn_busqueda, nombre)`

## doaj_records

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `doaj_id` | VARCHAR(100) | SÍ |  |  |  | UNIQUE | Pendiente de validar | |
| `eissn` | VARCHAR(20) | SÍ |  |  |  |  | ISSN electrónico | |
| `pissn` | VARCHAR(20) | SÍ |  |  |  |  | ISSN impreso (DOAJ) | |
| `titulo` | VARCHAR(500) | SÍ |  |  |  |  | Título de la revista | |
| `editorial` | VARCHAR(300) | SÍ |  |  |  |  | Editorial / publisher | |
| `pais` | VARCHAR(100) | SÍ |  |  |  |  | País de la revista (texto de la fuente) | |
| `idiomas` | TEXT | SÍ |  |  |  |  | Pendiente de validar | |
| `subjects` | TEXT | SÍ |  |  |  |  | Pendiente de validar | |
| `licencia` | VARCHAR(100) | SÍ |  |  |  |  | Pendiente de validar | |
| `tiene_apc` | BOOLEAN | SÍ |  |  |  |  | Pendiente de validar | |
| `apc_max` | JSONB | SÍ |  |  |  |  | Texto APC DOAJ ('1590 EUR; 1890 USD') | |
| `apc_url` | VARCHAR(500) | SÍ |  |  |  |  | Pendiente de validar | |
| `anio_inicio_oa` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `tipo_revision` | VARCHAR(200) | SÍ |  |  |  |  | Pendiente de validar | |
| `keywords` | TEXT | SÍ |  |  |  |  | Pendiente de validar | |
| `created_date` | VARCHAR(30) | SÍ |  |  |  |  | Pendiente de validar | |
| `last_updated` | VARCHAR(30) | SÍ |  |  |  |  | Pendiente de validar | |
| `extraido_en` | TIMESTAMP | SÍ |  |  | NOW() |  | Fecha/hora de la última extracción o actualización del registro | |

## revistas_logs

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `issn` | VARCHAR(20) | SÍ |  |  |  |  | ISSN (formato según fuente: con o sin guion) | |
| `eissn` | VARCHAR(20) | SÍ |  |  |  |  | ISSN electrónico | |
| `fuente` | VARCHAR(50) | SÍ |  |  |  |  | Nombre lógico de la fuente/ETL | |
| `campo` | VARCHAR(100) | SÍ |  |  |  |  | Campo modificado | |
| `valor_anterior` | TEXT | SÍ |  |  |  |  | Valor previo | |
| `valor_nuevo` | TEXT | SÍ |  |  |  |  | Valor nuevo | |
| `fecha_cambio` | TIMESTAMP | SÍ |  |  | NOW() |  | Pendiente de validar | |

## publindex_revistas

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `nombre` | TEXT | NO |  |  |  |  | Nombre | |
| `email` | TEXT | SÍ |  |  |  |  | Correo de contacto publicado por la fuente | |
| `url_web` | TEXT | SÍ |  |  |  |  | Pendiente de validar | |
| `clasificacion_actual` | VARCHAR(5) | SÍ |  |  |  |  | Categoría Publindex vigente (A1, A2, B, C) | |
| `fecha_extraccion` | TIMESTAMPTZ | SÍ |  |  | NOW() |  | Pendiente de validar | |

Restricciones de tabla: `CONSTRAINT uq_publindex_revista_nombre UNIQUE (nombre)`

## publindex_issns

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `revista_id` | INT | NO |  | publindex_revistas.id |  | ON DELETE CASCADE | FK a publindex_revistas.id | |
| `issn` | TEXT | NO |  |  |  |  | ISSN (formato según fuente: con o sin guion) | |

Restricciones de tabla: `CONSTRAINT uq_publindex_issn UNIQUE (revista_id, issn)`

## publindex_instituciones

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `revista_id` | INT | NO |  | publindex_revistas.id |  | ON DELETE CASCADE | FK a publindex_revistas.id | |
| `nombre` | TEXT | NO |  |  |  |  | Nombre | |

Restricciones de tabla: `CONSTRAINT uq_publindex_institucion UNIQUE (revista_id, nombre)`

## publindex_historial

Origen DDL: `scripts/crear_tablas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `revista_id` | INT | NO |  | publindex_revistas.id |  | ON DELETE CASCADE | FK a publindex_revistas.id | |
| `ibn` | TEXT | SÍ |  |  |  |  | Identificador de convocatoria Publindex | |
| `clasificacion` | VARCHAR(10) | SÍ |  |  |  |  | Categoría Publindex en la convocatoria | |
| `issn` | TEXT | SÍ |  |  |  |  | ISSN (formato según fuente: con o sin guion) | |
| `vigencia` | TEXT | SÍ |  |  |  |  | Periodo de vigencia (texto libre de la fuente) | |

## latindex_catalogo

Origen DDL: `scripts/migration_latindex_catalogo.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `folio` | VARCHAR(20) | NO |  |  |  | UNIQUE | Folio Latindex | |
| `titulo` | VARCHAR(500) | SÍ |  |  |  |  | Título de la revista | |
| `titulo_abreviado` | TEXT (ALTER en migration_latindex_catalogo_fix_lengths.sql) | SÍ |  |  |  |  | Pendiente de validar | |
| `pais` | VARCHAR(100) | SÍ |  |  |  |  | País de la revista (texto de la fuente) | |
| `pais_revista` | VARCHAR(100) | SÍ |  |  |  |  | Pendiente de validar | |
| `situacion` | VARCHAR(50) | SÍ |  |  |  |  | Pendiente de validar | |
| `anio_inicio` | INTEGER | SÍ |  |  |  |  | Año de inicio | |
| `anio_termino` | INTEGER | SÍ |  |  |  |  | Pendiente de validar | |
| `frecuencia` | VARCHAR(100) | SÍ |  |  |  |  | Periodicidad de publicación | |
| `otros_titulos` | TEXT (ALTER en migration_latindex_catalogo_fix_lengths.sql) | SÍ |  |  |  |  | Pendiente de validar | |
| `issn` | VARCHAR(20) | SÍ |  |  |  |  | ISSN (formato según fuente: con o sin guion) | |
| `eissn` | VARCHAR(20) | SÍ |  |  |  |  | ISSN electrónico | |
| `idioma` | TEXT (ALTER en migration_latindex_catalogo_fix_lengths2.sql) | SÍ |  |  |  |  | Pendiente de validar | |
| `tema` | TEXT (ALTER en migration_latindex_catalogo_fix_lengths2.sql) | SÍ |  |  |  |  | Pendiente de validar | |
| `subtema` | TEXT (ALTER en migration_latindex_catalogo_fix_lengths2.sql) | SÍ |  |  |  |  | Pendiente de validar | |
| `organismo_responsable` | TEXT (ALTER en migration_latindex_catalogo_fix_lengths.sql) | SÍ |  |  |  |  | Pendiente de validar | |
| `editorial` | TEXT (ALTER en migration_latindex_catalogo_fix_lengths.sql) | SÍ |  |  |  |  | Editorial / publisher | |
| `ciudad` | VARCHAR(100) | SÍ |  |  |  |  | Pendiente de validar | |
| `estado_provincia` | VARCHAR(100) | SÍ |  |  |  |  | Pendiente de validar | |
| `correo` | TEXT (ALTER en migration_latindex_catalogo_fix_lengths2.sql) | SÍ |  |  |  |  | Correo de contacto publicado por la fuente (dato de contacto institucional) | |
| `datos_contacto` | TEXT (ALTER en migration_latindex_catalogo_fix_lengths.sql) | SÍ |  |  |  |  | Pendiente de validar | |
| `naturaleza_publicacion` | TEXT (ALTER en migration_latindex_catalogo_fix_lengths2.sql) | SÍ |  |  |  |  | Pendiente de validar | |
| `naturaleza_organismo` | TEXT (ALTER en migration_latindex_catalogo_fix_lengths2.sql) | SÍ |  |  |  |  | Pendiente de validar | |
| `derechos_uso` | TEXT (ALTER en migration_latindex_catalogo_fix_lengths.sql) | SÍ |  |  |  |  | Pendiente de validar | |
| `cargos` | TEXT (ALTER en migration_latindex_catalogo_fix_lengths.sql) | SÍ |  |  |  |  | Pendiente de validar | |
| `arbitrada` | BOOLEAN | SÍ |  |  |  |  | Pendiente de validar | |
| `acceso_abierto` | BOOLEAN | SÍ |  |  |  |  | Indicador de acceso abierto (Latindex) | |
| `centro_acopio` | VARCHAR(100) | SÍ |  |  |  |  | Pendiente de validar | |
| `fecha_ingreso` | VARCHAR(20) | SÍ |  |  |  |  | Pendiente de validar | |
| `fecha_modificacion` | VARCHAR(20) | SÍ |  |  |  |  | Pendiente de validar | |
| `notas` | TEXT | SÍ |  |  |  |  | Pendiente de validar | |
| `titulo_anterior` | TEXT (ALTER en migration_latindex_catalogo_fix_lengths.sql) | SÍ |  |  |  |  | Pendiente de validar | |
| `titulo_posterior` | TEXT (ALTER en migration_latindex_catalogo_fix_lengths.sql) | SÍ |  |  |  |  | Pendiente de validar | |
| `url_revista` | TEXT | SÍ |  |  |  |  | Pendiente de validar | |
| `en_catalogo` | BOOLEAN | SÍ |  |  | TRUE |  | Pendiente de validar | |
| `extraido_en` | TIMESTAMP | SÍ |  |  | NOW() |  | Fecha/hora de la última extracción o actualización del registro | |

## latindex_indices

Origen DDL: `scripts/migration_latindex_catalogo.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `nombre` | TEXT | NO |  |  |  | UNIQUE | Nombre | |

## latindex_catalogo_indizaciones

Origen DDL: `scripts/migration_latindex_catalogo.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `catalogo_id` | INTEGER | NO | SÍ (compuesta) | latindex_catalogo.id |  | ON DELETE CASCADE | FK a latindex_catalogo.id | |
| `indice_id` | INTEGER | NO | SÍ (compuesta) | latindex_indices.id |  | ON DELETE CASCADE | FK a latindex_indices.id | |

Restricciones de tabla: `PRIMARY KEY (catalogo_id, indice_id)`

## publindex_homologadas

Origen DDL: `scripts/migration_publindex_homologadas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `homologada_id` | INTEGER | NO |  |  |  | UNIQUE | ID de la revista homologada en la API de Publindex | |
| `titulo` | TEXT | SÍ |  |  |  |  | Título de la revista | |
| `issn_print` | VARCHAR(20) | SÍ |  |  |  |  | ISSN impreso | |
| `issn_e` | VARCHAR(20) | SÍ |  |  |  |  | ISSN electrónico (Publindex homologadas) | |
| `extraido_en` | TIMESTAMP | SÍ |  |  | NOW() |  | Fecha/hora de la última extracción o actualización del registro | |

## publindex_homologadas_historial

Origen DDL: `scripts/migration_publindex_homologadas.sql`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `homologada_id` | INTEGER | NO |  | publindex_homologadas.homologada_id |  | ON DELETE CASCADE | ID de la revista homologada en la API de Publindex | |
| `calificacion` | VARCHAR(10) | SÍ |  |  |  |  | Calificación homologada (A1, A2, B, C) | |
| `vigencia` | TEXT | SÍ |  |  |  |  | Periodo de vigencia (texto libre de la fuente) | |
| `sires` | TEXT | SÍ |  |  |  |  | Pendiente de validar | |

## qs_broad_faculty_area

Origen DDL: `scripts/cargar_qs_asjc.py`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `nombre` | VARCHAR(100) | NO |  |  |  | UNIQUE | Nombre | |

## qs_subject_area

Origen DDL: `scripts/cargar_qs_asjc.py`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `id` | SERIAL | NO | SÍ |  |  |  | Identificador interno autoincremental | |
| `nombre` | VARCHAR(200) | NO |  |  |  | UNIQUE | Nombre | |

## asjc_classification

Origen DDL: `scripts/cargar_qs_asjc.py`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `asjc_code` | CHAR(4) | NO | SÍ |  |  |  | Código ASJC de 4 dígitos | |
| `asjc_subject_name` | VARCHAR(200) | NO |  |  |  |  | Pendiente de validar | |

## qs_subject_broad

Origen DDL: `scripts/cargar_qs_asjc.py`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `qs_subject_id` | INTEGER | NO | SÍ (compuesta) | qs_subject_area.id |  | ON DELETE CASCADE | FK a qs_subject_area.id | |
| `broad_id` | INTEGER | NO | SÍ (compuesta) | qs_broad_faculty_area.id |  | ON DELETE CASCADE | FK a qs_broad_faculty_area.id | |

Restricciones de tabla: `PRIMARY KEY (qs_subject_id, broad_id)`

## asjc_qs_subject

Origen DDL: `scripts/cargar_qs_asjc.py`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `asjc_code` | CHAR(4) | NO | SÍ (compuesta) | asjc_classification.asjc_code |  | ON DELETE CASCADE | Código ASJC de 4 dígitos | |
| `qs_subject_id` | INTEGER | NO | SÍ (compuesta) | qs_subject_area.id |  | ON DELETE CASCADE | FK a qs_subject_area.id | |

Restricciones de tabla: `PRIMARY KEY (asjc_code, qs_subject_id)`

## revista_asjc

Origen DDL: `scripts/cargar_qs_asjc.py`.

| Columna | Tipo | Nulo | PK | FK | Default | Restricciones | Descripción funcional | Observaciones |
|---|---|---|---|---|---|---|---|---|
| `source_id` | VARCHAR(50) | NO | SÍ (compuesta) | scopus_excelmar.source_id |  | ON DELETE CASCADE | Identificador de la revista en la fuente (Scopus/SCImago) | |
| `asjc_code` | CHAR(4) | NO | SÍ (compuesta) | asjc_classification.asjc_code |  | ON DELETE CASCADE | Código ASJC de 4 dígitos | |

Restricciones de tabla: `PRIMARY KEY (source_id, asjc_code)`

## Tablas referenciadas por el código sin DDL versionado

| Tabla | Dónde se usa | Estado |
|---|---|---|
| `fuente` | `PostgreSQLAdapter.save_fuente_cobertura` (INSERT/SELECT) | No encontrado en DDL — Pendiente de validar en BD |
| `scimago_revista_area` | `scripts/indexes_filtrar.sql`, `scripts/aplicar_indexes.py`; ARQUITECTURA.md la declara histórica | No encontrado en DDL — Pendiente de validar |
| `scimago_areas` | Solo mencionada en `ARQUITECTURA.md` | No encontrado en DDL ni en código activo |
