import pytest
from sqlalchemy import func, select

from app.core.seguridad import crear_token_acceso, hashear_contrasena
from app.models import Producto, Seguimiento, Usuario

URL_ALKOSTO = "https://www.alkosto.com/televisor-samsung-55/p/123"


def crear_usuario(sesion, email):
    usuario = Usuario(email=email, hash_contrasena=hashear_contrasena("x" * 8))
    sesion.add(usuario)
    sesion.commit()
    return usuario


def encabezado(usuario):
    return {"Authorization": f"Bearer {crear_token_acceso(usuario.id)}"}


@pytest.fixture
def emma(sesion):
    return crear_usuario(sesion, "emma@example.com")


@pytest.fixture
def otra(sesion):
    return crear_usuario(sesion, "otra@example.com")


def seguir(cliente, usuario, url=URL_ALKOSTO, **extra):
    return cliente.post("/seguimientos", json={"url": url, **extra}, headers=encabezado(usuario))


# --- Sin token no se puede hacer nada ---


@pytest.mark.parametrize(
    ("metodo", "ruta"),
    [
        ("GET", "/seguimientos"),
        ("POST", "/seguimientos"),
        ("GET", "/seguimientos/1"),
        ("PATCH", "/seguimientos/1"),
        ("DELETE", "/seguimientos/1"),
    ],
)
def test_sin_token_da_401(cliente, metodo, ruta):
    assert cliente.request(metodo, ruta).status_code == 401


# --- Crear ---


def test_seguir_un_producto(cliente, emma):
    respuesta = seguir(cliente, emma, precio_objetivo="1500000")

    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["producto"]["url"] == URL_ALKOSTO
    assert datos["precio_objetivo"] == "1500000.00"


def test_la_url_se_normaliza_y_no_duplica_el_producto(cliente, sesion, emma, otra):
    seguir(cliente, emma, URL_ALKOSTO + "?utm_source=facebook")
    seguir(cliente, otra, URL_ALKOSTO)

    # Dos usuarios siguen el mismo producto: se guarda una sola vez
    assert sesion.scalar(select(func.count()).select_from(Producto)) == 1


def test_no_se_puede_seguir_dos_veces_lo_mismo(cliente, emma):
    seguir(cliente, emma)
    assert seguir(cliente, emma).status_code == 409


@pytest.mark.parametrize(
    "url",
    [
        "https://www.amazon.com/producto/123",  # tienda no soportada
        "no-es-una-url",
        "ftp://alkosto.com/p/1",
    ],
)
def test_url_invalida_da_422(cliente, emma, url):
    assert seguir(cliente, emma, url).status_code == 422


@pytest.mark.parametrize("precio", ["0", "-5", "10.123"])
def test_precio_objetivo_invalido_da_422(cliente, emma, precio):
    assert seguir(cliente, emma, precio_objetivo=precio).status_code == 422


# --- Cada quien ve solo lo suyo ---


def test_la_lista_solo_trae_mis_seguimientos(cliente, emma, otra):
    seguir(cliente, emma)
    seguir(cliente, otra, "https://www.alkosto.com/nevera-lg/p/456")

    datos = cliente.get("/seguimientos", headers=encabezado(emma)).json()

    assert len(datos) == 1
    assert datos[0]["producto"]["url"].endswith("/p/123")


@pytest.mark.parametrize("metodo", ["GET", "PATCH", "DELETE"])
def test_no_puedo_tocar_el_seguimiento_de_otra_persona(cliente, sesion, emma, otra, metodo):
    id_de_emma = seguir(cliente, emma).json()["id"]

    respuesta = cliente.request(
        metodo,
        f"/seguimientos/{id_de_emma}",
        json={"precio_objetivo": "1"},
        headers=encabezado(otra),
    )

    # 404 y no 403: así no revelamos que ese id existe
    assert respuesta.status_code == 404
    assert sesion.get(Seguimiento, id_de_emma) is not None  # sigue intacto


def test_id_que_no_existe_da_404(cliente, emma):
    assert cliente.get("/seguimientos/999", headers=encabezado(emma)).status_code == 404


# --- Cambiar y borrar lo propio ---


def test_cambiar_precio_objetivo(cliente, emma):
    id_ = seguir(cliente, emma).json()["id"]

    respuesta = cliente.patch(
        f"/seguimientos/{id_}", json={"precio_objetivo": "999.90"}, headers=encabezado(emma)
    )

    assert respuesta.status_code == 200
    assert respuesta.json()["precio_objetivo"] == "999.90"


def test_dejar_de_seguir(cliente, sesion, emma):
    id_ = seguir(cliente, emma).json()["id"]

    respuesta = cliente.delete(f"/seguimientos/{id_}", headers=encabezado(emma))

    assert respuesta.status_code == 204
    assert cliente.get(f"/seguimientos/{id_}", headers=encabezado(emma)).status_code == 404
    # El producto NO se borra: otros usuarios o el historial lo pueden necesitar
    assert sesion.scalar(select(func.count()).select_from(Producto)) == 1
