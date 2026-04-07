from fastapi import FastAPI
from contextlib import asynccontextmanager
from ...infrastructure.database.config import create_tables
from .routers import journals, metrics

@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    yield

app = FastAPI(
    title="Metrik Revistas API",
    description="Sistema de ingestión y gestión de datos de revistas científicas",
    version="1.0.0",
    lifespan=lifespan,
)

app.include_router(journals.router)
app.include_router(metrics.router)

@app.get("/")
def root():
    return {"message": "Metrik Revistas API", "version": "1.0.0", "docs": "/docs"}

@app.get("/health")
def health():
    return {"status": "ok"}
