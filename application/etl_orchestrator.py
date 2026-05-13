import logging
import os
import sys
from dotenv import load_dotenv
from domain.repositories.external_source_service import ExternalSourceService
from domain.repositories.journal_repository import JournalRepository


load_dotenv()
logger = logging.getLogger(__name__)


class ETLOrchestrator:

    def __init__(self, external_source: ExternalSourceService, journal_repo: JournalRepository):
        self.external_source = external_source
        self.journal_repo = journal_repo
        self.ror_id = os.getenv("ROR_ID")

    def _procesar_openalex(self, i, source):
        journal_id = source.get("id")
        issn_l = source.get("issn_l")

        if not journal_id:
            return None

        if issn_l and self.journal_repo.find_openalex_by_issn(issn_l):
            return None

        details = self.external_source.fetch_metrics(journal_id)
        if not details:
            return False

        saved = self.journal_repo.save_openalex(details)
        if saved:
            logger.info(f"({i+1}) {details.get('display_name')}")
            return True
        return False

    def run_etl(self):
        sources = self.external_source.fetch_journals()  # sin ror_id
        if not sources:
            logger.info("No se encontraron revistas en openalex")
            return

        guardadas = 0
        errores = 0
        total = len(sources)

        for i, source in enumerate(sources):
            resultado = None
            try:
                resultado = self._procesar_openalex(i, source)
            except Exception:
                exc = sys.exc_info()[1]
                logger.error(f"Error en {source.get('id')}: {exc}")
                errores += 1
                continue

            if resultado is True:
                guardadas += 1
            elif resultado is False:
                errores += 1

        logger.info(f"Listo - guardadas: {guardadas}, errores: {errores}")

        self.journal_repo.registrar_log(
            fuente="OPENALEX",
            query="all",
            estado="exitoso" if errores == 0 else "parcial",
            registros=guardadas,
            mensaje=f"guardadas: {guardadas}, errores: {errores}"
        )

    def _procesar_openalex_actualizar(self, i, source, total):
        journal_id = source.get("id")

        if not journal_id:
            return None

        details = self.external_source.fetch_metrics(journal_id)
        if not details:
            return False

        saved = self.journal_repo.save_openalex(details)
        if saved:
            logger.info(f"({i+1}/{total}) {details.get('display_name')}")
            return True
        return False

    def run_etl_openalex_actualizar(self):
        sources = self.external_source.fetch_journals()
        if not sources:
            logger.info("No se encontraron revistas en OpenAlex")
            return

        guardadas = 0
        errores = 0
        total = len(sources)

        logger.info(f"Iniciando actualizacion OpenAlex para {total} revistas")

        for i, source in enumerate(sources):
            try:
                resultado = self._procesar_openalex_actualizar(i, source, total)
                if resultado is True:
                    guardadas += 1
                elif resultado is False:
                    errores += 1
            except Exception:
                exc = sys.exc_info()[1]
                logger.error(f"Error en {source.get('id')}: {exc}")
                errores += 1

        logger.info(f"Actualizacion OpenAlex listo - guardadas: {guardadas}, errores: {errores}")

        self.journal_repo.registrar_log(
            fuente="OPENALEX_ACTUALIZACION",
            query="all",
            estado="exitoso" if errores == 0 else "parcial",
            registros=guardadas,
            mensaje=f"guardadas: {guardadas}, errores: {errores}"
        )

    def _procesar_scopus(self, i, source, total):
        issn = source.get("issn")
        if not issn:
            return None

        details = self.external_source.fetch_metrics(issn)
        if not details or not details.get("source_id"):
            return False

        saved = self.journal_repo.save_scopus(details)
        if saved:
            logger.info(f"({i+1}/{total}) {details.get('titulo')}")
            return True
        return False

    def run_etl_scopus(self):
        sources = self.external_source.fetch_journals()
        if not sources:
            logger.info("No se encontraron revistas en Scopus")
            return

        guardadas = 0
        errores = 0
        total = len(sources)

        for i, source in enumerate(sources):
            resultado = None
            try:
                resultado = self._procesar_scopus(i, source, total)
            except Exception:
                exc = sys.exc_info()[1]
                logger.error(f"Error en {source.get('issn')}: {exc}")
                errores += 1
                continue

            if resultado is True:
                guardadas += 1
            elif resultado is False:
                errores += 1

        logger.info(f"Scopus listo - guardadas: {guardadas}, errores: {errores}")

        self.journal_repo.registrar_log(
            fuente="SCOPUS",
            query=str(self.external_source.affiliation_ids),
            estado="exitoso" if errores == 0 else "parcial",
            registros=guardadas,
            mensaje=f"guardadas: {guardadas}, errores: {errores}"
        )

    def _procesar_scimago(self, i, row, total, anio):
        datos = self.external_source.parsear_revista(row, anio)

        if not datos.get("source_id"):
            return False

        saved = self.journal_repo.save_scimago(datos)
        if not saved:
            return False

        guardado_anual = self.journal_repo.save_scimago_anual(datos)
        if guardado_anual:
            logger.info(f"({i+1}/{total}) {datos.get('titulo')}")
            return True

        return False

    def run_etl_scimago(self):
        total_guardadas = 0
        total_errores = 0

        for anio in range(2018, 2026):
            rows = self.external_source.fetch_journals(anio)
            if not rows:
                logger.info(f"No se encontraron revistas en el CSV de SCImago {anio}")
                continue

            guardadas = 0
            errores = 0
            total = len(rows)

            logger.info(f"Procesando {total} filas del CSV {anio}")

            for i, row in enumerate(rows):
                resultado = None
                try:
                    resultado = self._procesar_scimago(i, row, total, anio)
                except Exception:
                    exc = sys.exc_info()[1]
                    logger.error(f"Error en fila {i} ({anio}): {exc}")
                    errores += 1
                    continue

                if resultado is True:
                    guardadas += 1
                elif resultado is False:
                    errores += 1

            logger.info(f"SCImago {anio} listo - guardadas: {guardadas}, errores: {errores}")
            total_guardadas += guardadas
            total_errores += errores

        self.journal_repo.registrar_log(
            fuente="SCIMAGO",
            query="CSV_2018-2025",
            estado="exitoso" if total_errores == 0 else "parcial",
            registros=total_guardadas,
            mensaje=f"guardadas: {total_guardadas}, errores: {total_errores}"
        )

    def run_etl_scimago_scraper(self, issns: list) -> dict:
        guardadas = 0
        errores = 0

        resultados = self.external_source.scrapear_issns(issns)

        for datos in resultados:
            metricas = datos.pop("metricas", [])
            datos.pop("issn_buscado", None)

            if not datos.get("source_id"):
                errores += 1
                continue

            saved = self.journal_repo.save_scimago(datos)
            if not saved:
                logger.error(f"Error guardando scimago record source_id={datos.get('source_id')}")
                errores += 1
                continue

            metricas_ok = 0
            for metrica in metricas:
                metrica["source_id"] = datos["source_id"]
                if self.journal_repo.save_scimago_anual(metrica):
                    metricas_ok += 1

            logger.info(f"Guardado: {datos.get('titulo')} — {metricas_ok} años de métricas")
            guardadas += 1

        no_encontradas = len(issns) - len(resultados)

        self.journal_repo.registrar_log(
            fuente="SCIMAGO_SCRAPER",
            query=",".join(issns[:10]) + ("..." if len(issns) > 10 else ""),
            estado="exitoso" if errores == 0 else "parcial",
            registros=guardadas,
            mensaje=f"guardadas: {guardadas}, errores: {errores}, no_encontradas: {no_encontradas}"
        )

        return {"guardadas": guardadas, "errores": errores, "no_encontradas": no_encontradas}

    def _procesar_scopus_excel(self, i, row, total):
        datos = self.external_source.parsear_revista(row)

        if not datos.get("source_id"):
            return False

        saved = self.journal_repo.save_scopus_excel(datos)
        if not saved:
            return False

        self.journal_repo.save_scopus_coverage(
            datos.get("source_id"),
            datos.get("coverage")
        )

        logger.info(f"({i+1}/{total}) {datos.get('titulo')}")
        return True

    def run_etl_scopus_excel(self):
        rows = self.external_source.fetch_journals()
        if not rows:
            logger.info("No se encontraron revistas en el Excel de Scopus")
            return

        guardadas = 0
        errores = 0
        total = len(rows)

        logger.info(f"Procesando {total} filas del Excel de Scopus")

        for i, row in enumerate(rows):
            resultado = None
            try:
                resultado = self._procesar_scopus_excel(i, row, total)
            except Exception:
                exc = sys.exc_info()[1]
                logger.error(f"Error en fila {i}: {exc}")
                errores += 1
                continue

            if resultado is True:
                guardadas += 1
            elif resultado is False:
                errores += 1

        logger.info(f"Scopus Excel listo - guardadas: {guardadas}, errores: {errores}")

        self.journal_repo.registrar_log(
            fuente="SCOPUS_EXCEL",
            query="scopus_Mar_2026.xlsx",
            estado="exitoso" if errores == 0 else "parcial",
            registros=guardadas,
            mensaje=f"guardadas: {guardadas}, errores: {errores}"
        )

    def _procesar_latindex(self, i, issns, total):
        issn, eissn = issns

        datos = {}
        issn_usado = None
        if issn:
            datos = self.external_source.fetch_metrics(issn)
            issn_usado = issn
        if not datos and eissn:
            datos = self.external_source.fetch_metrics(eissn)
            issn_usado = eissn

        if not datos:
            return None

        saved = self.journal_repo.save_latindex(datos)
        if saved:
            logger.info(f"({i+1}/{total}) {datos.get('titulo')}")
            return True
        return False

    def run_etl_latindex(self):
        issns_list = self.journal_repo.get_issns_scopus_excel()
        if not issns_list:
            logger.info("No se encontraron ISSNs en scopus_excelMar")
            return

        guardadas = 0
        errores = 0
        no_encontradas = 0
        total = len(issns_list)

        logger.info(f"Iniciando ETL Latindex para {total} ISSNs")

        for i, par in enumerate(issns_list):
            try:
                resultado = self._procesar_latindex(i, par, total)
                if resultado is True:
                   guardadas += 1
                elif resultado is False:
                    errores += 1
                else:
                    no_encontradas += 1
            except Exception:
                exc = sys.exc_info()[1]
                logger.error(f"Error en par {par}: {exc}")
                errores += 1

        logger.info(f"Latindex listo - guardadas: {guardadas}, no encontradas: {no_encontradas}, errores: {errores}")

        self.journal_repo.registrar_log(
            fuente="LATINDEX",
            query="scopus_excelMar",
            estado="exitoso" if errores == 0 else "parcial",
            registros=guardadas,
            mensaje=f"guardadas: {guardadas}, no encontradas: {no_encontradas}, errores: {errores}"
        )

    def _procesar_latindex_excel(self, i, row, total):
        datos = self.external_source.parsear_revista(row)

        if not datos.get("issn_busqueda"):
            # usar folio como clave si no hay ISSN
            if not datos.get("folio"):
                return False
            datos["issn_busqueda"] = f"FOLIO-{datos.get('folio')}"

        saved = self.journal_repo.save_latindex(datos)
        if saved:
            logger.info(f"({i+1}/{total}) {datos.get('titulo')}")
            return True
        return False

    def run_etl_latindex_excel(self):
        rows = self.external_source.fetch_journals()
        if not rows:
            logger.info("No se encontraron revistas en el Excel de Latindex")
            return

        guardadas = 0
        errores = 0
        total = len(rows)

        logger.info(f"Procesando {total} filas del Excel de Latindex")

        for i, row in enumerate(rows):
            resultado = None
            try:
                resultado = self._procesar_latindex_excel(i, row, total)
            except Exception:
                exc = sys.exc_info()[1]
                logger.error(f"Error en fila {i}: {exc}")
                errores += 1
                continue

            if resultado is True:
                guardadas += 1
            elif resultado is False:
                errores += 1

        logger.info(f"Latindex Excel listo - guardadas: {guardadas}, errores: {errores}")

        self.journal_repo.registrar_log(
            fuente="LATINDEX_EXCEL",
            query="latindex_completo.xlsx",
            estado="exitoso" if errores == 0 else "parcial",
            registros=guardadas,
            mensaje=f"guardadas: {guardadas}, errores: {errores}"
        )

    def _procesar_issn_portal(self, i, issn, total):
        datos = self.external_source.fetch_metrics(issn)
        if not datos:
            return None

        saved = self.journal_repo.save_issn_portal(datos)
        if saved:
            logger.info(f"({i+1}/{total}) {datos.get('titulo')}")
            return True
        return False

    def run_etl_issn_portal(self):
        issns = self.journal_repo.get_todos_issns()
        if not issns:
            logger.info("No se encontraron ISSNs pendientes para portal ISSN")
            return

        guardadas = 0
        errores = 0
        no_encontradas = 0
        total = len(issns)

        logger.info(f"Iniciando ETL portal ISSN para {total} ISSNs")

        for i, issn in enumerate(issns):
            try:
                resultado = self._procesar_issn_portal(i, issn, total)
                if resultado is True:
                    guardadas += 1
                elif resultado is False:
                    errores += 1
                else:
                    no_encontradas += 1
            except Exception:
                exc = sys.exc_info()[1]
                logger.error(f"Error en ISSN {issn}: {exc}")
                errores += 1

        logger.info(f"Portal ISSN listo - guardadas: {guardadas}, no encontradas: {no_encontradas}, errores: {errores}")

        self.journal_repo.registrar_log(
            fuente="ISSN_PORTAL",
            query="todos_issns",
            estado="exitoso" if errores == 0 else "parcial",
            registros=guardadas,
            mensaje=f"guardadas: {guardadas}, no encontradas: {no_encontradas}, errores: {errores}"
    )
    
    def _procesar_issn_portal_actualizar(self, i, issn, total):
        datos = self.external_source.fetch_metrics(issn)
        if not datos:
            return None

        saved = self.journal_repo.save_issn_portal(datos)
        if saved:
            logger.info(f"({i+1}/{total}) {datos.get('titulo')}")
            return True
        return False

    def run_etl_issn_portal_actualizar(self):
        issns = self.journal_repo.get_todos_issns()
        if not issns:
            logger.info("No se encontraron ISSNs para actualizar en portal ISSN")
            return

        guardadas = 0
        errores = 0
        no_encontradas = 0
        total = len(issns)

        logger.info(f"Iniciando actualizacion portal ISSN para {total} ISSNs")

        for i, issn in enumerate(issns):
            try:
                resultado = self._procesar_issn_portal_actualizar(i, issn, total)
                if resultado is True:
                    guardadas += 1
                elif resultado is False:
                    errores += 1
                else:
                    no_encontradas += 1
            except Exception:
                exc = sys.exc_info()[1]
                logger.error(f"Error en ISSN {issn}: {exc}")
                errores += 1

        logger.info(f"Actualizacion portal ISSN listo - guardadas: {guardadas}, no encontradas: {no_encontradas}, errores: {errores}")

        self.journal_repo.registrar_log(
            fuente="ISSN_PORTAL_ACTUALIZACION",
            query="todos_issns",
            estado="exitoso" if errores == 0 else "parcial",
            registros=guardadas,
            mensaje=f"guardadas: {guardadas}, no encontradas: {no_encontradas}, errores: {errores}"
        )
        
    def _procesar_doaj(self, i, row, total):
        datos = self.external_source.parsear_revista(row)

        if not datos.get("doaj_id"):
            if i < 3:
                logger.error(f"doaj_id vacio en fila {i}: {datos}")
            return False

        saved = self.journal_repo.save_doaj(datos)
        if saved:
            logger.info(f"({i+1}/{total}) {datos.get('titulo')}")
            return True
        return False

    def run_etl_doaj(self):
        rows = self.external_source.fetch_journals()
        if not rows:
            logger.info("No se encontraron revistas en DOAJ")
            return

        guardadas = 0
        errores = 0
        total = len(rows)

        logger.info(f"Procesando {total} revistas de DOAJ")

        for i, row in enumerate(rows):
            resultado = None
            try:
                resultado = self._procesar_doaj(i, row, total)
            except Exception:
                exc = sys.exc_info()[1]
                logger.error(f"Error en fila {i}: {exc}")
                errores += 1
                continue

            if resultado is True:
                guardadas += 1
            elif resultado is False:
                errores += 1

        logger.info(f"DOAJ listo - guardadas: {guardadas}, errores: {errores}")

        self.journal_repo.registrar_log(
            fuente="DOAJ",
            query="all",
            estado="exitoso" if errores == 0 else "parcial",
            registros=guardadas,
            mensaje=f"guardadas: {guardadas}, errores: {errores}"
        )