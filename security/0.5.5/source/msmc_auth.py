"""Use MSMC for XSTS and Minecraft profile exchange, after Punch's PKCE flow."""
import json, subprocess, shutil, time, re, os
from engine import APP, Problem
import device_auth as da

def exchange(client, ms, report=lambda _:None, cancel=None):
    report("Verificando Xbox Live")
    status,xbl=da.request('POST',da.XBL,json={'Properties':{'AuthMethod':'RPS','SiteName':'user.auth.xboxlive.com','RpsTicket':'d='+da.valid_token(ms,'access_token')},'RelyingParty':'http://auth.xboxlive.com','TokenType':'JWT'})
    if status!=200:raise Problem(f"Xbox Live rechazó el acceso ({status}).")
    da.valid_token(xbl,'Token')
    path=APP/'auth-node'
    bundled=path/'node.exe'
    node=str(bundled) if os.name=="nt" and bundled.is_file() else shutil.which('node')
    if not node or not (path/'node_modules'/'msmc').is_dir():
        raise Problem("Falta MSMC. Extrae el paquete completo de Punch 0.5.")
    report("Verificando Minecraft Java con MSMC")
    proc=subprocess.Popen([node,str(path/'bridge.cjs')],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,
                          encoding='utf-8',creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    deadline=time.monotonic()+75
    payload=json.dumps({'client':client,'ms':ms,'xbl':xbl})
    try:
        while True:
            if cancel and cancel.is_set():raise da.Cancelled("Inicio de sesión cancelado.")
            if time.monotonic()>deadline:raise Problem("MSMC agotó el tiempo de espera.")
            try:
                output,_=proc.communicate(payload,timeout=.25)
                break
            except subprocess.TimeoutExpired:payload=None
    finally:
        if proc.poll() is None:proc.kill();proc.communicate()
    try:d=json.loads(output)
    except (ValueError,TypeError):raise Problem("MSMC no devolvió una respuesta válida.") from None
    if d.get('error'):
        if d.get('status')==403:raise Problem("Minecraft Services rechazó el acceso (403). Comprueba la autorización de Punch.")
        if d.get('error')=='profile' or d.get('status')==404:raise Problem("No se encontró un perfil de Minecraft Java con acceso al juego.")
        raise Problem("MSMC no pudo verificar la cuenta. Revisa Xbox y Minecraft Java.")
    if not re.fullmatch(r'[A-Za-z0-9_]{3,16}',str(d.get('name',''))) or not re.fullmatch(r'[a-fA-F0-9]{32}',str(d.get('id',''))):
        raise Problem("Perfil Minecraft inválido.")
    da.valid_token(d,'access_token')
    expiry=d.get('expires')
    if not isinstance(expiry,(int,float)) or not 0<expiry/1000-time.time()<86401:raise Problem("Sesión Minecraft inválida.")
    # MSMC may return a fallback profile for Game Pass; verify the actual Java profile.
    status,profile=da.request('GET',da.PROFILE,headers={'Authorization':'Bearer '+d['access_token']})
    if status!=200 or profile.get('id')!=d['id'] or profile.get('name')!=d['name']:
        raise Problem("No se pudo verificar un perfil real de Minecraft Java.")
    out={k:d[k] for k in ('name','id','access_token')}
    out['skins']=profile.get('skins',[])
    out['expires_at']=time.monotonic()+expiry/1000-time.time()
    if da.opaque(ms.get('refresh_token')):out['refresh_token']=ms['refresh_token']
    if re.fullmatch(r'\d{1,25}',str(d.get('xuid',''))):out['xuid']=d['xuid']
    return out

def refresh(client, account, report):
    if account.get('expires_at',0)>time.monotonic()+120:return account
    rt=account.get('refresh_token')
    if not da.opaque(rt):raise Problem("La sesión caducó. Vuelve a iniciar sesión.")
    status,ms=da.request('POST',da.TOKEN,data={'grant_type':'refresh_token','client_id':client,'scope':da.SCOPE,'refresh_token':rt})
    if status!=200:raise da.ms_error(ms)
    out=exchange(client,ms,report)
    if out['id']!=account['id']:raise Problem("La cuenta renovada no coincide.")
    out.setdefault('refresh_token',rt)
    return out
