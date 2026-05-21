import logging
import pandas as pd
import io
import psycopg2.extras
from fastapi import UploadFile, File
from fastapi.responses import StreamingResponse
from typing import Optional, List
from fastapi import FastAPI, BackgroundTasks, HTTPException, Query
from pydantic import BaseModel
from dotenv import load_dotenv
from adapters.outbound.external_sources.openalex_adapter import OpenAlexAdapter
from adapters.outbound.database.postgresql_adapter import PostgreSQLJournalRepository
from application.etl_orchestrator import ETLOrchestrator
from adapters.outbound.external_sources.scopus_adapter import ScopusAdapter
from adapters.outbound.external_sources.scimago_adapter import SCImagoAdapter
from adapters.outbound.external_sources.scopus_excel_adapter import ScopusExcelAdapter
from adapters.outbound.external_sources.latindex_adapter import LatindexAdapter
from adapters.outbound.external_sources.latindex_excel_adapter import LatindexExcelAdapter
from adapters.outbound.external_sources.issn_portal_adapter import ISSNPortalAdapter
from adapters.outbound.external_sources.doaj_adapter import DoajAdapter


load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(
    title="Metrik-Revistas API",
    description="Módulo de extracción y gestión de revistas - USB",
    version="1.0.0"
)


def ejecutar_etl_openalex():
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        openalex = OpenAlexAdapter()
        etl = ETLOrchestrator(openalex, repo)
        etl.run_etl()
    except Exception as e:
        logger.error(f"Error en ETL OpenAlex: {e}")
    finally:
        repo.desconectar()




@app.get("/")
def root():
    return {"mensaje": "Metrik-Revistas API activa"}


@app.post("/etl/openalex")
def trigger_etl_openalex(background_tasks: BackgroundTasks):
    """
    Dispara el ETL de OpenAlex en segundo plano.
    Extrae revistas y las guarda en la BD.
    """
    background_tasks.add_task(ejecutar_etl_openalex)
    return {"mensaje": "ETL de OpenAlex iniciado en segundo plano"}


def ejecutar_etl_scopus():
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        scopus = ScopusAdapter()
        etl = ETLOrchestrator(scopus, repo)
        etl.run_etl_scopus()
    except Exception as e:
        logger.error(f"Error en ETL Scopus: {e}")
    finally:
        repo.desconectar()


@app.post("/etl/scopus")
def trigger_etl_scopus(background_tasks: BackgroundTasks):
    """
    Dispara el ETL de Scopus en segundo plano.
    Extrae revistas de autores de la USB por AF-ID y las guarda en scopus_records.
    """
    background_tasks.add_task(ejecutar_etl_scopus)
    return {"mensaje": "ETL de Scopus iniciado en segundo plano"}


def ejecutar_etl_scimago():
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        scimago = SCImagoAdapter()
        etl = ETLOrchestrator(scimago, repo)
        etl.run_etl_scimago()
    except Exception as err:
        logger.error(f"Error en ETL SCImago: {err}")
    finally:
        repo.desconectar()


@app.post("/etl/scimago-excel")
def trigger_etl_scimago(background_tasks: BackgroundTasks):
    """
    Dispara el ETL de SCImago en segundo plano.
    Extrae cuartiles, SJR y métricas históricas para todas las revistas.
    Se descargó el excel en: https://www.scimagojr.com/journalrank.php
    """
    background_tasks.add_task(ejecutar_etl_scimago)
    return {"mensaje": "ETL de SCImago iniciado en segundo plano"}


class ScimagoScraperRequest(BaseModel):
    issns: List[str]


class RevistaResumen(BaseModel):
    source_id: Optional[str]
    titulo: Optional[str]
    issn_print: Optional[str]
    eissn: Optional[str]
    editorial: Optional[str]
    pais: Optional[str]
    areas_tematicas: Optional[List[str]]


class BusquedaRevistaResponse(BaseModel):
    total: int
    resultados: List[RevistaResumen]


def ejecutar_scimago_scraper(issns: list):
    from adapters.outbound.external_sources.scimago_scraper_adapter import SCImagoScraperAdapter
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        scraper = SCImagoScraperAdapter()
        etl = ETLOrchestrator(scraper, repo)
        resultado = etl.run_etl_scimago_scraper(issns)
        logger.info(f"Scraping SCImago completado: {resultado}")
    except Exception as err:
        logger.error(f"Error en scraping SCImago: {err}")
    finally:
        repo.desconectar()


