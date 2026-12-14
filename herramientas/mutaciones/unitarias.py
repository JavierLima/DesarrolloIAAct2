"""Prueba de mutación de la lógica de negocio (prompt 3).

Uso, desde la raíz del proyecto: `.venv/Scripts/python.exe herramientas/mutaciones/unitarias.py`
Cada mutante es (nombre, archivo dentro de app/reservas/, texto original, texto con el fallo).
"""
from motor import ejecutar

MUTANTES = [
    ("RN5 cancelar a 2 h exactas", "servicios/reservas.py", "if inicio - ahora < timedelta(hours=HORAS_MIN_CANCELACION):", "if inicio - ahora <= timedelta(hours=HORAS_MIN_CANCELACION):"),
    ("RN3 antelación de 14 días", "servicios/reservas.py", "if datos.fecha > fecha_max(ahora):", "if datos.fecha >= fecha_max(ahora):"),
    ("RN4 máximo de 2 por día", "servicios/reservas.py", "if del_dia >= MAX_RESERVAS_DIA_POR_EMAIL:", "if del_dia > MAX_RESERVAS_DIA_POR_EMAIL:"),
    ("RN8 reservas seguidas", "servicios/reservas.py", '"AND inicio < ? AND ? < inicio + duracion "', '"AND inicio <= ? AND ? <= inicio + duracion "'),
    ("RN7 cierre a las 22:00", "servicios/reservas.py", "if datos.inicio + datos.duracion > CIERRE:", "if datos.inicio + datos.duracion > CIERRE + 30:"),
    ("RN2 franja ya empezada", "servicios/comun.py", "return momento_inicio(fecha, inicio) <= ahora", "return momento_inicio(fecha, inicio) < ahora"),
    ("RN9 4 plazas", "servicios/partidos.py", "if apuntados >= PLAZAS_PARTIDO - 1:", "if apuntados >= PLAZAS_PARTIDO:"),
    ("RN10 solo partidos terminados", "servicios/jugadores.py", "(r.fecha = :hoy AND r.inicio + r.duracion <= :minuto))\n       AND (:emails IS NULL OR r.email", "(r.fecha = :hoy AND r.inicio <= :minuto))\n       AND (:emails IS NULL OR r.email"),
    ("RN11 límite de 1000 puntos", "servicios/jugadores.py", "abs(puntos) > MAX_AJUSTE_PUNTOS", "abs(puntos) >= MAX_AJUSTE_PUNTOS"),
    ("RN12 exigir la clave", "servicios/jugadores.py", "    if fila is None or identificado:\n        return", "    if fila is None or identificado or True:\n        return"),
    ("RF10 fórmulas en el CSV", "servicios/informes.py", '("=", "+", "-", "@", "\\t", "\\r")', '("=", "+", "@", "\\t", "\\r")'),
    ("RF9 comodines en la búsqueda", "servicios/comun.py", '.replace("%", "\\\\%")', ''),
]

# Prompt 17: el limitador nuevo de la corrección de FALLO-3 (seguridad.py). Van aparte porque `propiedades.py` reutiliza
# MUTANTES y las propiedades no prueban el limitador.
MUTANTES_LIMITADOR = [
    ("Apartar sin comprobar el máximo", "seguridad.py", "            if len(eventos) >= maximo:\n                return None", "            if False:\n                return None"),
    ("Devolver no libera el hueco", "seguridad.py", "                self._eventos[clave].remove(marca)", "                pass"),
    ("Un error gasta el intento", "seguridad.py", "    try:\n        yield resultado\n    finally:", "    yield resultado\n    if True:"),
]

if __name__ == "__main__":
    ejecutar(MUTANTES + MUTANTES_LIMITADOR, "tests/unitarias")
