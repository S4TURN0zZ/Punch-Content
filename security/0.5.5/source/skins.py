"""Build front-facing pixel art previews from the active Microsoft profile skin, in memory."""
import io,base64,re,urllib.parse
from PIL import Image
from modpack import request

def data_uri(img):
    b=io.BytesIO();img.save(b,format="PNG")
    return "data:image/png;base64,"+base64.b64encode(b.getvalue()).decode()

def render(data,slim=False):
    skin=Image.open(io.BytesIO(data))
    if skin.size not in ((64,64),(64,32)):raise ValueError("Invalid skin")
    skin=skin.convert("RGBA");head=skin.crop((8,8,16,16));head.alpha_composite(skin.crop((40,8,48,16)))
    out=Image.new("RGBA",(16,32))
    out.alpha_composite(head,(4,0))
    def part(box,overlay,xy,mirror=False):
        im=skin.crop(box)
        if overlay and skin.height==64:im.alpha_composite(skin.crop(overlay))
        if mirror:im=im.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
        out.alpha_composite(im,xy)
    w=3 if slim else 4
    part((20,20,28,32),(20,36,28,48),(4,8))
    part((44,20,44+w,32),(44,36,44+w,48),(4-w,8))
    part((36,52,36+w,64),(52,52,52+w,64),(12,8)) if skin.height==64 else part((44,20,44+w,32),None,(12,8),True)
    part((4,20,8,32),(4,36,8,48),(4,20))
    part((20,52,24,64),(4,52,8,64),(8,20)) if skin.height==64 else part((4,20,8,32),None,(8,20),True)
    return {"head":data_uri(head.resize((64,64),Image.Resampling.NEAREST)),"body":data_uri(out.resize((128,256),Image.Resampling.NEAREST))}
def profile(data):
    active=next((s for s in data.get("skins",[]) if s.get("state")=="ACTIVE"),None)
    if not active:return {}
    parsed=urllib.parse.urlsplit(active.get("url",""))
    if parsed.hostname!="textures.minecraft.net" or not re.fullmatch(r"/texture/[0-9a-f]{32,128}",parsed.path):return {}
    try:return render(request("https://textures.minecraft.net"+parsed.path,1024*1024),active.get("variant")=="SLIM")
    except Exception:return {}
