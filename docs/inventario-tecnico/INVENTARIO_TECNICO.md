# Inventario técnico de Metrik-Revistas

**Versión 1.0 · Levantamiento: 16/12/2026 · Responsable: Juan Manuel Arenas Perdomo**

Documento de inventario técnico y documental de **Metrik-Revistas**, servicio FastAPI sobre PostgreSQL que extrae, consolida y expone información de revistas científicas para la Universidad Simón Bolívar. Sigue la estructura de la plantilla institucional (capítulos I a VIII) y añade anexos técnicos (A a E).

**Convenciones de marcado.** Sin marca: dato comprobado en el código o en los archivos del repositorio (se cita `ruta:línea` relativa a la raíz del proyecto). `(inf)`: inferencia razonada, no comprobada directamente. **PENDIENTE DE VALIDACIÓN**: dato que no se puede verificar desde el repositorio y requiere confirmación del responsable. Este documento no contiene valores de credenciales, tokens, cadenas de conexión, correos ni datos personales: solo nombres de variables y ubicaciones.

**Alcance del levantamiento.** Lectura estática del repositorio y de su historial de git. No se ejecutó la aplicación, scripts, migraciones ni pruebas; no se conectó a la base de datos ni a APIs externas; no se leyeron valores del archivo `.env`.

## Tabla de contenido

