from app.models import Rol, Usuario

EMMA = {"email": "emma@example.com", "contrasena": "MiClave-Segura-2026"}


def registrar(cliente, datos=EMMA):
    return cliente.post("/auth/registro", json=datos)


def login(cliente, email=EMMA["email"], contrasena=EMMA["contrasena"]):
    # El login se envía como formulario (data=), no como JSON: así lo pide OAuth2
    return cliente.post("/auth/login", data={"username": email, "password": contrasena})


def encabezado(token):
    return {"Authorization": f"bearer {token}"}


# --- Registro ----------------------------------------------------------------


def test_registro_crea_usuario_sin_devolver_la_contrasena(cliente):
    respuesta = registrar(cliente)

    assert respuesta.status_code == 201
    datos = respuesta.json()
    assert datos["email"] == "emma@example.com"
    assert datos["rol"] == "usuario"
    assert "contrasena" not in datos
    assert "hash_contrasena" not in datos


def test_registro_guarda_el_hash_y_no_la_contrasena(cliente, sesion):
    registrar(cliente)

    usuario = sesion.query(Usuario).one()
    assert usuario.hash_contrasena != EMMA["contrasena"]
    assert usuario.hash_contrasena.startswith("$argon2")


def test_no_se_puede_registrar_dos_veces_el_mismo_email(cliente):
    registrar(cliente)
    respuesta = registrar(cliente, {**EMMA, "email": "EMMA@example.com"})

    assert respuesta.status_code == 409


def test_registro_rechaza_email_invalido_y_contrasena_corta(cliente):
    assert registrar(cliente, {**EMMA, "email": "no-es-un-email"}).status_code == 422
    assert registrar(cliente, {**EMMA, "contrasena": "corta"}).status_code == 422


# --- Login -------------------------------------------------------------------


def test_login_correcto_devuelve_dos_tokens(cliente):
    registrar(cliente)
    respuesta = login(cliente)

    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["token_type"] == "bearer"
    assert datos["access_token"] != datos["refresh_token"]


def test_login_con_contrasena_mala_o_email_desconocido_da_401(cliente):
    registrar(cliente)

    assert login(cliente, contrasena="otra-clave-123").status_code == 401
    assert login(cliente, email="nadie@example.com").status_code == 401


def test_usuario_desactivado_no_puede_entrar(cliente, sesion):
    registrar(cliente)
    usuario = sesion.query(Usuario).one()
    usuario.activo = False
    sesion.commit()

    assert login(cliente).status_code == 403


# --- /usuarios/yo ------------------------------------------------------------


def test_usuarios_yo_con_token_devuelve_mis_datos(cliente):
    registrar(cliente)
    token = login(cliente).json()["access_token"]

    respuesta = cliente.get("/usuarios/yo", headers=encabezado(token))

    assert respuesta.status_code == 200
    assert respuesta.json()["email"] == "emma@example.com"
    assert respuesta.json()["rol"] == Rol.USUARIO


def test_usuarios_yo_sin_token_da_401(cliente):
    assert cliente.get("/usuarios/yo").status_code == 401


def test_usuarios_yo_con_token_inventado_da_401(cliente):
    assert cliente.get("/usuarios/yo", headers=encabezado("token-falso")).status_code == 401


def test_token_de_refresco_no_sirve_para_entrar(cliente):
    registrar(cliente)
    token_refresco = login(cliente).json()["refresh_token"]

    assert cliente.get("/usuarios/yo", headers=encabezado(token_refresco)).status_code == 401


# --- Refresco ----------------------------------------------------------------


def test_refresco_entrega_un_token_de_acceso_que_funciona(cliente):
    registrar(cliente)
    token_refresco = login(cliente).json()["refresh_token"]

    respuesta = cliente.post("/auth/refresco", json={"refresh_token": token_refresco})
    assert respuesta.status_code == 200

    nuevo_acceso = respuesta.json()["access_token"]
    assert cliente.get("/usuarios/yo", headers=encabezado(nuevo_acceso)).status_code == 200


def test_refresco_no_acepta_un_token_de_acceso(cliente):
    registrar(cliente)
    token_acceso = login(cliente).json()["access_token"]

    respuesta = cliente.post("/auth/refresco", json={"refresh_token": token_acceso})
    assert respuesta.status_code == 401
