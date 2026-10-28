# 02. Inventario de productos y servicios

> Las operaciones se agrupan por **finalidad funcional**, no endpoint por endpoint (el detalle de cada endpoint está en [10_inventario_apis_integraciones.md](10_inventario_apis_integraciones.md)).
> Campos comunes **pendientes de validación** para todos los servicios: responsable funcional, responsable técnico, frecuencia real de uso y tiempos medidos. El repositorio no contiene esa información. `.github/CODEOWNERS` asigna todo el código a un único usuario de GitHub, pero eso **no lo convierte en responsable institucional** (ver [15_responsables_contactos.md](15_responsables_contactos.md)).
> Usuarios objetivo: se **infieren** del consumidor Metri-K-app y de la documentación ("Módulo de extracción y gestión de revistas - USB"). Lectura: investigadores, personal de biblioteca y de gestión de la investigación. ETL: operador técnico o administrador del módulo.

## Resumen

| ID | Servicio | Tipo | Endpoints / punto de entrada | Estado documental |
|---|---|---|---|---|
| PS-01 | Búsqueda y filtrado avanzado de revistas | Consulta | `GET /revistas/filtrar`, `GET /revistas/conteos-por-frecuencia`, `GET /publindex/conteos-por-clasificacion`, catálogos `GET /paises /tipos /qs-broad /qs-subject /asjc /frecuencias /cuartiles /editoriales` | Parcial |
| PS-02 | Ficha consolidada de revista | Consulta | `GET /revistas/{issn}`, `GET /revistas?q=` | Parcial |
| PS-03 | Exportación de revistas filtradas a Excel | Informe | `GET /revistas/filtrar/excel` | Parcial |
| PS-04 | Proyección de cuartiles para producción científica | Análisis | `POST /revistas/proyectar` | Parcial |
| PS-05 | Consulta de clasificación Publindex | Consulta / informe | `GET /publindex/*` (8 rutas) | Parcial |
| PS-06 | Ingesta de fuentes por archivo | ETL manual | `POST /etl/scimago-excel`, `/etl/scopus-excel`, `/etl/latindex-excel`, `/etl/doaj-excel` | Parcial |
| PS-07 | Extracción automatizada desde APIs y portales | ETL | `POST /etl/openalex`, `/etl/scopus`, `/etl/latindex`, `/etl/latindex-catalogo`, `/etl/issn-portal`, `/etl/scimago-scraper`, `/etl/publindex/scrape`, `/etl/publindex/homologadas`, `PATCH .../actualizar`; CLI `main.py` | Parcial |
| PS-08 | Monitoreo de ejecuciones ETL | Soporte operativo | `GET /etl/logs` (SSE), `GET /etl/historial` | Parcial |
| PS-09 | Catálogo de clasificación temática QS/ASJC | Datos maestros | `scripts/cargar_qs_asjc.py` | Parcial |
| PS-10 | Mantenimiento técnico de datos | Soporte técnico | `scripts/aplicar_indexes.py`, `backfill_apc_moneda.py`, `reprocesar_apc_openalex.py`, `diagnosticar_openalex_apc.py`, `limpiar_homologadas.py` | Parcial |

---

## PS-01 · Búsqueda y filtrado avanzado de revistas