@app.post("/etl/scimago-scraper")
def trigger_scimago_scraper(request: ScimagoScraperRequest, background_tasks: BackgroundTasks):
    """
    Scraping directo de scimagojr.com por ISSN(s).
    Extrae datos de una o más revistas y sus métricas anuales directamente del sitio.
    Body JSON: {"issns": ["1234-5678", "2345-6789"]}
    """
    if not request.issns:
        raise HTTPException(status_code=400, detail="Debe proporcionar al menos un ISSN")
    background_tasks.add_task(ejecutar_scimago_scraper, request.issns)
    return {
        "mensaje": f"Scraping SCImago iniciado para {len(request.issns)} ISSN(s)",
        "issns": request.issns,
    }

@app.get("/revistas/filtrar", tags=["Revistas"])
def filtrar_revistas(
    areas: Optional[str] = Query(None, description="IDs de areas separados por punto y coma: 14;4;21"),
    open_access: Optional[bool] = Query(None),
    frecuencia: Optional[str] = Query(None),
    tipo: Optional[str] = Query(None, description="Tipo de publicación: journal, book series, conference and proceedings, trade journal"),
    cobertura_desde: Optional[int] = Query(None),
    cobertura_hasta: Optional[int] = Query(None),
    apc_min: Optional[int] = Query(None),
    apc_max: Optional[int] = Query(None),
    pais: Optional[str] = Query(None),
    limit: int = Query(50, le=200),
    offset: int = Query(0)
):
    """
    Filtro avanzado de revistas. Todos los parámetros son opcionales y combinables.
    Las áreas se ordenan por jerarquía de coincidencias.
    """
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        areas_lista = [int(a.strip()) for a in areas.split(';')] if areas else None
        resultado = repo.filtrar_revistas(
            areas=areas_lista,
            open_access=open_access,
            frecuencia=frecuencia,
            tipo=tipo,
            cobertura_desde=cobertura_desde,
            cobertura_hasta=cobertura_hasta,
            apc_min=apc_min,
            apc_max=apc_max,
            pais=pais,
            limit=limit,
            offset=offset
        )
        return {"total": len(resultado), "revistas": resultado}
    except Exception as err:
        logger.error(f"Error filtrando revistas: {err}")
        raise HTTPException(status_code=500, detail="Error en filtro")
    finally:
        repo.desconectar()

@app.get("/revistas/{issn}", tags=["Revistas"], summary="Obtener revista por ISSN")
def get_revista_by_issn(
    issn: str,
    anio: Optional[int] = Query(None, description="Año de publicación del artículo para filtrar métricas")
):
    """
    Retorna información y métricas de una revista por ISSN.
    Si se pasa ?anio=YYYY devuelve además metrica_del_anio con los datos
    de ese año (o el más reciente disponible menor o igual al año pedido).
    """
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        revista = repo.find_revista_by_issn(issn, anio=anio)
        if not revista:
            raise HTTPException(status_code=404, detail="Revista no encontrada")
        return revista
    except HTTPException:
        raise
    except Exception as err:
        logger.error(f"Error buscando revista {issn}: {err}")
        raise HTTPException(status_code=500, detail="Error interno")
    finally:
        repo.desconectar()

@app.get(
    "/revistas",
    response_model=BusquedaRevistaResponse,
    tags=["Revistas"],
    summary="Buscar revistas por nombre",
    responses={
        200: {"description": "Lista de revistas que coinciden con el término de búsqueda"},
        400: {"description": "El parámetro q debe tener al menos 3 caracteres"},
        500: {"description": "Error interno del servidor"},
    },
)
def buscar_revistas_por_nombre(
    q: str = Query(..., min_length=3, description="Nombre o fragmento del nombre de la revista (mínimo 3 caracteres)")
):
    """
    Busca revistas cuyo título contenga el texto indicado en `q` (búsqueda insensible a mayúsculas).

    - **q**: fragmento del nombre, mínimo 3 caracteres.
    - Retorna hasta 20 resultados ordenados alfabéticamente por título.
    """
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        resultados = repo.search_revistas_by_nombre(q)
        return {"total": len(resultados), "resultados": resultados}
    except Exception as err:
        logger.error(f"Error buscando revistas por nombre '{q}': {err}")
        raise HTTPException(status_code=500, detail="Error interno")
    finally:
        repo.desconectar()


