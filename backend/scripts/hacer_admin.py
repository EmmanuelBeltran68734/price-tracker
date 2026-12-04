"""Convierte en administrador a un usuario ya registrado.

Uso (desde backend):  uv run python -m scripts.hacer_admin tu-email@ejemplo.com
"""

import sys

from sqlalchemy import select

from app.core.db import SesionLocal
from app.models import Rol, Usuario

if len(sys.argv) != 2:
    sys.exit("Uso: uv run python -m scripts.hacer_admin tu-email@ejemplo.com")

email = sys.argv[1].lower()

with SesionLocal() as sesion:
    usuario = sesion.scalar(select(Usuario).where(Usuario.email == email))
    if usuario is None:
        sys.exit(f"No existe ningún usuario con el email {email}. Regístralo primero en /docs.")

    usuario.rol = Rol.ADMIN
    sesion.commit()
    print(f"Listo: {email} ahora es administrador.")
