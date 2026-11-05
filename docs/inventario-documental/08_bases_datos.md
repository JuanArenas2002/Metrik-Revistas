# 08. Inventario de bases de datos

> Fuente de evidencia: DDL versionado y código del adaptador. **No hubo conexión a ninguna base de datos durante el levantamiento.** Todo lo que dependa del estado real de la BD está marcado como *Pendiente de validación*.

## 1. Ficha de la base de datos

| Campo | Valor | Estado |
|---|---|---|
| Nombre lógico | `metrik_revistas` (en el ejemplo de [`.env.example`](../../.env.example) y el README); `revistas` en ARQUITECTURA.md; `revistas_cien` en un `.env` histórico | Inferido: el nombre real del ambiente productivo está **pendiente de validación** |
| Motor | PostgreSQL (driver `psycopg2-binary==2.9.13`, funciones `LATERAL`, `JSONB`, `DISTINCT ON`, `regexp_split_to_table`) | Verificado |
| Versión del motor | No declarada en ningún archivo | No encontrado |
| Finalidad | Repositorio consolidado de revistas científicas y sus métricas (SCImago, Scopus, OpenAlex, Latindex, DOAJ, Portal ISSN, Publindex) | Verificado |
| Ambiente | Desarrollo local (`localhost:5432` en ejemplos). Producción: sin evidencia | Pendiente de validación |
| Componentes que acceden | API FastAPI (todos los routers), `main.py`, scripts de `scripts/`, `limpiar_homologadas.py` | Verificado |
| Método de conexión | `psycopg2.pool.ThreadedConnectionPool` con DSN en `DATABASE_URL`; `DB_POOL_MIN` (def. 1) y `DB_POOL_MAX` (def. 10); keepalives TCP; `client_encoding=UTF8` — [`config/db_pool.py`](../../config/db_pool.py) | Verificado |
| ORM | **Ninguno.** SQL manual en [`postgresql_adapter.py`](../../adapters/outbound/database/postgresql_adapter.py) (2.683 líneas) | Verificado |
| Transacciones | `PostgreSQLUnitOfWork`: commit al salir sin excepción, rollback si hay excepción — [`postgresql_unit_of_work.py`](../../adapters/outbound/database/postgresql_unit_of_work.py); probado en `tests/unit/test_unit_of_work_rollback.py` | Verificado |
| Herramienta de migraciones | **Ninguna** (no hay Alembic ni similar). Scripts SQL idempotentes que se ejecutan a mano con `psql` | Verificado |
| Respaldo | No existe script, documento ni configuración de respaldo. `.gitignore` excluye `revistas.dump`, lo que sugiere que se han hecho dumps manuales | No encontrado / Inferido |
| Administrador / DBA | — | Pendiente de validación |

## 2. Scripts de esquema (orden de aplicación)

El orden no está escrito en un solo lugar; se reconstruye de README, ARQUITECTURA.md y las dependencias de FK.

| # | Script | Qué hace | Idempotente | Escribe datos |
|---|---|---|---|---|
| 1 | [`scripts/crear_tablas.sql`](../../scripts/crear_tablas.sql) | 19 tablas base + índices + 40 países en `pais` | Sí (`IF NOT EXISTS`, `ON CONFLICT DO NOTHING`) | Sí (`pais`) |
| 2 | [`scripts/migration_latindex_catalogo.sql`](../../scripts/migration_latindex_catalogo.sql) | `latindex_catalogo`, `latindex_indices`, `latindex_catalogo_indizaciones` | Sí | No |
| 3 | [`scripts/migration_latindex_catalogo_fix_lengths.sql`](../../scripts/migration_latindex_catalogo_fix_lengths.sql) y `..._fix_lengths2.sql` | `ALTER COLUMN ... TYPE TEXT` | Sí (re-aplicar no rompe) | No |
| 4 | [`scripts/migration_publindex_homologadas.sql`](../../scripts/migration_publindex_homologadas.sql) | `publindex_homologadas`, `publindex_homologadas_historial` | Sí | No |
| 5 | [`scripts/cargar_qs_asjc.py`](../../scripts/cargar_qs_asjc.py) | DDL de 6 tablas QS/ASJC + carga desde `scripts/data/asjc_qs_classifications.json` + llenado de `revista_asjc` desde `scopus_excelmar` | Sí (`ON CONFLICT DO NOTHING`); `--reset-revista-asjc` borra la tabla puente | Sí |
| 6 | [`scripts/indexes_filtrar.sql`](../../scripts/indexes_filtrar.sql) vía [`scripts/aplicar_indexes.py`](../../scripts/aplicar_indexes.py) | Índices de rendimiento para `/revistas/filtrar` | Sí | No (crea índices) |
| 7 | [`scripts/indexes_issn_normalizado.sql`](../../scripts/indexes_issn_normalizado.sql) | Índices funcionales `REPLACE(issn,'-','')` + `ANALYZE` | Sí | No |

