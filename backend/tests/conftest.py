"""Configuración común de pytest: se ejecuta antes que cualquier test."""

import os

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

# Valores SOLO para los tests. En el CI de GitHub no existe .env, así que los ponemos aquí.
# setdefault no pisa los valores si ya existen en la terminal.
os.environ.setdefault("DATABASE_URL", "sqlite://")
os.environ.setdefault("JWT_SECRETO", "secreto-solo-para-tests-0123456789abcdef")


@pytest.fixture
def sesion():
    """Base de datos SQLite en memoria, vacía para cada test."""
    # Se importa aquí adentro para que las variables de arriba ya existan
    from app.models import Base

    engine = create_engine(
        "sqlite://",
        # FastAPI atiende en otro hilo: así todos los hilos comparten la misma base en memoria
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as sesion:
        yield sesion


@pytest.fixture
def cliente(sesion):
    """Cliente de la API que usa la base de datos de prueba en vez de PostgreSQL."""
    from app.core.db import obtener_sesion
    from app.main import app

    app.dependency_overrides[obtener_sesion] = lambda: sesion
    with TestClient(app) as cliente:
        yield cliente
    app.dependency_overrides.clear()
