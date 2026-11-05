# 10. Inventario de APIs e integraciones

> Lista de rutas **verificada** generando el OpenAPI de la app (`app.openapi()`) en el commit `aceca08`, sin arrancar el servidor ni conectarse a la BD: **39 operaciones**. La prueba `tests/unit/test_routes.py` comprueba que no hay rutas duplicadas y que **ninguna ruta tiene dependencias de autenticación**.

## 1. Reglas comunes a todas las rutas

| Aspecto | Comportamiento verificado | Evidencia |
|---|---|---|
| Autenticación | **Ninguna.** Se quitó a propósito el 2026-08-14 (commit `c3a5573`, "API abierta, se elimina la autenticacion"). El comentario dice que el control de acceso "queda a cargo de la capa de red / gateway" | `fastapi_app.py:34-41`, `tests/unit/test_routes.py:58-68` |
| CORS | `allow_origins=["*"]`, todos los métodos y cabeceras | `fastapi_app.py:36-41` |
| Errores | Errores de validación → 400 (`HTTPException`) o 422 (validación de FastAPI/Pydantic). Excepciones no controladas → 500. En `publindex.py`, `/revistas/filtrar` y `/etl/scimago-scraper`, el `detail` del 500 **incluye el texto de la excepción** (`str(err)`) | routers |
| Rate limiting / tamaño máximo de archivo | No existe | No encontrado |
| Versionado de la API | `version="2.0.0"` en los metadatos de FastAPI; las rutas no llevan prefijo de versión | `fastapi_app.py:28-32` |
| Documentación interactiva | `/docs` (Swagger) y `/openapi.json` (por defecto en FastAPI) | Verificado |

## 2. API interna

### 2.1 Lectura de revistas

Archivo: [`routers/revistas.py`](../../adapters/inbound/api/routers/revistas.py)

| Método | Ruta | Use case | Parámetros | Validaciones | Respuesta | Errores | Prueba |
|---|---|---|---|---|---|---|---|
| GET | `/` | — | — | — | `{"mensaje": "Metrik-Revistas API activa"}` (health básico: **no verifica la BD**) | — | — |
| GET | `/revistas/filtrar` | `FiltrarRevistasUseCase` | `qs_broad`, `qs_subject` (IDs enteros separados por `;`), `asjc_code` (4 dígitos, `;`), `open_access`, `frecuencia`, `tipo`, `cobertura_desde/hasta`, `apc_min/max`, `pais`, `cuartil` (`Q1;Q2`), `editorial` (substring), `publindex_clasificacion`, `homologada_clasificacion`, `limit` (≤200, def. 50), `offset` | Formato de listas; cuartiles ∈ Q1–Q4. Si llega `homologada_clasificacion`, se cambia a un modo exclusivo sobre homologadas (`_filtrar_homologadas`) | `{total, count, limit, offset, revistas[]}` | 400, 500 | `test_filtrar_use_case.py` |
| GET | `/revistas/filtrar/excel` | `ExportarRevistasExcelUseCase` | Mismos filtros, sin paginación | Máximo **5.000 filas** | `.xlsx` (`revistas_filtradas.xlsx`, hoja "Revistas", con columna Publindex) | 400 si no hay resultados, 500 | Sin prueba |
| GET | `/revistas/conteos-por-frecuencia` | `ContarPorFrecuenciaUseCase` | Mismos filtros **sin** `frecuencia` | — | `{conteos: [...]}`; caché en memoria de 60 s, máx. 500 claves | 500 | — |
| GET | `/revistas/{issn}` | `ObtenerRevistaPorIssnUseCase` | `issn` (con o sin guion), `anio` opcional | ISSN normalizado a 8 dígitos | Ficha consolidada: base SCImago o, si no existe, Latindex + Scopus + Publindex; añade `metrica_del_anio`, APC, ODS, clasificación QS, `qs_broad_areas`, `publindex` y un mapa `fuentes` | 404 si ninguna fuente conoce el ISSN, 500 | `test_find_completa_global.py` |
| GET | `/revistas` | `BuscarRevistasPorNombreUseCase` | `q` (mín. 3 caracteres) | `min_length=3` → 422 | `{total, resultados[]}`, hasta 20, por título (ILIKE) | 422, 500 | `test_use_cases_lectura.py` |

