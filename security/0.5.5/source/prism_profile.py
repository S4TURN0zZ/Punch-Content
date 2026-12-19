"""Read only display fields from the local Prism v3 account file; never copy tokens."""
import base64, json, re, threading, hashlib
from pathlib import Path
import skins

MAX_FILE=8*1024*1024
NAME=re.compile(r'[A-Za-z0-9_]{3,16}')
UUID=re.compile(r'[a-fA-F0-9]{32}|[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}')

def display_profiles(path):
    with path.open('rb') as f:raw=f.read(MAX_FILE+1)
    if len(raw)>MAX_FILE:return []
    doc=json.loads(raw)
    if not isinstance(doc,dict) or doc.get('formatVersion')!=3:return []
    result=[]
    for a in doc.get('accounts',[]):
        if not isinstance(a,dict) or a.get('type')!='MSA':continue
        entitlement=a.get('entitlement') or {}
        if entitlement.get('canPlayMinecraft') is not True:continue
        p=a.get('profile') or {}
        name=p.get('name','');uid=p.get('id','')
        if not isinstance(name,str) or not NAME.fullmatch(name) or not isinstance(uid,str) or not UUID.fullmatch(uid) or set(uid.replace('-',''))=={'0'}:continue
        skin=p.get('skin') or {}
        result.append({'name':name,'active':a.get('active') is True,
            'skin':{k:skin[k] for k in ('url','variant','data') if isinstance(skin.get(k),str)}})
    return result

def preview(profile):
    skin=profile.get('skin',{})
    data=skin.get('data','')
    if data and len(data)<=1024*1024:
        try:return skins.render(base64.b64decode(data,validate=True),skin.get('variant','').lower()=='slim')
        except Exception:pass
    return skins.profile({'skins':[{'state':'ACTIVE','url':skin.get('url',''),'variant':skin.get('variant','').upper()}]})

class DisplayCache:
    def __init__(self):
        self.lock=threading.Lock()
        self.key=None;self.revision=0;self.skin_cache={};self.value={'name':'','skin':{},'names':[]}
    def snapshot(self):
        with self.lock:return self.revision,self.value.copy()
    def update(self,path,selected,premium):
        try:
            st=path.stat() if premium else None
            key=(str(path),st.st_mtime_ns,st.st_size,selected) if st else None
        except OSError:key=None
        if key==self.key:return
        self.key=key
        items=[]
        if key:
            try:items=display_profiles(path)
            except Exception:
                self.key=None # Try again if Prism was rewriting the file.
        current=next((p for p in items if p['name'].casefold()==selected.casefold()),None) if selected else next((p for p in items if p['active']),None)
        # No marked default means account choice is still to be confirmed in Prism.
        name=current['name'] if current else ''
        names=[p['name'] for p in items]
        skin={}
        cache_key=None
        if current:
            cache_key=hashlib.sha256(json.dumps(current['skin'],sort_keys=True).encode()).hexdigest()
            skin=self.skin_cache.get(cache_key,{})
        def publish(image):
            new={'name':name,'skin':image,'names':names}
            with self.lock:
                if new!=self.value:self.value=new;self.revision+=1
        publish(skin)
        if current and cache_key not in self.skin_cache:
            try:skin=preview(current)
            except Exception:skin={}
            if skin:
                if len(self.skin_cache)>=8:self.skin_cache.pop(next(iter(self.skin_cache)))
                self.skin_cache[cache_key]=skin
                publish(skin)
