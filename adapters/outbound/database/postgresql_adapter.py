import psycopg2
import psycopg2.extras
import json
import logging
import os
from typing import Optional
from dotenv import load_dotenv
from domain.repositories.journal_repository import JournalRepository

load_dotenv()
logger = logging.getLogger(__name__)


class PostgreSQLJournalRepository(JournalRepository):

    def __init__(self):
        self.connection_url = os.getenv("DATABASE_URL")
        self.conn = None

    def conectar(self):
        try:
            self.conn = psycopg2.connect(self.connection_url)
            logger.info("conexion establecida")
        except psycopg2.Error as err:
            logger.error(f"error al conectar: {err}")
            raise

    def desconectar(self):
        if self.conn:
            self.conn.close()

    def find_by_issn(self, issn: str) -> Optional[dict]:
        try:
            with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("""
                    SELECT o.* FROM openalex_records o
                    JOIN revista_issn_index i ON o.id = i.openalex_record_id
                    WHERE i.issn = %s
                    LIMIT 1
                """, (issn,))
                row = cur.fetchone()
                return dict(row) if row else None
        except psycopg2.Error as err:
            logger.error(f"error buscando issn {issn}: {err}")
            return None

    def find_by_id(self, journal_id: int) -> Optional[dict]:
        try:
            with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("SELECT * FROM openalex_records WHERE id = %s", (journal_id,))
                row = cur.fetchone()
                return dict(row) if row else None
        except psycopg2.Error as err:
            logger.error(f"error buscando id {journal_id}: {err}")
            return None

    def save(self, journal: dict) -> dict:
        try:
            with self.conn.cursor() as cur:
                country_name = self._get_country_name(journal.get("country_code"))
                openalex_id = journal.get("id", "").replace("https://openalex.org/", "")

                cur.execute("""
                    INSERT INTO openalex_records (
                        openalex_id, issn_l, issn, display_name, alternate_titles,
                        country_code, country_name, homepage_url, is_oa, is_in_doaj,
                        type, host_organization, host_organization_name,
                        first_publication_year, last_publication_year,
                        works_count, cited_by_count, h_index, i10_index,
                        mean_citedness_2yr, topics, counts_by_year, ods, raw_data
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s
                    )
                    ON CONFLICT (openalex_id) DO UPDATE SET
                        display_name = EXCLUDED.display_name,
                        works_count = EXCLUDED.works_count,
                        cited_by_count = EXCLUDED.cited_by_count,
                        h_index = EXCLUDED.h_index,
                        counts_by_year = EXCLUDED.counts_by_year,
                        raw_data = EXCLUDED.raw_data,
                        extraido_en = NOW()
                    RETURNING id
                """, (
                    openalex_id,
                    journal.get("issn_l"),
                    json.dumps(journal.get("issn")),
                    journal.get("display_name"),
                    json.dumps(journal.get("alternate_titles")),
                    journal.get("country_code"),
                    country_name,
                    journal.get("homepage_url"),
                    journal.get("is_oa"),
                    journal.get("is_in_doaj"),
                    journal.get("type"),
                    journal.get("host_organization"),
                    journal.get("host_organization_name"),
                    journal.get("first_publication_year"),
                    journal.get("last_publication_year"),
                    journal.get("works_count"),
                    journal.get("cited_by_count"),
                    journal.get("summary_stats", {}).get("h_index"),
                    journal.get("summary_stats", {}).get("i10_index"),
                    journal.get("summary_stats", {}).get("2yr_mean_citedness"),
                    json.dumps(journal.get("topics")),
                    json.dumps(journal.get("counts_by_year")),
                    json.dumps(journal.get("sustainable_development_goals")),
                    json.dumps(journal),
                ))

                result = cur.fetchone()
                record_id = result[0]

                issn_l = journal.get("issn_l")
                display_name = journal.get("display_name")
                issns = journal.get("issn") or []

                for issn in issns:
                    cur.execute("""
                        INSERT INTO revista_issn_index (issn, openalex_record_id, issn_l, display_name)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (issn) DO NOTHING
                    """, (issn, record_id, issn_l, display_name))

                if issn_l and issn_l not in issns:
                    cur.execute("""
                        INSERT INTO revista_issn_index (issn, openalex_record_id, issn_l, display_name)
                        VALUES (%s, %s, %s, %s)
                        ON CONFLICT (issn) DO NOTHING
                    """, (issn_l, record_id, issn_l, display_name))

                self.conn.commit()
                journal["id"] = record_id
                return journal

        except psycopg2.Error as err:
            self.conn.rollback()
            logger.error(f"error guardando revista: {err}")
            return {}

    def registrar_log(self, fuente: str, query: str, estado: str,
                      registros: int = 0, mensaje: str = None):
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO log_extraccion (fuente, query, estado, registros, mensaje)
                    VALUES (%s, %s, %s, %s, %s)
                """, (fuente, query, estado, registros, mensaje))
                self.conn.commit()
        except psycopg2.Error as err:
            logger.error(f"error en log: {err}")

    def _get_country_name(self, code: str) -> Optional[str]:
        if not code:
            return None
        try:
            with self.conn.cursor() as cur:
                cur.execute("SELECT nombre_es FROM pais WHERE codigo = %s", (code.upper(),))
                row = cur.fetchone()
                return row[0] if row else code
        except psycopg2.Error:
            return code

    def save_scopus(self, journal: dict) -> dict:
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO scopus_records (
                        source_id, issn, eissn, titulo, editorial,
                        cobertura_inicio, cobertura_fin, open_access,
                        sjr, sjr_anio, snip, snip_anio,
                        cite_score, cite_score_anio,
                        areas_tematicas, datos_anuales, raw_data
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s, %s, %s, %s
                    )
                    ON CONFLICT (source_id) DO UPDATE SET
                        sjr = EXCLUDED.sjr,
                        snip = EXCLUDED.snip,
                        cite_score = EXCLUDED.cite_score,
                        areas_tematicas = EXCLUDED.areas_tematicas,
                        datos_anuales = EXCLUDED.datos_anuales,
                        raw_data = EXCLUDED.raw_data,
                        extraido_en = NOW()
                    RETURNING id
                """, (
                    journal.get("source_id"),
                    journal.get("issn"),
                    journal.get("eissn"),
                    journal.get("titulo"),
                    journal.get("editorial"),
                    journal.get("cobertura_inicio"),
                    journal.get("cobertura_fin"),
                    journal.get("open_access"),
                    journal.get("sjr"),
                    journal.get("sjr_anio"),
                    journal.get("snip"),
                    journal.get("snip_anio"),
                    journal.get("cite_score"),
                    journal.get("cite_score_anio"),
                    json.dumps(journal.get("areas_tematicas")),
                    json.dumps(journal.get("datos_anuales")),
                    json.dumps(journal.get("raw_data")),
                ))

                result = cur.fetchone()
                self.conn.commit()
                journal["id"] = result[0]
                return journal

        except psycopg2.Error as err:
            self.conn.rollback()
            logger.error(f"error guardando scopus: {err}")
            return {}

    def save_scimago(self, journal: dict) -> dict:
        # guarda datos fijos de la revista en scimago_records
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO scimago_records (
                        source_id, titulo, tipo, issn_print, eissn,
                        editorial, pais, region, open_access, coverage, areas_tematicas
                    ) VALUES (
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s
                    )
                    ON CONFLICT (source_id) DO UPDATE SET
                        titulo = EXCLUDED.titulo,
                        tipo = EXCLUDED.tipo,
                        issn_print = EXCLUDED.issn_print,
                        eissn = EXCLUDED.eissn,
                        editorial = EXCLUDED.editorial,
                        pais = EXCLUDED.pais,
                        region = EXCLUDED.region,
                        open_access = EXCLUDED.open_access,
                        coverage = EXCLUDED.coverage,
                        areas_tematicas = EXCLUDED.areas_tematicas,
                        extraido_en = NOW()
                    RETURNING id
                """, (
                    journal.get("source_id"),
                    journal.get("titulo"),
                    journal.get("tipo"),
                    journal.get("issn_print"),
                    journal.get("eissn"),
                    journal.get("editorial"),
                    journal.get("pais"),
                    journal.get("region"),
                    journal.get("open_access"),
                    journal.get("coverage"),
                    json.dumps(journal.get("areas_tematicas")),
                ))

                result = cur.fetchone()
                self.conn.commit()
                journal["id"] = result[0]
                return journal

        except psycopg2.Error as err:
            self.conn.rollback()
            logger.error(f"error guardando scimago: {err}")
            return {}

    def save_scimago_anual(self, journal: dict) -> bool:
        # guarda métricas anuales en scimago_anual
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO scimago_anual (
                        source_id, anio, cuartil, sjr, h_index,
                        total_docs, total_docs_3years, total_citas_3years,
                        citas_por_doc, categorias
                    ) VALUES (
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s
                    )
                    ON CONFLICT (source_id, anio) DO UPDATE SET
                        cuartil = EXCLUDED.cuartil,
                        sjr = EXCLUDED.sjr,
                        h_index = EXCLUDED.h_index,
                        total_docs = EXCLUDED.total_docs,
                        total_docs_3years = EXCLUDED.total_docs_3years,
                        total_citas_3years = EXCLUDED.total_citas_3years,
                        citas_por_doc = EXCLUDED.citas_por_doc,
                        categorias = EXCLUDED.categorias
                    RETURNING id
                """, (
                    journal.get("source_id"),
                    journal.get("anio"),
                    journal.get("cuartil"),
                    journal.get("sjr"),
                    journal.get("h_index"),
                    journal.get("total_docs"),
                    journal.get("total_docs_3years"),
                    journal.get("total_citas_3years"),
                    journal.get("citas_por_doc"),
                    json.dumps(journal.get("categorias")),
                ))

                self.conn.commit()
                return True

        except psycopg2.Error as err:
            self.conn.rollback()
            logger.error(f"error guardando scimago_anual: {err}")
            return False
        

    def find_scimago_by_issn(self, issn: str) -> Optional[dict]:
        try:
            cur = self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            cur.execute("""
                SELECT 
                    r.source_id, r.titulo, r.tipo, r.issn_print, r.eissn,
                    r.editorial, r.pais, r.region, r.open_access, r.coverage,
                    r.areas_tematicas,
                    json_agg(
                        json_build_object(
                            'anio', a.anio,
                            'cuartil', a.cuartil,
                            'sjr', a.sjr,
                            'h_index', a.h_index,
                            'total_docs', a.total_docs,
                            'total_docs_3years', a.total_docs_3years,
                            'total_citas_3years', a.total_citas_3years,
                            'citas_por_doc', a.citas_por_doc,
                            'categorias', a.categorias
                        ) ORDER BY a.anio
                    ) AS metricas_anuales
                FROM scimago_records r
                JOIN scimago_anual a ON r.source_id = a.source_id
                WHERE r.issn_print = %s OR r.eissn = %s
                GROUP BY r.source_id, r.titulo, r.tipo, r.issn_print, r.eissn,
                         r.editorial, r.pais, r.region, r.open_access, r.coverage,
                         r.areas_tematicas
            """, (issn, issn))
            row = cur.fetchone()
            cur.close()
            return dict(row) if row else None
        except psycopg2.Error as err:
            logger.error(f"error buscando scimago por issn {issn}: {err}")
            return None