"""Lógica de negocio, independiente de Flask para poder probarla.

Está dividida en módulos; este paquete los reúne para poder usar `from reservas import servicios as sv`:
- `comun`: configuración del club (club.toml), errores, tiempo, validación y transacciones.
- `reservas`: disponibilidad, creación, consulta y cancelación de reservas.
- `partidos`: partidos abiertos (apuntarse y salir).
- `jugadores`: claves de jugador, puntos y niveles.
- `informes`: estadísticas de ocupación y CSV.
"""
from .comun import (
    APERTURA,
    CIERRE,
    DIAS_ANTELACION,
    DURACIONES,
    HORAS_MIN_CANCELACION,
    MAX_AJUSTE_PUNTOS,
    MAX_RESERVAS_DIA_POR_EMAIL,
    NIVELES,
    PASO,
    PISTAS,
    PLAZAS_PARTIDO,
    PUNTOS_POR_HORA,
    ConfiguracionError,
    DatosReserva,
    ErrorNegocio,
    IdentidadError,
    JugadorError,
    PartidoError,
    ReservaError,
    cargar_configuracion,
    email_valido,
    fecha_max,
    franja_pasada,
    generar_codigo,
    hhmm,
    inicios,
    lunes_de,
    medias_horas,
    momento_inicio,
    normalizar_email,
    normalizar_texto,
    parsear_fecha,
    texto_busqueda,
    transaccion,
)
from .informes import estadisticas_dia, exportar_csv, ocupacion_semana
from .jugadores import (
    ajustar_puntos,
    comprobar_identidad,
    generar_clave,
    hash_clave,
    listar_jugadores,
    nivel_de,
    nivel_por_numero,
    normalizar_clave,
    nueva_clave,
    obtener_jugador,
    puntos_de,
    registrar_jugador,
    subir_nivel,
    ultimos_ajustes,
    verificar_clave,
)
from .partidos import (
    detalle_partido,
    participaciones_futuras_por_email,
    participantes_de,
    partidos_abiertos,
    salir_partido,
    unirse_partido,
)
from .reservas import (
    buscar_reservas,
    cabe,
    cancelar_reserva,
    crear_reserva,
    insertar_reserva,
    obtener_reserva,
    ocupacion_dia,
    reserva_solapada_del_email,
    reservas_dia,
    reservas_futuras_por_email,
    validar_datos,
)

__all__ = [
    "APERTURA", "CIERRE", "DIAS_ANTELACION", "DURACIONES", "HORAS_MIN_CANCELACION", "MAX_AJUSTE_PUNTOS",
    "MAX_RESERVAS_DIA_POR_EMAIL", "NIVELES", "PASO", "PISTAS", "PLAZAS_PARTIDO", "PUNTOS_POR_HORA",
    "ConfiguracionError", "DatosReserva", "ErrorNegocio", "IdentidadError", "JugadorError", "PartidoError",
    "ReservaError", "cargar_configuracion", "email_valido", "fecha_max", "franja_pasada", "generar_codigo",
    "hhmm", "inicios", "lunes_de", "medias_horas", "momento_inicio", "normalizar_email", "normalizar_texto",
    "parsear_fecha", "texto_busqueda", "transaccion",
    "estadisticas_dia", "exportar_csv", "ocupacion_semana",
    "ajustar_puntos", "comprobar_identidad", "generar_clave", "hash_clave", "listar_jugadores", "nivel_de",
    "nivel_por_numero", "normalizar_clave", "nueva_clave", "obtener_jugador", "puntos_de",
    "registrar_jugador", "subir_nivel", "ultimos_ajustes", "verificar_clave",
    "detalle_partido", "partidos_abiertos", "participaciones_futuras_por_email", "participantes_de",
    "salir_partido", "unirse_partido",
    "buscar_reservas", "cabe", "cancelar_reserva", "crear_reserva", "insertar_reserva", "obtener_reserva",
    "ocupacion_dia", "reserva_solapada_del_email", "reservas_dia", "reservas_futuras_por_email",
    "validar_datos",
]
