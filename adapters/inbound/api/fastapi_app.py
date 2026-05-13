import logging
import csv
import io
import json
from pathlib import Path
from typing import Optional, List
from fastapi import FastAPI, BackgroundTasks, HTTPException, Query, UploadFile, File
from fastapi.responses import StreamingResponse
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

_LOGS_DIR = Path("logs")
_LOGS_DIR.mkdir(exist_ok=True)
_ISSN_LOG_FILE = _LOGS_DIR / "issn_no_encontrados.log"

issn_logger = logging.getLogger("issn_no_encontrados")
issn_logger.setLevel(logging.INFO)
issn_logger.propagate = False
_fh = logging.FileHandler(_ISSN_LOG_FILE, encoding="utf-8")
_fh.setFormatter(logging.Formatter("%(asctime)s - %(message)s"))
issn_logger.addHandler(_fh)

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


@app.get("/logs/issn-no-encontrados")
def get_issn_no_encontrados(limite: Optional[int] = Query(None, description="Cantidad máxima de registros a retornar")):
    """
    Retorna el historial de ISSNs que no fueron encontrados en la base de datos.
    Incluye búsquedas por endpoint individual y por procesamiento de CSV.
    """
    if not _ISSN_LOG_FILE.exists():
        return {"total": 0, "registros": []}

    with open(_ISSN_LOG_FILE, "r", encoding="utf-8") as f:
        lineas = [l.strip() for l in f if l.strip()]

    if limite is not None:
        lineas = lineas[-limite:]

    return {"total": len(lineas), "registros": lineas}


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


@app.post("/etl/scimago")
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
            issn_logger.info(f"ISSN no encontrado: {issn} | anio={anio} | fuente=endpoint")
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


