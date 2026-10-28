# 06. Inventario de aplicaciones, herramientas y tecnologías

> **Declarada** = aparece en `requirements.txt`. **Usada** = se importa en el código activo (verificado con grep sobre `adapters/`, `domain/`, `config/`, `scripts/`, `main.py`). Las versiones instaladas se verificaron en `venv/` el 2026-10-28.

## 1. Lenguaje, runtime y librerías

| Nombre | Tipo | Versión | Declarada / usada | Propósito | Componentes | Dependencia | Observaciones |
|---|---|---|---|---|---|---|---|
| Python | Lenguaje | 3.15 (declarada en el comentario de `requirements.txt`); venv 3.15.2 | Sí / Sí | Runtime | Todo | Obligatoria | `venv-314-old/` es el respaldo de la migración desde 3.14 |
| FastAPI | Framework web | 0.162.0 | Sí / Sí | API REST, OpenAPI, BackgroundTasks | `adapters/inbound/api/` | Obligatoria | Usa `@app.on_event` (obsoleto en FastAPI; se recomienda `lifespan`) |
| Uvicorn | Servidor ASGI | 0.54.0 | Sí / Sí (solo por CLI) | Ejecuta la API | Arranque | Obligatoria | No hay configuración de workers ni archivo de servicio |
| watchfiles | Utilidad | 1.3.0 | Sí / Indirecta | Recarga de `uvicorn --reload` | Desarrollo | Opcional | — |
| Pydantic | Validación | 2.14.1 | Sí / Sí | DTOs de petición y respuesta | `schemas.py` | Obligatoria | — |
| python-multipart | Utilidad | 0.0.32 | Sí / Sí (FastAPI) | Upload de archivos | ETL, proyección | Obligatoria | — |
| python-dotenv | Configuración | 1.2.4 | Sí / Sí | Carga `.env` | `fastapi_app.py`, `db_pool.py`, scripts | Obligatoria | `scimago_adapter.py` carga `.env` con una ruta relativa al directorio de trabajo |
| psycopg2-binary | Driver BD | 2.9.13 | Sí / Sí | Conexión a PostgreSQL, pool | `config/db_pool.py`, adaptador, scripts | Obligatoria | La documentación de psycopg recomienda no usar `-binary` en producción |
| requests | Cliente HTTP | 2.34.2 | Sí / Sí | Integraciones EXT-01…05, 07, 08 | `external_sources/`, `apc_resolver.py` | Obligatoria | — |
| urllib3 | Cliente HTTP | 2.8.0 | Sí / Sí | `Retry` en homologadas | `publindex_homologadas_api_scraper.py` | Obligatoria | — |
| beautifulsoup4 | Parser HTML | 4.15.0 | Sí / Sí | Scraping | Latindex, Portal ISSN, SCImago | Obligatoria para ETL | — |
| selenium | Automatización de navegador | 4.51.0 | Sí / Sí | Scraping de Publindex clasificadas (y scripts de depuración) | `publindex_scraper.py` | Obligatoria solo para PO-12 | Requiere Google Chrome instalado en el host |
| webdriver-manager | Utilidad | 4.1.2 | Sí / Sí | Descarga ChromeDriver en tiempo de ejecución | ídem | ídem | Necesita Internet en la primera ejecución; en un servidor aislado falla |
| pandas | Datos | 3.1.0 | Sí / Sí | Excel de exportación, proyección CSV | `lectura.py`, `publindex.py` | Obligatoria | — |
| numpy | Datos | 2.5.4 | Sí / Indirecta (pandas) | — | — | Obligatoria (transitiva) | No se importa directamente |
| openpyxl | Excel | 3.1.5 | Sí / Sí | Lectura de XLSX (Scopus, Latindex) y escritura vía pandas | Adaptadores Excel | Obligatoria | — |
| pytest | Pruebas | — | **No** / Estilo pytest en 2 archivos | Pruebas `test_apc_resolver.py`, `test_ods_parse.py` | `tests/unit` | — | No instalado en el venv: esas 6 pruebas **no se ejecutan** con `unittest` (H-13) |
| unittest | Pruebas (stdlib) | stdlib | — / Sí | 32 pruebas | `tests/unit` | — | Mecanismo efectivo de pruebas |
| python-jose | JWT | — | Eliminada el 2026-08-14 (`c3a5573`) | — | — | — | Ya no aplica |

## 2. Plataformas y servicios

| Nombre | Tipo | Versión | Propósito | Configuración | Acceso | Responsable | Observaciones |
|---|---|---|---|---|---|---|---|
| PostgreSQL | SGBD | **No declarada** | Persistencia | `DATABASE_URL`, `DB_POOL_MIN/MAX` | Pendiente | Pendiente | Ver [08](08_bases_datos.md) |
| psql | Cliente BD | — | Aplicar DDL | Manual | — | — | README y ARQUITECTURA.md |
| Herramienta de administración de BD (pgAdmin, DBeaver…) | — | — | — | — | — | — | No encontrado |
| Git + GitHub | Control de versiones | — | Código fuente | `origin` = github.com/JuanArenas2002/Metrik-Revistas | Cuenta personal de GitHub (inferido por el nombre) | Pendiente | Repositorio bajo cuenta personal, no de una organización institucional (R-16) |
| GitHub Actions / CI | CI/CD | — | — | — | — | — | **No encontrado** (`.github/` solo tiene CODEOWNERS) |
| Docker / contenedores | Contenedores | — | — | — | — | — | **No encontrado** (GUIA_INTEGRACION.md muestra un docker-compose sin Dockerfile) |
| Proxy inverso / gateway | Infraestructura | — | Control de acceso supuesto por `fastapi_app.py` | — | — | — | **No encontrado**: la seguridad de la API depende de él (R-02) |
| Monitoreo / APM / alertas | Observabilidad | — | — | — | — | — | **No encontrado** |
| Logging | Observabilidad | stdlib `logging` | Logs a consola + SSE | `logging.basicConfig(level=INFO)` | — | — | `LOG_LEVEL` en `.env.example` **no se lee**; no hay archivo ni rotación de logs |
| Google Chrome | Navegador | No fijado | Selenium | En el host | — | — | Dependencia del sistema, no documentada en README |
| Metri-K-app | Aplicación cliente | — | Interfaz de usuario | `VITE_API_BASE_URL`; ETL en `localhost:8002` fijo | Pendiente | Pendiente | Ver [10 §4](10_inventario_apis_integraciones.md#4-consumidores-conocidos) |
| Claude Code | Asistente de desarrollo | — | Herramienta de desarrollo | `.claude/` | — | — | Comentarios `ponytail:` en el código indican su uso en el desarrollo |
| APIs de terceros | Servicios | — | EXT-01…08 | Ver [10 §3](10_inventario_apis_integraciones.md#3-integraciones-externas) | — | — | — |

## 3. Herramientas de documentación

Markdown (+ `.markdownlint.json`), OpenAPI/Swagger generado por FastAPI y Mermaid (en este inventario). No hay generador de sitio (MkDocs, Sphinx).
