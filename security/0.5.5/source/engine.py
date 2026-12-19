"""Minecraft install/launch. No telemetry; sessions belong to the running process."""
import hashlib, io, json, os, re, shutil, subprocess, sys, uuid, zipfile, urllib.request
from pathlib import Path
import minecraft_launcher_lib as mc
import modpack as mods

APP = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
HOME = Path(os.getenv("PUNCH_HOME") or (Path(os.getenv("LOCALAPPDATA", Path.home())) / "PunchClient"))
MC = HOME / "minecraft"
VERS = MC / "versions"
CHANNEL = json.loads((APP / "channel.json").read_text("utf-8"))
FAVORITES = ["1.8.9","1.12.2","1.16.5","1.20.1","1.21","1.21.1","1.21.4"]
DEFAULT = {"version":"1.21.1","mode":"fabric","modules":["performance"],"name":"","ram":4,"width":1280,"height":720,
           "preset":"fps","repo":CHANNEL.get("repo",""),"branch":CHANNEL.get("branch","main"),
           "client":CHANNEL.get("client",""),"server":"","provider":"local","premium_name":""}
for folder in (VERS, HOME/"logs"):
    folder.mkdir(parents=True,exist_ok=True)

class Problem(Exception): pass

def check(ok, msg):
    if not ok: raise Problem(msg)

def read(p, default):
    try: return json.loads(p.read_text("utf-8"))
    except (OSError, ValueError): return default

write=mods.write

def validate(raw):
    c={**DEFAULT,**raw}
    mods.safe_id(c["version"])
    if c["version"]=="1.8.9" and c["mode"]=="fabric":c["mode"]="forge"
    if c["mode"]=="forge" and c["version"]!="1.8.9":c["mode"]="fabric"
    if (c["repo"],c["branch"])==("S4TURN0zZ/KO-Client","punch-launcher-beta"):c.update(repo=CHANNEL["repo"],branch=CHANNEL["branch"])
    check(c["provider"] in ("local","prism"),"Modo de cuenta inválido.")
    check(isinstance(c["premium_name"],str) and (not c["premium_name"] or re.fullmatch(r"[A-Za-z0-9_]{3,16}",c["premium_name"])),"Nombre premium inválido.")
    check(c["mode"] in ("classic","fabric","forge"),"Motor desconocido.")
    check(isinstance(c["modules"],list) and len(c["modules"])<=len(mods.MODULES) and all(k in mods.MODULES for k in c["modules"]),"Módulos inválidos.")
    c["modules"]=sorted(set(c["modules"])) if c["mode"]=="fabric" else []
    check(isinstance(c["name"],str) and (not c["name"] or re.fullmatch(r"[A-Za-z0-9_]{3,16}",c["name"])),"Nombre de 3–16 letras, números o guion bajo.")
    for k,lo,hi in [("ram",1,32),("width",640,7680),("height",480,4320)]:
        check(type(c[k]) is int and lo<=c[k]<=hi,"RAM o resolución inválida.")
    check(c["preset"] in ("fps","balanced","quality","unchanged"),"Preajuste inválido.")
    check(isinstance(c["repo"],str) and (not c["repo"] or re.fullmatch(r"[\w-]+/[\w.-]+",c["repo"])),"Repositorio inválido.")
    check(isinstance(c["branch"],str) and re.fullmatch(r"[A-Za-z0-9_.-]+",c["branch"]),"Rama inválida.")
    check(isinstance(c["client"],str) and (not c["client"] or re.fullmatch(r"[0-9a-fA-F]{8}(-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}",c["client"])),"Client ID inválido.")
    check(isinstance(c["server"],str) and (not c["server"] or re.fullmatch(r"[A-Za-z0-9.-]+(:[0-9]{1,5})?",c["server"])),"Dirección de servidor inválida.")
    if CHANNEL.get("client"):c["client"]=CHANNEL["client"]
    return {k:c[k] for k in DEFAULT}

def prism_instance(c):
    return HOME/"prism-data"/"instances"/(mods.profile_id(c["version"],c["mode"])+"-shared")