def ejecutar_etl_scopus_excel():
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        scopus_excel = ScopusExcelAdapter()
        etl = ETLOrchestrator(scopus_excel, repo)
        etl.run_etl_scopus_excel()
    except Exception as err:
        logger.error(f"Error en ETL Scopus Excel: {err}")
    finally:
        repo.desconectar()


@app.post("/etl/scopus-excel")
def trigger_etl_scopus_excel(background_tasks: BackgroundTasks):
    """
    Dispara el ETL del Excel de Scopus Mar. 2026 en segundo plano.
    Se descargó el excel en: https://www.elsevier.com/products/scopus/content
    """
    background_tasks.add_task(ejecutar_etl_scopus_excel)
    return {"mensaje": "ETL de Scopus Excel iniciado en segundo plano"}

def ejecutar_etl_latindex():
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        latindex = LatindexAdapter()
        etl = ETLOrchestrator(latindex, repo)
        etl.run_etl_latindex()
    except Exception as err:
        logger.error(f"Error en ETL Latindex: {err}")
    finally:
        repo.desconectar()


@app.post("/etl/latindex")
def trigger_etl_latindex(background_tasks: BackgroundTasks):
    """
    Dispara el ETL de Latindex en segundo plano.
    Scrapea información de revistas por ISSN desde latindex.org.
    """
    background_tasks.add_task(ejecutar_etl_latindex)
    return {"mensaje": "ETL de Latindex iniciado en segundo plano"}

def ejecutar_etl_latindex_excel():
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        latindex_excel = LatindexExcelAdapter()
        etl = ETLOrchestrator(latindex_excel, repo)
        etl.run_etl_latindex_excel()
    except Exception as err:
        logger.error(f"Error en ETL Latindex Excel: {err}")
    finally:
        repo.desconectar()


@app.post("/etl/latindex-excel")
def trigger_etl_latindex_excel(background_tasks: BackgroundTasks):
    """
    Dispara el ETL del Excel de Latindex en segundo plano.
    """
    background_tasks.add_task(ejecutar_etl_latindex_excel)
    return {"mensaje": "ETL de Latindex Excel iniciado en segundo plano"}

def ejecutar_etl_issn_portal():
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        issn_portal = ISSNPortalAdapter()
        etl = ETLOrchestrator(issn_portal, repo)
        etl.run_etl_issn_portal()
    except Exception as err:
        logger.error(f"Error en ETL portal ISSN: {err}")
    finally:
        repo.desconectar()


@app.post("/etl/issn-portal")
def trigger_etl_issn_portal(background_tasks: BackgroundTasks):
    """
    Dispara el ETL del portal ISSN en segundo plano.
    Extrae cobertura y fuentes de indexación por ISSN.
    """
    background_tasks.add_task(ejecutar_etl_issn_portal)
    return {"mensaje": "ETL de portal ISSN iniciado en segundo plano"}

@app.post("/etl/doaj-excel")
def etl_doaj():
    """
    ETL DOAJ. Extrae revistas del DOAJ y las guarda en la BD.
    Se descargó el excel en: https://doaj.org/csv
    """
    try:
        adapter = DoajAdapter()
        repo = PostgreSQLJournalRepository()
        repo.conectar()
        orchestrator = ETLOrchestrator(adapter, repo)
        orchestrator.run_etl_doaj()
        return {"status": "ok"}
    except Exception as err:
        logger.error(f"Error ETL DOAJ: {err}")
        raise HTTPException(status_code=500, detail="Error en ETL DOAJ")
    finally:
        repo.desconectar()

@app.post("/revistas/proyectar")
def proyectar_cuartiles(file: UploadFile = File(...)):
    """
    Recibe un CSV.
    Para las filas con ano=2026 busca el cuartil de 2025 en SCImago
    y agrega una columna 'proyectada'.
    """
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        contenido = file.file.read()
        df = pd.read_csv(io.BytesIO(contenido), encoding='utf-8-sig')

        def buscar_cuartil(row):
            try:
                ano = int(float(str(row.get('ano', '')).strip()))
            except:
                return None
            if ano != 2026:
                return None
            issn = str(row.get('issn', '')).strip()
            if not issn:
                 return None
            issn_limpio = issn.replace('-', '').strip()
            issn_con_guion = f"{issn_limpio[:4]}-{issn_limpio[4:]}" if len(issn_limpio) == 8 else issn_limpio
            return repo.get_cuartil_por_issn_anio(issn_limpio, issn_con_guion, 2025)

        df['proyectada'] = df.apply(buscar_cuartil, axis=1)

        output = io.BytesIO()
        df['ano'] = df['ano'].apply(lambda x: str(int(float(x))) if pd.notna(x) and str(x).strip() != '' else '')
        df.to_csv(output, index=False, encoding='utf-8-sig')
        output.seek(0)

        return StreamingResponse(
            output,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=proyectado.csv"}
        )
    except Exception as err:
        logger.error(f"Error proyectando cuartiles: {err}")
        raise HTTPException(status_code=500, detail="Error procesando archivo")
    finally:
        repo.desconectar()

