"""Esquemas de la watchlist."""

from datetime import datetime
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field, HttpUrl, field_validator

from app.crawler.extractores import EXTRACTORES_POR_DOMINIO
from app.crawler.urls import dominio_de

# Mayor que cero y con máximo 2 decimales, igual que la columna Numeric(12, 2)
PrecioObjetivo = Annotated[Decimal, Field(gt=0, max_digits=12, decimal_places=2)]


class SeguimientoCrear(BaseModel):
    """Lo que envía el usuario para empezar a seguir un producto."""

    url: HttpUrl
    precio_objetivo: PrecioObjetivo | None = None

    @field_validator("url")
    @classmethod
    def tienda_soportada(cls, url: HttpUrl) -> HttpUrl:
        if dominio_de(str(url)) not in EXTRACTORES_POR_DOMINIO:
            raise ValueError("Por ahora solo se pueden seguir productos de Éxito o Alkosto")
        return url


class SeguimientoActualizar(BaseModel):
    """Para cambiar el precio objetivo. Enviar null lo borra."""

    precio_objetivo: PrecioObjetivo | None


class ProductoResumen(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    url: str
    nombre: str | None
    imagen_url: str | None


class SeguimientoPublico(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    precio_objetivo: Decimal | None
    creado_en: datetime
    producto: ProductoResumen