def instance(c):
    original=HOME/"profiles"/mods.profile_id(c["version"],c["mode"])
    shared=prism_instance(c)
    p=shared/".minecraft" if read(shared/"punch-shared.json",{}).get("schema")==1 and (shared/".minecraft").is_dir() else original
    for d in ("mods","shaderpacks","resourcepacks","config"):
        (p/d).mkdir(parents=True,exist_ok=True)
    return p

def meta(v):
    return VERS/v/(v+".json")

def catalog():
    values=mods.catalog()
    write(HOME/"catalog.json",values)
    return values

def record(c):
    return read(instance(c)/".punch.json",{})

def modern_hud(c):return c["version"]=="1.21.1" and c["mode"]=="fabric"
def legacy_hud(c):return c["version"]=="1.8.9" and c["mode"]=="forge"
def hud_supported(c):return modern_hud(c) or legacy_hud(c)
def hud_revision(c):return "0.4.0" if legacy_hud(c) else "0.3.0"

def hud_jar(c):return instance(c)/"mods"/("punch-hud-"+c["version"]+".jar")

def compatibility(c,report):
    from concurrent.futures import ThreadPoolExecutor
    if c["mode"]!="fabric":return {}
    def one(item):
        key,(_,projects)=item
        try:
            ok=all(any(r.get("version_type")=="release" for r in mods.project_versions(p,c["version"],"fabric")) for p in projects)
            return key, "available" if ok else "unavailable"
        except Exception:return key,"unknown"
    report("Comprobando módulos de la versión")
    with ThreadPoolExecutor(max_workers=4) as ex:result=dict(ex.map(one,mods.MODULES.items()))
    write(instance(c)/".punch-compat.json",result)
    return result

def ready(c):
    r=record(c); v=r.get("launch","")
    return bool((not hud_supported(c) or (hud_jar(c).is_file() and r.get("hud")==hud_revision(c))) and v and r.get("modules")==c["modules"] and meta(v).is_file() and (VERS/c["version"]/(c["version"]+".jar")).is_file())

def callbacks(report):
    maximum=[0]
    return {"setStatus": lambda x: report({"Download Libraries":"Bibliotecas","Download Assets":"Recursos de Minecraft","Install java runtime":"Instalando Java"}.get(x,x)),
            "setMax":lambda n:maximum.__setitem__(0,n),"setProgress":lambda n:report(None,n,maximum[0])}

FORGE_LEGACY="1.8.9-11.15.1.1902-1.8.9"
FORGE_SHA256="98da3892df2cead89a42e530250353d10bb0615fb0f2ff8b7f3c25781f9cf23d"
def forge_asset(url,limit=100*1024*1024):
    req=urllib.request.Request(url,headers={"User-Agent":"Mozilla/5.0 (compatible; PunchClient/0.4.0)"})
    with urllib.request.urlopen(req,timeout=60) as r:
        check(urllib.parse.urlsplit(r.geturl()).scheme=="https","Descarga insegura.")
        data=r.read(limit+1)
    check(len(data)<=limit,"Biblioteca demasiado grande.")
    return data
