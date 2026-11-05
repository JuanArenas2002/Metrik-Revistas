# 13. Procesos automatizados y tareas ETL

> **No hay tareas programadas** (sin cron, scheduler, Celery ni CI). Todos los procesos son **endpoints que disparan procesos** o **scripts manuales**. Los pasos operativos están en [04](04_procedimientos_operativos.md); los endpoints, en [10 §2.4–2.5](10_inventario_apis_integraciones.md#24-etl). Esta tabla recoge las propiedades técnicas que piden auditoría y continuidad.

## 1. Ficha técnica por proceso

| ID | Proceso | Disparador | Punto de entrada | Fuente → destino | Transformaciones principales | Idempotente | Riesgo de duplicación | Riesgo de pérdida | Reintentos | Registro |
|---|---|---|---|---|---|---|---|---|---|---|
| ETL-01 | SCImago CSV | Endpoint BG | `EtlScimagoUseCase.execute_single_year` | CSV → `scimago_records`, `scimago_anual` | Decimal `,`→`.`, OA a bool, normalización de `tipo`, categorías a JSON | Sí (upsert `source_id`, `(source_id, anio)`) | Bajo | Si la API se reinicia a mitad: carga parcial sin log | No | `log_extraccion` `SCIMAGO` |
| ETL-02 | Scopus Excel | Endpoint BG | `EtlScopusExcelUseCase` | XLSX → `scopus_excelmar`, `scopus_coverage` | Coverage `a-b; c` → filas; flags sí/no; ASJC como texto | Sí | Bajo | Revistas retiradas del Excel no se marcan (dato obsoleto) | No | `SCOPUS_EXCEL` |
| ETL-03 | Latindex Excel | Endpoint BG | `EtlLatindexExcelUseCase` | XLSX → `latindex_records` | Indizaciones normalizadas; `FOLIO-<n>` si no hay ISSN | Sí | Una revista que gana ISSN después queda dos veces (`FOLIO-n` e ISSN) — inferido | Igual que ETL-01 | No | `LATINDEX_EXCEL` |
| ETL-04 | DOAJ CSV | Endpoint **síncrono** | `EtlDoajUseCase` | CSV → `doaj_records` | `doaj_id` desde la URL; APC como texto | Sí | Bajo | Timeout HTTP del cliente no aborta el servidor (no verificado) | No | `DOAJ` |
| ETL-05 | OpenAlex inicial | Endpoint BG / `main.py` | `EtlOpenAlexUseCase` | API → `openalex_records`, `revista_issn_index` | APC (USD, moneda, precio), ODS, JSON crudo | Sí (omite existentes) | Bajo | Si falla la paginación, termina "exitoso" con un universo incompleto | Detalle: 3 intentos, backoff 2^n | `OPENALEX` |
| ETL-06 | OpenAlex actualizar | Endpoint **síncrono** | `EtlOpenAlexActualizarUseCase` | ídem | ídem | Sí | Bajo | Petición HTTP muy larga | ídem | `OPENALEX_ACTUALIZACION` |
| ETL-07 | Scopus API | Endpoint BG | `EtlScopusUseCase` | API → `scopus_records` | Métricas SJR/SNIP/CiteScore | Sí | Bajo | El primer error de página corta la búsqueda de esa afiliación | Detalle: backoff | `SCOPUS` |
| ETL-08 | SCImago scraper | Endpoint **síncrono** | `EtlScimagoScraperUseCase` | scimagojr.com → `scimago_*` | HTML → ficha + todos los años | Sí | Bajo | — | No | `SCIMAGO_SCRAPER` |
| ETL-09 | Latindex por ISSN | Endpoint BG | `EtlLatindexUseCase` | latindex.org → `latindex_records` | — | Sí (solo ISSN faltantes) | Bajo | — | No | `LATINDEX` |
| ETL-10 | Latindex catálogo | Endpoint BG | `_tarea_latindex_catalogo` (router) | latindex.org → `latindex_catalogo*` | Índices a una tabla maestra N:M | Sí | Bajo | Sin log si falla antes de terminar | Pausas, sin reintento formal | `LATINDEX_CATALOGO` |
| ETL-11 | Portal ISSN (+ "actualizar") | Endpoint BG / síncrono | `EtlIssnPortal*UseCase` | portal.issn.org → `issn_portal_records`, `fuente*`, `revistas_logs` | Diff campo a campo | Sí | Bajo | "Actualizar" no refresca los registros existentes | No | `ISSN_PORTAL[_ACTUALIZACION]` |
| ETL-12 | Publindex clasificadas | Endpoint BG | `_tarea_scrape_publindex` (router) | Publindex (Selenium) → `publindex_*` | Historial reemplazado; ISSN e instituciones acumulados | Parcial (clave = nombre) | **Medio**: cambio de nombre → otra fila | Sin log si falla antes de terminar | No | `PUBLINDEX` |
| ETL-13 | Publindex homologadas | Endpoint BG | `_tarea_publindex_homologadas` (router) | API pública → `publindex_homologadas*` | Historial reemplazado | Sí (`homologada_id`) | Bajo | Sin log si falla antes de terminar | `Retry(3, backoff 1.0)` | `PUBLINDEX_HOMOLOGADAS` |
| AUX-01 | Catálogo QS/ASJC | Script manual | `scripts/cargar_qs_asjc.py` | JSON + `scopus_excelmar` → 6 tablas | Split `;`, `LPAD` a 4 dígitos | Sí | Ninguno | — | — | consola |
| AUX-02 | Backfill APC | Script manual | `scripts/backfill_apc_moneda.py` | `raw_data` → columnas | — | Sí | — | — | — | consola |
| AUX-03 | Reproceso APC | Script manual | `scripts/reprocesar_apc_openalex.py` | API → `openalex_records` | — | Sí (filtra `apc_moneda IS NULL`) | — | — | — | consola |
| AUX-04 | Limpieza de homologadas | Script manual | `limpiar_homologadas.py` | DELETE | — | Sí | — | **Borrado irreversible sin respaldo** | — | consola |

## 2. Propiedades comunes

- **Manejo de errores:** `try/except` por fila: el error se cuenta, se loguea `Error en fila i: ...` y el proceso sigue. Una excepción global queda como `ETL_ERROR: ...` en el log (no persistido).
- **Validación:** la mínima para identificar la clave (`source_id`, `doaj_id`, ISSN/folio). **No se validan esquema ni encabezados** del archivo: un archivo equivocado produce "0 guardadas" sin error explícito.
- **Duración:** no hay mediciones. `log_extraccion` guarda solo la hora de fin (`ejecutado_en`), no la de inicio.
- **Concurrencia:** sin bloqueo entre ejecuciones; el pool tiene como máximo 10 conexiones por defecto (homologadas limita a 8 escrituras simultáneas).
- **Recuperación:** volver a ejecutar (idempotente). Ver [04 PO-16](04_procedimientos_operativos.md#po-16--recuperación-ante-fallos-propuesto-no-probado).
- **Responsable:** pendiente.
- **No ejecutados durante el levantamiento:** ninguno de estos procesos se ejecutó.
