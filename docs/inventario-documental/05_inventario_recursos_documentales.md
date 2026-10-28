# 05. Inventario de recursos documentales

> Rutas relativas a la raíz del repositorio `Metrik-Revistas`. El estado de actualización se determinó **comparando el contenido con el código** del commit `aceca08`, no por la fecha. La fecha de la última modificación viene de `git log -1`.

## 1. Documentación existente en el repositorio

| ID | Recurso | Tipo | Ruta | Propósito | Último cambio | Estado frente al código | Observaciones |
|---|---|---|---|---|---|---|---|
| DOC-01 | README | Manual técnico + guía de instalación | `README.md` | Stack, quickstart, arquitectura, variables, endpoints, cómo extender | 2026-09-10 | **Mayormente vigente, con errores** | Dice que `/etl/scimago-scraper` es "Background", pero es síncrono. Documenta `ROR_ID`, que no se usa. No documenta `OPENALEX_API_KEY` ni los endpoints Publindex o `latindex-catalogo` en la tabla de ETL. El ejemplo `/revistas/top-citadas` es hipotético (bien señalado como ejemplo) |
| DOC-02 | ARQUITECTURA | Manual técnico / diagrama textual | `ARQUITECTURA.md` | Capas hexagonales, modelo de datos, cascada QS/ASJC, ETL | 2026-05-25 | **Parcialmente vigente** | Describe correctamente la cascada QS. Menciona `scimago_areas`/`scimago_revista_area` como históricas (no tienen DDL). Lo anterior a la eliminación de la autenticación (2026-08-14) debe revisarse |
| DOC-03 | GUIA_INTEGRACION | Guía de integración | `GUIA_INTEGRACION.md` | Integrar el microservicio en otro sistema | Anterior a 2026-05-25 | **Desactualizada** | Endpoints inexistentes: `POST /etl/scimago`, `POST /etl/doaj`, `GET /export/csv`, `POST /revistas/sincronizar`. Variables que no se usan: `OPENALEX_EMAIL`, `SCIMAGO_API_KEY`, `ROR_ID`, `PORT`. Incluye un ejemplo docker-compose **sin** Dockerfile en el repositorio |
| DOC-04 | GUIA_RAPIDA | Guía de instalación | `GUIA_RAPIDA.md` | Arranque en 5 minutos | Anterior a 2026-05-25 | **Desactualizada** | `GET /export/csv`, `POST /etl/scimago` no existen |
| DOC-05 | EJEMPLOS_INTEGRACION | Ejemplos de código cliente | `EJEMPLOS_INTEGRACION.md` | Clientes Python, scheduler, health check | Anterior a 2026-05-25 | **Desactualizada** | Mismas rutas inexistentes; el scheduler APScheduler es una *propuesta*, no está implementado |
| DOC-06 | INDICE | Índice de documentación | `INDICE.md` | Navegación entre DOC-03…DOC-07 | Anterior a 2026-05-25 | **Desactualizado** | Remite a documentos desactualizados |
| DOC-07 | RESUMEN_DOCUMENTACION | Resumen | `RESUMEN_DOCUMENTACION.md` | Lista de los documentos "creados" | Anterior a 2026-05-25 | **Contradictorio** | Anuncia `metrik_client.py`, que **no existe** en el repositorio |
| DOC-08 | INFORME_REFACTOR | Registro de decisión técnica (informal) | `INFORME_REFACTOR.md` | Motivación y resultado del refactor hexagonal + UoW | 2026-05-22 | Vigente como registro histórico | Es lo más parecido a un ADR que existe |
| DOC-09 | Docstrings y comentarios `ponytail:` | Documentación en el código | `domain/`, `adapters/` | Reglas de negocio y simplificaciones deliberadas | — | Vigente | Fuente más fiable de las reglas (APC, cascada QS, cobertura Scopus) |
| DOC-10 | Swagger / OpenAPI | Documentación de API generada | `/docs`, `/openapi.json` (en ejecución) | Contrato de los 39 endpoints | Se genera a partir del código | Vigente por construcción | Los parámetros de varios endpoints no tienen descripción |
| DOC-11 | Mensajes de commit | Registro de cambios | `git log` (67 commits en `produccion`, desde 2026-04-07) | Trazabilidad de decisiones (p. ej. `c3a5573` elimina la autenticación) | — | Vigente | No hay CHANGELOG ni tags de versión |

