import psycopg2
import psycopg2.extras
import json
import logging
import os
from typing import Optional, List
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
            self.conn = psycopg2.connect(self.connection_url, options="-c client_encoding=UTF8")
            logger.info("conexion establecida")
        except psycopg2.Error as err:
            logger.error(f"error al conectar: {err}")
            raise

    def desconectar(self):
        if self.conn:
            self.conn.close()

    def find_openalex_by_issn(self, issn: str) -> Optional[dict]:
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

    def find_openalex_by_id(self, journal_id: int) -> Optional[dict]:
        try:
            with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("SELECT * FROM openalex_records WHERE id = %s", (journal_id,))
                row = cur.fetchone()
                return dict(row) if row else None
        except psycopg2.Error as err:
            logger.error(f"error buscando id {journal_id}: {err}")
            return None

    def save_openalex(self, journal: dict) -> dict:
        try:
            with self.conn.cursor() as cur:
                country_name = self._get_country_name(journal.get("country_code"))
                openalex_id = journal.get("id", "").replace("https://openalex.org/", "")

                apc_list = journal.get("apc_list") or {}
                apc_usd_raw = journal.get("apc_usd") or {}
                apc_usd = apc_usd_raw if isinstance(apc_usd_raw, dict) else {}
                apc_usd_value = apc_usd_raw if isinstance(apc_usd_raw, int) else apc_usd.get("value")

                cur.execute("""
                    INSERT INTO openalex_records (
                        openalex_id, issn_l, issn, display_name, alternate_titles,
                        country_code, country_name, homepage_url, is_oa, is_in_doaj,
                        type, host_organization, host_organization_name,
                        first_publication_year, last_publication_year,
                        works_count, cited_by_count, h_index, i10_index,
                        mean_citedness_2yr, topics, counts_by_year, ods,
                        apc_usd, apc_moneda, apc_precio, raw_data
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s, %s
                    )
                    ON CONFLICT (openalex_id) DO UPDATE SET
                        display_name = EXCLUDED.display_name,
                        works_count = EXCLUDED.works_count,
                        cited_by_count = EXCLUDED.cited_by_count,
                        h_index = EXCLUDED.h_index,
                        counts_by_year = EXCLUDED.counts_by_year,
                        apc_usd = EXCLUDED.apc_usd,
                        apc_moneda = EXCLUDED.apc_moneda,
                        apc_precio = EXCLUDED.apc_precio,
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
                    apc_usd_value,
                    apc_list.get("currency"),
                    apc_list.get("value"),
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
            logger.error(f"error guardando revista openalex: {err}")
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
        

    def find_revista_by_issn(self, issn: str, anio: Optional[int] = None) -> Optional[dict]:
        try:
            issn_limpio = issn.replace('-', '').strip()
            issn_limpio = issn_limpio.zfill(8)  # rellenar con ceros a la izquierda hasta 8 dígitos
            issn_con_guion = f"{issn_limpio[:4]}-{issn_limpio[4:]}" if len(issn_limpio) == 8 else issn_limpio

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
                    ) AS metricas_anuales,
                    l.organismo_responsable,
                    l.naturaleza_publicacion,
                    l.indizaciones,
                    l.derechos_uso,
                    l.arbitrada,
                    l.notas,
                    l.frecuencia,
                    (
                        SELECT json_agg(json_build_object(
                            'anio_inicio', sc.anio_inicio,
                            'anio_fin', sc.anio_fin
                        ))
                        FROM scopus_coverage sc
                        JOIN scopus_excelmar se ON sc.source_id = se.source_id
                        WHERE se.issn IN (%s, %s) OR se.eissn IN (%s, %s)
                    ) AS cobertura
                FROM scimago_records r
                JOIN scimago_anual a ON r.source_id = a.source_id
                LEFT JOIN latindex_records l ON (
                    l.issn_busqueda IN (%s, %s)
                    OR l.issn IN (%s, %s)
                )
                WHERE r.issn_print IN (%s, %s) OR r.eissn IN (%s, %s)
                GROUP BY r.source_id, r.titulo, r.tipo, r.issn_print, r.eissn,
                    r.editorial, r.pais, r.region, r.open_access, r.coverage,
                    r.areas_tematicas,
                    l.organismo_responsable, l.naturaleza_publicacion,
                    l.indizaciones, l.derechos_uso, l.arbitrada, l.notas,
                    l.frecuencia
            """, (
                issn_limpio, issn_con_guion, issn_limpio, issn_con_guion,
                issn_limpio, issn_con_guion, issn_limpio, issn_con_guion,
                issn_limpio, issn_con_guion, issn_limpio, issn_con_guion
            ))
            row = cur.fetchone()
            cur.close()

            if not row:
                return None

            resultado = dict(row)

            indizaciones_raw = resultado.get("indizaciones")
            if indizaciones_raw:
                try:
                    resultado["indizaciones"] = json.loads(indizaciones_raw)
                except (ValueError, TypeError):
                    resultado["indizaciones"] = [i.strip() for i in indizaciones_raw.split('\n') if i.strip()]

            if anio is not None and resultado.get("metricas_anuales"):
                metricas = resultado["metricas_anuales"]
                metrica = next((m for m in metricas if m.get("anio") == anio), None)
                if not metrica:
                    anteriores = [m for m in metricas if m.get("anio") and m["anio"] <= anio]
                    metrica = max(anteriores, key=lambda m: m["anio"]) if anteriores else None
                if not metrica:
                    metrica = max(metricas, key=lambda m: m.get("anio", 0), default=None)
                resultado["metrica_del_anio"] = metrica
                resultado["anio_consultado"] = anio
                resultado["anio_encontrado"] = metrica["anio"] if metrica else None

                        # Buscar APC
            apc_usd = None
            apc_fuente = None

            # Primero intentar OpenAlex
            cur2 = self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            cur2.execute("""
                SELECT o.apc_usd
                FROM openalex_records o
                JOIN revista_issn_index i ON o.id = i.openalex_record_id
                WHERE i.issn IN (%s, %s)
                AND o.apc_usd IS NOT NULL
                LIMIT 1
            """, (issn_limpio, issn_con_guion))
            oa_row = cur2.fetchone()
            cur2.close()

            if oa_row and oa_row.get("apc_usd"):
                apc_usd = oa_row["apc_usd"]
                apc_fuente = "OpenAlex"
            else:
                # Intentar DOAJ
                cur3 = self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
                cur3.execute("""
                    SELECT apc_max
                    FROM doaj_records
                    WHERE eissn IN (%s, %s) OR pissn IN (%s, %s)
                    AND apc_max IS NOT NULL
                    LIMIT 1
                """, (issn_limpio, issn_con_guion, issn_limpio, issn_con_guion))
                doaj_row = cur3.fetchone()
                cur3.close()

                if doaj_row and doaj_row.get("apc_max"):
                    try:
                        from forex_python.converter import CurrencyRates
                        c = CurrencyRates()
                        apc_texto = doaj_row["apc_max"].strip()
                        # intentar extraer valor numérico y moneda
                        import re
                        match = re.search(r'(\d+(?:\.\d+)?)\s*([A-Z]{3})', apc_texto)
                        if match:
                            valor = float(match.group(1))
                            moneda = match.group(2)
                            if moneda == "USD":
                                apc_usd = int(valor)
                            else:
                                apc_usd = int(c.convert(moneda, 'USD', valor))
                            apc_fuente = "DOAJ"
                    except Exception as err:
                        logger.error(f"error convirtiendo APC: {err}")

            resultado["apc_usd"] = apc_usd

            resultado["fuentes"] = {
                "source_id": "SCImago",
                "titulo": "SCImago",
                "tipo": "SCImago",
                "issn_print": "SCImago",
                "eissn": "SCImago",
                "editorial": "SCImago",
                "pais": "SCImago",
                "region": "SCImago",
                "open_access": "SCImago",
                "coverage": "SCImago",
                "areas_tematicas": "SCImago",
                "metricas_anuales": "SCImago",
                "organismo_responsable": "Latindex",
                "naturaleza_publicacion": "Latindex",
                "indizaciones": "Latindex",
                "derechos_uso": "Latindex",
                "arbitrada": "Latindex",
                "notas": "Latindex",
                "frecuencia": "Latindex",
                "cobertura": "Scopus",
                "apc_usd": apc_fuente if apc_fuente else "No disponible"
            }

            return resultado

        except psycopg2.Error as err:
            logger.error(f"error buscando revista por issn {issn}: {err}")
            return None


    def search_revistas_by_nombre(self, q: str, limit: int = 20) -> List[dict]:
        try:
            with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("""
                    SELECT source_id, titulo, issn_print, eissn, editorial, pais, areas_tematicas
                    FROM scimago_records
                    WHERE titulo ILIKE %s
                    ORDER BY titulo
                    LIMIT %s
                """, (f"%{q}%", limit))
                rows = cur.fetchall()
                return [dict(r) for r in rows]
        except psycopg2.Error as err:
            logger.error(f"error buscando revistas por nombre '{q}': {err}")
            return []

    def save_scopus_excel(self, journal: dict) -> bool:
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO scopus_excelMar (
                        source_id, titulo, issn, eissn, activa, coverage,
                        descontinuada_scopus, idiomas, medline, open_access,
                        articles_in_press, source_type, editorial,
                        asjc_codes, areas_tematicas
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s,
                        %s, %s, %s,
                        %s, %s
                    )
                    ON CONFLICT (source_id) DO UPDATE SET
                        titulo = EXCLUDED.titulo,
                        issn = EXCLUDED.issn,
                        eissn = EXCLUDED.eissn,
                        activa = EXCLUDED.activa,
                        coverage = EXCLUDED.coverage,
                        descontinuada_scopus = EXCLUDED.descontinuada_scopus,
                        idiomas = EXCLUDED.idiomas,
                        medline = EXCLUDED.medline,
                        open_access = EXCLUDED.open_access,
                        articles_in_press = EXCLUDED.articles_in_press,
                        source_type = EXCLUDED.source_type,
                        editorial = EXCLUDED.editorial,
                        asjc_codes = EXCLUDED.asjc_codes,
                        areas_tematicas = EXCLUDED.areas_tematicas,
                        extraido_en = NOW()
                """, (
                    journal.get("source_id"),
                    journal.get("titulo"),
                    journal.get("issn"),
                    journal.get("eissn"),
                    journal.get("activa"),
                    journal.get("coverage"),
                    journal.get("descontinuada"),
                    journal.get("idiomas"),
                    journal.get("medline"),
                    journal.get("open_access"),
                    journal.get("articles_in_press"),
                    journal.get("source_type"),
                    journal.get("editorial"),
                    journal.get("asjc_codes"),
                    json.dumps(journal.get("areas_tematicas")),
               ))
            self.conn.commit()
            return True
        except psycopg2.Error as err:
            self.conn.rollback()
            logger.error(f"error guardando scopus_excel: {err}")
            return False
        
    def save_latindex(self, journal: dict) -> bool:
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO latindex_records (
                        issn_busqueda, folio, titulo, titulo_abreviado, pais, pais_revista,
                        situacion, anio_inicio, anio_termino, frecuencia, otros_titulos, issn,
                        idioma, tema, subtema, organismo_responsable, editorial,
                        ciudad, estado_provincia, correo, datos_contacto,
                        naturaleza_publicacion, naturaleza_organismo, indizaciones,
                        derechos_uso, cargos, arbitrada, acceso_abierto,
                        centro_acopio, fecha_ingreso, fecha_modificacion,
                        notas, titulo_anterior, titulo_posterior
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s,
                        %s, %s, %s,
                        %s, %s, %s, %s,
                        %s, %s, %s,
                        %s, %s, %s
                    )
                    ON CONFLICT (issn_busqueda) DO UPDATE SET
                        titulo = EXCLUDED.titulo,
                        situacion = EXCLUDED.situacion,
                        indizaciones = EXCLUDED.indizaciones,
                        naturaleza_publicacion = EXCLUDED.naturaleza_publicacion,
                        naturaleza_organismo = EXCLUDED.naturaleza_organismo,
                        derechos_uso = EXCLUDED.derechos_uso,
                        arbitrada = EXCLUDED.arbitrada,
                        acceso_abierto = EXCLUDED.acceso_abierto,
                        fecha_modificacion = EXCLUDED.fecha_modificacion,
                        notas = EXCLUDED.notas,
                        titulo_anterior = EXCLUDED.titulo_anterior,
                        titulo_posterior = EXCLUDED.titulo_posterior,
                        extraido_en = NOW()
                """, (
                    journal.get("issn_busqueda"),
                    journal.get("folio"),
                    journal.get("titulo"),
                    journal.get("titulo_abreviado"),
                    journal.get("pais"),
                    journal.get("pais_revista"),
                    journal.get("situacion"),
                    journal.get("anio_inicio"),
                    journal.get("anio_termino"),
                    journal.get("frecuencia"),
                    journal.get("otros_titulos"),
                    journal.get("issn"),
                    journal.get("idioma"),
                    journal.get("tema"),
                    journal.get("subtema"),
                    journal.get("organismo_responsable"),
                    journal.get("editorial"),
                    journal.get("ciudad"),
                    journal.get("estado_provincia"),
                    journal.get("correo"),
                    journal.get("datos_contacto"),
                    journal.get("naturaleza_publicacion"),
                    journal.get("naturaleza_organismo"),
                    json.dumps(journal.get("indizaciones"), ensure_ascii=False) if isinstance(journal.get("indizaciones"), list) else journal.get("indizaciones"),
                    journal.get("derechos_uso"),
                    journal.get("cargos"),
                    journal.get("arbitrada"),
                    journal.get("acceso_abierto"),
                    journal.get("centro_acopio"),
                    journal.get("fecha_ingreso"),
                    journal.get("fecha_modificacion"),
                    journal.get("notas"),
                    journal.get("titulo_anterior"),
                    journal.get("titulo_posterior"),
                ))
                self.conn.commit()
                return True
        except psycopg2.Error as err:
            self.conn.rollback()
            logger.error(f"error guardando latindex: {err}")
            return False
        
    def get_issns_scopus_excel(self) -> List[tuple]:
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    SELECT DISTINCT
                        CONCAT(LEFT(s.issn_print, 4), '-', RIGHT(s.issn_print, 4)),
                        CONCAT(LEFT(s.eissn, 4), '-', RIGHT(s.eissn, 4))
                    FROM scimago_records s
                    WHERE s.pais IN (
                        'Spain', 'Portugal', 'Colombia', 'Mexico', 'Brazil',
                        'Argentina', 'Chile', 'Peru', 'Venezuela', 'Ecuador',
                        'Cuba', 'Uruguay', 'Costa Rica', 'Bolivia', 'Paraguay',
                        'Puerto Rico', 'Trinidad and Tobago', 'Guyana', 'Jamaica'
                    )
                    AND (s.issn_print IS NOT NULL OR s.eissn IS NOT NULL)
                    AND NOT EXISTS (
                        SELECT 1 FROM latindex_records l
                        WHERE l.issn_busqueda = CONCAT(LEFT(s.issn_print, 4), '-', RIGHT(s.issn_print, 4))
                        OR l.issn_busqueda = CONCAT(LEFT(s.eissn, 4), '-', RIGHT(s.eissn, 4))
                    )
                """)
                rows = cur.fetchall()
                return [(row[0], row[1]) for row in rows]
        except psycopg2.Error as err:
            logger.error(f"error obteniendo ISSNs de scopus_excelMar: {err}")
            return []
        
    def save_scopus_coverage(self, source_id: str, coverage: str) -> bool:
        if not coverage or not source_id:
            return False
        try:
            rangos = []
            for parte in coverage.split(';'):
                parte = parte.strip()
                if not parte:
                    continue
                if '-' in parte:
                    anios = parte.split('-')
                    try:
                        anio_inicio = int(anios[0].strip())
                        anio_fin = int(anios[1].strip())
                        rangos.append((source_id, anio_inicio, anio_fin))
                    except:
                        pass
                else:
                    try:
                        anio = int(parte.strip())
                        rangos.append((source_id, anio, anio))
                    except:
                        pass

            with self.conn.cursor() as cur:
                for rango in rangos:
                    cur.execute("""
                        INSERT INTO scopus_coverage (source_id, anio_inicio, anio_fin)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (source_id, anio_inicio, anio_fin) DO NOTHING
                    """, rango)
            self.conn.commit()
            return True
        except psycopg2.Error as err:
            self.conn.rollback()
            logger.error(f"error guardando coverage {source_id}: {err}")
            return False
        
    def save_issn_portal(self, journal: dict) -> bool:
        try:
            issn_busqueda = journal.get("issn_busqueda")

            nuevos = {
                "titulo": journal.get("titulo"),
                "tipo": journal.get("tipo"),
                "frecuencia": journal.get("frecuencia"),
                "estado": journal.get("estado"),
                "pais": journal.get("pais"),
                "idioma": journal.get("idioma"),
                "subjects": journal.get("subjects"),
                "archival_status": journal.get("archival_status"),
                "fecha_modificacion": journal.get("fecha_modificacion"),
            }

            with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute("""
                    SELECT titulo, tipo, frecuencia, estado, pais, idioma,
                       subjects, archival_status, fecha_modificacion, issn
                    FROM issn_portal_records WHERE issn_busqueda = %s
                """, (issn_busqueda,))
                existente = cur.fetchone()

            if existente:
                issn = existente.get("issn")
                for campo, valor_nuevo in nuevos.items():
                    valor_anterior = existente.get(campo)
                    if str(valor_anterior) != str(valor_nuevo) and not (valor_anterior is None and valor_nuevo is None):
                        self.registrar_cambio(issn_busqueda, issn, "ISSN_PORTAL", campo, valor_anterior, valor_nuevo)

                with self.conn.cursor() as cur:
                    cur.execute("""
                        UPDATE issn_portal_records SET
                            titulo = %s, tipo = %s, frecuencia = %s,
                            estado = %s, pais = %s, idioma = %s,
                            subjects = %s, archival_status = %s,
                            fecha_modificacion = %s, extraido_en = NOW()
                        WHERE issn_busqueda = %s
                        """, (
                        nuevos["titulo"], nuevos["tipo"], nuevos["frecuencia"],
                        nuevos["estado"], nuevos["pais"], nuevos["idioma"],
                        nuevos["subjects"], nuevos["archival_status"],
                        nuevos["fecha_modificacion"], issn_busqueda
                    ))
            else:
                with self.conn.cursor() as cur:
                    cur.execute("""
                        INSERT INTO issn_portal_records (
                            issn_busqueda, issn, issn_l, titulo, tipo, frecuencia,
                            fechas_publicacion, estado, pais, idioma, subjects,
                            archival_status, fecha_creacion, fecha_modificacion, centro_responsable
                        ) VALUES (
                            %s, %s, %s, %s, %s, %s,
                            %s, %s, %s, %s, %s,
                            %s, %s, %s, %s
                        )
                        """, (
                        issn_busqueda,
                        journal.get("issn"),
                        journal.get("issn_l"),
                        nuevos["titulo"], nuevos["tipo"], nuevos["frecuencia"],
                        journal.get("fechas_publicacion"),
                        nuevos["estado"], nuevos["pais"], nuevos["idioma"],
                        nuevos["subjects"], nuevos["archival_status"],
                        journal.get("fecha_creacion"),
                        nuevos["fecha_modificacion"],
                        journal.get("centro_responsable"),
                        ))

            self.conn.commit()

            covered_by = journal.get("covered_by", [])
            if covered_by:
                self.save_fuente_cobertura(issn_busqueda, covered_by)

            return True

        except psycopg2.Error as err:
            self.conn.rollback()
            logger.error(f"error guardando issn_portal: {err}")
            return False

    def save_fuente_cobertura(self, issn_busqueda: str, covered_by: list) -> bool:
        try:
            with self.conn.cursor() as cur:
                for fuente in covered_by:
                    nombre = fuente.get("nombre")
                    url = fuente.get("url")

                    if not nombre:
                        continue

                    cur.execute("""
                        INSERT INTO fuente (nombre)
                        VALUES (%s)
                        ON CONFLICT (nombre) DO NOTHING
                    """, (nombre,))

                    cur.execute("SELECT id FROM fuente WHERE nombre = %s", (nombre,))
                    row = cur.fetchone()
                    if not row:
                        continue
                    fuente_id = row[0]

                    cur.execute("""
                        INSERT INTO fuente_cobertura (issn_busqueda, fuente_id, url)
                        VALUES (%s, %s, %s)
                        ON CONFLICT (issn_busqueda, fuente_id) DO UPDATE SET
                            url = EXCLUDED.url
                    """, (issn_busqueda, fuente_id, url))

            self.conn.commit()
            return True
        except psycopg2.Error as err:
            self.conn.rollback()
            logger.error(f"error guardando fuente_cobertura: {err}")
            return False
        

    def get_todos_issns(self) -> List[str]:
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    SELECT DISTINCT issn FROM (
                        SELECT issn_l AS issn FROM openalex_records WHERE issn_l IS NOT NULL
                        UNION
                        SELECT issn FROM scopus_records WHERE issn IS NOT NULL
                        UNION
                        SELECT eissn FROM scopus_records WHERE eissn IS NOT NULL
                        UNION
                        SELECT issn FROM scopus_excelMar WHERE issn IS NOT NULL
                        UNION
                        SELECT eissn FROM scopus_excelMar WHERE eissn IS NOT NULL
                        UNION
                        SELECT issn_print FROM scimago_records WHERE issn_print IS NOT NULL
                        UNION
                        SELECT eissn FROM scimago_records WHERE eissn IS NOT NULL
                        UNION
                        SELECT issn_busqueda FROM latindex_records 
                        WHERE issn_busqueda IS NOT NULL AND issn_busqueda NOT LIKE 'FOLIO-%%'
                    ) t
                    WHERE NOT EXISTS (
                        SELECT 1 FROM issn_portal_records p
                        WHERE p.issn_busqueda = t.issn
                    )
                """)
                rows = cur.fetchall()
                return [row[0] for row in rows]
        except psycopg2.Error as err:
            logger.error(f"error obteniendo ISSNs: {err}")
            return []
        
    def save_doaj(self, journal: dict) -> bool:
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO doaj_records (
                        doaj_id, eissn, pissn, titulo, editorial, pais,
                        idiomas, subjects, licencia, tiene_apc, apc_max,
                        apc_url, anio_inicio_oa, tipo_revision, keywords,
                        created_date, last_updated
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s
                    )
                    ON CONFLICT (doaj_id) DO UPDATE SET
                        titulo = EXCLUDED.titulo,
                        editorial = EXCLUDED.editorial,
                        tiene_apc = EXCLUDED.tiene_apc,
                        apc_max = EXCLUDED.apc_max,
                        apc_url = EXCLUDED.apc_url,
                        last_updated = EXCLUDED.last_updated,
                        extraido_en = NOW()
                    """, (
                    journal.get("doaj_id"),
                    journal.get("eissn"),
                    journal.get("pissn"),
                    journal.get("titulo"),
                    journal.get("editorial"),
                    journal.get("pais"),
                    journal.get("idiomas"),
                    journal.get("subjects"),
                    journal.get("licencia"),
                    journal.get("tiene_apc"),
                    journal.get("apc_max"),
                    journal.get("apc_url"),
                    journal.get("anio_inicio_oa"),
                    journal.get("tipo_revision"),
                    journal.get("keywords"),
                    journal.get("created_date"),
                   journal.get("last_updated"),
                ))
                self.conn.commit()
                return True
        except psycopg2.Error as err:
            self.conn.rollback()
            logger.error(f"error guardando doaj: {err}")
            return False
        
    def get_cuartil_por_issn_anio(self, issn_limpio: str, issn_con_guion: str, anio: int) -> Optional[str]:
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    SELECT a.cuartil
                    FROM scimago_anual a
                    JOIN scimago_records r ON a.source_id = r.source_id
                    WHERE (r.issn_print IN (%s, %s) OR r.eissn IN (%s, %s))
                    AND a.anio = %s
                    LIMIT 1
                """, (issn_limpio, issn_con_guion, issn_limpio, issn_con_guion, anio))
                row = cur.fetchone()
                return row[0] if row else None
        except psycopg2.Error as err:
            logger.error(f"error buscando cuartil: {err}")
            return None
        
    def registrar_cambio(self, issn: str, eissn: str, fuente: str, campo: str, valor_anterior, valor_nuevo) -> None:
        try:
            with self.conn.cursor() as cur:
                cur.execute("""
                    INSERT INTO revistas_logs (issn, eissn, fuente, campo, valor_anterior, valor_nuevo)
                    VALUES (%s, %s, %s, %s, %s, %s)
                """, (issn, eissn, fuente, campo, str(valor_anterior) if valor_anterior is not None else None, str(valor_nuevo) if valor_nuevo is not None else None))
            self.conn.commit()
        except psycopg2.Error as err:
            logger.error(f"error registrando cambio: {err}")

    def filtrar_revistas(self, areas: List[int] = None, open_access: bool = None,
                    frecuencia: str = None, cobertura_desde: int = None,
                    cobertura_hasta: int = None, apc_min: int = None,
                    apc_max: int = None, tipo: str = None, pais: str = None,
                    limit: int = 50, offset: int = 0) -> List[dict]:
        try:
            condiciones = []
            params = []

            # filtro open_access
            if open_access is not None:
                condiciones.append("r.open_access = %s")
                params.append(open_access)

            # filtro frecuencia
            if frecuencia:
                condiciones.append("l.frecuencia = %s")
                params.append(frecuencia)

            # filtro cobertura — overlap: periodo.inicio <= hasta AND periodo.fin >= desde
            if cobertura_desde is not None or cobertura_hasta is not None:
                cob_conds = ["(se.issn = r.issn_print OR se.eissn = r.eissn)"]
                cob_params = []
                if cobertura_hasta is not None:
                    cob_conds.append("sc.anio_inicio <= %s")
                    cob_params.append(cobertura_hasta)
                if cobertura_desde is not None:
                    cob_conds.append("(sc.anio_fin >= %s OR sc.anio_fin IS NULL)")
                    cob_params.append(cobertura_desde)
                condiciones.append(f"""
                    EXISTS (
                        SELECT 1 FROM scopus_coverage sc
                        JOIN scopus_excelmar se ON sc.source_id = se.source_id
                        WHERE {' AND '.join(cob_conds)}
                    )
                """)
                params.extend(cob_params)

            # filtro pais
            if pais:
                condiciones.append("r.pais = %s")
                params.append(pais)

            # filtro tipo
            if tipo:
                condiciones.append("r.tipo ILIKE %s")
                params.append(tipo)

            # filtro APC (solo openalex — doaj se usa solo para mostrar el valor en el card)
            if apc_min is not None:
                condiciones.append("""
                    EXISTS (
                        SELECT 1 FROM openalex_records o
                        JOIN revista_issn_index i ON o.id = i.openalex_record_id
                        WHERE i.issn IN (
                            r.issn_print,
                            SUBSTR(REPLACE(r.issn_print,'-',''),1,4)||'-'||SUBSTR(REPLACE(r.issn_print,'-',''),5,4),
                            r.eissn,
                            SUBSTR(REPLACE(r.eissn,'-',''),1,4)||'-'||SUBSTR(REPLACE(r.eissn,'-',''),5,4)
                        ) AND o.apc_usd IS NOT NULL AND o.apc_usd >= %s
                    )
                """)
                params.append(apc_min)

            if apc_max is not None:
                condiciones.append("""
                    EXISTS (
                        SELECT 1 FROM openalex_records o
                        JOIN revista_issn_index i ON o.id = i.openalex_record_id
                        WHERE i.issn IN (
                            r.issn_print,
                            SUBSTR(REPLACE(r.issn_print,'-',''),1,4)||'-'||SUBSTR(REPLACE(r.issn_print,'-',''),5,4),
                            r.eissn,
                            SUBSTR(REPLACE(r.eissn,'-',''),1,4)||'-'||SUBSTR(REPLACE(r.eissn,'-',''),5,4)
                        ) AND o.apc_usd IS NOT NULL AND o.apc_usd <= %s
                    )
                """)
                params.append(apc_max)

            where_clause = f"WHERE {' AND '.join(condiciones)}" if condiciones else ""

            apc_select = ""
            if apc_min is not None or apc_max is not None:
                apc_select = """
                    ,(SELECT o.apc_usd FROM openalex_records o
                      JOIN revista_issn_index i ON o.id = i.openalex_record_id
                      WHERE i.issn IN (
                          r.issn_print,
                          SUBSTR(REPLACE(r.issn_print,'-',''),1,4)||'-'||SUBSTR(REPLACE(r.issn_print,'-',''),5,4),
                          r.eissn,
                          SUBSTR(REPLACE(r.eissn,'-',''),1,4)||'-'||SUBSTR(REPLACE(r.eissn,'-',''),5,4)
                      ) AND o.apc_usd IS NOT NULL
                      LIMIT 1) as apc_usd
                """

            # filtro areas con jerarquia por coincidencias
            if areas and len(areas) > 0:
                areas_placeholders = ','.join(['%s'] * len(areas))
                query = f"""
                    SELECT
                        r.titulo,
                        r.issn_print,
                        r.eissn,
                        r.tipo,
                        r.areas_tematicas,
                        r.open_access,
                        r.pais,
                        r.editorial,
                        COUNT(DISTINCT sa.id) as coincidencias,
                        (SELECT json_agg(json_build_object('inicio', sc.anio_inicio, 'fin', sc.anio_fin) ORDER BY sc.anio_inicio)
                         FROM scopus_coverage sc
                         JOIN scopus_excelmar se ON sc.source_id = se.source_id
                         WHERE se.issn = r.issn_print OR se.eissn = r.eissn
                        ) as cobertura_periodos,
                        (SELECT json_build_object('cuartil', sa2.cuartil, 'sjr', sa2.sjr, 'anio', sa2.anio)
                         FROM scimago_anual sa2
                         WHERE sa2.source_id = r.source_id
                         ORDER BY sa2.anio DESC LIMIT 1
                        ) as ultima_metrica
                        {apc_select}
                    FROM scimago_records r
                    LEFT JOIN latindex_records l ON (
                        l.issn_busqueda = r.issn_print OR l.issn = r.issn_print
                    )
                    JOIN scimago_revista_area sra ON r.source_id = sra.source_id
                    JOIN scimago_areas sa ON sra.area_id = sa.id
                    WHERE sa.id IN ({areas_placeholders})
                    {('AND ' + ' AND '.join(condiciones)) if condiciones else ''}
                    GROUP BY r.source_id, r.titulo, r.issn_print, r.eissn,
                        r.tipo, r.areas_tematicas, r.open_access, r.pais, r.editorial
                    ORDER BY coincidencias DESC, r.titulo
                    LIMIT %s OFFSET %s
                """
                params = list(areas) + params + [limit, offset]
            else:
                query = f"""
                    SELECT
                        r.titulo,
                        r.issn_print,
                        r.eissn,
                        r.tipo,
                        r.areas_tematicas,
                        r.open_access,
                        r.pais,
                        r.editorial,
                        (SELECT json_agg(json_build_object('inicio', sc.anio_inicio, 'fin', sc.anio_fin) ORDER BY sc.anio_inicio)
                         FROM scopus_coverage sc
                         JOIN scopus_excelmar se ON sc.source_id = se.source_id
                         WHERE se.issn = r.issn_print OR se.eissn = r.eissn
                        ) as cobertura_periodos,
                        (SELECT json_build_object('cuartil', sa2.cuartil, 'sjr', sa2.sjr, 'anio', sa2.anio)
                         FROM scimago_anual sa2
                         WHERE sa2.source_id = r.source_id
                         ORDER BY sa2.anio DESC LIMIT 1
                        ) as ultima_metrica
                        {apc_select}
                    FROM scimago_records r
                    LEFT JOIN latindex_records l ON (
                        l.issn_busqueda = r.issn_print OR l.issn = r.issn_print
                    )
                    {where_clause}
                    ORDER BY r.titulo
                    LIMIT %s OFFSET %s
                """
                params = params + [limit, offset]

            with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
                cur.execute(query, params)
                rows = cur.fetchall()
                return [dict(r) for r in rows]

        except psycopg2.Error as err:
            logger.error(f"error filtrando revistas: {err}")
            return []