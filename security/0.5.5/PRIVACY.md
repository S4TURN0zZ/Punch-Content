# Punch Client — Privacidad y transparencia (0.5.5)

Punch es un launcher independiente y no está afiliado con Mojang, Microsoft, OptiFine o Prism Launcher.

- Punch no solicita contraseñas de Microsoft ni tiene un servidor propio de cuentas. El login se realiza mediante el motor oficial Prism; este gestiona y guarda localmente los tokens. Punch lee únicamente los campos de presentación de ese archivo (nombre, perfil y skin) para su interfaz. El estado guardado no prueba que una sesión siga vigente.
- Las preferencias, el nombre offline y las partidas se almacenan en la carpeta local del usuario. Punch no envía tokens ni mundos al canal de noticias.
- Las descargas de versiones, recursos, Java, mods y noticias solicitan información a los servidores de sus distribuidores (Microsoft/Mojang, GitHub, Fabric, Modrinth y otros proveedores elegidos); dichos servicios reciben los datos técnicos normales de una petición de Internet. Consulta sus respectivas políticas. No hay telemetría propia de Punch.
- Prism portable se obtiene del repositorio oficial, verificando su SHA-256 publicado. Las descargas de módulos de Modrinth se verifican con su SHA-512 publicado. OptiFine se descarga en su página oficial y se importa con confirmación del usuario; Punch comprueba la estructura del JAR, no dispone de un hash firmado por OptiFine y no puede certificar la seguridad del archivo.
- El desinstalador elimina los archivos de cuentas locales de Punch, tanto en prism-data como en prism-engine, y sus preferencias. Puedes conservar los mundos y descargas o confirmar la eliminación completa de la carpeta PunchClient. No elimina cuentas de otros launchers, no borra cookies del navegador ni revoca tokens en servidores remotos.
- Punch no requiere permisos de administrador por defecto. Solo ante un error de permisos al iniciar el EXE ofrece reintentar con elevación explícita de Windows. No desactives protecciones de Windows.
- El código puede revisarse y los binarios oficiales compararse con los hashes de cada lanzamiento. Los binarios aún no tienen firma digital. No se ha publicado un análisis independiente de malware de esta versión; una verificación de hashes no es una certificación de seguridad.

Canal de transparencia: https://github.com/S4TURN0zZ/Punch-Content/tree/main/security/0.5.5
