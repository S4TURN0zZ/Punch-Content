"""Microsoft device authorization for Punch's own public client. All secrets stay in memory."""
from dataclasses import dataclass
import re
import time
from urllib.parse import urlsplit
import requests
from engine import Problem

ROOT='https://login.microsoftonline.com/consumers/oauth2/v2.0/'
DEVICE=ROOT+'devicecode'
TOKEN=ROOT+'token'
SCOPE='XboxLive.signin offline_access'
XBL='https://user.auth.xboxlive.com/user/authenticate'
XSTS='https://xsts.auth.xboxlive.com/xsts/authorize'
MC='https://api.minecraftservices.com/authentication/login_with_xbox'
PROFILE='https://api.minecraftservices.com/minecraft/profile'

class Cancelled(Problem): pass

@dataclass(frozen=True, repr=False)
class Device:
    device_code: str
    user_code: str
    verification_uri: str
    deadline: float
    expires_at: float
    interval: int
    def public(self):
        return {'phase':'waiting','code':self.user_code,'url':self.verification_uri,'expires_at':self.expires_at}


def request(method,url,**kwargs):
    # Refuse redirects: tokens and authorization codes go only to fixed official endpoints.
    try:
        r=requests.request(method,url,timeout=(8,20),allow_redirects=False,headers={'Accept':'application/json','User-Agent':'PunchClient/0.5.0',**kwargs.pop('headers',{})},**kwargs)
    except requests.RequestException:
        raise Problem('No se pudo contactar con Microsoft o Minecraft. Comprueba Internet.') from None
    try: data=r.json()
    except ValueError:
        if r.status_code in (403,429) or 500<=r.status_code<600:return r.status_code,{}
        raise Problem('El servicio de autenticación devolvió una respuesta no válida.') from None
    if not isinstance(data,dict):raise Problem('Respuesta de autenticación no válida.')
    return r.status_code,data


def safe_url(url):
    if not isinstance(url,str):return False
    try:
        u=urlsplit(url)
        allowed={('www.microsoft.com','/link'),('microsoft.com','/link'),('www.microsoft.com','/devicelogin'),('microsoft.com','/devicelogin'),('login.microsoftonline.com','/common/oauth2/deviceauth'),('login.live.com','/oauth20_remoteconnect.srf')}
        return u.scheme=='https' and not u.username and not u.password and u.port in (None,443) and not u.query and not u.fragment and (u.hostname,u.path.rstrip('/')) in allowed
    except ValueError:return False


def opaque(v):return isinstance(v,str) and 0<len(v)<=32768 and not any(c.isspace() for c in v)


def ms_error(data):
    msg={'invalid_client':'Microsoft no reconoce el Client ID de Punch.','unauthorized_client':'Habilita los flujos de cliente público en Microsoft Entra para Punch.','invalid_scope':'Microsoft no autorizó el permiso Xbox Live de Punch.','authorization_declined':'Inicio de sesión rechazado por el usuario.','access_denied':'Microsoft no autorizó el inicio de sesión.','expired_token':'El código caducó. Genera uno nuevo.','bad_verification_code':'El código de dispositivo ya no es válido. Intenta otra vez.','invalid_grant':'La sesión de Microsoft caducó. Vuelve a iniciar sesión.'}.get(data.get('error'),'Microsoft rechazó la solicitud de inicio de sesión.')
    codes=data.get('error_codes',[])
    if isinstance(codes,list) and codes and type(codes[0]) is int:msg+=' (AADSTS'+str(codes[0])+')'
    return Problem(msg)


def begin(client):
    if not re.fullmatch(r'[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12}',client or ''):raise Problem('El editor de Punch debe configurar su Client ID público.')
    status,d=request('POST',DEVICE,data={'client_id':client,'scope':SCOPE})
    if status!=200:raise ms_error(d)
    code=d.get('device_code'); user=d.get('user_code'); url=d.get('verification_uri')
    expires=d.get('expires_in'); interval=d.get('interval')
    if not opaque(code) or not isinstance(user,str) or not re.fullmatch(r'[A-Z0-9-]{4,20}',user) or not safe_url(url) or type(expires) is not int or not 1<=expires<=1800 or type(interval) is not int or not 1<=interval<=120:
        raise Problem('Microsoft devolvió un código de dispositivo inesperado.')
    return Device(code,user,url,time.monotonic()+expires,time.time()+expires,interval)


