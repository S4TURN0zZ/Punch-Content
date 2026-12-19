"use strict";
const $=id=>document.getElementById(id), page=$("page");
const key=location.hash.slice(1)||sessionStorage.punchKey;
if(key)sessionStorage.punchKey=key;
history.replaceState({},"","/");
let S,tab="Inicio",timer,requesting=false,rev=-1,contentRev=0,lastTab="";
const paths={
 Inicio:"M3 10 12 3 21 10V21H15V14H9V21H3Z",
 Versiones:"M3 6 12 2 21 6 12 10Z M3 11l9 4 9-4 M3 16l9 4 9-4",
 Mods:"M8 2h8v5h5v8h-5v7H8v-7H3V7h5Z",
 Shaders:"M12 2v3m0 14v3M2 12h3m14 0h3M5 5l2 2m10 10 2 2M5 19l2-2M17 7l2-2 M12 8a4 4 0 1 0 0 8 4 4 0 0 0 0-8Z",
 Cosméticos:"M8 3 2 6l2 6 3-1v10h10V11l3 1 2-6-6-3a4 4 0 0 1-8 0Z",
 Novedades:"M3 4h18v16H3Z M7 8h10 M7 12h10 M7 16h6",
 Cuenta:"M8 7a4 4 0 1 0 8 0 4 4 0 1 0-8 0 M4 21a8 7 0 0 1 16 0Z",
 Ajustes:"M3 7h4m4 0h10M3 17h10m4 0h4M7 5h4v4H7Z M13 15h4v4h-4Z",
 play:"M7 4 20 12 7 20Z",folder:"M3 5h7l3 3h8v12H3Z",
 arrow:"M5 12h14m-6-6 6 6-6 6",down:"M6 9l6 6 6-6",
 up:"M6 15l6-6 6 6",
 refresh:"M20 7a9 9 0 1 0 1 7 M20 2v6h-6",
 check:"m4 12 5 5L20 6",zap:"m13 2-9 12h7l-1 8 10-13h-7Z",
 zoom:"M10 3a7 7 0 1 0 0 14 7 7 0 0 0 0-14 M15 15l6 6 M7 10h6 M10 7v6",
 hud:"M3 4h18v16H3Z M7 14v3 M12 10v7 M17 7v10",
 server:"M3 3h18v8H3Z M3 13h18v8H3Z M6 7h.1 M6 17h.1",
 lock:"M5 10h14v11H5Z M8 10V6a4 4 0 0 1 8 0v4"};
const kit={Inicio:"home",Versiones:"versions",Cosméticos:"cosmetics",Servidores:"servers",Novedades:"news",Cuenta:"account",Seguridad:"shield",Ajustes:"settings",play:"play",folder:"folder",down:"chevron",up:"chevron",refresh:"refresh",check:"check",server:"servers",lock:"shield"};
const icon=n=>kit[n]?'<span class="kit-icon '+(n==="up"?"rotate-icon":"")+'" style="--glyph:url(/icons/'+kit[n]+'.svg)" aria-hidden="true"></span>':'<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+paths[n]+'"/></svg>';
const esc=x=>String(x??"").replaceAll("&","&amp;").replaceAll("<","&lt;").replaceAll(">","&gt;").replaceAll('"',"&quot;").replaceAll("'","&#39;");
const tabs=["Inicio","Versiones","Mods","Shaders","Cosméticos","Servidores","Novedades","Cuenta","Seguridad"];
const navIcons={};
const fav=["1.8.9","1.12.2","1.16.5","1.21","1.21.1"];
const modules=[
 ["performance","Rendimiento","Sodium y Lithium. Optimizaciones compatibles con tu versión.","zap"],
 ["shaders","Shaders","Iris. Compatible con paquetes de shaders externos.","Shaders"],
 ["hud","HUD de información","BetterF3: información del juego más organizada.","hud"],
 ["zoom","Zoom","Zoomify: acercamiento visual configurable.","zoom"],
 ["cosmetics","Skin 3D","3D Skin Layers: volumen en la capa exterior de la skin.","Cosméticos"],
 ["fps_extra","FerriteCore","Reduce el consumo de memoria.","zap"],
 ["entity_culling","Entity Culling","Oculta entidades no visibles para reducir renderizado.","zap"],
 ["dynamic_fps","Dynamic FPS","Reduce consumo cuando Minecraft está en segundo plano.","zap"],
 ["emotes","Emotecraft","Emotes compatibles; visibles para otros con el mod.","Cosméticos"],
 ["menu","Mod Menu","Configuración de mods compatibles dentro del juego.","Ajustes"]];