### 2.2 Catálogos de filtros

Archivo: [`routers/metadatos.py`](../../adapters/inbound/api/routers/metadatos.py)

Todos son GET, de solo lectura, sin efectos secundarios y responden 500 ante cualquier error.

| Ruta | Datos | Fuente (tabla) |
|---|---|---|
| `/paises` | `{paises: []}` | `scimago_records` |
| `/tipos` | `{tipos: []}` | `scimago_records` |
| `/qs-broad` | 5 áreas QS Broad | `qs_broad_faculty_area` |
| `/qs-subject?broad_id=` | ~56 subáreas | `qs_subject_area`, `qs_subject_broad` |
| `/asjc?qs_subject_id=` | ~333 códigos ASJC | `asjc_classification`, `asjc_qs_subject` |
| `/frecuencias` | `{frecuencias: []}` | `latindex_records` |
| `/cuartiles` | Q1–Q4 | `scimago_anual` |
| `/editoriales?q=&limit=` | Autocompletado (limit 1–100; prefijos primero) | `scimago_records` |

### 2.3 Proyección

Archivo: [`routers/proyeccion.py`](../../adapters/inbound/api/routers/proyeccion.py)

| Método | Ruta | Entrada | Regla | Salida | Errores |
|---|---|---|---|---|---|
| POST | `/revistas/proyectar` | CSV multipart (`file`), UTF-8, columnas `issn` y `ano` (ejemplo en `test_articulos.csv`: `tipo,titulo,revista,issn,doi,ano`) | A las filas con `ano = 2026` se les asigna el cuartil SCImago de **2025** (años fijos en `ProyectarCuartilesUseCase`) | `proyectado.csv` con la columna `proyectada` | 500 genérico ante cualquier error, incluido un CSV mal formado |

### 2.4 ETL

Archivo: [`routers/etl.py`](../../adapters/inbound/api/routers/etl.py)

Efecto secundario común: escriben en la BD y en `log_extraccion`. "BG" = se ejecuta en `BackgroundTasks` y la API responde de inmediato con `{"mensaje": "...iniciado en segundo plano"}`; el resultado solo se ve en los logs SSE y en `/etl/historial`.

| Método | Ruta | Modo | Entrada | Fuente externa | Tablas escritas | Fuente en log |
|---|---|---|---|---|---|---|
| GET | `/etl/logs` | SSE | — | — | — | Retransmite **todo** el logger raíz (INFO+), con ping cada 20 s y cola de 300 mensajes por cliente |
| GET | `/etl/historial` | Sinc. | — | — | lee `log_extraccion` | Última ejecución por fuente |
| POST | `/etl/openalex` | BG | — | OpenAlex | `openalex_records`, `revista_issn_index` | `OPENALEX` |
| PATCH | `/etl/openalex/actualizar` | **Sinc.** (recorre todo el catálogo) | — | OpenAlex | ídem | `OPENALEX_ACTUALIZACION` |
| POST | `/etl/scopus` | BG | — | Elsevier Scopus | `scopus_records` | `SCOPUS` |
| POST | `/etl/scimago-excel` | BG | CSV `;` cuyo nombre contiene el año (`scimagojr_2024.csv`) | — | `scimago_records`, `scimago_anual` | `SCIMAGO` |
| POST | `/etl/scimago-scraper` | **Sinc.** | JSON `{"issns": [...]}` (no vacío) | scimagojr.com | `scimago_records`, `scimago_anual` | `SCIMAGO_SCRAPER` |
| POST | `/etl/scopus-excel` | BG | XLSX (hoja que empiece con "Scopus Sources") | — | `scopus_excelmar`, `scopus_coverage` | `SCOPUS_EXCEL` |
| POST | `/etl/latindex-catalogo` | BG | JSON `{"paises": [ids]}` o vacío = todos | latindex.org | `latindex_catalogo`, `latindex_indices`, `latindex_catalogo_indizaciones` | `LATINDEX_CATALOGO` |
| POST | `/etl/latindex` | BG | — (toma ISSN de SCImago de 19 países iberoamericanos que aún no están en Latindex) | latindex.org | `latindex_records` | `LATINDEX` |
| POST | `/etl/latindex-excel` | BG | XLSX (hoja activa) | — | `latindex_records` | `LATINDEX_EXCEL` |
| POST | `/etl/issn-portal` | BG | — (ISSN de todas las fuentes que no están en Portal ISSN) | portal.issn.org | `issn_portal_records`, `fuente_cobertura`, `fuente`, `revistas_logs` | `ISSN_PORTAL` |
| PATCH | `/etl/issn-portal/actualizar` | **Sinc.** | — | portal.issn.org | ídem | `ISSN_PORTAL_ACTUALIZACION` |
| POST | `/etl/doaj-excel` | **Sinc.** | CSV DOAJ (UTF-8 con BOM) | — | `doaj_records` | `DOAJ` |

