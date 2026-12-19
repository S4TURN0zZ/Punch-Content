"""Windows startup and uninstall helpers. Never touch external Minecraft/Prism installations."""
import contextlib
import ctypes
import hashlib
import json
import os
import shutil
import socket
import stat
import subprocess
import sys
from pathlib import Path
from urllib.parse import urlsplit

class MaintenanceError(Exception): pass

def local_root():
    base=os.environ.get("LOCALAPPDATA")
    if not base: raise MaintenanceError("No se encontró la carpeta local de Windows.")
    return Path(base)/"PunchClient"

def is_reparse(path):
    try:
        info=path.lstat()
        return stat.S_ISLNK(info.st_mode) or bool(getattr(info,"st_file_attributes",0)&0x400)
    except FileNotFoundError:return False

@contextlib.contextmanager
def instance_lock(root):
    if os.name!="nt":
        yield
        return
    from ctypes import wintypes
    kernel=ctypes.WinDLL("kernel32",use_last_error=True)
    kernel.CreateMutexW.argtypes=[ctypes.c_void_p,wintypes.BOOL,wintypes.LPCWSTR]
    kernel.CreateMutexW.restype=wintypes.HANDLE
    kernel.CloseHandle.argtypes=[wintypes.HANDLE]
    key=hashlib.sha256(str(root.absolute()).casefold().encode()).hexdigest()[:24]
    handle=kernel.CreateMutexW(None,False,"Local\\PunchClient-"+key)
    if not handle:raise OSError(ctypes.get_last_error(),"No se pudo iniciar Punch.")
    try:
        if ctypes.get_last_error()==183:raise MaintenanceError("Punch ya está abierto. Cierra la aplicación y vuelve a intentarlo.")
        yield
    finally:kernel.CloseHandle(handle)

def live_window(root):
    try:
        obj=json.loads((root/"window.json").read_text("utf-8"))
        url=urlsplit(obj["address"])
        if url.scheme!="http" or url.hostname!="127.0.0.1" or not url.port:return False
        with socket.create_connection(("127.0.0.1",url.port),timeout=.4):return True
    except (OSError,ValueError,KeyError,TypeError):return False

def check_processes():
    if os.name!="nt":return
    system=Path(os.environ.get("SystemRoot",r"C:\Windows"))/"System32"/"tasklist.exe"
    p=subprocess.run([str(system),"/FO","CSV","/NH"],capture_output=True,text=True,errors="replace",timeout=15,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    if p.returncode!=0:raise MaintenanceError("No se pudieron comprobar los procesos abiertos.")
    import csv
    names={row[0].casefold() for row in csv.reader(p.stdout.splitlines()) if row}
    if names & {"prismlauncher.exe","javaw.exe","java.exe"}:raise MaintenanceError("Cierra Minecraft y Prism antes de desinstalar.")

def remove_owned(path):
    # Never traverse a junction or symlink at the deletion root.
    if is_reparse(path):raise MaintenanceError("Se encontró una carpeta vinculada. No se eliminó para proteger tus archivos.")
    if path.is_dir():shutil.rmtree(path)
    else:path.unlink(missing_ok=True)

def cleanup(root,full=False):
    if is_reparse(root):raise MaintenanceError("La carpeta de Punch es un vínculo. No se eliminará.")
    if not root.exists():return
    if full:
        remove_owned(root)
        return
    # Prism uses an isolated data directory. Delete all its root-level account
    # files, including backup/temp variations, without reading their contents.
    for folder in (root/"prism-data",root/"prism-engine"):
        if is_reparse(folder):raise MaintenanceError("La carpeta de cuentas es un vínculo.")
        if folder.is_dir():
            for file in folder.iterdir():
                if file.name.casefold().startswith(("accounts.json","accounts-","accounts.","accountlist")):
                    remove_owned(file)
    # Remove launcher settings and session marker; keep game files and worlds.
    for name in ("settings.json","window.json"):
        remove_owned(root/name)

def uninstall_cli(full):
    try:
        root=local_root()
        with instance_lock(root):
            if live_window(root):raise MaintenanceError("Cierra Punch antes de desinstalar.")
            check_processes()
            cleanup(root,full)
        return 0
    except Exception:return 2

def startup_error(exc):
    title="Punch Client"
    permission=isinstance(exc,PermissionError) or getattr(exc,"winerror",None) in (5,740)
    if isinstance(exc,MaintenanceError):message=str(exc)
    elif permission:message="Punch no tiene permiso para abrir sus archivos. Comprueba los permisos de tu carpeta de usuario. Si confías en esta instalación, puedes intentar abrirla como administrador."
    else:message="No pudimos iniciar Punch Client. Vuelve a abrir la aplicación o reinstala la versión oficial. ("+type(exc).__name__+")"
    if os.name!="nt":
        print(message,file=sys.stderr);return
    # Native Windows dialog; elevation only after explicit confirmation.
    can_elevate=permission and not ctypes.windll.shell32.IsUserAnAdmin() and getattr(sys,"frozen",False)
    flags=0x30|(0x4 if can_elevate else 0)
    if can_elevate:message+="\n\n¿Reintentar como administrador?"
    result=ctypes.windll.user32.MessageBoxW(None,message,title,flags)
    if can_elevate and result==6:
        ctypes.windll.shell32.ShellExecuteW(None,"runas",sys.executable,None,None,1)
