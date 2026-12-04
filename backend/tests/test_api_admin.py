from datetime import UTC, datetime

import pytest

from app.core.seguridad import crear_token_acceso, hashear_contrasena
from app.models import EjecucionCrawler, Rol, Usuario


def crear_usuario(sesion, email, rol=Rol.USUARIO):
    usuario = Usuario(email=email, hash_contrasena=hashear_contrasena("x" * 8), rol=rol)
    sesion.add(usuario)
    sesion.commit()
    return usuario


def encabezado(usuario):
    # Creamos el token directamente: el login ya se probó en test_api_auth.py
    return {"Authorization": f"Bearer {crear_token_acceso(usuario.id)}"}


@pytest.fixture
def admin(sesion):
    return crear_usuario(sesion, "admin@example.com", Rol.ADMIN)


@pytest.fixture
def normal(sesion):
    return crear_usuario(sesion, "emma@example.com")


RUTAS_ADMIN = ["/admin/ejecuciones", "/admin/usuarios"]


@pytest.mark.parametrize("ruta", RUTAS_ADMIN)
def test_sin_token_da_401(cliente, ruta):
    assert cliente.get(ruta).status_code == 401


@pytest.mark.parametrize("ruta", RUTAS_ADMIN)
def test_usuario_normal_recibe_403(cliente, normal, ruta):
    assert cliente.get(ruta, headers=encabezado(normal)).status_code == 403


@pytest.mark.parametrize("ruta", RUTAS_ADMIN)
def test_admin_si_puede_entrar(cliente, admin, ruta):
    assert cliente.get(ruta, headers=encabezado(admin)).status_code == 200


def test_ejecuciones_salen_de_la_mas_reciente_a_la_mas_antigua(cliente, sesion, admin):
    for ok in (5, 3, 1):
        sesion.add(EjecucionCrawler(terminado_en=datetime.now(UTC), productos_ok=ok))
    sesion.commit()

    datos = cliente.get("/admin/ejecuciones", headers=encabezado(admin)).json()

    assert [e["productos_ok"] for e in datos] == [1, 3, 5]


def test_limite_de_ejecuciones(cliente, sesion, admin):
    sesion.add_all([EjecucionCrawler() for _ in range(5)])
    sesion.commit()

    respuesta = cliente.get("/admin/ejecuciones?limite=2", headers=encabezado(admin))
    assert len(respuesta.json()) == 2

    # Pedir 1000 de golpe no se permite
    respuesta = cliente.get("/admin/ejecuciones?limite=1000", headers=encabezado(admin))
    assert respuesta.status_code == 422


def test_lista_de_usuarios_no_muestra_contrasenas(cliente, admin, normal):
    datos = cliente.get("/admin/usuarios", headers=encabezado(admin)).json()

    assert [u["email"] for u in datos] == ["admin@example.com", "emma@example.com"]
    assert all("hash_contrasena" not in u for u in datos)