> **Observación verificada:** `EtlIssnPortalActualizarUseCase` usa la misma consulta que el ETL inicial (`listar_issns_sin_portal`, que solo devuelve ISSN **ausentes**). Por lo tanto, "actualizar" **no re-consulta los registros existentes** aunque su docstring diga lo contrario (`domain/use_cases/etl.py`, clase `EtlIssnPortalActualizarUseCase`).

### 2.5 Publindex

Archivo: [`routers/publindex.py`](../../adapters/inbound/api/routers/publindex.py)

Este router accede a `PostgreSQLAdapter` y al pool **directamente**, sin pasar por use cases ni UoW. Es una excepción a la arquitectura hexagonal que declara el README.

| Método | Ruta | Modo | Entrada / validación | Respuesta | Caché |
|---|---|---|---|---|---|
| POST | `/etl/publindex/scrape` | BG | `{"categorias": [...]}` ⊆ {A1, A2, B, C}, si no → 400 | mensaje | Al terminar invalida mapa y conteos |
| POST | `/etl/publindex/homologadas` | BG | `{"id_desde": 1300, "id_hasta": 77999, "num_workers": 20}`; `id_desde ≤ id_hasta`; workers limitados a 1–50 | mensaje | — |
| GET | `/publindex/revistas?clasificacion=` | Sinc. | — | lista | — |
| GET | `/publindex/revistas/{revista_id}/historial` | Sinc. | int | lista | — |
| GET | `/publindex/mapa` | Sinc. | — | `{issn_sin_guion: clasificacion}` | 1 h, en memoria |
| GET | `/publindex/conteos-por-clasificacion` | Sinc. | Filtros de `/revistas/filtrar` (validación **más laxa**: no valida `cuartil` ni `asjc`) | `{conteos}` | 60 s, máx. 500 claves |
| GET | `/publindex/homologadas-mapa` | Sinc. | — | `{issn: calificacion}` | — |
| GET | `/publindex/by-issn/{issn}?eissn=` | Sinc. | — | clasificación + historial (clasificadas y homologadas) | — |
| GET | `/publindex/historial/excel` | Sinc. | — | `publindex_historial_convocatorias.xlsx` | — |
| GET | `/publindex/conteos-por-calificacion-homologada` | Sinc. | — | `{conteos}` | — |

## 3. Integraciones externas

Ninguna integración tiene contrato, SLA ni contacto técnico documentado (**Pendiente de validación**). No se hicieron llamadas reales durante el levantamiento.

