# 07. Arquitectura del sistema

Diagrama: [diagramas/arquitectura.mmd](diagramas/arquitectura.mmd).

## 1. Estilo y capas

El sistema es una **API monolítica** con **arquitectura hexagonal** (puertos y adaptadores) y **Unit of Work**. Verificado en la estructura de carpetas y en `INFORME_REFACTOR.md`.

| Capa | Carpeta | Contenido (verificado) | Volumen |
|---|---|---|---|
| Entrada (inbound) | `adapters/inbound/api/` | `fastapi_app.py` (composition root), `dependencies.py` (inyección), 5 routers, `schemas.py` (DTOs), `log_stream.py` (SSE) | 39 endpoints |
| Entrada CLI | `main.py`; `adapters/inbound/cli/` | `main.py` ejecuta el ETL de OpenAlex. **`cli/` está vacío** (solo `__init__.py`) | — |
| Dominio | `domain/` | `entities/revista.py` (dataclasses), `value_objects/filtros.py` (`FiltrosRevista`, `IssnNormalizado`), `services/` (`ApcResolver`, `IssnNormalizer`), `repositories/` (9 puertos ABC: 8 repositorios + `ExternalSourceService`, más `UnitOfWork`), `use_cases/` (14 de lectura + 11 de ETL) | — |
| Aplicación | `application/` | **Vacía** (solo `__init__.py`) | — |
| Salida (outbound) | `adapters/outbound/database/` | `PostgreSQLAdapter` (**una sola clase implementa los 8 puertos de repositorio**, 2.683 líneas) + `PostgreSQLUnitOfWork` | — |
| Salida externa | `adapters/outbound/external_sources/` | 13 adaptadores (API, scraping, archivos) | — |
| Configuración | `config/db_pool.py` | Pool de conexiones singleton con lock | — |

## 2. Decisiones observadas

| Decisión | Evidencia | Consecuencia |
|---|---|---|
| Hexagonal + UoW (refactor del 2026-05-22) | `INFORME_REFACTOR.md`, commit `7b163fa` | Las pruebas de los use cases usan mocks sin BD |
| Cada fila de ETL es atómica (un UoW por fila) | Docstring de `domain/use_cases/etl.py` | Las cargas parciales son seguras; más *round-trips* a la BD |
| API abierta, sin autenticación (2026-08-14) | Commit `c3a5573`, `test_routes.py` | La seguridad se delega a una capa de red **no documentada** (R-02) |
| ETL en `BackgroundTasks` en proceso | `routers/etl.py` | Sin cola persistente, sin reintentos, se pierden si la API se reinicia (R-07) |
| Cachés en memoria de proceso | `ContarPorFrecuenciaUseCase._cache`, `publindex._MAPA_CACHE`, `apc_resolver._RATE_CACHE` | Con varios workers de uvicorn, cada proceso tiene su propia caché (R-08) |
| Los archivos subidos se procesan en memoria y no se guardan | Commit `396dc01` "ETL procesa archivos en memoria sin guardar en disco" | No hay rastro del archivo fuente en el servidor (el operador debe conservarlo) |
| Integración entre fuentes por ISSN de texto, sin entidad maestra | `postgresql_adapter.py` | Las consultas complejas reconstruyen la revista en cada petición |

## 3. Desviaciones de la arquitectura declarada

1. **`routers/publindex.py`** y partes de **`routers/etl.py`** (`/etl/historial`, `/etl/latindex-catalogo`) usan `get_connection()` y `PostgreSQLAdapter` **directamente**, sin use case ni UoW (manejan commit y rollback a mano). Contradice el README ("los endpoints solo conocen use cases").
2. Los routers modifican atributos privados de los use cases (`uc._source._content = await file.read()`) para pasar el archivo subido. Funciona porque `Depends` crea una instancia nueva por petición.
3. `ApcResolver` (dominio) llama directamente a una API HTTP externa (Frankfurter): el dominio depende de la red.
4. Código heredado aún presente: `PostgreSQLJournalRepository` (fachada de compatibilidad sin uso), alias de compatibilidad (`find_openalex_by_issn`, `save_openalex`, `registrar_log`, `filtrar_revistas`…), `publindex_homologadas_scraper.py` (versión Selenium sin referencias; la activa es `..._api_scraper.py`).

## 4. Flujo de una petición de lectura

`GET /revistas/filtrar` → `revistas._construir_filtros` (validación) → `Depends(get_filtrar_uc)` → `FiltrarRevistasUseCase.execute` → `with PostgreSQLUnitOfWork()` (toma una conexión del pool) → `uow.query.filtrar(filtros)` (SQL dinámico, consulta de conteo + consulta de página) → commit y devolución de la conexión → JSON.

## 5. Flujo de un ETL

Ver [diagramas/flujos_operativos.mmd](diagramas/flujos_operativos.mmd) y [13_procesos_automatizados_etl.md](13_procesos_automatizados_etl.md).
