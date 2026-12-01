"""Esquemas: la forma de los datos que entran y salen de la API."""

from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.models import Rol


class UsuarioCrear(BaseModel):
    """Lo que envía alguien para registrarse."""

    email: EmailStr
    contrasena: str = Field(min_length=8, max_length=128)


class UsuarioPublico(BaseModel):
    """Lo que la API devuelve de un usuario. Nunca inlcuye la contraseña nu su hash de la contraseña."""

    # Permite crear este esquema directamente desde un objeto Usuario de SQLAlchemy
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    rol: Rol
    activo: bool
    creado_en: datetime


class Tokens(BaseModel):
    """Respuesta del Login. Los nombres en inglés son los del estándar OAuth2."""

    access_token: str
    refresh_token: str
    token_type: str = "bearer"


class PedirRefresco(BaseModel):
    """Lo que se envía para cambiar un token de refresco por tokens nuevos."""

    refresh_token: str