@app.post("/articulos/cuartiles")
async def procesar_articulos_csv(file: UploadFile = File(...)):
    """
    Procesa un CSV con artículos y trae los cuartiles de las revistas.
    
    Columnas esperadas: issn, ano (requeridas)
    Columnas opcionales: tipo, titulo, revista, doi
    
    Para el año 2026 (sin convocatoria aún), proyecta el cuartil del 2025.
    
    **Devuelve un archivo CSV** con la información de cada artículo más su cuartil.
    """
    try:
        # Leer el archivo CSV
        contenido = await file.read()
        contenido_str = contenido.decode('utf-8')
        
        # Parsear CSV
        reader = csv.DictReader(io.StringIO(contenido_str))
        
        if not reader.fieldnames:
            raise HTTPException(status_code=400, detail="CSV vacío o con formato incorrecto")
        
        # Validar que existan al menos issn y ano
        columnas_requeridas = {'issn', 'ano'}
        columnas_csv = set(reader.fieldnames)
        
        if not columnas_requeridas.issubset(columnas_csv):
            faltantes = columnas_requeridas - columnas_csv
            raise HTTPException(
                status_code=400,
                detail=f"Columnas requeridas faltantes: {', '.join(faltantes)}. Mínimo se necesitan: issn, ano"
            )
        
        # Procesar cada artículo
        resultados = []
        dois_procesados = set()  # Rastrear DOIs para evitar duplicados
        repo = PostgreSQLJournalRepository()
        
        try:
            repo.conectar()
            
            for idx, fila in enumerate(reader, start=2):  # start=2 porque la fila 1 es header
                doi = fila.get('doi', '').strip()
                
                # Saltar si el DOI ya fue procesado (duplicado)
                if doi and doi in dois_procesados:
                    continue
                
                # Marcar DOI como procesado
                if doi:
                    dois_procesados.add(doi)
                
                resultado_fila = {
                    "fila": idx,
                    "tipo": fila.get('tipo', '').strip(),
                    "titulo": fila.get('titulo', '').strip(),
                    "revista": fila.get('revista', '').strip(),
                    "issn": fila.get('issn', '').strip(),
                    "doi": doi,
                    "ano": fila.get('ano', '').strip(),
                    "nombre_revista_bd": None,  # Se llenará desde la BD
                    "cuartil": None,
                    "sjr": None,
                    "h_index": None,
                    "categorias": None,
                    "anio_encontrado": None,
                    "error": None,
                    "nota": None
                }
                
                try:
                    issn = resultado_fila["issn"]
                    ano_str = resultado_fila["ano"]
                    
                    if not issn:
                        resultado_fila["error"] = "ISSN vacío"
                        resultados.append(resultado_fila)
                        continue
                    
                    if not ano_str or not ano_str.isdigit():
                        resultado_fila["error"] = "Año inválido o vacío"
                        resultados.append(resultado_fila)
                        continue
                    
                    ano = int(ano_str)
                    
                    # Si es 2026, proyectar con datos de 2025
                    ano_consulta = 2025 if ano == 2026 else ano
                    
                    # Buscar revista por ISSN
                    revista = repo.find_revista_by_issn(issn, anio=ano_consulta)
                    
                    if revista:
                        # Obtener el nombre de la revista desde la BD
                        resultado_fila["nombre_revista_bd"] = revista.get('titulo')
                        
                        metrica = revista.get('metrica_del_anio')
                        if metrica:
                            resultado_fila["cuartil"] = metrica.get('cuartil')
                            resultado_fila["sjr"] = metrica.get('sjr')
                            resultado_fila["h_index"] = metrica.get('h_index')
                            resultado_fila["categorias"] = metrica.get('categorias')
                            resultado_fila["anio_encontrado"] = metrica.get('anio')
                            
                            # Agregar nota si fue proyectado para 2026
                            if ano == 2026:
                                resultado_fila["nota"] = "Cuartil proyectado de 2025 (2026 sin convocatoria)"
                        else:
                            resultado_fila["error"] = f"Sin datos de métricas para el año {ano_consulta}"
                    else:
                        issn_logger.info(f"ISSN no encontrado: {issn} | anio={ano_consulta} | fila={idx} | fuente=csv")
                        resultado_fila["error"] = f"Revista no encontrada con ISSN {issn}"
                
                except Exception as err:
                    resultado_fila["error"] = f"Error procesando fila: {str(err)}"
                
                resultados.append(resultado_fila)
        
        finally:
            repo.desconectar()
        
        # Generar CSV con resultados - Solo columnas principales
        output = io.StringIO()
        
        # Columnas del CSV de salida
        fieldnames = ['titulo', 'revista', 'issn', 'doi', 'ano', 'cuartil', 'notas']
        
        writer = csv.DictWriter(output, fieldnames=fieldnames)
        writer.writeheader()
        
        for resultado in resultados:
            # Construir la nota
            nota = resultado.get('nota', '')
            if resultado.get('error'):
                nota = resultado.get('error')
            
            # Usar el nombre de la revista desde la BD si está disponible
            nombre_revista = resultado.get('nombre_revista_bd') or resultado.get('revista')
            
            # Solo incluir columnas principales
            fila_csv = {
                'titulo': resultado.get('titulo'),
                'revista': nombre_revista,  # Nombre de la revista desde la BD
                'issn': resultado.get('issn'),
                'doi': resultado.get('doi'),
                'ano': resultado.get('ano'),
                'cuartil': resultado.get('cuartil'),
                'notas': nota
            }
            writer.writerow(fila_csv)
        
        # Crear respuesta con el CSV en bytes
        csv_content = output.getvalue()
        
        return StreamingResponse(
            io.BytesIO(csv_content.encode('utf-8')),
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=articulos_cuartiles_resultado.csv"}
        )
    
    except HTTPException:
        raise
    except Exception as err:
        logger.error(f"Error procesando CSV: {err}")
        raise HTTPException(status_code=500, detail=f"Error procesando el archivo CSV: {str(err)}")