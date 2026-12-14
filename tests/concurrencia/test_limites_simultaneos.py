"""RN13 con peticiones simultáneas: el límite de reservas por IP no se puede saltar enviándolas todas a la vez.

Estas pruebas usan su propia app con límites pequeños (5 altas por hora y 5 claves incorrectas; el de contraseñas de
admin ya es 5) para no necesitar cientos de peticiones.
Todas las peticiones salen de 127.0.0.1, así que para la app son de la misma IP.
"""
import pytest

from reservas.db import conectar
from tests.ayudas import crear_app, servidor_real
from tests.concurrencia.conftest import HILOS_SERVIDOR, Persona, a_la_vez, codigos

LIMITE = 5


@pytest.fixture
def app(tmp_path):
    return crear_app(tmp_path, LIMITE_ALTAS=(LIMITE, 3600), LIMITE_CLAVE=(LIMITE, 900))


@pytest.fixture
def servidor(app):
    with servidor_real(app, hilos=HILOS_SERVIDOR) as url:
        yield url


def test_rn13_tantas_reservas_simultaneas_como_el_limite_se_aceptan_todas(servidor):
    """La corrección de FALLO-3 no debe rechazar de más: 5 reservas a la vez con un límite de 5 entran todas."""
    gente = [Persona(servidor) for _ in range(LIMITE)]
    respuestas = a_la_vez([lambda p=p, n=n: p.reservar(inicio=(12 + n) * 60, email=f"p{n}@example.com")
                           for n, p in enumerate(gente)])
    assert codigos(respuestas) == {302: LIMITE}


def test_rn13_secuencial_la_sexta_reserva_de_la_misma_ip_se_rechaza(servidor):
    """Referencia: una detrás de otra, el límite funciona (también lo prueban las de integración)."""
    persona = Persona(servidor)
    respuestas = [persona.reservar(inicio=h * 60, email=f"p{h}@example.com") for h in range(12, 12 + LIMITE + 1)]
    assert codigos(respuestas) == {302: LIMITE, 429: 1}


def test_rn13_15_reservas_simultaneas_de_la_misma_ip_no_superan_el_limite(servidor, app):
    """15 personas distintas (misma IP) piden a la vez 15 franjas libres distintas: solo caben 5.

    FALLO-3 (docs/04): antes se aceptaban las 15. Corregido en el prompt 13.
    """
    franjas = [(pista, hora * 60) for pista in (1, 2, 3) for hora in range(12, 17)]
    gente = [Persona(servidor) for _ in franjas]
    respuestas = a_la_vez([lambda p=p, n=n, f=f: p.reservar(pista=f[0], inicio=f[1], email=f"p{n}@example.com")
                           for n, (p, f) in enumerate(zip(gente, franjas, strict=True))])

    conexion = conectar(app.config["DATABASE"])
    guardadas = conexion.execute("SELECT COUNT(*) FROM reservas").fetchone()[0]
    conexion.close()
    assert codigos(respuestas)[302] == guardadas
    assert guardadas <= LIMITE, f"RN13: se han aceptado {guardadas} reservas de la misma IP con un límite de {LIMITE}"


@pytest.mark.parametrize(("ruta", "datos"), [
    ("/mis-reservas", {"email": "ana@example.com", "clave": "AAAA-BBBB"}),
    ("/admin/login", {"password": "no-es-la-buena"}),
], ids=["clave de jugador", "contraseña de admin"])
def test_rn13_15_intentos_fallidos_simultaneos_de_la_misma_ip_no_superan_el_limite(servidor, ruta, datos):
    """Prompt 13: el mismo patrón que FALLO-3 en los límites de claves y de contraseñas (5 fallos cada 15 min)."""
    gente = [Persona(servidor) for _ in range(15)]
    respuestas = a_la_vez([lambda p=p: p.post(ruta, datos) for p in gente])

    assert set(codigos(respuestas)) <= {401, 429}
    fallidos = codigos(respuestas)[401]
    assert fallidos <= LIMITE, f"RN13: {fallidos} intentos fallidos con un límite de {LIMITE}"
