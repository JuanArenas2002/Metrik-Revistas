# 18. Fichas de productos y servicios (formato institucional, sección II)

> Esta es una vista de [02](02_inventario_productos_servicios.md), [13](13_procesos_automatizados_etl.md) y [14](14_riesgos_controles_continuidad.md) en el formato institucional. Si cambia algo, se corrige en esos documentos.
> **Frecuencia y tiempos:** el repositorio no tiene mediciones (no hay scheduler y `log_extraccion` no guarda la hora de inicio). Los valores marcados *(inferido)* deben validarse con el responsable funcional.

---

## PS-01 · Búsqueda y filtrado avanzado de revistas
- **Frecuencia de ejecución:** A demanda (uso continuo desde Metri-K-app).
- **Tiempos estimados:** Segundos por consulta *(inferido; no medido)*.
- **Riesgos identificados:** Tabla `revista_asjc` desactualizada tras cargar Scopus: las revistas nuevas no aparecen al filtrar por área (R-10). Cachés por proceso inconsistentes si hay varios workers (R-08). Base de datos sin respaldo verificable (R-04).
- **Controles aplicados:** Validación de parámetros (400), `limit` ≤ 200, consulta sin N+1, índices de `indexes_filtrar.sql`, pruebas unitarias.
- **Consideraciones especiales:** Requiere que SCImago y el catálogo QS/ASJC ya estén cargados. Una revista se considera de acceso abierto si lo es en SCImago, Latindex o DOAJ.

## PS-02 · Ficha consolidada de revista
- **Frecuencia de ejecución:** A demanda.
- **Tiempos estimados:** Segundos. Con APC en moneda distinta de USD se suman hasta 3 s de conversión en vivo.
- **Riesgos identificados:** Si falta la columna `latindex_records.notas`, la consulta falla (R-03). Si el servicio Frankfurter no responde, el APC sale nulo (R-18).
- **Controles aplicados:** Timeout de 3 s y caché de 12 h para la tasa de cambio. Respuesta 404 solo si ninguna fuente conoce el ISSN. Pruebas unitarias.
- **Consideraciones especiales:** Acepta ISSN impreso o electrónico, con o sin guion. El mapa `fuentes` indica el origen de cada dato.

## PS-03 · Exportación de revistas filtradas a Excel
- **Frecuencia de ejecución:** A demanda.
- **Tiempos estimados:** Segundos (hasta 5.000 filas) *(inferido)*.
- **Riesgos identificados:** Por encima de 5.000 filas el archivo se trunca sin avisar al usuario. No tiene prueba unitaria.
- **Controles aplicados:** Usa los mismos filtros validados que PS-01. Sin resultados responde 400.
- **Consideraciones especiales:** El archivo no se guarda en el servidor.

## PS-04 · Proyección de cuartiles
- **Frecuencia de ejecución:** A demanda; previsiblemente en los cierres de periodo para reportes *(inferido)*.
- **Tiempos estimados:** Segundos (una sola consulta en lote).
- **Riesgos identificados:** Los años están fijos en el código (`ANIO_OBJETIVO=2026`, `ANIO_FUENTE=2025`), así que en 2027 la proyección será incorrecta (R-11).
- **Controles aplicados:** Prueba unitaria `TestProyectarCuartilesUseCase`.
- **Consideraciones especiales:** El CSV debe estar en UTF-8 y tener las columnas `issn` y `ano`. **Hay que actualizar el código cada año** hasta que se parametrice.

## PS-05 · Consulta de clasificación Publindex
- **Frecuencia de ejecución:** A demanda.
- **Tiempos estimados:** Segundos. El mapa ISSN→clasificación se guarda en caché 1 h.
- **Riesgos identificados:** Los errores 500 exponen el texto de la excepción (R-09). Los datos dependen de que PS-07 se haya ejecutado después de cada convocatoria.
- **Controles aplicados:** Caché con TTL y prueba `test_publindex_cache.py`.
- **Consideraciones especiales:** El historial se ordena por el año del IBN. **Periodo crítico:** después de cada convocatoria de Minciencias.

