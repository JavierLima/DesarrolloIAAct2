"""Usuarios simulados de la prueba de estrés (Locust).

No es un archivo de pytest: lo ejecuta Locust en otro proceso (`python -m locust -f tests/estres/locustfile.py`).
Lo lanzan `test_carga.py` (una carga moderada, con condiciones de aceptación) y `herramientas/estres.py` (carga
escalonada para ver a partir de cuántos usuarios se degrada la app, objetivo O6).

Perfiles, con su peso (de cada 10 usuarios):
- `Visitante` (6): mira la disponibilidad de varios días, los partidos y el formulario de reservar.
- `Jugador` (3): reserva franjas al azar, consulta «Mis reservas», a veces cancela y se apunta a partidos.
- `Administrador` (1): entra en el panel y mira la ocupación, los jugadores y la exportación CSV.

Variables de entorno: `ESTRES_HOY` (fecha «de hoy» de la app, AAAA-MM-DD) y `ESTRES_PASSWORD` (la del admin).

Qué cuenta como error: cualquier respuesta que no sea la esperada, y cualquier petición que tarde más de
`ESPERA_MAXIMA` (10 s): un usuario real se habría ido, y sin este límite Locust no cuenta las peticiones que nunca
terminan (las de los usuarios que el servidor no llega a atender), así que la carga parecería bien atendida (L31).
Los rechazos de negocio (422: franja ocupada, máximo diario...) NO son errores: con muchos jugadores a la vez es
normal que una franja ya esté cogida. Un 503 («servicio ocupado») o un 500 sí lo son.
"""
import os
import random
import re
import uuid
from datetime import date, timedelta
from functools import partial

from locust import HttpUser, between, task

HOY = date.fromisoformat(os.environ.get("ESTRES_HOY", date.today().isoformat()))
PASSWORD = os.environ.get("ESTRES_PASSWORD", "admin-pruebas")
EMAIL_DEMO, CLAVE_DEMO = "demo@example.com", "DEMO-2026"   # jugador de los datos de demo (app/reservas/demo.py)

PISTAS = (1, 2, 3)
INICIOS = range(9 * 60, 21 * 60 + 1, 30)        # de 09:00 a 21:00, en medias horas
ESPERA_MAXIMA = 10                               # segundos
_RE_TOKEN = re.compile(r'name="csrf_token" value="([^"]+)"')
_RE_PARTIDO = re.compile(r'href="/partidos/(PR-[A-Z0-9]+)"')


def dia_al_azar() -> str:
    return (HOY + timedelta(days=random.randint(1, 14))).isoformat()


class ConToken(HttpUser):
    abstract = True
    wait_time = between(1, 3)      # tiempo «pensando» entre una acción y la siguiente

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        # Todas las peticiones de este usuario con tiempo máximo (HttpUser no tiene uno por defecto)
        self.client.request = partial(self.client.request, timeout=ESPERA_MAXIMA)

    def leer_token(self) -> str:
        with self.client.get("/cancelar", name="/cancelar", catch_response=True) as r:
            token = _RE_TOKEN.search(r.text)
            if not token:
                r.failure("sin token CSRF")
                return ""
            return token.group(1)

    def enviar(self, ruta: str, datos: dict, nombre: str, aceptables: tuple[int, ...]):
        """POST con el token CSRF, sin seguir redirecciones. Marca como error lo que no esté en `aceptables`."""
        with self.client.post(ruta, data={**datos, "csrf_token": self.token}, name=nombre,
                              allow_redirects=False, catch_response=True) as r:
            if r.status_code in aceptables:
                r.success()
            else:
                r.failure(f"código {r.status_code}")
            return r


class Visitante(ConToken):
    weight = 6

    @task(5)
    def disponibilidad(self):
        self.client.get(f"/?fecha={dia_al_azar()}", name="/?fecha=[día]")

    @task(2)
    def partidos(self):
        self.client.get("/partidos", name="/partidos")

    @task(2)
    def formulario_de_reserva(self):
        # Si la franja ya está ocupada, la app redirige a la portada (302): también es correcto.
        with self.client.get(f"/reservar?pista={random.choice(PISTAS)}&fecha={dia_al_azar()}"
                             f"&inicio={random.choice(INICIOS)}", name="/reservar [formulario]",
                             allow_redirects=False, catch_response=True) as r:
            if r.status_code in (200, 302):
                r.success()
            else:
                r.failure(f"código {r.status_code}")


class Jugador(ConToken):
    weight = 3

    def on_start(self):
        self.email = f"estres-{uuid.uuid4().hex[:10]}@example.com"
        self.token = self.leer_token()
        self.reservas: list[str] = []

    @task(4)
    def reservar(self):
        r = self.enviar("/reservar", {
            "pista": random.choice(PISTAS), "fecha": dia_al_azar(), "inicio": random.choice(INICIOS[:-1]),
            "duracion": random.choice((60, 90)), "nombre": "Jugador de carga", "email": self.email,
            "telefono": "600000000", "abierta": random.choice(("", "1")),
        }, "/reservar [enviar]", aceptables=(302, 422))
        if r.status_code == 302:
            self.reservas.append(r.headers["Location"].rsplit("/", 1)[-1])

    @task(2)
    def mis_reservas(self):
        if self.reservas:   # el navegador ya está identificado desde su primera reserva
            self.enviar("/mis-reservas", {"email": self.email}, "/mis-reservas", aceptables=(200,))
        else:               # todavía no es jugador: consulta como el jugador de demo, con su clave
            self.enviar("/mis-reservas", {"email": EMAIL_DEMO, "clave": CLAVE_DEMO}, "/mis-reservas", aceptables=(200,))

    @task(1)
    def cancelar(self):
        if self.reservas:
            codigo = self.reservas.pop(random.randrange(len(self.reservas)))
            self.enviar("/cancelar", {"codigo": codigo, "email": self.email}, "/cancelar [enviar]",
                        aceptables=(302,))

    @task(1)
    def apuntarse(self):
        codigos = _RE_PARTIDO.findall(self.client.get("/partidos", name="/partidos").text)
        if codigos:
            # 422 si se ha llenado, coincide con otra reserva suya o ya está apuntado
            self.enviar(f"/partidos/{random.choice(codigos)}",
                        {"nombre": "Jugador de carga", "email": self.email, "telefono": "600000000"},
                        "/partidos/[código] [apuntarse]", aceptables=(302, 422))


class Administrador(ConToken):
    weight = 1

    def on_start(self):
        self.token = self.leer_token()
        self.enviar("/admin/login", {"password": PASSWORD}, "/admin/login", aceptables=(302,))
        self.token = self.leer_token()      # al iniciar sesión la app vacía la sesión: el token cambia

    @task(3)
    def panel(self):
        self.client.get(f"/admin/?fecha={dia_al_azar()}", name="/admin/?fecha=[día]")

    @task(1)
    def jugadores(self):
        self.client.get("/admin/jugadores", name="/admin/jugadores")

    @task(1)
    def exportar(self):
        self.client.get("/admin/exportar.csv", name="/admin/exportar.csv")
