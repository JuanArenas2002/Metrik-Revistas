"""Endpoint de proyeccion de cuartiles desde CSV."""
import logging

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from fastapi.responses import StreamingResponse

from adapters.inbound.api.dependencies import get_proyectar_uc
from domain.use_cases import ProyectarCuartilesUseCase

logger = logging.getLogger(__name__)
router = APIRouter(tags=["Revistas"])

from adapters.inbound.api.auth_guard import require_permission
_WRITE = [Depends(require_permission("revistas:write"))]


@router.post("/revistas/proyectar", dependencies=_WRITE)
def proyectar_cuartiles(
    file: UploadFile = File(...),
    uc: ProyectarCuartilesUseCase = Depends(get_proyectar_uc),
):
    """
    Recibe un CSV.
    Para las filas con ano=2026 busca el cuartil de 2025 en SCImago
    y agrega una columna 'proyectada'. Sin N+1: una sola query por todos los ISSNs.
    """
    try:
        contenido = file.file.read()
        salida = uc.execute(contenido)
        return StreamingResponse(
            salida,
            media_type="text/csv",
            headers={"Content-Disposition": "attachment; filename=proyectado.csv"},
        )
    except Exception as err:
        logger.error(f"Error proyectando cuartiles: {err}")
        raise HTTPException(status_code=500, detail="Error procesando archivo")
