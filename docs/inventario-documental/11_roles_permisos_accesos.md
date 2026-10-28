# 11. Roles, permisos y administración de accesos

> ⚠ Documento de **acceso restringido**: describe brechas de seguridad. No contiene valores de secretos.

## 1. Mecanismo de autenticación y autorización

| Aspecto | Estado | Evidencia |
|---|---|---|
| Autenticación en la API | **No existe** (verificado). Se implementó (JWT compartido + permisos por escritura, commits `6549a50`, `2b6e335`, `fe327d9`) y se **eliminó a propósito** el 2026-08-14 (`c3a5573`: "Quita por completo el resource server JWT… Quita `dependencies=_WRITE` de los 16 endpoints de escritura") | `fastapi_app.py:34-35`, `tests/unit/test_routes.py::TestApiAbierta` |
| Control de acceso declarado | "queda a cargo de la capa de red / gateway que exponga este servicio" | Comentario en `fastapi_app.py`. **No hay evidencia de ese gateway** → Pendiente de validación |
| CORS | `*` (cualquier origen) | `fastapi_app.py:36-41` |
| Roles en el modelo de datos | **No existen** (no hay tablas de usuarios ni de roles) | DDL |
| Auditoría de operaciones | Parcial: `log_extraccion` registra **qué** ETL corrió y su resultado, pero **no quién** lo lanzó. `revistas_logs` registra los cambios de campo solo del Portal ISSN | `postgresql_adapter.py:856-890` |
| Gestión de usuarios / ciclo de vida de cuentas / recuperación de acceso | No aplica en la API (no hay cuentas). Puede existir en Metri-K-app o en el gateway: **Pendiente** | — |
| Variables JWT residuales | `.env` local contiene `JWT_SECRET_KEY` y `JWT_ALGORITHM` (solo se leyeron los nombres), pero ningún código los lee | grep `jwt` sin resultados en `adapters/`, `domain/`, `config/` |

## 2. Matriz de permisos

Roles: **Anónimo** = cualquier cliente con alcance de red a la API. Los otros roles son *propuestos* (no existen) para que la institución decida.

| Rol \ Acción | Consultar revistas y catálogos (GET) | Exportar Excel | Proyectar CSV | Lanzar ETL por archivo | Lanzar ETL por API/scraping | Ver logs SSE / historial | Scripts y BD |
|---|---|---|---|---|---|---|---|
| Anónimo (estado actual) | Permitido | Permitido | Permitido | **Permitido** | **Permitido** | **Permitido** | Denegado (requiere acceso al servidor y al `.env`) |
| Usuario de consulta (propuesto) | Pendiente de validar | Pendiente de validar | Pendiente de validar | Denegado (recomendado) | Denegado (recomendado) | Denegado (recomendado) | Denegado |
| Operador del módulo (propuesto) | Pendiente de validar | Pendiente de validar | Pendiente de validar | Pendiente de validar | Pendiente de validar | Pendiente de validar | Denegado |
| Administrador técnico (propuesto) | Pendiente de validar | Pendiente de validar | Pendiente de validar | Pendiente de validar | Pendiente de validar | Pendiente de validar | Condicional (custodia de `.env` y credenciales de BD) |

Sustento de la fila "Anónimo": ninguna de las 39 rutas declara dependencias de seguridad (prueba `test_ninguna_ruta_tiene_dependencias_de_permiso`, que pasó el 2026-10-28).

**Impacto de la apertura de escritura** (si la API es alcanzable por usuarios no autorizados): subir archivos que sobrescriben métricas (upsert) → **integridad de los datos**; lanzar scrapers masivos → carga sobre los sitios de terceros (riesgo de bloqueo de la IP institucional) y sobre la BD; `GET /etl/logs` expone todo el log de la aplicación, incluidas las trazas de error SQL. Ver R-02 y R-20.

## 3. Acceso a la base de datos

| Recurso | Credencial | Variable | Permisos mínimos recomendados | Estado |
|---|---|---|---|---|
| PostgreSQL (aplicación) | Usuario y contraseña dentro del DSN | `DATABASE_URL` | Lectura y escritura en las tablas del esquema; **no** DDL en producción (el DDL lo aplica un administrador con otro usuario) | Se desconoce qué usuario usa hoy. Un `.env` histórico usaba el usuario `postgres` (superusuario) — **Pendiente de validar** |

## 4. Credenciales y secretos

| Recurso | Tipo | Variable | Almacenamiento autorizado | Custodio | Solicitud | Rotación | Revocación |
|---|---|---|---|---|---|---|---|
| Base de datos | Usuario/contraseña (DSN) | `DATABASE_URL` | Hoy: archivo `.env` en el host. Recomendado: gestor de secretos institucional | Pendiente | Pendiente | Pendiente | `ALTER ROLE ... PASSWORD` / `DROP ROLE` |
| Elsevier Scopus API | API key (cabecera `X-ELS-APIKey`) | `SCOPUS_API_KEY` | ídem | Pendiente (normalmente la biblioteca, que gestiona el contrato con Elsevier) | Portal de desarrolladores de Elsevier con la cuenta institucional | Pendiente | Desde el portal de Elsevier |
| Afiliaciones Scopus | Identificadores (no secretos) | `SCOPUS_AFFILIATION_IDS` | `.env` | — | — | — | — |
| OpenAlex | API key (query param, opcional) | `OPENALEX_API_KEY` | ídem | Pendiente | openalex.org | Pendiente | openalex.org |
| JWT (residual) | Secreto simétrico | `JWT_SECRET_KEY` | — | — | — | — | Eliminarlo del `.env` (sin uso) |

### Secretos expuestos en el repositorio (H-01) — **P0**

- **Verificado:** el archivo `.env` estuvo **versionado** en 6 commits entre el 2026-04-16 y el 2026-05-08 (`51a34dc`, `c6455fa`, `99b5a18`, `9c601d8`, `2fd8cd5`, `b568de3`) y se retiró en `7b163fa` (2026-05-22). Esos commits forman parte del historial de `origin/main` y de otras ramas remotas de GitHub.
- Variables afectadas (solo se revisó la forma de los valores, **sin reproducirlos**): `DATABASE_URL` (DSN con contraseña; en las versiones revisadas apuntaba a `localhost`, una de ellas con el usuario `postgres`), `SCOPUS_API_KEY` (32 caracteres, el formato de una key de Elsevier) y `OPENALEX_API_KEY` (22 caracteres). No son los valores de ejemplo. También aparecen `ROR_ID` y `OA_INSTITUTION_ID` (no secretos).
- Hoy `.env` está en `.gitignore` y no está versionado, pero **sigue en el historial**.
- **Acciones recomendadas** (no ejecutadas: requieren autorización): 1) **rotar** la key de Scopus, la de OpenAlex y la contraseña de BD (dar por comprometidas las actuales si el repositorio es o fue público, o si tuvo colaboradores externos); 2) confirmar la visibilidad del repositorio; 3) decidir si se reescribe el historial (`git filter-repo`) — es disruptivo para todos los clones; la rotación es lo prioritario; 4) activar *secret scanning* en GitHub.

## 5. Procedimientos de acceso inexistentes

No existe un procedimiento institucional de solicitud, asignación o revocación de acceso a la API, al servidor ni a la BD (**Pendiente**). Ver la matriz de pendientes en [17](17_hallazgos_y_plan_mejora.md#3-matriz-de-pendientes-para-el-responsable-del-servicio).
