import base64,io,json,tempfile,unittest
from pathlib import Path
from PIL import Image
from prism_profile import DisplayCache,display_profiles

class PrismProfileTest(unittest.TestCase):
    def test_public_metadata_and_skin_never_include_secrets(self):
        b=io.BytesIO();Image.new("RGBA",(64,64),(25,75,125,255)).save(b,format="PNG")
        skin=base64.b64encode(b.getvalue()).decode()
        a={"type":"MSA","active":True,"profile":{"name":"PunchPlayer","id":"a"*32,"skin":{"data":skin,"variant":"SLIM"},"secret":"PRIVATE"},"entitlement":{"canPlayMinecraft":True},"msa":{"token":"SECRET_TOKEN"}}
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"accounts.json"
            p.write_text(json.dumps({"formatVersion":3,"accounts":[a,{**a,"type":"Offline","profile":{"name":"OfflineUser","id":"b"*32}}]}))
            profiles=display_profiles(p)
            self.assertEqual([x["name"] for x in profiles],["PunchPlayer"])
            self.assertNotIn("SECRET_TOKEN",str(profiles))
            cache=DisplayCache();cache.update(p,"",True);rev,state=cache.snapshot()
            self.assertEqual(state["name"],"PunchPlayer");self.assertTrue(state["skin"]["head"].startswith("data:image/png;base64,"))
            self.assertNotIn("PRIVATE",str(state));self.assertNotIn("SECRET_TOKEN",str(state))
            cache.update(p,"MissingAccount",True)
            self.assertEqual(cache.snapshot()[1]["name"],"")
            cache.update(p,"",False);self.assertEqual(cache.snapshot()[1],{"name":"","skin":{},"names":[]})
    def test_invalid_or_unowned_profile_is_ignored(self):
        with tempfile.TemporaryDirectory() as t:
            p=Path(t)/"accounts.json";p.write_text(json.dumps({"formatVersion":3,"accounts":[{"type":"MSA","entitlement":{"canPlayMinecraft":False},"profile":{"id":"a"*32,"name":"Tester"}}]}))
            self.assertEqual(display_profiles(p),[])
