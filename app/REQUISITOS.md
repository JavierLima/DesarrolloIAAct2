# Definición del proyecto: «Club Pádel Ribera, sistema de reservas»

## 1. Descripción funcional

Aplicación web para reservar pistas de pádel en un club deportivo ficticio, el **Club Pádel Ribera**.
Los socios consultan la disponibilidad de las pistas en una cuadrícula (pistas × horas), reservan
una franja libre sin registrarse y reciben un **código de reserva** con el que pueden consultarla o
cancelarla. El personal del club tiene un **panel de administración** protegido con contraseña para
ver todas las reservas y anularlas.

## 2. Usuarios

| Rol | Qué puede hacer |
|---|---|
| Socio (anónimo) | Ver la disponibilidad, reservar, consultar sus reservas por email y cancelarlas con su código |
| Administrador | Iniciar sesión, ver todas las reservas filtradas por fecha, cancelar cualquiera y ver estadísticas básicas |

## 3. Requisitos funcionales

| ID | Requisito |
|---|---|
| RF1 | Mostrar la disponibilidad de un día en una cuadrícula de 3 pistas × medias horas (9:00 a 22:00). *(Prompt 3: antes eran franjas de 1 h.)* |
| RF2 | Navegar entre días (anterior / siguiente / selector de fecha) dentro de la ventana de reserva. |
| RF3 | Reservar una franja libre de **60 o 90 minutos** indicando nombre, email y teléfono. *(Prompt 3: añadida la duración de 90 min.)* |
| RF4 | Generar un código de reserva único (p. ej. `PR-7K3D9Q`) y mostrar una página de confirmación. |
| RF5 | Consultar las reservas futuras propias introduciendo el email. *(Prompt 9: y la clave de jugador.)* |
| RF6 | Cancelar una reserva con el email y el código. *(Prompt 9: y la clave de jugador.)* |
| RF7 | Panel de administración con login: listado de reservas por fecha, cancelación y estadísticas (ocupación del día). |
| RF8 | Persistencia de datos en una base de datos local SQLite. |
| RF9 | *(Prompt 3)* Buscador en el panel de administración por nombre o email, en todas las fechas y sin distinguir mayúsculas ni tildes. |
| RF10 | *(Prompt 3)* Exportar las reservas del día a CSV (compatible con Excel en español). |
| RF11 | *(Prompt 3)* Gráfico de ocupación semanal (lunes a domingo) en el panel. |
| RF12 | *(Prompt 3)* Datos de demostración: la app no arranca vacía. |
| RF13 | *(Prompt 5)* **Partidos abiertos:** al reservar se puede marcar que se buscan jugadores. Otras personas se apuntan (hasta 4 jugadores) y pueden salir. |
| RF14 | *(Prompt 5)* **Puntos y niveles por jugador** (identificado por su email): 10 puntos por hora jugada más los ajustes del admin. Hay 4 niveles: Iniciación, Intermedio, Avanzado y Experto. Cada jugador ve su nivel y su progreso en «Mis reservas». |
| RF15 | *(Prompt 5)* Lista de partidos abiertos **filtrable por nivel** (nivel medio de los jugadores apuntados). |
| RF16 | *(Prompt 5)* Página de **Jugadores** en el panel: ranking, búsqueda, asignar puntos (también a jugadores nuevos), subir de nivel con un botón e historial de ajustes. |
| RF17 | *(Prompt 9)* **Clave de jugador:** la primera vez que alguien reserva o se apunta con un email, recibe una clave (`XXXX-XXXX`) que se muestra una sola vez. El navegador la recuerda tras usarla y se puede «olvidar». El admin puede generar una clave nueva si se pierde. |
| RF18 | *(Prompt 9)* Registro de actividad (log) de errores y de las acciones importantes: reservas, cancelaciones, altas en partidos, acciones del admin e intentos fallidos. |

## 4. Reglas de negocio

| ID | Regla |
|---|---|
| RN1 | No se puede reservar una franja que se solape, aunque sea en parte, con otra reserva de la misma pista. También lo impide la base de datos. |
| RN2 | No se puede reservar en el pasado (ni una franja de hoy cuya hora ya ha empezado). |
| RN3 | Solo se puede reservar con un máximo de 14 días de antelación. |
| RN4 | Un mismo email puede tener como máximo 2 reservas el mismo día. |
| RN5 | Una reserva solo se puede cancelar hasta 2 horas antes de su inicio (el administrador no tiene esta limitación). |
| RN6 | El email y el teléfono deben tener un formato válido; el nombre es obligatorio. |
| RN7 | *(Prompt 3)* Ninguna reserva puede terminar después del cierre (22:00): a las 21:00 solo se puede reservar 60 min. |
| RN8 | *(Prompt 4)* Una misma persona (email) no puede tener dos reservas que coincidan en el tiempo, aunque sean en pistas distintas. Las reservas seguidas sí se permiten. *(Prompt 5: también cuentan los partidos a los que se ha apuntado.)* |
| RN9 | *(Prompt 5)* Un partido tiene como máximo 4 jugadores. No se puede apuntar quien reservó la pista ni alguien que ya esté apuntado, ni apuntarse a un partido que ya ha empezado o está cancelado. |
| RN10 | *(Prompt 5)* Solo dan puntos los partidos **terminados y no cancelados**. Se puede salir de un partido hasta 2 h antes de que empiece. |
| RN11 | *(Prompt 5)* Un ajuste manual de puntos va de 1 a 1000 puntos (en positivo o negativo) y nunca puede dejar al jugador con puntos negativos. |
| RN12 | *(Prompt 9)* Con un email que ya es de un jugador, reservar, apuntarse, consultar «Mis reservas», cancelar o salir de un partido exige su clave de jugador (o un navegador que ya la haya usado). Los jugadores anteriores a las claves deben pedirla en el club. |
| RN13 | *(Prompt 9)* Límites por IP: 5 contraseñas de admin fallidas y 10 claves de jugador fallidas cada 15 min, y 20 reservas o altas en partidos por hora. La sesión de admin caduca tras 60 min sin uso. |

## 5. Requisitos no funcionales

- **Tecnología:** Python 3.12, Flask, SQLite (módulo `sqlite3` de la biblioteca estándar) y plantillas Jinja2.
- **Interfaz:** HTML y CSS propios, responsive (usable en móvil) y sin dependencias de CDN.
- **Seguridad:** protección CSRF en los formularios, contraseña de administración configurable por variable de entorno y consultas SQL parametrizadas. *(Prompt 9)* Claves de jugador guardadas como hash, límite de intentos, cabeceras de seguridad (CSP sin scripts en línea, `X-Frame-Options`) y cookies `SameSite=Lax`.
- **Concurrencia** *(prompt 9)*: cada operación de escritura comprueba las reglas y escribe dentro de una transacción `BEGIN IMMEDIATE`; SQLite en modo WAL.
- **Configuración** *(prompt 9)*: pistas, horario, plazos y niveles en `reservas/club.toml`; zona horaria del club (`Europe/Madrid`) independiente de la del servidor.
- **Calidad:** pruebas automáticas con `pytest` sobre las reglas de negocio y las rutas principales, y linter `ruff` *(prompt 9)*.
- **Ejecución:** arranque local con `pip install -r requirements.txt` y `python main.py`; en producción, `python main.py --produccion` (waitress) *(prompt 9)*.

## 6. Fuera de alcance

Pagos online, cuentas de usuario con contraseña (la clave de jugador es una alternativa ligera), envío real de emails (por eso no se verifica que el email sea de quien lo escribe) y reservas recurrentes.
