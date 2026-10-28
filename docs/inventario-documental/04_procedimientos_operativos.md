# 04. Procedimientos operativos

> Cada procedimiento separa los pasos **H** (humanos), **A** (automáticos, del sistema) y **V** (validaciones). Se reconstruyeron a partir del código del commit `aceca08`. **Ninguno ha sido ensayado** durante este levantamiento: se documentan para validarlos en un ambiente de pruebas.

## 0. Campos comunes a todos los procedimientos

Para no repetirlos en cada ficha:

| Campo | Valor común |
|---|---|
| Responsable | **Pendiente de validación** (no está documentado). Rol sugerido: "Operador del módulo de revistas" para H; "Administrador técnico" para T |
| Herramientas | Navegador con Metri-K-app o Swagger (`http://<host>:<puerto>/docs`); para T: Python 3.15 + `venv`, `psql`, acceso al `.env` |
| Requisito de red | La API debe poder salir a Internet (PO-07 a PO-13) y el operador debe llegar a la API |
| Evidencias a conservar | 1) Archivo fuente usado (con fecha de descarga); 2) la fila de `log_extraccion` (`GET /etl/historial`); 3) la línea `ETL_DONE guardadas=N errores=M` o `ETL_ERROR` del stream; 4) fecha, hora y quién ejecutó. **El sistema solo conserva el punto 2**; el resto debe guardarlo el operador |
| Frecuencia | Pendiente de validación (no hay calendario ni scheduler) |
| Tiempo | No hay mediciones. Solo existe una estimación en el código para PO-13 |
| Modo de ejecución en segundo plano | Los ETL "BG" corren **dentro del proceso** de la API (`BackgroundTasks`). Si la API se reinicia, el ETL se pierde sin registro. Mientras corre, no reiniciar ni redesplegar |
| Concurrencia | No hay bloqueo: se puede lanzar dos veces el mismo ETL. Los upserts evitan duplicados, pero se duplica la carga sobre la fuente y la BD. **Regla operativa recomendada:** una sola ejecución por fuente a la vez |
| Idempotencia | Todos los ETL hacen upsert por la clave de la fuente: volver a ejecutar es seguro (ver [08 §6](08_bases_datos.md#6-patrones-de-escritura-y-su-idempotencia)) |
| Transaccionalidad | Cada fila/revista se confirma por separado. Un fallo a mitad deja cargado lo procesado (resultado "parcial"), no corrompe |

---

## PO-01 · Instalación y arranque del servicio

**Objetivo:** dejar la API corriendo. **Tipo:** T. **Alcance:** ambiente local o servidor (el de producción no está documentado).

| # | Tipo | Acción | Componente / dato | Resultado esperado | Error y respuesta |
|---|---|---|---|---|---|
| 1 | T | Instalar Python **3.15** (`requirements.txt` lo declara; el `venv` local usa 3.15.2) | — | `python --version` ≥ 3.15 | Dependencias sin wheel → usar la versión declarada |
| 2 | T | `python -m venv venv` y `venv\Scripts\pip install -r requirements.txt` | `requirements.txt` (13 dependencias directas fijadas) | Instalación sin errores | — |
| 3 | T | Crear `.env` a partir de `.env.example` con `DATABASE_URL` (obligatoria), `OPENALEX_API_KEY`, `SCOPUS_API_KEY`, `SCOPUS_AFFILIATION_IDS`, opcionales `DB_POOL_MIN/MAX`. Pedir los valores al custodio ([11 §4](11_roles_permisos_accesos.md#4-credenciales-y-secretos)) | `.env` (excluido por `.gitignore`) | Archivo presente | Sin `DATABASE_URL` → `RuntimeError("DATABASE_URL no configurado")` al arrancar |
| 4 | T | Si la BD está vacía → PO-02 | — | — | — |
| 5 | T | Arrancar: `uvicorn adapters.inbound.api.fastapi_app:app --host <ip> --port <puerto>` (README: `--reload` en desarrollo, puerto 8000; el frontend local espera 8002) | `fastapi_app.py` | Log "pool de conexiones inicializado" y "API iniciada" | BD inaccesible → falla en el *startup* (el pool se crea al arrancar) |
| 6 | V | `GET /` → `{"mensaje": "Metrik-Revistas API activa"}`; `GET /paises` debe devolver una lista (prueba que la BD responde) | — | 200 | `/` responde aunque la BD no tenga datos; usar `/paises` como verificación real |
| 7 | V | Opcional: `venv\Scripts\python -m unittest discover -s tests/unit -t .` | `tests/unit` | 32 pruebas OK (verificado el 2026-10-28) | Ver [16 §3](16_inventario_evidencias.md#3-ejecución-de-pruebas) |

**Para ETL de Publindex clasificadas:** además, Google Chrome instalado en el servidor (Selenium + `webdriver-manager`, que descarga ChromeDriver de Internet en la primera ejecución).

## PO-02 · Inicialización del esquema de base de datos

**Objetivo:** crear las tablas, índices y catálogos. **Tipo:** T. **Riesgo:** el DDL no está completo ([08 §3](08_bases_datos.md#3-divergencias-entre-ddl-y-código)).

| # | Tipo | Acción | Resultado | Error |
|---|---|---|---|---|
| 1 | T | Crear la base vacía en PostgreSQL (versión no documentada) | BD creada | — |
| 2 | T | `psql "$DATABASE_URL" -f scripts/crear_tablas.sql` | 19 tablas + 40 países | — |
| 3 | T | `psql ... -f scripts/migration_latindex_catalogo.sql`, luego `..._fix_lengths.sql` y `..._fix_lengths2.sql` | 3 tablas Latindex catálogo | — |
| 4 | T | `psql ... -f scripts/migration_publindex_homologadas.sql` | 2 tablas | — |
| 5 | T | **Corregir la divergencia D1–D3** (columnas de `latindex_records`, tabla `fuente`, `fuente_cobertura.fuente_id`). No existe un script; hay que derivarlo del esquema productivo (**pendiente**, ver H-03) | Esquema compatible con el código | Sin esto fallan Latindex, Portal ISSN y `GET /revistas/{issn}` |
| 6 | T | Cargar SCImago y Scopus (PO-03, PO-04) | — | — |
| 7 | T | `python scripts/cargar_qs_asjc.py` | 5/56/333 filas de catálogo + `revista_asjc` | Sin `scopus_excelmar` la FK de `revista_asjc` falla al crearse; ejecutar después del paso 6 o con `--skip-revista-asjc` |
| 8 | T | `python scripts/aplicar_indexes.py --analyze` y `psql ... -f scripts/indexes_issn_normalizado.sql` | Índices | `scimago_revista_area` no existe → falla esa sentencia (D4) |
| 9 | V | `GET /qs-broad` devuelve 5 áreas; `GET /revistas/filtrar?limit=1` responde 200 | — | — |

## PO-03 · Carga de métricas SCImago (CSV anual)

**Objetivo:** cargar o actualizar revistas y métricas anuales (cuartil, SJR, índice H). **Fuente:** el archivo de SCImago Journal Rank, descargado manualmente de scimagojr.com (URL exacta de descarga: pendiente). **Salida:** `scimago_records`, `scimago_anual`.

| # | Tipo | Acción | Validación / regla | Resultado | Error |
|---|---|---|---|---|---|
| 1 | H | Descargar el CSV del año a cargar | El separador debe ser `;` y el archivo debe traer las columnas `Sourceid`, `Title`, `Issn`, `SJR`, `SJR Best Quartile`, `H index`, `Categories`, `Areas`, etc. | Archivo local | — |
| 2 | H | Renombrar para que el nombre contenga el año: `scimagojr_2025.csv` | V: regex `(\d{4})` sobre el nombre | — | Sin año → **400** |
| 3 | H | `POST /etl/scimago-excel` (multipart `file`) | — | 200 "ETL de SCImago 2025 iniciado" | — |
| 4 | A | Decodifica en UTF-8 y, si falla, en latin-1; parsea por fila; upsert de `scimago_records` y `scimago_anual (source_id, anio)` en una misma transacción por fila | Las filas sin `Sourceid` se omiten | Por fila: commit | Error de fila → se cuenta y sigue |
| 5 | A | Inserta en `log_extraccion` con fuente `SCIMAGO` y query `CSV_<año>` | estado `exitoso` si errores = 0, si no `parcial` | — | — |
| 6 | V | PO-14 | `guardadas` ≈ filas del CSV | — | — |

Repetir por cada año que se necesite (los filtros usan la métrica más reciente; la proyección usa 2025).

## PO-04 · Carga de Scopus Source List (XLSX) y refresco ASJC

**Objetivo:** actualizar el estado de las revistas en Scopus (activa o descontinuada), su cobertura y sus códigos ASJC. **Fuente:** Excel "Scopus Source List" de Elsevier (acceso institucional: **pendiente**). **Salida:** `scopus_excelmar`, `scopus_coverage`, `revista_asjc`.

| # | Tipo | Acción | Validación / regla | Resultado | Error |
|---|---|---|---|---|---|
| 1 | H | Descargar el XLSX vigente | Debe tener una hoja cuyo nombre empiece con `Scopus Sources` (si no, usa la primera) y las columnas `Sourcerecord ID`, `Source Title`, `ISSN`, `EISSN`, `Active or Inactive`, `Coverage`, `Titles Discontinued by Scopus`, `All Science Journal Classification Codes (ASJC)`… | — | — |
| 2 | H | `POST /etl/scopus-excel` (multipart) | — | 200 iniciado | — |
| 3 | A | Por fila: upsert `scopus_excelmar` + **borra y reinserta** `scopus_coverage` | `activa = ("Active or Inactive" == active)`; "descontinuada" según varios valores afirmativos | — | — |
| 4 | A | Log `SCOPUS_EXCEL`, con el nombre real del archivo | — | — | — |
| 5 | T | **Obligatorio después de cada carga:** `python scripts/cargar_qs_asjc.py` (o `--reset-revista-asjc` si cambiaron los códigos de revistas existentes) | Sin esto, el filtro `qs_broad/qs_subject/asjc_code` no ve las revistas nuevas (R-10) | `revista_asjc` actualizado | — |
| 6 | V | PO-14 | — | — | — |

> Las revistas que **desaparecen** del Excel nuevo no se borran ni se marcan: conservan el estado de la carga anterior (verificado: el ETL solo hace upsert).

## PO-05 · Carga de Latindex (XLSX)

**Fuente:** exportación de Latindex (formato esperado por `latindex_excel_adapter.py`, hoja activa, encabezados en la fila 1). **Salida:** `latindex_records`.

| # | Tipo | Acción | Regla | Error |
|---|---|---|---|---|
| 1 | H | `POST /etl/latindex-excel` con el XLSX | — | — |
| 2 | A | Por fila: parsear (incluye normalizar las indizaciones contra la lista de índices conocidos) → upsert por `issn_busqueda` | Sin ISSN y con folio → clave `FOLIO-<folio>`; sin ninguno de los dos → se omite | Si la BD sigue el DDL versionado, **falla** (D1) |
| 3 | A | Log `LATINDEX_EXCEL` (query fija `latindex_completo.xlsx`, aunque el archivo se llame distinto) | — | — |

## PO-06 · Carga de DOAJ (CSV)

**Fuente:** CSV público de DOAJ (descarga manual). **Salida:** `doaj_records`. **Modo:** **síncrono** (la respuesta HTTP espera a que termine).

| # | Tipo | Acción | Regla | Error |
|---|---|---|---|---|
| 1 | H | `POST /etl/doaj-excel` con el CSV (UTF-8, encabezados oficiales de DOAJ: `URL in DOAJ`, `Journal title`, `APC amount`, …) | — | Un CSV muy grande puede superar el timeout del cliente o del proxy (no medido) |
| 2 | A | `doaj_id` = último segmento de `URL in DOAJ`; las filas sin ID se omiten (se loguean las 3 primeras) | — | — |
| 3 | A | Responde `{status: ok, guardadas, errores, no_encontradas, issns_no_encontrados}` | — | 500 genérico |

## PO-07 · Extracción OpenAlex

**Objetivo:** catálogo de revistas OpenAlex con APC y ODS. **Salida:** `openalex_records`, `revista_issn_index`.

| Variante | Disparador | Comportamiento |
|---|---|---|
| Inicial | `POST /etl/openalex` (BG) o `python main.py` (consola) | Pagina **todo** OpenAlex `type:journal` (decenas de miles de revistas; volumen no medido), omite las que ya están por `issn_l` y, para cada nueva, pide el detalle |
| Actualizar | `PATCH /etl/openalex/actualizar` (**síncrono**) | Mismo listado, pero vuelve a pedir el detalle y hace upsert de todas. Por el volumen, la petición HTTP puede tardar horas: **usar desde consola o ajustar los timeouts**; se recomienda no dispararlo desde el navegador |

Validaciones y errores: si falla la paginación, se detiene y procesa lo obtenido hasta ese punto (el resultado puede quedar parcial **sin que se marque como error**). Detalle de cada revista: 3 intentos con backoff. Recomendación: poner `OPENALEX_API_KEY` y el User-Agent con correo (ya configurado) para el *polite pool*.

## PO-08 · Extracción Scopus API

**Precondición:** `SCOPUS_API_KEY` válida y `SCOPUS_AFFILIATION_IDS` (IDs de afiliación de la institución en Scopus). **Salida:** `scopus_records`.

1. H: `POST /etl/scopus`. 2. A: por cada AF-ID busca publicaciones (25 por página) y deduplica las revistas por ISSN. 3. A: por cada ISSN pide `/serial/title` y hace upsert. 4. A: log `SCOPUS`. **Error típico:** key inválida o cuota agotada → la búsqueda termina en el primer error y el ETL queda con 0 guardadas (ver los logs).

> Este ETL no figura entre las llamadas del frontend: es probable que se use poco. **Pendiente de validación.**

## PO-09 · Enriquecimiento Latindex

| Variante | Disparador | Universo | Salida |
|---|---|---|---|
| Por ISSN | `POST /etl/latindex` | ISSN de `scimago_records` de 19 países iberoamericanos (lista fija en `listar_issns_pendientes_latindex`) que todavía no están en `latindex_records`. Prueba primero el ISSN impreso y después el electrónico | `latindex_records` (D1) |
| Catálogo | `POST /etl/latindex-catalogo` con `{"paises": [ids]}` o `{}` para todos (IDs en `latindex_catalogo_scraper.PAISES`) | Todas las fichas del catálogo Latindex por país | `latindex_catalogo` + índices |

Las pausas aleatorias son largas (hasta 12 s entre páginas): una ejecución completa puede tardar horas (no medido). Si Latindex bloquea o cambia su HTML → errores en el log y resultado "parcial".

## PO-10 · Enriquecimiento Portal ISSN

1. H: `POST /etl/issn-portal`. 2. A: une los ISSN de OpenAlex, Scopus (API y Excel), SCImago y Latindex que no están en `issn_portal_records`. 3. A: scraping de `portal.issn.org` por ISSN; si el registro ya existía, registra cada cambio de campo en `revistas_logs`; guarda las fuentes "covered by" en `fuente`/`fuente_cobertura` (D2/D3). 4. A: log `ISSN_PORTAL`.

> `PATCH /etl/issn-portal/actualizar` procesa **el mismo universo** (solo los ISSN que faltan); no refresca los existentes (verificado). Para refrescar, hoy no hay un mecanismo.

## PO-11 · Scraping SCImago por ISSN

Para añadir o refrescar revistas puntuales sin esperar el CSV anual. 1. H: `POST /etl/scimago-scraper` con `{"issns": ["1234-5678", ...]}` (lista no vacía; si está vacía → 400). 2. A: **síncrono**; por ISSN extrae la ficha y todos los años de métricas y los guarda. 3. Respuesta: `guardadas`, `errores`, `no_encontradas` y la lista `issns_no_encontrados`. Recomendación: lotes pequeños (decenas), porque cada ISSN implica varias peticiones con pausas.

## PO-12 · Actualización Publindex clasificadas

**Cuándo:** inferido, tras cada convocatoria de Minciencias que publique resultados. **Precondición:** Chrome instalado en el servidor.

1. H: `POST /etl/publindex/scrape` con `{"categorias": ["A1","A2","B","C"]}`. V: solo esos valores (si no → 400). 2. A: Selenium headless navega la lista por categoría y abre el detalle de cada revista. 3. A: por revista hace upsert por **nombre**, agrega ISSN e instituciones y **reemplaza** el historial completo. 4. A: invalida las cachés del mapa y los conteos. 5. A: log `PUBLINDEX`. 6. V: `GET /publindex/conteos-por-clasificacion` coincide con lo publicado por Minciencias (control manual).

Errores: si cambia el frontend Angular de Publindex o falla ChromeDriver, el log muestra `ETL_ERROR` y no se guarda nada (o se guarda solo una parte).

## PO-13 · Actualización Publindex homologadas

1. H: `POST /etl/publindex/homologadas` con `{"id_desde":1300,"id_hasta":77999,"num_workers":20}` (valores por defecto). V: `id_desde ≤ id_hasta`; workers limitados a 1–50. 2. A: barre los IDs en paralelo contra la API pública (204 = ID vacío); escrituras limitadas a 8 simultáneas para no agotar el pool. 3. A: upsert por `homologada_id`; el historial se reemplaza. 4. A: log `PUBLINDEX_HOMOLOGADAS`. **Tiempo estimado en el código:** ~17 min con 20 workers (no medido). **Mantenimiento opcional:** `limpiar_homologadas.py` borra las homologadas sin ISSN (**destructivo, sin dry-run**: requiere un respaldo previo).

## PO-14 · Seguimiento y verificación de una ejecución ETL

1. H: abrir `GET /etl/logs` (lo hace Metri-K-app) **antes** de lanzar el ETL. Los mensajes emitidos antes de conectarse no se recuperan. 2. H: esperar `ETL_DONE guardadas=N errores=M` o `ETL_ERROR: ...`. 3. H: `GET /etl/historial` → la última ejecución por fuente (`estado`, `registros`, `mensaje`, `ejecutado_en`). 4. V: si `estado = parcial` o `errores > 0`, revisar las líneas `Error en fila ...` del log y decidir si se vuelve a ejecutar (es idempotente). 5. H: guardar las evidencias (§0).

> Algunas tareas (Publindex, Latindex catálogo, homologadas) **no registran nada** en `log_extraccion` si fallan antes del final: solo queda la línea `ETL_ERROR` del log en vivo, que no se persiste.

## PO-15 · Mantenimiento técnico (APC e índices)

| Situación | Acción | Precaución |
|---|---|---|
| Faltan moneda y precio del APC con datos en `raw_data` | `python scripts/backfill_apc_moneda.py --dry-run` y luego sin flag | Hace UPDATE masivo: respaldar antes |
| Faltan moneda y precio del APC sin datos en `raw_data` | `python scripts/reprocesar_apc_openalex.py --dry-run` → `--limit 20` → completo | Consume la API de OpenAlex; se puede reanudar |
| Diagnóstico de la API de OpenAlex | `python scripts/diagnosticar_openalex_apc.py` | Solo lectura |
| Consultas de filtro lentas | `python scripts/aplicar_indexes.py --analyze` | Crea índices sobre tablas grandes: hacerlo fuera de horario |

## PO-16 · Recuperación ante fallos (propuesto, no probado)

| Escenario | Detección | Recuperación propuesta | Estado |
|---|---|---|---|
| API caída | `GET /` no responde | Reiniciar el proceso `uvicorn` (PO-01 paso 5). Los ETL en curso se pierden: relanzarlos (son idempotentes) | No existe supervisor de proceso documentado |
| BD inaccesible al arrancar | El startup falla | Verificar `DATABASE_URL`, la red y el servicio PostgreSQL; arrancar de nuevo | — |
| ETL a medias / parcial | `estado=parcial` o falta el registro | Relanzar el mismo ETL | Seguro por los upserts |
| Fuente externa cambió de formato | Errores masivos de parseo | Corregir el adaptador en `adapters/outbound/external_sources/` y relanzar | Requiere un desarrollador |
| Pérdida o corrupción de la BD | — | Restaurar el último respaldo y volver a ejecutar PO-03…PO-13 para recuperar las fuentes públicas | **No hay respaldo verificable** (R-04). Lo que no se puede regenerar: `revistas_logs` y `log_extraccion` (historial) |
| Credencial comprometida | — | Revocar en el proveedor, emitir una nueva y actualizar `.env`; reiniciar | Ver [11 §4](11_roles_permisos_accesos.md#4-credenciales-y-secretos) |
