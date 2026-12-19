"""Build the original 1.8.9 HUD from local SRG-remapped Minecraft/Forge caches, using JDK 8+."""
import argparse, pathlib, subprocess, tempfile, zipfile, os
p=argparse.ArgumentParser()
p.add_argument("minecraft_srg",type=pathlib.Path)
p.add_argument("forge_srg",type=pathlib.Path)
p.add_argument("libraries",type=pathlib.Path)
a=p.parse_args()
here=pathlib.Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as tmp:
    t=pathlib.Path(tmp)
    jars=[a.minecraft_srg,a.forge_srg,*a.libraries.rglob("*.jar")]
    cp=os.pathsep.join(str(x.resolve()) for x in jars)
    arg=t/"compile.txt"
    arg.write_text('-source 8\n-target 8\n-proc:none\n-classpath\n"'+cp.replace("\\","/")+'"\n-d\n"'+str(t).replace("\\","/")+'"\n"'+str(here/"legacy/punch/legacy/PunchLegacy.java").replace("\\","/")+'"')
    subprocess.run(["javac","@"+str(arg)],check=True)
    with zipfile.ZipFile(here.parent/"bundled/punch-hud-1.8.9.jar","w",zipfile.ZIP_DEFLATED) as z:
        for f in t.rglob("*.class"):z.write(f,f.relative_to(t).as_posix())
        z.writestr("mcmod.info",'[{"modid":"punchlegacy","name":"Punch Client Legacy HUD","version":"0.4.0","mcversion":"1.8.9","clientSideOnly":true}]')
