# 17. Hallazgos y plan de mejora

> Ninguna acción se implementó (alcance de auditoría). Los responsables son **sugerencias**.

## 1. Matriz priorizada de brechas

| ID | Descripción | Evidencia | Impacto | Prio. | Acción recomendada | Depende de | Responsable sugerido | Criterio de aceptación | Estado |
|---|---|---|---|---|---|---|---|---|---|
| H-01 | Credenciales reales (Scopus, OpenAlex, BD) en el historial de git publicado en GitHub | [11 §4](11_roles_permisos_accesos.md#secretos-expuestos-en-el-repositorio-h-01--p0) | Uso no autorizado de cuotas o de la BD | **P0** | Rotar las 3 credenciales; confirmar la visibilidad del repositorio; secret scanning; valorar `git filter-repo` | P-03, P-04 | Administrador técnico + custodio de Elsevier | Las keys antiguas responden 401; secret scanning activo sin alertas abiertas | Abierto |
| H-02 | La API permite escribir sin autenticación; el gateway que la protegería no está documentado | `fastapi_app.py`, `c3a5573` | Integridad de los datos, abuso de scraping | **P0** (condicional) | Documentar la topología de red. Si la API es alcanzable fuera del servidor del frontend: restablecer el guard de escritura | P-01, P-02 | Responsable técnico + Seguridad TI | Un documento de red muestra que solo el frontend o gateway llega a la API, **o** los `POST/PATCH /etl/*` devuelven 401 sin credencial | Abierto |
| H-03 | El DDL no reproduce el esquema que usa el código (D1–D4) | [08 §3](08_bases_datos.md#3-divergencias-entre-ddl-y-código) | No se puede reconstruir la BD | P1 | `pg_dump --schema-only` de producción; script de migración versionado; herramienta de migraciones | P-05 | Desarrollador + DBA | Una BD creada solo con los scripts pasa un *smoke test* de todos los ETL y de `GET /revistas/{issn}` | Abierto |
| H-04 | No hay respaldo ni restauración verificables | [08 §1](08_bases_datos.md#1-ficha-de-la-base-de-datos) | Pérdida de datos históricos | P1 | Política de backup (frecuencia, retención, ubicación) + simulacro de restauración | P-06 | DBA / Infraestructura | Acta de una restauración exitosa en ambiente de pruebas | Abierto |
| H-05 | `scripts/data/asjc_qs_classifications.json` no está versionado | `.gitignore` (`*.json`) | Un clon limpio no puede cargar el catálogo QS | P1 | Versionarlo con una excepción en `.gitignore` | — | Desarrollador | `git ls-files` lo lista | Abierto |
| H-06 | La rama `produccion` tiene cambios sin commitear; no hay pipeline ni tags | `git status` | Versión productiva desconocida | P1 | Commitear o descartar los cambios; desplegar solo desde tags; registrar la versión desplegada | P-07 | Desarrollador | El commit desplegado se puede identificar | Abierto |
| H-07 | No hay responsables, custodios ni suplentes; repositorio bajo una cuenta personal | [15](15_responsables_contactos.md) | Discontinuidad | P1 | Designar responsables funcional y técnico, custodio y suplente; mover el repositorio a una organización institucional; CODEOWNERS con ≥ 2 personas | — | Dirección del área | Matriz de responsables aprobada | Abierto |
| H-08 | `PATCH /etl/issn-portal/actualizar` no refresca los registros existentes | [10 §2.4](10_inventario_apis_integraciones.md#24-etl) | Datos del Portal ISSN desactualizados | P2 | Usar una consulta que devuelva los ISSN existentes, o documentar que no existe la actualización | — | Desarrollador | Una prueba unitaria demuestra que procesa los existentes | Abierto |
| H-09 | Años fijos (2026/2025, 2018–2025) | `lectura.py`, `etl.py` | Resultados incorrectos desde 2027 | P2 | Parametrizar o derivar del año actual | — | Desarrollador | La prueba de proyección pasa con un año inyectado | Abierto |
| H-10 | `revista_asjc` solo se actualiza con un script manual | PO-04 | Filtro QS incompleto | P2 | Incluir el llenado de `revista_asjc` en el ETL de Scopus Excel | — | Desarrollador | Tras subir el Excel, una revista nueva aparece con `?qs_broad=` | Abierto |
| H-11 | Errores 500 devuelven el texto de la excepción; el SSE expone todo el log | R-09, R-20 | Divulgación de información | P2 | Mensajes genéricos; filtrar el SSE a loggers de ETL | H-02 | Desarrollador | Ningún `detail=str(err)` en los routers | Abierto |
| H-12 | 5 documentos desactualizados o contradictorios (DOC-03…07) | [05 §1](05_inventario_recursos_documentales.md#1-documentación-existente-en-el-repositorio) | Integraciones erróneas | P2 | Marcarlos como obsoletos o eliminarlos; corregir los errores del README (scimago-scraper síncrono, `ROR_ID`, `OPENALEX_API_KEY`, tabla Publindex) | Aprobación del responsable | Desarrollador | Ninguna ruta documentada falta en el OpenAPI | Abierto |
| H-13 | Pruebas pytest no ejecutables; sin CI ni pruebas de integración | [16 §3](16_inventario_evidencias.md#3-ejecución-de-pruebas) | Regresiones | P2 | Declarar `pytest`; workflow de CI; pruebas de integración con BD efímera | H-03 | Desarrollador | El CI ejecuta 38 o más pruebas en cada PR | Abierto |
| H-14 | Sin monitoreo, health check real ni logs persistentes | R-17 | Incidentes sin diagnóstico | P2 | `/health` con `SELECT 1`; captura y retención de stdout; alerta por ETL con 0 registros | P-01 | Infraestructura | Se recibe una alerta ante una caída simulada | Abierto |
| H-15 | ETL en memoria: sin registro de inicio, se pierde al reiniciar; sin bloqueo de concurrencia | R-07 | Cargas parciales silenciosas | P2 | Registrar `inicio` en `log_extraccion`; bloqueo simple por fuente | — | Desarrollador | Un ETL interrumpido queda visible como "en curso / abortado" | Abierto |
| H-16 | Uploads sin validación de encabezados ni límite de tamaño | R-14 | Carga errónea sin aviso | P2 | Validar las columnas obligatorias → 400 | — | Desarrollador | Un archivo equivocado devuelve 400 | Abierto |
| H-17 | Datos de contacto personales sin valoración de protección de datos | R-15 | Cumplimiento (Ley 1581) | P2 | Valoración por el oficial de datos; minimización | — | Oficial de protección de datos | Concepto emitido | Abierto |
| H-18 | Código y artefactos muertos (`revis.zip`, `publindex_homologadas_scraper.py`, `PostgreSQLJournalRepository`, `application/`, `adapters/inbound/cli/`, scripts de depuración en la raíz, `logs/issn_no_encontrados.log`, `venv-314-old/`) | [05 §2](05_inventario_recursos_documentales.md#2-configuración-scripts-y-datos-de-apoyo) | Confusión al mantener | P3 | Eliminar tras confirmar que no se usan | — | Desarrollador | Ninguna referencia rota; las pruebas siguen en verde | Abierto |
| H-19 | `.env.example` incompleto (`SCOPUS_AFFILIATION_IDS`, `DB_POOL_*`) y con variables que no se usan (`APP_ENV`, `LOG_LEVEL`); `JWT_*` residuales en `.env` | CFG-01, CFG-02 | Configuración errónea | P3 | Alinear con las 6 variables reales | — | Desarrollador | El `.env.example` coincide con el grep de `getenv` | Abierto |
| H-20 | `@app.on_event` obsoleto; `psycopg2-binary` en producción | [06](06_inventario_tecnologico.md) | Deuda técnica | P3 | Migrar a `lifespan`; evaluar `psycopg2` compilado o psycopg 3 | — | Desarrollador | Sin warnings de obsolescencia | Abierto |

## 2. Brechas documentales

| Documento faltante | Prioridad | Insumo necesario |
|---|---|---|
| Procedimiento de despliegue en producción | P1 | P-01, P-07 |
| Política y procedimiento de respaldo y restauración | P1 | P-06 |
| Matriz de responsables y escalamiento | P1 | P-08 |
| Calendario de actualización de fuentes (SCImago, Scopus, Publindex) | P2 | P-09 |
| Manual de usuario final (filtros, ficha, exportación) | P3 | Metri-K-app |
| Registro formal de decisiones (ADR): API abierta, ETL en proceso, scraping | P3 | Desarrolladores |

## 3. Matriz de pendientes para el responsable del servicio

| ID | Información requerida | Para qué | Documento afectado | Dirigido a |
|---|---|---|---|---|
| P-01 | URL, servidor, SO, puerto, proceso supervisor y número de workers de producción | Ambientes, continuidad | [12](12_ambientes_infraestructura.md) | Infraestructura / Responsable técnico |
| P-02 | ¿La API es accesible desde fuera del servidor del frontend? ¿Hay gateway o proxy y qué controla? | Severidad de H-02 | [11](11_roles_permisos_accesos.md) | Infraestructura / Seguridad TI |
| P-03 | Visibilidad del repositorio GitHub (pública o privada) y su historial de visibilidad; colaboradores con acceso | Severidad de H-01 | [11 §4](11_roles_permisos_accesos.md#4-credenciales-y-secretos) | Propietario del repositorio |
| P-04 | Custodio de la API key de Scopus y del contrato con Elsevier; cuotas | Rotación, continuidad | [11](11_roles_permisos_accesos.md), [15](15_responsables_contactos.md) | Biblioteca |
| P-05 | Esquema real de la BD productiva (`pg_dump --schema-only`) y versión de PostgreSQL | H-03, diccionario | [08](08_bases_datos.md), [09](09_diccionario_datos.md) | DBA |
| P-06 | ¿Existe respaldo? Frecuencia, retención, ubicación, última restauración probada | H-04 | [08](08_bases_datos.md) | DBA / Infraestructura |
| P-07 | ¿Desde qué rama o commit se despliega? ¿Quién despliega? | H-06 | [12](12_ambientes_infraestructura.md) | Responsable técnico |
| P-08 | Responsables funcional y técnico, suplentes, operador de ETL | H-07 | [15](15_responsables_contactos.md) | Dirección del área |
| P-09 | Frecuencia real con la que se ejecuta cada ETL y quién lo hace | Procedimientos | [04](04_procedimientos_operativos.md) | Operador |
| P-10 | Usuarios reales de la aplicación (perfiles, cantidad) | Productos | [02](02_inventario_productos_servicios.md) | Responsable funcional |
| P-11 | Dónde se guardan los archivos fuente descargados (SCImago, Scopus, Latindex, DOAJ) | Evidencias, recuperación | [05 §5](05_inventario_recursos_documentales.md#5-ubicaciones-externas) | Operador |
| P-12 | Confirmación de las identidades de git (¿cuántas personas?) | Transferencia de conocimiento | [15 §2](15_responsables_contactos.md#2-personas-con-conocimiento-del-código-evidencia-de-git) | Desarrolladores |
| P-13 | Uso real de `POST /etl/scopus` (API) y `PATCH .../actualizar`; ¿se pueden retirar? | Simplificación | [10](10_inventario_apis_integraciones.md) | Operador |
| P-14 | Valoración del tratamiento de datos de contacto (Ley 1581) | H-17 | [14](14_riesgos_controles_continuidad.md) | Oficial de datos |
