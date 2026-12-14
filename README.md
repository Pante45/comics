# Tienda de Cómics

Proyecto realizado para la evaluación Sumativa 3 de Programación Back End.

La aplicación fue desarrollada con Django y permite visualizar un catálogo de cómics, buscar por título, filtrar por editorial y realizar reservas.

También cuenta con un panel de administración para gestionar los cómics, editoriales y reservas.

## Nota de continuidad del repositorio

Al inicio hubo una confusión de repositorio: parte del trabajo del taller se implementó en un repositorio nuevo en lugar de continuar directamente en este repositorio anterior. Este traspaso reúne aquí el avance acumulado antes de retomar el historial habitual. Se conserva la base de Sumativa 3, incluida su base de desarrollo SQLite y las imágenes existentes, y se integra el trabajo de cuentas y reservas.

El proyecto ahora incluye registro con correo único, inicio y cierre de sesión, navegación según la sesión, reservas asociadas a la cuenta autenticada, listado de reservas propias y comprobantes que devuelven 404 si los consulta otra cuenta. Las reservas existentes de Sumativa 3 se conservan; al no tener una cuenta asociada, no aparecen en “Mis reservas” ni se pueden consultar mediante el comprobante protegido.

En adelante, cada funcionalidad se continuará en un commit acotado y con la autoría repartida entre `nibaldoinacap` y la cuenta de mi compañero.

La clave de Django se obtiene de `DJANGO_SECRET_KEY`; no se debe guardar una clave real en el repositorio. `DJANGO_DEBUG` es `False` por defecto. En el servidor configura `DJANGO_SECRET_KEY`, `DJANGO_DEBUG=False`, `DJANGO_ALLOWED_HOSTS` (nombres de host separados por comas) y `DJANGO_CSRF_TRUSTED_ORIGINS` (orígenes completos con `https://`, separados por comas). Los valores locales `localhost`, `127.0.0.1`, `http://localhost` y `http://127.0.0.1` se mantienen permitidos.

WhiteNoise sirve los archivos estáticos de Django, incluido el panel de administración, cuando `DEBUG=False`. Antes de desplegar, ejecuta `python manage.py collectstatic --noinput`; Django los recopila en `staticfiles/`.

Para desarrollo local, activa explícitamente el modo de depuración antes de iniciar la aplicación. En PowerShell usa `$env:DJANGO_DEBUG = "True"`; en CMD usa `set DJANGO_DEBUG=True`. El valor predeterminado es seguro (`False`) y requiere `DJANGO_SECRET_KEY`.

Con `DJANGO_DEBUG=True`, carga las cuentas y reservas de demostración con `python manage.py seed_demo_data`. Es idempotente: adopta las reservas antiguas cuyo correo coincide, limpia las huérfanas sin coincidencia devolviendo su stock y completa al menos dos reservas por cliente. Las cuatro cuentas de prueba (`admin`, `tienda`, `clientel` y `cliente2`) usan la contraseña `Inacap.2026`. No ejecutes este comando en producción.

## Integrantes

- Nibaldo Zepeda
- Alexandro Pantelakos

## Tecnologías utilizadas

- Python y Django
- SQLite
- HTML y CSS
- Git y GitHub

## Requisitos para Windows

- Python 3 instalado. La instalación actual fue comprobada con Python 3.14 en macOS; la configuración de ejecución de esta guía está preparada para Windows.
- Git para Windows.
- Conexión a Internet para descargar las dependencias la primera vez.

Verifica las instalaciones desde PowerShell o CMD:

```powershell
python --version
py --version
git --version
pip --version
```

Si `python` no funciona, prueba usar `py` en los comandos siguientes.

## Clonar el proyecto

Desde PowerShell o CMD:

```powershell
git clone https://github.com/Pante45/comics.git
cd comics
```

## Crear y activar el entorno virtual en Windows

PowerShell:

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
```

Si PowerShell bloquea la activación con un error de ejecución de scripts, permite scripts de forma temporal y vuelve a intentarlo:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\.venv\Scripts\Activate.ps1
```

También puedes activar el entorno desde CMD:

```cmd
py -m venv .venv
.venv\Scripts\activate.bat
```

Cuando el entorno esté activo, el nombre `(.venv)` debe aparecer al inicio de la línea de comandos.

## Instalar dependencias y ejecutar la aplicación

Con el entorno virtual activo:

```powershell
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

Abre en el navegador:

```text
http://127.0.0.1:8000/
```

Para detener el servidor presiona `Ctrl+C`. Para salir del entorno virtual:

```powershell
deactivate
```

## Errores frecuentes en Windows

- `ModuleNotFoundError: No module named 'django'`: Django no está instalado o el entorno virtual no está activo.
- `python` no se reconoce: instala Python desde python.org y selecciona **Add Python to PATH**, o usa `py`.
- PowerShell no permite activar el entorno: usa el comando de `Set-ExecutionPolicy` indicado arriba o abre CMD.
- Error al instalar una versión: instala primero una versión compatible de Python y vuelve a crear el entorno virtual:

```powershell
deactivate
Remove-Item -Recurse -Force .venv
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```