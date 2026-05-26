# Arquitectura - Metrik-Revistas

> Documento sincronizado con la rama `refactor/arquitectura-hexagonal-uow`.
> Estado al 2026-05-25.

---

## 1. Qué es

Microservicio Python / FastAPI + PostgreSQL que centraliza datos de revistas
académicas desde 7 fuentes externas (OpenAlex, Scopus API, Scopus Excel,
SCImago CSV/scraper, Latindex web/Excel, DOAJ, Portal ISSN) y expone una API
REST de lectura más procesos ETL.

Casos de uso:

- Filtrar y consultar revistas por múltiples criterios cruzados (cuartil,
  open access, país, editorial, APC) más la cascada temática **QS Broad
  Faculty Area → QS Subject Area → ASJC Code**.
- Disparar y registrar procesos ETL para refrescar los datos desde las
  fuentes externas.
- Proyectar cuartiles 2026 a partir de SCImago 2025 sobre un CSV
  cargado por el usuario.

---

## 2. Arquitectura hexagonal

```text
┌────────────────────────────────────────────────────────────────────┐
│                        ADAPTERS INBOUND                            │
│  FastAPI (revistas, metadatos, proyeccion, etl)   │  CLI (main.py) │
└──────────────────────────────┬─────────────────────────────────────┘
                               │ Use cases del dominio
                               ▼
┌────────────────────────────────────────────────────────────────────┐
│                              DOMAIN                                │
│  entities    │  value_objects  │  services  │  use_cases           │
│                                                                    │
│  repositories (puertos)  ←─── implementados por adapters outbound  │
└──────────────────────────────┬─────────────────────────────────────┘
                               │ UnitOfWork (transaccion atomica)
                               ▼
┌────────────────────────────────────────────────────────────────────┐
│                        ADAPTERS OUTBOUND                           │
│  database/                       │  external_sources/              │
│   PostgreSQLAdapter              │   OpenAlexAdapter               │
│   PostgreSQLUnitOfWork           │   ScopusAdapter                 │
│                                  │   ScimagoAdapter                │
│                                  │   ScimagoScraperAdapter         │
│                                  │   ScopusExcelAdapter            │
│                                  │   LatindexAdapter               │
│                                  │   LatindexExcelAdapter          │
│                                  │   DoajAdapter                   │
│                                  │   ISSNPortalAdapter             │
└──────────────────────────────┬─────────────────────────────────────┘
                               ▼
                       PostgreSQL 17
```

El dominio no conoce psycopg2 ni FastAPI. Los puertos están en
`domain/repositories/` (interfaces ABC) y los adapters concretos los
implementan. Toda escritura va dentro de un `UnitOfWork`, que abre una
transacción y la confirma o revierte como bloque.

---

## 3. Estructura de archivos

```text
Metrik-Revistas/
├── main.py                              CLI entrypoint (ETL OpenAlex inicial)
├── adapters/
│   ├── inbound/
│   │   ├── api/
│   │   │   ├── fastapi_app.py           composition root + lifespan del pool
│   │   │   ├── dependencies.py          inyeccion de UoW + use cases
│   │   │   ├── schemas.py               pydantic responses
│   │   │   └── routers/
│   │   │       ├── revistas.py          /revistas, /revistas/{issn}, /revistas/filtrar
│   │   │       ├── metadatos.py         /paises, /tipos, /qs-broad, /qs-subject,
│   │   │       │                        /asjc, /cuartiles, ...
│   │   │       ├── proyeccion.py        /proyectar
│   │   │       └── etl.py               /etl/*
│   │   └── cli/                         (preparado, vacio)
│   └── outbound/
│       ├── database/
│       │   ├── postgresql_adapter.py    implementa todos los puertos
│       │   └── postgresql_unit_of_work.py
│       └── external_sources/            un adapter por fuente
├── domain/
│   ├── entities/                        Revista, LogExtraccion, CambioCampo
│   ├── value_objects/                   FiltrosRevista, IssnNormalizado
│   ├── services/                        IssnNormalizer, ApcResolver
│   ├── repositories/                    puertos (ABC)
│   └── use_cases/
│       ├── etl.py                       11 use cases ETL
│       └── lectura.py                   use cases de consulta
├── config/db_pool.py                    pool de conexiones psycopg2
├── scripts/
│   ├── crear_tablas.sql                 schema base
│   ├── indexes_filtrar.sql              indexes para /revistas/filtrar
│   ├── aplicar_indexes.py               aplica el SQL + ANALYZE opcional
│   ├── cargar_qs_asjc.py                catalogo QS/ASJC + tabla puente
│   └── data/asjc_qs_classifications.json
└── tests/unit/                          tests sin BD (UoW fake)
```

