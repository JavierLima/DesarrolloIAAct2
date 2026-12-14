"""Prueba de mutación de las pruebas basadas en propiedades (prompt 9).

Usa los 12 mutantes de la lógica de negocio (los de `unitarias.py`) y añade 4 propios de lo que comprueban las
propiedades: franjas que no se liberan, plazos de salida, comodines en la búsqueda y robustez ante datos raros.
Algunos de los 12 no tienen por qué detectarse: tratan de reglas que las propiedades no cubren (clave de jugador,
puntos), y para eso están las unitarias.

Uso, desde la raíz del proyecto: `.venv/Scripts/python.exe herramientas/mutaciones/propiedades.py`
"""
from motor import ejecutar
from unitarias import MUTANTES as MUTANTES_LOGICA

MUTANTES = MUTANTES_LOGICA + [
    ("Cancelar no libera las franjas", "servicios/reservas.py", 'db.execute("DELETE FROM ocupaciones WHERE reserva_id = ?", (reserva["id"],))', 'db.execute("SELECT 1")'),
    ("Salir de un partido sin plazo", "servicios/partidos.py", "if inicio - ahora < timedelta(hours=HORAS_MIN_CANCELACION):", "if False:"),
    ("El _ actúa como comodín", "servicios/comun.py", '.replace("_", "\\\\_")', ""),
    ("Un número mal escrito da error 500", "servicios/comun.py", "except (TypeError, ValueError):", "except TypeError:"),
]

if __name__ == "__main__":
    ejecutar(MUTANTES, "tests/propiedades")