> El paso 6 referencia `scimago_revista_area`, que no se crea en ningún script (ver §3). Si la tabla no existe en la BD, `indexes_filtrar.sql` falla en esa sentencia.

## 3. Divergencias entre DDL y código

**Hallazgo verificado (H-03).** El DDL versionado **no reproduce** el esquema que el código necesita. Si se crea una base nueva solo con los scripts, varios ETL fallan.

| # | Objeto | El DDL dice | El código usa | Efecto si se crea la BD desde cero | Evidencia |
|---|---|---|---|---|---|
| D1 | `latindex_records` | No tiene `titulo_abreviado`, `pais_revista`, `notas`, `titulo_anterior`, `titulo_posterior` | `save_latindex` las inserta; `_buscar_base_scimago` lee `l.notas` | Falla `POST /etl/latindex`, `POST /etl/latindex-excel` **y `GET /revistas/{issn}`** (lee `l.notas`) | `postgresql_adapter.py:456-533`, `:942-1029` |
| D2 | `fuente` | No existe | `save_fuente_cobertura` hace INSERT/SELECT | Falla el guardado de cobertura en el ETL de Portal ISSN | `postgresql_adapter.py:745-771` |
| D3 | `fuente_cobertura` | Columnas `(issn_busqueda, nombre, url)`, `UNIQUE(issn_busqueda, nombre)` | Inserta `(issn_busqueda, fuente_id, url)` con `ON CONFLICT (issn_busqueda, fuente_id)` | Igual que D2 | `crear_tablas.sql`, `postgresql_adapter.py:764-768` |
| D4 | `scimago_revista_area`, `scimago_areas` | No existen | Solo índices (`indexes_filtrar.sql`) y `ANALYZE` en `aplicar_indexes.py`; ARQUITECTURA.md las declara "históricas" | Falla `aplicar_indexes.py` | `scripts/indexes_filtrar.sql:16-22` |
| D5 | Nombre `scopus_excelMar` | Sin comillas, PostgreSQL lo guarda como `scopus_excelmar` | El código usa las dos formas | Sin efecto (equivalen) | — |

**Inferencia:** como la API está en uso (lo confirman las ramas `produccion` y los consumidores en Metri-K-app), la base real casi seguro tiene estas columnas y tablas creadas a mano. **Pendiente de validación:** sacar un `pg_dump --schema-only` del ambiente real y compararlo con los scripts.

## 4. Entidades por dominio

29 tablas en el DDL versionado, más 2 que solo usa el código (`fuente`, `scimago_revista_area`). El detalle columna por columna está en [09_diccionario_datos.md](09_diccionario_datos.md).

| Dominio | Tablas | Clave de negocio | Escrita por |
|---|---|---|---|
| OpenAlex | `openalex_records`, `revista_issn_index` | `openalex_id` (UNIQUE); `revista_issn_index.issn` (PK) | ETL OpenAlex, `scripts/reprocesar_apc_openalex.py`, `scripts/backfill_apc_moneda.py` |
| Scopus API | `scopus_records` | `source_id` | ETL Scopus API |
| Scopus Excel | `scopus_excelmar`, `scopus_coverage`, `revista_asjc` | `source_id`; `(source_id, anio_inicio, anio_fin)` | ETL Scopus Excel; `revista_asjc` **solo** por `cargar_qs_asjc.py` |
| SCImago | `scimago_records`, `scimago_anual` | `source_id`; `(source_id, anio)` | ETL SCImago CSV, SCImago scraper |
| Latindex | `latindex_records` | `issn_busqueda` (o `FOLIO-<n>`) | ETL Latindex por ISSN y Latindex Excel |
| Latindex catálogo | `latindex_catalogo`, `latindex_indices`, `latindex_catalogo_indizaciones` | `folio`; `nombre` | Scraper de catálogo Latindex |
| Portal ISSN | `issn_portal_records`, `fuente_cobertura`, (`fuente`) | `issn_busqueda` | ETL Portal ISSN |
| DOAJ | `doaj_records` | `doaj_id` | ETL DOAJ CSV |
| Publindex clasificadas | `publindex_revistas`, `publindex_issns`, `publindex_instituciones`, `publindex_historial` | `publindex_revistas.nombre` (UNIQUE) | Scraper Publindex (Selenium) |
| Publindex homologadas | `publindex_homologadas`, `publindex_homologadas_historial` | `homologada_id` | Scraper de la API de homologadas |
| Catálogo QS/ASJC | `qs_broad_faculty_area`, `qs_subject_area`, `asjc_classification`, `qs_subject_broad`, `asjc_qs_subject` | nombres / `asjc_code` | `cargar_qs_asjc.py` |
| Referencia | `pais` | `codigo` (ISO-2) | `crear_tablas.sql` (seed) |
| Auditoría | `log_extraccion`, `revistas_logs` | — | Todos los ETL (`log_extraccion`); solo Portal ISSN registra cambios en `revistas_logs` |