- [I. Información general y datos del responsable](#i-información-general-y-datos-del-responsable)
- [II. Productos y servicios](#ii-productos-y-servicios)
- [III. Componentes operativos](#iii-componentes-operativos)
- [IV. Recursos tecnológicos y ambientes](#iv-recursos-tecnológicos-y-ambientes)
- [V. Bases de datos](#v-bases-de-datos)
- [VI. Estructura documental](#vi-estructura-documental)
- [VII. Accesos, roles y contactos](#vii-accesos-roles-y-contactos)
- [VIII. Elementos complementarios](#viii-elementos-complementarios)
- [Anexo A. Catálogo de endpoints (42)](#anexo-a-catálogo-de-endpoints-42)
- [Anexo B. Dependencias y versiones](#anexo-b-dependencias-y-versiones)
- [Anexo C. Pruebas y calidad](#anexo-c-pruebas-y-calidad)
- [Anexo D. Matriz de riesgos](#anexo-d-matriz-de-riesgos)
- [Anexo E. Continuidad operativa](#anexo-e-continuidad-operativa)
- [Pendientes de validación](#pendientes-de-validación)
- [Cobertura del inventario por capítulo](#cobertura-del-inventario-por-capítulo)
- [Fuentes](#fuentes)

---

## I. Información general y datos del responsable

### I.1 Datos del responsable

| Campo | Valor |
|---|---|
| Nombre del integrante del equipo | Juan Manuel Arenas Perdomo |
| Cargo / rol funcional | Profesional Junior de Investigación y Gestor de Metri-K |
| Área / dependencia interna | Vicerrectoría de Investigación, Extensión e Innovación, Universidad Simón Bolívar |
| Líder de área / supervisor directo | **PENDIENTE DE VALIDACIÓN** (no suministrado) |
| Fecha de diligenciamiento | 16/12/2026 |

### I.2 Descripción del proyecto

- **Propósito.** Catálogo consolidado de revistas científicas que unifica SCImago, Scopus, Latindex, Portal ISSN, DOAJ, OpenAlex y Publindex, con métricas (cuartil, SJR), costo de procesamiento (APC), cobertura, clasificación Publindex u homologada y clasificación por áreas QS/ASJC. Expone lectura, exportaciones a Excel, proyección de cuartiles y disparo de las cargas (ETL) de cada fuente (`adapters/inbound/api/fastapi_app.py:30-34`; `README.md:1-8`).
- **Usuarios.** El backend de Metri-K (proyecto CONVOCATORIA) lo consume como cliente HTTP de solo lectura (ver III.8). Otros consumidores: **PENDIENTE DE VALIDACIÓN**. Los operadores de las cargas lo hacen mediante la API o `main.py`.
- **Estado.** Versión 2.0.0 declarada en el código (`fastapi_app.py:33`). Existe una rama `produccion` (último commit 28/10/2026; (inf) es la rama desplegada, no confirmado). Hay desarrollo en curso sin confirmar a git (ver I.3).
- **Repositorio.** GitHub `JuanArenas2002/Metrik-Revistas` (remoto `origin`; la rama predeterminada remota es `main`). Rama de trabajo al levantamiento: `feat/ods-filtros-py315`. 72 commits entre el 07/04/2026 y el 05/11/2026 con 5 identidades de autor en el log. 10 ramas locales: `feat/auth-jwt-guard`, `feat/ods-filtros-py315`, `feat/revista-issn-global`, `feature/etl-v2`, `fix/etl-auth-gating`, `funcionalidad-de-loggers`, `main`, `produccion`, `refactor/arquitectura-hexagonal-uow` y `testing`. 123 archivos rastreados.
- **Tecnologías principales.** Python 3.15.2 (entorno virtual local), FastAPI 0.162.0, uvicorn 0.54.0, pydantic 2.14.1, psycopg2-binary 2.9.13 (PostgreSQL), requests 2.34.2, beautifulsoup4 4.15.0, selenium 4.51.0, pandas 3.1.0 y openpyxl 3.1.5. Las versiones de `requirements.txt` están fijadas con `==` y coinciden con las instaladas en el entorno virtual (comprobado en los metadatos de instalación).

### I.3 Métricas del levantamiento

| Métrica | Valor |
|---|---|
| Endpoints | 42 (25 GET, 15 POST, 2 PATCH), incluida la raíz `/` |
| Tablas de PostgreSQL | 29 (incluye `pais`; 40 filas semilla en el DDL) |
| Campos documentados | 268 (diccionario del capítulo V) |
| Módulos de extracción externa | 13 (`adapters/outbound/external_sources/`) |
| Archivos de prueba y funciones `test_` | 11 y 45 (unittest, `tests/unit/`) |
| Archivos SQL de esquema, migraciones e índices | 7 en `scripts/` |
| Líneas de `postgresql_adapter.py` | 2817 |
| Archivos modificados sin commit | 9 modificados y 8 elementos sin versionar (17 líneas de `git status --short`) |
| Documentos Markdown en la raíz | 8 (3270 líneas en total) |

**Estado del árbol de trabajo (importante).** `fastapi_app.py:20` importa `adapters/inbound/api/routers/latindex.py` y `dependencies.py` importa `config/cache_ttl.py`; ambos archivos **no están versionados**. Por tanto, el contenido de `HEAD` no es autocontenido: un clon limpio de la rama no arrancaría. Sin versionar al levantamiento: `routers/latindex.py`, `config/cache_ttl.py`, `docs/optimizacion-servicio-revistas.md`, `scripts/verificar_cobertura.py`, `tests/carga/`, `tests/unit/test_cache_ttl.py`, `tests/unit/test_db_pool_espera.py` y `graphify-out/` (salida de una herramienta; fuera del alcance de este inventario). Modificados: `dependencies.py`, `fastapi_app.py`, `routers/revistas.py`, `postgresql_adapter.py`, `config/db_pool.py`, `revista_query_repository.py`, `lectura.py` y dos archivos de prueba.

### I.4 Método y evidencia

Lectura del código fuente, de los scripts SQL y del historial de git el 16/12/2026, con cruce contra el código consumidor en el proyecto CONVOCATORIA. El diccionario de datos se contrastó de forma automática contra los `CREATE TABLE` de `scripts/crear_tablas.sql`, `scripts/migration_latindex_catalogo.sql`, `scripts/migration_publindex_homologadas.sql` y `scripts/cargar_qs_asjc.py`: los 29 conjuntos de campos, los tipos y la nulabilidad coinciden sin diferencias. No se leyeron valores del `.env`, no se ejecutó código y no se consultó la base de datos; por ello el contenido real de las tablas, el puerto de arranque y la existencia de ambientes quedan marcados como no verificados.

---

## II. Productos y servicios

**Producto/servicio:** Metrik-Revistas, servicio de extracción, gestión y consulta de revistas científicas. El servicio no declara un contrato OpenAPI propio más allá del generado por FastAPI (`/docs`, (inf)). Todos los endpoints son públicos (ver VII.2).

### II.1 Consulta de revistas por ISSN y año (2 endpoints)

- `GET /revistas/{issn}?anio=`: detalle consolidado (título, ISSN, tipo, país, editorial, acceso abierto, métricas anuales, métrica del año pedido, cobertura, Publindex, ODS, clasificación QS y APC). Es el único endpoint de datos que usa CONVOCATORIA.
- `GET /`: comprobación de disponibilidad, usada como sonda por CONVOCATORIA.

### II.2 Consulta por lote, búsqueda y filtros (6 endpoints)

`POST /revistas/lote` (hasta 2000 ISSN por petición), `GET /revistas` (búsqueda por nombre, mínimo 3 caracteres), `GET /revistas/filtrar` (17 filtros con paginación, máximo 200 por página), `GET /revistas/filtrar/excel` (hasta 5000 filas), `GET /revistas/conteos-por-frecuencia` y `GET /revistas/cache/estadisticas`.

### II.3 Metadatos y catálogos (8 endpoints)

`/paises`, `/tipos`, `/qs-broad`, `/qs-subject`, `/asjc`, `/frecuencias`, `/cuartiles` y `/editoriales` (8 rutas de lectura; `/editoriales` con autocompletado) alimentan los selectores de los clientes. Sumados a los endpoints anteriores dan los 42 del Anexo A.

### II.4 Proyección de cuartiles (1 endpoint)

`POST /revistas/proyectar`: recibe un CSV con ISSN y año; a las filas con año 2026 les asigna el cuartil de 2025 de SCImago y devuelve el CSV con la columna `proyectada` (`adapters/inbound/api/routers/proyeccion.py:14`; `domain/use_cases/lectura.py:279-333`).

### II.5 Publindex y Publindex homologadas (10 endpoints)

Lectura de clasificaciones (A1, A2, B, C), historial por revista, mapas ISSN a clasificación, conteos y Excel del historial de convocatorias, más dos disparadores de extracción (`/etl/publindex/scrape`, `/etl/publindex/homologadas`). Detalle en el Anexo A.

### II.6 Latindex (1 endpoint de consulta y 3 de carga)

`POST /latindex/indizaciones-excel` enriquece un Excel del usuario con la columna `Indizaciones Latindex` (archivo del router sin versionar). Las cargas son `/etl/latindex`, `/etl/latindex-catalogo` y `/etl/latindex-excel`.

### II.7 Carga de fuentes (ETL): 12 endpoints de carga en `/etl/*`, 2 en `/etl/publindex/*` y 2 de consulta del proceso

| Fuente | Entrada | Destino | Disparador | Modo |
|---|---|---|---|---|
| OpenAlex | API `sources` y `works` | `openalex_records`, `revista_issn_index` | `POST /etl/openalex`; `PATCH /etl/openalex/actualizar`; `python main.py`; `scripts/reprocesar_apc_openalex.py` | Segundo plano o síncrono; manual |
| Scopus API | API de Elsevier | `scopus_records` | `POST /etl/scopus` | Segundo plano; manual |
| Scopus Excel mensual | Excel subido | `scopus_excelMar`, `scopus_coverage` (borra y reinserta la cobertura de cada revista, `postgresql_adapter.py:291`) | `POST /etl/scopus-excel` | Segundo plano; manual (mensual, (inf)) |
| SCImago CSV | `scimagojr_AAAA.csv` (separador `;`) | `scimago_records`, `scimago_anual` | `POST /etl/scimago-excel` | Segundo plano; manual (anual, (inf)) |
| SCImago scraping | scimagojr.com por ISSN | `scimago_records`, `scimago_anual` | `POST /etl/scimago-scraper` | Síncrono |
| Latindex por ISSN | latindex.org (Solr y ficha) | `latindex_records` | `POST /etl/latindex` | Segundo plano |
| Latindex catálogo | latindex.org por país | `latindex_catalogo`, `latindex_indices`, `latindex_catalogo_indizaciones` | `POST /etl/latindex-catalogo` | Segundo plano |
| Latindex Excel | Excel subido | `latindex_records` | `POST /etl/latindex-excel` | Segundo plano |
| Portal ISSN | portal.issn.org por ISSN | `issn_portal_records`, `fuente_cobertura` | `POST /etl/issn-portal`; `PATCH /etl/issn-portal/actualizar` | Segundo plano o síncrono |
| DOAJ | CSV subido | `doaj_records` | `POST /etl/doaj-excel` | Síncrono |
| Publindex clasificadas | Selenium sobre scienti.minciencias.gov.co | `publindex_revistas`, `_issns`, `_instituciones`, `_historial` | `POST /etl/publindex/scrape` | Segundo plano |
| Publindex homologadas | API JSON `revistasHomologadas/{id}` (ids 1300 a 77999, 20 trabajadores por defecto) | `publindex_homologadas`, `publindex_homologadas_historial` | `POST /etl/publindex/homologadas` | Segundo plano |
| QS y ASJC | `scripts/data/asjc_qs_classifications.json` (no versionado) | `qs_*`, `asjc_*`, `revista_asjc` | `python scripts/cargar_qs_asjc.py` | Manual |
| Tasas de cambio (APC) | frankfurter.app | Solo memoria (`apc_resolver`) | Al consultar revistas DOAJ con APC no USD | Caché de proceso |

También hay `GET /etl/logs` (transmisión SSE de los logs del servidor) y `GET /etl/historial` (última ejecución por fuente desde `log_extraccion`).

### II.8 Frecuencia, tiempos, riesgos y controles

- **Frecuencia de ejecución.** Consultas: a demanda mientras el proceso uvicorn esté activo. Cargas: manuales, sin programador (no hay cron, APScheduler ni Celery en el repositorio). Los trabajos periódicos de precalentamiento viven en CONVOCATORIA (`project/infrastructure/precalentar_revistas.py`, `precalentar_estado_revistas.py`), no en este repositorio.
- **Tiempos con evidencia.** Espera máxima por conexión del pool: `DB_POOL_TIMEOUT` (10 s por defecto), después 503 con `Retry-After: 2` (`config/db_pool.py:18`; `routers/revistas.py:259-270`). Caché de detalle: `REVISTAS_CACHE_TTL` (900 s) y tope `REVISTAS_CACHE_MAX` (5000). Conversión de divisas: espera de 3 s (`domain/services/apc_resolver.py`). Publindex homologadas: reintentos urllib3 (3, retroceso 1,0) y espera de 15 s. Tiempos de respuesta medidos por el responsable (no por este levantamiento) constan en `docs/optimizacion-servicio-revistas.md` (fecha 10/12/2026, PostgreSQL local): por ejemplo, 1000 ISSN pasaron de 165,3 s a 3,2 s y 40 usuarios × 100 ISSN dejaron de producir el 70,6 % de errores. Tiempos en un ambiente de producción: **PENDIENTE DE VALIDACIÓN**.
- **Riesgos identificados (resumen; matriz completa de 17 riesgos en el Anexo D).** API sin autenticación con endpoints de escritura y de extracción públicos; credencial literal en un documento rastreado; árbol de trabajo no confirmado que impide un arranque desde un clon limpio; script destructivo en la raíz; documentación con endpoints y variables inexistentes; cachés y pool por proceso; scraping de terceros frágil; tareas en segundo plano sin persistencia; sin CI, Dockerfile ni respaldos documentados.
- **Controles existentes (solo los implementados).** Semáforo y espera acotada del pool con respuesta 503 (`config/db_pool.py:15-19`); caché con TTL, tope y una sola carga por clave (`config/cache_ttl.py`); invalidación de caché tras escrituras (`fastapi_app.py:46-65`); `rollback` de la unidad de trabajo ante excepción y liberación de la conexión (`adapters/outbound/database/postgresql_unit_of_work.py:46-54`); registro de cada carga en `log_extraccion`; pausas aleatorias y reintentos con retroceso en los extractores; `.env` fuera del control de versiones (`.gitignore:1-2`); pruebas unitarias de casos de uso, cachés, pool, rutas y carga de Scopus.
- **Consideraciones especiales.** La unión entre fuentes se hace por ISSN normalizado (`REPLACE(issn,'-','')`), sin claves foráneas entre ellas; la calidad del cruce depende del ISSN. Los correos de contacto de revistas (campos `correo` y `email`) son datos potencialmente personales y se almacenan sin una política documentada.

---

## III. Componentes operativos

### III.1 Entradas, insumos y fuentes

- Peticiones HTTP de clientes (principalmente el backend CONVOCATORIA): parámetros de consulta, JSON y archivos multipart (CSV y Excel).
- Fuentes externas: OpenAlex, API de Scopus, scimagojr.com, latindex.org, portal.issn.org, scienti.minciencias.gov.co (Selenium y API JSON) y frankfurter.app.
- Archivos subidos por el operador: Excel de Scopus, CSV de SCImago, CSV de DOAJ y Excel de Latindex.
- Archivo local `scripts/data/asjc_qs_classifications.json` (no versionado por la regla `*.json`, `.gitignore:40`).
- Variables de entorno y `.env` local no versionado (solo nombres, ver VII.3).

### III.2 Flujo 1: consulta de una revista desde Metri-K (`GET /revistas/{issn}`)

1. **Origen.** El backend CONVOCATORIA arma la URL con la base `REVISTAS_API_URL` (por defecto `http://localhost:8002`), el ISSN y, opcionalmente, `?anio=AAAA`. Envía además `Authorization: Bearer` desde `REVISTAS_API_TOKEN`, que este servicio **no valida** (ver VII.2). Esperas del cliente: 3 s (`journal_quartiles.py`), 20 s (`_RevistaLookup`, `auditoria.py`) o 30 s (scripts).
2. **Entrada al servicio.** FastAPI aplica CORS abierto y el middleware `_InvalidarCacheTrasEscrituras`, que solo limpia la caché en métodos no GET (`fastapi_app.py:38-65`).
3. **Router.** `get_revista_by_issn` (`routers/revistas.py:241`) inyecta `ObtenerRevistaPorIssnUseCase` con la unidad de trabajo y la caché `revistas_cache` (`dependencies.py:54-55`).
4. **Normalización.** `IssnNormalizer.normalize` quita el guion y completa a 8 caracteres, sin validar el dígito de control (`domain/value_objects/filtros.py:28-40`).
5. **Caché.** `obtener_muchos` busca la base de la revista **sin año** por ISSN; si hay acierto no toca la base de datos; si otro hilo ya la carga, espera su resultado (una sola carga por clave); las ausentes también se guardan como `None` (`config/cache_ttl.py`).
6. **Base de datos (solo en fallo de caché).** Toma una conexión del pool (semáforo de `DB_POOL_MAX`, espera `DB_POOL_TIMEOUT`) y ejecuta `find_base_lote`: una consulta por tabla con `unnest` y `LATERAL ... LIMIT 1`, en tandas de 500 (`postgresql_adapter.py:909-960, 1098-1135, 1345-1365`; `docs/optimizacion-servicio-revistas.md`). Para APC de DOAJ en moneda distinta de USD, `ApcResolver` llama a frankfurter.app dentro de la consulta (riesgo R09).
7. **Año.** `aplicar_anio` (`lectura.py:85-116`) agrega `metrica_del_anio`, `anio_consultado` y `anio_encontrado` sin modificar el objeto en caché.
8. **Respuesta.** JSON con el objeto de la revista. Errores: 404 `Revista no encontrada`; 503 con `Retry-After: 2` si el pool está saturado; 500 `Error interno`.

### III.3 Flujo 2: consulta por lote (`POST /revistas/lote`)

Cuerpo con 1 a 2000 ítems (`routers/revistas.py:271-283`). El caso de uso deduplica ISSN, consulta una sola vez las claves que no están en caché con **una** conexión y aplica el año de cada ítem en memoria; devuelve `{total, encontradas, resultados[]}` en el mismo orden de entrada. CONVOCATORIA no usa este endpoint (la propia documentación de optimización recomienda su adopción, riesgo 4 del documento).

### III.4 Flujo 3: carga de una fuente (patrón común de `/etl/*`)

1. El operador invoca el endpoint (con archivo, cuerpo JSON o sin entrada).
2. Si es de segundo plano, el router registra la tarea en `BackgroundTasks` y responde de inmediato con un mensaje (código 200, no 202). Si es síncrono, responde al terminar.
3. `_run_uc` (`routers/etl.py:100-110`) ejecuta el caso de uso (`domain/use_cases/etl.py`); una excepción solo queda en el log como `ETL_ERROR` y el cliente no la recibe.
4. El caso de uso obtiene los registros de la fuente (API, scraping o archivo), y por cada uno abre una unidad de trabajo, guarda y confirma (`commit`) o revierte; los fallos por registro se cuentan en `errores`.
5. `_registrar` escribe en `log_extraccion` (fuente, consulta, estado `exitoso` o `parcial`, registros, mensaje).
6. Al terminar la petición, el middleware vacía `revistas_cache`; los cachés de Publindex se invalidan en su propia tarea.

Variantes por fuente:

- **Scopus Excel (mensual).** Por fila: `save_excel` y `save_coverage` atómicos; la cobertura anterior de la revista se borra antes de insertar (`etl.py:289-325`; prueba `test_scopus_excel_recarga.py`).
- **SCImago CSV (anual).** El año se extrae del nombre del archivo con la expresión `\d{4}` (400 si no hay); el contenido se asigna al origen desde el router (`etl.py:157-173`, acoplamiento a un atributo privado).
- **Latindex por ISSN.** Parte de los ISSN de `scopus_excelMar` sin registro en Latindex, busca primero el ISSN y luego el e-ISSN y cuenta `no_encontradas` (`etl.py:328-375`).
- **Publindex clasificadas.** Selenium con Chrome por categoría; cada revista se guarda con su propia conexión del pool; al final registra `PUBLINDEX` en el log (`routers/publindex.py:56-90`).
- **Publindex homologadas.** Recorre el rango de ids con un `ThreadPoolExecutor` (1 a 50 trabajadores) y reintentos; `id_desde` debe ser menor o igual que `id_hasta`.
- **QS y ASJC.** `python scripts/cargar_qs_asjc.py` crea las 6 tablas y las carga desde el JSON local.
- **Índices.** `python scripts/aplicar_indexes.py [--file] [--analyze]` aplica `indexes_filtrar.sql` por defecto (`--file` permite indicar otro archivo, como `indexes_issn_normalizado.sql`).

### III.5 Flujo 4: filtrado y exportación

`GET /revistas/filtrar` valida los filtros (400 si son inválidos: `routers/revistas.py:62-92`), aplica la cascada QS/ASJC (área amplia, subárea, código ASJC) y devuelve la página con `total`. `GET /revistas/filtrar/excel` genera con pandas y openpyxl un libro de hasta 5000 filas (`lectura.py:38`) y responde 400 si no hay resultados.

### III.6 Flujo 5: proyección de cuartiles

Se lee el CSV, se consulta con una sola consulta el cuartil de 2025 de todos los ISSN y se completan las filas con año 2026 en la columna `proyectada` (`lectura.py:279-333`).

### III.7 Entregables

Respuestas JSON, archivos XLSX y CSV generados al vuelo, registros en las 29 tablas, historial de cargas en `log_extraccion` y `revistas_logs`, y este inventario técnico con sus diagramas.

### III.8 Dependencias entre componentes y relación con Metri-K

| Componente | Dependencia | Detalle |
|---|---|---|
| Metrik-Revistas | PostgreSQL | Obligatoria: sin `DATABASE_URL` el pool no se crea (`RuntimeError`, `db_pool.py:25-27`) |
| Metrik-Revistas | OpenAlex, Scopus, SCImago, Latindex, Portal ISSN, Minciencias, frankfurter.app | Solo para cargas y, en el caso de las divisas, también para consultas con APC no USD |
| Metrik-Revistas | Chrome y controlador | Solo para Publindex por Selenium |
| CONVOCATORIA (backend de Metri-K) | Metrik-Revistas | Cliente de solo lectura mediante `REVISTAS_API_URL` (por defecto `http://localhost:8002`) |

Uso comprobado de endpoints por CONVOCATORIA (todos con base `REVISTAS_API_URL`):

| Endpoint | Dónde se usa en CONVOCATORIA |
|---|---|
| `GET /revistas/{issn}?anio=` | `scripts/clasificar_publicaciones.py:70`; `api/services/bibliographic_report_service.py:97-132` (clase `_RevistaLookup`, también usada por `scripts/export_informe_institucional.py` y `journal_quartiles.py:161`); `api/services/scopus_production_report_service.py:301`; `api/services/scopus_publication_ranking_service.py:184`; `project/application/use_cases/publications/auditoria.py:152`; `api/routers/revistas.py:50` (proxy con la base fija en `localhost:8002` en la línea 15, no en el entorno) |
| `GET /` | `project/infrastructure/precalentar_revistas.py:94` (sonda de salud); `scripts/clasificar_publicaciones.py:175` |

No usa `/revistas/lote`, `/revistas/filtrar`, `/publindex/*`, `/etl/*` ni `/latindex/*`. No verificado: la ruta que emplean `scripts/proyectar_publicaciones.py`, `_RevistaClient` en `scripts/top_pubs_correspondencia.py` y `api/services/eid_journal_lookup_service.py` (**PENDIENTE DE VALIDACIÓN**). Los trabajos de precalentamiento de CONVOCATORIA (`PRECALENTAR_ESTADO_REVISTAS_HORAS`, 144 por defecto) también dependen de este servicio. Líder, TI y custodios: **PENDIENTE DE VALIDACIÓN**.

```mermaid
sequenceDiagram
    autonumber
    participant C as CONVOCATORIA (Metri-K)
    participant A as FastAPI (fastapi_app)
    participant R as router revistas
    participant U as ObtenerRevistaPorIssnUseCase
    participant K as revistas_cache
    participant P as Pool de conexiones
    participant B as PostgreSQL
    participant X as frankfurter.app
    C->>A: GET /revistas/{issn}?anio=AAAA (Authorization Bearer, no se valida)
    A->>R: CORS abierto y middleware (GET no invalida la cache)
    R->>U: execute(issn, anio)
    U->>U: IssnNormalizer: quita guion, 8 caracteres
    U->>K: obtener_muchos([issn])
    alt acierto de cache
        K-->>U: base de la revista (sin anio)
    else fallo de cache (una sola carga por clave)
        K->>P: toma conexion (semaforo, espera hasta DB_POOL_TIMEOUT)
        alt pool saturado
            P-->>R: PoolError
            R-->>C: 503 con Retry-After 2
        else conexion disponible
            P->>B: find_base_lote (unnest + LATERAL, tandas de 500)
            B-->>P: filas de SCImago, Scopus, Latindex, DOAJ, Publindex y QS
            opt APC de DOAJ en moneda distinta de USD
                P->>X: tasa de cambio (espera 3 s)
                X-->>P: tasa
            end
            P-->>K: base de la revista o None
            K-->>U: base (se guarda por REVISTAS_CACHE_TTL)
        end
    end
    U->>U: aplicar_anio (metrica_del_anio, anio_consultado, anio_encontrado)
    alt revista no encontrada
        U-->>R: None
        R-->>C: 404 Revista no encontrada
    else encontrada
        U-->>R: objeto de la revista
        R-->>C: 200 JSON
    end
```

```mermaid
flowchart TD
    OP["Operador / script"] --> EP{"Disparador"}
    EP -->|"POST /etl/* con archivo o JSON"| RTR["router etl o publindex"]
    EP -->|"python main.py"| CLI["main.py: ETL OpenAlex"]
    EP -->|"python scripts/cargar_qs_asjc.py"| QS["DDL y carga QS/ASJC desde JSON local"]
    RTR --> MODO{"Modo"}
    MODO -->|"segundo plano"| BG["BackgroundTasks<br/>responde 200 de inmediato"]
    MODO -->|"sincrono"| SY["responde al terminar"]
    BG --> RUN["_run_uc: ejecuta el caso de uso"]
    SY --> RUN
    CLI --> RUN
    RUN --> SRC["Fuente: API, scraping o archivo"]
    SRC --> LOOP["Por cada registro: unidad de trabajo<br/>save y commit, o rollback"]
    LOOP --> CNT["Cuenta guardadas, errores y no encontradas"]
    CNT --> LOG[("log_extraccion<br/>exitoso o parcial")]
    RUN -.->|"excepcion: solo log ETL_ERROR"| ERR["El cliente no recibe el error"]
    LOG --> INV["Middleware vacia revistas_cache<br/>tras escrituras fuera de /revistas"]
    LOOP --> DB[("PostgreSQL")]
    QS --> DB
    subgraph FUENTES["Fuentes y destino principal"]
        F1["OpenAlex -> openalex_records, revista_issn_index"]
        F2["Scopus API -> scopus_records"]
        F3["Scopus Excel -> scopus_excelMar, scopus_coverage"]
        F4["SCImago CSV o scraper -> scimago_records, scimago_anual"]
        F5["Latindex ISSN, catalogo o Excel -> latindex_*"]
        F6["Portal ISSN -> issn_portal_records, fuente_cobertura"]
        F7["DOAJ CSV -> doaj_records"]
        F8["Publindex Selenium -> publindex_*"]
        F9["Homologadas API JSON -> publindex_homologadas*"]
    end
    SRC -.-> FUENTES
```

---

## IV. Recursos tecnológicos y ambientes

### IV.1 Stack

| Capa | Tecnología | Versión | Uso |
|---|---|---|---|
| Lenguaje | CPython | 3.15.2 (entorno virtual; el README dice 3.11+, `requirements.txt:1` dice 3.15) | Ejecución |
| API | FastAPI / uvicorn / pydantic | 0.162.0 / 0.54.0 / 2.14.1 | Servicio HTTP ASGI y esquemas |
| Base de datos | PostgreSQL con psycopg2-binary | 2.9.13 (versión del servidor: **PENDIENTE DE VALIDACIÓN**) | Almacenamiento y pool de conexiones |
| Extracción | requests / urllib3 / beautifulsoup4 | 2.34.2 / 2.8.0 / 4.15.0 | HTTP y scraping HTML |
| Extracción | selenium / webdriver-manager | 4.51.0 / 4.1.2 | Publindex con Chrome |
| Datos | pandas / numpy / openpyxl | 3.1.0 / 2.5.4 / 3.1.5 | Excel, CSV y proyección |
| Utilidades | python-dotenv / python-multipart / watchfiles | 1.2.4 / 0.0.32 / 1.3.0 | `.env`, cargas de archivos y recarga (`--reload`) |
| Pruebas | unittest | Biblioteca estándar | `tests/unit/` |

Sin ORM ni herramienta de migraciones. Starlette 1.10.0 es dependencia transitiva.

### IV.2 Arquitectura y estructura de carpetas

Arquitectura de puertos y adaptadores (hexagonal) con **fugas** respecto de sus propias reglas (ver VIII.8). El *composition root* es `adapters/inbound/api/dependencies.py:1-8`.

| Carpeta o archivo | Responsabilidad |
|---|---|
| `adapters/inbound/api/` | `fastapi_app.py` (app, CORS, middleware, ciclo de vida), `dependencies.py`, `schemas.py`, `log_stream.py` y `routers/` (revistas, metadatos, proyeccion, etl, publindex y latindex) |
| `adapters/inbound/cli/` | Solo `__init__.py` (vacío) |
| `adapters/outbound/database/` | `postgresql_adapter.py` (2817 líneas, implementa todos los puertos) y `postgresql_unit_of_work.py` |
| `adapters/outbound/external_sources/` | 13 módulos: OpenAlex, Scopus (API y Excel), SCImago (CSV y scraper), Latindex (adaptador, catálogo y Excel), Portal ISSN, DOAJ y Publindex (Selenium, homologadas por Selenium sin uso y homologadas por API) |
| `domain/` | `entities`, `repositories` (puertos), `use_cases` (`lectura.py`, `etl.py`), `services` (`apc_resolver.py`, `issn_service.py`) y `value_objects` |
| `config/` | `db_pool.py` (pool y semáforo) y `cache_ttl.py` (caché con TTL; sin versionar) |
| `application/` | Solo `__init__.py` (vacío) |
| `scripts/` | DDL, migraciones, índices y scripts de carga o corrección (ver VIII.6) |
| `tests/` | `unit/` (11 archivos), `integration/` (vacío) y `carga/` (script manual y JSON; sin versionar) |
| `docs/` | `inventario-documental/` (inventario previo) y `optimizacion-servicio-revistas.md` (sin versionar); esta carpeta añade `inventario-tecnico/` |
| Raíz | `main.py`, ocho documentos Markdown, `requirements.txt`, scripts sueltos, `revis.zip`, `logs/` |

```mermaid
flowchart LR
    subgraph CLI["Entradas"]
        CONV["CONVOCATORIA<br/>backend de Metri-K<br/>GET revistas por ISSN"]
        OPER["Operador<br/>cargas /etl/* y main.py"]
    end
    subgraph IN["adapters/inbound/api"]
        APP["fastapi_app.py<br/>CORS abierto, middleware de cache"]
        RT["routers<br/>revistas, metadatos, proyeccion,<br/>etl, publindex, latindex"]
        DEP["dependencies.py<br/>composition root"]
    end
    subgraph DOM["domain"]
        UC["use_cases<br/>lectura.py, etl.py"]
        PUE["repositories<br/>puertos abstractos"]
        SRV["services<br/>apc_resolver, issn_service"]
    end
    subgraph CFG["config"]
        POOL["db_pool.py<br/>pool + semaforo"]
        CACHE["cache_ttl.py<br/>revistas_cache"]
    end
    subgraph OUT["adapters/outbound"]
        PG["postgresql_adapter.py<br/>y unit of work"]
        EXT["external_sources<br/>13 modulos"]
    end
    DB[("PostgreSQL<br/>29 tablas")]
    FUENTES["OpenAlex, Scopus, SCImago,<br/>Latindex, Portal ISSN,<br/>Minciencias, DOAJ (CSV)"]
    FX["frankfurter.app"]
    CONV -->|"HTTP"| APP
    OPER -->|"HTTP / CLI"| APP
    APP --> RT --> DEP --> UC
    UC --> PUE
    UC --> CACHE
    PUE -.->|"implementa"| PG
    UC --> EXT
    SRV --> FX
    PG --> POOL --> DB
    EXT --> FUENTES
    RT -.->|"fuga: SQL directo<br/>etl, publindex, latindex"| POOL
    SRV -.->|"fuga: requests en el dominio"| FX
```

### IV.3 Ambientes

| Ambiente | Nombre del servidor / host | Ruta de acceso / IP |
|---|---|---|
| Desarrollo | Equipo local del responsable ((inf): sin despliegue documentado) | Puerto no fijado en el código; la documentación dice 8000 y CONVOCATORIA asume 8002 por defecto; base de datos por `DATABASE_URL` en el `.env` local (valor no publicado) |
| Pruebas | **PENDIENTE DE VALIDACIÓN** (sin evidencia de ambiente) | **PENDIENTE DE VALIDACIÓN** |
| Producción | **PENDIENTE DE VALIDACIÓN** (existe la rama `produccion`, sin evidencia del servidor) | **PENDIENTE DE VALIDACIÓN** |

Integración continua: no existe. `.github/` contiene solo `CODEOWNERS` (propietario único; sin flujos de trabajo). No hay `Dockerfile` en el repositorio, aunque `GUIA_INTEGRACION.md:594` y `:614` documentan un `docker-compose`.

```mermaid
flowchart TB
    subgraph DEV["Desarrollo: equipo local del responsable (inf, sin despliegue documentado)"]
        VENV["venv Python 3.15.2"] --> UV["uvicorn adapters.inbound.api.fastapi_app:app<br/>puerto no fijado en el codigo"]
        UV --> PGL[("PostgreSQL por DATABASE_URL<br/>valor no publicado")]
        ENVF[".env local no versionado"] -.-> UV
        CH["Chrome (solo Publindex por Selenium)"] -.-> UV
    end
    subgraph PRU["Pruebas: PENDIENTE DE VALIDACION"]
        P1["Sin evidencia de ambiente.<br/>Sin CI: .github solo tiene CODEOWNERS"]
    end
    subgraph PRO["Produccion: PENDIENTE DE VALIDACION"]
        P2["Existe la rama produccion (ultimo commit 28/10/2026).<br/>Sin Dockerfile ni guia de despliegue verificada"]
    end
    DEV -->|"GitHub: JuanArenas2002/Metrik-Revistas"| GH[("Repositorio remoto")]
    CONV["CONVOCATORIA (Metri-K)<br/>REVISTAS_API_URL, por defecto localhost:8002"] -->|"HTTP"| UV
    UV -->|"HTTPS salida"| EXT["OpenAlex, Scopus, SCImago, Latindex,<br/>Portal ISSN, Minciencias, frankfurter.app"]
    GW["Gateway o red que proteja la API:<br/>PENDIENTE DE VALIDACION"] -.-> UV
```

### IV.4 Interfaces e integraciones

La API expone REST/JSON, XLSX, CSV y SSE (`/etl/logs`), con CORS abierto (`allow_origins=["*"]`, `fastapi_app.py:38-43`). Integraciones salientes (solo nombres de variables):

| Servicio | Cliente y base | Variable | Límites y esperas |
|---|---|---|---|
| OpenAlex | requests; api.openalex.org (`openalex_adapter.py:13-14`) | `OPENALEX_API_KEY` (opcional) | 30 s y 15 s; 3 intentos con retroceso; pausa de 0,2 s al paginar |
| Scopus (Elsevier) | requests; api.elsevier.com (`scopus_adapter.py:13-14`) | `SCOPUS_API_KEY`, `SCOPUS_AFFILIATION_IDS` | 30 s y 15 s; 3 intentos; 25 por página |
| SCImago | requests y BeautifulSoup; scimagojr.com | Sin clave | 20 s; pausas aleatorias de 2 a 4 s |
| Latindex | requests; latindex.org (Solr y catálogo) | Sin clave | 15 s; pausas de 1 a 3 s y de 6 a 12 s entre países |
| Portal ISSN | requests y BeautifulSoup; portal.issn.org | Sin clave | 15 s |
| DOAJ | Sin HTTP: CSV subido | — | — |
| Publindex (Minciencias) | Selenium con Chrome y API JSON `revistasHomologadas/{id}` | Sin clave | Reintentos urllib3 (3, retroceso 1,0, códigos 429 y 5xx), 15 s, máximo 50 trabajadores |
| frankfurter.app | requests | Sin clave | 3 s; caché de fallo de 600 s; llamada dentro de la consulta |
| CONVOCATORIA (consumidor) | HTTP | `REVISTAS_API_URL` (lado consumidor) | 3 a 30 s según el cliente |

---

## V. Bases de datos

### V.1 Motor, conexión y finalidad

- **Motor.** PostgreSQL con psycopg2. Conexión por la variable `DATABASE_URL` (obligatoria; `config/db_pool.py:25-27`). La documentación sugiere un nombre de base `metrik_revistas` en `localhost:5432` (`README.md:178`), no verificado contra un ambiente real. Credenciales: solo en el `.env` local; no se registran aquí.
- **Pool.** `ThreadedConnectionPool` con `DB_POOL_MIN` (1), `DB_POOL_MAX` (10) y `DB_POOL_TIMEOUT` (10 s), más un semáforo por proceso (`db_pool.py:15-23`).
- **Finalidad.** Conservar por fuente los registros extraídos de revistas, su historial anual (SCImago), la cobertura, la clasificación Publindex y homologada, la jerarquía QS/ASJC y el registro de cada carga.
- **Servidor, versión y nombre real de la base:** **PENDIENTE DE VALIDACIÓN**.

### V.2 Resumen de las 29 tablas

El encargo hablaba de «29 tablas + `pais`»; el DDL versionado define **29 tablas en total, incluida `pais`** (18 en `crear_tablas.sql`, 5 en migraciones y 6 en `cargar_qs_asjc.py`). Se comprobó automáticamente que el diccionario cubre exactamente esas 29.

| Dominio | Tablas |
|---|---|
| Base y trazabilidad (5) | `openalex_records`, `revista_issn_index`, `log_extraccion`, `revistas_logs`, `pais` |
| SCImago, Scopus, DOAJ y Portal ISSN (8) | `scimago_records`, `scimago_anual`, `scopus_records`, `scopus_excelMar`, `scopus_coverage`, `doaj_records`, `issn_portal_records`, `fuente_cobertura` |
| Latindex (4) | `latindex_records`, `latindex_catalogo`, `latindex_indices`, `latindex_catalogo_indizaciones` |
| Publindex (6) | `publindex_revistas`, `publindex_issns`, `publindex_instituciones`, `publindex_historial`, `publindex_homologadas`, `publindex_homologadas_historial` |
| QS y ASJC (6) | `qs_broad_faculty_area`, `qs_subject_area`, `asjc_classification`, `qs_subject_broad`, `asjc_qs_subject`, `revista_asjc` |

Convención de nombres: PostgreSQL guarda `scopus_excelMar` en minúsculas (`scopus_excelmar`); los scripts usan la forma en minúsculas.

### V.3 Diccionario de datos completo

Leyenda: PK clave primaria; FK clave foránea; UQ restricción única. «Nulable» sigue el DDL (No si es PK o `NOT NULL`).

#### Dominio Base y trazabilidad (5 tablas)

**`openalex_records`** (29 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| openalex_records | `id` | SERIAL | PK | No | Identificador interno |
| openalex_records | `openalex_id` | VARCHAR(100) | UQ | Sí | ID de fuente en OpenAlex (URL sin prefijo) |
| openalex_records | `issn_l` | VARCHAR(20) | — | Sí | ISSN-L |
| openalex_records | `issn` | JSONB | — | Sí | Lista de ISSN |
| openalex_records | `display_name` | VARCHAR(500) | — | Sí | Nombre |
| openalex_records | `alternate_titles` | JSONB | — | Sí | Títulos alternos |
| openalex_records | `country_code` | CHAR(2) | — | Sí | País (código) |
| openalex_records | `country_name` | VARCHAR(100) | — | Sí | País (nombre) |
| openalex_records | `homepage_url` | VARCHAR(500) | — | Sí | Sitio web |
| openalex_records | `is_oa` | BOOLEAN | — | Sí | Open access |
| openalex_records | `is_in_doaj` | BOOLEAN | — | Sí | Indexada en DOAJ |
| openalex_records | `type` | VARCHAR(50) | — | Sí | Tipo de fuente |
| openalex_records | `host_organization` | VARCHAR(200) | — | Sí | ID organización editora |
| openalex_records | `host_organization_name` | VARCHAR(300) | — | Sí | Nombre editorial |
| openalex_records | `first_publication_year` | INTEGER | — | Sí | Primer año de publicación |
| openalex_records | `last_publication_year` | INTEGER | — | Sí | Último año |
| openalex_records | `works_count` | INTEGER | — | Sí | Nº de trabajos |
| openalex_records | `cited_by_count` | INTEGER | — | Sí | Citas recibidas |
| openalex_records | `h_index` | INTEGER | — | Sí | h-index |
| openalex_records | `i10_index` | INTEGER | — | Sí | i10 |
| openalex_records | `mean_citedness_2yr` | NUMERIC(10,4) | — | Sí | Citas medias 2 años |
| openalex_records | `topics` | JSONB | — | Sí | Temas |
| openalex_records | `counts_by_year` | JSONB | — | Sí | Serie anual |
| openalex_records | `ods` | JSONB | — | Sí | ODS derivados de works (commit bc83e96) |
| openalex_records | `apc_usd` | INTEGER | — | Sí | APC en USD |
| openalex_records | `apc_moneda` | VARCHAR(10) | — | Sí | Moneda original del APC |
| openalex_records | `apc_precio` | NUMERIC(10,2) | — | Sí | Precio original |
| openalex_records | `raw_data` | JSONB | — | Sí | Respuesta completa |
| openalex_records | `extraido_en` | TIMESTAMP | — | Sí | Fecha de extracción (default NOW) |

**`revista_issn_index`** (4 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| revista_issn_index | `issn` | VARCHAR(20) | PK | No | ISSN de búsqueda (índice espejo) |
| revista_issn_index | `openalex_record_id` | INTEGER | FK→openalex_records.id | No | Revista de OpenAlex |
| revista_issn_index | `issn_l` | VARCHAR(20) | — | Sí | ISSN-L |
| revista_issn_index | `display_name` | VARCHAR(500) | — | Sí | Nombre |

**`log_extraccion`** (7 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| log_extraccion | `id` | SERIAL | PK | No | Identificador |
| log_extraccion | `fuente` | VARCHAR(50) | — | No | Etiqueta de fuente (OPENALEX, SCOPUS, SCIMAGO, LATINDEX, ISSN_PORTAL, DOAJ, PUBLINDEX, etc.) |
| log_extraccion | `query` | VARCHAR(200) | — | Sí | Consulta o archivo |
| log_extraccion | `estado` | VARCHAR(50) | — | Sí | exitoso o parcial |
| log_extraccion | `registros` | INTEGER | — | Sí | Guardados (default 0) |
| log_extraccion | `mensaje` | TEXT | — | Sí | Resumen |
| log_extraccion | `ejecutado_en` | TIMESTAMP | — | Sí | Fecha (default NOW) |

**`revistas_logs`** (8 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| revistas_logs | `id` | SERIAL | PK | No | Identificador |
| revistas_logs | `issn` | VARCHAR(20) | — | Sí | ISSN |
| revistas_logs | `eissn` | VARCHAR(20) | — | Sí | e-ISSN |
| revistas_logs | `fuente` | VARCHAR(50) | — | Sí | Fuente del cambio |
| revistas_logs | `campo` | VARCHAR(100) | — | Sí | Campo modificado |
| revistas_logs | `valor_anterior` | TEXT | — | Sí | Valor anterior |
| revistas_logs | `valor_nuevo` | TEXT | — | Sí | Valor nuevo |
| revistas_logs | `fecha_cambio` | TIMESTAMP | — | Sí | Fecha (default NOW) |

**`pais`** (3 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| pais | `codigo` | CHAR(2) | PK | No | Código ISO |
| pais | `nombre_es` | VARCHAR(100) | — | No | Nombre en español (40 filas semilla) |
| pais | `nombre_en` | VARCHAR(100) | — | No | Nombre en inglés |

#### Dominio SCImago, Scopus, DOAJ y Portal ISSN (8 tablas)

**`scimago_records`** (13 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| scimago_records | `id` | SERIAL | PK | No | Identificador |
| scimago_records | `source_id` | VARCHAR(200) | UQ | No | ID de fuente SCImago (clave de scimago_anual) |
| scimago_records | `titulo` | VARCHAR(500) | — | Sí | Título |
| scimago_records | `tipo` | VARCHAR(100) | — | Sí | journal, book series, conference and proceedings, trade journal |
| scimago_records | `issn_print` | VARCHAR(20) | — | Sí | ISSN impreso |
| scimago_records | `eissn` | VARCHAR(20) | — | Sí | ISSN electrónico |
| scimago_records | `editorial` | VARCHAR(300) | — | Sí | Editorial |
| scimago_records | `pais` | VARCHAR(100) | — | Sí | País |
| scimago_records | `region` | VARCHAR(100) | — | Sí | Región |
| scimago_records | `open_access` | BOOLEAN | — | Sí | Open access |
| scimago_records | `coverage` | VARCHAR(200) | — | Sí | Cobertura textual |
| scimago_records | `areas_tematicas` | JSONB | — | Sí | Áreas temáticas |
| scimago_records | `extraido_en` | TIMESTAMP | — | Sí | Fecha de extracción |

**`scimago_anual`** (11 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| scimago_anual | `id` | SERIAL | PK | No | Identificador |
| scimago_anual | `source_id` | VARCHAR(200) | FK→scimago_records.source_id | No | Revista |
| scimago_anual | `anio` | INTEGER | UQ(source_id,anio) | No | Año de la métrica |
| scimago_anual | `cuartil` | VARCHAR(5) | — | Sí | Q1-Q4 de ese año |
| scimago_anual | `sjr` | NUMERIC(10,3) | — | Sí | SJR |
| scimago_anual | `h_index` | INTEGER | — | Sí | h-index |
| scimago_anual | `total_docs` | INTEGER | — | Sí | Documentos del año |
| scimago_anual | `total_docs_3years` | INTEGER | — | Sí | Documentos de 3 años |
| scimago_anual | `total_citas_3years` | INTEGER | — | Sí | Citas de 3 años |
| scimago_anual | `citas_por_doc` | NUMERIC(10,3) | — | Sí | Citas por documento |
| scimago_anual | `categorias` | JSONB | — | Sí | Categorías con cuartil |

**`scopus_records`** (19 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| scopus_records | `id` | SERIAL | PK | No | Identificador |
| scopus_records | `source_id` | VARCHAR(50) | UQ | No | ID de fuente Scopus |
| scopus_records | `issn` | VARCHAR(20) | — | Sí | ISSN impreso |
| scopus_records | `eissn` | VARCHAR(20) | — | Sí | ISSN electrónico |
| scopus_records | `titulo` | VARCHAR(500) | — | Sí | Título |
| scopus_records | `editorial` | VARCHAR(300) | — | Sí | Editorial |
| scopus_records | `cobertura_inicio` | INTEGER | — | Sí | Año de inicio de cobertura |
| scopus_records | `cobertura_fin` | INTEGER | — | Sí | Año fin |
| scopus_records | `open_access` | BOOLEAN | — | Sí | Open access |
| scopus_records | `sjr` | NUMERIC(10,3) | — | Sí | SJR |
| scopus_records | `sjr_anio` | INTEGER | — | Sí | Año del SJR |
| scopus_records | `snip` | NUMERIC(10,3) | — | Sí | SNIP |
| scopus_records | `snip_anio` | INTEGER | — | Sí | Año del SNIP |
| scopus_records | `cite_score` | NUMERIC(10,1) | — | Sí | CiteScore |
| scopus_records | `cite_score_anio` | INTEGER | — | Sí | Año del CiteScore |
| scopus_records | `areas_tematicas` | JSONB | — | Sí | Áreas |
| scopus_records | `datos_anuales` | JSONB | — | Sí | Serie anual |
| scopus_records | `raw_data` | JSONB | — | Sí | Respuesta cruda |
| scopus_records | `extraido_en` | TIMESTAMP | — | Sí | Fecha de extracción |

**`scopus_excelMar`** (17 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| scopus_excelMar | `id` | SERIAL | PK | No | Identificador |
| scopus_excelMar | `source_id` | VARCHAR(50) | UQ | No | ID Scopus (clave de scopus_coverage y revista_asjc) |
| scopus_excelMar | `titulo` | VARCHAR(500) | — | Sí | Título |
| scopus_excelMar | `issn` | VARCHAR(20) | — | Sí | ISSN |
| scopus_excelMar | `eissn` | VARCHAR(20) | — | Sí | e-ISSN |
| scopus_excelMar | `activa` | BOOLEAN | — | Sí | Vigente en Scopus |
| scopus_excelMar | `coverage` | TEXT | — | Sí | Tramos de cobertura (texto) |
| scopus_excelMar | `descontinuada_scopus` | BOOLEAN | — | Sí | Descontinuada |
| scopus_excelMar | `idiomas` | VARCHAR(200) | — | Sí | Idiomas |
| scopus_excelMar | `medline` | BOOLEAN | — | Sí | MEDLINE |
| scopus_excelMar | `open_access` | VARCHAR(50) | — | Sí | Open access (texto) |
| scopus_excelMar | `articles_in_press` | BOOLEAN | — | Sí | Articles in press |
| scopus_excelMar | `source_type` | VARCHAR(50) | — | Sí | Tipo de fuente |
| scopus_excelMar | `editorial` | VARCHAR(300) | — | Sí | Editorial |
| scopus_excelMar | `asjc_codes` | VARCHAR(500) | — | Sí | Códigos ASJC (texto) |
| scopus_excelMar | `areas_tematicas` | JSONB | — | Sí | Áreas |
| scopus_excelMar | `extraido_en` | TIMESTAMP | — | Sí | Fecha de carga |

**`scopus_coverage`** (4 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| scopus_coverage | `id` | SERIAL | PK | No | Identificador |
| scopus_coverage | `source_id` | VARCHAR(50) | FK→scopus_excelMar.source_id | No | Revista |
| scopus_coverage | `anio_inicio` | INTEGER | UQ | Sí | Inicio de tramo |
| scopus_coverage | `anio_fin` | INTEGER | UQ | Sí | Fin de tramo |

**`doaj_records`** (19 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| doaj_records | `id` | SERIAL | PK | No | Identificador |
| doaj_records | `doaj_id` | VARCHAR(100) | UQ | Sí | ID DOAJ |
| doaj_records | `eissn` | VARCHAR(20) | — | Sí | e-ISSN |
| doaj_records | `pissn` | VARCHAR(20) | — | Sí | ISSN impreso |
| doaj_records | `titulo` | VARCHAR(500) | — | Sí | Título |
| doaj_records | `editorial` | VARCHAR(300) | — | Sí | Editorial |
| doaj_records | `pais` | VARCHAR(100) | — | Sí | País |
| doaj_records | `idiomas` | TEXT | — | Sí | Idiomas |
| doaj_records | `subjects` | TEXT | — | Sí | Materias |
| doaj_records | `licencia` | VARCHAR(100) | — | Sí | Licencia |
| doaj_records | `tiene_apc` | BOOLEAN | — | Sí | Cobra APC |
| doaj_records | `apc_max` | JSONB | — | Sí | APC máximo (moneda y valor) |
| doaj_records | `apc_url` | VARCHAR(500) | — | Sí | URL de tarifas |
| doaj_records | `anio_inicio_oa` | INTEGER | — | Sí | Año de inicio OA |
| doaj_records | `tipo_revision` | VARCHAR(200) | — | Sí | Revisión por pares |
| doaj_records | `keywords` | TEXT | — | Sí | Palabras clave |
| doaj_records | `created_date` | VARCHAR(30) | — | Sí | Fecha de creación (texto) |
| doaj_records | `last_updated` | VARCHAR(30) | — | Sí | Última actualización (texto) |
| doaj_records | `extraido_en` | TIMESTAMP | — | Sí | Fecha de carga |

**`issn_portal_records`** (17 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| issn_portal_records | `id` | SERIAL | PK | No | Identificador |
| issn_portal_records | `issn_busqueda` | VARCHAR(20) | UQ | Sí | ISSN buscado |
| issn_portal_records | `issn` | VARCHAR(20) | — | Sí | ISSN |
| issn_portal_records | `issn_l` | VARCHAR(20) | — | Sí | ISSN-L |
| issn_portal_records | `titulo` | VARCHAR(500) | — | Sí | Título |
| issn_portal_records | `tipo` | VARCHAR(100) | — | Sí | Tipo |
| issn_portal_records | `frecuencia` | VARCHAR(100) | — | Sí | Frecuencia |
| issn_portal_records | `fechas_publicacion` | VARCHAR(100) | — | Sí | Fechas de publicación |
| issn_portal_records | `estado` | VARCHAR(50) | — | Sí | Estado |
| issn_portal_records | `pais` | VARCHAR(100) | — | Sí | País |
| issn_portal_records | `idioma` | VARCHAR(200) | — | Sí | Idioma |
| issn_portal_records | `subjects` | TEXT | — | Sí | Materias |
| issn_portal_records | `archival_status` | TEXT | — | Sí | Estado de archivo |
| issn_portal_records | `fecha_creacion` | VARCHAR(20) | — | Sí | Fecha de creación |
| issn_portal_records | `fecha_modificacion` | VARCHAR(20) | — | Sí | Fecha de modificación |
| issn_portal_records | `centro_responsable` | VARCHAR(100) | — | Sí | Centro responsable |
| issn_portal_records | `extraido_en` | TIMESTAMP | — | Sí | Fecha de extracción |

**`fuente_cobertura`** (4 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| fuente_cobertura | `id` | SERIAL | PK | No | Identificador |
| fuente_cobertura | `issn_busqueda` | VARCHAR(20) | FK→issn_portal_records.issn_busqueda, UQ(issn_busqueda,nombre) | No | Revista |
| fuente_cobertura | `nombre` | VARCHAR(100) | UQ | Sí | Nombre de la base de cobertura |
| fuente_cobertura | `url` | VARCHAR(500) | — | Sí | URL |

#### Dominio Latindex (4 tablas)

**`latindex_records`** (31 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| latindex_records | `id` | SERIAL | PK | No | Identificador |
| latindex_records | `issn_busqueda` | VARCHAR(20) | UQ | Sí | ISSN usado para buscar |
| latindex_records | `folio` | VARCHAR(20) | — | Sí | Folio Latindex |
| latindex_records | `titulo` | VARCHAR(500) | — | Sí | Título |
| latindex_records | `pais` | VARCHAR(100) | — | Sí | País |
| latindex_records | `situacion` | VARCHAR(50) | — | Sí | Situación |
| latindex_records | `anio_inicio` | INTEGER | — | Sí | Año de inicio |
| latindex_records | `anio_termino` | INTEGER | — | Sí | Año de término |
| latindex_records | `frecuencia` | VARCHAR(100) | — | Sí | Frecuencia |
| latindex_records | `otros_titulos` | VARCHAR(500) | — | Sí | Títulos alternos |
| latindex_records | `issn` | VARCHAR(20) | — | Sí | ISSN |
| latindex_records | `idioma` | VARCHAR(200) | — | Sí | Idioma |
| latindex_records | `tema` | VARCHAR(200) | — | Sí | Tema |
| latindex_records | `subtema` | VARCHAR(200) | — | Sí | Subtema |
| latindex_records | `organismo_responsable` | VARCHAR(500) | — | Sí | Organismo |
| latindex_records | `editorial` | VARCHAR(300) | — | Sí | Editorial |
| latindex_records | `ciudad` | VARCHAR(100) | — | Sí | Ciudad |
| latindex_records | `estado_provincia` | VARCHAR(100) | — | Sí | Estado o provincia |
| latindex_records | `correo` | VARCHAR(200) | — | Sí | Correo de contacto (dato personal potencial) |
| latindex_records | `datos_contacto` | VARCHAR(300) | — | Sí | Contacto |
| latindex_records | `naturaleza_publicacion` | VARCHAR(200) | — | Sí | Naturaleza |
| latindex_records | `naturaleza_organismo` | VARCHAR(200) | — | Sí | Naturaleza del organismo |
| latindex_records | `indizaciones` | TEXT | — | Sí | JSON o texto con saltos de línea (parseo: postgresql_adapter.py:952-959) |
| latindex_records | `derechos_uso` | VARCHAR(300) | — | Sí | Derechos de uso |
| latindex_records | `cargos` | VARCHAR(300) | — | Sí | Cargos |
| latindex_records | `arbitrada` | BOOLEAN | — | Sí | Arbitrada |
| latindex_records | `acceso_abierto` | BOOLEAN | — | Sí | Acceso abierto |
| latindex_records | `centro_acopio` | VARCHAR(100) | — | Sí | Centro de acopio |
| latindex_records | `fecha_ingreso` | VARCHAR(20) | — | Sí | Fecha de ingreso (texto) |
| latindex_records | `fecha_modificacion` | VARCHAR(20) | — | Sí | Fecha de modificación (texto) |
| latindex_records | `extraido_en` | TIMESTAMP | — | Sí | Fecha de extracción |

**`latindex_catalogo`** (37 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| latindex_catalogo | `id` | SERIAL | PK | No | Identificador |
| latindex_catalogo | `folio` | VARCHAR(20) | UQ | No | Folio Latindex |
| latindex_catalogo | `titulo` | VARCHAR(500) | — | Sí | Título |
| latindex_catalogo | `titulo_abreviado` | TEXT | — | Sí | Título abreviado |
| latindex_catalogo | `pais` | VARCHAR(100) | — | Sí | País |
| latindex_catalogo | `pais_revista` | VARCHAR(100) | — | Sí | País de la revista |
| latindex_catalogo | `situacion` | VARCHAR(50) | — | Sí | Situación |
| latindex_catalogo | `anio_inicio` | INTEGER | — | Sí | Inicio |
| latindex_catalogo | `anio_termino` | INTEGER | — | Sí | Término |
| latindex_catalogo | `frecuencia` | VARCHAR(100) | — | Sí | Frecuencia |
| latindex_catalogo | `otros_titulos` | TEXT | — | Sí | Otros títulos |
| latindex_catalogo | `issn` | VARCHAR(20) | — | Sí | ISSN |
| latindex_catalogo | `eissn` | VARCHAR(20) | — | Sí | e-ISSN |
| latindex_catalogo | `idioma` | TEXT | — | Sí | Idioma |
| latindex_catalogo | `tema` | TEXT | — | Sí | Tema |
| latindex_catalogo | `subtema` | TEXT | — | Sí | Subtema |
| latindex_catalogo | `organismo_responsable` | TEXT | — | Sí | Organismo |
| latindex_catalogo | `editorial` | TEXT | — | Sí | Editorial |
| latindex_catalogo | `ciudad` | VARCHAR(100) | — | Sí | Ciudad |
| latindex_catalogo | `estado_provincia` | VARCHAR(100) | — | Sí | Estado o provincia |
| latindex_catalogo | `correo` | TEXT | — | Sí | Correo (dato personal potencial) |
| latindex_catalogo | `datos_contacto` | TEXT | — | Sí | Contacto |
| latindex_catalogo | `naturaleza_publicacion` | TEXT | — | Sí | Naturaleza |
| latindex_catalogo | `naturaleza_organismo` | TEXT | — | Sí | Naturaleza del organismo |
| latindex_catalogo | `derechos_uso` | TEXT | — | Sí | Derechos de uso |
| latindex_catalogo | `cargos` | TEXT | — | Sí | Cargos |
| latindex_catalogo | `arbitrada` | BOOLEAN | — | Sí | Arbitrada |
| latindex_catalogo | `acceso_abierto` | BOOLEAN | — | Sí | Acceso abierto |
| latindex_catalogo | `centro_acopio` | VARCHAR(100) | — | Sí | Centro de acopio |
| latindex_catalogo | `fecha_ingreso` | VARCHAR(20) | — | Sí | Fecha de ingreso (texto) |
| latindex_catalogo | `fecha_modificacion` | VARCHAR(20) | — | Sí | Fecha de modificación (texto) |
| latindex_catalogo | `notas` | TEXT | — | Sí | Notas |
| latindex_catalogo | `titulo_anterior` | TEXT | — | Sí | Título anterior |
| latindex_catalogo | `titulo_posterior` | TEXT | — | Sí | Título posterior |
| latindex_catalogo | `url_revista` | TEXT | — | Sí | URL |
| latindex_catalogo | `en_catalogo` | BOOLEAN | — | Sí | Vigente en el catálogo (default TRUE) |
| latindex_catalogo | `extraido_en` | TIMESTAMP | — | Sí | Fecha de extracción |

**`latindex_indices`** (2 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| latindex_indices | `id` | SERIAL | PK | No | Identificador |
| latindex_indices | `nombre` | TEXT | UQ | No | Nombre del índice bibliográfico |

**`latindex_catalogo_indizaciones`** (2 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| latindex_catalogo_indizaciones | `catalogo_id` | INTEGER | PK, FK→latindex_catalogo.id CASCADE | No | Revista |
| latindex_catalogo_indizaciones | `indice_id` | INTEGER | PK, FK→latindex_indices.id CASCADE | No | Índice |

#### Dominio Publindex (6 tablas)

**`publindex_revistas`** (6 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| publindex_revistas | `id` | SERIAL | PK | No | Identificador |
| publindex_revistas | `nombre` | TEXT | UQ | No | Nombre de la revista |
| publindex_revistas | `email` | TEXT | — | Sí | Correo (dato personal potencial) |
| publindex_revistas | `url_web` | TEXT | — | Sí | Sitio web |
| publindex_revistas | `clasificacion_actual` | VARCHAR(5) | — | Sí | A1, A2, B, C |
| publindex_revistas | `fecha_extraccion` | TIMESTAMPTZ | — | Sí | Fecha (default NOW) |

**`publindex_issns`** (3 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| publindex_issns | `id` | SERIAL | PK | No | Identificador |
| publindex_issns | `revista_id` | INT | FK→publindex_revistas.id CASCADE, UQ(revista_id,issn) | No | Revista |
| publindex_issns | `issn` | TEXT | UQ | No | ISSN |

**`publindex_instituciones`** (3 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| publindex_instituciones | `id` | SERIAL | PK | No | Identificador |
| publindex_instituciones | `revista_id` | INT | FK→publindex_revistas.id CASCADE, UQ(revista_id,nombre) | No | Revista |
| publindex_instituciones | `nombre` | TEXT | UQ | No | Institución |

**`publindex_historial`** (6 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| publindex_historial | `id` | SERIAL | PK | No | Identificador |
| publindex_historial | `revista_id` | INT | FK→publindex_revistas.id CASCADE | No | Revista |
| publindex_historial | `ibn` | TEXT | — | Sí | Identificador IBN (no verificado el significado) |
| publindex_historial | `clasificacion` | VARCHAR(10) | — | Sí | Clasificación en la convocatoria |
| publindex_historial | `issn` | TEXT | — | Sí | ISSN |
| publindex_historial | `vigencia` | TEXT | — | Sí | Vigencia (texto) |

**`publindex_homologadas`** (6 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| publindex_homologadas | `id` | SERIAL | PK | No | Identificador |
| publindex_homologadas | `homologada_id` | INTEGER | UQ | No | ID en Minciencias |
| publindex_homologadas | `titulo` | TEXT | — | Sí | Título |
| publindex_homologadas | `issn_print` | VARCHAR(20) | — | Sí | ISSN impreso |
| publindex_homologadas | `issn_e` | VARCHAR(20) | — | Sí | e-ISSN |
| publindex_homologadas | `extraido_en` | TIMESTAMP | — | Sí | Fecha de extracción |

**`publindex_homologadas_historial`** (5 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| publindex_homologadas_historial | `id` | SERIAL | PK | No | Identificador |
| publindex_homologadas_historial | `homologada_id` | INTEGER | FK→publindex_homologadas.homologada_id CASCADE | No | Revista homologada |
| publindex_homologadas_historial | `calificacion` | VARCHAR(10) | — | Sí | Calificación |
| publindex_homologadas_historial | `vigencia` | TEXT | — | Sí | Vigencia |
| publindex_homologadas_historial | `sires` | TEXT | — | Sí | Código SIRES |

#### Dominio QS y ASJC (6 tablas)

**`qs_broad_faculty_area`** (2 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| qs_broad_faculty_area | `id` | SERIAL | PK | No | Identificador (5 filas) |
| qs_broad_faculty_area | `nombre` | VARCHAR(100) | UQ | No | Nombre del área amplia |

**`qs_subject_area`** (2 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| qs_subject_area | `id` | SERIAL | PK | No | Identificador (56 filas) |
| qs_subject_area | `nombre` | VARCHAR(200) | UQ | No | Nombre del área temática |

**`asjc_classification`** (2 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| asjc_classification | `asjc_code` | CHAR(4) | PK | No | Código ASJC de 4 dígitos (333 filas) |
| asjc_classification | `asjc_subject_name` | VARCHAR(200) | — | No | Nombre |

**`qs_subject_broad`** (2 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| qs_subject_broad | `qs_subject_id` | INTEGER | PK, FK→qs_subject_area.id CASCADE | No | Subárea |
| qs_subject_broad | `broad_id` | INTEGER | PK, FK→qs_broad_faculty_area.id CASCADE | No | Área amplia |

**`asjc_qs_subject`** (2 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| asjc_qs_subject | `asjc_code` | CHAR(4) | PK, FK→asjc_classification CASCADE | No | Código ASJC |
| asjc_qs_subject | `qs_subject_id` | INTEGER | PK, FK→qs_subject_area.id CASCADE | No | Subárea |

**`revista_asjc`** (2 campos)

| Tabla | Campo | Tipo | PK/FK | Nulable | Descripción |
|---|---|---|---|---|---|
| revista_asjc | `source_id` | VARCHAR(50) | PK, FK→scopus_excelmar.source_id CASCADE | No | Revista |
| revista_asjc | `asjc_code` | CHAR(4) | PK, FK→asjc_classification CASCADE | No | Código ASJC |


#### Archivos de datos asociados

| Archivo | Tipo | Descripción |
|---|---|---|
| `scripts/data/asjc_qs_classifications.json` | JSON | Fuente de `cargar_qs_asjc.py`; sin versionar (estructura no verificada) |
| `test_articulos.csv` | CSV | Muestra de datos en la raíz; sin versionar; contenido no leído |
| `tests/carga/issns.json` y `res_*.json` | JSON | Muestra y resultados de las pruebas de carga; sin versionar |
| `logs/issn_no_encontrados.log` | Texto | 474 líneas, 41 KB (mayo de 2026), formato `ISSN no encontrado: ... \| anio= \| fuente=`; ningún código actual lo escribe |

### V.4 Relaciones, índices y restricciones

Relaciones referenciales (FK):

- `openalex_records` 1:N `revista_issn_index` (`openalex_record_id`).
- `scimago_records` 1:N `scimago_anual` (`source_id`), único `(source_id, anio)`.
- `scopus_excelMar` 1:N `scopus_coverage` (`source_id`), único `(source_id, anio_inicio, anio_fin)`.
- `issn_portal_records` 1:N `fuente_cobertura` (`issn_busqueda`), único `(issn_busqueda, nombre)`.
- `publindex_revistas` 1:N `publindex_issns`, `publindex_instituciones` y `publindex_historial` (`revista_id`, `ON DELETE CASCADE`).
- `publindex_homologadas` 1:N `publindex_homologadas_historial` (`homologada_id`, `ON DELETE CASCADE`).
- `latindex_catalogo` N:M `latindex_indices` mediante `latindex_catalogo_indizaciones` (cascada).
- `qs_broad_faculty_area` N:M `qs_subject_area` mediante `qs_subject_broad`; `qs_subject_area` N:M `asjc_classification` mediante `asjc_qs_subject`; `scopus_excelMar` N:M `asjc_classification` mediante `revista_asjc` (todas con cascada).

**Relaciones lógicas (sin FK).** `scimago_records`, `scopus_excelMar`, `scopus_records`, `latindex_records`, `latindex_catalogo`, `doaj_records`, `openalex_records`, `issn_portal_records` y `publindex_*` se unen **por ISSN normalizado** (`REPLACE(issn,'-','')`, `postgresql_adapter.py`). La integridad entre fuentes no la garantiza la base de datos.

**Índices.** Cinco de los siete archivos SQL versionados contienen 72 líneas con `CREATE ... INDEX` (34 en `crear_tablas.sql`, 17 en `indexes_filtrar.sql`, 9 y 5 en las migraciones de Latindex y Publindex, 7 en `indexes_issn_normalizado.sql`). Hay índices duplicados señalados en `docs/optimizacion-servicio-revistas.md`. **Hallazgo:** `indexes_filtrar.sql:17-22` y `aplicar_indexes.py:24` crean índices y ejecutan `ANALYZE` sobre `scimago_revista_area`, tabla que **ningún script del repositorio crea**; `ARQUITECTURA.md:127` también menciona `scimago_areas` y `scimago_revista_area`. Si la tabla no existe, esos pasos fallarían (inf).

### V.5 Modelo entidad-relación por dominio

Los archivos están en `docs/inventario-tecnico/diagrams/`.

#### Base y trazabilidad

```mermaid
erDiagram
    openalex_records ||--o{ revista_issn_index : "openalex_record_id"
    openalex_records {
        SERIAL id PK
        VARCHAR openalex_id UK
        VARCHAR issn_l
        JSONB issn
        VARCHAR display_name
        JSONB alternate_titles
        CHAR country_code
        VARCHAR country_name
        VARCHAR homepage_url
        BOOLEAN is_oa
        BOOLEAN is_in_doaj
        VARCHAR type
        VARCHAR host_organization
        VARCHAR host_organization_name
        INTEGER first_publication_year
        INTEGER last_publication_year
        INTEGER works_count
        INTEGER cited_by_count
        INTEGER h_index
        INTEGER i10_index
        NUMERIC mean_citedness_2yr
        JSONB topics
        JSONB counts_by_year
        JSONB ods
        INTEGER apc_usd
        VARCHAR apc_moneda
        NUMERIC apc_precio
        JSONB raw_data
        TIMESTAMP extraido_en
    }
    revista_issn_index {
        VARCHAR issn PK
        INTEGER openalex_record_id FK
        VARCHAR issn_l
        VARCHAR display_name
    }
    log_extraccion {
        SERIAL id PK
        VARCHAR fuente
        VARCHAR query
        VARCHAR estado
        INTEGER registros
        TEXT mensaje
        TIMESTAMP ejecutado_en
    }
    revistas_logs {
        SERIAL id PK
        VARCHAR issn
        VARCHAR eissn
        VARCHAR fuente
        VARCHAR campo
        TEXT valor_anterior
        TEXT valor_nuevo
        TIMESTAMP fecha_cambio
    }
    pais {
        CHAR codigo PK
        VARCHAR nombre_es
        VARCHAR nombre_en
    }
```

#### SCImago, Scopus, DOAJ y Portal ISSN

```mermaid
erDiagram
    scimago_records ||--o{ scimago_anual : "source_id"
    scopus_excelMar ||--o{ scopus_coverage : "source_id"
    issn_portal_records ||--o{ fuente_cobertura : "issn_busqueda"
    scimago_records {
        SERIAL id PK
        VARCHAR source_id UK
        VARCHAR titulo
        VARCHAR tipo
        VARCHAR issn_print
        VARCHAR eissn
        VARCHAR editorial
        VARCHAR pais
        VARCHAR region
        BOOLEAN open_access
        VARCHAR coverage
        JSONB areas_tematicas
        TIMESTAMP extraido_en
    }
    scimago_anual {
        SERIAL id PK
        VARCHAR source_id FK
        INTEGER anio UK
        VARCHAR cuartil
        NUMERIC sjr
        INTEGER h_index
        INTEGER total_docs
        INTEGER total_docs_3years
        INTEGER total_citas_3years
        NUMERIC citas_por_doc
        JSONB categorias
    }
    scopus_records {
        SERIAL id PK
        VARCHAR source_id UK
        VARCHAR issn
        VARCHAR eissn
        VARCHAR titulo
        VARCHAR editorial
        INTEGER cobertura_inicio
        INTEGER cobertura_fin
        BOOLEAN open_access
        NUMERIC sjr
        INTEGER sjr_anio
        NUMERIC snip
        INTEGER snip_anio
        NUMERIC cite_score
        INTEGER cite_score_anio
        JSONB areas_tematicas
        JSONB datos_anuales
        JSONB raw_data
        TIMESTAMP extraido_en
    }
    scopus_excelMar {
        SERIAL id PK
        VARCHAR source_id UK
        VARCHAR titulo
        VARCHAR issn
        VARCHAR eissn
        BOOLEAN activa
        TEXT coverage
        BOOLEAN descontinuada_scopus
        VARCHAR idiomas
        BOOLEAN medline
        VARCHAR open_access
        BOOLEAN articles_in_press
        VARCHAR source_type
        VARCHAR editorial
        VARCHAR asjc_codes
        JSONB areas_tematicas
        TIMESTAMP extraido_en
    }
    scopus_coverage {
        SERIAL id PK
        VARCHAR source_id FK
        INTEGER anio_inicio UK
        INTEGER anio_fin UK
    }
    doaj_records {
        SERIAL id PK
        VARCHAR doaj_id UK
        VARCHAR eissn
        VARCHAR pissn
        VARCHAR titulo
        VARCHAR editorial
        VARCHAR pais
        TEXT idiomas
        TEXT subjects
        VARCHAR licencia
        BOOLEAN tiene_apc
        JSONB apc_max
        VARCHAR apc_url
        INTEGER anio_inicio_oa
        VARCHAR tipo_revision
        TEXT keywords
        VARCHAR created_date
        VARCHAR last_updated
        TIMESTAMP extraido_en
    }
    issn_portal_records {
        SERIAL id PK
        VARCHAR issn_busqueda UK
        VARCHAR issn
        VARCHAR issn_l
        VARCHAR titulo
        VARCHAR tipo
        VARCHAR frecuencia
        VARCHAR fechas_publicacion
        VARCHAR estado
        VARCHAR pais
        VARCHAR idioma
        TEXT subjects
        TEXT archival_status
        VARCHAR fecha_creacion
        VARCHAR fecha_modificacion
        VARCHAR centro_responsable
        TIMESTAMP extraido_en
    }
    fuente_cobertura {
        SERIAL id PK
        VARCHAR issn_busqueda FK, UK
        VARCHAR nombre UK
        VARCHAR url
    }
```

#### Latindex y Publindex

```mermaid
erDiagram
    latindex_catalogo ||--o{ latindex_catalogo_indizaciones : "catalogo_id"
    latindex_indices ||--o{ latindex_catalogo_indizaciones : "indice_id"
    publindex_revistas ||--o{ publindex_issns : "revista_id"
    publindex_revistas ||--o{ publindex_instituciones : "revista_id"
    publindex_revistas ||--o{ publindex_historial : "revista_id"
    publindex_homologadas ||--o{ publindex_homologadas_historial : "homologada_id"
    latindex_records {
        SERIAL id PK
        VARCHAR issn_busqueda UK
        VARCHAR folio
        VARCHAR titulo
        VARCHAR pais
        VARCHAR situacion
        INTEGER anio_inicio
        INTEGER anio_termino
        VARCHAR frecuencia
        VARCHAR otros_titulos
        VARCHAR issn
        VARCHAR idioma
        VARCHAR tema
        VARCHAR subtema
        VARCHAR organismo_responsable
        VARCHAR editorial
        VARCHAR ciudad
        VARCHAR estado_provincia
        VARCHAR correo
        VARCHAR datos_contacto
        VARCHAR naturaleza_publicacion
        VARCHAR naturaleza_organismo
        TEXT indizaciones
        VARCHAR derechos_uso
        VARCHAR cargos
        BOOLEAN arbitrada
        BOOLEAN acceso_abierto
        VARCHAR centro_acopio
        VARCHAR fecha_ingreso
        VARCHAR fecha_modificacion
        TIMESTAMP extraido_en
    }
    latindex_catalogo {
        SERIAL id PK
        VARCHAR folio UK
        VARCHAR titulo
        TEXT titulo_abreviado
        VARCHAR pais
        VARCHAR pais_revista
        VARCHAR situacion
        INTEGER anio_inicio
        INTEGER anio_termino
        VARCHAR frecuencia
        TEXT otros_titulos
        VARCHAR issn
        VARCHAR eissn
        TEXT idioma
        TEXT tema
        TEXT subtema
        TEXT organismo_responsable
        TEXT editorial
        VARCHAR ciudad
        VARCHAR estado_provincia
        TEXT correo
        TEXT datos_contacto
        TEXT naturaleza_publicacion
        TEXT naturaleza_organismo
        TEXT derechos_uso
        TEXT cargos
        BOOLEAN arbitrada
        BOOLEAN acceso_abierto
        VARCHAR centro_acopio
        VARCHAR fecha_ingreso
        VARCHAR fecha_modificacion
        TEXT notas
        TEXT titulo_anterior
        TEXT titulo_posterior
        TEXT url_revista
        BOOLEAN en_catalogo
        TIMESTAMP extraido_en
    }
    latindex_indices {
        SERIAL id PK
        TEXT nombre UK
    }
    latindex_catalogo_indizaciones {
        INTEGER catalogo_id PK, FK
        INTEGER indice_id PK, FK
    }
    publindex_revistas {
        SERIAL id PK
        TEXT nombre UK
        TEXT email
        TEXT url_web
        VARCHAR clasificacion_actual
        TIMESTAMPTZ fecha_extraccion
    }
    publindex_issns {
        SERIAL id PK
        INT revista_id FK, UK
        TEXT issn UK
    }
    publindex_instituciones {
        SERIAL id PK
        INT revista_id FK, UK
        TEXT nombre UK
    }
    publindex_historial {
        SERIAL id PK
        INT revista_id FK
        TEXT ibn
        VARCHAR clasificacion
        TEXT issn
        TEXT vigencia
    }
    publindex_homologadas {
        SERIAL id PK
        INTEGER homologada_id UK
        TEXT titulo
        VARCHAR issn_print
        VARCHAR issn_e
        TIMESTAMP extraido_en
    }
    publindex_homologadas_historial {
        SERIAL id PK
        INTEGER homologada_id FK
        VARCHAR calificacion
        TEXT vigencia
        TEXT sires
    }
```

#### QS y ASJC

```mermaid
erDiagram
    qs_broad_faculty_area ||--o{ qs_subject_broad : "broad_id"
    qs_subject_area ||--o{ qs_subject_broad : "qs_subject_id"
    qs_subject_area ||--o{ asjc_qs_subject : "qs_subject_id"
    asjc_classification ||--o{ asjc_qs_subject : "asjc_code"
    asjc_classification ||--o{ revista_asjc : "asjc_code"
    scopus_excelMar ||--o{ revista_asjc : "source_id"
    qs_broad_faculty_area {
        SERIAL id PK
        VARCHAR nombre UK
    }
    qs_subject_area {
        SERIAL id PK
        VARCHAR nombre UK
    }
    asjc_classification {
        CHAR asjc_code PK
        VARCHAR asjc_subject_name
    }
    qs_subject_broad {
        INTEGER qs_subject_id PK, FK
        INTEGER broad_id PK, FK
    }
    asjc_qs_subject {
        CHAR asjc_code PK, FK
        INTEGER qs_subject_id PK, FK
    }
    revista_asjc {
        VARCHAR source_id PK, FK
        CHAR asjc_code PK, FK
    }
    scopus_excelMar {
        SERIAL id PK
        VARCHAR source_id UK
        VARCHAR titulo
        VARCHAR issn
        VARCHAR eissn
        BOOLEAN activa
        TEXT coverage
        BOOLEAN descontinuada_scopus
        VARCHAR idiomas
        BOOLEAN medline
        VARCHAR open_access
        BOOLEAN articles_in_press
        VARCHAR source_type
        VARCHAR editorial
        VARCHAR asjc_codes
        JSONB areas_tematicas
        TIMESTAMP extraido_en
    }
```

#### Relaciones lógicas por ISSN

```mermaid
erDiagram
    scimago_records }o..o{ scopus_excelMar : "ISSN normalizado"
    scimago_records }o..o{ latindex_records : "ISSN normalizado"
    scimago_records }o..o{ doaj_records : "ISSN normalizado"
    scimago_records }o..o{ openalex_records : "ISSN normalizado"
    scimago_records }o..o{ publindex_revistas : "ISSN normalizado"
    scimago_records }o..o{ publindex_homologadas : "ISSN normalizado"
    scopus_excelMar }o..o{ latindex_catalogo : "ISSN normalizado"
    scopus_excelMar }o..o{ issn_portal_records : "ISSN normalizado"
    scopus_excelMar }o..o{ scopus_records : "ISSN normalizado"
    scimago_records {
        varchar issn_print
        varchar eissn
    }
    scopus_excelMar {
        varchar issn
        varchar eissn
    }
    latindex_records {
        varchar issn
    }
    latindex_catalogo {
        varchar issn
        varchar eissn
    }
    doaj_records {
        varchar pissn
        varchar eissn
    }
    openalex_records {
        varchar issn_l
        jsonb issn
    }
    publindex_revistas {
        int id
    }
    publindex_homologadas {
        varchar issn_print
        varchar issn_e
    }
    issn_portal_records {
        varchar issn
    }
    scopus_records {
        varchar issn
        varchar eissn
    }
```

### V.6 Mecanismo de DDL y migraciones

Sin ORM ni herramienta de migraciones (sin Alembic, sin versión de esquema). El esquema se aplica **a mano** con `psql` o equivalente:

1. `scripts/crear_tablas.sql`: 18 tablas base y 40 filas de `pais`.
2. `scripts/migration_latindex_catalogo.sql`, `migration_latindex_catalogo_fix_lengths.sql` y `migration_latindex_catalogo_fix_lengths2.sql` (las dos últimas solo cambian columnas a `TEXT`) y `migration_publindex_homologadas.sql`.
3. `scripts/cargar_qs_asjc.py`: DDL embebido de las 6 tablas QS/ASJC y carga de datos.
4. `scripts/aplicar_indexes.py` con `indexes_filtrar.sql` e `indexes_issn_normalizado.sql`.

Todo usa `IF NOT EXISTS`, por lo que es reejecutable. Qué migraciones están aplicadas en cada ambiente: **PENDIENTE DE VALIDACIÓN**.

### V.7 Respaldos

El repositorio no contiene procedimientos de respaldo ni de restauración. `.gitignore:3` excluye `revistas.dump` y `.gitignore` excluye `adapters/outbound/database/backup/`, lo que sugiere volcados locales ((inf)). Frecuencia, destino y pruebas de restauración: **PENDIENTE DE VALIDACIÓN**.

---

## VI. Estructura documental

### VI.1 Documentación existente

| Documento | Estado | Evidencia |
|---|---|---|
| `README.md` (458 líneas) | Vigente en lo general, con errores | Documenta `/areas` (no existe; las rutas son `/qs-broad`, `/qs-subject` y `/asjc`, `metadatos.py:52-78`) y el parámetro `areas` de `/revistas/filtrar` (hoy `qs_broad`, `qs_subject`, `asjc_code`, `revistas.py:117-119`); presenta `/etl/scimago-scraper` como segundo plano y es síncrono (`etl.py:176-193`); dice Python 3.11+ (`:27`); omite unos 30 endpoints (publindex, latindex, lote, caché, historial, logs); sus reglas «el dominio no importa librerías externas» y «cero SQL fuera del adaptador» no se cumplen (`apc_resolver.py:7`, `etl.py:76`, `latindex.py:65`) |
| `ARQUITECTURA.md` (383 líneas) | Mayormente vigente (fechado 25/05/2026) | Incluye `qs_broad` y la cascada QS/ASJC; no documenta Publindex ni Latindex; contraste completo no verificado |
| `GUIA_INTEGRACION.md` (644) | Desactualizada | Usa `/export/csv` (`:445`), `POST /etl/scimago` (`:442`; real `/etl/scimago-excel`), `POST /etl/doaj` (`:234`; real `/etl/doaj-excel`) y `POST /revistas/sincronizar`, que no existen; variables `PORT`, `SCIMAGO_API_KEY`, `OPENALEX_EMAIL` y `ROR_ID` que el código no lee; `docker-compose` sin `Dockerfile`; contiene un DSN con credencial (ver VII.5) |
| `GUIA_RAPIDA.md` (312) | Desactualizada | `/export/csv` (`:121`), `OPENALEX_EMAIL`, `ROR_ID` y puerto 8000 no fijado en el código |
| `EJEMPLOS_INTEGRACION.md` (656) | Desactualizada | `/revistas/sincronizar` (8 apariciones) y `/export/csv` (2) |
| `INDICE.md` (347) | Hereda los errores | Índice de los documentos anteriores; «probado en localhost:8000» es histórico |
| `INFORME_REFACTOR.md` (77) | Histórico | Describe el refactor hexagonal; sin verificar en detalle |
| `RESUMEN_DOCUMENTACION.md` (393) | Desactualizada | `/revistas/sincronizar` (`:65`, `:243`) y `/export/csv` (`:222`) |
| `docs/optimizacion-servicio-revistas.md` (sin versionar, fecha 10/12/2026) | Vigente para `GET /revistas/{issn}` | Describe caché, pool, lote, cifras medidas y riesgos; menciona a CONVOCATORIA |
| `docs/inventario-documental/` (19 archivos `.md` más README, PDF de 2,9 MB y 3 `.mmd`; versionado) | Inventario previo de la organización | Se verificó que no hay autenticación (`11_roles_permisos_accesos.md:9`), que el `.env` no se versiona (`05`) y que el scraper de SCImago es síncrono; el PDF no se revisó |

En resumen, 6 de los 8 documentos de la raíz presentan desfases (el README con errores puntuales; la guía de integración, la guía rápida, los ejemplos, el índice y el resumen, desactualizados); `ARQUITECTURA.md` es vigente en lo general e `INFORME_REFACTOR.md` es histórico. **Nota sobre el token.** Ningún documento del repositorio habla de un token Bearer validado por la API (0 coincidencias en los 8 documentos de la raíz); el desajuste de seguridad está en el código cliente de CONVOCATORIA, que envía un token que el servicio ignora (VII.2).

### VI.2 Diagramas existentes

`docs/inventario-documental/diagramas/` contiene `arquitectura.mmd`, `flujos_operativos.mmd` y `modelo_entidad_relacion.mmd` (no verificados contra el código). Los diagramas de este inventario están en `docs/inventario-tecnico/diagrams/`.

### VI.3 Documentación faltante

Guía de operación con respaldos y restauración; guía de despliegue real (Dockerfile o servicio, puerto, número de procesos); `.env.example` versionado y completo; esquema versionado con migraciones; documentación de Publindex, Latindex y de los endpoints sin documentar; calendario de cargas por fuente; CHANGELOG; política de datos personales de contacto; guía de integración vigente para CONVOCATORIA.

---

## VII. Accesos, roles y contactos

### VII.1 Plataformas y accesos

La contraseña o el token nunca se registran aquí: solo la variable y su ubicación.

| Plataforma / sistema / API | Enlace de acceso | Usuario / perfil / rol | Contraseña / token | Custodio o método de gestión |
|---|---|---|---|---|
| API Metrik-Revistas (local) | Puerto no fijado en el código (documentación: 8000; CONVOCATORIA: 8002); documentación en `/docs` | Sin perfiles (API abierta) | No aplica (sin autenticación) | Responsable local; custodio institucional **PENDIENTE DE VALIDACIÓN** |
| Base de datos PostgreSQL | Host definido en `DATABASE_URL` (valor no publicado) | Usuario definido en la cadena de conexión | No se registra en este documento; ubicación: `DATABASE_URL` en `.env` local no versionado | **PENDIENTE DE VALIDACIÓN** |
| API de Scopus (Elsevier) | api.elsevier.com | Clave de aplicación | No se registra en este documento; ubicación: `SCOPUS_API_KEY` en `.env` local no versionado | **PENDIENTE DE VALIDACIÓN** (titular de la clave) |
| API de OpenAlex | api.openalex.org | Clave opcional | No se registra en este documento; ubicación: `OPENALEX_API_KEY` en `.env` local no versionado | **PENDIENTE DE VALIDACIÓN** |
| SCImago, Latindex, Portal ISSN, Minciencias (Publindex) y frankfurter.app | Sitios públicos | Acceso sin cuenta | No aplica | No aplica |
| CONVOCATORIA (cliente) | `REVISTAS_API_URL` (por defecto `http://localhost:8002`) | Envía `Authorization: Bearer` que el servicio no valida | No se registra en este documento; ubicación: `REVISTAS_API_TOKEN` (y `REVISTAS_TOKEN` en un script) en el entorno del cliente | Equipo de CONVOCATORIA, **PENDIENTE DE VALIDACIÓN** |
| GitHub: Metrik-Revistas | Repositorio `JuanArenas2002/Metrik-Revistas` | Propietario único según `.github/CODEOWNERS` | No aplica en el repositorio; credencial de Git del equipo no documentada | Responsable local |

### VII.2 Autenticación y autorización

- **Servicio: ninguna.** El commit `c3a5573` (14/08/2026, «API abierta, se elimina la autenticación») retiró JWT y los permisos de escritura. Evidencia: `fastapi_app.py:36-37`; `tests/unit/test_routes.py:58-70` (ninguna ruta conserva dependencias y el módulo `auth_guard` no existe); `docs/inventario-documental/11_roles_permisos_accesos.md:9`. Por ello **todos los endpoints**, incluidos `POST` y `PATCH /etl/*`, `GET /etl/logs` y `GET /etl/historial`, son públicos.
- **Residuo.** El `.env` local contiene los nombres `JWT_SECRET_KEY` y `JWT_ALGORITHM`; ningún código los lee.
- **Cliente CONVOCATORIA.** Envía `Authorization: Bearer` formado desde `REVISTAS_API_TOKEN` (`api/services/institutional_collaboration/journal_quartiles.py:60-67`; `project/application/use_cases/publications/auditoria.py:138-140`; `scripts/export_informe_institucional.py:330-334`) y `REVISTAS_TOKEN` en `scripts/top_pubs_correspondencia.py:322-324`. El servicio ignora la cabecera: el token no protege nada y da una falsa sensación de seguridad.
- **Protección de red.** El comentario `fastapi_app.py:36-37` delega el control de acceso a la capa de red; no hay evidencia en el repositorio de un gateway o proxy (**PENDIENTE DE VALIDACIÓN**).
- **CORS.** `allow_origins=["*"]`, métodos y cabeceras abiertos (`fastapi_app.py:38-43`).

### VII.3 Variables de entorno (solo nombres)

| Variable | Dónde se lee | Uso |
|---|---|---|
| `DATABASE_URL` | `config/db_pool.py:25`; `scripts/aplicar_indexes.py:48`, `backfill_apc_moneda.py:58`, `cargar_qs_asjc.py:215`, `diagnosticar_openalex_apc.py:28`, `reprocesar_apc_openalex.py:109`; `limpiar_homologadas.py` | Conexión a PostgreSQL (obligatoria) |
| `DB_POOL_MIN`, `DB_POOL_MAX`, `DB_POOL_TIMEOUT` | `config/db_pool.py:23, 17, 18` | Pool (1, 10 y 10 s por defecto) |
| `REVISTAS_CACHE_TTL`, `REVISTAS_CACHE_MAX` | `adapters/inbound/api/dependencies.py:54-55` | Caché de detalle (900 s y 5000; `0` la desactiva) |
| `OPENALEX_API_KEY` | `openalex_adapter.py:28` | Clave opcional |
| `SCOPUS_API_KEY`, `SCOPUS_AFFILIATION_IDS` | `scopus_adapter.py:20, 25` | API de Scopus y afiliaciones |

Variables presentes en `.env` o `.env.example` que el código no lee: `APP_ENV`, `LOG_LEVEL`, `JWT_SECRET_KEY`, `JWT_ALGORITHM`. Variables que citan documentos pero el código no lee: `PORT`, `SCIMAGO_API_KEY`, `OPENALEX_EMAIL`, `ROR_ID`. Lado consumidor (CONVOCATORIA): `REVISTAS_API_URL`, `REVISTAS_API_TOKEN`, `REVISTAS_TOKEN`, `REVISTAS_API_TIMEOUT_S` (3 s por defecto) y `PRECALENTAR_ESTADO_REVISTAS*`.

### VII.4 Contactos

| Entidad / proveedor | Contacto técnico | Canal de contacto | Plataforma que soporta |
|---|---|---|---|
| Vicerrectoría de Investigación, Extensión e Innovación, USB | Juan Manuel Arenas Perdomo (Profesional Junior de Investigación y Gestor de Metri-K) | **PENDIENTE DE VALIDACIÓN** | Metrik-Revistas |
| Líder de área o supervisor directo | **PENDIENTE DE VALIDACIÓN** | **PENDIENTE DE VALIDACIÓN** | Decisiones de alcance y custodia |
| Departamento de TI | **PENDIENTE DE VALIDACIÓN** (sin servidores institucionales documentados) | **PENDIENTE DE VALIDACIÓN** | Servidores y base de datos |
| Equipo de CONVOCATORIA (backend de Metri-K) | **PENDIENTE DE VALIDACIÓN** | **PENDIENTE DE VALIDACIÓN** | Cliente de la API |
| Titulares de las claves de Scopus y OpenAlex | **PENDIENTE DE VALIDACIÓN** | **PENDIENTE DE VALIDACIÓN** | Cargas desde API |

### VII.5 Secretos y configuración sensible

- `.env` y `.env.*` están excluidos de git (`.gitignore:1-2`); `git check-ignore` confirma que `.env.example` también queda excluido, por lo que **no hay plantilla de configuración versionada**. El `.env.example` local declara `DATABASE_URL`, `OPENALEX_API_KEY`, `SCOPUS_API_KEY`, `APP_ENV` y `LOG_LEVEL`; le faltan `SCOPUS_AFFILIATION_IDS`, las variables del pool y las de caché.
- **Hallazgo.** `GUIA_INTEGRACION.md:616` (archivo versionado, bloque `docker-compose`) contiene una cadena de conexión con usuario y una contraseña literal, y `:38` contiene otra con usuario y contraseña que no parece un marcador. No se reproducen. Se debe confirmar si son reales y, en tal caso, rotarlas y revisar el historial de git (no revisado). `README.md:178` y `GUIA_RAPIDA.md:45` usan marcadores.
- No se encontraron en archivos versionados otros patrones de claves ni tokens (búsqueda por patrón; no es una auditoría exhaustiva del historial).
- Archivos `.claude/settings*.json` locales: solo listas de permisos de herramientas, sin trackear; sin valores sensibles aparentes.

---

## VIII. Elementos complementarios

### VIII.1 Procesos en segundo plano y tareas programadas

- **Programadas:** ninguna en este repositorio.
- **Segundo plano:** `BackgroundTasks` de FastAPI dentro del proceso (`routers/etl.py:132, 153, 205, 275, 297`; `routers/publindex.py:108, 302`). Sin cola persistente ni estado de la tarea: si el proceso se reinicia, la carga se pierde y solo queda lo que haya alcanzado a escribir en `log_extraccion`. Hilos: `ThreadPoolExecutor` en las homologadas (`publindex_homologadas_api_scraper.py:147`).
- **Arranque y cierre.** Calienta el pool en un hilo y registra el manejador de logs SSE; al cerrar libera el pool (`fastapi_app.py:68-79`, con `@app.on_event`, forma obsoleta en FastAPI (inf)).
- **Comandos manuales.** `python main.py` (ETL inicial de OpenAlex), `python scripts/cargar_qs_asjc.py`, `python scripts/aplicar_indexes.py`.

### VIII.2 Cachés

| Caché | Alcance | Detalle |
|---|---|---|
| `revistas_cache` | Proceso | TTL `REVISTAS_CACHE_TTL` (900 s), tope `REVISTAS_CACHE_MAX` (5000), desactivable con 0; se vacía tras escrituras fuera de `/revistas` (`fastapi_app.py:46-65`); los scripts externos no la invalidan |
| Mapa Publindex | Proceso | 1 h (`publindex.py:28-29`) |
| Conteos Publindex | Proceso | 60 s, tope de 500 entradas (`publindex.py:31-32`); se limpian con la carga de Publindex |
| Tasas de cambio (APC) | Proceso | Caché de tasas; fallo con TTL de 600 s (`apc_resolver.py:13-19, 35`) |
| Pool de conexiones | Proceso | Hasta `DB_POOL_MAX`; `p.minconn = maxconn` depende de un detalle interno de psycopg2 2.9 (`db_pool.py:42`) |

Con N procesos hay N cachés y N pools: `procesos × DB_POOL_MAX` no debe superar `max_connections` (`docs/optimizacion-servicio-revistas.md`, sección 5).

### VIII.3 Logs

`logging.basicConfig` en nivel INFO hacia la salida estándar (`fastapi_app.py:27`; `main.py:16`) y emisión en vivo por `GET /etl/logs` (`log_stream.py`). No hay manejador de archivo: la carpeta `logs/` solo contiene `issn_no_encontrados.log`, sin productor en el código. La trazabilidad de datos está en `log_extraccion` (una fila por carga) y `revistas_logs` (cambios por campo). No hay monitoreo externo.

### VIII.4 Manejo de errores

Patrón `HTTPException` más `logger.error` en cada router; `PoolError` se traduce en 503 con `Retry-After: 2`; la unidad de trabajo revierte ante excepción (`postgresql_unit_of_work.py:46-54`); algunos endpoints devuelven `str(err)` en un 500 (`/etl/scimago-scraper`, `/publindex/*`), lo que puede exponer detalles internos. `GET /revistas` documenta 400 pero, por la validación de FastAPI, respondería 422 para un `q` corto (inf).

### VIII.5 Instalación y arranque (comandos documentados; no ejecutados)

1. Crear el entorno virtual con Python 3.15 e instalar `pip install -r requirements.txt`.
2. Crear el `.env` con las variables de VII.3 (no hay plantilla versionada).
3. Crear las tablas y aplicar migraciones e índices (V.6).
4. Cargar QS y ASJC con `python scripts/cargar_qs_asjc.py` (requiere el JSON local).
5. Arrancar: `uvicorn adapters.inbound.api.fastapi_app:app --port 8000 --reload` (`GUIA_RAPIDA.md:61`; `GUIA_INTEGRACION.md:113`). Para CONVOCATORIA, el puerto debe coincidir con `REVISTAS_API_URL` (8002 por defecto). Sin `--reload` en producción (`docs/optimizacion-servicio-revistas.md`).
6. Cargar las fuentes con los endpoints `/etl/*`.

### VIII.6 Scripts y archivos sueltos

| Archivo | Uso | Clasificación |
|---|---|---|
| `main.py` | ETL inicial de OpenAlex por línea de comandos | Productivo |
| `scripts/aplicar_indexes.py`, `indexes_*.sql` | Índices y `ANALYZE` | Productivo (manual) |
| `scripts/cargar_qs_asjc.py` | DDL y carga QS/ASJC; depende de un JSON ignorado por git | Productivo (no reproducible desde git) |
| `scripts/migration_*.sql` | Migraciones ya aplicadas ((inf)) | Histórico |
| `scripts/backfill_apc_moneda.py` | `UPDATE` de moneda de APC desde `raw_data` (`--dry-run`) | Un solo uso |
| `scripts/reprocesar_apc_openalex.py` | Llama a OpenAlex y escribe (`--dry-run`, `--limit`) | Un solo uso |
| `scripts/diagnosticar_openalex_apc.py` | Diagnóstico de lectura | Un solo uso |
| `scripts/verificar_cobertura.py` | Excel de entrada y salida; sin versionar | Auxiliar |
| `debug_homologada.py` | Depuración visual con Selenium (abre Chrome) | Un solo uso |
| `find_api_homologadas.py` | Captura de peticiones XHR para descubrir la API de homologadas | Un solo uso (ya cumplido) |
| `limpiar_homologadas.py` | `DELETE` con *autocommit* sobre `publindex_homologadas` y su historial (`:9-46`) | Un solo uso, **destructivo** |
| `tests/carga/carga_revistas.py` | Prueba de carga manual (requiere servidor y PID) | Auxiliar; no ejecutado |
| `revis.zip` | Instantánea de abril de 2026 con 163 entradas (incluye un `.git` interno); versionada a la fuerza | Histórico |
| `test_articulos.csv`, `logs/issn_no_encontrados.log` | Muestras sin versionar | Sin uso verificado |

### VIII.7 Deuda técnica

- **Código muerto:** `PostgreSQLJournalRepository` (`postgresql_adapter.py:2799-2817`), carpetas `application/` y `adapters/inbound/cli/` vacías, `publindex_homologadas_scraper.py` (Selenium, sin referencias activas), alias de compatibilidad en el adaptador y un comentario residual `<-- AÑADIR` (`filtros.py:16`).
- **Acoplamiento:** SQL y conexiones directas en routers (`etl.py:73-97, 217-237`; `publindex.py:56-392`, 13 usos de `get_connection`; `latindex.py:62-101`); `requests` en el dominio (`apc_resolver.py:7`); asignación de atributos privados desde routers (`etl.py:171, 203-204, 286, 320`).
- **Datos:** columnas de texto para fechas (`VARCHAR(20)`), tipos heterogéneos (`scopus_excelMar.coverage` `TEXT`, `open_access` `VARCHAR(50)`); nombre con mayúsculas en el DDL (`scopus_excelMar`); sin esquema versionado.
- **Llamada externa en transacción:** conversión de divisas con la conexión retenida (`docs/optimizacion-servicio-revistas.md`, riesgo 1).
- **Convención de comentarios:** `ponytail:` marca decisiones de diseño; no hay `TODO` ni `FIXME` reales.

### VIII.8 Recomendaciones (no son controles existentes; requieren decisión del responsable)

1. Confirmar a git un conjunto coherente de archivos (en especial `routers/latindex.py` y `config/cache_ttl.py`) para que `HEAD` arranque desde un clon limpio.
2. Decidir el modelo de acceso: proteger el servicio detrás de un gateway o restablecer autenticación al menos en `POST`/`PATCH` y `/etl/*`; restringir CORS; y alinear el token que envía CONVOCATORIA con lo que el servicio realmente valida.
3. Verificar si la credencial de `GUIA_INTEGRACION.md:616` y `:38` es real; rotarla y limpiar el historial si procede.
4. Corregir o retirar la documentación desactualizada (VI.1) y publicar un `.env.example` versionado y completo.
5. Mover los datos de `scripts/data/` y un esquema versionado a una forma reproducible (migraciones con una herramienta).
6. Sacar el SQL de los routers y la conversión de divisas de la transacción.
7. Fijar puerto y número de procesos en la guía de despliegue; definir ambientes, CI y `Dockerfile` con TI.
8. Retirar o aislar `limpiar_homologadas.py` y mover los scripts de un solo uso a una carpeta de archivo.
9. Definir respaldos y una política para los correos de contacto de revistas.
10. Migrar a CONVOCATORIA al uso de `POST /revistas/lote` para los informes masivos.

---

## Anexo A. Catálogo de endpoints (42)

Autenticación: ninguna en todos los endpoints. «Consumido por Metri-K» se refiere al backend CONVOCATORIA.

| Método | Endpoint | Módulo | Descripción | Parámetros | Respuesta | Autenticación | Consumido por Metri-K | Fuente |
|---|---|---|---|---|---|---|---|---|
| GET | `/` | Raíz | Comprobación de disponibilidad (healthcheck) | — | `{"mensaje":"Metrik-Revistas API activa"}` | Ninguna | Sí | `adapters/inbound/api/fastapi_app.py:82` |
| GET | `/revistas/filtrar` | Revistas | Filtra revistas por área QS/ASJC, acceso abierto, frecuencia, tipo, cobertura, APC, país, cuartil, editorial y clasificación Publindex u homologada | qs_broad, qs_subject, asjc_code (4 dígitos, separados por `;`), open_access, frecuencia, tipo, cobertura_desde/hasta, apc_min/max, pais, cuartil (Q1-Q4), editorial, publindex_clasificacion, homologada_clasificacion, limit (≤200, 50 por defecto), offset | `FiltrarRevistasResponse` {total, count, limit, offset, revistas[]} (schemas.py:72-77); 400 por parámetro inválido; 500 | Ninguna | No | `adapters/inbound/api/routers/revistas.py:115` |
| GET | `/revistas/filtrar/excel` | Revistas | Exporta a Excel las revistas que cumplen los mismos filtros (máximo 5000 filas) | Mismos filtros que `/revistas/filtrar` | XLSX (hoja `Revistas`); 400 si no hay resultados; 500 | Ninguna | No | `adapters/inbound/api/routers/revistas.py:158`; `domain/use_cases/lectura.py:38` |
| GET | `/revistas/conteos-por-frecuencia` | Revistas | Conteo de revistas por frecuencia de publicación con los filtros indicados (sin el de frecuencia) | Filtros de `/revistas/filtrar` salvo frecuencia | JSON de conteos (estructura exacta PENDIENTE DE VALIDACIÓN); 500 | Ninguna | No | `adapters/inbound/api/routers/revistas.py:203` |
| GET | `/revistas/{issn}` | Revistas | Detalle consolidado de una revista por ISSN (impreso o electrónico); con `anio` agrega la métrica de ese año o la más reciente anterior | Ruta: issn (se normaliza: sin guion, 8 caracteres, sin validar dígito de control). Consulta: anio (opcional) | Objeto de revista (título, ISSN, tipo, país, editorial, open_access, metricas_anuales, metrica_del_anio, cobertura, publindex, ods, clasificacion_qs, qs_broad_areas, APC y fuentes); 404 `Revista no encontrada`; 503 con `Retry-After: 2` si el pool está saturado; 500 | Ninguna | Sí | `adapters/inbound/api/routers/revistas.py:241`; `domain/use_cases/lectura.py:85-116` |
| POST | `/revistas/lote` | Revistas | Detalle de hasta 2000 revistas en una sola petición, deduplicando ISSN | Cuerpo `{items:[{issn (1-20 caracteres), anio?}]}`, 1 a 2000 ítems | `{total, encontradas, resultados:[{issn, anio, encontrada, revista}]}`; 422; 503; 500 | Ninguna | No | `adapters/inbound/api/routers/revistas.py:283` |
| GET | `/revistas/cache/estadisticas` | Revistas | Estado de la caché de detalle de revistas | — | `{entradas, max_entradas, ttl_s, aciertos, fallos, tasa_acierto}` o `{"activa":false}` | Ninguna | No | `adapters/inbound/api/routers/revistas.py:314` |
| GET | `/revistas` | Revistas | Búsqueda por nombre: títulos que contienen el texto (máximo 20, orden alfabético) | q (mínimo 3 caracteres) | `BusquedaRevistaResponse` {total, resultados[]} (schemas.py:25-38); 422 si q es más corto (el decorador documenta 400); 500 | Ninguna | No | `adapters/inbound/api/routers/revistas.py:319` |
| GET | `/paises` | Metadatos | Países presentes en `scimago_records` | — | Lista de países | Ninguna | No | `adapters/inbound/api/routers/metadatos.py:32` |
| GET | `/tipos` | Metadatos | Tipos de publicación | — | Lista | Ninguna | No | `adapters/inbound/api/routers/metadatos.py:42` |
| GET | `/qs-broad` | Metadatos | Las 5 QS Broad Faculty Areas | — | `[{id, nombre}]` | Ninguna | No | `adapters/inbound/api/routers/metadatos.py:52` |
| GET | `/qs-subject` | Metadatos | QS Subject Areas con sus áreas amplias asociadas | broad_id (opcional) | Lista | Ninguna | No | `adapters/inbound/api/routers/metadatos.py:62` |
| GET | `/asjc` | Metadatos | Códigos ASJC con su subárea QS | qs_subject_id (opcional) | Lista | Ninguna | No | `adapters/inbound/api/routers/metadatos.py:78` |
| GET | `/frecuencias` | Metadatos | Frecuencias de publicación (desde `latindex_records`) | — | Lista | Ninguna | No | `adapters/inbound/api/routers/metadatos.py:93` |
| GET | `/cuartiles` | Metadatos | Cuartiles presentes en `scimago_anual` | — | Lista (Q1 a Q4) | Ninguna | No | `adapters/inbound/api/routers/metadatos.py:103` |
| GET | `/editoriales` | Metadatos | Autocompletado de editoriales | q; limit (1 a 100, 20 por defecto) | Lista | Ninguna | No | `adapters/inbound/api/routers/metadatos.py:113` |
| POST | `/revistas/proyectar` | Proyección | Recibe un CSV con ISSN y año; a las filas con año 2026 les asigna el cuartil de 2025 en una columna `proyectada` | Archivo multipart con columnas `issn` y `ano` | CSV adjunto `proyectado.csv`; 500 `Error procesando archivo` | Ninguna | No | `adapters/inbound/api/routers/proyeccion.py:14`; `domain/use_cases/lectura.py:279-333` |
| GET | `/etl/logs` | ETL | Transmisión SSE de los logs del servidor (ping cada 20 s) | — | `text/event-stream` | Ninguna | No | `adapters/inbound/api/routers/etl.py:45` |
| GET | `/etl/historial` | ETL | Última ejecución por fuente leída de `log_extraccion` | — | `{fuente:{estado, registros, mensaje, ejecutado_en}}`; 500 | Ninguna | No | `adapters/inbound/api/routers/etl.py:70` |
| POST | `/etl/openalex` | ETL | ETL inicial de OpenAlex en segundo plano (solo revistas nuevas, deduplica por ISSN) | — | `{"mensaje"}` con código 200 | Ninguna | No | `adapters/inbound/api/routers/etl.py:126` |
| PATCH | `/etl/openalex/actualizar` | ETL | Actualiza revistas existentes en OpenAlex y busca nuevas (síncrono) | — | `{status, ...}`; 500 | Ninguna | No | `adapters/inbound/api/routers/etl.py:136` |
| POST | `/etl/scopus` | ETL | ETL desde la API de Scopus en segundo plano | — (usa SCOPUS_API_KEY y SCOPUS_AFFILIATION_IDS) | `{"mensaje"}` | Ninguna | No | `adapters/inbound/api/routers/etl.py:147` |
| POST | `/etl/scimago-excel` | ETL | Carga el CSV anual de SCImago; el año se toma del nombre del archivo; segundo plano | Archivo multipart `scimagojr_AAAA.csv` | `{"mensaje"}`; 400 si el nombre no trae año | Ninguna | No | `adapters/inbound/api/routers/etl.py:157` |
| POST | `/etl/scimago-scraper` | ETL | Scraping de scimagojr.com por ISSN; síncrono | Cuerpo `{issns:[...]}` | `{status, ...}`; 400 si la lista está vacía; 500 con el texto del error | Ninguna | No | `adapters/inbound/api/routers/etl.py:176` |
| POST | `/etl/scopus-excel` | ETL | Carga el Excel mensual de Scopus (segundo plano) | Archivo multipart | `{"mensaje"}` | Ninguna | No | `adapters/inbound/api/routers/etl.py:196` |
| POST | `/etl/latindex-catalogo` | ETL | Scraping del catálogo de latindex.org por país; segundo plano; registra `LATINDEX_CATALOGO` | Cuerpo opcional `{paises:[int]}` | `{"mensaje"}` | Ninguna | No | `adapters/inbound/api/routers/etl.py:258` |
| POST | `/etl/latindex` | ETL | Scraping de Latindex por ISSN de los pendientes de `scopus_excelMar`; segundo plano | — | `{"mensaje"}` | Ninguna | No | `adapters/inbound/api/routers/etl.py:269`; `domain/use_cases/etl.py:328-375` |
| POST | `/etl/latindex-excel` | ETL | Carga un Excel de Latindex (segundo plano) | Archivo multipart | `{"mensaje"}` | Ninguna | No | `adapters/inbound/api/routers/etl.py:279` |
| POST | `/etl/issn-portal` | ETL | Consulta portal.issn.org por ISSN; segundo plano | — | `{"mensaje"}` | Ninguna | No | `adapters/inbound/api/routers/etl.py:291` |
| PATCH | `/etl/issn-portal/actualizar` | ETL | Actualiza registros del Portal ISSN; síncrono | — | `{status, ...}`; 500 | Ninguna | No | `adapters/inbound/api/routers/etl.py:301` |
| POST | `/etl/doaj-excel` | ETL | Carga el CSV de DOAJ; síncrono | Archivo multipart CSV | `{status, ...}`; 500 `Error en ETL DOAJ` | Ninguna | No | `adapters/inbound/api/routers/etl.py:314` |
| POST | `/etl/publindex/scrape` | Publindex | Scraping Selenium de Publindex por categoría; segundo plano | Cuerpo `{categorias:[A1, A2, B, C]}` | `{"mensaje"}`; 400 si hay categorías inválidas | Ninguna | No | `adapters/inbound/api/routers/publindex.py:96` |
| GET | `/publindex/revistas` | Publindex | Revistas Publindex extraídas | clasificacion (A1, A2, B o C; opcional) | Lista; 500 | Ninguna | No | `adapters/inbound/api/routers/publindex.py:112` |
| GET | `/publindex/revistas/{revista_id}/historial` | Publindex | Historial de clasificación de una revista Publindex | Ruta: revista_id (entero) | Historial; 500 | Ninguna | No | `adapters/inbound/api/routers/publindex.py:126` |
| GET | `/publindex/mapa` | Publindex | Mapa ISSN (sin guion) a clasificación; caché de 1 h | — | Objeto | Ninguna | No | `adapters/inbound/api/routers/publindex.py:140` |
| GET | `/publindex/conteos-por-clasificacion` | Publindex | Conteos por clasificación con filtros de revistas; caché de 60 s | Filtros de revistas (sin los de Publindex) | `{conteos:[...]}`; 400 por qs_*; 500 | Ninguna | No | `adapters/inbound/api/routers/publindex.py:161` |
| POST | `/etl/publindex/homologadas` | Publindex | Recorre la API JSON de revistas homologadas de Minciencias por rango de id; segundo plano | Cuerpo `{id_desde (1300), id_hasta (77999), num_workers (20, acotado 1 a 50)}` | `{"mensaje"}`; 400 si id_desde > id_hasta | Ninguna | No | `adapters/inbound/api/routers/publindex.py:293`; `adapters/inbound/api/schemas.py:19-23` |
| GET | `/publindex/homologadas-mapa` | Publindex | Mapa ISSN a calificación homologada más reciente; sin caché | — | Objeto; 500 | Ninguna | No | `adapters/inbound/api/routers/publindex.py:308` |
| GET | `/publindex/by-issn/{issn}` | Publindex | Clasificación e historial de una revista por ISSN | Ruta: issn; consulta: eissn (alternativo) | Clasificación e historial; 404 `no encontrada en Publindex`; 500 | Ninguna | No | `adapters/inbound/api/routers/publindex.py:322` |
| GET | `/publindex/historial/excel` | Publindex | Excel del historial de convocatorias | — | XLSX; 404 si está vacío; 500 | Ninguna | No | `adapters/inbound/api/routers/publindex.py:354` |
| GET | `/publindex/conteos-por-calificacion-homologada` | Publindex | Conteos de revistas homologadas por calificación (A1, A2, B, C) | — | `{conteos}`; 500 | Ninguna | No | `adapters/inbound/api/routers/publindex.py:387` |
| POST | `/latindex/indizaciones-excel` | Latindex | Recibe un Excel, busca ISSN o e-ISSN en las primeras 20 filas y agrega la columna `Indizaciones Latindex`; usa SQL directo en el router | Archivo multipart .xlsx o .xlsm | XLSX con cabeceras `X-Filas-Con-Issn` y `X-Filas-Encontradas`; 400 por extensión, lectura o falta de columna ISSN; 500. Archivo sin versionar | Ninguna | No | `adapters/inbound/api/routers/latindex.py:119 (SQL en :62-101)` |

Total: 42 endpoints (25 GET, 15 POST, 2 PATCH): raíz 1, revistas 7, proyección 1, metadatos 8, ETL 14, Publindex 10 y Latindex 1. Las rutas `/etl/publindex/*` se cuentan en Publindex (2 de las 10).

## Anexo B. Dependencias y versiones

`requirements.txt` fija versiones exactas; los metadatos del entorno virtual coinciden.

| Paquete | Versión | Uso |
|---|---|---|
| fastapi | 0.162.0 | Framework web |
| uvicorn | 0.54.0 | Servidor ASGI |
| watchfiles | 1.3.0 | Recarga con `--reload` (no se importa directamente) |
| pydantic | 2.14.1 | Esquemas (`schemas.py`) |
| python-multipart | 0.0.32 | Cargas de archivos |
| python-dotenv | 1.2.4 | Lectura del `.env` (`main.py:9`, `fastapi_app.py:12`, `db_pool.py:9`) |
| psycopg2-binary | 2.9.13 | Controlador PostgreSQL |
| requests | 2.34.2 | HTTP externo (adaptadores y `apc_resolver.py:7`) |
| urllib3 | 2.8.0 | Reintentos en homologadas |
| beautifulsoup4 | 4.15.0 | Scraping HTML (Portal ISSN, Latindex, SCImago) |
| selenium | 4.51.0 | Publindex con Chrome |
| webdriver-manager | 4.1.2 | Descarga del controlador de Chrome |
| pandas | 3.1.0 | Lectura de Excel, exportes y proyección |
| numpy | 2.5.4 | Transitiva de pandas (inf) |
| openpyxl | 3.1.5 | Lectura y escritura de Excel |

Otras instaladas relevantes: starlette 1.10.0 (transitiva). Sin archivo de bloqueo adicional: las transitivas las resuelve `pip`. Un entorno histórico `venv-314-old/` y `revis.zip` (bytecode de CPython 3.13) no forman parte de la instalación vigente.

## Anexo C. Pruebas y calidad

- **Marco.** `unittest` (los archivos usan `import unittest`; compatibles con pytest). Sin `conftest.py`, `pytest.ini`, `pyproject.toml` ni integración continua. Ejecución documentada: `python -m unittest tests/unit/test_routes.py` (`test_routes.py:9`) y `python -m unittest discover -s tests/unit -t .` (`docs/optimizacion-servicio-revistas.md`).
- **Inventario.** 11 archivos y 45 funciones `test_`:

| Archivo | Funciones | Cubre |
|---|---|---|
| `test_use_cases_lectura.py` | 7 | Casos de uso de lectura, lote y catálogos |
| `test_filtrar_use_case.py` | 8 | Filtros, cascada QS/ASJC y consulta por lote |
| `test_find_completa_global.py` | 4 | Búsqueda global por ISSN e indizaciones |
| `test_cache_ttl.py` | 5 | Caché, una sola carga por clave, TTL y tope |
| `test_routes.py` | 4 | Rutas sin duplicados y API sin autenticación |
| `test_ods_parse.py` | 1 | Análisis de ODS |
| `test_apc_resolver.py` | 5 | Resolución de APC y divisas |
| `test_unit_of_work_rollback.py` | 3 | Commit, rollback y liberación de conexión |
| `test_db_pool_espera.py` | 1 | Ráfaga mayor que el pool |
| `test_publindex_cache.py` | 2 | Invalidación de cachés de Publindex |
| `test_scopus_excel_recarga.py` | 5 | Recarga de Scopus Excel |

- **Ejecución.** **No se ejecutó la suite** en este levantamiento: la tarea se limitó a documentación y se prohibió ejecutar código o conectar con bases de datos o servicios; además no se sabe si algún test requiere PostgreSQL. Resultado de la suite: **PENDIENTE DE VALIDACIÓN**.
- **Huecos (inf).** No hay pruebas de endpoints HTTP reales (`TestClient`), de adaptadores externos, de SQL contra base de datos ni de scrapers; `tests/integration/` está vacío; `tests/carga/carga_revistas.py` es manual. Cobertura porcentual no medida. Linter y verificación de tipos: no configurados.

## Anexo D. Matriz de riesgos

Los controles existentes son solo los implementados en el repositorio.

| ID | Riesgo | Componente | Impacto | Probabilidad | Control existente | Recomendación |
|---|---|---|---|---|---|---|
| R01 | API sin autenticación con endpoints de escritura y de extracción públicos (`POST`/`PATCH /etl/*`), CORS abierto a `*`, logs del servidor por SSE e historial de cargas visibles: cualquiera con acceso de red puede alterar la base de datos y consumir cuotas de Scopus u OpenAlex | API y seguridad (`fastapi_app.py:36-43`; `etl.py:45-67`) | Alto | Media (depende de la capa de red, no verificada) | Ninguno en el servicio; el comentario `fastapi_app.py:36-37` delega el control a la red sin evidencia de gateway | Proteger con gateway o restablecer autenticación en escrituras y `/etl/*`; restringir CORS |
| R02 | Falsa seguridad: CONVOCATORIA envía `Authorization: Bearer` desde `REVISTAS_API_TOKEN` y el servicio lo ignora | Integración con Metri-K (`journal_quartiles.py:60-67`) | Medio | Alta | Ninguno (la prueba `test_routes.py:58-70` confirma que no hay validación) | Alinear cliente y servicio y documentar el modelo de acceso real |
| R03 | Credencial literal en un documento versionado (`GUIA_INTEGRACION.md:616` y, posible, `:38`); sin revisar el historial de git | Documentación y secretos | Alto | Media (por confirmar si es real) | `.env` y `.env.*` excluidos de git (`.gitignore:1-2`) | Confirmar, rotar si es real, retirar del documento y revisar el historial |
| R04 | `HEAD` no es autocontenido: `fastapi_app.py:20` y `dependencies.py` importan `routers/latindex.py` y `config/cache_ttl.py`, sin versionar; un commit parcial rompería el arranque | Control de versiones | Alto | Media | Ninguno | Confirmar a git un conjunto coherente de archivos |
| R05 | `limpiar_homologadas.py` ejecuta `DELETE` con *autocommit* sobre la base de `DATABASE_URL`; reejecutarlo puede perder datos | Scripts (`limpiar_homologadas.py:9-46`) | Alto | Baja | Ninguno (script de un solo uso en la raíz) | Retirarlo o aislarlo y exigir confirmación explícita |
| R06 | Datos no reproducibles: `scripts/data/asjc_qs_classifications.json` y `tests/carga/*.json` ignorados por `*.json` (`.gitignore:40`); `.env.example` también ignorado | Datos y configuración | Medio | Alta | Ninguno | Versionar los datos de referencia (excepción en `.gitignore`) y una plantilla de `.env` |
| R07 | Documentación con endpoints y variables inexistentes (`/export/csv`, `/revistas/sincronizar`, `PORT`, `ROR_ID`): integraciones erróneas de equipos externos | Documentación (VI.1) | Medio | Alta | Inventario documental previo y este inventario señalan los desfases | Corregir o retirar los documentos desactualizados |
| R08 | Reglas de arquitectura vulneradas: `requests` en el dominio, SQL y conexiones directas en routers y atributos privados asignados desde routers | Arquitectura (`apc_resolver.py:7`; `etl.py:76`; `latindex.py:65`) | Medio | Alta | Pruebas unitarias de casos de uso y puertos | Mover el SQL a adaptadores y las llamadas HTTP a un puerto |
| R09 | Conversión de divisas con frankfurter.app dentro de la consulta, reteniendo la conexión de base de datos | Lectura de revistas (`apc_resolver.py`) | Medio | Media | Espera de 3 s, caché de tasas y TTL de fallo de 600 s; pruebas en `test_apc_resolver.py` | Sacar la conversión de la sección que retiene la conexión |
| R10 | Pool y cachés por proceso: con N procesos hay N cachés y la invalidación solo alcanza al proceso que la recibe; `procesos × DB_POOL_MAX` puede superar `max_connections`; `p.minconn = maxconn` depende de un detalle interno de psycopg2 | Pool y caché (`db_pool.py:42`; `fastapi_app.py:46-65`) | Medio | Media | Semáforo y espera acotada con 503, TTL y tope de caché; pruebas `test_db_pool_espera.py` y `test_cache_ttl.py` | Fijar el número de procesos, revisar al actualizar psycopg2 y medir antes de usar una caché compartida |
| R11 | Puerto y arranque sin definir: documentación dice 8000, CONVOCATORIA asume 8002 y el código no fija el puerto | Operación | Medio | Media | Ninguno | Fijar y documentar puerto y comando de arranque |
| R12 | Scraping de terceros (Latindex, SCImago, Minciencias por Selenium) frágil ante cambios de HTML y sujeto a términos de uso | ETL | Medio | Media | Pausas aleatorias, reintentos con retroceso y esperas acotadas | Monitorear las cargas y privilegiar APIs oficiales cuando existan |
| R13 | Tareas de segundo plano sin persistencia; los errores solo quedan en el log y el cliente recibe 200 | ETL (`etl.py:100-110`) | Medio | Alta | Registro en `log_extraccion` cuando la carga alcanza a terminar; `GET /etl/historial` | Cola persistente o estado de tarea consultable |
| R14 | Sin CI, Dockerfile, ambientes definidos, respaldos ni plan de recuperación; trabajo concentrado en una persona | Continuidad (Anexo E) | Alto | Media | Ninguno documentado | Definir ambientes y respaldos con TI; segundo responsable |
| R15 | Esquema sin migraciones versionadas y objeto no definido: índices y `ANALYZE` sobre `scimago_revista_area`, que ningún script crea | Base de datos (`indexes_filtrar.sql:17-22`; `aplicar_indexes.py:24`) | Medio | Media | Instrucciones `IF NOT EXISTS` reejecutables | Adoptar una herramienta de migraciones y reconciliar el esquema real |
| R16 | Correos de contacto de revistas almacenados (campos `correo` y `email`) sin política de datos personales documentada | Datos (`latindex_records`, `latindex_catalogo`, `publindex_revistas`) | Medio | Media | Ninguno verificado | Definir tratamiento, retención y acceso |
| R17 | Cobertura de pruebas limitada: sin pruebas de endpoints HTTP, adaptadores, SQL ni scrapers; suite sin ejecutar en este levantamiento | Calidad (Anexo C) | Medio | Media | 45 funciones `test_` sobre casos de uso, cachés, pool, UoW y rutas | Añadir pruebas de integración y ejecutar la suite en un ambiente de pruebas |

## Anexo E. Continuidad operativa

- **Estado actual.** Un responsable principal; código en GitHub (rama de trabajo con cambios sin confirmar). Datos de producción: **PENDIENTE DE VALIDACIÓN** (sin evidencia de ambiente productivo).
- **Qué conservar.** El repositorio **y** los archivos sin versionar (`routers/latindex.py`, `config/cache_ttl.py`, `scripts/data/*.json`); el `.env` local; la base PostgreSQL; los archivos de origen de las cargas (Excel de Scopus, CSV de SCImago, CSV de DOAJ).
- **Reconstrucción desde cero (inf, a partir del código).** Instalar dependencias, definir las variables, crear tablas y migraciones (V.6), cargar QS y ASJC, aplicar índices y volver a cargar cada fuente con los endpoints `/etl/*`. Sin un respaldo, los datos solo se recuperan volviendo a extraerlos: el scraping de Publindex homologadas recorre por defecto unos 76 700 ids (1300 a 77999).
- **Dependencias externas críticas.** PostgreSQL; las fuentes externas (solo para cargas); frankfurter.app para APC no USD; Chrome para Publindex.
- **Puntos únicos de falla.** Equipo local y persona responsable; base de datos sin respaldo documentado; archivos no versionados; proceso único con cachés y tareas en memoria.
- **Recuperación y respaldos.** Procedimiento, frecuencia y objetivos: **PENDIENTE DE VALIDACIÓN**; no existe guía de operación (VI.3).
- **Recomendaciones.** Respaldo periódico de la base con prueba de restauración, segundo responsable con acceso al repositorio y a los secretos, y ambiente de pruebas definido con TI.

---

## Pendientes de validación

1. Supervisor directo y contactos (VII.4).
2. Ambientes de pruebas y producción, servidor, puerto real y versión de PostgreSQL (IV.3, V.1).
3. Si existe un gateway o proxy que proteja la API (VII.2).
4. Si la credencial de `GUIA_INTEGRACION.md:616` y `:38` es real y si aparece en el historial de git (VII.5).
5. Qué rama y qué estado del código están desplegados (la rama `produccion` frente al árbol de trabajo).
6. Ruta usada por `proyectar_publicaciones.py`, `_RevistaClient` y `eid_journal_lookup_service.py` de CONVOCATORIA (III.8).
7. Estructura exacta de las respuestas de los conteos y de cada fuente dentro del detalle de revista (Anexo A).
8. Contenido real de las tablas y de los archivos sin versionar, y calendario real de las cargas (V.3).
9. Resultado de la suite de pruebas (Anexo C) y respaldos (V.7, Anexo E).
10. Titulares de las claves de Scopus y OpenAlex y custodios institucionales (VII.1).
11. Contenido del PDF del inventario documental previo y de sus diagramas (VI.1).

## Cobertura del inventario por capítulo

**Criterio declarado:** Alta = la mayoría de las afirmaciones se comprobaron en el código o en los archivos del repositorio y los vacíos son de información externa al repositorio; Media = parte relevante es inferencia o requiere validación; Baja = el repositorio no contiene la información.

| Capítulo | Cobertura | Comentario |
|---|---|---|
| I. Información general | Alta | Datos de git y del código comprobados; supervisor pendiente |
| II. Productos y servicios | Alta | Rutas y fuentes leídas; sin mediciones propias de tiempo |
| III. Componentes operativos | Alta | Flujos reconstruidos del código; uso por CONVOCATORIA verificado salvo 3 rutas |
| IV. Recursos y ambientes | Media | Versiones comprobadas; ambientes y puerto sin evidencia |
| V. Bases de datos | Alta | Diccionario de 29 tablas contrastado contra el DDL; datos reales no consultados |
| VI. Estructura documental | Alta | Inventario de documentos y desfases con evidencia; ubicación institucional pendiente |
| VII. Accesos y contactos | Media | Solo nombres de variables; custodios y contactos pendientes |
| VIII. Complementarios | Alta | Procesos, cachés, errores y scripts comprobados; despliegue real no |
| Anexos A y B | Alta | 42 endpoints contados en el código; dependencias contra el entorno |
| Anexo C | Media | Conteos y configuración comprobados; suite no ejecutada |
| Anexos D y E | Media | Riesgos y continuidad incluyen inferencias marcadas |

## Fuentes

- Código: `adapters/`, `domain/`, `config/`, `main.py` y `scripts/` (los archivos `.env` no se leyeron).
- Esquema: `scripts/crear_tablas.sql`, `migration_*.sql`, `indexes_*.sql` y el DDL embebido en `cargar_qs_asjc.py`.
- Configuración: `requirements.txt`, `.gitignore`, `.github/CODEOWNERS`, `.env.example` (solo nombres de variables).
- Pruebas: `tests/unit/`, `tests/carga/` y `tests/integration/`.
- Documentación: los 8 documentos Markdown de la raíz, `docs/optimizacion-servicio-revistas.md` y `docs/inventario-documental/`.
- Historial de git (`git log`, `git branch`, `git status`, `git remote`).
- Código cliente de CONVOCATORIA (solo lectura): `api/services/`, `project/application/use_cases/publications/auditoria.py`, `project/infrastructure/precalentar_revistas.py` y `scripts/`.
- Metadatos de instalación del entorno virtual (versiones).
- Plantilla institucional `plantilla_inventario_y_caracterizacion_procesos.docx`.
