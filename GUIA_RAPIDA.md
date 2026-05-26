# ⚡ Guía Rápida - Metrik-Revistas

## 🚀 Iniciar en 5 Minutos

### 1. Requisitos Previos
```bash
# Verificar Python está instalado
python --version  # Debe ser Python 3.9+

# Verificar PostgreSQL está corriendo
# Windows: Services > PostgreSQL debe estar ejecutándose
# Linux/Mac: pg_isready
```

### 2. Clonar/Descarga del Proyecto
```bash
cd mi_carpeta_proyectos
git clone https://github.com/USB/Metrik-Revistas.git
cd Metrik-Revistas
```

### 3. Crear Entorno Virtual
```bash
# Windows
python -m venv venv
venv\Scripts\activate

# Linux/Mac
python3 -m venv venv
source venv/bin/activate
```

### 4. Instalar Dependencias
```bash
pip install --upgrade pip
pip install -r requirements.txt
```

### 5. Configurar Variables de Entorno
```bash
# Copiar archivo de ejemplo
cp .env.example .env

# Editar .env en tu editor de texto y llenar estos valores:
# DATABASE_URL=postgresql://usuario:password@localhost:5432/metrik_revistas
# OPENALEX_EMAIL=tu_email@example.com
# ROR_ID=ror_id_de_tu_institucion
```

### 6. Crear Base de Datos
```bash
# Crear BD en PostgreSQL
psql -U postgres -c "CREATE DATABASE metrik_revistas;"

# Crear tablas
psql -U postgres -d metrik_revistas -f scripts/crear_tablas.sql
```

### 7. ¡Listo! Iniciar el Servidor
```bash
uvicorn adapters.inbound.api.fastapi_app:app --reload --port 8000
```

**Abrir en navegador:** http://localhost:8000/docs

---

## 🔧 Comandos Útiles

### Ver Documentación Interactiva
```
http://localhost:8000/docs
```

### Ejecutar ETL Manual
```bash
python main.py
```

### Verificar Conexión a BD
```bash
psql -U usuario -d metrik_revistas -c "SELECT COUNT(*) FROM openalex_records;"
```

### Limpiar Logs y Cache
```bash
# Windows
rmdir /s __pycache__

# Linux/Mac
find . -type d -name __pycache__ -exec rm -r {} +
```

---

## 🔌 Endpoints Rápido

| Método | Endpoint | Descripción |
|--------|----------|-------------|
| GET | `/` | Health check |
| POST | `/etl/openalex` | Inicia ETL OpenAlex |
| POST | `/etl/scopus` | Inicia ETL Scopus |
| POST | `/etl/scimago` | Inicia ETL SCImago |
| POST | `/etl/latindex` | Inicia ETL Latindex |
| GET | `/export/csv` | Exporta en CSV |

---

## 🧪 Pruebas Rápidas

### Con cURL

```bash
# Health check
curl http://localhost:8000/

# Iniciar ETL
curl -X POST http://localhost:8000/etl/openalex

# Exportar CSV
curl -o revistas.csv http://localhost:8000/export/csv
```

### Con Python

```python
import requests

BASE_URL = "http://localhost:8000"

# Health check
print(requests.get(f"{BASE_URL}/").json())

# Iniciar ETL
print(requests.post(f"{BASE_URL}/etl/openalex").json())

# Exportar
response = requests.get(f"{BASE_URL}/export/csv")
with open("revistas.csv", "wb") as f:
    f.write(response.content)
```

---

## 🐛 Troubleshooting Rápido

### Error: "No module named 'fastapi'"
```bash
# Reinstalar dependencias
pip install -r requirements.txt
```

### Error: "Connection refused" a PostgreSQL
```bash
# Verificar DATABASE_URL en .env
# Iniciar PostgreSQL:
# Windows: services.msc > PostgreSQL
# Linux: sudo systemctl start postgresql
```

### Error: "ModuleNotFoundError: No named X"
```bash
# Asegurar que el entorno virtual está activado
venv\Scripts\activate  # Windows
source venv/bin/activate  # Linux/Mac
```

### Puerto 8000 ya en uso
```bash
# Usar otro puerto
uvicorn adapters.inbound.api.fastapi_app:app --port 8001
```

---

## 📦 Estructura Mínima para Funcionar

```
Metrik-Revistas/
├── .env                           ⚠️ REQUERIDO (crear)
├── requirements.txt               ✓
├── main.py                        ✓
├── adapters/
│   ├── inbound/api/fastapi_app.py ✓
│   └── outbound/...              ✓
├── application/etl_orchestrator.py ✓
└── scripts/crear_tablas.sql       ✓
```

---

## 💡 Buenas Prácticas

### Desarrollo
```bash
# Terminal 1: Servidor
uvicorn adapters.inbound.api.fastapi_app:app --reload

# Terminal 2: Pruebas
python -m pytest tests/

# Terminal 3: Logs
tail -f app.log
```

### Protección
- **NUNCA** commitear `.env`
- **NUNCA** publicar API keys
- Usar `.env.example` como template
- Cambiar contraseñas en producción

### Monitoreo
```bash
# Ver logs en tiempo real
# En Linux/Mac:
tail -f logs/app.log

# En Windows:
Get-Content logs/app.log -Wait
```

---

## 📝 Integración en 3 Líneas

### En tu servicio principal:

```python
import requests

# Iniciar ETL
requests.post("http://localhost:8000/etl/openalex")

# Exportar datos
csv = requests.get("http://localhost:8000/export/csv").content
```

---

## 🚀 Despliegue

### Con Docker (si está instalado)
```bash
# Compilar imagen
docker build -t metrik-revistas .

# Ejecutar contenedor
docker run -p 8000:8000 --env-file .env metrik-revistas
```

### Con Docker Compose
```bash
# Ejecutar todo
docker-compose up -d

# Ver logs
docker-compose logs -f metrik-revistas
```

---

## 📞 Ayuda Rápida

**¿No funciona?** Revisar en este orden:

1. ✅ Python 3.9+ instalado: `python --version`
2. ✅ PostgreSQL corriendo: `psql --version`
3. ✅ Entorno virtual activo: debería aparecer `(venv)` en terminal
4. ✅ Dependencias instaladas: `pip list | grep fastapi`
5. ✅ `.env` configurado correctamente
6. ✅ Tablas creadas: `psql -d metrik_revistas -c "\\dt"`
7. ✅ Puerto 8000 libre: `netstat -ano | findstr :8000` (Windows)

**Revisar logs:**
```bash
# Durante ejecución, FastAPI muestra errores en la terminal
# Copiar el error completo y buscar en:
# - Google: "fastapi [error_message]"
# - GitHub issues: https://github.com/tiangolo/fastapi/issues
```

---

## 📚 Documentación Completa

Para más detalles:
- **Integración avanzada:** Ver `EJEMPLOS_INTEGRACION.md`
- **Guía completa:** Ver `GUIA_INTEGRACION.md`
- **API docs:** http://localhost:8000/docs (swagger interactivo)

---

## ✅ Checklist de Validación

```bash
# 1. Server funcionando?
curl http://localhost:8000/

# 2. BD conectada?
psql -d metrik_revistas -c "SELECT COUNT(*) FROM openalex_records;"

# 3. Archivo .env existe?
test -f .env && echo "OK" || echo "Falta .env"

# 4. Dependencias OK?
python -c "import fastapi, psycopg2, requests; print('OK')"
```

---

**¡Listo para usar!** 🎉

