# 01. Resumen ejecutivo

**Servicio:** Metrik-Revistas — "Módulo de extracción y gestión de revistas - USB" (API FastAPI v2.0.0).
**Fecha del levantamiento:** 2026-10-28 · **Commit:** `aceca08` (rama `produccion`, con cambios locales sin commitear).

## Qué es

Una API REST en Python que **consolida en PostgreSQL información de revistas científicas de 7 fuentes** (SCImago, Scopus, OpenAlex, Latindex, DOAJ, Portal ISSN y Publindex de Minciencias) y la ofrece para buscar, filtrar, revisar fichas, exportar y proyectar cuartiles. La consume el frontend **Metri-K-app**. Las fuentes se cargan mediante 13 procesos ETL que se disparan a mano desde la API (subida de archivos, APIs y scraping); no hay tareas programadas.

## Resultados del levantamiento

| # | Tema | Resultado | Detalle |
|---|---|---|---|
| 1 | Alcance real | Código, DDL, documentación, pruebas e historial git del repositorio local. **Sin acceso** a la BD, los servidores ni las APIs externas | [16 §1](16_inventario_evidencias.md#1-alcance-real-de-la-inspección) |
| 2 | Productos y servicios | 10 servicios: 5 de consulta o informe, 2 de ETL, monitoreo, catálogo QS/ASJC y mantenimiento | [02](02_inventario_productos_servicios.md) |
| 3 | Procesos | 17 procesos y 16 procedimientos operativos reconstruidos (sin ensayar) | [03](03_catalogo_procesos.md), [04](04_procedimientos_operativos.md) |
| 4 | Tecnologías | Python 3.15, FastAPI 0.162, PostgreSQL (versión desconocida), psycopg2, pandas, Selenium, BeautifulSoup. Sin Docker, CI ni monitoreo | [06](06_inventario_tecnologico.md) |
| 5 | Base de datos | 1 BD PostgreSQL, 29 tablas en el DDL más 2 que solo usa el código; 17 FK; sin ORM ni herramienta de migraciones | [08](08_bases_datos.md), [09](09_diccionario_datos.md) |
| 6 | APIs | 39 endpoints (verificados) y 8 integraciones externas, 4 de ellas por scraping | [10](10_inventario_apis_integraciones.md) |
| 7 | Roles y permisos | **No hay autenticación ni roles**: se eliminaron a propósito el 2026-08-14 | [11](11_roles_permisos_accesos.md) |
| 8 | Recursos documentales | 8 documentos Markdown: 2 vigentes, 5 desactualizados o contradictorios, 1 registro histórico | [05](05_inventario_recursos_documentales.md) |
| 9 | Infraestructura | Solo desarrollo local verificable; **producción sin documentar** | [12](12_ambientes_infraestructura.md) |
| 10 | Riesgos | 22 riesgos: 2 P0, 6 P1, 11 P2, 3 P3 | [14](14_riesgos_controles_continuidad.md) |
| 11 | Brechas | 20 hallazgos con plan de acción; 6 documentos faltantes | [17](17_hallazgos_y_plan_mejora.md) |
| 12 | Pendientes institucionales | 14 solicitudes de información (P-01…P-14) | [17 §3](17_hallazgos_y_plan_mejora.md#3-matriz-de-pendientes-para-el-responsable-del-servicio) |

## Riesgos prioritarios

1. **P0 — Credenciales en el historial de git (H-01):** el `.env` con valores que parecen reales (key de Scopus, key de OpenAlex, DSN de la BD) estuvo versionado en 6 commits que están en GitHub. **Hay que rotarlas.**
2. **P0 condicional — Escritura abierta (H-02):** cualquiera que llegue a la API por red puede lanzar ETL y sobrescribir datos. El código delega la protección a un gateway del que no hay evidencia.
3. **P1 — No se puede reconstruir el servicio:** el DDL está incompleto (H-03), no hay respaldo verificable (H-04), el catálogo QS no está versionado (H-05) y no se sabe qué versión corre en producción (H-06).
4. **P1 — Dependencia de una sola persona:** un solo propietario del código, en un repositorio de cuenta personal, sin responsables designados (H-07).

## Qué se verificó, qué se infirió y qué falta confirmar

- **Verificado:** endpoints, reglas de negocio, integraciones (a nivel de código), esquema versionado, divergencias DDL/código, ausencia de autenticación, secretos en el historial (sin ver los valores), resultado de las pruebas (32 OK).
- **Inferido:** usuarios objetivo; área responsable (Biblioteca/Investigación); que la BD real tiene el esquema corregido a mano; puerto 8002; número de personas detrás de las identidades de git.
- **Pendiente:** todo lo de producción, los responsables, los respaldos, las frecuencias y la visibilidad del repositorio.

**Estado del inventario:** *completo para lo que se puede verificar en el repositorio; incompleto institucionalmente* hasta que se respondan P-01 a P-14.
