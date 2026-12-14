"""Prueba de mutación de la capa web: rutas, seguridad, plantillas, demo y migraciones (prompt 4).

Uso, desde la raíz del proyecto: `.venv/Scripts/python.exe herramientas/mutaciones/integracion.py`
Cada mutante es (nombre, archivo dentro de app/reservas/, texto original, texto con el fallo).
"""
from motor import ejecutar

MUTANTES = [
    ("CSRF desactivado", "seguridad.py", "if not esperado or not hmac.compare_digest(enviado, esperado):", "if False:"),
    ("Sin cabecera X-Frame-Options", "seguridad.py", 'respuesta.headers.setdefault("X-Frame-Options", "DENY")', 'respuesta.headers.setdefault("X-Frame", "DENY")'),
    ("Redirección abierta tras login", "routes.py", 'not destino.startswith("//") and ', ""),
    ("La sesión de admin no caduca", "seguridad.py", 'session.get("admin_hasta", 0) < time.time()', 'session.get("admin_hasta", 0) < 0'),
    ("Sin límite de logins fallidos", "routes.py", '            fallo.contar()\n', "\n"),
    ("Mis reservas sin clave", "routes.py", "        if not identificado(email):", "        if False:"),
    ("Nombre sin escapar (XSS)", "templates/confirmacion.html", "<dd>{{ r.nombre }}</dd>", "<dd>{{ r.nombre | safe }}</dd>"),
    ("La clave se muestra más de una vez", "routes.py", 'session.pop("clave_nueva", None)', 'session.get("clave_nueva")'),
    ("Cancelar como admin sin login", "routes.py", "@admin_requerido\ndef cancelar_admin", "def cancelar_admin"),
    ("Olvidar no olvida", "seguridad.py", '    session.pop("jugadores", None)', "    pass"),
    ("Regenerar la demo borra reservas reales", "demo.py", "DELETE FROM reservas WHERE email LIKE ?", "DELETE FROM reservas WHERE email LIKE ? OR 1"),
    ("Migración v1 mal convertida", "db.py", "hora * 60", "hora * 30"),
    # Prompt 17: arranque en producción (app/main.py, fuera de reservas/)
    ("Producción con la contraseña por defecto", "../main.py", 'if app.config["PASSWORD_POR_DEFECTO"]:', "if False:"),
]

if __name__ == "__main__":
    ejecutar(MUTANTES, "tests/integracion")