**Duplicidad:** DOC-03, DOC-04, DOC-05, DOC-06 y DOC-07 se solapan (instalación y endpoints repetidos en 4 lugares) y todos tienen los mismos errores. DOC-01 + DOC-02 cubren lo vigente. **Recomendación (H-12):** marcar DOC-03…DOC-07 como obsoletos y apuntar a DOC-01, DOC-02 y este inventario. **No se modificaron** durante el levantamiento.

## 2. Configuración, scripts y datos de apoyo

| ID | Recurso | Tipo | Ruta | Propósito | Observaciones |
|---|---|---|---|---|---|
| CFG-01 | Ejemplo de variables | Configuración | `.env.example` | Plantilla de variables | Le faltan `SCOPUS_AFFILIATION_IDS`, `DB_POOL_MIN/MAX`. Incluye `APP_ENV` y `LOG_LEVEL`, que **el código no lee** |
| CFG-02 | Variables reales | Configuración sensible | `.env` (no versionado actualmente) | Secretos del entorno local | **No se leyeron los valores.** Contiene además `JWT_SECRET_KEY`/`JWT_ALGORITHM`, que ya no se usan. Hay versiones antiguas en el historial de git (H-01) |
| CFG-03 | Dependencias | Configuración | `requirements.txt` | 13 dependencias directas fijadas, Python 3.15 | Tiene cambios sin commitear en la copia de trabajo. `pytest` no está declarado aunque hay pruebas en estilo pytest |
| CFG-04 | Exclusiones git | Configuración | `.gitignore` | Excluye `.env*`, `*.csv`, `*.xlsx`, `*.json`, `*.zip`, `*.log`, venvs, `revistas.dump` | Excluye `*.json`, pero `scripts/data/asjc_qs_classifications.json` **no está versionado** (no aparece en `git ls-files`): **un clon limpio no puede ejecutar `cargar_qs_asjc.py`** (H-05) |
| CFG-05 | Propietarios del código | Gobierno | `.github/CODEOWNERS` | `* @JuanArenas2002` | Un único propietario (R-16) |
| CFG-06 | Lint de Markdown | Configuración | `.markdownlint.json` | Reglas de estilo para los `.md` | — |
| CFG-07 | Permisos de Claude Code | Configuración de herramienta | `.claude/settings.json`, `.claude/settings.local.json` | Permisos del asistente de IA | Referencia `test_routes_and_auth`, que ya no existe |
| SQL-01…07 | DDL e índices | Scripts SQL | `scripts/*.sql` | Esquema | Ver [08 §2](08_bases_datos.md#2-scripts-de-esquema-orden-de-aplicación) |
| SCR-01…05 | Scripts de mantenimiento | Scripts Python | `scripts/*.py` | Catálogo QS, índices, APC | Ver [02 PS-10](02_inventario_productos_servicios.md#ps-10--mantenimiento-técnico-de-datos) |
| SCR-06…08 | Scripts sueltos de depuración | Scripts Python | `debug_homologada.py`, `find_api_homologadas.py`, `limpiar_homologadas.py` (raíz) | Exploración de Publindex y limpieza | `limpiar_homologadas.py` es destructivo |
| DAT-01 | Catálogo QS/ASJC | Datos maestros | `scripts/data/asjc_qs_classifications.json` | Fuente de PS-09 | Solo existe localmente (CFG-04) |
| DAT-02 | CSV de ejemplo | Datos de prueba | `test_articulos.csv` | Ejemplo de entrada para `/revistas/proyectar` | No versionado (`*.csv`) |
| DAT-03 | Log de ISSN no encontrados | Log | `logs/issn_no_encontrados.log` | 474 líneas del 2026-05-11 | **El código actual no lo genera** (no hay ninguna referencia): artefacto heredado |
| ARC-01 | `revis.zip` | Archivo comprimido | `revis.zip` (versionado) | Copia de una versión antigua del código (`domain/repositories/journal_repository.py`, `.pyc` de Python 3.13) | Código muerto versionado |
| ARC-02 | `Metrik-Revistas.zip` | Archivo comprimido | `../Metrik-Revistas.zip` (fuera del repo, 115 MB, 2026-10-06) | Inferido: copia del proyecto | No se inspeccionó su contenido |
| ARC-03 | `venv-314-old/` | Entorno virtual | `venv-314-old/` | Respaldo del venv de Python 3.14 | Ignorado por git; se puede borrar |

## 3. Pruebas como documentación

| Archivo | Qué documenta |
|---|---|
| `tests/unit/test_routes.py` | Que no hay rutas duplicadas y que **la API no tiene autenticación** (decisión deliberada) |
| `tests/unit/test_apc_resolver.py` | Regla APC: OpenAlex > DOAJ; si hay USD se usa directamente; la conversión con timeout no se cuelga |
| `tests/unit/test_filtrar_use_case.py` | Contrato del filtro y de la proyección en lote |
| `tests/unit/test_find_completa_global.py` | Ficha sin SCImago (Latindex/Publindex) y 404 global |
| `tests/unit/test_scopus_excel_recarga.py` | La cobertura se borra y se reinserta; parseo de "descontinuada" |
| `tests/unit/test_publindex_cache.py` | El ETL de Publindex invalida las cachés |
| `tests/unit/test_unit_of_work_rollback.py` | Commit y rollback del UoW |
| `tests/unit/test_use_cases_lectura.py` | Normalización de ISSN, listados |
| `tests/unit/test_ods_parse.py` (sin commitear) | Parseo de ODS de OpenAlex |
| `tests/integration/` | **Vacío** |

## 4. Documentación que falta

Manual de usuario final · procedimiento de despliegue en producción · runbook de incidentes · política de respaldo · diccionario de datos oficial (sustituido por [09](09_diccionario_datos.md)) · contrato o SLA con las fuentes · calendario de actualización de fuentes · matriz de responsables. Ver [17](17_hallazgos_y_plan_mejora.md).

## 5. Ubicaciones externas

| Tipo | Ubicación | Estado |
|---|---|---|
| Repositorio remoto | `https://github.com/JuanArenas2002/Metrik-Revistas.git` (`origin`). 17 ramas remotas: `main` (HEAD remoto), `produccion` y 15 más | Verificado (`git remote -v`). Visibilidad (pública o privada): **pendiente** |
| Ruta local analizada | `C:\Users\juan.arenas1\Desktop\modulo_revistas\Metrik-Revistas` (equipo del desarrollador) | Verificado. No es un servidor institucional |
| Frontend consumidor | `C:\Users\juan.arenas1\Desktop\Metri-K\Metri-K-app` (local) | Verificado localmente; su repositorio remoto no se revisó |
| URL de la aplicación en producción | — | **Pendiente** |
| Servidor y ruta de despliegue | — | **Pendiente** |
| Ubicación de respaldos de BD | — | **Pendiente** |
| Ubicación de los archivos fuente descargados (SCImago, Scopus, Latindex, DOAJ) | — (el sistema no guarda los archivos subidos; se procesan en memoria) | **Pendiente**: definir un repositorio documental institucional |
| SharePoint / OneDrive / unidad de red | Sin referencias en el repositorio | **Pendiente** |
