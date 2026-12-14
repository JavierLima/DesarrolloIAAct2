"""Rutas públicas y del panel de administración."""
from datetime import timedelta

from flask import Blueprint, Response, abort, flash, redirect, render_template, request, session, url_for

from . import servicios as sv
from .db import get_db
from .registro import auditar
from .seguridad import (
    Intento,
    admin_requerido,
    identificado,
    iniciar_sesion_admin,
    intento,
    olvidar_jugadores,
    password_correcta,
    recordar_jugador,
)
from .utils import ahora

bp = Blueprint("publico", __name__)
admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _fallo_de_identidad(exc: sv.ErrorNegocio, fallo_clave: Intento) -> None:
    """Las claves de jugador fallidas cuentan para el límite por IP (contra quien prueba claves)."""
    if isinstance(exc, sv.IdentidadError):
        fallo_clave.contar()
        auditar("clave_incorrecta")


def _clave_nueva(clave: str | None, email: str) -> None:
    """Muestra una sola vez la clave de un jugador recién dado de alta."""
    if clave:
        session["clave_nueva"] = clave
    recordar_jugador(email)


# =========================================================================== público

@bp.get("/")
def disponibilidad():
    momento = ahora()
    hoy, maximo = momento.date(), sv.fecha_max(momento)
    fecha = sv.parsear_fecha(request.args.get("fecha")) or hoy
    fecha = min(max(fecha, hoy), maximo)

    ocupadas = sv.ocupacion_dia(get_db(), fecha)
    # celdas[(pista, minuto)] = dict con el estado, o None si la cubre una reserva que empieza antes
    celdas = {}
    for pista in sv.PISTAS:
        for minuto in sv.inicios():
            reserva = ocupadas.get((pista, minuto))
            if reserva is not None:
                celdas[(pista, minuto)] = (
                    {"estado": "ocupada", "filas": reserva["duracion"] // sv.PASO,
                     "inicio": reserva["inicio"], "duracion": reserva["duracion"],
                     "codigo": reserva["codigo"],
                     # plazas libres si es un partido abierto al que aún se puede uno apuntar
                     "plazas": (sv.PLAZAS_PARTIDO - 1 - reserva["apuntados"])
                     if reserva["abierta"] and not sv.franja_pasada(fecha, minuto, momento) else 0}
                    if reserva["inicio"] == minuto else None
                )
            elif sv.franja_pasada(fecha, minuto, momento) or not sv.cabe(ocupadas, pista, minuto, min(sv.DURACIONES)):
                celdas[(pista, minuto)] = {"estado": "no-disponible"}
            else:
                celdas[(pista, minuto)] = {"estado": "libre"}

    return render_template(
        "disponibilidad.html",
        fecha=fecha, hoy=hoy, maximo=maximo, inicios=sv.inicios(), celdas=celdas,
        anterior=fecha - timedelta(days=1) if fecha > hoy else None,
        siguiente=fecha + timedelta(days=1) if fecha < maximo else None,
        libres=sum(1 for c in celdas.values() if c and c["estado"] == "libre"),
    )


@bp.route("/reservar", methods=["GET", "POST"])
def reservar():
    origen = request.form if request.method == "POST" else request.args
    try:
        pista = int(origen.get("pista", ""))
        inicio = int(origen.get("inicio", ""))
    except ValueError:
        abort(400, description="Franja no válida.")
    fecha = sv.parsear_fecha(origen.get("fecha"))
    if fecha is None or pista not in sv.PISTAS or inicio not in sv.inicios():
        abort(400, description="Franja no válida.")

    db, momento = get_db(), ahora()
    ocupadas = sv.ocupacion_dia(db, fecha)
    duraciones = {d: sv.cabe(ocupadas, pista, inicio, d) for d in sv.DURACIONES}
    contexto = {"pista": pista, "fecha": fecha, "inicio": inicio, "duraciones": duraciones,
                "preseleccion": next((d for d, libre in duraciones.items() if libre), None)}

    if request.method == "POST":
        with intento("altas") as alta, intento("clave") as fallo_clave:
            try:
                datos = sv.validar_datos(request.form)
                codigo, clave = sv.crear_reserva(db, datos, momento, request.form.get("clave"),
                                                 identificado(datos.email))
            except sv.ErrorNegocio as exc:
                _fallo_de_identidad(exc, fallo_clave)
                flash(str(exc), "error")
                return render_template("reservar.html", valores=request.form, **contexto), 422
            alta.contar()
        auditar("reserva_creada", codigo=codigo, email=datos.email, jugador_nuevo=bool(clave))
        _clave_nueva(clave, datos.email)
        session["ultima_reserva"] = codigo
        return redirect(url_for("publico.confirmacion", codigo=codigo))

    # GET: comprobamos que la franja sigue disponible antes de mostrar el formulario
    if not any(duraciones.values()):
        flash("Esa franja ya no está disponible. Elige otra.", "error")
        return redirect(url_for("publico.disponibilidad", fecha=fecha.isoformat()))
    if sv.franja_pasada(fecha, inicio, momento) or fecha > sv.fecha_max(momento):
        flash("Esa franja no está disponible para reservar.", "error")
        return redirect(url_for("publico.disponibilidad"))

    return render_template("reservar.html", valores={}, **contexto)