---

## 4. Modelo de datos

### Fuentes (tablas crudas, una por fuente)

- `openalex_records`, `scopus_records`, `scopus_excelmar`, `scimago_records`,
  `latindex_records`, `doaj_records`, `issn_portal_records`
- `scimago_anual` — métricas SCImago por año (cuartil, SJR, h-index, etc.)
- `scopus_coverage` — periodos de cobertura por revista en Scopus
- `revista_issn_index` — espejo de búsqueda por ISSNs para OpenAlex
- `fuente_cobertura` — fuentes alternativas de cobertura por ISSN
- `revistas_logs` — historial de cambios campo por campo
- `log_extraccion` — registro de cada corrida de ETL

### Catálogos para el filtro

- `pais` — normalización ISO de país.
- `scimago_areas` (27 áreas) + `scimago_revista_area` (M:N) — datos
  históricos. **Ya no se exponen como filtro**. Sustituidos por la
  cascada QS / ASJC.

### Catálogo QS / ASJC (cargado por `scripts/cargar_qs_asjc.py`)

```text
qs_broad_faculty_area (id, nombre)             5 filas
   │ N:M
qs_subject_broad (qs_subject_id, broad_id)    ~68 filas
   │
qs_subject_area (id, nombre)                  56 filas
   │ N:M
asjc_qs_subject (asjc_code, qs_subject_id)   385 filas
   │
asjc_classification (asjc_code, nombre)      333 filas
   │
revista_asjc (source_id, asjc_code)       ~105k filas
   │
scopus_excelmar.source_id ─ ligada por ISSN/eISSN a scimago_records
```

Las relaciones QS Subject↔Broad y ASJC↔QS Subject son **N:M** (un ASJC code
puede estar en varios QS Subjects, y un QS Subject en varios Broads).

---

## 5. API REST

| Método  | Endpoint                           | Propósito                                |
|---------|------------------------------------|------------------------------------------|
| GET     | `/`                                | Health check                             |
| GET     | `/revistas/filtrar`                | Filtro avanzado paginado                 |
| GET     | `/revistas/{issn}`                 | Revista por ISSN (+ métrica de un año)   |
| GET     | `/revistas?q=`                     | Buscar por nombre                        |
| GET     | `/paises`                          | Catálogo de países                       |
| GET     | `/tipos`                           | Tipos de publicación                     |
| GET     | `/qs-broad`                        | 5 QS Broad Faculty Areas                 |
| GET     | `/qs-subject?broad_id=`            | 56 QS Subject Areas (filtrable)          |
| GET     | `/asjc?qs_subject_id=`             | 333 códigos ASJC (filtrable)             |
| GET     | `/cuartiles`                       | Q1, Q2, Q3, Q4                           |
| GET     | `/frecuencias`                     | Frecuencias de publicación               |
| GET     | `/editoriales?q=&limit=`           | Autocomplete de editoriales              |
| POST    | `/proyectar`                       | Proyección de cuartiles 2026 (CSV)       |
| POST    | `/etl/*`                           | 11 disparadores de ETL                   |

### Parámetros de `GET /revistas/filtrar`

Todos opcionales, combinables. Separadores `;` para listas.

