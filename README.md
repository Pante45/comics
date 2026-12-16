# Taller final TI3041: Tienda de cómics

Aplicación Django para el taller de Programación Back End. Incluye la base de Sumativa 3, catálogo, cuentas del sitio, reservas, panel de administración y API REST pública y privada con JWT.

## Integrantes

- Nibaldo Zepeda (`nibaldoinacap`)
- Alexandro Pantelakos (`Pante45`)

## Continuidad del repositorio

Al inicio hubo una confusión de repositorio: parte del trabajo se desarrolló en un repositorio nuevo. El avance se trasladó e integró en el repositorio anterior `Pante45/comics`, conservando la base de Sumativa 3, sus imágenes y la base de datos de desarrollo.

## Ejecutar localmente

Requisitos: Python 3, Git y conexión a Internet para instalar las dependencias.

### macOS o Linux

```bash
git clone https://github.com/Pante45/comics.git
cd comics
python3 -m venv .venv
source .venv/bin/activate
export DJANGO_DEBUG=True
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

### Windows PowerShell

```powershell
git clone https://github.com/Pante45/comics.git
cd comics
py -m venv .venv
.\.venv\Scripts\Activate.ps1
$env:DJANGO_DEBUG = "True"
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo_data
python manage.py runserver
```

Abre <http://127.0.0.1:8000/>. Para salir del servidor usa `Ctrl+C`; para salir del entorno virtual ejecuta `deactivate`.

`DJANGO_DEBUG` es `False` por defecto. En desarrollo local se activa explícitamente como se muestra arriba; para producción configura `DJANGO_SECRET_KEY`, `DJANGO_ALLOWED_HOSTS` y `DJANGO_CSRF_TRUSTED_ORIGINS` desde el entorno, y mantén `DJANGO_DEBUG=False`. Los orígenes CSRF deben incluir el esquema, por ejemplo `https://tienda.ejemplo.cl`. No guardes claves reales en el repositorio.

Con `DJANGO_DEBUG=False`, el proyecto activa por defecto el redireccionamiento HTTPS, HSTS por un año y cookies `SESSION_COOKIE_SECURE`/`CSRF_COOKIE_SECURE`. Se pueden ajustar mediante `DJANGO_SECURE_SSL_REDIRECT`, `DJANGO_SECURE_HSTS_SECONDS`, `DJANGO_SECURE_HSTS_INCLUDE_SUBDOMAINS`, `DJANGO_SECURE_HSTS_PRELOAD`, `DJANGO_SESSION_COOKIE_SECURE` y `DJANGO_CSRF_COOKIE_SECURE`. Los valores HSTS de subdominios y preload permanecen desactivados por defecto; habilítalos solo si todos los subdominios están preparados para HTTPS. Si la aplicación está detrás de un proxy inverso confiable que envía `X-Forwarded-Proto: https`, configura `DJANGO_SECURE_PROXY_SSL_HEADER=True` para que Django reconozca HTTPS. No confíes ese encabezado si el proxy no lo controla.

WhiteNoise sirve los archivos estáticos del panel de administración en producción. Antes de desplegar ejecuta `python manage.py collectstatic --noinput`.

El `Procfile` inicia `config.wsgi:application` con Gunicorn y usa el puerto `PORT` proporcionado por la plataforma. Configura TLS/HTTPS en el proxy o plataforma de despliegue y habilita `DJANGO_SECURE_PROXY_SSL_HEADER=True` solo si ese proxy confiable informa `X-Forwarded-Proto`.

## Usuarios de prueba

El comando `python manage.py seed_demo_data` es idempotente y está limitado a `DJANGO_DEBUG=True`. Crea o actualiza estas cuentas:

| Usuario | Uso | Grupo | Contraseña |
|---|---|---|---|
| `admin` | Staff y superusuario | Sin grupo | `Inacap.2026` |
| `tienda` | Staff, no superusuario | `Tienda` | `Inacap.2026` |
| `cliente1` | Cliente, sin permisos de staff | Sin grupo | `Inacap.2026` |
| `cliente2` | Cliente, sin permisos de staff | Sin grupo | `Inacap.2026` |

El comando asocia reservas históricas si el correo coincide, limpia reservas huérfanas sin coincidencia devolviendo el stock y asegura al menos dos reservas por cliente. No lo ejecutes en producción: las credenciales son únicamente para demostración local.

## Pruebas y comprobaciones

Con el entorno virtual activo y `DJANGO_DEBUG=True`:

```bash
python manage.py test comics
python manage.py check
```

## API REST

Base local: `http://127.0.0.1:8000`. Los endpoints de lectura pública no necesitan token. Para las rutas privadas, envía `Authorization: Bearer ACCESS_TOKEN`; el token de acceso dura 30 minutos. Las muestras usan `curl` y JSON.

