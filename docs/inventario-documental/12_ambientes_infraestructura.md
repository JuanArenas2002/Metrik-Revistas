# 12. Ambientes, servidores e infraestructura

> **Conclusión:** el repositorio **no contiene** evidencia de infraestructura productiva: no hay Dockerfile, docker-compose, unidad systemd, configuración de IIS/NGINX, pipeline de despliegue ni inventario de servidores. Todo lo de esta sección sobre producción es **Pendiente de validación con el administrador**.

## 1. Ambientes

| Ambiente | Evidencia | Estado |
|---|---|---|
| Desarrollo local | Copia de trabajo en `C:\Users\juan.arenas1\Desktop\modulo_revistas\Metrik-Revistas` (Windows 11), `venv` con Python 3.15.2; README: `uvicorn ... --reload`, puerto 8000; el frontend local llama al puerto 8002 | Verificado (es el equipo del desarrollador; **no es un servidor institucional**) |
| Pruebas / QA | Existe la rama `testing` (local y remota). No hay un servidor asociado | Inferido: rama, no ambiente |
| Producción | Existe la rama `produccion` (en ella está la copia analizada). `.env.example` define `APP_ENV=development`, pero **el código no lo lee**. No hay URL, host ni proceso documentado | **Pendiente** |

**Observación verificada:** la copia local en la rama `produccion` tiene **cambios sin commitear** en `.gitignore`, `adapters/inbound/api/routers/revistas.py`, `adapters/outbound/external_sources/openalex_adapter.py`, `requirements.txt` y un archivo nuevo `tests/unit/test_ods_parse.py`. Si producción se despliega desde esta copia, lo que corre **no coincide** con ningún commit (R-05).

## 2. Componentes de ejecución

| Elemento | Valor verificado | Pendiente |
|---|---|---|
| Proceso | `uvicorn adapters.inbound.api.fastapi_app:app` | Número de workers, usuario del SO, supervisor (servicio de Windows, NSSM, systemd…) |
| Puerto | 8000 (README/ARQUITECTURA), 8002 (frontend local) | Puerto en producción, TLS |
| Sistema operativo | Desarrollo en Windows (rutas y `psql $env:` de PowerShell en el README) | SO del servidor |
| Directorio de ejecución | La raíz del repositorio (los imports son absolutos desde la raíz; `scimago_adapter.py` busca `.env` en el directorio de trabajo) | Ruta en el servidor |
| Variables | `DATABASE_URL`, `DB_POOL_MIN`, `DB_POOL_MAX`, `OPENALEX_API_KEY`, `SCOPUS_API_KEY`, `SCOPUS_AFFILIATION_IDS` (las únicas que lee el código, verificado con grep de `getenv`/`environ`) | Valores por ambiente |
| Dependencias del sistema | Google Chrome (Publindex), acceso saliente HTTPS a 8 dominios externos ([10 §3](10_inventario_apis_integraciones.md#3-integraciones-externas)) | Reglas de firewall o proxy de salida |
| Logs | Solo `stdout`/`stderr` del proceso + SSE en memoria | Dónde se capturan en producción y por cuánto tiempo |
| Archivos temporales | Ninguno: los archivos subidos se procesan en memoria. ChromeDriver se descarga en la caché de `webdriver-manager` (perfil del usuario) | — |
| Respaldo | No encontrado | Política, frecuencia, ubicación, pruebas de restauración |
| Monitoreo / alertas | No encontrado (`GET /` no verifica la BD) | — |

## 3. Dependencias de infraestructura

PostgreSQL alcanzable desde la API · salida a Internet · Chrome en el host · gateway o red que restrinja el acceso (supuesto por el código, no evidenciado) · Metri-K-app configurado con la URL de la API.

## 4. Recuperación

Ver [04 · PO-16](04_procedimientos_operativos.md#po-16--recuperación-ante-fallos-propuesto-no-probado). No existe ningún procedimiento de recuperación probado.