| ID | Proveedor | Finalidad | URL base (en código) | Mecanismo | Autenticación | Variables | Timeouts / reintentos | Archivo |
|---|---|---|---|---|---|---|---|---|
| EXT-01 | OpenAlex | Catálogo completo de revistas (`type:journal`), métricas, APC, ODS | `https://api.openalex.org/sources`, `/works` | REST JSON, paginación por cursor (200/página, pausa 0,2 s) | API key opcional como query param `api_key`; User-Agent con `mailto:biblioteca@unisimonbolivar.edu.co` | `OPENALEX_API_KEY` | 30 s / 15 s; `fetch_metrics` hasta 3 intentos con backoff 2^n; si falla el listado, **corta la paginación y procesa lo obtenido** | `openalex_adapter.py` |
| EXT-02 | Elsevier Scopus API | Revistas en las que publican autores de las afiliaciones institucionales | `https://api.elsevier.com/content/search/scopus`, `/serial/title` | REST JSON, 25/página | Cabecera `X-ELS-APIKey` | `SCOPUS_API_KEY`, `SCOPUS_AFFILIATION_IDS` (lista separada por comas; README sugiere `60023236`) | 30 s / 15 s; backoff 2^n | `scopus_adapter.py` |
| EXT-03 | SCImago (scimagojr.com) | Métricas por ISSN bajo demanda | `https://www.scimagojr.com` | Scraping HTML con `requests.Session` + BeautifulSoup, pausas aleatorias | Ninguna | — | 20 s | `scimago_scraper_adapter.py` |
| EXT-04 | Latindex | Ficha por ISSN (Solr) y catálogo completo por país | `https://www.latindex.org/latindex/Solr/Busqueda`, `https://www.latindex.org` | Scraping HTML; cabeceras de navegador; pausas de 0,4 a 12 s | Ninguna | — | 15–30 s | `latindex_adapter.py`, `latindex_catalogo_scraper.py` |
| EXT-05 | Portal ISSN (ISSN International Centre) | Datos bibliográficos y "covered by" | `https://portal.issn.org/resource/ISSN/{issn}` | Scraping HTML | Ninguna | — | 15 s | `issn_portal_adapter.py` |
| EXT-06 | Minciencias Publindex (clasificadas) | Revistas A1/A2/B/C con historial de convocatorias | `https://scienti.minciencias.gov.co/publindex/#/revistasPublindex/clasificacion` | **Selenium + Chrome headless** (descarga ChromeDriver con `webdriver-manager` al ejecutar) | Ninguna | — | Esperas de hasta 20–30 s por página | `publindex_scraper.py` |
| EXT-07 | Minciencias Publindex (homologadas) | Revistas homologadas por ID | `https://scienti.minciencias.gov.co/publindex/api/publico/revistasHomologadas/{id}` | REST JSON público, barrido de IDs 1300–77999 con hasta 50 hilos | Ninguna | — | 15 s; `urllib3.Retry(total=3, backoff 1.0, 429/5xx)` | `publindex_homologadas_api_scraper.py` |
| EXT-08 | Frankfurter (tasas de cambio) | Convertir a USD el APC de DOAJ que no viene en USD | `https://api.frankfurter.app/latest` | REST JSON, **en la ruta de lectura** `GET /revistas/{issn}` | Ninguna | — | 3 s; caché en proceso de 12 h si funciona y 10 min si falla; ante fallo devuelve APC nulo | `domain/services/apc_resolver.py`, `tests/unit/test_apc_resolver.py` |
| EXT-09 | Archivos de fuente (SCImago, Scopus, Latindex, DOAJ) | Carga masiva | Descarga manual desde cada portal (URL de descarga no documentada) | Upload multipart | — | — | — | adaptadores `*_excel_adapter.py`, `scimago_adapter.py`, `doaj_adapter.py` |

**Consideraciones operativas:**

- Las integraciones EXT-03 a EXT-06 son *scraping*: cualquier cambio en el HTML de la fuente rompe la extracción sin aviso. No hay pruebas de contrato.
- `OA_INSTITUTION_ID` y `ROR_ID` aparecen en `.env` históricos y en README/GUIAS, pero **el código actual no los lee**: el ETL de OpenAlex trae *todas* las revistas, no las de la institución.
- `SCIMAGO_API_KEY`, `OPENALEX_EMAIL` y `PORT` (en GUIA_INTEGRACION.md) **no se usan** en el código.
- Cuotas y costos: no hay evidencia. La API de Elsevier exige una key institucional con límites de uso; **pendiente de validación** con quien la administra.

## 4. Consumidores conocidos

| Consumidor | Evidencia | Uso | Estado |
|---|---|---|---|
| Metri-K-app (frontend) | `Desktop/Metri-K/Metri-K-app/src/services/etlRevistasService.ts` (`BASE_URL = 'http://localhost:8002'`, fijo) y `src/services/api.ts` (`VITE_API_BASE_URL`) | ETL (scimago-excel, scopus-excel, latindex-excel, latindex-catalogo, doaj-excel, issn-portal, openalex, scimago-scraper, publindex scrape y homologadas) y lectura (filtrar, excel, conteos, ficha ISSN, catálogos, historial Publindex) | Verificado en el repositorio local del frontend; inferido que es el único consumidor |

La URL fija `localhost:8002` en el servicio ETL del frontend indica que en el entorno del desarrollador la API corre en el puerto 8002, aunque el README usa el 8000. **Pendiente de validación** en producción.
