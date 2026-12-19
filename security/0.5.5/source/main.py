import sys
import maintenance
if __name__=="__main__" and len(sys.argv)==2 and sys.argv[1] in ("--uninstall-keep","--uninstall-full"):
    sys.exit(maintenance.uninstall_cli(sys.argv[1]=="--uninstall-full"))
try:
    import prism_bridge
    import prism_profile
except OSError as exc:
    if __name__=="__main__":maintenance.startup_error(exc);sys.exit(1)
    raise
"""PUNCH Launcher desktop server. Localhost only, no telemetry, no stored credentials."""
import json, os, re, secrets, sys, threading, time, webbrowser, urllib.parse, subprocess
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler
from pathlib import Path
from engine import *
import feed
import skins
import device_auth as da

settings=HOME/"settings.json"
try: cfg=validate(read(settings,{}))
except (ValueError,Problem,TypeError):cfg=validate({})
account=None
job={"busy":False,"status":"Listo","progress":0,"error":False,"rev":0}
guard=threading.RLock()
token=secrets.token_hex(32)
heartbeat=time.monotonic()
origin=""
auth_cancel=threading.Event()
profiles=prism_profile.DisplayCache()
exit_requested=threading.Event()
engine_init={"busy":False,"status":"Sin preparar","progress":0,"progress_known":False,"error":False,"rev":0}

def engine_report(message,n=0,total=0):
    engine_init.update(status=message,progress=min(100,max(0,round(100*n/total))) if total else 0,progress_known=bool(total))

def engine_worker():
    try:
        prism_bridge.ensure(engine_report)
        engine_report("Motor listo")
    except Exception as ex:
        engine_init["error"]=True
        engine_report(str(ex) if isinstance(ex,Problem) else "No se pudo preparar el motor. Revisa Internet y reintenta.")
    finally:
        with guard:engine_init.update(busy=False,rev=engine_init["rev"]+1)

def start_engine():
    with guard:
        if engine_init["busy"]:return
        engine_init.update(busy=True,error=False,status="Preparando motor",progress=0,progress_known=False,rev=engine_init["rev"]+1)
        threading.Thread(target=engine_worker,daemon=True).start()


def report(text,n=0,total=0):
    if text: job["status"]=str(text)[:140]
    job["progress"]=min(100,max(0,round(100*n/total))) if total else 0
    job["progress_known"]=bool(total)

def auth():
    global cfg
    prism_bridge.manager(report)
    try:items=prism_profile.display_profiles(prism_bridge.DATA/"accounts.json")
    except (OSError,ValueError):items=[]
    if not items:
        new=validate({**cfg,"provider":"local","premium_name":""});write(settings,new);cfg=new
        raise Problem("No hay una cuenta Microsoft con Minecraft Java registrada. Puedes seguir en offline.")
    selected=next((a["name"] for a in items if a["active"]),items[0]["name"])
    new=validate({**cfg,"provider":"prism","premium_name":selected})
    write(settings,new);cfg=new

def work(action):
    global job,cfg,account
    try:
        if action=="catalog":catalog()
        elif action=="install":
            if cfg["provider"]=="prism":prism_bridge.ensure(report);prism_bridge.prepare(cfg,report)
            else:
                if (prism_instance(cfg)/"punch-shared.json").is_file():prism_bridge.assert_closed()
                install(cfg,report)
        elif action=="play":
            try:
                if cfg["provider"]=="prism":prism_bridge.play(cfg,report)
                else:
                    if (prism_instance(cfg)/"punch-shared.json").is_file():prism_bridge.assert_closed()
                    play(cfg,None,report)
            finally:
                pending=instance(cfg)/"config"/"punch-module-request.json"
                if modern_hud(cfg) and pending.exists():
                    try:
                        selection=read(pending,{}).get("modules",[])
                        new=validate({**cfg,"modules":selection})
                        available=read(instance(cfg)/".punch-compat.json",{})
                        check(all(available.get(k)=="available" for k in new["modules"]),"Módulo no confirmado.")
                        cfg=new;write(settings,cfg)
                    finally:pending.unlink(missing_ok=True)
        elif action=="compat":compatibility(cfg,report)
        elif action=="login":auth()
        elif action=="sync":feed.sync(cfg,report)
        report({"catalog":"Catálogo actualizado","install":"Perfil instalado","play":"Juego cerrado","login":"Cuenta Microsoft guardada. Ya puedes jugar","sync":"Contenido actualizado","compat":"Compatibilidad comprobada"}[action])
    except da.Cancelled as e:
        report(str(e))
    except Exception as e:
        job["error"]=True
        if isinstance(e,PermissionError) or getattr(e,"winerror",None) in (5,740): report("No se pudo acceder a un archivo. Revisa los permisos de Punch; si es necesario, reinícialo como administrador.")
        elif isinstance(e,(ValueError,Problem)): report(str(e))
        else:report(type(e).__name__+" · Revisa Internet, Java o la configuración.")
    finally:
        with guard:
            job.update(busy=False,rev=job["rev"]+1)