| Método | Ruta | Token | Ejemplo |
|---|---|---|---|
| `POST` | `/api/token/` | No; requiere usuario y contraseña | `curl -X POST http://127.0.0.1:8000/api/token/ -H 'Content-Type: application/json' -d '{"username":"cliente1","password":"Inacap.2026"}'` |
| `POST` | `/api/token/refresh/` | No; requiere un refresh token | `curl -X POST http://127.0.0.1:8000/api/token/refresh/ -H 'Content-Type: application/json' -d '{"refresh":"REFRESH_TOKEN"}'` |
| `GET` | `/api/editoriales/` | No | `curl http://127.0.0.1:8000/api/editoriales/` |
| `GET` | `/api/comics/` | No | `curl 'http://127.0.0.1:8000/api/comics/?editorial=1&buscar=batman'` |
| `GET` | `/api/comics/{id}/` | No | `curl http://127.0.0.1:8000/api/comics/1/` |
| `GET` | `/api/reservas/` | Sí; JWT | `curl http://127.0.0.1:8000/api/reservas/ -H 'Authorization: Bearer ACCESS_TOKEN'` |
| `GET` | `/api/reservas/{id}/` | Sí; JWT | `curl http://127.0.0.1:8000/api/reservas/1/ -H 'Authorization: Bearer ACCESS_TOKEN'` |
| `POST` | `/api/reservas/` | Sí; JWT | `curl -X POST http://127.0.0.1:8000/api/reservas/ -H 'Authorization: Bearer ACCESS_TOKEN' -H 'Content-Type: application/json' -d '{"comic":1,"rut":"11.111.111-1","cantidad":1}'` |
| `PATCH` | `/api/comics/{id}/` | Sí; JWT de staff | `curl -X PATCH http://127.0.0.1:8000/api/comics/1/ -H 'Authorization: Bearer ACCESS_TOKEN' -H 'Content-Type: application/json' -d '{"precio":"7000","stock":5,"disponible":true}'` |
| `DELETE` | `/api/comics/{id}/` | No | `curl -X DELETE http://127.0.0.1:8000/api/comics/1/` |
| `DELETE` | `/api/reservas/{id}/` | Sí; JWT | `curl -X DELETE http://127.0.0.1:8000/api/reservas/1/ -H 'Authorization: Bearer ACCESS_TOKEN'` |

### Detalles y respuestas

- `GET /api/comics/` solo lista cómics disponibles. Los filtros `editorial` y `buscar` por título se pueden combinar. La respuesta incluye editorial, precio, stock, estado y URL absoluta de portada.
- El detalle de un cómic no disponible o inexistente responde `404`. El staff autenticado también puede consultar cómics no disponibles.
- La lista de reservas contiene solo las del usuario autenticado; consultar el ID de otra cuenta responde `404`.
- Al crear una reserva se envían `comic` (ID), `rut` y `cantidad`. El nombre, correo y dueño se toman de la cuenta del token. Se valida RUT, cantidad de 1 a 3, disponibilidad y stock; fallos responden `400` con detalle y el stock se descuenta al crearla.
- Un token ausente o vencido en rutas privadas responde `401`; un usuario autenticado que no es staff recibe `403` al intentar `PATCH` de un cómic.
- `PATCH` permite cambiar `precio`, `stock` y/o `disponible`. No se permite `PUT`, crear cómics por API ni eliminar cómics o reservas; esos intentos de escritura no soportados responden `405`.
- `POST /api/token/` devuelve `access` y `refresh`. Envía el `refresh` a `/api/token/refresh/` para obtener un nuevo acceso.
- No existe ruta de detalle para editoriales; la API expone su listado.

## URL pública HTTPS

**https://nibaldozepeda.pythonanywhere.com** (PythonAnywhere, con HTTPS). Panel en `/admin/` y APIs bajo `/api/`.

## Reparto del trabajo

Trabajamos en pareja, en sesiones conjuntas y repartiendo tareas.

- **Alexandro Pantelakos (`Pante45`):** en la Sumativa 3, configuración inicial, panel de administración, catálogo con búsqueda y filtro, detalle, plantilla base, formulario de reserva con validación de RUT, control de stock y comprobante. En el taller, variables de entorno, hosts, CSRF y estáticos para producción, usuarios y datos de prueba, y la revisión y orientación de las demás funcionalidades.
- **Nibaldo Zepeda (`nibaldoinacap`):** en la Sumativa 3, modelos y portadas. En el taller, cuentas de usuario y reservas asociadas, API pública y privada con JWT, configuración HTTPS, despliegue en PythonAnywhere y documentación.

Parte del trabajo del taller se programó en sesiones conjuntas desde la cuenta de Nibaldo; esos commits incluyen a Alexandro como coautor (`Co-authored-by`).
