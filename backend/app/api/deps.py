"""Dependencias: piezas que FastAPI entrega a las rutas que las piden."""

from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.db import obtener_sesion
from app.core.seguridad import ACCESO, TokenInvalidoError, leer_token
from app.models import Rol, Usuario

# Lee el encabezado "Authorization: Bearer <token>" y le dice a /docs dónde se hace login
esquema_oauth2 = OAuth2PasswordBearer(tokenUrl="/auth/login")

SesionDep = Annotated[Session, Depends(obtener_sesion)]


def obtener_usuario_actual(
    sesion: SesionDep, token: Annotated[str, Depends(esquema_oauth2)]
) -> Usuario:
    """Devuelve el usuario dueño del token, o responde 401 si el token no sirve."""
    no_autorizado = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="No autenticado",
        headers={"WWW-Authenticate": "Bearer"},
    )
    try:
        usuario_id = leer_token(token, ACCESO)
    except TokenInvalidoError:
        raise no_autorizado from None

    usuario = sesion.get(Usuario, usuario_id)
    if usuario is None or not usuario.activo:
        raise no_autorizado
    return usuario


UsuarioActual = Annotated[Usuario, Depends(obtener_usuario_actual)]


def obtener_admin(usuario: UsuarioActual) -> Usuario:
    """Deja pasar solo a los administradores. Los demás reciben 403."""
    if usuario.rol != Rol.ADMIN:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Solo un administrador puede hacer esto",
        )
    return usuario


AdminActual = Annotated[Usuario, Depends(obtener_admin)]
