"""Rutas de autenticación: registro, login y refresco de tokens."""

from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select

from app.api.deps import SesionDep
from app.core.seguridad import (
    REFRESCO,
    TokenInvalidoError,
    crear_token_acceso,
    crear_token_refresco,
    hashear_contrasena,
    leer_token,
    verificar_contrasena,
)
from app.models import Usuario
from app.schemas.usuario import PedirRefresco, Tokens, UsuarioCrear, UsuarioPublico

router = APIRouter(prefix="/auth", tags=["autenticación"])


def crear_tokens(usuario_id: int) -> Tokens:
    return Tokens(
        access_token=crear_token_acceso(usuario_id),
        refresh_token=crear_token_refresco(usuario_id),
    )


@router.post("/registro", response_model=UsuarioPublico, status_code=status.HTTP_201_CREATED)
def registrar(datos: UsuarioCrear, sesion: SesionDep) -> Usuario:
    """Crea una cuenta nueva. Todos empiezan con rol "usuario"."""
    email = datos.email.lower()
    if sesion.scalar(select(Usuario).where(Usuario.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Ese email ya está registrado")

    usuario = Usuario(email=email, hash_contrasena=hashear_contrasena(datos.contrasena))
    sesion.add(usuario)
    sesion.commit()
    return usuario


@router.post("/login", response_model=Tokens)
def login(formulario: Annotated[OAuth2PasswordRequestForm, Depends()], sesion: SesionDep) -> Tokens:
    """Recibe email y contraseña (como formulario) y devuelve los dos tokens."""
    # El estándar OAuth2 llama "username" al campo; nosotros escribimos ahí el email
    email = formulario.username.lower()
    usuario = sesion.scalar(select(Usuario).where(Usuario.email == email))

    # Mismo mensaje si el email no existe o la contraseña está mal: no damos pistas
    if usuario is None or not verificar_contrasena(formulario.password, usuario.hash_contrasena):
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            detail="Email o contraseña incorrectos",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if not usuario.activo:
        raise HTTPException(status.HTTP_403_FORBIDDEN, detail="Usuario desactivado")

    return crear_tokens(usuario.id)


@router.post("/refresco", response_model=Tokens)
def refrescar(datos: PedirRefresco, sesion: SesionDep) -> Tokens:
    """Cambia un token de refresco válido por tokens nuevos, sin pedir la contraseña."""
    try:
        usuario_id = leer_token(datos.refresh_token, REFRESCO)
    except TokenInvalidoError:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Token inválido") from None

    usuario = sesion.get(Usuario, usuario_id)
    if usuario is None or not usuario.activo:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, detail="Token inválido")
    return crear_tokens(usuario.id)