@bp.get("/reserva/<codigo>")
def confirmacion(codigo):
    db = get_db()
    reserva = sv.obtener_reserva(db, codigo)
    if reserva is None:
        abort(404)
    recien_creada = session.pop("ultima_reserva", None) == reserva["codigo"]
    clave_nueva = session.pop("clave_nueva", None) if recien_creada else None
    partido = sv.detalle_partido(db, reserva, ahora()) if reserva["abierta"] else None
    return render_template("confirmacion.html", r=reserva, recien_creada=recien_creada, partido=partido,
                           clave_nueva=clave_nueva)


@bp.route("/mis-reservas", methods=["GET", "POST"])
def mis_reservas():
    reservas, partidos, jugador, email = None, [], None, ""
    if request.method == "POST":
        db, momento = get_db(), ahora()
        email = sv.normalizar_email(request.form.get("email"))
        if not sv.email_valido(email):
            flash("Escribe un email válido.", "error")
            return render_template("mis_reservas.html", reservas=None, partidos=[], jugador=None, email=email,
                                   NIVELES=sv.NIVELES), 422
        if not identificado(email):
            with intento("clave") as fallo_clave:
                # Mismo mensaje si el email no existe o la clave no es correcta: no revela quién es jugador.
                if not sv.verificar_clave(db, email, request.form.get("clave")):
                    fallo_clave.contar()
                    auditar("clave_incorrecta", pagina="mis_reservas")
                    flash("El email o la clave de jugador no son correctos.", "error")
                    return render_template("mis_reservas.html", reservas=None, partidos=[], jugador=None,
                                           email=email, NIVELES=sv.NIVELES), 401
            recordar_jugador(email)
        reservas = sv.reservas_futuras_por_email(db, email, momento)
        partidos = sv.participaciones_futuras_por_email(db, email, momento)
        jugador = sv.obtener_jugador(db, email, momento)
    return render_template("mis_reservas.html", reservas=reservas, partidos=partidos,
                           jugador=jugador, email=email, NIVELES=sv.NIVELES,
                           identificados=session.get("jugadores", []))


@bp.post("/olvidar")
def olvidar():
    olvidar_jugadores()
    flash("Este navegador ya no recuerda tu clave de jugador.", "ok")
    return redirect(url_for("publico.mis_reservas"))


@bp.route("/cancelar", methods=["GET", "POST"])
def cancelar():
    if request.method == "POST":
        codigo = request.form.get("codigo", "")
        email = sv.normalizar_email(request.form.get("email"))
        with intento("clave") as fallo_clave:
            try:
                r = sv.cancelar_reserva(get_db(), codigo, email, ahora(), clave=request.form.get("clave"),
                                        identificado=identificado(email))
            except sv.ErrorNegocio as exc:
                _fallo_de_identidad(exc, fallo_clave)
                flash(str(exc), "error")
                return render_template("cancelar.html", codigo=codigo, email=email), 422
        auditar("reserva_cancelada", codigo=r["codigo"], email=email, por="jugador")
        flash(f"Reserva {r['codigo']} cancelada. La franja vuelve a estar libre.", "ok")
        return redirect(url_for("publico.disponibilidad", fecha=r["fecha"]))
    return render_template("cancelar.html", codigo=request.args.get("codigo", ""), email="")


