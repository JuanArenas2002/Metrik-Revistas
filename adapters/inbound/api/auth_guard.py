"""
auth_guard.py — Guard de autenticación portátil (resource server).

Valida los JWT emitidos por el servicio de autenticación central (CONVOCATORIA,
puerto 8000). NO requiere base de datos: lee los permisos embebidos en el token.

Requisitos:
    pip install python-jose
    .env del servicio:  JWT_SECRET_KEY=<MISMO secreto que el auth server>
                        JWT_ALGORITHM=HS256   (opcional)

Claims del token: sub (user_id), email, is_super_admin (bool), permissions (list[str]).
"""

from __future__ import annotations

import os
from typing import Optional

from jose import JWTError, jwt
from starlette.requests import Request
from starlette.responses import JSONResponse

_SECRET = os.getenv("JWT_SECRET_KEY", "")
_ALGORITHM = os.getenv("JWT_ALGORITHM", "HS256")

_EXEMPT_EXACT = {"/", "/health"}
_EXEMPT_PREFIXES = ("/docs", "/redoc", "/openapi.json", "/favicon")


def _is_exempt(method: str, path: str) -> bool:
    if method == "OPTIONS":
        return True
    if path in _EXEMPT_EXACT:
        return True
    return path.startswith(_EXEMPT_PREFIXES)


def _unauthorized(detail: str) -> JSONResponse:
    return JSONResponse(status_code=401, content={"detail": detail},
                        headers={"WWW-Authenticate": "Bearer"})


def _decode(token: str) -> Optional[dict]:
    if not _SECRET:
        return None
    try:
        return jwt.decode(token, _SECRET, algorithms=[_ALGORITHM])
    except JWTError:
        return None


async def auth_middleware(request: Request, call_next):
    """Valida el JWT Bearer y deja en request.state: user_id, permissions, is_super_admin."""
    if _is_exempt(request.method, request.url.path):
        return await call_next(request)

    header = request.headers.get("Authorization")
    if not header or header[:7].lower() != "bearer ":
        return _unauthorized("Falta token: header Authorization Bearer.")

    payload = _decode(header[7:].strip())
    if payload is None:
        return _unauthorized("Token inválido o expirado.")

    try:
        request.state.user_id = int(payload["sub"])
    except (KeyError, ValueError):
        return _unauthorized("Token sin sujeto válido.")
    request.state.email = payload.get("email")
    request.state.is_super_admin = bool(payload.get("is_super_admin", False))
    request.state.permissions = set(payload.get("permissions", []))

    return await call_next(request)


def require_permission(permission: str):
    """Dependency FastAPI: exige `permission` (o super_admin) o responde 403."""

    def dependency(request: Request) -> None:
        if getattr(request.state, "user_id", None) is None:
            raise _HTTP(401, "No autenticado.")
        if getattr(request.state, "is_super_admin", False):
            return
        if permission not in getattr(request.state, "permissions", set()):
            raise _HTTP(403, f"Permiso insuficiente. Requiere: {permission}")

    return dependency


def _HTTP(status_code: int, detail: str):
    from fastapi import HTTPException
    return HTTPException(status_code=status_code, detail=detail)
