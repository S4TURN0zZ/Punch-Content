# Punch Client 0.5.5 — Transparencia

Código fuente del launcher, scripts de construcción, pruebas y HUD: [source](source/). Los recursos binarios (iconos, PNG y JAR) se incluyen en el ZIP de fuentes de la distribución. El repositorio privado completo no se publica.

[Privacidad](PRIVACY.md) · [Huella de compilación](release.json)

La comprobación de SHA-256 acredita integridad, no ausencia de malware. No hay un resultado antivirus independiente publicado ni una firma digital para esta versión.

Motor: [Prism Launcher oficial](https://github.com/PrismLauncher/PrismLauncher). OptiFine se obtiene desde su página oficial. No se redistribuyen archivos del juego.


## Instalación y avisos de Windows

Punch está diseñado para instalarse y ejecutarse con una cuenta de usuario normal. No hace falta desactivar el antivirus, Smart App Control ni otras protecciones de Windows.

1. Descarga únicamente la versión oficial de Punch.
2. Consulta [las huellas SHA-256 de la versión](release.json). Puedes comprobar un archivo en PowerShell con `Get-FileHash -Algorithm SHA256 "C:\ruta\al\archivo.exe"` y comparar el resultado con el nombre de archivo correspondiente.
3. Si coinciden las huellas, tienes una comprobación de integridad. Analiza el archivo con las herramientas de seguridad de tu equipo antes de instalarlo.
4. Abre el instalador normalmente. Si aparece un error de permisos, consulta al equipo de Punch y verifica el motivo antes de considerar elevar los permisos.
5. Si Windows bloquea el ejecutable mediante Control Inteligente de Aplicaciones, informa al equipo y no desactives esa protección para ejecutar el archivo.

### ¿Por qué aparece un aviso de administrador?

En esta beta, el ejecutable puede ofrecer un reintento con permisos elevados ante ciertos errores de acceso. La elevación da al programa más acceso al sistema; que el código sea público no convierte esa operación en inocua. No se requiere elevar el launcher para jugar normalmente.

### ¿Por qué Windows puede bloquear esta versión?

Los binarios de 0.5.5 no están firmados digitalmente. El Control Inteligente de Aplicaciones puede impedir la ejecución de software cuya confianza no ha podido determinar. Ejecutar como administrador no garantiza resolver este bloqueo. La firma de código de confianza y la evaluación independiente siguen siendo tareas pendientes.

- [Información oficial de Microsoft sobre Control Inteligente de Aplicaciones](https://support.microsoft.com/es-es/windows/security/threat-malware-protection/smart-app-control-frequently-asked-questions)
- [Información oficial sobre Control de cuentas de usuario](https://support.microsoft.com/es-es/windows/security/user-account-control-settings)

## Tutoriales de instalación

Los videos de instalación oficiales se podrán añadir aquí cuando estén publicados. Deben mostrar la descarga, la comprobación de integridad, la instalación normal, la selección de cuenta y la desinstalación. No deben recomendar ignorar advertencias de seguridad ni desactivar las protecciones de Windows.
