"""Punto de entrada de Club Pádel Ribera.

Uso:
    python main.py                 servidor de desarrollo de Flask en http://127.0.0.1:5000
    python main.py --produccion    servidor waitress (varios hilos), para publicar la app

En producción hay que definir ADMIN_PASSWORD (la app no arranca con la contraseña por defecto). Si se
publica con HTTPS, define también COOKIE_SEGURA=1.
"""
import os
import sys

from reservas import create_app

app = create_app()


def main() -> None:
    puerto = int(os.environ.get("PORT", 5000))
    if "--produccion" in sys.argv:
        if app.config["PASSWORD_POR_DEFECTO"]:
            sys.exit("Error: define la variable de entorno ADMIN_PASSWORD antes de arrancar en producción.")
        from waitress import serve

        anfitrion = os.environ.get("HOST", "127.0.0.1")
        print(f"Sirviendo en http://{anfitrion}:{puerto} con waitress")
        # connection_limit: waitress acepta 100 conexiones por defecto; con más usuarios, los que no caben esperan sin
        # respuesta. Con 1000, la prueba de estrés aguanta 300 usuarios simultáneos (docs/04, prompt 13).
        serve(app, host=anfitrion, port=puerto, threads=8, connection_limit=1000)
    else:
        app.run(debug=os.environ.get("FLASK_DEBUG") == "1", port=puerto)


if __name__ == "__main__":
    main()
