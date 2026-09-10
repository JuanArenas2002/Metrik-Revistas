from domain.services.apc_resolver import ApcResolver


def test_usa_openalex_si_esta_disponible():
    apc = ApcResolver.resolver(1500, "1590 EUR; 1890 USD")
    assert apc.valor_usd == 1500 and apc.fuente == "OpenAlex"


def test_toma_la_cifra_usd_de_doaj_sin_convertir():
    # bug real: producción se colgaba en 504 porque esto llamaba una API de
    # cambio de divisas en vivo para convertir la primera moneda del texto
    # (EUR), en vez de usar el USD que DOAJ ya trae en el mismo string.
    apc = ApcResolver.resolver(None, "1590 EUR; 1890 USD; 1240 GBP")
    assert apc.valor_usd == 1890 and apc.fuente == "DOAJ"


def test_sin_cifra_usd_no_convierte_ni_llama_red():
    apc = ApcResolver.resolver(None, "1590 EUR; 1240 GBP")
    assert apc.valor_usd is None and apc.fuente == "DOAJ"


def test_sin_apc_doaj():
    apc = ApcResolver.resolver(None, None)
    assert apc.valor_usd is None and apc.fuente is None