def install_legacy_forge(c,report,callback):
    report("Instalando Forge 1.8.9 · #1902")
    ver=FORGE_LEGACY
    url=f"https://maven.minecraftforge.net/net/minecraftforge/forge/{ver}/forge-{ver}-installer.jar"
    data=forge_asset(url,16*1024*1024)
    check(hashlib.sha256(data).hexdigest()==FORGE_SHA256,"El instalador de Forge no coincide con el hash verificado.")
    launch=mods.profile_id("1.8.9","forge")
    with zipfile.ZipFile(io.BytesIO(data)) as z:
        profile=json.loads(z.read("install_profile.json"))["versionInfo"]
        check(profile["inheritsFrom"]=="1.8.9","Perfil Forge incorrecto.")
        lib=MC/"libraries"/"net"/"minecraftforge"/"forge"/ver/("forge-"+ver+".jar")
        lib.parent.mkdir(parents=True,exist_ok=True);lib.write_bytes(z.read("forge-"+ver+"-universal.jar"))
    profile["id"]=launch
    # Use the base game's Java 8 runtime and avoid server-only libraries.
    profile["libraries"]=[x for x in profile["libraries"] if x.get("clientreq") is not False]
    for x in profile["libraries"]:
        group,artifact,version=x["name"].split(":")
        rel="/".join([group.replace(".","/"),artifact,version,f"{artifact}-{version}.jar"])
        dest=MC/"libraries"/rel
        if dest.is_file():continue
        report("Descargando "+artifact)
        primary=x.get("url","https://libraries.minecraft.net/").rstrip("/")+"/"+rel
        try:blob=forge_asset(primary)
        except Exception:blob=forge_asset("https://repo.maven.apache.org/maven2/"+rel)
        if x.get("checksums"):check(hashlib.sha1(blob).hexdigest() in x["checksums"],"Hash de biblioteca incorrecto: "+artifact)
        check(zipfile.is_zipfile(io.BytesIO(blob)),"Biblioteca JAR inválida: "+artifact)
        dest.parent.mkdir(parents=True,exist_ok=True);tmp=dest.with_suffix(".part");tmp.write_bytes(blob);tmp.replace(dest)
    write(meta(launch),profile)
    mc.install.install_minecraft_version(launch,str(MC),callback=callback)
    src=APP/"bundled"/"punch-hud-1.8.9.jar"
    check(src.is_file(),"Falta el HUD Legacy incluido.")
    shutil.copy2(src,hud_jar(c))
    return launch

def import_optifine(c,name,data):
    check(legacy_hud(c),"Selecciona Minecraft 1.8.9 con Forge.")
    check(name=="OptiFine_1.8.9_HD_U_M5.jar","Descarga OptiFine 1.8.9 HD U M5 desde el sitio oficial.")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            check("optifine/OptiFineForgeTweaker.class" in z.namelist() or "optifine/OptiFineTweaker.class" in z.namelist(),"El archivo no tiene la estructura de OptiFine.")
    except zipfile.BadZipFile:raise Problem("JAR de OptiFine dañado.")
    target=instance(c)/"mods"/name
    check(not target.with_name(name+".disabled").exists(),"OptiFine ya está instalado pero desactivado; actívalo desde Mods.")
    with target.open("xb") as f:f.write(data)

def install(c,report):
    base=c["version"]; game=instance(c)
    report("Comprobando versión de Minecraft")
    values=read(HOME/"catalog.json",[])
    if base not in values: values=catalog()
    check(base in values,"Versión no disponible en el catálogo oficial.")
    callback=callbacks(report)
    mc.install.install_minecraft_version(base,str(MC),callback=callback)
    launch=base
    if c["mode"]=="forge":
        launch=install_legacy_forge(c,report,callback)
    elif c["mode"]=="fabric":
        report("Consultando capa de compatibilidad")
        launch=mods.profile_id(base,"fabric")
        profile=mods.fabric_profile(base,launch)
        write(meta(launch),profile)
        mc.install.install_minecraft_version(launch,str(MC),callback=callback)
        projects=[p for key in c["modules"] for p in mods.MODULES[key][1]]
        if modern_hud(c):projects.append("fabric-api")
        wanted=mods.resolve_mods(base,"fabric",projects,report) if projects else {}
        mods.sync_mods(game,wanted,report)
        if modern_hud(c):
            src=APP/"bundled"/"punch-hud-1.21.1.jar"
            check(src.is_file(),"Falta el módulo HUD incluido; reinstala Punch.")
            tmp=hud_jar(c).with_suffix(".tmp");shutil.copy2(src,tmp);tmp.replace(hud_jar(c))
            compatibility(c,report)
    else:
        mods.sync_mods(game,{},report)
    mods.options(game,c["preset"],base)
    write(game/".punch.json",{"launch":launch,"modules":c["modules"],"version":base,"mode":c["mode"],"hud":hud_revision(c) if hud_supported(c) else ""})