def content_worker(stop):
    while not stop.is_set():
        try:feed.sync(cfg.copy(),lambda _:None)
        except Exception:pass
        stop.wait(30)

def profile_worker(stop):
    while not stop.is_set():
        try:profiles.update(prism_bridge.DATA/"accounts.json",cfg.get("premium_name","") if cfg["provider"]=="prism" else "",True)
        except Exception:pass
        stop.wait(2)

def state():
    p=instance(cfg)
    profile_rev,profile=profiles.snapshot()
    if cfg["provider"]!="prism":profile={**profile,"name":"","skin":{}}
    elif cfg["premium_name"] and profile["name"].casefold()!=cfg["premium_name"].casefold():profile={**profile,"name":"","skin":{}}
    files={d:sorted(x.name for x in (p/d).iterdir() if x.is_file() and x.suffix in (".zip",".jar",".disabled")) for d in ("mods","shaderpacks","resourcepacks")}
    return {"cfg":cfg,"account":profile["name"],"profile_rev":profile_rev,"premium_profiles":profile["names"],"premium":cfg["provider"]=="prism","prism_installed":prism_bridge.installed(),"engine_init":engine_init.copy(),"ready":prism_bridge.ready(cfg) if cfg["provider"]=="prism" else ready(cfg),"job":{**job,"engine_active":prism_bridge._quiet_active},"skin":profile["skin"],"compat":read(p/".punch-compat.json",{}),"hud":hud_supported(cfg),
            "versions":read(HOME/"catalog.json",[]),"files":files,"content":feed.load(),"content_rev":feed.revision,"content_status":feed.status,
            "installed":sorted(x.name for x in (HOME/"profiles").iterdir() if (x/".punch.json").exists())}

def action(a,d):
    global cfg,account
    if a=="state":return state()
    if a=="exit":
        check(not job["busy"] and not engine_init["busy"],"Espera a que terminen las tareas antes de cerrar Punch.")
        exit_requested.set();return {"closed":True}
    if a=="prepare_engine":
        start_engine();return state()
    if a=="show_engine":
        prism_bridge.show_progress();return state()
    check(not job["busy"],"Espera a que termine el proceso actual.")
    job["error"]=False
    if a=="save":
        updated=validate({**cfg,**{k:v for k,v in d.items() if k in DEFAULT}})
        if cfg["client"]!=updated["client"]:account=None
        # Account name and tokens are never written; local nickname/preferences are local disk only.
        write(settings,updated);cfg=updated
    elif a=="local":
        updated=validate({**cfg,"name":d.get("name",""),"provider":"local"})
        check(updated["name"],"Introduce tu nombre de jugador.")
        write(settings,updated);cfg=updated;account=None
    elif a=="logout":
        account=None;cfg=validate({**cfg,"provider":"local"});write(settings,cfg);report("Modo offline seleccionado. Tu cuenta guardada sigue disponible.")
    elif a=="premium":
        name=d.get("premium_name","")
        names=profiles.snapshot()[1]["names"]
        check(bool(names) and (not name or name in names),"Agrega primero una cuenta Microsoft válida.")
        cfg=validate({**cfg,"provider":"prism","premium_name":name or profiles.snapshot()[1]["name"] or names[0]});write(settings,cfg);report("Modo premium seleccionado")
    elif a=="open":
        p=instance(cfg)
        options={"game":p,"logs":HOME/"logs","versions":VERS,"mods":p/"mods","shaderpacks":p/"shaderpacks","resourcepacks":p/"resourcepacks"}
        check(d.get("path") in options,"Carpeta desconocida.");open_folder(options[d["path"]])
    elif a=="toggle":toggle_mod(cfg,d["name"])
    elif a in ("catalog","install","play","login","sync","compat"):
        job.update(busy=True,error=False,status="Preparando…",progress=0,progress_known=False)
        threading.Thread(target=work,args=(a,),daemon=True).start()
    else:raise Problem("Acción desconocida.")
    return state()

