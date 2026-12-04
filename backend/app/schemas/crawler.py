"""Esquemas de las ejecuciones del crawler"""

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class EjecucionCrawlerPublica(BaseModel):
    """Resumen de una vez que corrió el crawler: cuándo, cuántos salieron bien y qué falló."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    iniciado_en: datetime
    terminado_en: datetime | None
    productos_ok: int
    productos_con_error: int
    errores: str | None