const btn=(a,t,cls="outline",v="")=>'<button class="'+cls+'" data-act="'+a+'" data-val="'+esc(v)+'">'+t+'</button>';
const navbtn=(n,t,cls="ghost")=>'<button class="'+cls+'" data-tab="'+n+'">'+t+'</button>';
const img=n=>"/content/"+encodeURIComponent(n)+"?v="+contentRev;
function notice(t,error=false){
 const el=$("notice");el.hidden=false;el.classList.toggle("notice-error",error);
 el.innerHTML='<span class="notice-glyph">'+icon(error?"lock":"check")+'</span><div><b>'+(error?"No se completó la operación":"Punch Client")+'</b><p>'+esc(t)+'</p></div><button data-act="dismiss-notice" aria-label="Cerrar">×</button>';
 clearTimeout(timer);timer=setTimeout(()=>el.hidden=true,error?9500:4500)
}
function errorDialog(t){
 const d=$("message-dialog");d.innerHTML='<div class="message-heading"><span class="message-symbol">'+icon("lock")+'</span><div><h2>No se pudo completar</h2><p>'+esc(t)+'</p></div></div><div class="message-actions">'+btn("close-message","Entendido","primary")+'</div>';if(!d.open)d.showModal();
}
async function api(a,body={},headers={}){
 const res=await fetch("/"+a,{method:"POST",headers:{"X-PUNCH":key,...headers},body:a==="upload"?body:JSON.stringify(body)});
 if(!res.ok)throw Error("No se pudo conectar. Vuelve a abrir PUNCH CLIENT.");
 const j=await res.json();if(j.error&&a!=="poll")throw Error(j.error);return j
}
async function update(a="state",body={},headers={}){
 if(requesting)return false;
 requesting=true;
 try{S=await api(a,body,headers);rev=S.job.rev;contentRev=S.content_rev;render();renderDevice();return true}
 catch(e){errorDialog(e.message);return false}finally{requesting=false}
}
function title(a,b="",right=""){return '<div class="page-title"><div><h1>'+a+'</h1>'+(b?'<p>'+b+'</p>':'')+'</div>'+right+'</div>'}
function field(k,t,type="text"){return '<label class="form-field">'+t+'<input name="'+k+'" type="'+type+'" value="'+esc(S.cfg[k])+'" '+(type==="number"?'min="1"':'')+'></label>'}
const modeName=c=>c.mode==="forge"?"Punch Legacy · Forge":c.mode==="fabric"?"Optimizado · Fabric":"Clásico · Vanilla";
const currentName=()=>S.premium?(S.account||S.cfg.premium_name||"Minecraft Premium"):S.cfg.name||"Sin cuenta";
function newsCards(list){return '<div class="news-grid">'+list.map(n=>'<article class="news-card"><img src="'+img(n.image)+'" alt=""><div class="news-copy"><span class="kicker">'+esc(n.category)+'</span><h3>'+esc(n.title)+'</h3><p>'+esc(n.description)+'</p></div></article>').join("")+'</div>'}
function launchBtn(cls="primary"){return btn("play",icon("play")+(S.ready?"JUGAR":"INSTALAR Y JUGAR"),cls)}
function renderDock(){
 const j=S.job,init=S.engine_init||{},preparing=init.busy&&(!j.busy||j.status==="Preparando…"),shown=preparing?init:j,busy=j.busy,loading=busy||preparing,known=Boolean(shown.progress_known),percent=Math.max(0,Math.min(100,shown.progress||0)),desc=loading||j.error?shown.status:(!S.prism_installed&&init.error?"Motor premium pendiente · reintentar en Cuenta":(S.ready?"Perfil preparado":"Primera instalación requerida"));
 const dock=$("dock"),stamp=[S.cfg.version,modeName(S.cfg),busy,loading,S.ready,j.engine_active].join("|");
 if(dock.dataset.layout!==stamp){
 dock.dataset.layout=stamp;
 dock.innerHTML='<div class="dock-info"><span class="mini-icon '+(loading?'busy-glyph':'')+'">'+icon(loading?"refresh":"Versiones")+'</span><div style="min-width:0;flex:1"><b>Java '+esc(S.cfg.version)+' <span style="color:#a6a8ad;font-weight:400">· '+esc(modeName(S.cfg))+'</span></b><div class="dock-progress-copy"><small id="dock-status"></small>'+(loading?'<span id="dock-percent"></span>':'')+'</div>'+(loading?'<div id="dock-track" class="track"><i></i></div>':'')+'</div></div><div class="dock-actions">'+(j.engine_active?btn("show_engine","Ver descarga","outline"):'')+navbtn("Versiones","Versión "+icon("down"),"outline")+navbtn("Mods","Mods "+icon("up"),"outline")+launchBtn()+'</div>';
 }
 $("dock-status").textContent=desc;$("dock-status").className=j.error?"error":"";
 const track=$("dock-track");if(track){track.classList.toggle("indeterminate",!known);track.firstElementChild.style.width=known?percent+"%":"";$("dock-percent").textContent=known?percent+"%":"";track.setAttribute("role","progressbar");track.setAttribute("aria-label","Progreso de la tarea");if(known)track.setAttribute("aria-valuenow",String(percent));else track.removeAttribute("aria-valuenow")}
 document.querySelectorAll('[data-act="play"],[data-act="install"]').forEach(x=>x.disabled=busy)
}
function moduleCard(m){const [key,name,desc,symbol]=m;const on=S.cfg.modules.includes(key),availability=S.compat?.[key];return '<article class="module"><div class="module-icon">'+icon(symbol)+'</div><div class="module-content"><h3>'+name+'</h3><p>'+desc+'</p><small class="compat">'+(availability==="available"?"Compatible":availability==="unavailable"?"No disponible":"Por comprobar")+'</small></div><button type="button" aria-label="'+esc((on?"Desactivar ":"Activar ")+name)+'" aria-pressed="'+on+'" class="toggle '+(on?"on":"")+'" data-act="module" data-val="'+key+'" '+(S.cfg.mode!=="fabric"||(availability==="unavailable"&&!on)?"disabled":"")+'></button></article>'}
function optifinePanel(){
 if(S.cfg.version!=="1.8.9")return "";
 if(S.cfg.mode!=="forge")return '<section class="panel optifine"><div><h3>OptiFine para 1.8.9</h3><p>Activa el perfil Legacy (Forge #1902) para usar OptiFine, shaders y el HUD de Punch.</p></div>'+btn("mode","Activar Punch Legacy","primary","forge")+'</section>';
 const jar="OptiFine_1.8.9_HD_U_M5.jar",enabled=S.files.mods.includes(jar),disabled=S.files.mods.includes(jar+".disabled");
 return '<section class="panel optifine"><div><h3>OptiFine HD U M5</h3><p>Minecraft 1.8.9 · Forge #1902</p><p class="optifine-status">'+(enabled?"Instalado · activo":disabled?"Instalado · desactivado":"No instalado")+'</p></div><div class="row">'+(enabled||disabled?btn("toggle",enabled?"Desactivar":"Activar","outline",enabled?jar:jar+".disabled"):btn("optifine-guide","Instalar OptiFine","primary"))+folders("mods","Carpeta de mods")+'</div></section>'
}
function optifineGuide(){
 const d=$("message-dialog");d.innerHTML='<h2>Instalar OptiFine</h2><p>Descarga el JAR original de OptiFine HD U M5 desde su página oficial. Después selecciónalo aquí; Punch lo instala en el perfil Legacy sin ejecutar el instalador del JAR.</p><div class="install-steps"><a class="outline" href="https://optifine.net/adloadx?f=OptiFine_1.8.9_HD_U_M5.jar" target="_blank" rel="noopener noreferrer">1. Descargar en OptiFine.net ↗</a>'+btn("zip","2. Seleccionar JAR descargado","primary","optifine")+'</div><div class="message-actions">'+btn("close-message","Cancelar")+'</div>';if(!d.open)d.showModal()
}
const securityRoot="https://github.com/S4TURN0zZ/Punch-Content/tree/main/security/0.5.5";
function securityPage(){
 return title("Punch Security","Información de la compilación 0.5.5 y cómo verificarla.")+
 '<section class="panel security-list"><article><div><h3>Código fuente</h3><p>Revisa la copia pública del código y los cambios de esta versión.</p></div><a class="outline" href="'+securityRoot+'/source" target="_blank" rel="noopener noreferrer">Ver código ↗</a></article><article><div><h3>Integridad de archivos</h3><p>Compara la huella SHA-256 de tu EXE o instalador con el informe del lanzamiento.</p></div><div class="row">'+btn("verify-file","Calcular SHA-256","primary")+'<a class="outline" href="'+securityRoot+'/release.json" target="_blank" rel="noopener noreferrer">Hashes publicados ↗</a></div></article><article><div><h3>Análisis antivirus</h3><p>Sin resultado independiente publicado. Consulta el informe de la versión; un análisis no garantiza ausencia de malware.</p></div><a class="outline" href="'+securityRoot+'" target="_blank" rel="noopener noreferrer">Informe ↗</a></article><article><div><h3>Privacidad y datos locales</h3><p>Punch no solicita contraseñas de Microsoft. Prism administra la sesión local. El desinstalador elimina sus cuentas guardadas.</p></div><a class="outline" href="'+securityRoot+'/PRIVACY.md" target="_blank" rel="noopener noreferrer">Política ↗</a></article></section>'
}
function folders(k,t){return btn("open",icon("folder")+t,"outline",k)}
function files(k){return S.files[k].length?S.files[k].map(n=>'<div class="file-row"><span>'+esc(n)+'</span>'+(k==="mods"?btn("toggle",n.endsWith(".disabled")?"Activar":"Cambiar","ghost",n):'')+'</div>').join(""):'<div class="empty">No hay archivos importados.</div>'}
function render(){
 if(!S)return;const c=S.cfg,v=c.version,j=S.job,content=S.content;
 const changed=lastTab!==tab;lastTab=tab;
 $("nav").innerHTML=tabs.map(n=>'<button data-tab="'+n+'" title="'+n+'" aria-label="'+n+'" class="navitem '+(tab===n?"active":"")+'">'+(navIcons[n]?'<img class="nav-glyph" src="/icons/'+navIcons[n]+'.svg" alt="">':icon(n))+'<span>'+n+'</span></button>').join("");
 $("versions-top").innerHTML='<div class="version-chips">'+[...new Set([...fav,v])].map(x=>'<button class="vchip '+(x===v?"active":"")+'" data-act="version" data-val="'+esc(x)+'">'+esc(x)+'</button>').join("")+navbtn("Versiones",icon("down"),"vchip")+'</div>';
 $("account-chip").innerHTML='<span class="avatar">'+(S.skin?.head?'<img src="'+esc(S.skin.head)+'" alt="Cabeza de tu skin">':esc(currentName()[0].toUpperCase()))+'</span><span><b>'+esc(currentName())+'</b><small>'+ (S.premium?"Cuenta Microsoft":c.name?"Perfil local":"Seleccionar cuenta")+'</small></span>'+icon("down");
 switch(tab){
 case "Inicio":
 page.innerHTML='<div class="moon-home"><section class="moon-hero"><img class="hero-bg" src="'+img(content.hero.image)+'" alt=""><div class="moon-content"><div class="hero-small">PUNCH CLIENT</div><h1>'+esc(content.hero.title)+'</h1><p>'+esc(content.hero.subtitle)+'</p><div class="row">'+navbtn("Mods","Configurar módulos "+icon("arrow"),"outline")+'</div></div><div class="skin-feature"><img class="skin-display" src="'+(S.skin?.body?esc(S.skin.body):'/skin.svg')+'" alt="'+(S.skin?.body?'Tu skin de Minecraft':'Vista de ejemplo')+'"><div class="skin-name">'+esc(currentName())+'<small>'+(S.premium?(S.account?'Perfil Microsoft guardado':'Selecciona tu cuenta Microsoft'):c.name?'Perfil offline · vista de ejemplo':'Vista de ejemplo')+'</small></div></div><div class="moon-news"><div class="section-heading"><h2>Últimas novedades</h2>'+navbtn("Novedades","Ver todas "+icon("arrow"))+'</div>'+newsCards(content.news.slice(0,3))+'</div></section></div>';break;
 case "Servidores":
 page.innerHTML=title("Servidores","Guarda una dirección para jugar con amigos.")+'<section class="panel"><form id="server-form">'+field("server","Dirección del servidor")+'<button class="primary" type="submit">Guardar servidor</button></form>'+(c.server?btn("copy","Copiar IP","outline",c.server):'')+'<p>Entra desde Multijugador de Minecraft. El acceso premium requiere Microsoft; offline funciona únicamente en LAN o servidores que lo permitan.</p></section>';break;
 case "Versiones":
 page.innerHTML=title("Versiones","Elige Minecraft y el modo de juego.",btn("catalog",icon("refresh")+" Actualizar catálogo"))+
 '<section class="panel"><div class="row between"><div><span class="kicker">PERFIL ACTIVO</span><h2 style="margin:5px 0">Minecraft '+esc(v)+'</h2><p>'+esc(modeName(c))+' · '+(S.ready?"Instalado":"Pendiente de instalación")+'</p></div><div class="row">'+btn("install",S.ready?"Verificar y reparar":"Instalar","primary")+folders("game","Archivos")+'</div></div><div class="divider"></div><div class="row"><label class="form-field">Motor<select id="mode"><option value="classic" '+(c.mode==="classic"?"selected":"")+'>Clásico (sin mods)</option><option value="fabric" '+(c.mode==="fabric"?"selected":"")+' '+(v==="1.8.9"?"disabled":"")+'>Optimizado (Fabric)</option>'+(v==="1.8.9"?'<option value="forge" '+(c.mode==="forge"?"selected":"")+'>Punch Legacy (Forge)</option>':"")+'</select></label><label class="form-field">Buscar versión<input id="version-search" placeholder="1.21.1"></label></div><div id="version-list" class="version-list"></div></section><p style="color:var(--muted)">1.8.9 tiene Punch Legacy con Forge; las demás versiones dependen de la compatibilidad del cargador. El modo clásico no carga mods.</p>';versionList("");break;
 case "Mods":
 if(c.mode==="forge"){page.innerHTML=title("Módulos · "+esc(v),"Punch Legacy · Shift derecho para configurar el HUD.")+'<div class="message-box">FPS, keystrokes, CPS y coordenadas configurables dentro del juego. Arrastra los elementos del HUD.</div>'+optifinePanel()+'<h2>Archivos instalados</h2><section class="panel">'+files("mods")+'</section>';break;}
 page.innerHTML=title("Módulos · "+esc(v),"Selecciona mods compatibles. Se aplican al próximo inicio.",btn("compat",icon("refresh")+" Comprobar compatibilidad","outline")+folders("mods","Carpeta de mods"))+optifinePanel()+(c.mode==="classic"?'<div class="message-box">El modo clásico no carga módulos Java. '+btn("mode","Usar modo optimizado","ghost",v==="1.8.9"?"forge":"fabric")+'</div>':'')+
 (S.hud?'<div class="message-box">Shift derecho dentro del juego abre el menú PUNCH. Mueve FPS, teclas, coordenadas y scoreboard.</div>':'<div class="message-box">HUD interno propio: disponible en 1.21.1 Fabric. OptiFine no es compatible con Sodium/Iris; usa su <a href="https://optifine.net/downloads" target="_blank" rel="noopener noreferrer">instalador oficial</a> por separado.</div>')+'<div class="module-grid">'+modules.map(moduleCard).join("")+'</div><h2>Archivos instalados</h2><section class="panel">'+files("mods")+'</section>';break;
 case "Shaders":
 page.innerHTML=title("Shaders y recursos","Personaliza el aspecto de Minecraft.")+
 (c.mode==="forge"?optifinePanel():c.mode==="classic"?'<div class="message-box">Activa el modo optimizado y el módulo Iris para utilizar shaders.</div>':'<div class="module-grid">'+moduleCard(modules[1])+'</div>')+
 '<h2>Shaderpacks</h2><section class="panel"><div class="row">'+btn("zip","Importar shader ZIP","primary","shaderpacks")+folders("shaderpacks","Abrir carpeta")+'</div><p>Selecciona el shader desde las opciones de vídeo con Iris u OptiFine instalado.</p>'+files("shaderpacks")+'</section><h2>Paquetes de recursos</h2><section class="panel"><div class="row">'+btn("zip","Importar textura ZIP","primary","resourcepacks")+folders("resourcepacks","Abrir carpeta")+'</div>'+files("resourcepacks")+'</section>';break;
 case "Cosméticos":
 page.innerHTML=title("Cosméticos","Personalización local y de tu cuenta.")+
 '<div class="module-grid">'+modules.filter(m=>["cosmetics","emotes"].includes(m[0])).map(moduleCard).join("")+'</div><section class="panel" style="margin-top:16px"><h3>Skin y capa oficiales</h3><p>Modifica los cosméticos vinculados a tu cuenta Minecraft en el sitio oficial. PUNCH no guarda credenciales ni dispone de una red propia de capas o alas en esta beta.</p><a class="outline" href="https://www.minecraft.net/msaprofile/mygames/editskin" target="_blank" rel="noopener noreferrer">Gestionar skin en Minecraft.net ↗</a></section>';break;
 case "Novedades":
 page.innerHTML=title("Novedades",esc(S.content_status),btn("sync",icon("refresh")+" Actualizar contenido","primary"))+newsCards(content.news)+'<div class="panel" style="margin-top:17px"><h3>Canal de contenido</h3><p>'+esc(c.repo||"Sin repositorio configurado")+' · '+esc(c.branch)+'. El manifiesto y las imágenes PNG se descargan desde el repositorio público. Si el repositorio es privado se usa el contenido incluido.</p>'+navbtn("Ajustes","Configurar canal","outline")+'</div>';break;
 case "Cuenta":
 page.innerHTML=title("Cuenta","Selecciona cómo quieres entrar.")+
 '<div class="panel-grid"><section class="panel"><span class="pill gold">MICROSOFT</span><h2>'+(S.premium?(S.account||"Modo premium"):"Cuenta premium")+'</h2><p>Conecta tu cuenta Microsoft. La primera vez se abrirá el gestor oficial de Prism; completa el acceso y cierra su ventana para volver.</p><div class="row">'+btn("login",S.premium_profiles?.length?"Gestionar cuentas Microsoft":"Conectar Microsoft","primary")+(S.premium?btn("logout","Cambiar a offline","outline"):"")+'</div>'+engineStatus()+premiumForm()+'<p>Para quitar una cuenta Microsoft guardada, usa Gestionar cuentas.</p></section><section class="panel"><span class="pill">OFFLINE</span><h2>Perfil local</h2><p>Juega singleplayer, LAN o servidores que admitan offline con un nombre válido.</p><form id="local-form">'+field("name","Nombre de jugador")+'<button class="primary" type="submit">Usar perfil local</button></form></section></div><div class="panel" style="margin-top:15px"><h3>'+icon("lock")+' Privacidad</h3><p>Prism oficial administra la sesión. Punch extrae únicamente nombre, lista de cuentas y skin del archivo local de Prism, sin copiar ni enviar tokens. Las preferencias y mundos permanecen localmente.</p></div>' ;break;
 case "Seguridad":
 page.innerHTML=securityPage();break;
 case "Ajustes":
 page.innerHTML=title("Ajustes","Configuración local del launcher.")+
 '<form id="settings-form"><section class="panel"><h3>Juego</h3><div class="row">'+field("ram","Memoria RAM (GB)","number")+field("width","Ancho (px)","number")+field("height","Alto (px)","number")+'</div><div style="margin-top:13px"><label class="form-field">Gráficos<select name="preset">'+[["unchanged","Conservar ajustes"],["fps","Rendimiento"],["balanced","Equilibrado"],["quality","Calidad"]].map(([k,t])=>'<option value="'+k+'" '+(k===c.preset?"selected":"")+'>'+t+'</option>').join("")+'</select></label></div></section><section class="panel"><h3>Canal de contenido GitHub</h3><div class="row">'+field("repo","Usuario/repositorio público")+field("branch","Rama")+'</div><p>Usa PUNCH-LAUNCHER/content/manifest.json y sus archivos PNG.</p></section><section class="panel"><h3>Autenticación Microsoft</h3><p>El motor premium es Prism Launcher oficial. Agrega o elimina cuentas en su propia ventana.</p></section><button class="primary" type="submit">Guardar ajustes</button></form><h2>Archivos locales</h2><div class="row">'+folders("game","Perfil de juego")+folders("logs","Registros")+folders("versions","Versiones")+btn("exit","Cerrar Punch","outline")+'</div>';break;
 }if(changed&&page.animate&&!matchMedia("(prefers-reduced-motion: reduce)").matches)page.animate([{opacity:.65,transform:"translateY(7px)"},{opacity:1,transform:"translateY(0)"}],{duration:220,easing:"ease-out"});renderDock();
}
function versionList(query){const node=$("version-list");if(!node)return;const all=[...new Set([...fav,S.cfg.version,...S.versions])];node.innerHTML=all.filter(x=>x.includes(query)).slice(0,60).map(x=>'<button class="version-choice '+(x===S.cfg.version?"active":"")+'" data-act="version" data-val="'+esc(x)+'"><b>'+esc(x)+'</b><small>'+(x===S.cfg.version?"Seleccionado":"Java Edition")+'</small></button>').join("")||'<p>No hay resultados. Actualiza el catálogo.</p>'}
function desiredMode(v){return v==="1.8.9"?"forge":/^1\.(?:[0-9]|1[0-3])(?:\.|$)/.test(v)?"classic":"fabric"}
function renderDevice(){}
function engineStatus(){
 const i=S.engine_init||{};
 if(i.busy)return '<p class="engine-state">Preparando motor oficial… '+(i.progress_known?esc(i.progress)+"%":"")+'</p>';
 if(S.prism_installed&&!i.error)return '<p class="engine-state">Motor preparado.</p>';
 if(i.error)return '<p class="engine-state">'+esc(i.status)+'</p>'+btn("prepare_engine","Reintentar preparación","outline");
 return '<p class="engine-state">Preparación automática del motor.</p>';
}
function premiumForm(){
 const names=S.premium_profiles||[];
 if(!names.length)return "";
 const selector=names.length?'<label class="form-field">Cuenta Java<select name="premium_name"><option value="">Cuenta predeterminada</option>'+names.map(n=>'<option value="'+esc(n)+'" '+(S.cfg.premium_name===n?'selected':'')+'>'+esc(n)+'</option>').join("")+'</select></label>':field("premium_name","Nombre de perfil Java (opcional)");
 return '<form id="premium-form">'+selector+'<button class="outline" type="submit">Seleccionar perfil premium</button></form>'
}
function accountDialog(){
 const d=$("account-dialog");
 d.innerHTML='<h2>Cuenta</h2><p>Elige cómo quieres jugar.</p><button class="account-option" data-act="login"><b>Cuenta Microsoft</b><small>Conectar o gestionar cuenta Microsoft</small></button>'+premiumForm()+'<form id="local-form">'+field("name","Nombre offline")+'<button class="primary" type="submit">Jugar offline</button></form>'+(S.premium?btn("logout","Cambiar a offline","outline"):'')+btn("close-dialog","Cancelar","outline");
 d.showModal();
}
document.addEventListener("click",async e=>{
 const b=e.target.closest("button");if(!b||!S)return;
 if(b.dataset.tab){tab=b.dataset.tab;render();if(["Inicio","Novedades"].includes(tab))await update();window.scrollTo(0,0);return}
 const a=b.dataset.act,v=b.dataset.val;if(!a)return;
 if(a==="dismiss-notice"){$("notice").hidden=true;return}
 if(a==="close-message"){$("message-dialog").close();return}
 if(a==="optifine-guide"){optifineGuide();return}
 if(a==="exit"){try{await api("exit");document.body.innerHTML='<main class="closed-page"><h2>Punch Client cerrado</h2><p>Ya puedes cerrar esta ventana.</p></main>';S=null}catch(e){errorDialog(e.message)}return}
 if(a==="verify-file"){const f=document.createElement("input");f.type="file";f.accept=".exe,.zip";f.onchange=async()=>{try{const file=f.files[0];if(!file)return;if(file.size>128*1024*1024)throw Error("Selecciona un archivo de distribución de Punch (máximo 128 MiB).");const hash=Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",await file.arrayBuffer())),b=>b.toString(16).padStart(2,"0")).join("");const d=$("message-dialog");d.innerHTML='<h2>Huella SHA-256</h2><p>'+esc(file.name)+'</p><input readonly value="'+hash+'" aria-label="SHA-256"><p>Compara este valor con los hashes publicados. El archivo se leyó únicamente en tu equipo.</p><div class="message-actions">'+btn("copy", "Copiar SHA-256","outline",hash)+btn("close-message","Cerrar","primary")+'</div>';d.showModal()}catch(e){errorDialog(e.message)}};f.click();return}
 if(a==="account-dialog"){accountDialog();return}
 if(a==="close-dialog"){$("account-dialog").close();return}
 if(a==="login"){
   if(S.job.busy){notice("Espera a que termine el proceso actual.");return}
   if($("account-dialog").open)$("account-dialog").close();
   await update("login");return
 }
 if(a==="logout"){if(await update("logout")){const d=$("account-dialog");if(d.open)d.close();accountDialog();notice("Modo offline seleccionado")}return}
 if(a==="show_engine"){await update(a);return}
 if(a==="premium"){if(await update("premium")){const d=$("account-dialog");if(d.open)d.close();notice("Modo premium seleccionado")}return}
 if(a==="play"&&S.premium&&!S.account){accountDialog();notice("Selecciona o conecta una cuenta Microsoft guardada.");return}
 if(a==="play"&&!S.premium&&!S.cfg.name){accountDialog();notice("Selecciona un perfil antes de jugar.");return}
 if(a==="version"){await update("save",{version:v,mode:desiredMode(v),modules:desiredMode(v)==="fabric"?(S.cfg.modules.length?S.cfg.modules:["performance"]):[]});return}
 if(a==="mode"){await update("save",{mode:v});return}
 if(a==="module"){const list=S.cfg.modules.includes(v)?S.cfg.modules.filter(x=>x!==v):[...S.cfg.modules,v];if(await update("save",{modules:list}))notice("Módulos guardados. Instala para aplicar los cambios.");return}
 if(a==="open"){await update(a,{path:v});return}
 if(a==="toggle"){await update(a,{name:v});return}
 if(a==="copy"){try{await navigator.clipboard.writeText(v);notice("Dirección copiada")}catch{notice(v)}return}
 if(a==="zip"){const f=document.createElement("input");f.type="file";f.accept=v==="optifine"?".jar":".zip";f.onchange=async()=>{const file=f.files[0];if(file&&await update("upload",file,{Filename:encodeURIComponent(file.name),Folder:v})){if($("message-dialog").open)$("message-dialog").close();notice(v==="optifine"?"OptiFine instalado. Inicia Minecraft para aplicarlo.":"Paquete importado")}};f.click();return}
 await update(a)
});
document.addEventListener("change",e=>{if(e.target.id==="mode")update("save",{mode:e.target.value})});
document.addEventListener("input",e=>{if(e.target.id==="version-search")versionList(e.target.value.trim())});
document.addEventListener("submit",async e=>{e.preventDefault();const d=Object.fromEntries(new FormData(e.target));
 if(e.target.id==="settings-form"){for(const k of ["ram","width","height"])d[k]=Number(d[k]);if(await update("save",d))notice("Ajustes guardados")}
 if(e.target.id==="premium-form"){if(await update("premium",d)){const modal=$("account-dialog");if(modal.open)modal.close();notice("Perfil premium seleccionado")}}
 if(e.target.id==="local-form"){if(await update("local",d)){if($("account-dialog").open)$("account-dialog").close();tab="Inicio";render();notice("Perfil local seleccionado")}}
 if(e.target.id==="server-form"){if(await update("save",d))notice("Servidor guardado localmente")}
});
update().then(()=>{if(S&&!S.cfg.name&&!S.premium_profiles?.length&&!S.premium)accountDialog();return setInterval(async()=>{if(!S||requesting)return;try{
 requesting=true; let j; try{j=await api("poll")}finally{requesting=false} const initChanged=j.engine_init?.rev!==S.engine_init?.rev;S.job=j;S.engine_init=j.engine_init;if(j.rev!==rev){await update();if(j.error)errorDialog(j.status);else notice(j.status)}else if(initChanged&&!document.activeElement?.matches("input,select,textarea")){await update()}else if(j.profile_rev!==S.profile_rev && !document.activeElement?.matches("input,select,textarea")){await update()}else if(j.content_rev!==S.content_rev || j.content_status!==S.content_status){if(["Inicio","Novedades"].includes(tab))await update();else {renderDock();renderDevice()}}else {renderDock();renderDevice()}
 }catch(e){notice(e.message)}},1500)});
