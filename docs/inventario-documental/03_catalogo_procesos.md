# 03. Catálogo de procesos

> Mapa proceso → servicio → procedimiento. Tipo: **H** = intervención humana desde la interfaz o Swagger; **T** = requiere intervención técnica (consola, `.env`, BD); **A** = automático, disparado por un endpoint. **No existe ninguna tarea programada** (no hay cron, scheduler ni workflow de CI en el repositorio; `EJEMPLOS_INTEGRACION.md` *propone* APScheduler, pero no está implementado).

| Código | Proceso | Servicio | Tipo | Disparador | Procedimiento |
|---|---|---|---|---|---|
| PR-01 | Puesta en marcha del servicio | Todos | T | Manual (`uvicorn`) | [PO-01](04_procedimientos_operativos.md#po-01--instalación-y-arranque-del-servicio) |
| PR-02 | Inicialización y evolución del esquema | Todos | T | Manual (`psql`, scripts) | [PO-02](04_procedimientos_operativos.md#po-02--inicialización-del-esquema-de-base-de-datos) |
| PR-03 | Actualización anual de métricas SCImago | PS-06 | H + A | `POST /etl/scimago-excel` | [PO-03](04_procedimientos_operativos.md#po-03--carga-de-métricas-scimago-csv-anual) |
| PR-04 | Actualización de la Scopus Source List + clasificación ASJC | PS-06, PS-09 | H + A + T | `POST /etl/scopus-excel` + `cargar_qs_asjc.py` | [PO-04](04_procedimientos_operativos.md#po-04--carga-de-scopus-source-list-xlsx-y-refresco-asjc) |
| PR-05 | Carga de Latindex (archivo) | PS-06 | H + A | `POST /etl/latindex-excel` | [PO-05](04_procedimientos_operativos.md#po-05--carga-de-latindex-xlsx) |
| PR-06 | Carga de DOAJ (archivo) | PS-06 | H + A | `POST /etl/doaj-excel` | [PO-06](04_procedimientos_operativos.md#po-06--carga-de-doaj-csv) |
| PR-07 | Extracción OpenAlex | PS-07 | H/T + A | `POST /etl/openalex`, `PATCH /etl/openalex/actualizar`, `python main.py` | [PO-07](04_procedimientos_operativos.md#po-07--extracción-openalex) |
| PR-08 | Extracción Scopus API por afiliación | PS-07 | H + A | `POST /etl/scopus` | [PO-08](04_procedimientos_operativos.md#po-08--extracción-scopus-api) |
| PR-09 | Enriquecimiento Latindex (por ISSN y catálogo) | PS-07 | H + A | `POST /etl/latindex`, `POST /etl/latindex-catalogo` | [PO-09](04_procedimientos_operativos.md#po-09--enriquecimiento-latindex) |
| PR-10 | Enriquecimiento Portal ISSN | PS-07 | H + A | `POST /etl/issn-portal` | [PO-10](04_procedimientos_operativos.md#po-10--enriquecimiento-portal-issn) |
| PR-11 | Consulta puntual SCImago por ISSN | PS-07 | H + A | `POST /etl/scimago-scraper` | [PO-11](04_procedimientos_operativos.md#po-11--scraping-scimago-por-issn) |
| PR-12 | Actualización de la clasificación Publindex (por convocatoria) | PS-07, PS-05 | H + A | `POST /etl/publindex/scrape` | [PO-12](04_procedimientos_operativos.md#po-12--actualización-publindex-clasificadas) |
| PR-13 | Actualización de homologadas Publindex | PS-07, PS-05 | H + A | `POST /etl/publindex/homologadas` | [PO-13](04_procedimientos_operativos.md#po-13--actualización-publindex-homologadas) |
| PR-14 | Seguimiento y verificación de ETL | PS-08 | H | `GET /etl/logs`, `GET /etl/historial` | [PO-14](04_procedimientos_operativos.md#po-14--seguimiento-y-verificación-de-una-ejecución-etl) |
| PR-15 | Mantenimiento de APC e índices | PS-10 | T | Scripts | [PO-15](04_procedimientos_operativos.md#po-15--mantenimiento-técnico-apc-e-índices) |
| PR-16 | Recuperación ante fallos | Todos | T | Incidente | [PO-16](04_procedimientos_operativos.md#po-16--recuperación-ante-fallos-propuesto-no-probado) |
| PR-17 | Consulta, filtrado, ficha, exportación y proyección | PS-01 a PS-05 | H (usuario final) | Interfaz Metri-K-app | No requiere procedimiento operativo: es autoservicio. Las reglas están en [02](02_inventario_productos_servicios.md) |

## Dependencias entre procesos

```text
PR-02 (esquema) ─┬─> PR-03 SCImago ──────────────┬─> PR-09 Latindex por ISSN (usa ISSN de SCImago)
                 ├─> PR-04 Scopus XLSX ─> PS-09 ──┤
                 ├─> PR-05/06 Latindex/DOAJ ─────┼─> PR-10 Portal ISSN (usa ISSN de todas las fuentes)
                 ├─> PR-07/08 OpenAlex/Scopus API┘
                 └─> PR-12/13 Publindex
PR-03 es la base de PS-01 (sin SCImago no hay universo que filtrar).
```

Orden recomendado para un poblamiento inicial (inferido de las dependencias de datos; **no hay un procedimiento oficial**): PR-02 → PR-03 (todos los años) → PR-04 → PR-05 → PR-06 → PR-07 → PR-12 → PR-13 → PR-09 → PR-10.