# =========================================================================== partidos abiertos

def _nivel_de_la_peticion() -> int | None:
    try:
        nivel = int(request.args.get("nivel", ""))
    except ValueError:
        return None
    return nivel if sv.nivel_por_numero(nivel) else None


@bp.get("/partidos")
def partidos():
    nivel = _nivel_de_la_peticion()
    return render_template("partidos.html", partidos=sv.partidos_abiertos(get_db(), ahora(), nivel),
                           nivel=nivel, NIVELES=sv.NIVELES)


@bp.route("/partidos/<codigo>", methods=["GET", "POST"])
def unirse(codigo):
    db, momento = get_db(), ahora()
    reserva = sv.obtener_reserva(db, codigo)
    if reserva is None or not reserva["abierta"]:
        abort(404)
    if request.method == "POST":
        email = sv.normalizar_email(request.form.get("email"))
        with intento("altas") as alta, intento("clave") as fallo_clave:
            try:
                _, clave = sv.unirse_partido(db, codigo, request.form, momento, identificado(email))
            except sv.ErrorNegocio as exc:
                _fallo_de_identidad(exc, fallo_clave)
                flash(str(exc), "error")
                return render_template("unirse.html", partido=sv.detalle_partido(db, reserva, momento),
                                       valores=request.form), 422
            alta.contar()
        auditar("partido_unirse", codigo=reserva["codigo"], email=email, jugador_nuevo=bool(clave))
        recordar_jugador(email)
        if clave:
            flash(f"Bienvenido/a. Tu clave de jugador es {clave}: guárdala, la necesitarás para consultar, "
                  "cancelar o apuntarte desde otro dispositivo. No se volverá a mostrar.", "clave")
        flash("¡Te has apuntado al partido! Aparece en «Mis reservas» con tu email.", "ok")
        return redirect(url_for("publico.unirse", codigo=reserva["codigo"]))
    return render_template("unirse.html", partido=sv.detalle_partido(db, reserva, momento), valores={})


@bp.post("/partidos/<codigo>/salir")
def salir(codigo):
    email = sv.normalizar_email(request.form.get("email"))
    with intento("clave") as fallo_clave:
        try:
            sv.salir_partido(get_db(), codigo, email, ahora(), clave=request.form.get("clave"),
                             identificado=identificado(email))
        except sv.ErrorNegocio as exc:
            _fallo_de_identidad(exc, fallo_clave)
            flash(str(exc), "error")
            return redirect(url_for("publico.partidos"))
    auditar("partido_salir", codigo=codigo, email=email)
    flash("Has salido del partido. Tu plaza vuelve a estar libre.", "ok")
    return redirect(url_for("publico.partidos"))


# =========================================================================== admin

def _destino_seguro(destino: str | None) -> str:
    if destino and destino.startswith("/") and not destino.startswith("//") and "\\" not in destino:
        return destino
    return url_for("admin.panel")


@admin_bp.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        with intento("login") as fallo:
            if password_correcta(request.form.get("password", "")):
                iniciar_sesion_admin()
                auditar("admin_login")
                flash("Sesión de administrador iniciada.", "ok")
                return redirect(_destino_seguro(request.form.get("siguiente")))
            fallo.contar()
        auditar("admin_login_fallido")
        flash("Contraseña incorrecta.", "error")
        return render_template("admin_login.html", siguiente=request.form.get("siguiente", "")), 401
    return render_template("admin_login.html", siguiente=request.args.get("siguiente", ""))


@admin_bp.post("/logout")
def logout():
    session.pop("es_admin", None)
    session.pop("admin_hasta", None)
    flash("Sesión cerrada.", "ok")
    return redirect(url_for("publico.disponibilidad"))


