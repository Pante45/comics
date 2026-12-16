# Declaración de uso de Inteligencia Artificial

Este taller se desarrolló con apoyo de herramientas de IA. Se utilizaron para aclarar conceptos, proponer y revisar implementaciones, investigar errores y preparar pruebas y documentación. Las sugerencias se integraron al proyecto y se validaron con las pruebas automatizadas y comprobaciones de Django.

## Herramientas utilizadas

- **ChatGPT:** apoyo para resolver dudas y entender decisiones de Django, autenticación, permisos, validación y despliegue; también para organizar el trabajo por funcionalidades.
- **GitHub Copilot en VS Code (Copilot SDK):** asistencia de programación y revisión durante la implementación y modificación de código, pruebas y documentación. La IA ayudó a explorar el proyecto, escribir soluciones acotadas y ejecutar comprobaciones; no reemplaza la revisión del equipo.

## Partes del proyecto con apoyo de IA

El apoyo se utilizó en el flujo de registro e inicio de sesión; el catálogo y las reservas asociadas a cuentas; la validación de RUT y stock; la API pública con filtros; la API privada con JWT y permisos para staff; la configuración por variables de entorno y WhiteNoise; y el comando idempotente para usuarios, grupo y reservas de prueba. También se recibió ayuda para crear y ejecutar pruebas automatizadas y actualizar `README.md`.

Las decisiones, resultados y cambios se contrastaron con el código existente y se verificaron mediante pruebas, `manage.py check` y, cuando correspondía, las comprobaciones de migraciones. El equipo es responsable de revisar y comprender la implementación presentada.

## Nota sobre el traspaso entre repositorios

Al inicio hubo una confusión de repositorio: una parte del trabajo se realizó en un repositorio nuevo (`nibaldoinacap/taller-final-comics-ti3041`) en vez de continuar directamente en el repositorio anterior. Con apoyo de IA, ese avance se trasladó e integró en `Pante45/comics`, conservando la base funcional de Sumativa 3, sus imágenes y la base de datos de desarrollo. Después del traspaso, las funcionalidades se continuaron en commits separados en el repositorio anterior.

## Claude (Claude Code), apoyo en el despliegue

En la etapa final usamos Claude para: revisar qué faltaba según el enunciado, detectar que el usuario de prueba estaba como `clientel` en vez de `cliente1`, guiar el despliegue en PythonAnywhere (entorno virtual, archivos estáticos y de medios, archivo WSGI con variables de entorno y Force HTTPS), diagnosticar el error de despliegue causado por la falta de `comics/__init__.py`, y verificar con un script de pruebas la aplicación publicada (sitio, sesión, comprobantes ajenos, API pública y API privada con JWT). Los comandos y cambios los ejecutamos y revisamos nosotros.