| Parámetro          | Tipo              | Notas                                                  |
|--------------------|-------------------|--------------------------------------------------------|
| `qs_broad`         | int list          | IDs de `qs_broad_faculty_area` (`1;3`)                 |
| `qs_subject`       | int list          | IDs de `qs_subject_area` (`5;12`) — cascada            |
| `asjc_code`        | str list (4 dig.) | Códigos ASJC (`1204;2216`) — nivel más fino            |
| `open_access`      | bool              | true / false                                           |
| `frecuencia`       | string            | exact-match case-insensitive                           |
| `tipo`             | string            | journal / book series / …                              |
| `cobertura_desde`  | int               | año                                                    |
| `cobertura_hasta`  | int               | año                                                    |
| `apc_min`          | int               | USD (OpenAlex)                                         |
| `apc_max`          | int               | USD                                                    |
| `pais`             | string            | exact-match case-insensitive                           |
| `cuartil`          | string list       | `Q1;Q2`  (sobre la métrica más reciente)               |
| `editorial`        | string            | substring case-insensitive                             |
| `limit`            | int               | <= 200, default 50                                     |
| `offset`           | int               | default 0                                              |

### Respuesta

```jsonc
{
  "total":   7058,   // total de revistas que cumplen los filtros
  "count":   3,      // tamaño de la página
  "limit":   3,
  "offset":  0,
  "revistas": [
    {
      "titulo": "…",
      "issn_print": "…",
      "eissn": "…",
      "tipo": "journal",
      "areas_tematicas": ["Arts and Humanities", "Social Sciences"],
      "open_access": true,
      "open_access_efectivo": true,
      "pais": "Norway",
      "editorial": "…",
      "cobertura_periodos": [{"inicio": 2016, "fin": 2017}, …],
      "ultima_metrica": {"sjr": 0.101, "anio": 2025, "cuartil": "Q4"},
      "apc_openalex": null,
      "apc_doaj": null,
      "apc_display": null
    }
  ]
}
```

---

## 6. Cascada del filtro QS / ASJC

La cascada tiene 3 niveles de granularidad creciente. El frontend la
expone como un menú dependiente; el backend acepta los 3 niveles y los
combina con AND si llegaran a venir juntos.

```text
qs_broad=1                            (Arts and Humanities)
   │   ├── qs_subject ∈ {QS subjects que pertenecen al broad}
   │   │       │
   │   │       └── asjc_code ∈ {codes asociados a ese QS subject}
   │   │
   │   └── revista_asjc → scopus_excelmar.source_id
   ▼
scopus_excelmar (issn / eissn)
   │
   ▼
scimago_records (issn_print / eissn)  ← motor base del filtro
```

Tres parámetros independientes:

- `qs_broad=1;3` — filtra por una o varias QS Broad Faculty Areas
  (granularidad gruesa).
- `qs_subject=5;12` — filtra por una o varias QS Subject Areas. Es
  N:M con QS Broad, así que un mismo QS Subject puede aparecer bajo
  varias Broads (ej. "Environmental Sciences" pertenece a 4 Broads).
- `asjc_code=1204;2216` — filtra por códigos ASJC de 4 dígitos. Nivel
  más fino, mapea directo a la clasificación oficial de Scopus.

Implementación SQL: cada nivel se traduce a un `EXISTS (…)` dentro del
`WHERE` del CTE `pagina`. No interfiere con el ordenamiento ni con
otros filtros.

---

## 7. ETLs

| Use case                          | Fuente            | Cobertura                          |
|-----------------------------------|-------------------|------------------------------------|
| `EtlOpenAlexUseCase`              | OpenAlex API      | Inicial — solo nuevas (por ISSN)   |
| `EtlOpenAlexActualizarUseCase`    | OpenAlex API      | Refresca existentes + agrega       |
| `EtlScopusUseCase`                | Scopus API        | Por affiliation_id                 |
| `EtlScopusExcelUseCase`           | Excel Scopus      | Carga masiva del listado oficial   |
| `EtlScimagoUseCase`               | CSV SCImago       | Por año (2018–2025)                |
| `EtlScimagoScraperUseCase`        | scimagojr.com     | Scraping puntual por ISSN          |
| `EtlLatindexUseCase`              | Latindex web      | Solo ISSNs faltantes               |
| `EtlLatindexExcelUseCase`         | Excel Latindex    | Carga masiva                       |
| `EtlIssnPortalUseCase`            | portal.issn.org   | Solo ISSNs faltantes               |
| `EtlIssnPortalActualizarUseCase`  | portal.issn.org   | Refresca + agrega                  |
| `EtlDoajUseCase`                  | DOAJ              | Carga completa                     |

