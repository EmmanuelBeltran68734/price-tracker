"""Rutas sobre el usuario que hace la petición."""

from fastapi import APIRouter

from app.api.deps import UsuarioActual
from app.models import Usuario
from app.schemas.usuario import UsuarioPublico

router = APIRouter(prefix="/usuarios", tags=["usuarios"])


@router.get("/yo", response_model=UsuarioPublico)
def ver_mi_perfil(usuario: UsuarioActual) -> Usuario:
    """Devuelve los datos de quien envía el token. Sin token responde 401."""
    return usuario
