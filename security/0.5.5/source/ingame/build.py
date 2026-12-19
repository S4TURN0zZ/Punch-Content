"""Compile against a local 1.21.1 Fabric intermediary cache and official downloaded dependencies."""
import argparse, pathlib, subprocess, tempfile, zipfile
p=argparse.ArgumentParser();p.add_argument("minecraft",type=pathlib.Path);p.add_argument("profile",type=pathlib.Path);args=p.parse_args()
here=pathlib.Path(__file__).resolve().parent
game=next(args.profile.glob(".fabric/remappedJars/minecraft-1.21.1-*/client-intermediary.jar"))
api=next((args.profile/"mods").glob("fabric-api-*.jar"))
with tempfile.TemporaryDirectory() as tmp:
 t=pathlib.Path(tmp);classes=t/"classes";classes.mkdir()
 with zipfile.ZipFile(api) as z:
  for name in z.namelist():
   if name.startswith("META-INF/jars/") and name.endswith(".jar"):(t/pathlib.Path(name).name).write_bytes(z.read(name))
 jars=[game,*args.minecraft.glob("libraries/**/*.jar"),*t.glob("*.jar")]
 import os
 # javac @argfile avoids Windows command-line length limitations
 cp=os.pathsep.join(str(x.resolve()) for x in jars)
 arg=t/"javac.txt";arg.write_text('-proc:none\n--release\n21\n-classpath\n"'+cp.replace("\\","/")+'"\n-d\n"'+str(classes).replace("\\","/")+'"\n'+'\n'.join('"'+str(x).replace("\\","/")+'"' for x in (here/"src").glob("**/*.java")))
 subprocess.run(["javac","@"+str(arg)],check=True)
 dest=here.parent/"bundled"/"punch-hud-1.21.1.jar"
 with zipfile.ZipFile(dest,"w",zipfile.ZIP_DEFLATED) as z:
  for x in classes.rglob("*.class"):z.write(x,x.relative_to(classes).as_posix())
  for x in (here/"resources").glob("*.json"):z.write(x,x.name)
 print(dest)
