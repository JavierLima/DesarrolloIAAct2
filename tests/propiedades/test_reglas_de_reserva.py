"""Propiedades de las reglas de reserva (RN1–RN10): con cualquier secuencia de operaciones, las reglas se cumplen.

La pieza principal es una **máquina de estados** de Hypothesis: genera secuencias aleatorias de reservar, cancelar,
apuntarse y salir de partidos (pocos emails, pocas pistas y pocos días, para que choquen a menudo). Tras cada paso
comprueba los invariantes de la base de datos.

Además, cada operación se compara con un **oráculo** escrito a partir de los requisitos, no del código: una consulta
SQL independiente calcula si la operación debía rechazarse y por qué. La app debe aceptar exactamente lo que el
oráculo acepta. Así se detecta tanto una reserva que se cuela como un rechazo sin motivo.
"""
from datetime import date, datetime, time, timedelta

from hypothesis import event, given
from hypothesis import strategies as st
from hypothesis.stateful import Bundle, RuleBasedStateMachine, invariant, multiple, rule

from reservas import servicios as sv
from tests.ayudas import AHORA, HOY, MANANA
from tests.propiedades.conftest import base_de_datos_nueva

APERTURA, CIERRE = 9 * 60, 22 * 60          # RF1 y RN7: de 09:00 a 22:00 (club.toml)
# 5 emails: uno más que las plazas de un partido, para que alguien pueda intentar entrar en uno completo (RN9).
# Con 4, el titular y 3 apuntados los agotan y un fallo en RN9 no podría ocurrir (la mutación lo demostró).
EMAILS = ["ana@example.com", "luis@example.com", "eva@example.com", "pau@example.com", "teo@example.com"]
FECHAS = [HOY, MANANA]                       # hoy (con franjas ya pasadas) y mañana
INICIOS = list(range(APERTURA, CIERRE, 30))