def java_command(c,account):
    check(ready(c),"Instala o repara el perfil primero.")
    check(account or c["name"],"Elige un nombre local o inicia sesión Microsoft.")
    name=account["name"] if account else c["name"]
    uid=account["id"] if account else uuid.UUID(bytes=hashlib.md5(("OfflinePlayer:"+name).encode()).digest(),version=3).hex
    token=account["access_token"] if account else "0"
    options={"username":name,"uuid":uid,"token":token,"gameDirectory":str(instance(c)), "launcherName":"PUNCH",
             "launcherVersion":"0.5.5","enableLoggingConfig":True,"customResolution":True,"resolutionWidth":str(c["width"]),"resolutionHeight":str(c["height"]),
             "jvmArguments":["-Xms512M",f"-Xmx{c['ram']}G"]}
    if account:
        options["clientId"]=c["client"]
    cmd=mc.command.get_minecraft_command(record(c)["launch"],str(MC),options)
    if "--userType" in cmd: cmd[cmd.index("--userType")+1]="msa" if account else "legacy"
    for i,s in enumerate(cmd):
        cmd[i]=s.replace("${clientid}",c["client"]).replace("${auth_xuid}",account.get("xuid","0") if account else "0")
    return cmd

def play(c,account,report):
    check(account or c["name"],"Abre Cuenta para seleccionar un nombre local o entrar con Microsoft.")
    if not ready(c): install(c,report)
    mods.options(instance(c),c["preset"],c["version"])
    if modern_hud(c):
        compatibility_state=read(instance(c)/".punch-compat.json",{})
        write(instance(c)/"config"/"punch-modules.json",{"modules":c["modules"],"available":[k for k,v in compatibility_state.items() if v=="available"]})
        (instance(c)/"config"/"punch-module-request.json").unlink(missing_ok=True)
    cmd=java_command(c,account)
    check(shutil.which(cmd[0]),"Java no disponible. Repara el perfil o instala el Java adecuado.")
    report("Minecraft en ejecución")
    # No command or account token is logged by the launcher. Game logs may contain user/chat information.
    with (HOME/"logs"/"juego.log").open("wb") as f:
        result=subprocess.run(cmd,cwd=instance(c),stdout=f,stderr=f,stdin=subprocess.DEVNULL,creationflags=getattr(subprocess,"CREATE_NO_WINDOW",0))
    check(result.returncode==0,"Minecraft se cerró con un error. Consulta los registros locales.")

def import_zip(c,folder,name,data):
    check(folder in ("resourcepacks","shaderpacks") and re.fullmatch(r"[\w .()+\[\]-]{1,130}\.zip",name,re.I) and not name.startswith("."),"ZIP o destino inválido.")
    try:
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            names=z.namelist()
            check("pack.mcmeta" in names if folder=="resourcepacks" else any(n.startswith("shaders/") for n in names),"Estructura del ZIP incorrecta.")
    except zipfile.BadZipFile: raise Problem("ZIP dañado.")
    with (instance(c)/folder/name).open("xb") as f:f.write(data)

def toggle_mod(c,name):
    check(c["mode"] in ("fabric","forge"),"Los JAR necesitan un cargador compatible.")
    check(re.fullmatch(r"[A-Za-z0-9_.+() -]+\.(jar|disabled)",name) and not name.startswith("."),"Nombre inválido.")
    folder=instance(c)/"mods"
    path=folder/name
    # Managed jars must be toggled using module settings, not renamed manually.
    ledger=read(instance(c)/".punch-mods.json",{})
    original=name[:-9] if name.endswith(".disabled") else name
    check(not original.startswith("punch-hud-"),"El HUD integrado se gestiona desde el panel dentro del juego.")
    check(original not in ledger,"Desactiva este mod desde su módulo para gestionar dependencias.")
    other=folder/(original if name.endswith(".disabled") else name+".disabled")
    check(path.is_file() and not other.exists(),"Archivo no disponible.")
    path.rename(other)

def open_folder(path):
    path.mkdir(parents=True,exist_ok=True)
    if os.name=="nt":os.startfile(str(path))
    else:subprocess.Popen(["open" if sys.platform=="darwin" else "xdg-open",str(path)])