Cada record se procesa en un `UnitOfWork` propio: fallo en uno no
corrompe los demás.

---

## 8. Cómo ejecutar

### Requisitos

PostgreSQL 17 con la BD `revistas`, Python 3.11+, dependencias en
`requirements.txt`.

### Inicialización

```powershell
# Crear venv y dependencias
python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

# Schema base
psql -U postgres -d revistas -f scripts/crear_tablas.sql

# Indexes del filtro
python scripts/aplicar_indexes.py --analyze

# Catalogo QS / ASJC + tabla puente revista_asjc
python scripts/cargar_qs_asjc.py
```

### Servidor API

```powershell
uvicorn adapters.inbound.api.fastapi_app:app --host 127.0.0.1 --port 8000
```

### CLI

```powershell
python main.py           # ETL OpenAlex inicial
```

### Tests

```powershell
python -m unittest discover tests/unit -v
```

---

## 9. Cómo extender

### Nueva fuente externa

1. Crear adapter en `adapters/outbound/external_sources/` implementando
   `ExternalSourceService` (`fetch_journals`, `fetch_metrics`).
2. Crear o reutilizar un puerto en `domain/repositories/` (`*_repository.py`).
3. Implementar el puerto en `postgresql_adapter.py`.
4. Exponerlo en `PostgreSQLUnitOfWork` (`postgresql_unit_of_work.py`).
5. Escribir el use case en `domain/use_cases/etl.py`.
6. Inyectarlo en `dependencies.py` y exponer endpoint en `routers/etl.py`.

### Nuevo criterio del filtro avanzado

1. Agregar campo a `FiltrosRevista` en `domain/value_objects/filtros.py`.
2. Agregar la condición SQL en `postgresql_adapter.py::filtrar`.
3. Aceptar el parámetro en `routers/revistas.py::filtrar_revistas`.
4. Si necesita catálogo, agregar puerto + use case + endpoint en
   `metadatos.py`.
5. Agregar tests en `tests/unit/test_filtrar_use_case.py`.

### Nuevo endpoint de catálogo

1. Agregar método al puerto `RevistaQueryRepository`.
2. Implementarlo en `postgresql_adapter.py`.
3. Crear use case en `domain/use_cases/lectura.py` y exportarlo.
4. Inyectar dependencia en `dependencies.py`.
5. Endpoint en `routers/metadatos.py`.

---

## 10. Decisiones técnicas

- **Paginación temprana con CTE**: el filtro arma una CTE que ya aplica
  `LIMIT/OFFSET`, y solo después usa subqueries LATERAL para enriquecer.
  Evita escanear las métricas/cobertura de todo el resultset.
- **EXISTS para filtros de cruce**: criterios como `qs_broad`,
  `qs_subject`, `asjc_code` o `cuartil` van como `EXISTS (…)`, no como
  `JOIN`, para no inflar la cardinalidad del resultset.
- **UoW por iteración en los ETLs**: cada record se confirma atómicamente.
  Un error en uno no daña los demás ni corrompe el log de extracción.
- **Sin estado en los adapters externos**: cada adapter es stateless;
  configuración por env vars; sin cache.
- **Tests sin BD**: `UnitOfWork` y `RevistaQueryRepository` son interfaces
  → tests unitarios usan fakes y MagicMock.

---

## 11. Documentos relacionados

- `README.md` — flujo de Git + comandos básicos.
- `INFORME_REFACTOR.md` — informe ejecutivo del refactor (2026-05-22).
- `GUIA_RAPIDA.md`, `GUIA_INTEGRACION.md`, `EJEMPLOS_INTEGRACION.md` —
  guías de integración previas al refactor; usar con precaución, los
  endpoints son distintos.
- `INDICE.md`, `RESUMEN_DOCUMENTACION.md` — índices.
