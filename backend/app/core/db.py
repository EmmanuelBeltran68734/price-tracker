"""Conexión a PostgreSQL con SQLAlchemy."""

from collections.abc import Iterator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import settings

engine = create_engine(settings.database_url, pool_pre_ping=True)
SesionLocal = sessionmaker(bind=engine, expire_on_commit=False)


def obtener_sesion() -> Iterator[Session]:
    """Abre una sesión para cada petición y la cierra al terminar, aunque haya errores."""
    with SesionLocal() as sesion:
        yield sesion
