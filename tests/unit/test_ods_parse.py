from adapters.outbound.external_sources.openalex_adapter import _parsear_ods


def test_parsea_id_nombre_trabajos_y_descarta_ceros():
    grupos = [
        {"key": "https://openalex.org/sdgs/9", "key_display_name": "Industry", "count": 10130},
        {"key": "https://openalex.org/sdgs/5", "key_display_name": "Gender equality", "count": 0},
    ]
    assert _parsear_ods(grupos) == [{"id": 9, "nombre": "Industry", "trabajos": 10130}]