def empieza(fecha: date, inicio: int) -> datetime:
    return datetime.combine(fecha, time(inicio // 60, inicio % 60))


def registrar(operacion: str, motivos: list[str]) -> None:
    """Cuenta qué ha pasado en cada operación (se ve con --hypothesis-show-statistics): sirve para comprobar que las
    secuencias generadas llegan a provocar cada tipo de rechazo, y no solo casos aceptados."""
    for motivo in motivos or ["aceptada"]:
        event(f"{operacion}: {motivo}")


def intentar(error_esperado: type[Exception], operacion, *args, **kwargs):
    """Ejecuta la operación y devuelve (resultado, None) o, si la app la rechaza, (None, mensaje del rechazo)."""
    try:
        return operacion(*args, **kwargs), None
    except error_esperado as error:
        return None, str(error)


def comprobar_con_el_oraculo(motivos: list[str], rechazo: str | None) -> None:
    """La app debe rechazar la operación si y solo si el oráculo encuentra un motivo en los requisitos."""
    if rechazo:
        assert motivos, f"Rechazada sin motivo según los requisitos: {rechazo}"
    else:
        assert not motivos, f"Aceptada aunque debía rechazarse: {motivos}"


def se_solapan(a_inicio: int, a_duracion: int, b_inicio: int, b_duracion: int) -> bool:
    return a_inicio < b_inicio + b_duracion and b_inicio < a_inicio + a_duracion


class ReglasDelClub(RuleBasedStateMachine):
    reservas = Bundle("reservas")

    def __init__(self):
        super().__init__()
        self._base = base_de_datos_nueva()
        self.db = self._base.__enter__()
        self.ahora = AHORA            # avanza con la operación pasar_el_tiempo

    def teardown(self):
        self._base.__exit__(None, None, None)

    # ------------------------------------------------------------------ consultas del oráculo

    def activas(self, fecha: date) -> list:
        return self.db.execute("SELECT * FROM reservas WHERE estado = 'activa' AND fecha = ?",
                               (fecha.isoformat(),)).fetchall()

    def compromisos(self, email: str, fecha: date) -> list:
        """Reservas activas de ese día en las que juega `email`: como titular o apuntado a un partido."""
        return self.db.execute(
            "SELECT * FROM reservas WHERE estado = 'activa' AND fecha = ? AND (email = ? OR id IN "
            "(SELECT reserva_id FROM participantes WHERE email = ?))", (fecha.isoformat(), email, email)).fetchall()

    def reserva(self, codigo: str):
        return self.db.execute("SELECT * FROM reservas WHERE codigo = ?", (codigo,)).fetchone()

    def apuntados(self, reserva) -> list[str]:
        return [f[0] for f in self.db.execute("SELECT email FROM participantes WHERE reserva_id = ?",
                                              (reserva["id"],))]

    # ------------------------------------------------------------------ operaciones

    @rule(target=reservas, pista=st.sampled_from([1, 2]), fecha=st.sampled_from(FECHAS),
          inicio=st.sampled_from(INICIOS), duracion=st.sampled_from([60, 90]), email=st.sampled_from(EMAILS),
          abierta=st.booleans())
    def reservar(self, pista, fecha, inicio, duracion, email, abierta):
        motivos = []
        if empieza(fecha, inicio) <= self.ahora:
            motivos.append("RN2: ya ha empezado")
        if inicio + duracion > CIERRE:
            motivos.append("RN7: termina después del cierre")
        if any(r["pista"] == pista and se_solapan(inicio, duracion, r["inicio"], r["duracion"])
               for r in self.activas(fecha)):
            motivos.append("RN1: pista ocupada")
        if any(se_solapan(inicio, duracion, r["inicio"], r["duracion"]) for r in self.compromisos(email, fecha)):
            motivos.append("RN8: ya juega a esa hora")
        if sum(r["email"] == email for r in self.activas(fecha)) >= 2:
            motivos.append("RN4: ya tiene 2 reservas ese día")

        registrar("reservar", motivos)
        datos = sv.DatosReserva(pista, fecha, inicio, duracion, "Jugador", email, "600111222", abierta)
        creada, rechazo = intentar(sv.ReservaError, sv.crear_reserva, self.db, datos, self.ahora, identificado=True)
        comprobar_con_el_oraculo(motivos, rechazo)
        return multiple() if rechazo else creada[0]

    @rule(codigo=reservas, admin=st.booleans())
    def cancelar(self, codigo, admin):
        r = self.reserva(codigo)
        motivos = []
        if r["estado"] == "cancelada":
            motivos.append("ya cancelada")
        if not admin and empieza(date.fromisoformat(r["fecha"]), r["inicio"]) - self.ahora < timedelta(hours=2):
            motivos.append("RN5: menos de 2 h antes")
        registrar("cancelar", motivos)
        _, rechazo = intentar(sv.ReservaError, sv.cancelar_reserva, self.db, codigo, r["email"], self.ahora,
                              admin=admin, identificado=True)
        comprobar_con_el_oraculo(motivos, rechazo)

    @rule(codigo=reservas, email=st.sampled_from(EMAILS))
    def apuntarse(self, codigo, email):
        self._apuntar(codigo, email)

    @rule(codigo=reservas)
    def apuntar_a_todos(self, codigo):
        """Intenta apuntar a todos los jugadores al mismo partido: así se llega a menudo a un partido completo."""
        for email in EMAILS:
            self._apuntar(codigo, email)

    @rule(minutos=st.sampled_from([30, 90, 120, 240]))
    def pasar_el_tiempo(self, minutos):
        """El reloj avanza: lo que antes se podía cancelar o en lo que se podía entrar deja de poderse."""
        self.ahora += timedelta(minutes=minutos)

    def _hasta_el_limite(self, codigo) -> None:
        """Lleva el reloj justo al límite para cancelar o salir: 2 h antes del inicio (si aún no ha pasado). Las
        secuencias aleatorias rara vez caen en ese minuto exacto, y es donde se esconden los fallos de «<» por «<=»."""
        r = self.reserva(codigo)
        limite = empieza(date.fromisoformat(r["fecha"]), r["inicio"]) - timedelta(hours=2)
        self.ahora = max(self.ahora, limite)

    @rule(codigo=reservas)
    def cancelar_en_el_ultimo_momento(self, codigo):
        self._hasta_el_limite(codigo)
        self.cancelar(codigo, admin=False)

    @rule(codigo=reservas, email=st.sampled_from(EMAILS))
    def salir_en_el_ultimo_momento(self, codigo, email):
        self._hasta_el_limite(codigo)
        self.salir(codigo, email)

    def _apuntar(self, codigo, email):
        r = self.reserva(codigo)
        fecha = date.fromisoformat(r["fecha"])
        apuntados = self.apuntados(r)
        motivos = []
        if not r["abierta"]:
            motivos.append("RF13: no es un partido abierto")
        if r["estado"] != "activa":
            motivos.append("partido cancelado")
        if empieza(fecha, r["inicio"]) <= self.ahora:
            motivos.append("ya ha empezado")
        if email == r["email"] or email in apuntados:
            motivos.append("ya juega en este partido")
        if any(se_solapan(r["inicio"], r["duracion"], o["inicio"], o["duracion"])
               for o in self.compromisos(email, fecha)):
            motivos.append("RN8: ya juega a esa hora")
        if len(apuntados) >= 3:
            motivos.append("RN9: partido completo")
        registrar("apuntarse", motivos)
        formulario = {"nombre": "Jugador", "email": email, "telefono": "600111222"}
        _, rechazo = intentar(sv.PartidoError, sv.unirse_partido, self.db, codigo, formulario, self.ahora,
                              identificado=True)
        comprobar_con_el_oraculo(motivos, rechazo)

    @rule(codigo=reservas, email=st.sampled_from(EMAILS))
    def salir(self, codigo, email):
        r = self.reserva(codigo)
        motivos = []
        if email not in self.apuntados(r):
            motivos.append("no está apuntado")
        if empieza(date.fromisoformat(r["fecha"]), r["inicio"]) - self.ahora < timedelta(hours=2):
            motivos.append("RN10: menos de 2 h antes")
        registrar("salir", motivos)
        _, rechazo = intentar(sv.PartidoError, sv.salir_partido, self.db, codigo, email, self.ahora,
                              identificado=True)
        comprobar_con_el_oraculo(motivos, rechazo)

    # ------------------------------------------------------------------ invariantes (tras cada paso)

    @invariant()
    def rn1_nunca_hay_dos_reservas_solapadas_en_una_pista(self):
        for fecha in FECHAS:
            activas = self.activas(fecha)
            for i, a in enumerate(activas):
                for b in activas[i + 1:]:
                    assert not (a["pista"] == b["pista"]
                                and se_solapan(a["inicio"], a["duracion"], b["inicio"], b["duracion"])), (a, b)

    @invariant()
    def rn8_nadie_juega_en_dos_sitios_a_la_vez(self):
        for fecha in FECHAS:
            for email in EMAILS:
                suyas = self.compromisos(email, fecha)
                for i, a in enumerate(suyas):
                    for b in suyas[i + 1:]:
                        assert not se_solapan(a["inicio"], a["duracion"], b["inicio"], b["duracion"]), (email, a, b)

    @invariant()
    def rn4_como_maximo_2_reservas_por_dia(self):
        maximo = self.db.execute("SELECT MAX(n) FROM (SELECT COUNT(*) n FROM reservas WHERE estado = 'activa' "
                                 "GROUP BY email, fecha)").fetchone()[0]
        assert (maximo or 0) <= 2

    @invariant()
    def rn7_todo_dentro_del_horario(self):
        assert self.db.execute("SELECT COUNT(*) FROM reservas WHERE inicio < ? OR inicio + duracion > ?",
                               (APERTURA, CIERRE)).fetchone()[0] == 0

    @invariant()
    def rn9_como_maximo_4_jugadores(self):
        maximo = self.db.execute("SELECT MAX(n) FROM (SELECT COUNT(*) n FROM participantes "
                                 "GROUP BY reserva_id)").fetchone()[0]
        assert (maximo or 0) <= 3      # el titular más 3 apuntados

    @invariant()
    def las_franjas_ocupadas_son_exactamente_las_de_las_reservas_activas(self):
        esperadas = {(r["pista"], r["fecha"], m)
                     for fecha in FECHAS for r in self.activas(fecha)
                     for m in range(r["inicio"], r["inicio"] + r["duracion"], 30)}
        reales = {tuple(f) for f in self.db.execute("SELECT pista, fecha, minuto FROM ocupaciones")}
        assert reales == esperadas


test_reglas_del_club = ReglasDelClub.TestCase


# --------------------------------------------------------------------------- oráculo de una reserva aislada


@given(fecha=st.dates(HOY - timedelta(days=2), HOY + timedelta(days=16)),
       inicio=st.sampled_from(INICIOS), duracion=st.sampled_from([60, 90]))
def test_en_un_club_vacio_se_acepta_exactamente_lo_que_permiten_rn2_rn3_y_rn7(fecha, inicio, duracion):
    """Con el club vacío, una reserva se acepta si y solo si no ha empezado (RN2), está como mucho a 14 días (RN3) y
    termina antes del cierre (RN7)."""
    debe_aceptarse = (empieza(fecha, inicio) > AHORA and fecha <= HOY + timedelta(days=14)
                      and inicio + duracion <= CIERRE)
    datos = sv.DatosReserva(1, fecha, inicio, duracion, "Ana Pérez", "ana@example.com", "600111222")
    with base_de_datos_nueva() as db:
        try:
            sv.crear_reserva(db, datos, AHORA, identificado=True)
            aceptada = True
        except sv.ReservaError:
            aceptada = False
    assert aceptada == debe_aceptarse
