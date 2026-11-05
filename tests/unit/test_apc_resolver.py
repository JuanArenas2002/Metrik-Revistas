from domain.services.apc_resolver import ApcResolver


def test_usa_openalex_si_esta_disponible():
    apc = ApcResolver.resolver(1500, "1590 EUR; 1890 USD")
    assert apc.valor_usd == 1500 and apc.fuente == "OpenAlex"


def test_toma_la_cifra_usd_de_doaj_sin_convertir():
    apc = ApcResolver.resolver(None, "1590 EUR; 1890 USD; 1240 GBP")
    assert apc.valor_usd == 1890 and apc.fuente == "DOAJ"


def test_sin_apc_doaj():
    apc = ApcResolver.resolver(None, None)
    assert apc.valor_usd is None and apc.fuente is None


def test_convierte_moneda_no_usd_con_timeout_acotado(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"rates": {"USD": 1.1}}

    def fake_get(url, params, timeout):
        assert timeout <= 5, "debe llevar timeout corto, nunca colgar el request"
        return FakeResponse()

    import domain.services.apc_resolver as m
    monkeypatch.setattr(m, "requests", type("R", (), {"get": staticmethod(fake_get)}))
    m._RATE_CACHE.clear()

    apc = ApcResolver.resolver(None, "1400 CHF")
    assert apc.valor_usd == 1540 and apc.fuente == "DOAJ"


def test_si_falla_la_api_de_cambio_no_truena_ni_cuelga(monkeypatch):
    def fake_get(*a, **k):
        raise ConnectionError("host inalcanzable")

    import domain.services.apc_resolver as m
    monkeypatch.setattr(m, "requests", type("R", (), {"get": staticmethod(fake_get)}))
    m._RATE_CACHE.clear()

    apc = ApcResolver.resolver(None, "1400 CHF")
    assert apc.valor_usd is None and apc.fuente == "DOAJ"
