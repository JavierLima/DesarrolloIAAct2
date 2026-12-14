"""Prueba de mutación de la interfaz: JavaScript, CSP, accesibilidad y diseño móvil (prompt 5).

Uso, desde la raíz del proyecto: `.venv/Scripts/python.exe herramientas/mutaciones/interfaz.py`
Cada mutante es (nombre, archivo dentro de app/reservas/, texto original, texto con el fallo).
"""
from motor import ejecutar

MUTANTES = [
    ("No pide confirmación al cancelar", "static/app.js", "if (mensaje && !window.confirm(mensaje)) {", "if (false) {"),
    ("El calendario ya no cambia de día", "static/app.js", 'if (evento.target.hasAttribute("data-autoenviar")) {', "if (false) {"),
    ("Script en línea (lo bloquea la CSP)", "templates/base.html", "</body>", "<script>console.log(1)</script></body>"),
    ("Error de JavaScript", "static/app.js", "// Comportamiento", "noExiste();\n// Comportamiento"),
    ("Campo del panel sin etiqueta", "templates/admin.html", 'data-autoenviar aria-label="Fecha"', "data-autoenviar"),
    ("La cuadrícula no se adapta al móvil", "static/estilo.css", ".tabla-scroll {", ".tabla-scroll { min-width: 900px;"),
]

if __name__ == "__main__":
    ejecutar(MUTANTES, "tests/interfaz")
