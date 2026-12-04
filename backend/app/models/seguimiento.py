"""Tabla de seguimientos: los productos que cada usuario quiere vigilar (su watchlist)."""

from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Numeric, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base
from app.models.crawler import Producto


class Seguimiento(Base):
    __tablename__ = "seguimientos"
    # Un usuario no puede seguir dos veces el mismo producto
    __table_args__ = (UniqueConstraint("usuario_id", "producto_id"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    usuario_id: Mapped[int] = mapped_column(
        ForeignKey("usuarios.id", ondelete="CASCADE"), index=True
    )
    producto_id: Mapped[int] = mapped_column(ForeignKey("productos.id", ondelete="CASCADE"))
    # Avísame cuando el precio baje de aquí. Vacío = solo quiero ver el historial.
    precio_objetivo: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    creado_en: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    producto: Mapped[Producto] = relationship()
