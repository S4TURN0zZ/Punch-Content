"""PUNCH CLIENT — compatible modules and verified downloads."""
import argparse, hashlib, json, os, re, shutil, sys, tempfile, threading, urllib.parse, urllib.request, zipfile
from datetime import datetime, timezone
from pathlib import Path

VERSION = "0.4.2-beta"
MOJANG = "https://piston-meta.mojang.com/mc/game/version_manifest_v2.json"
FABRIC = "https://meta.fabricmc.net/v2/versions/loader"
MODRINTH = "https://api.modrinth.com/v2"
FAVORITES = ["1.8", "1.8.9", "1.12", "1.12.2", "1.16", "1.16.5", "1.21", "1.21.1"]
MODULES = {
    "performance": ("Rendimiento", ["sodium", "lithium"]),
    "shaders": ("Shaders (Iris)", ["iris"]),
    "hud": ("HUD (FPS, información)", ["betterf3"]),
    "zoom": ("Zoom", ["zoomify"]),
    "cosmetics": ("Cosméticos locales: skin 3D", ["3dskinlayers"]),
    "fps_extra": ("Memoria: FerriteCore", ["ferrite-core"]),
    "emotes": ("Emotes: Emotecraft", ["emotecraft"]),
    "menu": ("Mod Menu", ["modmenu"]),
    "entity_culling": ("Entity Culling", ["entityculling"]),
    "dynamic_fps": ("Dynamic FPS", ["dynamic-fps"]),
}
FORGE_MODULES = {"cosmetics": ["3dskinlayers"], "hud": ["betterf3"]}

def root_default():
    if sys.platform == "win32":
        return Path(os.environ.get("APPDATA", str(Path.home()))) / ".minecraft"
    if sys.platform == "darwin":
        return Path.home() / "Library/Application Support/minecraft"
    return Path.home() / ".minecraft"

def require(value, message):
    if not value:
        raise ValueError(message)
    return value

def safe_id(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,99}", value)
            and not value.endswith(".") and not re.match(r"(?i)^(con|nul|aux|prn|com[0-9]|lpt[0-9])($|\.)", value),
            "Identificador no válido.")
    return value

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))

def write(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            json.dump(obj, f, ensure_ascii=False, indent=2)
        except Exception:
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)

def request(url, limit=128 * 1024 * 1024):
    require(urllib.parse.urlsplit(url).scheme == "https", "Solo descargas HTTPS.")
    req = urllib.request.Request(url, headers={"User-Agent": "PUNCHClient/0.4 (Minecraft launcher)"})
    with urllib.request.urlopen(req, timeout=45) as response:
        require(urllib.parse.urlsplit(response.geturl()).scheme == "https", "Redirección insegura.")
        data = response.read(limit + 1)
    require(len(data) <= limit, "Archivo demasiado grande.")
    return data

def api(url):
    return json.loads(request(url, 16 * 1024 * 1024))

def catalog():
    manifest = api(MOJANG)
    return [safe_id(v["id"]) for v in manifest["versions"] if v["type"] == "release"]

def profile_files(root):
    return [root / n for n in ("launcher_profiles.json", "launcher_profiles_microsoft_store.json") if (root / n).is_file()]

def forge_versions(root, base):
    found = []
    for path in (root / "versions").glob("*/*.json"):
        try:
            data = read(path)
            if data.get("inheritsFrom") == base and "forge" in data.get("id", "").lower() and any(
                x.get("name", "").startswith("net.minecraftforge:") for x in data.get("libraries", [])
            ):
                found.append(safe_id(data["id"]))
        except (ValueError, OSError, TypeError, KeyError):
            continue
    return sorted(set(found))

def fabric_profile(base, ident):
    rows = api(f"{FABRIC}/{base}")
    stable = require(next((r["loader"]["version"] for r in rows if r["loader"]["stable"]), None),
                     "No hay Fabric estable para esta versión. Usa modo Clásico.")
    profile = api(f"{FABRIC}/{base}/{safe_id(stable)}/profile/json")
    require(profile.get("inheritsFrom") == base and profile.get("mainClass"), "Perfil Fabric inesperado.")
    profile.update(id=ident, jar=base, type="release")
    return profile

def classic_profile(base, ident):
    return {"id": ident, "inheritsFrom": base, "jar": base, "type": "release", "time": now(),
            "releaseTime": now(), "libraries": []}

def profile_id(base, mode):
    return f"PUNCH-{safe_id(base)}-{mode}"

def game_dir(root, base, mode):
    return root / "punch" / "instances" / profile_id(base, mode)