## 5. Relaciones

**FK confirmadas en el DDL** (17, en 12 relaciones): `revista_issn_index→openalex_records`, `scimago_anual→scimago_records`, `scopus_coverage→scopus_excelmar`, `fuente_cobertura→issn_portal_records`, `publindex_issns/instituciones/historial→publindex_revistas` (CASCADE), `publindex_homologadas_historial→publindex_homologadas` (CASCADE), `latindex_catalogo_indizaciones→latindex_catalogo/latindex_indices` (CASCADE), `qs_subject_broad→qs_subject_area/qs_broad_faculty_area`, `asjc_qs_subject→asjc_classification/qs_subject_area`, `revista_asjc→scopus_excelmar/asjc_classification`.

**Asociaciones inferidas desde el código (sin FK):** la integración entre fuentes se hace **comparando ISSN como texto**, con y sin guion (`REPLACE(issn,'-','')` o la tupla `IssnNormalizado.limpio`/`con_guion`). Ejemplos: `scimago_records.issn_print|eissn ↔ scopus_excelmar.issn|eissn ↔ latindex_records.issn_busqueda|issn ↔ doaj_records.pissn|eissn ↔ revista_issn_index.issn ↔ publindex_issns.issn ↔ publindex_homologadas.issn_print|issn_e`. No hay una entidad "revista" maestra: cada consulta reconstruye la revista a partir de las fuentes.

Diagrama: [diagramas/modelo_entidad_relacion.mmd](diagramas/modelo_entidad_relacion.mmd) (las líneas punteadas son las asociaciones inferidas por ISSN).

## 6. Patrones de escritura y su idempotencia

| Tabla | Patrón | Idempotente | Riesgo |
|---|---|---|---|
| Casi todas las `*_records` | `INSERT ... ON CONFLICT (clave) DO UPDATE` | Sí | Algunos campos solo se escriben al insertar (p. ej. `scopus_records.issn` y `openalex_records.issn_l` no se actualizan en el conflicto) |
| `scopus_coverage` | `DELETE` por `source_id` + reinsertar | Sí | — |
| `publindex_historial`, `publindex_homologadas_historial`, `latindex_catalogo_indizaciones` | `DELETE` + reinsertar por revista | Sí | Si falla a mitad de camino, el UoW o el commit por revista revierte (sin pérdida) |
| `publindex_issns`, `publindex_instituciones` | `ON CONFLICT DO NOTHING` | Sí | **No se borran** los ISSN o instituciones que la fuente ya no reporta (se acumulan) |
| `publindex_revistas` | Upsert por `nombre` | Parcial | Si la revista cambia de nombre se crea otra fila (duplicado lógico) |
| `log_extraccion`, `revistas_logs` | Solo `INSERT` | N/A | Crecen sin purga |
| `revista_issn_index` | `ON CONFLICT (issn) DO NOTHING` | Sí | El primer registro OpenAlex que reclama un ISSN se queda con él |

## 7. Riesgos de la capa de datos

Ver [14_riesgos_controles_continuidad.md](14_riesgos_controles_continuidad.md): R-03 (esquema no reproducible), R-04 (sin respaldo verificable), R-10 (`revista_asjc` desactualizada), R-15 (datos de contacto personales en `latindex_*` y `publindex_revistas.email`).
