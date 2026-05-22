# Metrik-Revistas

Módulo de extracción, normalización y consulta de revistas científicas — Universidad Simón Bolívar.

Consume múltiples fuentes externas (OpenAlex, Scopus, SCImago, Latindex, DOAJ, Portal ISSN), las normaliza en PostgreSQL y expone una API REST de consulta.

---

## Tabla de contenidos

- [Stack](#stack)
- [Quickstart](#quickstart)
- [Arquitectura](#arquitectura)
- [Estructura del repositorio](#estructura-del-repositorio)
- [Variables de entorno](#variables-de-entorno)
- [Endpoints de la API](#endpoints-de-la-api)
- [ETLs disponibles](#etls-disponibles)
- [Cómo agregar una nueva feature](#cómo-agregar-una-nueva-feature)
- [Tests](#tests)
- [Operación de la base de datos](#operación-de-la-base-de-datos)
- [Flujo de trabajo Git](#flujo-de-trabajo-git)

---

## Stack

- **Python 3.11+**
- **FastAPI** — API REST
- **PostgreSQL 17** — persistencia
- **psycopg2** + `ThreadedConnectionPool` — driver y pool de conexiones
- **pandas** — procesamiento de Excel/CSV
- **Selenium** — scraping (SCImago, Latindex, Portal ISSN)
- **forex-python** — conversión de monedas (APC)

---

## Quickstart

```powershell
# 1) Clonar y entrar al directorio
git clone <repo>
cd Metrik-Revistas

# 2) Crear y activar virtualenv
python -m venv venv
.\venv\Scripts\activate

# 3) Instalar dependencias
pip install -r requirements.txt

# 4) Crear .env (ver sección Variables de entorno)
copy .env.example .env   # luego editar con credenciales reales

# 5) Aplicar schema e índices
psql $env:DATABASE_URL -f scripts/crear_tablas.sql
python scripts/aplicar_indexes.py --analyze

# 6) Arrancar API
uvicorn adapters.inbound.api.fastapi_app:app --reload
```

Abrir `http://localhost:8000/docs` (Swagger).

---

## Arquitectura

El proyecto sigue **arquitectura hexagonal (Ports & Adapters)** con **Unit of Work** para transacciones atómicas.

```text
┌─────────────────────────────────────────────────────────────────┐
│                        adapters/inbound                          │
│  ┌─────────────────────────────────────────────────────────┐    │
│  │ FastAPI (routers) ── schemas Pydantic ── dependencies   │    │
│  └────────────────────────┬────────────────────────────────┘    │
└───────────────────────────┼──────────────────────────────────────┘
                            │ depende de
                            ▼
┌─────────────────────────────────────────────────────────────────┐
│                            domain                                │
│  ┌─────────────┐  ┌──────────────┐  ┌─────────────────────────┐ │
│  │  entities/  │  │ value_objects│  │      use_cases/         │ │
│  │  Revista,   │  │  Filtros,    │  │  FiltrarRevistas,       │ │
│  │  Metrica,   │  │  Issn        │  │  EtlOpenAlex, ...       │ │
│  │  APC, Log   │  │  Normalizado │  │  (orquestan puertos)    │ │
│  └─────────────┘  └──────────────┘  └─────────────────────────┘ │
│                                                                  │
│  ┌──────────────────────────────────────────────────────────┐   │
│  │              repositories/ (puertos ABC)                  │   │
│  │  UnitOfWork  OpenAlexRepository  ScimagoRepository  ...   │   │
│  └──────────────────────────────────────────────────────────┘   │
└───────────────────────────▲──────────────────────────────────────┘
                            │ implementa
                            │
┌───────────────────────────┴──────────────────────────────────────┐
│                       adapters/outbound                          │
│  ┌──────────────────────────┐  ┌──────────────────────────────┐ │
│  │   database/              │  │  external_sources/           │ │
│  │ PostgreSQLAdapter        │  │  OpenAlexAdapter             │ │
│  │ (implementa 8 puertos)   │  │  ScopusAdapter               │ │
│  │ PostgreSQLUnitOfWork     │  │  SCImagoAdapter, ...         │ │
│  └──────────────────────────┘  └──────────────────────────────┘ │
└──────────────────────────────────────────────────────────────────┘
```

### Reglas que se cumplen

1. **El dominio no conoce infraestructura.** `domain/` no importa `psycopg2`, `fastapi` ni ninguna librería externa de I/O. Solo `dataclasses`, `typing`, `abc`, `pandas` (para parseo CSV en un use case puntual).
2. **Los adapters dependen del dominio.** Toda la dirección de dependencias apunta hacia adentro.
3. **Inversión de dependencias completa.** Los use cases reciben `UnitOfWorkFactory` (puerto). El adapter PostgreSQL implementa el puerto. Cambiar a MongoDB es ~1 línea en [adapters/inbound/api/dependencies.py](adapters/inbound/api/dependencies.py).
4. **Unit of Work garantiza atomicidad.** Cada `with uow:` confirma todo o revierte todo. Una excepción dentro del bloque → rollback automático.
5. **Cero SQL fuera del adapter.** Verificable con `grep -r "cur.execute" domain/ adapters/inbound/` → cero resultados.

---

## Estructura del repositorio

```text
Metrik-Revistas/
├── config/
│   └── db_pool.py                          # ThreadedConnectionPool singleton
│
├── domain/
│   ├── entities/                           # Revista, MetricaAnual, APC, etc
│   ├── value_objects/                      # FiltrosRevista, IssnNormalizado
│   ├── repositories/                       # PUERTOS (ABCs)
│   │   ├── unit_of_work.py
│   │   ├── openalex_repository.py
│   │   ├── scopus_repository.py
│   │   ├── scimago_repository.py
│   │   ├── latindex_repository.py
│   │   ├── doaj_repository.py
│   │   ├── issn_portal_repository.py
│   │   ├── log_repository.py
│   │   ├── revista_query_repository.py
│   │   └── external_source_service.py
│   ├── services/                           # Reglas de negocio (ApcResolver, IssnNormalizer)
│   └── use_cases/
│       ├── lectura.py                      # 8 use cases de consulta
│       └── etl.py                          # 11 use cases ETL
│
├── adapters/
│   ├── inbound/
│   │   └── api/
│   │       ├── fastapi_app.py              # Composition root
│   │       ├── dependencies.py             # DI (Depends factories)
│   │       ├── schemas.py                  # Pydantic DTOs
│   │       └── routers/
│   │           ├── revistas.py             # /revistas, /revistas/{issn}, /revistas/filtrar
│   │           ├── metadatos.py            # /paises, /tipos, /areas, /frecuencias
│   │           ├── proyeccion.py           # /revistas/proyectar
│   │           └── etl.py                  # /etl/*
│   └── outbound/
│       ├── database/
│       │   ├── postgresql_adapter.py       # Implementa 8 puertos
│       │   └── postgresql_unit_of_work.py  # UoW + factory
│       └── external_sources/               # 10 adapters de fuentes externas
│
├── scripts/
│   ├── crear_tablas.sql                    # Schema inicial
│   ├── indexes_filtrar.sql                 # Índices para /revistas/filtrar
│   └── aplicar_indexes.py                  # Aplicador de índices
│
├── tests/
│   └── unit/                               # Tests con UoW fake (sin BD)
│
├── main.py                                 # Entrypoint CLI (ETL OpenAlex)
└── requirements.txt
```

---

## Variables de entorno

Crear `.env` en la raíz:

```bash
# Base de datos
DATABASE_URL=postgresql://usuario:password@localhost:5432/metrik_revistas

# Pool de conexiones (opcional)
DB_POOL_MIN=2
DB_POOL_MAX=20

# OpenAlex
ROR_ID=https://ror.org/...                  # ID institucional para filtrar por afiliación

# Scopus (si se usa el ETL de API)
SCOPUS_API_KEY=...
SCOPUS_AFFILIATION_IDS=60023236
```

---

## Endpoints de la API

### Lectura

| Método | URL                          | Descripción |
| ------ | ---------------------------- | ----------- |
| `GET`  | `/`                          | Healthcheck |
| `GET`  | `/revistas?q=texto`          | Buscar revistas por nombre (min 3 chars, hasta 20 resultados) |
| `GET`  | `/revistas/{issn}?anio=YYYY` | Datos completos de una revista. Si se pasa `anio`, agrega `metrica_del_anio` |
| `GET`  | `/revistas/filtrar`          | Filtro avanzado paginado (ver parámetros abajo) |
| `GET`  | `/paises`                    | Lista de países disponibles |
| `GET`  | `/tipos`                     | `journal`, `book series`, `conference and proceedings`, `trade journal` |
| `GET`  | `/areas`                     | Áreas temáticas SCImago `[{id, nombre}]` |
| `GET`  | `/frecuencias`               | Frecuencias de publicación (de Latindex) |

#### `GET /revistas/filtrar`

Parámetros (todos opcionales y combinables):

| Parámetro                             | Tipo   | Descripción |
| ------------------------------------- | ------ | ----------- |
| `areas`                               | string | IDs separados por `;`. Ejemplo: `14;4;21`. Ordena por jerarquía de coincidencias |
| `open_access`                         | bool   | `true` → OA en SCImago, Latindex **o** DOAJ; `false` → ninguna |
| `frecuencia`                          | string | Match case-insensitive con TRIM |
| `tipo`                                | string | Match case-insensitive con TRIM |
| `cobertura_desde` / `cobertura_hasta` | int    | Overlap con períodos Scopus |
| `apc_min` / `apc_max`                 | int    | Rango APC en USD (OpenAlex) |
| `pais`                                | string | Match case-insensitive con TRIM |
| `limit`                               | int    | 50 por defecto, máximo 200 |
| `offset`                              | int    | Paginación |

Respuesta:

```json
{
  "total": 47217,
  "count": 50,
  "limit": 50,
  "offset": 0,
  "revistas": [
    {
      "titulo": "...",
      "issn_print": "...",
      "open_access_efectivo": true,
      "apc_openalex": 2500,
      "apc_doaj": "2000 EUR",
      "apc_display": "2500",
      "ultima_metrica": { "cuartil": "Q1", "sjr": 1.234, "anio": 2024 },
      "cobertura_periodos": [...],
      "coincidencias": 3
    }
  ]
}
```

### Proyección

| Método | URL | Descripción |
|--------|-----|-------------|
| `POST` | `/revistas/proyectar` | Sube CSV con columnas `issn,ano`. Para filas con `ano=2026` proyecta el cuartil de 2025. Devuelve el CSV con columna `proyectada`. Una sola query batch (sin N+1) |

### ETLs

| Método | URL | Descripción |
|--------|-----|-------------|
| `POST` | `/etl/openalex` | Background. ETL inicial OpenAlex (dedupe por ISSN) |
| `PATCH` | `/etl/openalex/actualizar` | Síncrono. Actualiza records existentes |
| `POST` | `/etl/scopus` | Background. ETL Scopus API |
| `POST` | `/etl/scopus-excel` | Background. ETL Excel Scopus Mar.2026 |
| `POST` | `/etl/scimago-excel` | Background. ETL CSVs SCImago 2018-2025 |
| `POST` | `/etl/scimago-scraper` | Background. Body: `{"issns": [...]}` |
| `POST` | `/etl/latindex` | Background. Scrapea ISSNs ibéricos faltantes |
| `POST` | `/etl/latindex-excel` | Background. ETL Excel Latindex |
| `POST` | `/etl/issn-portal` | Background. ETL Portal ISSN |
| `PATCH` | `/etl/issn-portal/actualizar` | Síncrono |
| `POST` | `/etl/doaj-excel` | Síncrono. ETL CSV DOAJ |

Los endpoints **síncronos** devuelven `{"status": "ok", "guardadas": N, "errores": N, "no_encontradas": N}`. Los **background** devuelven `{"mensaje": "...iniciado en segundo plano"}` y procesan en `BackgroundTasks` de FastAPI.

---

## ETLs disponibles

Cada ETL es un **use case independiente** en `domain/use_cases/etl.py`. Patrón común:

```python
class EtlXUseCase(_BaseEtl):
    def execute(self) -> ResultadoEtl:
        records = self._source.fetch_journals()
        resultado = ResultadoEtl()
        for r in records:
            try:
                with self._uow_factory() as uow:    # ← atomicidad por record
                    uow.x.save(r)
                resultado.guardadas += 1
            except Exception:
                resultado.errores += 1
        self._registrar(...)                         # log final en UoW separado
        return resultado
```

**Atomicidad por record**: si `save()` falla → rollback de ese record, el ETL sigue con el siguiente. No se pierden las N-1 filas válidas por un error en la fila N.

**Atomicidad multi-tabla**: cuando un record requiere varios saves (ej. SCImago: `save` + `save_anual`), van en el mismo `with uow:` → ambos se confirman o ambos se revierten.

---

## Cómo agregar una nueva feature

### Ejemplo: endpoint nuevo `GET /revistas/top-citadas`

1. **Use case** en `domain/use_cases/lectura.py`:

   ```python
   class ListarTopCitadasUseCase:
       def __init__(self, uow_factory: UnitOfWorkFactory):
           self._uow_factory = uow_factory

       def execute(self, limit: int = 10) -> list[dict]:
           with self._uow_factory() as uow:
               return uow.query.top_citadas(limit)
   ```

2. **Método nuevo en el puerto** `domain/repositories/revista_query_repository.py`:

   ```python
   @abstractmethod
   def top_citadas(self, limit: int) -> list[dict]: ...
   ```

3. **Implementación SQL** en `adapters/outbound/database/postgresql_adapter.py` (única capa con SQL):

   ```python
   def top_citadas(self, limit: int) -> list[dict]:
       with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
           cur.execute("SELECT ... ORDER BY citas DESC LIMIT %s", (limit,))
           return [dict(r) for r in cur.fetchall()]
   ```

4. **Factory en dependencies.py**:

   ```python
   def get_top_citadas_uc() -> ListarTopCitadasUseCase:
       return ListarTopCitadasUseCase(_uow_factory)
   ```

5. **Endpoint en router** (`adapters/inbound/api/routers/revistas.py`):

   ```python
   @router.get("/revistas/top-citadas")
   def top_citadas(
       limit: int = Query(10, le=100),
       uc: ListarTopCitadasUseCase = Depends(get_top_citadas_uc),
   ):
       return {"resultados": uc.execute(limit)}
   ```

6. **Test**:

   ```python
   def test_top_citadas(self):
       q = MagicMock(); q.top_citadas.return_value = [{"titulo": "X"}]
       uc = ListarTopCitadasUseCase(FakeFactory(FakeUoW(q)))
       self.assertEqual(uc.execute(5), [{"titulo": "X"}])
       q.top_citadas.assert_called_once_with(5)
   ```

---

## Tests

```powershell
venv\Scripts\python.exe -m unittest discover tests/unit -v
```

Los tests usan **UoW fake** (mock) — no requieren base de datos ni red. Cubren:

- Use cases de lectura (filtrar, buscar, obtener, listar)
- Use case de proyección (verifica que es batch, no N+1)
- Unit of Work (commit en éxito, rollback en excepción, liberación de conexión)

---

## Operación de la base de datos

### Aplicar schema

```powershell
psql $env:DATABASE_URL -f scripts/crear_tablas.sql
```

### Aplicar índices recomendados

Optimizan `/revistas/filtrar` (LATERAL joins, ranking de áreas, filtros normalizados, lookup multi-fuente OA/APC):

```powershell
python scripts/aplicar_indexes.py --analyze
```

`--analyze` ejecuta `ANALYZE` sobre las tablas tocadas para que el planner aproveche los índices inmediatamente.

### Pool de conexiones

Configurable via `.env`:

```bash
DB_POOL_MIN=2     # conexiones mínimas pre-abiertas
DB_POOL_MAX=20    # conexiones máximas concurrentes
```

El pool se inicializa lazy en el primer request (o explícitamente en el `startup` event de FastAPI).

---

## Flujo de trabajo Git

**No se debe trabajar directamente sobre `main`.** Toda actualización pasa por Pull Request.

### Convención de ramas

```bash
feature/nombre-funcionalidad     # nuevas funcionalidades
fix/nombre-error                 # correcciones
chore/tarea-interna              # mantenimiento
refactor/mejora-codigo           # refactorización sin cambio funcional
```

### Conventional Commits

| Tipo | Uso | Ejemplo |
|------|-----|---------|
| `feat:` | Nueva funcionalidad | `feat: endpoint /revistas/top-citadas` |
| `fix:` | Corrección de errores | `fix: validación de campos null en DOAJ` |
| `refactor:` | Mejora sin cambio funcional | `refactor: extraer ApcResolver` |
| `chore:` | Mantenimiento | `chore: actualizar dependencias` |
| `docs:` | Documentación | `docs: README de arquitectura` |
| `test:` | Tests | `test: cubrir filtrar con areas` |

### Flujo

```powershell
git checkout main
git pull origin main
git checkout -b feature/mi-feature

# ...trabajar, commitear...
git push origin feature/mi-feature

# Crear PR en GitHub → review → aprobar → merge → borrar rama
```

### Restricciones

- ❌ Push directo a `main`
- ❌ Force push (`git push --force`)
- ❌ Merge sin aprobación
- ❌ Skip de hooks (`--no-verify`)

---

## Referencias

- [Conventional Commits](https://www.conventionalcommits.org/)
- [Hexagonal Architecture (Alistair Cockburn)](https://alistair.cockburn.us/hexagonal-architecture/)
- [Pattern: Unit of Work (Fowler)](https://martinfowler.com/eaaCatalog/unitOfWork.html)
