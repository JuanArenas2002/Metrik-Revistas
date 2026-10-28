# Inventario documental — Servicio de revistas (Metrik-Revistas)

> ⚠ **Información restringida.** Los documentos [11](11_roles_permisos_accesos.md) y [14](14_riesgos_controles_continuidad.md) describen brechas de seguridad abiertas (H-01, H-02). Distribúyalos solo a los responsables técnicos y de seguridad. Este inventario **no contiene** valores de secretos, cadenas de conexión ni registros de datos.

| Campo | Valor |
|---|---|
| Servicio | Metrik-Revistas API v2.0.0 — consolidación, consulta y ETL de revistas científicas |
| Objetivo del inventario | Base de conocimiento para operar, mantener, auditar y transferir el servicio sin depender de sus desarrolladores |
| Alcance | Repositorio de código (código, DDL, scripts, documentación, pruebas, historial git). **No incluye:** BD real, servidores, APIs externas ni carpetas institucionales |
| Fecha | 2026-10-28 |
| Ubicación analizada | `Metrik-Revistas/` (copia local) · remoto `github.com/JuanArenas2002/Metrik-Revistas` |
| Versión | Rama `produccion`, commit `aceca08` + cambios locales sin commitear |
| Tecnologías | Python 3.15 · FastAPI · PostgreSQL · psycopg2 · pandas/openpyxl · requests/BeautifulSoup · Selenium |

Convención de estados: **Verificado** · **Inferido** · **Pendiente de validación** · **No encontrado** · **No aplica**.

## Catálogo de documentos

| # | Documento | Contenido |
|---|---|---|
| 01 | [Resumen ejecutivo](01_resumen_ejecutivo.md) | Hallazgos clave y estado |
| 02 | [Productos y servicios](02_inventario_productos_servicios.md) | PS-01…PS-10 |
| 03 | [Catálogo de procesos](03_catalogo_procesos.md) | PR-01…PR-17 y sus dependencias |
| 04 | [Procedimientos operativos](04_procedimientos_operativos.md) | PO-01…PO-16 paso a paso |
| 05 | [Recursos documentales](05_inventario_recursos_documentales.md) | Documentos, configuración, ubicaciones |
| 06 | [Inventario tecnológico](06_inventario_tecnologico.md) | Librerías, plataformas, versiones |
| 07 | [Arquitectura](07_arquitectura_sistema.md) | Capas, decisiones, desviaciones |
| 08 | [Bases de datos](08_bases_datos.md) | Ficha de la BD, scripts, divergencias, entidades |
| 09 | [Diccionario de datos](09_diccionario_datos.md) | 29 tablas, columna por columna (generado del DDL) |
| 10 | [APIs e integraciones](10_inventario_apis_integraciones.md) | 39 endpoints, 8 integraciones, consumidores |
| 11 | [Roles, permisos y accesos](11_roles_permisos_accesos.md) | ⚠ Matriz de permisos, credenciales |
| 12 | [Ambientes e infraestructura](12_ambientes_infraestructura.md) | Lo verificable y lo pendiente |
| 13 | [Procesos automatizados / ETL](13_procesos_automatizados_etl.md) | Ficha técnica de los 13 ETL + 4 scripts |
| 14 | [Riesgos y continuidad](14_riesgos_controles_continuidad.md) | ⚠ R-01…R-22, plan de continuidad |
| 15 | [Responsables y contactos](15_responsables_contactos.md) | Roles, proveedores, escalamiento |
| 16 | [Evidencias](16_inventario_evidencias.md) | Alcance, comandos, trazabilidad, control de calidad |
| 17 | [Hallazgos y plan de mejora](17_hallazgos_y_plan_mejora.md) | H-01…H-20, matriz de pendientes P-01…P-14 |
| — | [diagramas/arquitectura.mmd](diagramas/arquitectura.mmd) | Componentes e integraciones (Mermaid) |
| — | [diagramas/modelo_entidad_relacion.mmd](diagramas/modelo_entidad_relacion.mmd) | E-R: FK reales (sólidas) y asociaciones por ISSN (punteadas) |
| — | [diagramas/flujos_operativos.mmd](diagramas/flujos_operativos.mmd) | Flujos de carga, extracción y consulta |

Todos los documentos de la estructura solicitada tenían evidencia suficiente para crearse; ninguno se omitió por "no aplica". En los que la evidencia es mínima ([12](12_ambientes_infraestructura.md), [15](15_responsables_contactos.md)) el contenido es mayoritariamente *pendiente*, y así se indica.

## Catálogo de productos y servicios

PS-01 Búsqueda y filtrado · PS-02 Ficha por ISSN · PS-03 Exportación Excel · PS-04 Proyección de cuartiles · PS-05 Consulta Publindex · PS-06 Ingesta por archivo · PS-07 Extracción API/scraping · PS-08 Monitoreo ETL · PS-09 Catálogo QS/ASJC · PS-10 Mantenimiento técnico.

## Componentes críticos

`config/db_pool.py` (única vía a la BD) · `adapters/outbound/database/postgresql_adapter.py` (todo el SQL, 2.683 líneas) · `adapters/inbound/api/routers/revistas.py` (consulta principal) · `scripts/crear_tablas.sql` + migraciones · `scripts/cargar_qs_asjc.py` + `scripts/data/asjc_qs_classifications.json` · `.env` (secretos).

## Dependencias externas

OpenAlex · Elsevier Scopus · SCImago · Latindex · Portal ISSN · Minciencias Publindex · DOAJ (archivo) · Frankfurter (tasas de cambio) · Google Chrome en el host · GitHub.

## Riesgos prioritarios

R-01 secretos en el historial git (**P0**) · R-02 escritura sin autenticación (**P0** condicional) · R-03 esquema no reproducible · R-04 sin respaldo · R-05 versión productiva desconocida · R-16 dependencia de una persona · R-21 catálogo QS no versionado · R-22 credenciales sin custodio (todos P1).

## Información pendiente de validar

Ver la matriz [P-01…P-14](17_hallazgos_y_plan_mejora.md#3-matriz-de-pendientes-para-el-responsable-del-servicio): producción, gateway, visibilidad del repositorio, custodios, esquema real, respaldo, despliegue, responsables, frecuencias, usuarios, ubicación de los archivos fuente.

## Responsables conocidos

Ninguno verificado institucionalmente. Propietario del código en GitHub: `@JuanArenas2002` (CODEOWNERS). Ver [15](15_responsables_contactos.md).

## Cómo actualizar esta documentación

1. Con cada cambio que agregue o quite endpoints, tablas, variables o fuentes, actualice el documento afectado **en el mismo PR**.
2. Endpoints: genere la lista con `app.openapi()` ([16 §2](16_inventario_evidencias.md#2-comandos-de-verificación-usados-reproducibles-no-destructivos)) y compárela con [10](10_inventario_apis_integraciones.md).
3. Diccionario: se generó desde el DDL; si cambia el esquema, actualice primero el script SQL y luego regenere [09](09_diccionario_datos.md). Cuando exista el `pg_dump` productivo (P-05), conviene generarlo desde ese dump.
4. Cuando se responda un pendiente P-xx, cambie su estado en el documento afectado de *Pendiente* a *Verificado* indicando la fuente (acta, correo, ticket).
5. Revisión completa: cada vez que cambien los responsables, o como mínimo una vez al año.
6. No escriba aquí valores de secretos, DSN, tokens ni datos personales.