def options(game, preset, base):
    if preset == "unchanged":
        return
    distance, fps, vsync, fancy = {"fps": (6, 120, False, False), "balanced": (12, 120, False, True),
                                  "quality": (18, 144, True, True)}[preset]
    values = {"renderDistance": str(distance), "maxFps": str(fps), "enableVsync": str(vsync).lower()}
    if preset=="fps":
        values.update({"particles":"2","entityShadows":"false","mipmapLevels":"0","biomeBlendRadius":"0","simulationDistance":"5","clouds":"false"})
    # Legacy options use fancyGraphics; current versions use graphicsMode.
    if re.fullmatch(r"1\.(?:[0-9]|1[0-5])(?:\.\d+)?", base):
        values["fancyGraphics"] = str(fancy).lower()
    else:
        values["graphicsMode"] = "1" if fancy else "0"
    path = game / "options.txt"
    lines = path.read_text(encoding="utf-8").splitlines() if path.exists() else []
    if path.exists():
        shutil.copy2(path, path.with_name("options.txt.punch-backup"))
    path.write_text("\n".join([x for x in lines if x.partition(":")[0] not in values] +
                              [f"{k}:{v}" for k, v in values.items()]) + "\n", encoding="utf-8")

def project_versions(project, base, loader):
    query = urllib.parse.urlencode({"loaders": json.dumps([loader]), "game_versions": json.dumps([base])})
    return api(f"{MODRINTH}/project/{safe_id(project)}/version?{query}")

def resolve_mods(base, loader, projects, report):
    """Resolve only releases explicitly compatible with the game and loader; reject dependency conflicts."""
    chosen, visiting = {}, set()
    def visit(project=None, exact=None):
        if exact:
            row = api(f"{MODRINTH}/version/{safe_id(exact)}")
        else:
            if project in chosen:
                return
            rows = project_versions(project, base, loader)
            row = require(next((r for r in rows if r.get("version_type") == "release"), None),
                          f"No hay release compatible de {project} para {base}/{loader}. Desactiva el módulo.")
        pid, vid = row["project_id"], row["id"]
        require(base in row["game_versions"] and loader in row["loaders"], f"Dependencia incompatible: {pid}")
        if pid in chosen:
            require(not exact or chosen[pid]["id"] == vid, "Conflicto de versiones entre mods; reduce los módulos.")
            return
        require(pid not in visiting, "Dependencias circulares.")
        visiting.add(pid)
        chosen[pid] = row
        if project:
            chosen[project] = row
        for dep in row.get("dependencies", []):
            if dep.get("dependency_type") == "required":
                require(dep.get("version_id") or dep.get("project_id"), "Dependencia externa no soportada.")
                visit(dep.get("project_id"), dep.get("version_id"))
        visiting.remove(pid)
        report(f"Compatible: {row.get('name', pid)}")
    for project in sorted(set(projects), key=lambda p: (p != "iris", p == "sodium", p)):
        visit(project)
    result = {}
    for row in chosen.values():
        files = row["files"]
        f = require(next((f for f in files if f.get("primary") and f["filename"].endswith(".jar")), None)
                    or next((f for f in files if f["filename"].endswith(".jar")), None), "Mod sin archivo JAR.")
        filename = f["filename"]
        require(Path(filename).name == filename and re.fullmatch(r"[A-Za-z0-9_.+() -]+\.jar", filename)
                and not filename.startswith("."), "Nombre de mod inseguro.")
        require(urllib.parse.urlsplit(f["url"]).hostname == "cdn.modrinth.com", "CDN no autorizado.")
        digest = f["hashes"]["sha512"]
        require(re.fullmatch("[a-f0-9]{128}", digest), "Hash inválido.")
        require(filename not in result or result[filename]["hash"] == digest, "Colisión de mods.")
        result[filename] = {"url": f["url"], "hash": digest}
    return result

def digest(path):
    return hashlib.sha512(path.read_bytes()).hexdigest()

def sync_mods(game, wanted, report):
    mods = game / "mods"
    mods.mkdir(parents=True, exist_ok=True)
    ledger = game / ".punch-mods.json"
    old = read(ledger) if ledger.exists() else {}
    with tempfile.TemporaryDirectory(dir=game) as staging:
        staging = Path(staging)
        for name, item in wanted.items():
            target = mods / name
            if target.exists():
                if digest(target) == item["hash"]:
                    require(name in old, f"El mod {name} ya existe fuera de PUNCH. Muévelo temporalmente y vuelve a instalar.")
                    continue
                require(old.get(name) == digest(target), f"No se reemplazará un mod externo: {name}")
            report(f"Descargando {name}")
            data = request(item["url"])
            require(hashlib.sha512(data).hexdigest() == item["hash"], f"SHA-512 incorrecto: {name}")
            (staging / name).write_bytes(data)
        for name, value in old.items():
            require(Path(name).name == name and name.endswith(".jar"), "Registro de mods inválido.")
            path = mods / name
            if name not in wanted and path.is_file() and digest(path) == value:
                path.unlink()
        for path in staging.iterdir():
            os.replace(path, mods / path.name)
    write(ledger, {name: item["hash"] for name, item in wanted.items()})

