"""La watchlist: cada usuario ve y cambia solo SUS seguimientos."""

from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from app.api.deps import SesionDep, UsuarioActual
from app.crawler.repositorio import obtener_o_crear_producto
from app.models import Seguimiento, Usuario
from app.schemas.seguimiento import SeguimientoActualizar, SeguimientoCrear, SeguimientoPublico

router = APIRouter(prefix="/seguimientos", tags=["watchlist"])


def obtener_seguimiento_propio(
    sesion: SesionDep, usuario: Usuario, seguimiento_id: int
) -> Seguimiento:
    """Busca el seguimiento SOLO entre los del usuario.

    Si es de otra persona responde 404, igual que si no existiera:
    así nadie puede averiguar qué ids existen probando números.
    """
    seguimiento = sesion.scalar(
        select(Seguimiento).where(
            Seguimiento.id == seguimiento_id, Seguimiento.usuario_id == usuario.id
        )
    )
    if seguimiento is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, detail="Seguimiento no encontrado")
    return seguimiento


@router.get("", response_model=list[SeguimientoPublico])
def listar_mis_seguimientos(usuario: UsuarioActual, sesion: SesionDep) -> list[Seguimiento]:
    """Mi watchlist, del más reciente al más antiguo."""
    consulta = (
        select(Seguimiento)
        .where(Seguimiento.usuario_id == usuario.id)
        .order_by(Seguimiento.id.desc())
    )
    return list(sesion.scalars(consulta))


@router.post("", response_model=SeguimientoPublico, status_code=status.HTTP_201_CREATED)
def seguir_producto(
    datos: SeguimientoCrear, usuario: UsuarioActual, sesion: SesionDep
) -> Seguimiento:
    """Agrega un producto a mi watchlist. Si el producto es nuevo, el crawler lo revisará."""
    producto = obtener_o_crear_producto(sesion, str(datos.url))
    sesion.flush()  # le da un id al producto si es nuevo

    ya_lo_sigo = sesion.scalar(
        select(Seguimiento).where(
            Seguimiento.usuario_id == usuario.id, Seguimiento.producto_id == producto.id
        )
    )
    if ya_lo_sigo:
        raise HTTPException(status.HTTP_409_CONFLICT, detail="Ya sigues este producto")

    seguimiento = Seguimiento(
        usuario_id=usuario.id, producto=producto, precio_objetivo=datos.precio_objetivo
    )
    sesion.add(seguimiento)
    sesion.commit()
    return seguimiento


@router.get("/{seguimiento_id}", response_model=SeguimientoPublico)
def ver_seguimiento(seguimiento_id: int, usuario: UsuarioActual, sesion: SesionDep) -> Seguimiento:
    return obtener_seguimiento_propio(sesion, usuario, seguimiento_id)


@router.patch("/{seguimiento_id}", response_model=SeguimientoPublico)
def cambiar_precio_objetivo(
    seguimiento_id: int, datos: SeguimientoActualizar, usuario: UsuarioActual, sesion: SesionDep
) -> Seguimiento:
    seguimiento = obtener_seguimiento_propio(sesion, usuario, seguimiento_id)
    seguimiento.precio_objetivo = datos.precio_objetivo
    sesion.commit()
    return seguimiento


@router.delete("/{seguimiento_id}", status_code=status.HTTP_204_NO_CONTENT)
def dejar_de_seguir(seguimiento_id: int, usuario: UsuarioActual, sesion: SesionDep) -> None:
    """Quita el producto de mi watchlist. El producto y su historial se quedan."""
    seguimiento = obtener_seguimiento_propio(sesion, usuario, seguimiento_id)
    sesion.delete(seguimiento)
    sesion.commit()
