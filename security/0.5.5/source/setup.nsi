Unicode True
Name "Punch Client"
OutFile "dist\Punch-Client-Setup.exe"
InstallDir "$LOCALAPPDATA\Programs\Punch Client"
RequestExecutionLevel user
Icon "aplicacion.ico"
UninstallIcon "aplicacion.ico"
Page directory
Page instfiles
Var CleanMode
UninstPage uninstConfirm
UninstPage instfiles
Section "Punch Client"
  SetShellVarContext current
  SetOutPath "$INSTDIR"
  File "dist\Punch Client.exe"
  CreateDirectory "$SMPROGRAMS\Punch Client"
  CreateShortcut "$DESKTOP\Punch Client.lnk" "$INSTDIR\Punch Client.exe"
  CreateShortcut "$SMPROGRAMS\Punch Client\Punch Client.lnk" "$INSTDIR\Punch Client.exe"
  WriteUninstaller "$INSTDIR\Uninstall.exe"
  CreateShortcut "$SMPROGRAMS\Punch Client\Desinstalar.lnk" "$INSTDIR\Uninstall.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PunchClient" "DisplayName" "Punch Client"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PunchClient" "UninstallString" '"$INSTDIR\Uninstall.exe"'
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PunchClient" "DisplayIcon" "$INSTDIR\Punch Client.exe"
  WriteRegStr HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PunchClient" "DisplayVersion" "0.5.5"
SectionEnd
Section "Uninstall"
  SetShellVarContext current
  StrCpy $CleanMode "--uninstall-keep"
  IfSilent clean_run
  MessageBox MB_YESNOCANCEL|MB_ICONQUESTION "Se eliminan las cuentas de Microsoft guardadas en Punch.$\r$\n$\r$\n¿Eliminar también los mundos, mods, ajustes y descargas locales? Esta opción es irreversible.$\r$\n$\r$\nSí: eliminación completa.$\r$\nNo: conservar los archivos de juego.$\r$\nCancelar: no desinstalar." IDYES clean_all IDNO clean_run IDCANCEL clean_cancel
  clean_all:
    StrCpy $CleanMode "--uninstall-full"
  clean_run:
    ClearErrors
    ExecWait '"$INSTDIR\Punch Client.exe" $CleanMode' $0
    IfErrors clean_failed
    StrCmp $0 "0" clean_ok clean_failed
  clean_failed:
    IfSilent +2
    MessageBox MB_OK|MB_ICONEXCLAMATION "No se pudo limpiar Punch. Cierra Punch, Minecraft y Prism; vuelve a intentar. No se quitarán los accesos directos todavía."
    SetErrorLevel 2
    Abort
  clean_cancel:
    Abort
  clean_ok:
  Delete "$DESKTOP\Punch Client.lnk"
  Delete "$SMPROGRAMS\Punch Client\Punch Client.lnk"
  Delete "$SMPROGRAMS\Punch Client\Desinstalar.lnk"
  RMDir "$SMPROGRAMS\Punch Client"
  Delete "$INSTDIR\Punch Client.exe"
  Delete "$INSTDIR\Uninstall.exe"
  RMDir "$INSTDIR"
  DeleteRegKey HKCU "Software\Microsoft\Windows\CurrentVersion\Uninstall\PunchClient"
SectionEnd
