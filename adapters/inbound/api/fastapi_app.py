import logging
from typing import Optional
from fastapi import FastAPI, BackgroundTasks, HTTPException, Query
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
    """
    background_tasks.add_task(ejecutar_etl_scimago)
    return {"mensaje": "ETL de SCImago iniciado en segundo plano"}


@app.get("/revistas/{issn}")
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
    Se descargó en: https://www.elsevier.com/products/scopus/content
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

@app.post("/etl/doaj")
def etl_doaj():
    """
    ETL DOAJ. Extrae revistas del DOAJ y las guarda en la BD.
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