@admin_bp.get("/")
@admin_requerido
def panel():
    fecha = sv.parsear_fecha(request.args.get("fecha")) or ahora().date()
    busqueda = (request.args.get("q") or "").strip()
    db = get_db()
    semana = sv.ocupacion_semana(db, fecha)
    return render_template(
        "admin.html",
        fecha=fecha,
        anterior=fecha - timedelta(days=1),
        siguiente=fecha + timedelta(days=1),
        semana_anterior=fecha - timedelta(days=7),
        semana_siguiente=fecha + timedelta(days=7),
        busqueda=busqueda,
        resultados=sv.buscar_reservas(db, busqueda) if busqueda else None,
        reservas=sv.reservas_dia(db, fecha),
        stats=sv.estadisticas_dia(db, fecha),
        semana=semana,
        media_semana=round(sum(d["ocupacion"] for d in semana) / len(semana)),
        hoy=ahora().date(),
    )


@admin_bp.get("/exportar.csv")
@admin_requerido
def exportar():
    fecha = sv.parsear_fecha(request.args.get("fecha")) or ahora().date()
    contenido = sv.exportar_csv(sv.reservas_dia(get_db(), fecha))
    auditar("admin_exportar_csv", fecha=fecha.isoformat())
    return Response(
        contenido,
        mimetype="text/csv",
        headers={"Content-Disposition": f'attachment; filename="reservas_{fecha.isoformat()}.csv"'},
    )


@admin_bp.post("/cancelar/<codigo>")
@admin_requerido
def cancelar_admin(codigo):
    try:
        r = sv.cancelar_reserva(get_db(), codigo, None, ahora(), admin=True)
    except sv.ErrorNegocio as exc:
        flash(str(exc), "error")
        return redirect(url_for("admin.panel"))
    auditar("reserva_cancelada", codigo=r["codigo"], email=r["email"], por="admin")
    flash(f"Reserva {r['codigo']} cancelada.", "ok")
    return redirect(url_for("admin.panel", fecha=r["fecha"]))


@admin_bp.get("/jugadores")
@admin_requerido
def jugadores():
    db, momento = get_db(), ahora()
    busqueda = (request.args.get("q") or "").strip()
    return render_template(
        "admin_jugadores.html",
        jugadores=sv.listar_jugadores(db, momento, busqueda or None),
        busqueda=busqueda,
        ajustes=sv.ultimos_ajustes(db),
        NIVELES=sv.NIVELES,
        PUNTOS_POR_HORA=sv.PUNTOS_POR_HORA,
    )


@admin_bp.post("/jugadores/puntos")
@admin_requerido
def ajustar_puntos():
    f = request.form
    try:
        j = sv.ajustar_puntos(get_db(), f.get("email"), f.get("nombre"), f.get("puntos"), f.get("motivo"), ahora())
    except sv.ErrorNegocio as exc:
        flash(str(exc), "error")
    else:
        auditar("admin_puntos", email=j["email"], puntos=f.get("puntos"), alta=bool(j["clave_nueva"]))
        flash(f"{j['nombre']} tiene ahora {j['puntos']} puntos (nivel {j['nivel']['nombre']}).", "ok")
        if j["clave_nueva"]:
            flash(f"Clave de jugador de {j['nombre']}: {j['clave_nueva']}. Entrégasela; no se volverá a mostrar.",
                  "clave")
    return redirect(url_for("admin.jugadores", q=f.get("q") or None))


@admin_bp.post("/jugadores/subir")
@admin_requerido
def subir_nivel():
    try:
        j = sv.subir_nivel(get_db(), request.form.get("email", ""), ahora())
    except sv.ErrorNegocio as exc:
        flash(str(exc), "error")
    else:
        auditar("admin_subir_nivel", email=j["email"], nivel=j["nivel"]["nombre"])
        flash(f"{j['nombre']} sube a nivel {j['nivel']['nombre']} ({j['puntos']} puntos).", "ok")
    return redirect(url_for("admin.jugadores", q=request.form.get("q") or None))


@admin_bp.post("/jugadores/clave")
@admin_requerido
def nueva_clave():
    email = sv.normalizar_email(request.form.get("email"))
    try:
        clave = sv.nueva_clave(get_db(), email)
    except sv.ErrorNegocio as exc:
        flash(str(exc), "error")
    else:
        auditar("admin_nueva_clave", email=email)
        flash(f"Nueva clave de jugador para {email}: {clave}. Entrégasela; la anterior ya no vale "
              "y esta no se volverá a mostrar.", "clave")
    return redirect(url_for("admin.jugadores", q=request.form.get("q") or None))