class Handler(BaseHTTPRequestHandler):
    def log_message(self,*_):pass
    def send(self,data,mime="application/json"):
        if mime=="application/json":data=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(200);self.send_header("Content-Type",mime);self.send_header("Cache-Control","no-store")
        self.send_header("X-Content-Type-Options","nosniff");self.send_header("Content-Length",str(len(data)))
        self.send_header("Content-Security-Policy","default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'")
        self.end_headers();self.wfile.write(data)
    def do_GET(self):
        path=self.path.split("?")[0]
        mapping={"/":"index.html","/app.js":"app.js","/style.css":"style.css","/logo.png":"logo.png","/favicon.ico":"favicon.ico","/skin.svg":"skin.svg"}
        mime={"index.html":"text/html; charset=utf-8","app.js":"text/javascript; charset=utf-8","style.css":"text/css; charset=utf-8","logo.png":"image/png","favicon.ico":"image/x-icon","skin.svg":"image/svg+xml"}
        if path in mapping:
            f=mapping[path];return self.send((APP/"ui"/f).read_bytes(),mime[f])
        if path.startswith("/icons/") and re.fullmatch(r"/icons/[a-z-]+\.svg",path):
            f=APP/"ui"/"icons"/path.split("/")[-1]
            if f.is_file():return self.send(f.read_bytes(),"image/svg+xml")
        if path.startswith("/content/"):
            try:
                f=feed.image(path[9:]);return self.send(f.read_bytes(),"image/png")
            except Exception:return self.send_error(404)
        self.send_error(404)
    def do_POST(self):
        global heartbeat
        if self.headers.get("Origin")!=origin or self.headers.get("X-PUNCH")!=token:return self.send_error(403)
        heartbeat=time.monotonic()
        try:
            if self.path=="/poll":return self.send({**job,"engine_active":prism_bridge._quiet_active,"profile_rev":profiles.snapshot()[0],"engine_init":engine_init.copy(),"content_rev":feed.revision,"content_status":feed.status})
            size=int(self.headers.get("Content-Length","0"))
            check(0<=size<=(268435456 if self.path=="/upload" else 131072),"Archivo demasiado grande.")
            body=self.rfile.read(size)
            with guard:
                if self.path=="/upload":
                    check(not job["busy"],"Espera a que termine el proceso.")
                    folder=self.headers["Folder"];name=urllib.parse.unquote(self.headers["Filename"])
                    if folder=="optifine":import_optifine(cfg,name,body)
                    else:import_zip(cfg,folder,name,body)
                    result=state()
                else:result=action(self.path[1:],json.loads(body))
            return self.send(result)
        except FileExistsError:return self.send({"error":"Ese archivo ya existe."})
        except (Problem,ValueError) as e:return self.send({"error":str(e)})
        except Exception as e:return self.send({"error":"Operación fallida: "+type(e).__name__})

def run():
    global origin
    with ThreadingHTTPServer(("127.0.0.1",0),Handler) as server:
        origin="http://127.0.0.1:"+str(server.server_port); address=origin+"/#"+token
        write(HOME/"window.json",{"address":address})
        if "--test" in sys.argv:print(address,flush=True)
        else:
            for var in ("ProgramFiles(x86)","ProgramFiles","LOCALAPPDATA"):
                edge=Path(os.environ.get(var,""))/"Microsoft/Edge/Application/msedge.exe"
                if edge.is_file():
                    subprocess.Popen([str(edge),"--app="+address,"--window-size=1260,820"]);break
            else:webbrowser.open(address)
        server.timeout=1
        stop=threading.Event()
        if "--test" not in sys.argv:
            threading.Thread(target=content_worker,args=(stop,),daemon=True).start()
            threading.Thread(target=profile_worker,args=(stop,),daemon=True).start()
            if os.name=="nt":start_engine()
        try:
            while not exit_requested.is_set() and (time.monotonic()-heartbeat<180 or job["busy"] or engine_init["busy"]):server.handle_request()
        finally:stop.set()
if __name__=="__main__":
    try:
        with maintenance.instance_lock(HOME):
            try:run()
            finally:(HOME/"window.json").unlink(missing_ok=True)
    except Exception as exc:
        maintenance.startup_error(exc);sys.exit(1)
