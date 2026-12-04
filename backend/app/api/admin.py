"""Rutas solo para administradores."""

from typing import Annotated

from fastapi import APIRouter, Query
from sqlalchemy import select

from app.api.deps import AdminActual, SesionDep
from app.models import EjecucionCrawler, Usuario
from app.schemas.crawler import EjecucionCrawlerPublica
from app.schemas.usuario import UsuarioPublico

router = APIRouter(prefix="/admin", tags=["admin"])


@router.get("/ejecuciones", response_model=list[EjecucionCrawlerPublica])
def listar_ejecuciones(
    _admin: AdminActual,
    sesion: SesionDep,
    limite: Annotated[int, Query(ge=1, le=100)] = 20,
) -> list[EjecucionCrawler]:
    """Las últimas ejecuciones del crawler, de la más reciente a la más antigua."""
    consulta = select(EjecucionCrawler).order_by(EjecucionCrawler.id.desc()).limit(limite)
    return list(sesion.scalars(consulta))


@router.get("/usuarios", response_model=list[UsuarioPublico])
def listar_usuarios(_admin: AdminActual, sesion: SesionDep) -> list[Usuario]:
    """Todos los usuarios registrados (sin contraseñas: el esquema las filtra)."""
    return list(sesion.scalars(select(Usuario).order_by(Usuario.id)))