| Campo | Contenido |
|---|---|
| Descripción | Búsqueda paginada de revistas que combina hasta 15 criterios: área temática (cascada QS Broad → QS Subject → ASJC), cuartil, país, tipo, editorial, acceso abierto, frecuencia, cobertura en Scopus, rango de APC, clasificación Publindex y calificación homologada. Incluye conteos que se recalculan según los filtros, para las listas desplegables |
| Objetivo | Encontrar revistas candidatas para publicar según criterios institucionales (calidad, área, costo) |
| Usuarios | Inferido: investigadores y gestores (vía Metri-K-app) |
| Entradas | Query params (ver [10 §2.1](10_inventario_apis_integraciones.md#21-lectura-de-revistas)) |
| Fuentes | `scimago_records`/`scimago_anual` (base), `latindex_records`, `doaj_records`, `scopus_excelmar`/`scopus_coverage`/`revista_asjc`, `openalex_records`, `publindex_*`, catálogo QS/ASJC |
| Precondiciones | Haber cargado SCImago (la base del filtro), el catálogo QS/ASJC y, para filtros específicos, la fuente correspondiente |
| Procedimiento | Automático: validar parámetros → `FiltrosRevista` → SQL dinámico en `PostgreSQLAdapter.filtrar` → total real + página |
| Reglas de negocio | Una revista es de acceso abierto si lo es en SCImago, **o** en Latindex, **o** si está en DOAJ. El cuartil se evalúa sobre la **métrica más reciente**. El APC se toma de OpenAlex y, si no hay, de DOAJ. Con `homologada_clasificacion` se cambia a un modo exclusivo sobre revistas homologadas. `limit` ≤ 200 |
| Herramientas | FastAPI, psycopg2, PostgreSQL |
| Salidas / destino | JSON al cliente; nada se persiste |
| Dependencias | PS-06, PS-07, PS-09 (frescura de los datos) |
| Riesgos | R-10 (`revista_asjc` desactualizada afecta el filtro QS), R-08 (caché por proceso) |
| Controles | Validación de formato, `limit` máximo, consulta sin N+1 |
| Manejo de errores | 400 por parámetros inválidos; 500 con mensaje de la excepción |
| Evidencias | `routers/revistas.py`, `routers/metadatos.py`, `domain/use_cases/lectura.py`, `postgresql_adapter.py:1854-2345`, `tests/unit/test_filtrar_use_case.py`, `scripts/indexes_filtrar.sql` |

## PS-02 · Ficha consolidada de revista

| Campo | Contenido |
|---|---|
| Descripción | Devuelve toda la información conocida de una revista a partir de su ISSN (impreso o electrónico, con o sin guion), integrando todas las fuentes. Opcionalmente, devuelve la métrica de un año (o la más reciente ≤ año). Incluye además una búsqueda por título (≥ 3 caracteres, hasta 20 resultados) |
| Objetivo | Verificar la indexación y la calidad de una revista concreta |
| Entradas | `issn`, `anio` opcional; `q` para la búsqueda por título |
| Fuentes | SCImago (base) o, si no existe, Latindex + Scopus + Publindex; APC (OpenAlex → DOAJ + Frankfurter), ODS (OpenAlex), clasificación QS (Scopus ASJC) |
| Reglas | 404 solo si **ninguna** fuente conoce el ISSN. El APC no-USD de DOAJ se convierte con una tasa en vivo (timeout 3 s, caché 12 h) |
| Salidas | JSON con un mapa `fuentes` que indica de qué fuente viene cada campo |
| Riesgos | R-03 (si `latindex_records.notas` no existe, la consulta falla), EXT-08 en la ruta de lectura |
| Evidencias | `postgresql_adapter.py:893-1230`, `domain/services/apc_resolver.py`, `tests/unit/test_find_completa_global.py`, `tests/unit/test_apc_resolver.py`, `tests/unit/test_use_cases_lectura.py` |

## PS-03 · Exportación de revistas filtradas a Excel

| Campo | Contenido |
|---|---|
| Descripción | Aplica los mismos filtros que PS-01 y genera un `.xlsx` de hasta 5.000 filas, con 15 columnas, más la clasificación Publindex |
| Reglas | Sin resultados → 400. Por encima de 5.000 filas se trunca **sin avisar** al usuario |
| Salidas | Archivo `revistas_filtradas.xlsx` que descarga el cliente; no se guarda en el servidor |
| Evidencias | `ExportarRevistasExcelUseCase` en `domain/use_cases/lectura.py`; sin prueba unitaria |

## PS-04 · Proyección de cuartiles

| Campo | Contenido |
|---|---|
| Descripción | Recibe un CSV de producción (artículos) y, a las filas del año 2026, les asigna el cuartil SCImago 2025 de la revista |
| Objetivo | Inferido: estimar la clasificación de artículos recientes antes de que SCImago publique el año en curso |
| Entradas | CSV UTF-8 con columnas `issn`, `ano` (ejemplo: `test_articulos.csv`) |
| Reglas | Años **fijos en el código** (`ANIO_OBJETIVO = 2026`, `ANIO_FUENTE = 2025`). Una sola consulta en lote |
| Salidas | `proyectado.csv` con la columna `proyectada` |
| Riesgos | R-11: habrá que cambiar el código cuando cambie el año |
| Evidencias | `ProyectarCuartilesUseCase`, `routers/proyeccion.py`, `tests/unit/test_filtrar_use_case.py::TestProyectarCuartilesUseCase` |

## PS-05 · Consulta de clasificación Publindex

| Campo | Contenido |
|---|---|
| Descripción | Lista de revistas Publindex (A1, A2, B, C), historial de convocatorias por revista, mapa ISSN→clasificación (caché de 1 h), consulta por ISSN (clasificadas y homologadas), conteos y exportación a Excel del historial completo |
| Usuarios | Inferido: gestores de investigación (Publindex es el sistema colombiano de Minciencias) |
| Fuentes | `publindex_revistas`, `publindex_issns`, `publindex_historial`, `publindex_homologadas*` (pobladas por PS-07) |
| Reglas | El historial se ordena por el año extraído del IBN, no por `vigencia` (texto libre) |
| Salidas | JSON; `publindex_historial_convocatorias.xlsx` |
| Riesgos | Errores 500 con el texto de la excepción; acceso directo al adaptador, sin use cases |
| Evidencias | `routers/publindex.py`, `postgresql_adapter.py:2353-2662`, `tests/unit/test_publindex_cache.py` |

## PS-06 · Ingesta de fuentes por archivo

| Campo | Contenido |
|---|---|
| Descripción | Carga masiva de cuatro archivos que el operador descarga de los portales de cada fuente: SCImago (CSV `;` por año), Scopus Source List (XLSX), Latindex (XLSX), DOAJ (CSV) |
| Usuarios | Operador del módulo (desde Metri-K-app o Swagger) |
| Entradas | Archivo multipart. SCImago: el nombre debe incluir el año |
| Procedimiento | Ver [04 · PO-03 a PO-06](04_procedimientos_operativos.md) |
| Reglas | Upsert por clave de fuente; cada fila es atómica (una fila con error no aborta el lote); la cobertura Scopus se borra y se reinserta (el Excel es la fuente de verdad); en Latindex Excel, las filas sin ISSN se guardan con la clave `FOLIO-<folio>` |
| Recursos | Acceso a los portales para descargar los archivos (credenciales institucionales de Scopus/SciVal: **pendiente**) |
| Salidas | Tablas de la fuente + `log_extraccion` |
| Frecuencia | **Pendiente.** Inferida: SCImago y Scopus publican una actualización anual o periódica (el nombre `scopus_excelMar` alude a "Mar. 2026") |
| Riesgos | R-07 (ejecución en segundo plano sin persistencia), R-14 (sin límite de tamaño), R-10 (después de Scopus hay que volver a ejecutar PS-09) |
| Manejo de errores | El error de lectura del archivo solo se registra en el log y el ETL termina con 0 guardadas (sin 4xx al usuario, salvo DOAJ, que es síncrono) |
| Evidencias | `routers/etl.py`, `domain/use_cases/etl.py`, `*_excel_adapter.py`, `scimago_adapter.py`, `doaj_adapter.py`, `tests/unit/test_scopus_excel_recarga.py` |

## PS-07 · Extracción automatizada desde APIs y portales

| Campo | Contenido |
|---|---|
| Descripción | Diez procesos de extracción: OpenAlex (inicial y actualización), Scopus API (por afiliación), Latindex por ISSN, catálogo Latindex por país, Portal ISSN (inicial y "actualizar"), SCImago por ISSN, Publindex clasificadas (Selenium) y Publindex homologadas (API pública por rango de IDs) |
| Fuentes | EXT-01 a EXT-07 ([10 §3](10_inventario_apis_integraciones.md#3-integraciones-externas)) |
| Precondiciones | Red de salida a Internet; claves `OPENALEX_API_KEY` (opcional) y `SCOPUS_API_KEY` + `SCOPUS_AFFILIATION_IDS`; **Google Chrome instalado** para Publindex clasificadas |
| Reglas | Deduplicación por ISSN (OpenAlex inicial); Latindex solo procesa ISSN de 19 países iberoamericanos que aún no están; Portal ISSN registra los cambios campo a campo en `revistas_logs` |
| Tiempo | Estimación documentada en el código: homologadas "~67k IDs en ~17 minutos" con 20 workers (no medido). El resto: **pendiente** |
| Riesgos | R-06 (fragilidad del scraping), R-07, R-02 (cualquiera puede dispararlos) |
| Evidencias | `routers/etl.py`, `routers/publindex.py`, `domain/use_cases/etl.py`, `adapters/outbound/external_sources/*`, `main.py` |

## PS-08 · Monitoreo de ejecuciones ETL

| Campo | Contenido |
|---|---|
| Descripción | Transmisión en vivo (SSE) de los logs del servidor y resumen de la última ejecución por fuente |
| Reglas | El frontend detecta el final de un ETL con los marcadores `ETL_DONE` / `ETL_ERROR` |
| Riesgos | R-20 (se transmite todo el log a cualquier cliente), R-17 (sin persistencia del log de aplicación) |
| Evidencias | `adapters/inbound/api/log_stream.py`, `routers/etl.py:46-97` |

## PS-09 · Catálogo QS/ASJC

| Campo | Contenido |
|---|---|
| Descripción | Carga la jerarquía QS Broad (5) → QS Subject (56) → ASJC (333) desde un JSON versionado y construye `revista_asjc` a partir de `scopus_excelmar.asjc_codes` |
| Usuarios | Técnico (línea de comandos) |
| Precondiciones | `.env` con `DATABASE_URL`; tabla `scopus_excelmar` cargada |
| Riesgos | R-10: el ETL de Scopus **no** actualiza `revista_asjc`; si no se vuelve a ejecutar el script, las revistas nuevas no aparecen en el filtro `qs_broad` (sí en la ficha, que lee `asjc_codes` directamente) |
| Evidencias | `scripts/cargar_qs_asjc.py`, `scripts/data/asjc_qs_classifications.json`, docstring de `_resolver_clasificacion_qs` |

## PS-10 · Mantenimiento técnico de datos

| Script | Propósito | Escribe | Dry-run | Evidencia |
|---|---|---|---|---|
| `scripts/aplicar_indexes.py` | Aplica `indexes_filtrar.sql` (+ `ANALYZE`) | DDL | No | archivo |
| `scripts/backfill_apc_moneda.py` | Copia moneda y precio del APC desde `raw_data` a sus columnas | UPDATE | `--dry-run` | archivo |
| `scripts/reprocesar_apc_openalex.py` | Vuelve a consultar OpenAlex las revistas con APC sin moneda | UPSERT + API | `--dry-run`, `--limit` | archivo |
| `scripts/diagnosticar_openalex_apc.py` | Diagnóstico de los campos APC en la API | No | — | archivo |
| `limpiar_homologadas.py` (raíz) | **Borra** de la BD las homologadas sin ISSN | DELETE con autocommit | **No** | archivo |
| `debug_homologada.py`, `find_api_homologadas.py` (raíz) | Exploración con Selenium (desarrollo) | No | — | archivo |
