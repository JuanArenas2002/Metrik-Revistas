"""
Composition root para FastAPI. Cada Depends() devuelve un use case con
sus dependencias inyectadas (UoW factory + external adapter cuando aplica).

Inversion de dependencias garantizada: los endpoints solo conocen use cases
del dominio, nunca tocan psycopg2 ni adapter concretos.
"""
from adapters.outbound.database.postgresql_unit_of_work import PostgreSQLUnitOfWorkFactory
from adapters.outbound.external_sources.doaj_adapter import DoajAdapter
from adapters.outbound.external_sources.issn_portal_adapter import ISSNPortalAdapter
from adapters.outbound.external_sources.latindex_adapter import LatindexAdapter
from adapters.outbound.external_sources.latindex_excel_adapter import LatindexExcelAdapter
from adapters.outbound.external_sources.openalex_adapter import OpenAlexAdapter
from adapters.outbound.external_sources.scimago_adapter import SCImagoAdapter
from adapters.outbound.external_sources.scopus_adapter import ScopusAdapter
from adapters.outbound.external_sources.scopus_excel_adapter import ScopusExcelAdapter
from domain.repositories import UnitOfWorkFactory
from domain.use_cases import (
    BuscarRevistasPorNombreUseCase,
    ContarPorFrecuenciaUseCase,
    EtlDoajUseCase,
    ExportarRevistasExcelUseCase,
    EtlIssnPortalActualizarUseCase,
    EtlIssnPortalUseCase,
    EtlLatindexExcelUseCase,
    EtlLatindexUseCase,
    EtlOpenAlexActualizarUseCase,
    EtlOpenAlexUseCase,
    EtlScimagoScraperUseCase,
    EtlScimagoUseCase,
    EtlScopusExcelUseCase,
    EtlScopusUseCase,
    FiltrarRevistasUseCase,
    ListarCuartilesUseCase,
    ListarEditorialesUseCase,
    ListarFrecuenciasUseCase,
    ListarAsjcCodesUseCase,
    ListarPaisesUseCase,
    ListarQsBroadAreasUseCase,
    ListarQsSubjectAreasUseCase,
    ListarTiposUseCase,
    ObtenerRevistaPorIssnUseCase,
    ProyectarCuartilesUseCase,
)


# ---- Singleton de UoW factory (stateless) ----
_uow_factory: UnitOfWorkFactory = PostgreSQLUnitOfWorkFactory()


def get_uow_factory() -> UnitOfWorkFactory:
    return _uow_factory


# ---- Read use cases ----
def get_filtrar_uc() -> FiltrarRevistasUseCase:
    return FiltrarRevistasUseCase(_uow_factory)


def get_exportar_excel_uc() -> ExportarRevistasExcelUseCase:
    return ExportarRevistasExcelUseCase(_uow_factory)


def get_obtener_uc() -> ObtenerRevistaPorIssnUseCase:
    return ObtenerRevistaPorIssnUseCase(_uow_factory)


def get_buscar_uc() -> BuscarRevistasPorNombreUseCase:
    return BuscarRevistasPorNombreUseCase(_uow_factory)


def get_listar_paises_uc() -> ListarPaisesUseCase:
    return ListarPaisesUseCase(_uow_factory)


def get_listar_tipos_uc() -> ListarTiposUseCase:
    return ListarTiposUseCase(_uow_factory)


def get_listar_qs_broad_uc() -> ListarQsBroadAreasUseCase:
    return ListarQsBroadAreasUseCase(_uow_factory)


def get_listar_qs_subject_uc() -> ListarQsSubjectAreasUseCase:
    return ListarQsSubjectAreasUseCase(_uow_factory)


def get_listar_asjc_uc() -> ListarAsjcCodesUseCase:
    return ListarAsjcCodesUseCase(_uow_factory)


def get_listar_frecuencias_uc() -> ListarFrecuenciasUseCase:
    return ListarFrecuenciasUseCase(_uow_factory)


def get_contar_por_frecuencia_uc() -> ContarPorFrecuenciaUseCase:
    return ContarPorFrecuenciaUseCase(_uow_factory)


def get_listar_cuartiles_uc() -> ListarCuartilesUseCase:
    return ListarCuartilesUseCase(_uow_factory)


def get_listar_editoriales_uc() -> ListarEditorialesUseCase:
    return ListarEditorialesUseCase(_uow_factory)


def get_proyectar_uc() -> ProyectarCuartilesUseCase:
    return ProyectarCuartilesUseCase(_uow_factory)


# ---- ETL use cases (cada uno con su adapter externo) ----
def get_etl_openalex_uc() -> EtlOpenAlexUseCase:
    return EtlOpenAlexUseCase(_uow_factory, OpenAlexAdapter())


def get_etl_openalex_actualizar_uc() -> EtlOpenAlexActualizarUseCase:
    return EtlOpenAlexActualizarUseCase(_uow_factory, OpenAlexAdapter())


def get_etl_scopus_uc() -> EtlScopusUseCase:
    return EtlScopusUseCase(_uow_factory, ScopusAdapter())


def get_etl_scimago_uc() -> EtlScimagoUseCase:
    return EtlScimagoUseCase(_uow_factory, SCImagoAdapter())


def get_etl_scimago_scraper_uc() -> EtlScimagoScraperUseCase:
    # Se importa local porque carga selenium pesado
    from adapters.outbound.external_sources.scimago_scraper_adapter import SCImagoScraperAdapter
    return EtlScimagoScraperUseCase(_uow_factory, SCImagoScraperAdapter())


def get_etl_scopus_excel_uc() -> EtlScopusExcelUseCase:
    return EtlScopusExcelUseCase(_uow_factory, ScopusExcelAdapter())


def get_etl_latindex_uc() -> EtlLatindexUseCase:
    return EtlLatindexUseCase(_uow_factory, LatindexAdapter())


def get_etl_latindex_excel_uc() -> EtlLatindexExcelUseCase:
    return EtlLatindexExcelUseCase(_uow_factory, LatindexExcelAdapter())


def get_etl_issn_portal_uc() -> EtlIssnPortalUseCase:
    return EtlIssnPortalUseCase(_uow_factory, ISSNPortalAdapter())


def get_etl_issn_portal_actualizar_uc() -> EtlIssnPortalActualizarUseCase:
    return EtlIssnPortalActualizarUseCase(_uow_factory, ISSNPortalAdapter())


def get_etl_doaj_uc() -> EtlDoajUseCase:
    return EtlDoajUseCase(_uow_factory, DoajAdapter())
