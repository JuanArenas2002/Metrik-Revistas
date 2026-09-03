"""
Adapter PostgreSQL que implementa todos los puertos del dominio.
La clase NO maneja commit/rollback: eso es responsabilidad del UnitOfWork.
La conexion se inyecta por constructor.
"""
import json
import logging
from typing import Dict, List, Optional, Tuple

import psycopg2
import psycopg2.extras

from domain.entities import CambioCampo, LogExtraccion
from domain.repositories import (
    DoajRepository,
    IssnPortalRepository,
    LatindexRepository,
    LogRepository,
    OpenAlexRepository,
    RevistaQueryRepository,
    ScimagoRepository,
    ScopusRepository,
)
from domain.value_objects import FiltrosRevista, IssnNormalizado

logger = logging.getLogger(__name__)


class PostgreSQLAdapter(
    OpenAlexRepository,
    ScopusRepository,
    ScimagoRepository,
    LatindexRepository,
    DoajRepository,
    IssnPortalRepository,
    LogRepository,
    RevistaQueryRepository,
):
    """
    Implementacion concreta. Una sola clase cumple varios puertos porque comparten
    conexion. El UnitOfWork la expone por contrato (uow.scimago, uow.openalex...).
    """

    def __init__(self, conn):
        self.conn = conn

    # ============================================================
    # OpenAlexRepository
    # ============================================================
    def find_by_issn(self, issn: str) -> Optional[dict]:
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT o.* FROM openalex_records o
                JOIN revista_issn_index i ON o.id = i.openalex_record_id
                WHERE i.issn = %s
                LIMIT 1
                """,
                (issn,),
            )
            row = cur.fetchone()
            return dict(row) if row else None

    def find_by_id(self, record_id: int) -> Optional[dict]:
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT * FROM openalex_records WHERE id = %s", (record_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    # Alias preservado para compatibilidad
    find_openalex_by_issn = find_by_issn
    find_openalex_by_id = find_by_id

    def save(self, journal: dict) -> dict:
        with self.conn.cursor() as cur:
            country_name = self._get_country_name(journal.get("country_code"))
            openalex_id = journal.get("id", "").replace("https://openalex.org/", "")

            apc_prices = journal.get("apc_prices") or []
            apc_first = apc_prices[0] if apc_prices else {}
            apc_usd_raw = journal.get("apc_usd") or {}
            apc_usd = apc_usd_raw if isinstance(apc_usd_raw, dict) else {}
            apc_usd_value = apc_usd_raw if isinstance(apc_usd_raw, int) else apc_usd.get("value")

            cur.execute(
                """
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
                    ods = EXCLUDED.ods,
                    apc_usd = EXCLUDED.apc_usd,
                    apc_moneda = EXCLUDED.apc_moneda,
                    apc_precio = EXCLUDED.apc_precio,
                    raw_data = EXCLUDED.raw_data,
                    extraido_en = NOW()
                RETURNING id
                """,
                (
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
                    apc_first.get("currency"),
                    apc_first.get("price"),
                    json.dumps(journal),
                ),
            )

            record_id = cur.fetchone()[0]
            issn_l = journal.get("issn_l")
            display_name = journal.get("display_name")
            issns = journal.get("issn") or []

            for issn in issns:
                cur.execute(
                    """
                    INSERT INTO revista_issn_index (issn, openalex_record_id, issn_l, display_name)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (issn) DO NOTHING
                    """,
                    (issn, record_id, issn_l, display_name),
                )

            if issn_l and issn_l not in issns:
                cur.execute(
                    """
                    INSERT INTO revista_issn_index (issn, openalex_record_id, issn_l, display_name)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (issn) DO NOTHING
                    """,
                    (issn_l, record_id, issn_l, display_name),
                )

            journal["id"] = record_id
            return journal

    # alias para compat con call-sites OpenAlex
    save_openalex = save

    def _get_country_name(self, code: Optional[str]) -> Optional[str]:
        if not code:
            return None
        with self.conn.cursor() as cur:
            cur.execute("SELECT nombre_es FROM pais WHERE codigo = %s", (code.upper(),))
            row = cur.fetchone()
            return row[0] if row else code

    # ============================================================
    # ScopusRepository
    # ============================================================
    def save_scopus(self, journal: dict) -> dict:
        with self.conn.cursor() as cur:
            cur.execute(
                """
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
                """,
                (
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
                ),
            )
            journal["id"] = cur.fetchone()[0]
            return journal

    def save_excel(self, journal: dict) -> bool:
        with self.conn.cursor() as cur:
            cur.execute(
                """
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
                """,
                (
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
                ),
            )
        return True

    save_scopus_excel = save_excel

    def save_coverage(self, source_id: str, coverage: str) -> bool:
        if not source_id:
            return False
        # ponytail: el Excel es la fuente de verdad; se borra y reinserta para que
        # una revista descontinuada/con coverage recortado no arrastre rangos viejos
        with self.conn.cursor() as cur:
            cur.execute("DELETE FROM scopus_coverage WHERE source_id = %s", (source_id,))
        if not coverage:
            return False
        rangos = []
        for parte in coverage.split(";"):
            parte = parte.strip()
            if not parte:
                continue
            if "-" in parte:
                anios = parte.split("-")
                try:
                    rangos.append((source_id, int(anios[0].strip()), int(anios[1].strip())))
                except ValueError:
                    pass
            else:
                try:
                    anio = int(parte)
                    rangos.append((source_id, anio, anio))
                except ValueError:
                    pass

        with self.conn.cursor() as cur:
            for rango in rangos:
                cur.execute(
                    """
                    INSERT INTO scopus_coverage (source_id, anio_inicio, anio_fin)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (source_id, anio_inicio, anio_fin) DO NOTHING
                    """,
                    rango,
                )
        return True

    save_scopus_coverage = save_coverage

    def listar_issns_pendientes_latindex(self) -> List[Tuple[str, str]]:
        with self.conn.cursor() as cur:
            cur.execute(
                """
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
                """
            )
            return [(row[0], row[1]) for row in cur.fetchall()]

    get_issns_scopus_excel = listar_issns_pendientes_latindex

    # ============================================================
    # ScimagoRepository
    # ============================================================
    # Variantes conocidas de tipo que deben normalizarse al valor canónico
    _TIPO_VARIANTES: dict = {
        'journals': 'journal',
        'book-series': 'book series',
        'conference': 'conference and proceedings',
    }

    @staticmethod
    def _normalizar_tipo(raw: Optional[str]) -> Optional[str]:
        if not raw:
            return raw
        normalizado = raw.strip().lower()
        return PostgreSQLAdapter._TIPO_VARIANTES.get(normalizado, normalizado)

    def save_scimago(self, journal: dict) -> dict:
        with self.conn.cursor() as cur:
            cur.execute(
                """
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
                """,
                (
                    journal.get("source_id"),
                    journal.get("titulo"),
                    self._normalizar_tipo(journal.get("tipo")),
                    journal.get("issn_print"),
                    journal.get("eissn"),
                    journal.get("editorial"),
                    journal.get("pais"),
                    journal.get("region"),
                    journal.get("open_access"),
                    journal.get("coverage"),
                    json.dumps(journal.get("areas_tematicas")),
                ),
            )
            journal["id"] = cur.fetchone()[0]
            return journal

    def save_anual(self, journal: dict) -> bool:
        with self.conn.cursor() as cur:
            cur.execute(
                """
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
                """,
                (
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
                ),
            )
        return True

    save_scimago_anual = save_anual

    # ============================================================
    # LatindexRepository
    # ============================================================
    def save_latindex(self, journal: dict) -> bool:
        with self.conn.cursor() as cur:
            cur.execute(
                """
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
                """,
                (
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
                    json.dumps(journal.get("indizaciones"), ensure_ascii=False)
                    if isinstance(journal.get("indizaciones"), list)
                    else journal.get("indizaciones"),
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
                ),
            )
        return True

    def save_latindex_catalogo(self, journal: dict) -> bool:
        indizaciones = journal.get("indizaciones")
        if isinstance(indizaciones, str):
            try:
                import json as _json
                indizaciones = _json.loads(indizaciones)
            except Exception:
                indizaciones = [indizaciones] if indizaciones else []
        indizaciones = indizaciones or []

        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO latindex_catalogo (
                    folio, titulo, titulo_abreviado, pais, pais_revista,
                    situacion, anio_inicio, anio_termino, frecuencia, otros_titulos,
                    issn, eissn, idioma, tema, subtema,
                    organismo_responsable, editorial, ciudad, estado_provincia,
                    correo, datos_contacto, naturaleza_publicacion, naturaleza_organismo,
                    derechos_uso, cargos, arbitrada, acceso_abierto,
                    centro_acopio, fecha_ingreso, fecha_modificacion,
                    notas, titulo_anterior, titulo_posterior, url_revista, en_catalogo
                ) VALUES (
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s, %s,
                    %s, %s, %s,
                    %s, %s, %s, %s, %s
                )
                ON CONFLICT (folio) DO UPDATE SET
                    titulo                 = EXCLUDED.titulo,
                    situacion              = EXCLUDED.situacion,
                    issn                   = EXCLUDED.issn,
                    eissn                  = EXCLUDED.eissn,
                    naturaleza_publicacion = EXCLUDED.naturaleza_publicacion,
                    derechos_uso           = EXCLUDED.derechos_uso,
                    arbitrada              = EXCLUDED.arbitrada,
                    acceso_abierto         = EXCLUDED.acceso_abierto,
                    fecha_modificacion     = EXCLUDED.fecha_modificacion,
                    notas                  = EXCLUDED.notas,
                    url_revista            = EXCLUDED.url_revista,
                    extraido_en            = NOW()
                RETURNING id
                """,
                (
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
                    journal.get("eissn"),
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
                    journal.get("url_revista"),
                    journal.get("en_catalogo", True),
                ),
            )
            row = cur.fetchone()
            if row is None:
                cur.execute("SELECT id FROM latindex_catalogo WHERE folio = %s", (journal.get("folio"),))
                row = cur.fetchone()
            catalogo_id = row[0]

            if indizaciones:
                # Asegurar que cada índice existe en la tabla maestra
                cur.executemany(
                    "INSERT INTO latindex_indices (nombre) VALUES (%s) ON CONFLICT (nombre) DO NOTHING",
                    [(idx,) for idx in indizaciones],
                )
                # Obtener IDs de los índices
                cur.execute(
                    "SELECT id, nombre FROM latindex_indices WHERE nombre = ANY(%s)",
                    (indizaciones,),
                )
                indice_ids = [row[0] for row in cur.fetchall()]
                # Reemplazar relaciones
                cur.execute(
                    "DELETE FROM latindex_catalogo_indizaciones WHERE catalogo_id = %s",
                    (catalogo_id,),
                )
                cur.executemany(
                    "INSERT INTO latindex_catalogo_indizaciones (catalogo_id, indice_id) VALUES (%s, %s) ON CONFLICT DO NOTHING",
                    [(catalogo_id, iid) for iid in indice_ids],
                )
        return True

    # ============================================================
    # IssnPortalRepository
    # ============================================================
    def save_issn_portal(self, journal: dict) -> bool:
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
            cur.execute(
                """
                SELECT titulo, tipo, frecuencia, estado, pais, idioma,
                       subjects, archival_status, fecha_modificacion, issn
                FROM issn_portal_records WHERE issn_busqueda = %s
                """,
                (issn_busqueda,),
            )
            existente = cur.fetchone()

        if existente:
            issn = existente.get("issn")
            for campo, valor_nuevo in nuevos.items():
                valor_anterior = existente.get(campo)
                if str(valor_anterior) != str(valor_nuevo) and not (
                    valor_anterior is None and valor_nuevo is None
                ):
                    self.registrar_cambio(CambioCampo(
                        issn=issn_busqueda,
                        eissn=issn,
                        fuente="ISSN_PORTAL",
                        campo=campo,
                        valor_anterior=valor_anterior,
                        valor_nuevo=valor_nuevo,
                    ))

            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    UPDATE issn_portal_records SET
                        titulo = %s, tipo = %s, frecuencia = %s,
                        estado = %s, pais = %s, idioma = %s,
                        subjects = %s, archival_status = %s,
                        fecha_modificacion = %s, extraido_en = NOW()
                    WHERE issn_busqueda = %s
                    """,
                    (
                        nuevos["titulo"], nuevos["tipo"], nuevos["frecuencia"],
                        nuevos["estado"], nuevos["pais"], nuevos["idioma"],
                        nuevos["subjects"], nuevos["archival_status"],
                        nuevos["fecha_modificacion"], issn_busqueda,
                    ),
                )
        else:
            with self.conn.cursor() as cur:
                cur.execute(
                    """
                    INSERT INTO issn_portal_records (
                        issn_busqueda, issn, issn_l, titulo, tipo, frecuencia,
                        fechas_publicacion, estado, pais, idioma, subjects,
                        archival_status, fecha_creacion, fecha_modificacion, centro_responsable
                    ) VALUES (
                        %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s,
                        %s, %s, %s, %s
                    )
                    """,
                    (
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
                    ),
                )

        covered_by = journal.get("covered_by", [])
        if covered_by:
            self.save_fuente_cobertura(issn_busqueda, covered_by)

        return True

    def save_fuente_cobertura(self, issn_busqueda: str, covered_by: list) -> bool:
        with self.conn.cursor() as cur:
            for fuente in covered_by:
                nombre = fuente.get("nombre")
                url = fuente.get("url")
                if not nombre:
                    continue

                cur.execute(
                    "INSERT INTO fuente (nombre) VALUES (%s) ON CONFLICT (nombre) DO NOTHING",
                    (nombre,),
                )
                cur.execute("SELECT id FROM fuente WHERE nombre = %s", (nombre,))
                row = cur.fetchone()
                if not row:
                    continue
                fuente_id = row[0]

                cur.execute(
                    """
                    INSERT INTO fuente_cobertura (issn_busqueda, fuente_id, url)
                    VALUES (%s, %s, %s)
                    ON CONFLICT (issn_busqueda, fuente_id) DO UPDATE SET url = EXCLUDED.url
                    """,
                    (issn_busqueda, fuente_id, url),
                )
        return True

    def listar_issns_sin_portal(self) -> List[str]:
        with self.conn.cursor() as cur:
            cur.execute(
                """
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
                """
            )
            return [row[0] for row in cur.fetchall()]

    get_todos_issns = listar_issns_sin_portal

    # ============================================================
    # DoajRepository
    # ============================================================
    def save_doaj(self, journal: dict) -> bool:
        with self.conn.cursor() as cur:
            cur.execute(
                """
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
                """,
                (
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
                ),
            )
        return True

    # ============================================================
    # LogRepository
    # ============================================================
    def registrar(self, log: LogExtraccion) -> None:
        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO log_extraccion (fuente, query, estado, registros, mensaje)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (log.fuente, log.query, log.estado, log.registros, log.mensaje),
            )

    def registrar_cambio(self, cambio: CambioCampo) -> None:
        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO revistas_logs (issn, eissn, fuente, campo, valor_anterior, valor_nuevo)
                VALUES (%s, %s, %s, %s, %s, %s)
                """,
                (
                    cambio.issn,
                    cambio.eissn,
                    cambio.fuente,
                    cambio.campo,
                    str(cambio.valor_anterior) if cambio.valor_anterior is not None else None,
                    str(cambio.valor_nuevo) if cambio.valor_nuevo is not None else None,
                ),
            )

    # legacy callsites
    def registrar_log(self, fuente: str, query: str, estado: str,
                      registros: int = 0, mensaje: Optional[str] = None) -> None:
        self.registrar(LogExtraccion(
            fuente=fuente, query=query, estado=estado, registros=registros, mensaje=mensaje
        ))

    # ============================================================
    # RevistaQueryRepository
    # ============================================================
    def find_completa(self, issn: IssnNormalizado, anio: Optional[int] = None) -> Optional[dict]:
        """Toda la informacion disponible de una revista por ISSN, venga de la
        fuente que venga. Base: SCImago si existe (con o sin metricas anuales);
        si no, se arma desde Latindex / Scopus / Publindex. Devuelve None (404)
        solo si NINGUNA fuente conoce el ISSN.
        ponytail: no incluye issn_portal_records en la base; agregar si se pide."""
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            publindex = self.obtener_publindex_por_issn(issn.con_guion)

            resultado = self._buscar_base_scimago(cur, issn)
            if resultado is None:
                resultado = self._buscar_base_otras_fuentes(cur, issn, publindex)
            if resultado is None:
                return None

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

            apc_usd, apc_fuente, apc_moneda, apc_precio = self._resolver_apc(issn, cur)
            resultado["apc_usd"] = apc_usd
            resultado["apc_moneda"] = apc_moneda
            resultado["apc_precio_original"] = float(apc_precio) if apc_precio is not None else None
            resultado["ods"] = self._resolver_ods(issn, cur)
            resultado["clasificacion_qs"] = self._resolver_clasificacion_qs(issn, cur)
            resultado["qs_broad_areas"] = self._resolver_qs_broad_areas(issn, cur)
            resultado["publindex"] = publindex
            resultado["fuentes"] = self._fuentes_metadata(apc_fuente)

            return resultado

    @staticmethod
    def _parse_indizaciones(raw):
        """Latindex guarda indizaciones como JSON o como texto con saltos de linea."""
        if not raw:
            return raw
        try:
            return json.loads(raw)
        except (ValueError, TypeError):
            return [i.strip() for i in raw.split("\n") if i.strip()]

    def _buscar_base_scimago(self, cur, issn: IssnNormalizado) -> Optional[dict]:
        """Base SCImago. LEFT JOIN con scimago_anual: incluye revistas sin metricas
        (metricas_anuales = []). Devuelve None si el ISSN no esta en scimago_records."""
        cur.execute(
            """
            SELECT
                r.source_id, r.titulo, r.tipo, r.issn_print, r.eissn,
                r.editorial, r.pais, r.region, r.open_access, r.coverage,
                r.areas_tematicas,
                COALESCE(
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
                    ) FILTER (WHERE a.anio IS NOT NULL),
                    '[]'::json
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
                ) AS cobertura,
                (
                    SELECT json_build_object(
                        'activa', se2.activa,
                        'descontinuada', se2.descontinuada_scopus)
                    FROM scopus_excelmar se2
                    WHERE se2.issn IN (%s, %s) OR se2.eissn IN (%s, %s)
                    LIMIT 1
                ) AS estado_scopus
            FROM scimago_records r
            LEFT JOIN scimago_anual a ON r.source_id = a.source_id
            LEFT JOIN latindex_records l ON (
                l.issn_busqueda IN (%s, %s) OR l.issn IN (%s, %s)
            )
            WHERE r.issn_print IN (%s, %s) OR r.eissn IN (%s, %s)
            GROUP BY r.source_id, r.titulo, r.tipo, r.issn_print, r.eissn,
                r.editorial, r.pais, r.region, r.open_access, r.coverage,
                r.areas_tematicas,
                l.organismo_responsable, l.naturaleza_publicacion,
                l.indizaciones, l.derechos_uso, l.arbitrada, l.notas, l.frecuencia
            """,
            (
                issn.limpio, issn.con_guion, issn.limpio, issn.con_guion,  # cobertura
                issn.limpio, issn.con_guion, issn.limpio, issn.con_guion,  # estado_scopus
                issn.limpio, issn.con_guion, issn.limpio, issn.con_guion,  # join latindex
                issn.limpio, issn.con_guion, issn.limpio, issn.con_guion,  # where
            ),
        )
        row = cur.fetchone()
        if not row:
            return None

        resultado = dict(row)
        estado = resultado.pop("estado_scopus", None) or {}
        resultado["scopus_activa"] = estado.get("activa")
        resultado["descontinuada_scopus"] = estado.get("descontinuada")
        for m in resultado.get("metricas_anuales") or []:
            cats = m.get("categorias")
            if isinstance(cats, str):
                try:
                    m["categorias"] = json.loads(cats)
                except (ValueError, TypeError):
                    m["categorias"] = []
            elif cats is None:
                m["categorias"] = []

        resultado["indizaciones"] = self._parse_indizaciones(resultado.get("indizaciones"))
        return resultado

    def _buscar_base_otras_fuentes(
        self, cur, issn: IssnNormalizado, publindex: Optional[dict]
    ) -> Optional[dict]:
        """Arma la base cuando la revista NO esta en SCImago, combinando
        Latindex + Scopus + Publindex. Devuelve None si ninguna la conoce."""
        variantes = (issn.limpio, issn.con_guion)

        cur.execute(
            """
            SELECT titulo, pais, organismo_responsable, naturaleza_publicacion,
                   indizaciones, derechos_uso, arbitrada, notas, frecuencia,
                   acceso_abierto, issn_busqueda, issn
            FROM latindex_records
            WHERE issn_busqueda IN (%s, %s) OR issn IN (%s, %s)
            LIMIT 1
            """,
            variantes * 2,
        )
        lat = cur.fetchone()

        cur.execute(
            """
            SELECT se.titulo, se.editorial, se.issn, se.eissn, se.source_type,
                   se.activa, se.descontinuada_scopus,
                   (
                       SELECT json_agg(json_build_object(
                           'anio_inicio', sc.anio_inicio, 'anio_fin', sc.anio_fin))
                       FROM scopus_coverage sc WHERE sc.source_id = se.source_id
                   ) AS cobertura
            FROM scopus_excelmar se
            WHERE se.issn IN (%s, %s) OR se.eissn IN (%s, %s)
            LIMIT 1
            """,
            variantes * 2,
        )
        sco = cur.fetchone()

        if not lat and not sco and not publindex:
            return None

        lat = dict(lat) if lat else {}
        sco = dict(sco) if sco else {}
        pub = publindex or {}

        return {
            "source_id": None,
            "titulo": lat.get("titulo") or sco.get("titulo") or pub.get("nombre"),
            "tipo": sco.get("source_type"),
            "issn_print": (lat.get("issn_busqueda") or sco.get("issn")
                           or pub.get("issn_print") or issn.con_guion),
            "eissn": sco.get("eissn") or pub.get("issn_e") or lat.get("issn"),
            "editorial": sco.get("editorial"),
            "pais": lat.get("pais"),
            "region": None,
            "open_access": lat.get("acceso_abierto"),
            "coverage": None,
            "areas_tematicas": None,
            "metricas_anuales": [],
            "organismo_responsable": lat.get("organismo_responsable"),
            "naturaleza_publicacion": lat.get("naturaleza_publicacion"),
            "indizaciones": self._parse_indizaciones(lat.get("indizaciones")),
            "derechos_uso": lat.get("derechos_uso"),
            "arbitrada": lat.get("arbitrada"),
            "notas": lat.get("notas"),
            "frecuencia": lat.get("frecuencia"),
            "cobertura": sco.get("cobertura"),
            "scopus_activa": sco.get("activa"),
            "descontinuada_scopus": sco.get("descontinuada_scopus"),
        }

    def _resolver_apc(
        self, issn: IssnNormalizado, cur
    ) -> Tuple[Optional[int], Optional[str], Optional[str], Optional[float]]:
        cur.execute(
            """
            SELECT o.apc_usd, o.apc_moneda, o.apc_precio FROM openalex_records o
            JOIN revista_issn_index i ON o.id = i.openalex_record_id
            WHERE i.issn IN (%s, %s) AND o.apc_usd IS NOT NULL
            LIMIT 1
            """,
            (issn.limpio, issn.con_guion),
        )
        row = cur.fetchone()
        if row and row.get("apc_usd"):
            return row["apc_usd"], "OpenAlex", row.get("apc_moneda"), row.get("apc_precio")

        cur.execute(
            """
            SELECT apc_max FROM doaj_records
            WHERE (eissn IN (%s, %s) OR pissn IN (%s, %s)) AND apc_max IS NOT NULL
            LIMIT 1
            """,
            (issn.limpio, issn.con_guion, issn.limpio, issn.con_guion),
        )
        doaj_row = cur.fetchone()
        if doaj_row and doaj_row.get("apc_max"):
            from domain.services import ApcResolver
            apc = ApcResolver.resolver(None, doaj_row["apc_max"])
            return apc.valor_usd, apc.fuente, None, None
        return None, None, None, None

    def _resolver_clasificacion_qs(self, issn: IssnNormalizado, cur) -> list:
        """Cascada QS Broad -> QS Subject -> ASJC Subject Area -> ASJC Code.

        Lee los codigos de scopus_excelmar.asjc_codes ("2746; 2711; ...") y no de
        revista_asjc: esa tabla la poblo una vez cargar_qs_asjc.py y el ETL mensual
        no la mantiene, asi que le faltan las revistas nuevas. El string si viene
        con cada carga del Excel.

        LEFT JOIN en toda la cadena: un codigo sin nombre o sin QS aparece igual,
        con los niveles superiores en null, en vez de desaparecer.
        """
        cur.execute(
            r"""
            SELECT DISTINCT
                   b.nombre             AS qs_broad_faculty_area,
                   s.nombre             AS qs_subject_area,
                   ac.asjc_subject_name AS asjc_subject_area,
                   codigo               AS asjc_code
            FROM scopus_excelmar se
            CROSS JOIN LATERAL regexp_split_to_table(se.asjc_codes, '\s*;\s*') AS codigo
            LEFT JOIN asjc_classification ac   ON ac.asjc_code = codigo
            LEFT JOIN asjc_qs_subject aqs      ON aqs.asjc_code = codigo
            LEFT JOIN qs_subject_area s        ON s.id = aqs.qs_subject_id
            LEFT JOIN qs_subject_broad sb      ON sb.qs_subject_id = s.id
            LEFT JOIN qs_broad_faculty_area b  ON b.id = sb.broad_id
            WHERE (se.issn IN (%s, %s) OR se.eissn IN (%s, %s))
              AND se.asjc_codes IS NOT NULL AND se.asjc_codes <> ''
              AND codigo <> ''
            ORDER BY 1, 2, 4
            """,
            (issn.limpio, issn.con_guion, issn.limpio, issn.con_guion),
        )
        return [dict(row) for row in cur.fetchall()]

    def _resolver_ods(self, issn: IssnNormalizado, cur) -> list:
        """ODS de la revista desde openalex_records (los pobla el ETL de OpenAlex)."""
        cur.execute(
            """
            SELECT o.ods FROM openalex_records o
            JOIN revista_issn_index i ON o.id = i.openalex_record_id
            WHERE i.issn IN (%s, %s) AND o.ods IS NOT NULL
            LIMIT 1
            """,
            (issn.limpio, issn.con_guion),
        )
        row = cur.fetchone()
        return row["ods"] if row and row.get("ods") else []

    def _resolver_qs_broad_areas(self, issn: IssnNormalizado, cur) -> list:
        """Gran area QS (Arts and Humanities / Engineering and Technology /
        Life Sciences and Medicine / Natural Sciences / Social Sciences and
        Management) de la revista, via su clasificacion ASJC en Scopus.

        Cadena: scopus_excelmar (ISSN -> source_id) -> revista_asjc (source_id
        -> asjc_code) -> asjc_qs_subject (asjc_code -> qs_subject_id) ->
        qs_subject_broad (qs_subject_id -> broad_id) -> qs_broad_faculty_area.
        Una revista puede caer en varias areas (p.ej. Environmental Sciences
        pertenece a 4); se devuelven todas, sin duplicados.

        Mismo criterio de comparacion de ISSN que el filtro `/revistas/filtrar
        ?qs_broad=`, para que detalle y filtro sean consistentes entre si.
        """
        cur.execute(
            """
            SELECT DISTINCT b.id, b.nombre
            FROM scopus_excelmar se
            JOIN revista_asjc ra      ON ra.source_id = se.source_id
            JOIN asjc_qs_subject aqs  ON aqs.asjc_code = ra.asjc_code
            JOIN qs_subject_broad sb  ON sb.qs_subject_id = aqs.qs_subject_id
            JOIN qs_broad_faculty_area b ON b.id = sb.broad_id
            WHERE REPLACE(se.issn, '-', '')  = %(limpio)s
               OR REPLACE(se.eissn, '-', '') = %(limpio)s
            ORDER BY b.nombre
            """,
            {"limpio": issn.limpio},
        )
        return [{"id": r["id"], "nombre": r["nombre"]} for r in cur.fetchall()]

    @staticmethod
    def _fuentes_metadata(apc_fuente: Optional[str]) -> dict:
        return {
            "source_id": "SCImago", "titulo": "SCImago", "tipo": "SCImago",
            "issn_print": "SCImago", "eissn": "SCImago", "editorial": "SCImago",
            "pais": "SCImago", "region": "SCImago", "open_access": "SCImago",
            "coverage": "SCImago", "areas_tematicas": "SCImago",
            "metricas_anuales": "SCImago",
            "organismo_responsable": "Latindex", "naturaleza_publicacion": "Latindex",
            "indizaciones": "Latindex", "derechos_uso": "Latindex",
            "arbitrada": "Latindex", "notas": "Latindex", "frecuencia": "Latindex",
            "cobertura": "Scopus",
            "scopus_activa": "Scopus",
            "descontinuada_scopus": "Scopus",
            "publindex": "Publindex",
            "ods": "OpenAlex",
            "clasificacion_qs": "Scopus ASJC + QS Rankings",
            "qs_broad_areas": "Scopus (ASJC) + clasificacion QS",
            "apc_usd": apc_fuente if apc_fuente else "No disponible",
        }

    # legacy alias
    def find_revista_by_issn(self, issn: str, anio: Optional[int] = None) -> Optional[dict]:
        return self.find_completa(IssnNormalizado.parse(issn), anio=anio)

    def buscar_por_nombre(self, q: str, limit: int = 20) -> List[dict]:
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT source_id::text, titulo, issn_print, eissn, editorial, pais,
                       areas_tematicas, false AS is_homologada
                FROM scimago_records
                WHERE titulo ILIKE %s

                UNION ALL

                SELECT COALESCE(hom.issn_print, hom.issn_e) AS source_id,
                       hom.titulo, hom.issn_print, hom.issn_e AS eissn,
                       NULL AS editorial, NULL AS pais, NULL AS areas_tematicas,
                       true AS is_homologada
                FROM (
                    SELECT DISTINCT ON (ph.titulo) ph.titulo, ph.issn_print, ph.issn_e
                    FROM publindex_homologadas ph
                    WHERE ph.titulo ILIKE %s
                      AND (ph.issn_print IS NOT NULL OR ph.issn_e IS NOT NULL)
                      AND NOT EXISTS (
                          SELECT 1 FROM scimago_records r2
                          WHERE REPLACE(r2.issn_print,'-','') = REPLACE(ph.issn_print,'-','')
                             OR REPLACE(r2.eissn,'-','')      = REPLACE(ph.issn_print,'-','')
                             OR REPLACE(r2.issn_print,'-','') = REPLACE(ph.issn_e,'-','')
                             OR REPLACE(r2.eissn,'-','')      = REPLACE(ph.issn_e,'-','')
                      )
                    ORDER BY ph.titulo
                ) hom

                ORDER BY titulo
                LIMIT %s
                """,
                (f"%{q}%", f"%{q}%", limit),
            )
            return [dict(r) for r in cur.fetchall()]

    search_revistas_by_nombre = buscar_por_nombre

    def get_cuartiles_batch(
        self, issns: List[IssnNormalizado], anio: int
    ) -> Dict[str, Optional[str]]:
        """Una sola query para N ISSNs (resuelve N+1 en proyeccion de cuartiles)."""
        if not issns:
            return {}
        valores = set()
        for issn in issns:
            valores.add(issn.limpio)
            valores.add(issn.con_guion)
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(
                """
                SELECT r.issn_print, r.eissn, a.cuartil
                FROM scimago_anual a
                JOIN scimago_records r ON a.source_id = r.source_id
                WHERE a.anio = %s
                  AND (r.issn_print IN %s OR r.eissn IN %s)
                """,
                (anio, tuple(valores), tuple(valores)),
            )
            mapa: Dict[str, Optional[str]] = {}
            for row in cur.fetchall():
                cuartil = row.get("cuartil")
                for col in ("issn_print", "eissn"):
                    valor = row.get(col)
                    if valor:
                        mapa[valor] = cuartil
            return mapa

    def get_cuartil_por_issn_anio(
        self, issn_limpio: str, issn_con_guion: str, anio: int
    ) -> Optional[str]:
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT a.cuartil
                FROM scimago_anual a
                JOIN scimago_records r ON a.source_id = r.source_id
                WHERE (r.issn_print IN (%s, %s) OR r.eissn IN (%s, %s))
                  AND a.anio = %s
                LIMIT 1
                """,
                (issn_limpio, issn_con_guion, issn_limpio, issn_con_guion, anio),
            )
            row = cur.fetchone()
            return row[0] if row else None

    def listar_paises(self) -> List[str]:
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT DISTINCT TRIM(pais) FROM scimago_records
                WHERE pais IS NOT NULL AND TRIM(pais) != ''
                ORDER BY 1
                """
            )
            return [row[0] for row in cur.fetchall()]

    def listar_tipos(self) -> List[str]:
        with self.conn.cursor() as cur:
            cur.execute(
                "SELECT DISTINCT LOWER(TRIM(tipo)) FROM scimago_records WHERE tipo IS NOT NULL AND TRIM(tipo) != '' ORDER BY 1"
            )
            seen: set = set()
            result: List[str] = []
            for (tipo,) in cur.fetchall():
                canonical = self._TIPO_VARIANTES.get(tipo, tipo)
                if canonical not in seen:
                    seen.add(canonical)
                    result.append(canonical)
        return sorted(result)

    def listar_qs_broad_areas(self) -> List[dict]:
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute("SELECT id, nombre FROM qs_broad_faculty_area ORDER BY nombre")
            return [dict(r) for r in cur.fetchall()]

    def listar_qs_subject_areas(self, broad_id: Optional[int] = None) -> List[dict]:
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            if broad_id is not None:
                cur.execute(
                    """
                    SELECT
                        qs.id,
                        qs.nombre,
                        COALESCE(
                            json_agg(
                                json_build_object('id', b.id, 'nombre', b.nombre)
                                ORDER BY b.nombre
                            ) FILTER (WHERE b.id IS NOT NULL),
                            '[]'::json
                        ) AS broads
                    FROM qs_subject_area qs
                    JOIN qs_subject_broad sb ON sb.qs_subject_id = qs.id
                    LEFT JOIN qs_broad_faculty_area b ON b.id = sb.broad_id
                    WHERE qs.id IN (
                        SELECT qs_subject_id FROM qs_subject_broad WHERE broad_id = %s
                    )
                    GROUP BY qs.id, qs.nombre
                    ORDER BY qs.nombre
                    """,
                    (broad_id,),
                )
            else:
                cur.execute(
                    """
                    SELECT
                        qs.id,
                        qs.nombre,
                        COALESCE(
                            json_agg(
                                json_build_object('id', b.id, 'nombre', b.nombre)
                                ORDER BY b.nombre
                            ) FILTER (WHERE b.id IS NOT NULL),
                            '[]'::json
                        ) AS broads
                    FROM qs_subject_area qs
                    LEFT JOIN qs_subject_broad sb ON sb.qs_subject_id = qs.id
                    LEFT JOIN qs_broad_faculty_area b ON b.id = sb.broad_id
                    GROUP BY qs.id, qs.nombre
                    ORDER BY qs.nombre
                    """
                )
            return [dict(r) for r in cur.fetchall()]

    def listar_asjc_codes(self, qs_subject_id: Optional[int] = None) -> List[dict]:
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            if qs_subject_id is not None:
                cur.execute(
                    """
                    SELECT
                        a.asjc_code,
                        a.asjc_subject_name AS nombre,
                        COALESCE(
                            json_agg(
                                json_build_object('id', qs.id, 'nombre', qs.nombre)
                                ORDER BY qs.nombre
                            ) FILTER (WHERE qs.id IS NOT NULL),
                            '[]'::json
                        ) AS qs_subjects
                    FROM asjc_classification a
                    JOIN asjc_qs_subject aqs ON aqs.asjc_code = a.asjc_code
                    LEFT JOIN qs_subject_area qs ON qs.id = aqs.qs_subject_id
                    WHERE a.asjc_code IN (
                        SELECT asjc_code FROM asjc_qs_subject WHERE qs_subject_id = %s
                    )
                    GROUP BY a.asjc_code, a.asjc_subject_name
                    ORDER BY a.asjc_code
                    """,
                    (qs_subject_id,),
                )
            else:
                cur.execute(
                    """
                    SELECT
                        a.asjc_code,
                        a.asjc_subject_name AS nombre,
                        COALESCE(
                            json_agg(
                                json_build_object('id', qs.id, 'nombre', qs.nombre)
                                ORDER BY qs.nombre
                            ) FILTER (WHERE qs.id IS NOT NULL),
                            '[]'::json
                        ) AS qs_subjects
                    FROM asjc_classification a
                    LEFT JOIN asjc_qs_subject aqs ON aqs.asjc_code = a.asjc_code
                    LEFT JOIN qs_subject_area qs ON qs.id = aqs.qs_subject_id
                    GROUP BY a.asjc_code, a.asjc_subject_name
                    ORDER BY a.asjc_code
                    """
                )
            return [dict(r) for r in cur.fetchall()]

    def listar_frecuencias(self) -> List[str]:
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT DISTINCT frecuencia FROM latindex_records
                WHERE frecuencia IS NOT NULL AND frecuencia != ''
                ORDER BY frecuencia
                """
            )
            return [row[0] for row in cur.fetchall()]

    def contar_por_frecuencia(self, filtros: FiltrosRevista) -> List[dict]:
        """Cuenta revistas por frecuencia ignorando el filtro de frecuencia."""
        condiciones: List[str] = ["l.frecuencia IS NOT NULL AND TRIM(l.frecuencia) != ''"]
        params: dict = {}

        if filtros.open_access is True:
            condiciones.append(
                """(
                    r.open_access = TRUE
                    OR l.acceso_abierto = TRUE
                    OR EXISTS (
                        SELECT 1 FROM doaj_records d
                        WHERE d.pissn = r.issn_print OR d.eissn = r.eissn
                           OR d.pissn = r.eissn   OR d.eissn = r.issn_print
                    )
                )"""
            )
        elif filtros.open_access is False:
            condiciones.append(
                """(
                    COALESCE(r.open_access, FALSE) = FALSE
                    AND COALESCE(l.acceso_abierto, FALSE) = FALSE
                    AND NOT EXISTS (
                        SELECT 1 FROM doaj_records d
                        WHERE d.pissn = r.issn_print OR d.eissn = r.eissn
                           OR d.pissn = r.eissn   OR d.eissn = r.issn_print
                    )
                )"""
            )

        if filtros.cobertura_desde is not None or filtros.cobertura_hasta is not None:
            cob_conds = ["(REPLACE(se.issn,'-','') = REPLACE(r.issn_print,'-','') OR REPLACE(se.eissn,'-','') = REPLACE(r.eissn,'-',''))"]
            if filtros.cobertura_hasta is not None:
                cob_conds.append("sc.anio_inicio <= %(cob_hasta)s")
                params["cob_hasta"] = filtros.cobertura_hasta
            if filtros.cobertura_desde is not None:
                cob_conds.append("(sc.anio_fin >= %(cob_desde)s OR sc.anio_fin IS NULL)")
                params["cob_desde"] = filtros.cobertura_desde
            condiciones.append(f"""
                EXISTS (
                    SELECT 1 FROM scopus_coverage sc
                    JOIN scopus_excelmar se ON sc.source_id = se.source_id
                    WHERE {' AND '.join(cob_conds)}
                )
            """)

        if filtros.pais:
            condiciones.append("LOWER(TRIM(r.pais)) = LOWER(TRIM(%(pais)s))")
            params["pais"] = filtros.pais

        if filtros.tipo:
            condiciones.append("LOWER(TRIM(r.tipo)) = LOWER(TRIM(%(tipo)s))")
            params["tipo"] = filtros.tipo

        if filtros.editorial:
            condiciones.append("r.editorial ILIKE %(editorial)s")
            params["editorial"] = f"%{filtros.editorial.strip()}%"

        if filtros.cuartiles:
            condiciones.append(
                """
                (SELECT sa3.cuartil FROM scimago_anual sa3
                 WHERE sa3.source_id = r.source_id
                 ORDER BY sa3.anio DESC LIMIT 1) IN %(cuartiles)s
                """
            )
            params["cuartiles"] = tuple(filtros.cuartiles)

        apc_exists_sql = """
            EXISTS (
                SELECT 1 FROM openalex_records o
                JOIN revista_issn_index i ON o.id = i.openalex_record_id
                WHERE i.issn IN (
                    r.issn_print,
                    SUBSTR(REPLACE(r.issn_print,'-',''),1,4)||'-'||SUBSTR(REPLACE(r.issn_print,'-',''),5,4),
                    r.eissn,
                    SUBSTR(REPLACE(r.eissn,'-',''),1,4)||'-'||SUBSTR(REPLACE(r.eissn,'-',''),5,4)
                ) AND o.apc_usd IS NOT NULL
                {extra}
            )
        """
        if filtros.apc_min is not None:
            condiciones.append(apc_exists_sql.format(extra="AND o.apc_usd >= %(apc_min)s"))
            params["apc_min"] = filtros.apc_min
        if filtros.apc_max is not None:
            condiciones.append(apc_exists_sql.format(extra="AND o.apc_usd <= %(apc_max)s"))
            params["apc_max"] = filtros.apc_max

        if filtros.qs_broad_ids:
            condiciones.append("""
                EXISTS (
                    SELECT 1
                    FROM scopus_excelmar se
                    JOIN revista_asjc ra      ON ra.source_id = se.source_id
                    JOIN asjc_qs_subject aqs  ON aqs.asjc_code = ra.asjc_code
                    JOIN qs_subject_broad sb  ON sb.qs_subject_id = aqs.qs_subject_id
                    WHERE sb.broad_id IN %(qs_broad_ids)s
                      AND (
                          REPLACE(se.issn,'-','')  = REPLACE(r.issn_print,'-','') OR REPLACE(se.eissn,'-','') = REPLACE(r.eissn,'-','')
                       OR REPLACE(se.issn,'-','')  = REPLACE(r.eissn,'-','')      OR REPLACE(se.eissn,'-','') = REPLACE(r.issn_print,'-','')
                      )
                )
            """)
            params["qs_broad_ids"] = tuple(filtros.qs_broad_ids)

        if filtros.qs_subject_ids:
            condiciones.append("""
                EXISTS (
                    SELECT 1
                    FROM scopus_excelmar se
                    JOIN revista_asjc ra      ON ra.source_id = se.source_id
                    JOIN asjc_qs_subject aqs  ON aqs.asjc_code = ra.asjc_code
                    WHERE aqs.qs_subject_id IN %(qs_subject_ids)s
                      AND (
                          REPLACE(se.issn,'-','')  = REPLACE(r.issn_print,'-','') OR REPLACE(se.eissn,'-','') = REPLACE(r.eissn,'-','')
                       OR REPLACE(se.issn,'-','')  = REPLACE(r.eissn,'-','')      OR REPLACE(se.eissn,'-','') = REPLACE(r.issn_print,'-','')
                      )
                )
            """)
            params["qs_subject_ids"] = tuple(filtros.qs_subject_ids)

        if filtros.asjc_codes:
            condiciones.append("""
                EXISTS (
                    SELECT 1
                    FROM scopus_excelmar se
                    JOIN revista_asjc ra ON ra.source_id = se.source_id
                    WHERE ra.asjc_code IN %(asjc_codes)s
                      AND (
                          REPLACE(se.issn,'-','')  = REPLACE(r.issn_print,'-','') OR REPLACE(se.eissn,'-','') = REPLACE(r.eissn,'-','')
                       OR REPLACE(se.issn,'-','')  = REPLACE(r.eissn,'-','')      OR REPLACE(se.eissn,'-','') = REPLACE(r.issn_print,'-','')
                      )
                )
            """)
            params["asjc_codes"] = tuple(filtros.asjc_codes)

        if filtros.publindex_clasificaciones:
            condiciones.append("""
                (
                    REPLACE(r.issn_print,'-','') IN (
                        SELECT REPLACE(pi.issn,'-','')
                        FROM publindex_issns pi
                        JOIN publindex_revistas pr ON pi.revista_id = pr.id
                        WHERE pr.clasificacion_actual IN %(publindex_clasificaciones_frec)s
                    )
                    OR REPLACE(r.eissn,'-','') IN (
                        SELECT REPLACE(pi.issn,'-','')
                        FROM publindex_issns pi
                        JOIN publindex_revistas pr ON pi.revista_id = pr.id
                        WHERE pr.clasificacion_actual IN %(publindex_clasificaciones_frec)s
                    )
                )
            """)
            params["publindex_clasificaciones_frec"] = tuple(filtros.publindex_clasificaciones)

        where_clause = "WHERE " + " AND ".join(condiciones)

        query = f"""
            SELECT
                TRIM(l.frecuencia) AS frecuencia,
                COUNT(DISTINCT r.source_id) AS cantidad
            FROM scimago_records r
            LEFT JOIN latindex_records l ON (
                REPLACE(l.issn_busqueda, '-', '') = REPLACE(r.issn_print, '-', '')
                OR REPLACE(l.issn, '-', '') = REPLACE(r.issn_print, '-', '')
            )
            {where_clause}
            GROUP BY TRIM(l.frecuencia)
            ORDER BY TRIM(l.frecuencia)
        """

        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params)
            return [dict(r) for r in cur.fetchall()]

    def contar_por_clasificacion_publindex(self, filtros: FiltrosRevista) -> List[dict]:
        """Cuenta revistas por clasificación Publindex, solo las que también están en scimago_records."""
        condiciones: List[str] = []
        params: dict = {}

        if filtros.open_access is True:
            condiciones.append(
                """(
                    r.open_access = TRUE
                    OR l.acceso_abierto = TRUE
                    OR EXISTS (
                        SELECT 1 FROM doaj_records d
                        WHERE d.pissn = r.issn_print OR d.eissn = r.eissn
                           OR d.pissn = r.eissn   OR d.eissn = r.issn_print
                    )
                )"""
            )
        elif filtros.open_access is False:
            condiciones.append(
                """(
                    COALESCE(r.open_access, FALSE) = FALSE
                    AND COALESCE(l.acceso_abierto, FALSE) = FALSE
                    AND NOT EXISTS (
                        SELECT 1 FROM doaj_records d
                        WHERE d.pissn = r.issn_print OR d.eissn = r.eissn
                           OR d.pissn = r.eissn   OR d.eissn = r.issn_print
                    )
                )"""
            )

        if filtros.cobertura_desde is not None or filtros.cobertura_hasta is not None:
            cob_conds = ["(REPLACE(se.issn,'-','') = REPLACE(r.issn_print,'-','') OR REPLACE(se.eissn,'-','') = REPLACE(r.eissn,'-',''))"]
            if filtros.cobertura_hasta is not None:
                cob_conds.append("sc.anio_inicio <= %(cob_hasta)s")
                params["cob_hasta"] = filtros.cobertura_hasta
            if filtros.cobertura_desde is not None:
                cob_conds.append("(sc.anio_fin >= %(cob_desde)s OR sc.anio_fin IS NULL)")
                params["cob_desde"] = filtros.cobertura_desde
            condiciones.append(f"""
                EXISTS (
                    SELECT 1 FROM scopus_coverage sc
                    JOIN scopus_excelmar se ON sc.source_id = se.source_id
                    WHERE {' AND '.join(cob_conds)}
                )
            """)

        if filtros.pais:
            condiciones.append("LOWER(TRIM(r.pais)) = LOWER(TRIM(%(pais)s))")
            params["pais"] = filtros.pais

        if filtros.tipo:
            condiciones.append("LOWER(TRIM(r.tipo)) = LOWER(TRIM(%(tipo)s))")
            params["tipo"] = filtros.tipo

        if filtros.editorial:
            condiciones.append("r.editorial ILIKE %(editorial)s")
            params["editorial"] = f"%{filtros.editorial.strip()}%"

        if filtros.cuartiles:
            condiciones.append(
                """
                (SELECT sa3.cuartil FROM scimago_anual sa3
                 WHERE sa3.source_id = r.source_id
                 ORDER BY sa3.anio DESC LIMIT 1) IN %(cuartiles)s
                """
            )
            params["cuartiles"] = tuple(filtros.cuartiles)

        apc_exists_sql = """
            EXISTS (
                SELECT 1 FROM openalex_records o
                JOIN revista_issn_index i ON o.id = i.openalex_record_id
                WHERE i.issn IN (
                    r.issn_print,
                    SUBSTR(REPLACE(r.issn_print,'-',''),1,4)||'-'||SUBSTR(REPLACE(r.issn_print,'-',''),5,4),
                    r.eissn,
                    SUBSTR(REPLACE(r.eissn,'-',''),1,4)||'-'||SUBSTR(REPLACE(r.eissn,'-',''),5,4)
                ) AND o.apc_usd IS NOT NULL
                {extra}
            )
        """
        if filtros.apc_min is not None:
            condiciones.append(apc_exists_sql.format(extra="AND o.apc_usd >= %(apc_min)s"))
            params["apc_min"] = filtros.apc_min
        if filtros.apc_max is not None:
            condiciones.append(apc_exists_sql.format(extra="AND o.apc_usd <= %(apc_max)s"))
            params["apc_max"] = filtros.apc_max

        if filtros.qs_broad_ids:
            condiciones.append("""
                EXISTS (
                    SELECT 1
                    FROM scopus_excelmar se
                    JOIN revista_asjc ra      ON ra.source_id = se.source_id
                    JOIN asjc_qs_subject aqs  ON aqs.asjc_code = ra.asjc_code
                    JOIN qs_subject_broad sb  ON sb.qs_subject_id = aqs.qs_subject_id
                    WHERE sb.broad_id IN %(qs_broad_ids)s
                      AND (
                          REPLACE(se.issn,'-','')  = REPLACE(r.issn_print,'-','') OR REPLACE(se.eissn,'-','') = REPLACE(r.eissn,'-','')
                       OR REPLACE(se.issn,'-','')  = REPLACE(r.eissn,'-','')      OR REPLACE(se.eissn,'-','') = REPLACE(r.issn_print,'-','')
                      )
                )
            """)
            params["qs_broad_ids"] = tuple(filtros.qs_broad_ids)

        if filtros.qs_subject_ids:
            condiciones.append("""
                EXISTS (
                    SELECT 1
                    FROM scopus_excelmar se
                    JOIN revista_asjc ra      ON ra.source_id = se.source_id
                    JOIN asjc_qs_subject aqs  ON aqs.asjc_code = ra.asjc_code
                    WHERE aqs.qs_subject_id IN %(qs_subject_ids)s
                      AND (
                          REPLACE(se.issn,'-','')  = REPLACE(r.issn_print,'-','') OR REPLACE(se.eissn,'-','') = REPLACE(r.eissn,'-','')
                       OR REPLACE(se.issn,'-','')  = REPLACE(r.eissn,'-','')      OR REPLACE(se.eissn,'-','') = REPLACE(r.issn_print,'-','')
                      )
                )
            """)
            params["qs_subject_ids"] = tuple(filtros.qs_subject_ids)

        if filtros.asjc_codes:
            condiciones.append("""
                EXISTS (
                    SELECT 1
                    FROM scopus_excelmar se
                    JOIN revista_asjc ra ON ra.source_id = se.source_id
                    WHERE ra.asjc_code IN %(asjc_codes)s
                      AND (
                          REPLACE(se.issn,'-','')  = REPLACE(r.issn_print,'-','') OR REPLACE(se.eissn,'-','') = REPLACE(r.eissn,'-','')
                       OR REPLACE(se.issn,'-','')  = REPLACE(r.eissn,'-','')      OR REPLACE(se.eissn,'-','') = REPLACE(r.issn_print,'-','')
                      )
                )
            """)
            params["asjc_codes"] = tuple(filtros.asjc_codes)

        if filtros.frecuencia:
            condiciones.append("LOWER(TRIM(l.frecuencia)) = LOWER(TRIM(%(frecuencia)s))")
            params["frecuencia"] = filtros.frecuencia

        where_extra = " AND ".join(condiciones) if condiciones else ""
        where_clause = f"WHERE {where_extra}" if where_extra else ""

        query = f"""
            SELECT pr.clasificacion_actual AS clasificacion, COUNT(DISTINCT r.source_id) AS cantidad
            FROM scimago_records r
            LEFT JOIN latindex_records l ON (
                REPLACE(l.issn_busqueda, '-', '') = REPLACE(r.issn_print, '-', '')
                OR REPLACE(l.issn, '-', '') = REPLACE(r.issn_print, '-', '')
            )
            JOIN publindex_issns pi ON (
                REPLACE(pi.issn,'-','') = REPLACE(r.issn_print,'-','')
                OR REPLACE(pi.issn,'-','') = REPLACE(r.eissn,'-','')
            )
            JOIN publindex_revistas pr ON pi.revista_id = pr.id
            {where_clause}
            GROUP BY pr.clasificacion_actual
            ORDER BY pr.clasificacion_actual
        """

        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params)
            return [dict(r) for r in cur.fetchall()]

    def listar_cuartiles(self) -> List[str]:
        # Valores fijos SCImago. Evita DISTINCT sobre toda scimago_anual.
        return ["Q1", "Q2", "Q3", "Q4"]

    def listar_editoriales(self, q: Optional[str] = None, limit: int = 20) -> List[str]:
        """
        Lista editoriales para autocomplete. Si `q` viene, filtra por substring
        case-insensitive. Si no, devuelve las primeras `limit` editoriales en orden alfabetico.
        """
        if q:
            with self.conn.cursor() as cur:
                # GROUP BY (no DISTINCT) permite ORDER BY con CASE no presente en SELECT
                cur.execute(
                    """
                    SELECT editorial FROM scimago_records
                    WHERE editorial IS NOT NULL AND editorial != ''
                      AND editorial ILIKE %s
                    GROUP BY editorial
                    ORDER BY
                        -- prefijo primero, despues substring
                        CASE WHEN editorial ILIKE %s THEN 0 ELSE 1 END,
                        editorial
                    LIMIT %s
                    """,
                    (f"%{q.strip()}%", f"{q.strip()}%", limit),
                )
                return [row[0] for row in cur.fetchall()]

        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT DISTINCT editorial FROM scimago_records
                WHERE editorial IS NOT NULL AND editorial != ''
                ORDER BY editorial
                LIMIT %s
                """,
                (limit,),
            )
            return [row[0] for row in cur.fetchall()]

    def obtener_publindex_batch(self, issns: List[str]) -> dict:
        """Devuelve {issn_sin_guion: clasificacion_actual} para los ISSNs dados."""
        if not issns:
            return {}
        with self.conn.cursor() as cur:
            cur.execute(
                """
                SELECT REPLACE(pi.issn, '-', '') AS issn_norm, pr.clasificacion_actual
                FROM publindex_issns pi
                JOIN publindex_revistas pr ON pi.revista_id = pr.id
                WHERE REPLACE(pi.issn, '-', '') = ANY(%s)
                """,
                (issns,),
            )
            return {row[0]: row[1] for row in cur.fetchall()}

    def filtrar(self, filtros: FiltrosRevista) -> Tuple[int, List[dict]]:
        """Filtro avanzado paginado con total real y sin N+1."""
        condiciones: List[str] = []
        params: dict = {}

        # Modo exclusivo homologadas
        if filtros.homologada_clasificaciones:
            return self._filtrar_homologadas(filtros)

        if filtros.open_access is True:
            condiciones.append(
                """(
                    r.open_access = TRUE
                    OR l.acceso_abierto = TRUE
                    OR EXISTS (
                        SELECT 1 FROM doaj_records d
                        WHERE d.pissn = r.issn_print OR d.eissn = r.eissn
                           OR d.pissn = r.eissn   OR d.eissn = r.issn_print
                    )
                )"""
            )
        elif filtros.open_access is False:
            condiciones.append(
                """(
                    COALESCE(r.open_access, FALSE) = FALSE
                    AND COALESCE(l.acceso_abierto, FALSE) = FALSE
                    AND NOT EXISTS (
                        SELECT 1 FROM doaj_records d
                        WHERE d.pissn = r.issn_print OR d.eissn = r.eissn
                           OR d.pissn = r.eissn   OR d.eissn = r.issn_print
                    )
                )"""
            )

        if filtros.frecuencia:
            # Match equality sobre LOWER(TRIM(...)) para usar idx_latindex_frecuencia_lower
            condiciones.append(
                "LOWER(TRIM(l.frecuencia)) = LOWER(TRIM(%(frecuencia)s))"
            )
            params["frecuencia"] = filtros.frecuencia

        if filtros.cobertura_desde is not None or filtros.cobertura_hasta is not None:
            cob_conds = ["(REPLACE(se.issn,'-','') = REPLACE(r.issn_print,'-','') OR REPLACE(se.eissn,'-','') = REPLACE(r.eissn,'-',''))"]
            if filtros.cobertura_hasta is not None:
                cob_conds.append("sc.anio_inicio <= %(cob_hasta)s")
                params["cob_hasta"] = filtros.cobertura_hasta
            if filtros.cobertura_desde is not None:
                cob_conds.append("(sc.anio_fin >= %(cob_desde)s OR sc.anio_fin IS NULL)")
                params["cob_desde"] = filtros.cobertura_desde
            condiciones.append(f"""
                EXISTS (
                    SELECT 1 FROM scopus_coverage sc
                    JOIN scopus_excelmar se ON sc.source_id = se.source_id
                    WHERE {' AND '.join(cob_conds)}
                )
            """)

        if filtros.pais:
            # Match equality sobre LOWER(TRIM(...)) para usar idx_scimago_pais_lower
            condiciones.append(
                "LOWER(TRIM(r.pais)) = LOWER(TRIM(%(pais)s))"
            )
            params["pais"] = filtros.pais

        if filtros.tipo:
            # Match equality sobre LOWER(TRIM(...)) para usar idx_scimago_tipo_lower
            condiciones.append(
                "LOWER(TRIM(r.tipo)) = LOWER(TRIM(%(tipo)s))"
            )
            params["tipo"] = filtros.tipo

        if filtros.editorial:
            # Substring match — usa trigram index si esta disponible
            condiciones.append("r.editorial ILIKE %(editorial)s")
            params["editorial"] = f"%{filtros.editorial.strip()}%"

        if filtros.cuartiles:
            # Cuartil de la metrica mas reciente. ORDER BY anio DESC LIMIT 1
            # con idx_scimago_anual_source_anio_desc = 1 lookup por fila
            condiciones.append(
                """
                (SELECT sa3.cuartil FROM scimago_anual sa3
                 WHERE sa3.source_id = r.source_id
                 ORDER BY sa3.anio DESC LIMIT 1) IN %(cuartiles)s
                """
            )
            params["cuartiles"] = tuple(filtros.cuartiles)

        apc_exists_sql = """
            EXISTS (
                SELECT 1 FROM openalex_records o
                JOIN revista_issn_index i ON o.id = i.openalex_record_id
                WHERE i.issn IN (
                    r.issn_print,
                    SUBSTR(REPLACE(r.issn_print,'-',''),1,4)||'-'||SUBSTR(REPLACE(r.issn_print,'-',''),5,4),
                    r.eissn,
                    SUBSTR(REPLACE(r.eissn,'-',''),1,4)||'-'||SUBSTR(REPLACE(r.eissn,'-',''),5,4)
                ) AND o.apc_usd IS NOT NULL
                {extra}
            )
        """
        if filtros.apc_min is not None:
            condiciones.append(apc_exists_sql.format(extra="AND o.apc_usd >= %(apc_min)s"))
            params["apc_min"] = filtros.apc_min
        if filtros.apc_max is not None:
            condiciones.append(apc_exists_sql.format(extra="AND o.apc_usd <= %(apc_max)s"))
            params["apc_max"] = filtros.apc_max

        # Filtros jerarquicos QS / ASJC. Se combinan con AND si se reciben varios
        # (el frontend normalmente envia solo el nivel mas fino seleccionado).
        if filtros.qs_broad_ids:
            condiciones.append("""
                EXISTS (
                    SELECT 1
                    FROM scopus_excelmar se
                    JOIN revista_asjc ra      ON ra.source_id = se.source_id
                    JOIN asjc_qs_subject aqs  ON aqs.asjc_code = ra.asjc_code
                    JOIN qs_subject_broad sb  ON sb.qs_subject_id = aqs.qs_subject_id
                    WHERE sb.broad_id IN %(qs_broad_ids)s
                      AND (
                          REPLACE(se.issn,'-','')  = REPLACE(r.issn_print,'-','') OR REPLACE(se.eissn,'-','') = REPLACE(r.eissn,'-','')
                       OR REPLACE(se.issn,'-','')  = REPLACE(r.eissn,'-','')      OR REPLACE(se.eissn,'-','') = REPLACE(r.issn_print,'-','')
                      )
                )
            """)
            params["qs_broad_ids"] = tuple(filtros.qs_broad_ids)

        if filtros.qs_subject_ids:
            condiciones.append("""
                EXISTS (
                    SELECT 1
                    FROM scopus_excelmar se
                    JOIN revista_asjc ra      ON ra.source_id = se.source_id
                    JOIN asjc_qs_subject aqs  ON aqs.asjc_code = ra.asjc_code
                    WHERE aqs.qs_subject_id IN %(qs_subject_ids)s
                      AND (
                          REPLACE(se.issn,'-','')  = REPLACE(r.issn_print,'-','') OR REPLACE(se.eissn,'-','') = REPLACE(r.eissn,'-','')
                       OR REPLACE(se.issn,'-','')  = REPLACE(r.eissn,'-','')      OR REPLACE(se.eissn,'-','') = REPLACE(r.issn_print,'-','')
                      )
                )
            """)
            params["qs_subject_ids"] = tuple(filtros.qs_subject_ids)

        if filtros.asjc_codes:
            condiciones.append("""
                EXISTS (
                    SELECT 1
                    FROM scopus_excelmar se
                    JOIN revista_asjc ra ON ra.source_id = se.source_id
                    WHERE ra.asjc_code IN %(asjc_codes)s
                      AND (
                          REPLACE(se.issn,'-','')  = REPLACE(r.issn_print,'-','') OR REPLACE(se.eissn,'-','') = REPLACE(r.eissn,'-','')
                       OR REPLACE(se.issn,'-','')  = REPLACE(r.eissn,'-','')      OR REPLACE(se.eissn,'-','') = REPLACE(r.issn_print,'-','')
                      )
                )
            """)
            params["asjc_codes"] = tuple(filtros.asjc_codes)

        if filtros.publindex_clasificaciones:
            # IN no-correlacionado: el planner materializa el set de ISSNs UNA vez
            # y hace hash semi-join contra idx_scimago_issn_print_normalized /
            # idx_scimago_eissn_normalized. Mucho más rápido que EXISTS correlacionado.
            condiciones.append("""
                (
                    REPLACE(r.issn_print,'-','') IN (
                        SELECT REPLACE(pi.issn,'-','')
                        FROM publindex_issns pi
                        JOIN publindex_revistas pr ON pi.revista_id = pr.id
                        WHERE pr.clasificacion_actual IN %(publindex_clasificaciones)s
                    )
                    OR REPLACE(r.eissn,'-','') IN (
                        SELECT REPLACE(pi.issn,'-','')
                        FROM publindex_issns pi
                        JOIN publindex_revistas pr ON pi.revista_id = pr.id
                        WHERE pr.clasificacion_actual IN %(publindex_clasificaciones)s
                    )
                )
            """)
            params["publindex_clasificaciones"] = tuple(filtros.publindex_clasificaciones)

        where_extra = " AND ".join(condiciones) if condiciones else ""
        where_clause = f"WHERE {where_extra}" if where_extra else ""

        # Revistas que solo están en publindex_homologadas (sin match en scimago).
        # Solo se incluyen cuando no hay filtros activos (no tienen metadatos de pais,
        # tipo, open_access, etc.).
        _not_in_scimago = """
            NOT EXISTS (
                SELECT 1 FROM scimago_records r2
                WHERE REPLACE(r2.issn_print, '-', '') = REPLACE(ph.issn_print, '-', '')
                   OR REPLACE(r2.eissn,      '-', '') = REPLACE(ph.issn_print, '-', '')
                   OR REPLACE(r2.issn_print, '-', '') = REPLACE(ph.issn_e,     '-', '')
                   OR REPLACE(r2.eissn,      '-', '') = REPLACE(ph.issn_e,     '-', '')
            )
        """
        _hom_where = f"(ph.issn_print IS NOT NULL OR ph.issn_e IS NOT NULL) AND {_not_in_scimago}"

        if not condiciones:
            _hom_union = f"""
                UNION ALL
                SELECT
                    NULL::bigint  AS source_id,
                    ph.titulo,
                    ph.issn_print,
                    ph.issn_e     AS eissn,
                    NULL::text    AS tipo,
                    NULL          AS areas_tematicas,
                    NULL::boolean AS open_access,
                    FALSE         AS acceso_abierto,
                    NULL::text    AS pais,
                    NULL::text    AS editorial
                FROM publindex_homologadas ph
                WHERE {_hom_where}
            """
            _hom_count = f"""
                UNION ALL
                SELECT 1 FROM publindex_homologadas ph WHERE {_hom_where}
            """
        else:
            _hom_union = ""
            _hom_count = ""

        # 1) Query liviana de conteo — sin LATERAL ni window function.
        count_query = f"""
            SELECT COUNT(*) AS total FROM (
                SELECT 1
                FROM scimago_records r
                LEFT JOIN latindex_records l ON (
                    REPLACE(l.issn_busqueda, '-', '') = REPLACE(r.issn_print, '-', '')
                    OR REPLACE(l.issn, '-', '') = REPLACE(r.issn_print, '-', '')
                )
                {where_clause}
                {_hom_count}
            ) _cnt
        """
        with self.conn.cursor() as cnt_cur:
            cnt_cur.execute(count_query, params)
            total = int(cnt_cur.fetchone()[0] or 0)

        if total == 0:
            return (0, [])

        # 2) Query de datos paginada.
        params["limit"] = filtros.limit
        params["offset"] = filtros.offset

        cte = f"""
            SELECT
                r.source_id, r.titulo, r.issn_print, r.eissn, r.tipo,
                r.areas_tematicas, r.open_access, l.acceso_abierto,
                r.pais, r.editorial
            FROM scimago_records r
            LEFT JOIN latindex_records l ON (
                REPLACE(l.issn_busqueda, '-', '') = REPLACE(r.issn_print, '-', '')
                OR REPLACE(l.issn, '-', '') = REPLACE(r.issn_print, '-', '')
            )
            {where_clause}
            {_hom_union}
            ORDER BY titulo
            LIMIT %(limit)s OFFSET %(offset)s
        """

        query = f"""
            WITH pagina AS (
                {cte}
            )
            SELECT
                p.titulo,
                p.issn_print,
                p.eissn,
                p.tipo,
                p.areas_tematicas,
                p.open_access,
                (p.open_access = TRUE
                  OR p.acceso_abierto = TRUE
                  OR EXISTS (SELECT 1 FROM doaj_records d2
                             WHERE d2.pissn = p.issn_print OR d2.eissn = p.eissn
                                OR d2.pissn = p.eissn   OR d2.eissn = p.issn_print)
                ) AS open_access_efectivo,
                p.pais,
                p.editorial,
                cobertura.data AS cobertura_periodos,
                ultima.data AS ultima_metrica,
                apc_oa.apc_usd AS apc_openalex,
                apc_oa.apc_moneda AS apc_moneda,
                apc_oa.apc_precio AS apc_precio_original,
                apc_doaj.valor AS apc_doaj,
                COALESCE(apc_oa.apc_usd::text, apc_doaj.valor) AS apc_display
            FROM pagina p
            LEFT JOIN LATERAL (
                SELECT jsonb_build_object('cuartil', sa2.cuartil, 'sjr', sa2.sjr, 'anio', sa2.anio) AS data
                FROM scimago_anual sa2
                WHERE sa2.source_id = p.source_id
                ORDER BY sa2.anio DESC
                LIMIT 1
            ) ultima ON TRUE
            LEFT JOIN LATERAL (
                SELECT jsonb_agg(jsonb_build_object('inicio', sc.anio_inicio, 'fin', sc.anio_fin) ORDER BY sc.anio_inicio) AS data
                FROM scopus_coverage sc
                JOIN scopus_excelmar se ON sc.source_id = se.source_id
                WHERE REPLACE(se.issn,'-','') = REPLACE(p.issn_print,'-','') OR REPLACE(se.eissn,'-','') = REPLACE(p.eissn,'-','')
            ) cobertura ON TRUE
            LEFT JOIN LATERAL (
                SELECT o.apc_usd, o.apc_moneda, o.apc_precio
                FROM openalex_records o
                JOIN revista_issn_index i ON o.id = i.openalex_record_id
                WHERE i.issn IN (
                    p.issn_print,
                    SUBSTR(REPLACE(p.issn_print,'-',''),1,4)||'-'||SUBSTR(REPLACE(p.issn_print,'-',''),5,4),
                    p.eissn,
                    SUBSTR(REPLACE(p.eissn,'-',''),1,4)||'-'||SUBSTR(REPLACE(p.eissn,'-',''),5,4)
                ) AND o.apc_usd IS NOT NULL
                LIMIT 1
            ) apc_oa ON TRUE
            LEFT JOIN LATERAL (
                SELECT d.apc_max::text AS valor
                FROM doaj_records d
                WHERE d.pissn = p.issn_print OR d.eissn = p.eissn
                   OR d.pissn = p.eissn   OR d.eissn = p.issn_print
                LIMIT 1
            ) apc_doaj ON TRUE
            ORDER BY p.titulo
        """

        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(query, params)
            rows = cur.fetchall()
            return (total, [dict(r) for r in rows])

    def _filtrar_homologadas(self, filtros: "FiltrosRevista") -> Tuple[int, List[dict]]:
        """Modo exclusivo: revistas homologadas para las calificaciones dadas.
        Calcula primero los ISSNs homologados (set pequeño) y luego join con scimago."""
        califs = tuple(filtros.homologada_clasificaciones)
        params: dict = {"califs": califs}

        # CTE MATERIALIZED: calculada una sola vez sobre la tabla pequeña de homologadas.
        # Evita hacer REPLACE() cruzado contra toda scimago_records por cada fila.
        base_cte = """
            WITH hom AS MATERIALIZED (
                SELECT DISTINCT ON (COALESCE(
                           REPLACE(ph.issn_print, '-', ''),
                           REPLACE(ph.issn_e,    '-', '')
                       ))
                       ph.titulo,
                       ph.issn_print,
                       ph.issn_e,
                       REPLACE(ph.issn_print, '-', '') AS ip_norm,
                       REPLACE(ph.issn_e,    '-', '') AS ie_norm
                FROM publindex_homologadas ph
                WHERE (ph.issn_print IS NOT NULL OR ph.issn_e IS NOT NULL)
                  AND EXISTS (
                      SELECT 1 FROM publindex_homologadas_historial hh
                      WHERE hh.homologada_id = ph.homologada_id
                        AND hh.calificacion IN %(califs)s
                  )
            )
        """

        sql_scimago = """
            SELECT r.source_id, r.titulo, r.issn_print, r.eissn, r.tipo,
                   r.areas_tematicas, r.open_access,
                   COALESCE(l.acceso_abierto, FALSE) AS acceso_abierto,
                   r.pais, r.editorial
            FROM scimago_records r
            LEFT JOIN latindex_records l ON (
                REPLACE(l.issn_busqueda,'-','') = REPLACE(r.issn_print,'-','')
                OR REPLACE(l.issn,'-','') = REPLACE(r.issn_print,'-','')
            )
            WHERE EXISTS (
                SELECT 1 FROM hom h
                WHERE h.ip_norm = REPLACE(r.issn_print,'-','')
                   OR h.ie_norm = REPLACE(r.issn_print,'-','')
                   OR h.ip_norm = REPLACE(r.eissn,'-','')
                   OR h.ie_norm = REPLACE(r.eissn,'-','')
            )
        """

        sql_hom_only = """
            SELECT NULL::text AS source_id, h.titulo, h.issn_print,
                   h.issn_e AS eissn, NULL::text AS tipo, NULL AS areas_tematicas,
                   NULL::boolean AS open_access, FALSE AS acceso_abierto,
                   NULL::text AS pais, NULL::text AS editorial
            FROM hom h
            WHERE NOT EXISTS (
                SELECT 1 FROM scimago_records r2
                WHERE REPLACE(r2.issn_print,'-','') = h.ip_norm
                   OR REPLACE(r2.eissn,'-','')      = h.ip_norm
                   OR REPLACE(r2.issn_print,'-','') = h.ie_norm
                   OR REPLACE(r2.eissn,'-','')      = h.ie_norm
            )
        """

        count_sql = f"""
            {base_cte}
            SELECT COUNT(*) FROM (
                {sql_scimago}
                UNION ALL
                {sql_hom_only}
            ) _cnt
        """
        with self.conn.cursor() as cnt_cur:
            cnt_cur.execute(count_sql, params)
            total = int(cnt_cur.fetchone()[0] or 0)

        if total == 0:
            return (0, [])

        params["limit"] = filtros.limit
        params["offset"] = filtros.offset

        data_sql = f"""
            {base_cte},
            pagina AS (
                {sql_scimago}
                UNION ALL
                {sql_hom_only}
                ORDER BY titulo
                LIMIT %(limit)s OFFSET %(offset)s
            )
            SELECT
                p.titulo, p.issn_print, p.eissn, p.tipo, p.areas_tematicas,
                p.open_access,
                (p.open_access = TRUE OR p.acceso_abierto = TRUE
                 OR EXISTS (SELECT 1 FROM doaj_records d2
                            WHERE d2.pissn = p.issn_print OR d2.eissn = p.eissn
                               OR d2.pissn = p.eissn   OR d2.eissn = p.issn_print)
                ) AS open_access_efectivo,
                p.pais, p.editorial,
                cobertura.data AS cobertura_periodos,
                ultima.data    AS ultima_metrica,
                apc_oa.apc_usd    AS apc_openalex,
                apc_oa.apc_moneda AS apc_moneda,
                apc_oa.apc_precio AS apc_precio_original,
                apc_doaj.valor    AS apc_doaj,
                COALESCE(apc_oa.apc_usd::text, apc_doaj.valor) AS apc_display
            FROM pagina p
            LEFT JOIN LATERAL (
                SELECT jsonb_build_object('cuartil', sa2.cuartil, 'sjr', sa2.sjr, 'anio', sa2.anio) AS data
                FROM scimago_anual sa2
                WHERE sa2.source_id = p.source_id
                ORDER BY sa2.anio DESC LIMIT 1
            ) ultima ON TRUE
            LEFT JOIN LATERAL (
                SELECT jsonb_agg(jsonb_build_object('inicio', sc.anio_inicio, 'fin', sc.anio_fin) ORDER BY sc.anio_inicio) AS data
                FROM scopus_coverage sc
                JOIN scopus_excelmar se ON sc.source_id = se.source_id
                WHERE REPLACE(se.issn,'-','') = REPLACE(p.issn_print,'-','')
                   OR REPLACE(se.eissn,'-','') = REPLACE(p.eissn,'-','')
            ) cobertura ON TRUE
            LEFT JOIN LATERAL (
                SELECT o.apc_usd, o.apc_moneda, o.apc_precio
                FROM openalex_records o
                JOIN revista_issn_index i ON o.id = i.openalex_record_id
                WHERE i.issn IN (
                    p.issn_print,
                    SUBSTR(REPLACE(p.issn_print,'-',''),1,4)||'-'||SUBSTR(REPLACE(p.issn_print,'-',''),5,4),
                    p.eissn,
                    SUBSTR(REPLACE(p.eissn,'-',''),1,4)||'-'||SUBSTR(REPLACE(p.eissn,'-',''),5,4)
                ) AND o.apc_usd IS NOT NULL
                LIMIT 1
            ) apc_oa ON TRUE
            LEFT JOIN LATERAL (
                SELECT d.apc_max::text AS valor
                FROM doaj_records d
                WHERE d.pissn = p.issn_print OR d.eissn = p.eissn
                   OR d.pissn = p.eissn   OR d.eissn = p.issn_print
                LIMIT 1
            ) apc_doaj ON TRUE
            ORDER BY p.titulo
        """

        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(data_sql, params)
            rows = cur.fetchall()
            return (total, [dict(r) for r in rows])

    def contar_por_calificacion_homologadas(self) -> list[dict]:
        """Cuenta revistas únicas por calificación en publindex_homologadas (cualquier historial)."""
        sql = """
            SELECT h.calificacion, COUNT(DISTINCT COALESCE(ph.issn_print, ph.issn_e)) AS cantidad
            FROM publindex_homologadas ph
            JOIN publindex_homologadas_historial h ON h.homologada_id = ph.homologada_id
            WHERE (ph.issn_print IS NOT NULL OR ph.issn_e IS NOT NULL)
              AND h.calificacion IS NOT NULL
            GROUP BY h.calificacion
            ORDER BY h.calificacion
        """
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql)
            return [dict(r) for r in cur.fetchall()]

    # legacy alias para compat con call-sites externos
    def filtrar_revistas(self, **kwargs) -> Tuple[int, List[dict]]:
        return self.filtrar(FiltrosRevista(**kwargs))

    # ============================================================
    # Publindex — revistas científicas clasificadas por Minciencias
    # ============================================================

    def guardar_revista_publindex(self, datos: dict) -> int:
        """
        Upsert de una revista y sus ISSNs, instituciones e historial.
        datos esperado: nombre, issns (list), instituciones (list[str]),
                        email, url_web, clasificacion_actual, historial (list[dict])
        """
        nombre = (datos.get("nombre") or "").strip()
        if not nombre:
            raise ValueError("nombre de revista vacío")

        with self.conn.cursor() as cur:
            cur.execute("""
                INSERT INTO publindex_revistas
                    (nombre, email, url_web, clasificacion_actual, fecha_extraccion)
                VALUES (%s, %s, %s, %s, NOW())
                ON CONFLICT (nombre) DO UPDATE SET
                    email                = EXCLUDED.email,
                    url_web              = EXCLUDED.url_web,
                    clasificacion_actual = EXCLUDED.clasificacion_actual,
                    fecha_extraccion     = NOW()
                RETURNING id
            """, (
                nombre,
                datos.get("email"),
                datos.get("url_web"),
                datos.get("clasificacion_actual"),
            ))
            revista_id = cur.fetchone()[0]

            for issn in (datos.get("issns") or []):
                cur.execute("""
                    INSERT INTO publindex_issns (revista_id, issn)
                    VALUES (%s, %s)
                    ON CONFLICT (revista_id, issn) DO NOTHING
                """, (revista_id, issn))

            for inst_nombre in (datos.get("instituciones") or []):
                inst_nombre = inst_nombre.strip()
                if inst_nombre:
                    cur.execute("""
                        INSERT INTO publindex_instituciones (revista_id, nombre)
                        VALUES (%s, %s)
                        ON CONFLICT (revista_id, nombre) DO NOTHING
                    """, (revista_id, inst_nombre))

            historial = datos.get("historial") or []
            if historial:
                # Borrar historial anterior y reinsertar completo
                cur.execute(
                    "DELETE FROM publindex_historial WHERE revista_id = %s",
                    (revista_id,),
                )
                for h in historial:
                    ibn      = (h.get("ibn") or "").strip() or None
                    clas     = (h.get("clasificacion") or "").strip() or None
                    issn_h   = (h.get("issn") or "").strip() or None
                    vigencia = (h.get("vigencia") or "").strip() or None
                    if ibn or clas:
                        cur.execute("""
                            INSERT INTO publindex_historial
                                (revista_id, ibn, clasificacion, issn, vigencia)
                            VALUES (%s, %s, %s, %s, %s)
                        """, (revista_id, ibn, clas, issn_h, vigencia))
                logger.info(f"[PUBLINDEX] Historial guardado: {len(historial)} filas para revista_id={revista_id}")

        return revista_id

    def obtener_mapa_issn_clasificacion(self) -> dict:
        """Devuelve {issn_sin_guion: clasificacion_actual} para todas las revistas en Publindex."""
        sql = """
            SELECT REPLACE(pi.issn, '-', '') AS issn_norm, pr.clasificacion_actual
            FROM publindex_issns pi
            JOIN publindex_revistas pr ON pi.revista_id = pr.id
            WHERE pr.clasificacion_actual IS NOT NULL AND pr.clasificacion_actual != ''
        """
        with self.conn.cursor() as cur:
            cur.execute(sql)
            return {row[0]: row[1] for row in cur.fetchall()}

    def obtener_mapa_homologadas(self) -> dict:
        """Devuelve {issn_sin_guion: calificacion_mas_reciente} para todas las homologadas."""
        sql = """
            SELECT REPLACE(COALESCE(ph.issn_print, ph.issn_e), '-', '') AS issn_norm,
                   h.calificacion
            FROM publindex_homologadas ph
            JOIN LATERAL (
                SELECT calificacion
                FROM publindex_homologadas_historial
                WHERE homologada_id = ph.homologada_id
                ORDER BY vigencia DESC NULLS LAST
                LIMIT 1
            ) h ON TRUE
            WHERE COALESCE(ph.issn_print, ph.issn_e) IS NOT NULL
        """
        with self.conn.cursor() as cur:
            cur.execute(sql)
            result: dict = {}
            for row in cur.fetchall():
                if row[0]:
                    result[row[0]] = row[1]
            return result

    def obtener_revistas_publindex(self, clasificacion: Optional[str] = None) -> list[dict]:
        where = "WHERE r.clasificacion_actual = %s" if clasificacion else ""
        params = (clasificacion,) if clasificacion else ()
        sql = f"""
            SELECT
                r.id,
                r.nombre,
                r.email,
                r.url_web,
                r.clasificacion_actual,
                r.fecha_extraccion,
                COALESCE(
                    array_agg(DISTINCT pi.issn) FILTER (WHERE pi.issn IS NOT NULL),
                    ARRAY[]::TEXT[]
                ) AS issns,
                COALESCE(
                    array_agg(DISTINCT inst.nombre) FILTER (WHERE inst.nombre IS NOT NULL),
                    ARRAY[]::TEXT[]
                ) AS instituciones
            FROM publindex_revistas r
            LEFT JOIN publindex_issns pi   ON pi.revista_id   = r.id
            LEFT JOIN publindex_instituciones inst ON inst.revista_id = r.id
            {where}
            GROUP BY r.id
            ORDER BY r.nombre
        """
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, params)
            return [dict(row) for row in cur.fetchall()]

    def obtener_historial_revista_publindex(self, revista_id: int) -> list[dict]:
        sql = """
            SELECT ibn, clasificacion, issn, vigencia
            FROM publindex_historial
            WHERE revista_id = %s
            ORDER BY vigencia DESC NULLS LAST
        """
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, (revista_id,))
            return [dict(row) for row in cur.fetchall()]

    def obtener_historial_convocatorias(self) -> list[dict]:
        """Historial completo: una fila por revista y convocatoria (IBN Publindex).

        Ordena por el año que trae el IBN, no por `vigencia`, que es texto libre
        y se ordena mal alfabéticamente.
        """
        sql = r"""
            SELECT r.nombre                AS revista,
                   r.clasificacion_actual  AS clasificacion_actual,
                   h.ibn                   AS convocatoria,
                   h.clasificacion         AS clasificacion_convocatoria,
                   h.issn                  AS issn,
                   h.vigencia              AS vigencia
            FROM publindex_historial h
            JOIN publindex_revistas r ON r.id = h.revista_id
            ORDER BY COALESCE(CAST(SUBSTRING(h.ibn FROM '(\d{4})') AS INTEGER), 0) DESC,
                     r.nombre ASC,
                     h.ibn ASC
        """
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql)
            return [dict(row) for row in cur.fetchall()]

    def save_publindex_homologada(self, journal: dict) -> None:
        historial: list[dict] = journal.get("historial") or []
        with self.conn.cursor() as cur:
            cur.execute(
                """
                INSERT INTO publindex_homologadas (homologada_id, titulo, issn_print, issn_e)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (homologada_id) DO UPDATE SET
                    titulo     = EXCLUDED.titulo,
                    issn_print = EXCLUDED.issn_print,
                    issn_e     = EXCLUDED.issn_e,
                    extraido_en = NOW()
                """,
                (
                    journal["homologada_id"],
                    journal.get("titulo"),
                    journal.get("issn_print"),
                    journal.get("issn_e"),
                ),
            )
            # Reemplazar historial completo
            cur.execute(
                "DELETE FROM publindex_homologadas_historial WHERE homologada_id = %s",
                (journal["homologada_id"],),
            )
            if historial:
                psycopg2.extras.execute_batch(
                    cur,
                    """
                    INSERT INTO publindex_homologadas_historial
                        (homologada_id, calificacion, vigencia, sires)
                    VALUES (%s, %s, %s, %s)
                    """,
                    [
                        (
                            journal["homologada_id"],
                            h.get("calificacion"),
                            h.get("vigencia"),
                            h.get("sires"),
                        )
                        for h in historial
                    ],
                )

    def _obtener_homologadas_historial_por_issns(self, candidatos: list[str]) -> list[dict]:
        placeholders = ",".join(["%s"] * len(candidatos))
        sql = f"""
            SELECT h.calificacion, h.vigencia, h.sires
            FROM publindex_homologadas ph
            JOIN publindex_homologadas_historial h ON h.homologada_id = ph.homologada_id
            WHERE ph.issn_print IN ({placeholders})
               OR ph.issn_e     IN ({placeholders})
            ORDER BY COALESCE(CAST(SUBSTRING(h.vigencia FROM '(\\d{{4}})\\s*$') AS INTEGER), 0) DESC NULLS LAST
        """
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, tuple(candidatos) * 2)
            return [dict(row) for row in cur.fetchall()]

    def obtener_publindex_por_issn(self, issn: str, eissn: Optional[str] = None) -> dict | None:
        # Construye variantes normalizadas para issn e (opcionalmente) eissn.
        # El filtro de revistas usa OR sobre ambos campos, así que el detalle
        # debe hacer lo mismo para no devolver 404 cuando la entrada en
        # publindex_issns usa el eissn en vez del issn_print.
        def variantes(raw: str) -> list[str]:
            clean = raw.replace("-", "")
            dash  = f"{clean[:4]}-{clean[4:]}" if len(clean) == 8 else raw
            return [clean, dash]

        candidatos: list[str] = variantes(issn)
        if eissn and eissn != issn:
            candidatos.extend(variantes(eissn))
        # deduplicar manteniendo orden
        candidatos = list(dict.fromkeys(candidatos))

        placeholders = ",".join(["%s"] * len(candidatos))
        sql = f"""
            SELECT
                r.id,
                r.nombre,
                r.email,
                r.url_web,
                r.clasificacion_actual,
                r.fecha_extraccion,
                COALESCE(
                    array_agg(DISTINCT pi.issn) FILTER (WHERE pi.issn IS NOT NULL),
                    ARRAY[]::TEXT[]
                ) AS issns,
                COALESCE(
                    array_agg(DISTINCT inst.nombre) FILTER (WHERE inst.nombre IS NOT NULL),
                    ARRAY[]::TEXT[]
                ) AS instituciones
            FROM publindex_issns lookup
            JOIN publindex_revistas r    ON r.id = lookup.revista_id
            LEFT JOIN publindex_issns pi ON pi.revista_id = r.id
            LEFT JOIN publindex_instituciones inst ON inst.revista_id = r.id
            WHERE lookup.issn IN ({placeholders})
            GROUP BY r.id
            LIMIT 1
        """
        with self.conn.cursor(cursor_factory=psycopg2.extras.RealDictCursor) as cur:
            cur.execute(sql, tuple(candidatos))
            row = cur.fetchone()
            if not row:
                # No está en Publindex regular — revisar si tiene homologadas
                homologadas = self._obtener_homologadas_historial_por_issns(candidatos)
                if not homologadas:
                    return None
                # Obtener el título desde publindex_homologadas
                placeholders_h = ",".join(["%s"] * len(candidatos))
                with self.conn.cursor() as cur2:
                    cur2.execute(
                        f"""SELECT titulo, issn_print, issn_e FROM publindex_homologadas
                            WHERE issn_print IN ({placeholders_h})
                               OR issn_e     IN ({placeholders_h})
                            LIMIT 1""",
                        tuple(candidatos) * 2,
                    )
                    titulo_row = cur2.fetchone()
                titulo_hom      = titulo_row[0] if titulo_row else None
                issn_print_hom  = titulo_row[1] if titulo_row else None
                issn_e_hom      = titulo_row[2] if titulo_row else None
                return {
                    "id": None,
                    "nombre": titulo_hom,
                    "email": None,
                    "url_web": None,
                    "clasificacion_actual": None,
                    "fecha_extraccion": None,
                    "issn_print": issn_print_hom,
                    "issn_e": issn_e_hom,
                    "issns": [],
                    "instituciones": [],
                    "historial": [],
                    "homologadas_historial": homologadas,
                }
            revista = dict(row)
            revista["historial"] = self.obtener_historial_revista_publindex(revista["id"])
            revista["homologadas_historial"] = self._obtener_homologadas_historial_por_issns(candidatos)
            return revista


# ============================================================
# Fachada de compatibilidad: la clase antigua sigue accesible
# pero ahora requiere conn por constructor o usa el pool si la
# inicializan sin arg (deprecated, solo para legacy paths).
# ============================================================
class PostgreSQLJournalRepository(PostgreSQLAdapter):
    """
    Compatibilidad hacia atras: equivalente al adapter anterior.
    Toma una conexion del pool en `conectar()` y la devuelve en `desconectar()`.
    Las nuevas rutas deben pasar por UnitOfWork.
    """

    def __init__(self):
        super().__init__(conn=None)

    def conectar(self):
        from config.db_pool import get_connection
        self.conn = get_connection()

    def desconectar(self):
        if self.conn is not None:
            from config.db_pool import release_connection
            release_connection(self.conn)
            self.conn = None