def poll(client,device,cancel):
    interval=device.interval
    while True:
        remain=device.deadline-time.monotonic()
        if remain<=0:raise Problem('El código caducó. Genera uno nuevo.')
        if cancel.wait(min(interval,remain)):raise Cancelled('Inicio de sesión cancelado.')
        if time.monotonic()>=device.deadline:raise Problem('El código caducó. Genera uno nuevo.')
        try:
            status,d=request('POST',TOKEN,data={'grant_type':'urn:ietf:params:oauth:grant-type:device_code','client_id':client,'device_code':device.device_code})
        except Problem:
            interval=min(120,interval*2);continue
        if cancel.is_set():raise Cancelled('Inicio de sesión cancelado.')
        if status==200 and opaque(d.get('access_token')):return d
        err=d.get('error')
        if err=='authorization_pending':continue
        if err=='slow_down' or status==429:interval+=5;continue
        if 500<=status<600:interval=min(120,interval*2);continue
        raise ms_error(d)


def valid_token(d,key):
    v=d.get(key)
    if not opaque(v):raise Problem('El servicio no devolvió una autorización válida.')
    return v


def exchange(ms,report=lambda _:None):
    report('Verificando Xbox Live')
    status,x=request('POST',XBL,json={'Properties':{'AuthMethod':'RPS','SiteName':'user.auth.xboxlive.com','RpsTicket':'d='+valid_token(ms,'access_token')},'RelyingParty':'http://auth.xboxlive.com','TokenType':'JWT'})
    if status!=200:raise Problem('Xbox Live no autorizó esta cuenta. Revisa tu perfil de Xbox y la configuración de Microsoft.')
    xbl=valid_token(x,'Token')
    status,x=request('POST',XSTS,json={'Properties':{'SandboxId':'RETAIL','UserTokens':[xbl]},'RelyingParty':'rp://api.minecraftservices.com/','TokenType':'JWT'})
    if status!=200:
        msg={2148916233:'Tu cuenta necesita un perfil Xbox.',2148916235:'Xbox Live no está disponible para esta cuenta o región.',2148916238:'Esta cuenta necesita permisos familiares de Xbox.'}.get(x.get('XErr'),'Xbox Live no autorizó el acceso a Minecraft.')
        raise Problem(msg)
    xsts=valid_token(x,'Token')
    try:
        claims=x['DisplayClaims']['xui'][0];uhs=claims['uhs'];xuid=claims.get('xid','')
    except (KeyError,IndexError,TypeError):raise Problem('Xbox no devolvió un perfil válido.') from None
    if not isinstance(uhs,str) or not re.fullmatch(r'[A-Za-z0-9_-]{1,128}',uhs):raise Problem('Perfil Xbox inválido.')
    report('Verificando acceso a Minecraft Java')
    status,m=request('POST',MC,json={'identityToken':f'XBL3.0 x={uhs};{xsts}'})
    if status==403:raise Problem('Minecraft Services rechazó el acceso (403, login_with_xbox). Revisa los permisos de Punch.')
    if status!=200:raise Problem('Minecraft Services rechazó el inicio de sesión. Intenta otra vez.')
    token=valid_token(m,'access_token');expires=m.get('expires_in')
    if type(expires) is not int or not 1<=expires<=172800:raise Problem('Minecraft no devolvió una sesión de duración válida.')
    status,profile=request('GET',PROFILE,headers={'Authorization':'Bearer '+token})
    if status==404:raise Problem('Esta cuenta no tiene un perfil de Minecraft Java. Comprueba que tenga acceso al juego y haya creado un perfil.')
    if status!=200:raise Problem('No se pudo verificar el perfil de Minecraft Java.')
    name=profile.get('name'); uid=profile.get('id')
    if not isinstance(name,str) or not re.fullmatch(r'[A-Za-z0-9_]{3,16}',name) or not isinstance(uid,str) or not re.fullmatch(r'[a-fA-F0-9]{32}',uid):raise Problem('Minecraft devolvió un perfil no válido.')
    out={'name':name,'id':uid,'access_token':token,'expires_at':time.monotonic()+expires,'skins':profile.get('skins',[])}
    if opaque(ms.get('refresh_token')):out['refresh_token']=ms['refresh_token']
    if isinstance(xuid,str) and re.fullmatch(r'\d{1,25}',xuid):out['xuid']=xuid
    return out


def refresh(client,account,report):
    if account.get('expires_at',0)>time.monotonic()+120:return account
    rt=account.get('refresh_token')
    if not opaque(rt):raise Problem('La sesión premium caducó. Cierra sesión y vuelve a entrar con Microsoft.')
    report('Renovando sesión Microsoft')
    status,d=request('POST',TOKEN,data={'grant_type':'refresh_token','client_id':client,'scope':SCOPE,'refresh_token':rt})
    if status!=200:raise ms_error(d)
    out=exchange(d,report)
    if out['id']!=account['id']:raise Problem('La cuenta renovada no coincide. Vuelve a iniciar sesión.')
    out.setdefault('refresh_token',rt)
    return out