@app.patch("/etl/openalex/actualizar")
def actualizar_openalex():
    """
    Actualiza revistas existentes en OpenAlex y busca nuevas
    """
    try:
        from adapters.outbound.external_sources.openalex_adapter import OpenAlexAdapter
        adapter = OpenAlexAdapter()
        repo = PostgreSQLJournalRepository()
        repo.conectar()
        orchestrator = ETLOrchestrator(adapter, repo)
        orchestrator.run_etl()
        return {"status": "ok"}
    except Exception as err:
        logger.error(f"Error actualizando OpenAlex: {err}")
        raise HTTPException(status_code=500, detail="Error en actualización OpenAlex")
    finally:
        repo.desconectar()

@app.patch("/etl/issn-portal/actualizar")
def actualizar_issn_portal():
    """
    Actualiza registros existentes en portal ISSN y busca nuevos
    """
    try:
        from adapters.outbound.external_sources.issn_portal_adapter import ISSNPortalAdapter
        adapter = ISSNPortalAdapter()
        repo = PostgreSQLJournalRepository()
        repo.conectar()
        orchestrator = ETLOrchestrator(adapter, repo)
        orchestrator.run_etl_issn_portal()
        return {"status": "ok"}
    except Exception as err:
        logger.error(f"Error actualizando portal ISSN: {err}")
        raise HTTPException(status_code=500, detail="Error en actualización portal ISSN")
    finally:
        repo.desconectar()

@app.get("/tipos", tags=["Revistas"])
def get_tipos():
    """Retorna los tipos de publicación disponibles en scimago_records."""
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        with repo.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT DISTINCT tipo FROM scimago_records WHERE tipo IS NOT NULL ORDER BY tipo")
            rows = cur.fetchall()
            return {"tipos": [r["tipo"] for r in rows]}
    except Exception as err:
        logger.error(f"Error obteniendo tipos: {err}")
        raise HTTPException(status_code=500, detail="Error obteniendo tipos")
    finally:
        repo.desconectar()

@app.get("/areas", tags=["Revistas"])
def get_areas():
    """Retorna todas las áreas temáticas disponibles para el filtro."""
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        with repo.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT id, nombre FROM scimago_areas ORDER BY nombre")
            rows = cur.fetchall()
            return {"areas": [dict(r) for r in rows]}
    except Exception as err:
        logger.error(f"Error obteniendo areas: {err}")
        raise HTTPException(status_code=500, detail="Error obteniendo areas")
    finally:
        repo.desconectar()

@app.get("/paises", tags=["Revistas"])
def get_paises():
    """Retorna los países disponibles en scimago_records."""
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        with repo.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT DISTINCT pais FROM scimago_records
                WHERE pais IS NOT NULL AND pais != ''
                ORDER BY pais
            """)
            rows = cur.fetchall()
            return {"paises": [r["pais"] for r in rows]}
    except Exception as err:
        logger.error(f"Error obteniendo países: {err}")
        raise HTTPException(status_code=500, detail="Error obteniendo países")
    finally:
        repo.desconectar()

@app.get("/frecuencias", tags=["Revistas"])
def get_frecuencias():
    """Retorna las frecuencias de publicación disponibles en latindex_records."""
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        with repo.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("""
                SELECT DISTINCT frecuencia FROM latindex_records
                WHERE frecuencia IS NOT NULL AND frecuencia != ''
                ORDER BY frecuencia
            """)
            rows = cur.fetchall()
            return {"frecuencias": [r["frecuencia"] for r in rows]}
    except Exception as err:
        logger.error(f"Error obteniendo frecuencias: {err}")
        raise HTTPException(status_code=500, detail="Error obteniendo frecuencias")
    finally:
        repo.desconectar()