## PS-06 · Ingesta de fuentes por archivo (SCImago, Scopus, Latindex, DOAJ)
- **Frecuencia de ejecución:** Anual para SCImago; periódica para Scopus Source List, Latindex y DOAJ cuando cada fuente publica una actualización *(inferido; pendiente un calendario oficial)*.
- **Tiempos estimados:** Minutos por archivo *(inferido; no medido)*.
- **Riesgos identificados:** Si la API se reinicia durante la carga, la carga queda parcial sin registro (R-07). No hay límite de tamaño ni validación de encabezados, así que un archivo equivocado termina con "0 guardadas" sin error (R-14). Después de cargar Scopus hay que volver a ejecutar PS-09 (R-10). Los archivos fuente no se conservan.
- **Controles aplicados:** Upsert idempotente (se puede volver a ejecutar), error aislado por fila, registro en `log_extraccion`. En Scopus la cobertura se borra y se reinserta (el Excel es la fuente de verdad).
- **Consideraciones especiales:** El nombre del archivo SCImago debe incluir el año. Se necesitan credenciales institucionales de Scopus/SciVal para descargar el archivo *(custodio pendiente, R-22)*. No hay que reiniciar el servidor durante una carga.

## PS-07 · Extracción automatizada desde APIs y portales
- **Frecuencia de ejecución:** A demanda; Publindex después de cada convocatoria. No hay ninguna tarea programada.
- **Tiempos estimados:** Publindex homologadas: unos 17 min (~67.000 IDs con 20 workers, estimación del código, no medida). El resto está pendiente de medir.
- **Riesgos identificados:** Cambios en el HTML de los portales o bloqueos anti-bot rompen el scraping (R-06). Cualquiera puede disparar los endpoints porque no tienen autenticación (R-02). Las claves de API no tienen custodio (R-22). Publindex clasificadas necesita Google Chrome instalado.
- **Controles aplicados:** Idempotencia, reintentos con backoff (OpenAlex, Scopus, homologadas), pausas aleatorias en el scraping, registro de cambios campo a campo en `revistas_logs` (Portal ISSN).
- **Consideraciones especiales:** Se necesita salida a Internet y las claves `OPENALEX_API_KEY`, `SCOPUS_API_KEY` y `SCOPUS_AFFILIATION_IDS`. Contingencia para Publindex: usar homologadas (API pública, más estable) o consultar manualmente.

## PS-08 · Monitoreo de ejecuciones ETL
- **Frecuencia de ejecución:** Mientras corre cualquier ETL.
- **Tiempos estimados:** No aplica (transmisión en vivo).
- **Riesgos identificados:** El SSE abierto retransmite todo el log sin autenticación (R-20). El log de aplicación no se conserva (R-17).
- **Controles aplicados:** Marcadores `ETL_DONE` y `ETL_ERROR`; resumen en `GET /etl/historial`.
- **Consideraciones especiales:** Para la auditoría solo persiste `log_extraccion` (hora de fin y conteos).

## PS-09 · Catálogo de clasificación temática QS/ASJC
- **Frecuencia de ejecución:** Después de cada carga de Scopus Excel (PS-06).
- **Tiempos estimados:** Minutos *(inferido)*.
- **Riesgos identificados:** Si no se ejecuta, el filtro por área queda desactualizado (R-10). El JSON del catálogo no está versionado en git (R-21).
- **Controles aplicados:** Script idempotente.
- **Consideraciones especiales:** Se ejecuta por línea de comandos y requiere `.env` con `DATABASE_URL`.

## PS-10 · Mantenimiento técnico de datos
- **Frecuencia de ejecución:** A demanda (correctivo).
- **Tiempos estimados:** Minutos *(inferido)*.
- **Riesgos identificados:** `limpiar_homologadas.py` hace DELETE con autocommit, sin modo de prueba ni respaldo (R-19).
- **Controles aplicados:** `--dry-run` en `backfill_apc_moneda.py` y en `reprocesar_apc_openalex.py`; `--limit` en el reproceso.
- **Consideraciones especiales:** Hacer un respaldo de la BD antes de ejecutar cualquier script que escriba.
