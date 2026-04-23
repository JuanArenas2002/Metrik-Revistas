import logging
from fastapi import FastAPI, BackgroundTasks, HTTPException
from dotenv import load_dotenv
from adapters.outbound.external_sources.openalex_adapter import OpenAlexAdapter
from adapters.outbound.database.postgresql_adapter import PostgreSQLJournalRepository
from application.etl_orchestrator import ETLOrchestrator
from adapters.outbound.external_sources.scopus_adapter import ScopusAdapter
from adapters.outbound.external_sources.scimago_adapter import SCImagoAdapter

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
    Extrae revistas de autores de la USB y las guarda en la BD.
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


@app.post("/etl/scimago")
def trigger_etl_scimago(background_tasks: BackgroundTasks):
    """
    Dispara el ETL de SCImago en segundo plano.
    Extrae cuartiles, SJR y métricas históricas para todas las revistas.
    """
    background_tasks.add_task(ejecutar_etl_scimago)
    return {"mensaje": "ETL de SCImago iniciado en segundo plano"}


@app.get("/revistas/{issn}")
def get_revista_by_issn(issn: str):
    """
    Retorna información y métricas anuales de una revista por ISSN.
    """
    repo = PostgreSQLJournalRepository()
    try:
        repo.conectar()
        revista = repo.find_scimago_by_issn(issn)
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