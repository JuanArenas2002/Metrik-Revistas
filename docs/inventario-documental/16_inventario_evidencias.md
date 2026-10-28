# 16. Inventario de evidencias

## 1. Alcance real de la inspección

| Elemento | Valor |
|---|---|
| Fecha | 2026-10-28 |
| Repositorio | `C:\Users\juan.arenas1\Desktop\modulo_revistas\Metrik-Revistas` · remoto `origin` = `https://github.com/JuanArenas2002/Metrik-Revistas.git` |
| Rama / commit | `produccion` @ `aceca08aec91dfdec62605e9b5311dad22e9e82b` ("fix: restaura conversion de APC no-USD, acotada a un timeout de 3s") |
| Estado de la copia | **Con cambios sin commitear** en 4 archivos + 1 nuevo (ver [12 §1](12_ambientes_infraestructura.md#1-ambientes)). Se documentó lo que hay **en disco** (copia de trabajo) |
| Código inspeccionado | 9.771 líneas de Python propias (excluidos `venv/` y `venv-314-old/`), 7 scripts SQL, 8 documentos Markdown, configuración |
| Fuera de alcance | BD real (no hubo conexión) · servidores · APIs externas (sin llamadas) · contenido de `.env` (solo nombres de variables) · `Metrik-Revistas.zip` (115 MB, no abierto) · repositorio de Metri-K-app (solo grep de las llamadas a esta API) |
| Operaciones de escritura | Solo se crearon los archivos bajo `docs/inventario-documental/` y un script auxiliar en el scratchpad de la sesión (fuera del repositorio). **No se modificó código, configuración, documentación existente ni datos** |

## 2. Comandos de verificación usados (reproducibles, no destructivos)

| Verificación | Comando | Resultado |
|---|---|---|
| Rutas de la API | `python -c "from adapters.inbound.api.fastapi_app import app; print(app.openapi()['paths'].keys())"` con `DATABASE_URL` vacío (el pool solo se crea en el *startup*) | 39 operaciones |
| Variables leídas por el código | `grep -rhoE "(getenv\|environ...)" adapters domain config scripts main.py` | 6 variables ([12 §2](12_ambientes_infraestructura.md#2-componentes-de-ejecución)) |
| Tablas del DDL | Parser del DDL (script en el scratchpad de la sesión, fuera del repo) | 29 tablas → [09](09_diccionario_datos.md) |
| Divergencia DDL/código | Comparación manual de los `INSERT`/`SELECT` de `postgresql_adapter.py` con el DDL | D1–D4 |
| Secretos en el historial | `git log --all -- .env` + clasificación por longitud o patrón **sin imprimir los valores** | H-01 |
| Autores | `git log --format=%an \| sort \| uniq -c` | [15 §2](15_responsables_contactos.md#2-personas-con-conocimiento-del-código-evidencia-de-git) |
| Documentación vs. código | grep de las rutas citadas en `*.md` frente al OpenAPI | [05 §1](05_inventario_recursos_documentales.md#1-documentación-existente-en-el-repositorio) |

## 3. Ejecución de pruebas

```text
DATABASE_URL= venv/Scripts/python.exe -m unittest discover -s tests/unit -t .
Ran 32 tests in 0.037s — OK
```

Las 6 funciones de prueba estilo pytest (`test_apc_resolver.py`: 5; `test_ods_parse.py`: 1) **no se ejecutaron** porque `pytest` no está instalado ni declarado. No se instaló para no modificar el entorno.

## 4. Tabla de trazabilidad

| ID | Hallazgo o componente | Evidencia | Documento | Estado |
|---|---|---|---|---|
| PS-01…10 | Servicios | routers, use cases, scripts | [02](02_inventario_productos_servicios.md) | Verificado (funcional) / Pendiente (responsables, frecuencias) |
| PO-01…16 | Procedimientos | Código + README | [04](04_procedimientos_operativos.md) | Inferido del código, sin ensayar |
| API (39) | Endpoints | OpenAPI generado | [10](10_inventario_apis_integraciones.md) | Verificado |
| EXT-01…09 | Integraciones | `external_sources/*.py`, `apc_resolver.py` | [10 §3](10_inventario_apis_integraciones.md#3-integraciones-externas) | Verificado (código); SLA y contactos pendientes |
| BD (29 + 2 tablas) | Esquema | `scripts/*.sql`, `cargar_qs_asjc.py` | [08](08_bases_datos.md), [09](09_diccionario_datos.md) | Verificado contra el DDL; pendiente contra la BD real |
| H-01 / R-01 | Secretos en el historial de git | `git log --all -- .env` (6 commits) | [11 §4](11_roles_permisos_accesos.md#secretos-expuestos-en-el-repositorio-h-01--p0) | Verificado |
| H-02 / R-02 | API sin autenticación | `fastapi_app.py`, `c3a5573`, `test_routes.py` | [11](11_roles_permisos_accesos.md) | Verificado (código); exposición pendiente |
| H-03 / R-03 | DDL incompleto | `postgresql_adapter.py:456`, `:745`, `:972` vs. `crear_tablas.sql` | [08 §3](08_bases_datos.md#3-divergencias-entre-ddl-y-código) | Verificado |
| H-04 / R-04 | Sin respaldo | Ausencia en el repositorio | [08](08_bases_datos.md), [12](12_ambientes_infraestructura.md) | No encontrado |
| H-05 / R-21 | JSON QS/ASJC no versionado | `git ls-files` + `.gitignore` | [05 §2](05_inventario_recursos_documentales.md#2-configuración-scripts-y-datos-de-apoyo) | Verificado |
| H-06 / R-05 | Cambios sin commitear en `produccion` | `git status` | [12](12_ambientes_infraestructura.md) | Verificado |
| H-07 / R-10 | `revista_asjc` no se mantiene | Docstring de `_resolver_clasificacion_qs` | [04 PO-04](04_procedimientos_operativos.md#po-04--carga-de-scopus-source-list-xlsx-y-refresco-asjc) | Verificado |
| H-08 | "Actualizar" del Portal ISSN no actualiza | `EtlIssnPortalActualizarUseCase` + `listar_issns_sin_portal` | [10 §2.4](10_inventario_apis_integraciones.md#24-etl) | Verificado |
| H-09 / R-11 | Años fijos | `ProyectarCuartilesUseCase`, `EtlScimagoUseCase.ANIOS` | [02 PS-04](02_inventario_productos_servicios.md#ps-04--proyección-de-cuartiles) | Verificado |
| H-12 / R-12 | Documentación desactualizada | grep de las rutas en `*.md` | [05](05_inventario_recursos_documentales.md) | Verificado |
| H-13 / R-13 | Pruebas pytest no ejecutables, sin CI | `requirements.txt`, `.github/` | [06](06_inventario_tecnologico.md) | Verificado |
| R-16 | Dependencia de una persona | CODEOWNERS, remoto en una cuenta personal | [15](15_responsables_contactos.md) | Verificado (configuración); organización pendiente |
| Consumidor | Metri-K-app | `src/services/etlRevistasService.ts`, `api.ts` | [10 §4](10_inventario_apis_integraciones.md#4-consumidores-conocidos) | Verificado localmente |

## 5. Control de calidad realizado

| Comprobación | Resultado |
|---|---|
| Las rutas de archivos citadas existen | Verificado con un script (ver el resumen de la entrega) |
| Los endpoints coinciden con el código | Sí: listados desde `app.openapi()` |
| Modelos vs. migraciones | No hay ORM; se contrastó el DDL con el SQL del adaptador (D1–D4) |
| Los diagramas reflejan la implementación | El E-R muestra solo las FK del DDL; las asociaciones por ISSN, punteadas y rotuladas |
| No hay secretos en la documentación | Verificado con grep de patrones (DSN con contraseña, keys largas) sobre `docs/inventario-documental/` |
| Afirmaciones no verificadas marcadas | Sí: "Inferido" o "Pendiente" |
| Componentes funcionales sin alterar | `git status` muestra solo el directorio nuevo `docs/` además de los cambios previos del desarrollador |
