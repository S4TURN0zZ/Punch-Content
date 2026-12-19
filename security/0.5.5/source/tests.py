import os,tempfile,unittest,io,zipfile,json
from pathlib import Path
from unittest.mock import patch
tmp=tempfile.TemporaryDirectory()
os.environ["PUNCH_HOME"]=tmp.name
import main as app
import engine as e
import feed
import device_auth as da
import time,threading
from unittest.mock import Mock

class LauncherTest(unittest.TestCase):
    def setUp(self):
        app.cfg=e.validate({}); app.account=None;app.auth_cancel.clear();app.job.update(busy=False,error=False);app.job.pop("login",None)
    def test_settings_and_offline(self):
        data=app.action("local",{"name":"PunchTester"})
        self.assertEqual(data["cfg"]["name"],"PunchTester")
        self.assertNotIn("access_token",str(data))
        self.assertEqual(e.read(app.settings,{})["name"],"PunchTester")
        for d in ({"name":"x"},{"version":"../test"},{"ram":0},{"client":"secret"},{"repo":"https://other.com"}):
            with self.assertRaises((e.Problem,ValueError)):app.action("save",d)
    def test_legacy(self):
        c=e.validate({"version":"1.8.9","mode":"classic","modules":["hud"]})
        self.assertEqual(c["modules"],[])
    def test_launch_args(self):
        c=e.validate({"version":"1.8.9","mode":"classic","name":"PunchTester"})
        e.write(e.meta("1.8.9"),{"id":"1.8.9"});(e.VERS/"1.8.9/1.8.9.jar").touch()
        e.write(e.instance(c)/".punch.json",{"launch":"1.8.9","modules":[]})
        with patch.object(e.mc.command,"get_minecraft_command",return_value=["java","--userType","msa"]) as cmd:
            self.assertEqual(e.java_command(c,None)[-1],"legacy")
            options=cmd.call_args.args[2];self.assertEqual(options["token"],"0");self.assertEqual(options["username"],"PunchTester")
    def test_premium_memory(self):
        app.account={"name":"Tester","id":"id","access_token":"TOKEN_SECRET"}
        self.assertNotIn("TOKEN_SECRET",str(app.state()))
        self.assertNotIn("TOKEN_SECRET",app.settings.read_text() if app.settings.exists() else "")
        app.action("logout",{})
        self.assertIsNone(app.account)
    def test_import(self):
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:z.writestr("pack.mcmeta","{}")
        e.import_zip(app.cfg,"resourcepacks","MyPack.zip",b.getvalue())
        with self.assertRaises(e.Problem):e.import_zip(app.cfg,"resourcepacks","../a.zip",b.getvalue())
    def test_feed(self):
        manifest=feed.load();self.assertTrue(manifest["news"])
        for name in feed.files(manifest): self.assertTrue(feed.png(feed.image(name).read_bytes()))
        with self.assertRaises(e.Problem):feed.name("../hack.png")
        with self.assertRaises(e.Problem):feed.png(b"bad")
    def test_feed_sync(self):
        manifest=feed.load()
        def req(url,*a):
            name=url.rsplit("/",1)[-1]
            return (json.dumps(manifest).encode() if name=="manifest.json" else (feed.LOCAL/name).read_bytes()),"etag"
        with patch.object(feed,"fetch",side_effect=req):
            self.assertEqual(feed.sync(app.cfg,lambda _:None),manifest)
        self.assertTrue((feed.CACHE/manifest["hero"]["image"]).exists())
    def test_feed_auto_revision_and_offline_cache(self):
        manifest=feed.load()
        def download(url,limit,etag):
            name=url.rsplit("/",1)[-1]
            if etag:return None,etag
            return (json.dumps(manifest).encode() if name=="manifest.json" else (feed.LOCAL/name).read_bytes()),"v1"
        feed.etags.clear()
        with patch.object(feed,"fetch",side_effect=download):
            feed.sync(app.cfg,lambda _:None)
            start=feed.revision
            feed.sync(app.cfg,lambda _:None)
            self.assertEqual(feed.revision,start)
        target=manifest["hero"]["image"]
        def changed(url,limit,etag):
            if url.endswith("/"+target):return (feed.LOCAL/"mods.png").read_bytes(),"v2"
            return None,etag
        with patch.object(feed,"fetch",side_effect=changed):
            feed.sync(app.cfg,lambda _:None)
            self.assertEqual(feed.revision,start+1)
        with patch.object(feed,"fetch",side_effect=OSError("offline")),self.assertRaises(OSError):
            feed.sync(app.cfg,lambda _:None)
        self.assertEqual(feed.load(),manifest);self.assertEqual(feed.revision,start+1)
    def test_device_code_uses_punch_application(self):
        c=e.validate({"client":"","provider":"prism"})
        self.assertEqual(c["client"],e.CHANNEL["client"])
        self.assertEqual(c["provider"],"prism")
        response={"device_code":"private-device-code","user_code":"ABCD1234","verification_uri":"https://www.microsoft.com/link","expires_in":900,"interval":5}
        with patch.object(da,"request",return_value=(200,response)) as call:
            d=da.begin(c["client"])
            self.assertEqual(call.call_args.args,("POST",da.DEVICE))
            self.assertEqual(call.call_args.kwargs["data"],{"client_id":c["client"],"scope":da.SCOPE})
            self.assertEqual(d.public()["code"],"ABCD1234")
            self.assertNotIn("private-device-code",str(d.public()))
        for bad in ("https://evil.example/link","https://www.microsoft.com.evil.test/link","http://www.microsoft.com/link","https://www.microsoft.com@evil.test/link","https://www.microsoft.com/link?redirect=https://evil.test"):
            with patch.object(da,"request",return_value=(200,{**response,"verification_uri":bad})), self.assertRaises(e.Problem):da.begin(c["client"])
    def test_poll_waits_and_cancels(self):
        d=da.Device("fixture","ABCD1234","https://www.microsoft.com/link",time.monotonic()+900,time.time()+900,5)
        cancel=Mock();cancel.wait.return_value=False;cancel.is_set.return_value=False
        with patch.object(da,"request",side_effect=[(400,{"error":"authorization_pending"}),(400,{"error":"slow_down"}),(200,{"access_token":"TEST_MS_TOKEN"})]) as req:
            self.assertEqual(da.poll(e.CHANNEL["client"],d,cancel)["access_token"],"TEST_MS_TOKEN")
            self.assertEqual([c.args[0] for c in cancel.wait.call_args_list],[5,5,10]);self.assertEqual(req.call_args.kwargs["data"]["device_code"],"fixture")
        cancel.wait.return_value=True
        with self.assertRaises(da.Cancelled):da.poll(e.CHANNEL["client"],d,cancel)
        cancel.wait.return_value=False
        with patch.object(da,"request",return_value=(400,{"error":"authorization_declined"})),self.assertRaisesRegex(e.Problem,"rechazado"):da.poll(e.CHANNEL["client"],d,cancel)
        expired=da.Device("fixture","ABCD1234","https://www.microsoft.com/link",time.monotonic()-1,time.time()-1,5)
        with self.assertRaisesRegex(e.Problem,"caducó"):da.poll(e.CHANNEL["client"],expired,cancel)
    def test_minecraft_exchange_requires_verified_profile(self):
        ms={"access_token":"MS_FIXTURE","refresh_token":"REFRESH_FIXTURE"}
        xbl=(200,{"Token":"XBL_FIXTURE"});xsts=(200,{"Token":"XSTS_FIXTURE","DisplayClaims":{"xui":[{"uhs":"12345","xid":"1234"}]}})
        mc=(200,{"access_token":"MC_FIXTURE","expires_in":86400});profile=(200,{"name":"PunchTester","id":"a"*32})
        with patch.object(da,"request",side_effect=[xbl,xsts,mc,profile]) as req:
            data=da.exchange(ms);self.assertEqual(data["name"],"PunchTester");self.assertEqual(data["access_token"],"MC_FIXTURE");self.assertEqual(data["xuid"],"1234")
            self.assertEqual(req.call_args_list[-1].kwargs["headers"],{"Authorization":"Bearer MC_FIXTURE"})
        with patch.object(da,"request",side_effect=[xbl,xsts,(403,{})]),self.assertRaisesRegex(e.Problem,"403"):da.exchange(ms)
        with patch.object(da,"request",side_effect=[xbl,xsts,mc,(404,{})]),self.assertRaisesRegex(e.Problem,"perfil"):da.exchange(ms)
    def test_login_flow_and_migration_preserve_offline(self):
        app.action("local",{"name":"PunchTester"})
        old=e.instance(app.cfg);(old/"offline-world-check.txt").write_text("keep")
        with patch.object(app.prism_bridge,"manager") as manager, patch.object(app.prism_profile,"display_profiles",return_value=[{"name":"PunchPlayer","active":True}]):
            app.work("login")
            manager.assert_called_once()
        self.assertTrue(app.state()["premium"]);self.assertEqual(app.state()["account"],"")
        shared=app.prism_bridge.shared_game(app.cfg,lambda _:None)
        self.assertNotEqual(shared,old)
        self.assertEqual((shared/"offline-world-check.txt").read_text(),"keep")
        self.assertEqual((old/"offline-world-check.txt").read_text(),"keep")
        app.action("local",{"name":"PunchTester"})
        self.assertFalse(app.state()["premium"]);self.assertEqual(e.instance(app.cfg),shared)
        self.assertEqual(app.prism_bridge.shared_game(app.cfg,lambda _:None),shared)
    def test_canceled_login_and_offline_account_switch(self):
        app.action("local",{"name":"PunchTester"})
        with patch.object(app.prism_bridge,"manager"),patch.object(app.prism_profile,"display_profiles",return_value=[]):
            app.work("login")
        self.assertFalse(app.state()["premium"])
        self.assertEqual(app.state()["cfg"]["name"],"PunchTester")
        self.assertTrue(app.job["error"])
        with patch.object(app.profiles,"snapshot",return_value=(0,{"name":"PunchPlayer","skin":{},"names":["PunchPlayer"]})):
            self.assertEqual(app.state()["premium_profiles"],["PunchPlayer"])
            self.assertEqual(app.state()["account"],"")
            self.assertRaises(e.Problem,app.action,"premium",{"premium_name":"UnknownPlayer"})
            self.assertTrue(app.action("premium",{"premium_name":"PunchPlayer"})["premium"])
            self.assertFalse(app.action("logout",{})["premium"])

    def test_background_engine_progress_and_offline(self):
        app.engine_init.update(busy=True,error=False)
        with patch.object(app.prism_bridge,"ensure",side_effect=lambda report:report("Descargando",5,10)):
            app.engine_worker()
        self.assertFalse(app.engine_init["busy"])
        self.assertEqual(app.engine_init["status"],"Motor listo")
        with patch.object(app.prism_bridge,"ensure",side_effect=OSError("offline")):
            app.engine_worker()
        self.assertTrue(app.engine_init["error"])
        self.assertEqual(app.action("local",{"name":"OfflineUser"})["cfg"]["name"],"OfflineUser")
        app.engine_init.update(busy=False,error=False)

    def test_prism_download_reports_actual_bytes(self):
        bridge=app.prism_bridge
        class Response(io.BytesIO):
            def geturl(self):return "https://github.com/file.zip"
        calls=[]
        with patch.object(bridge.urllib.request,"urlopen",return_value=Response(b"123456")):
            self.assertEqual(bridge.download_asset("https://github.com/file.zip",6,lambda *a:calls.append(a)),b"123456")
        self.assertEqual(calls[-1][1:],(6,6))
        with patch.object(bridge.urllib.request,"urlopen",return_value=Response(b"123456")):
            with self.assertRaises(e.Problem):bridge.download_asset("https://github.com/file.zip",5,lambda *a:None)

    def test_prism_profiles_and_command(self):
        bridge=app.prism_bridge
        c=e.validate({"version":"1.8.9","mode":"forge","provider":"prism"})
        self.assertEqual(bridge.components(c)["components"][-1]["version"],"11.15.1.1902")
        self.assertEqual(bridge.command(Path("prismlauncher.exe"),"example")[-2:],["--launch","example"])
        self.assertNotIn("--offline",bridge.command(Path("prismlauncher.exe"),"example"))
        self.assertEqual(bridge.command(Path("prismlauncher.exe"),"example","PunchPlayer")[-2:],["--profile","PunchPlayer"])
        with patch.object(app.profiles,"snapshot",return_value=(0,{"name":"PunchPlayer","skin":{},"names":["PunchPlayer"]})):
            self.assertEqual(app.action("premium",{"premium_name":"PunchPlayer"})["cfg"]["premium_name"],"PunchPlayer")
        c=e.validate({"version":"1.21.1","mode":"fabric","provider":"prism"})
        self.assertEqual(bridge.components(c,"0.16.10")["components"][-1]["uid"],"net.fabricmc.fabric-loader")
    def test_prism_prepare_vanilla_reuses_shared_data(self):
        bridge=app.prism_bridge
        c=e.validate({"version":"1.12.2","mode":"classic","provider":"prism"})
        original=e.instance(c)
        (original/"saves").mkdir();(original/"saves/world.txt").write_text("world")
        e.write(e.HOME/"catalog.json",["1.12.2"])
        with patch.object(bridge,"assert_closed"):
            shared=bridge.prepare(c,lambda _:None)
        self.assertTrue(bridge.ready(c))
        self.assertEqual(e.instance({**c,"provider":"local"}),shared)
        self.assertEqual((shared/"saves/world.txt").read_text(),"world")
        self.assertEqual((original/"saves/world.txt").read_text(),"world")
        self.assertEqual(e.read(shared.parent/"mmc-pack.json",{})["components"][0]["version"],"1.12.2")
    def test_prism_asset_validation(self):
        bridge=app.prism_bridge
        name="PrismLauncher-Windows-MSVC-Portable-12.0.0.zip"
        asset={"name":name,"browser_download_url":"https://github.com/PrismLauncher/PrismLauncher/releases/download/12.0.0/"+name,"digest":"sha256:"+"a"*64,"size":2048}
        self.assertEqual(bridge.asset_for({"tag_name":"12.0.0","assets":[asset]},"x64")[1],"a"*64)
        with self.assertRaises(e.Problem):bridge.asset_for({"tag_name":"12.0.0","assets":[{**asset,"digest":""}]},"x64")
        data=io.BytesIO()
        with zipfile.ZipFile(data,"w") as z:z.writestr("../escape","bad")
        with self.assertRaises(e.Problem):bridge.extract_portable(data.getvalue(),e.HOME/"invalid-zip")
    def test_real_premium_launch_options(self):
        c=e.validate({"version":"1.8.9","mode":"classic","name":"OfflineTester"})
        e.write(e.meta("1.8.9"),{"id":"1.8.9"});(e.VERS/"1.8.9/1.8.9.jar").touch();e.write(e.instance(c)/".punch.json",{"launch":"1.8.9","modules":[]})
        with patch.object(e.mc.command,"get_minecraft_command",return_value=["java","--userType","legacy"]) as cmd:
            self.assertEqual(e.java_command(c,{"name":"PremiumTester","id":"a"*32,"access_token":"MCTOKEN"})[-1],"msa")
            self.assertEqual(cmd.call_args.args[2]["token"],"MCTOKEN");self.assertEqual(cmd.call_args.args[2]["username"],"PremiumTester")
    def test_legacy_hud_bundle_and_content_channel(self):
        c=e.validate({"version":"1.8.9","mode":"forge","repo":"S4TURN0zZ/KO-Client","branch":"punch-launcher-beta"})
        self.assertTrue(e.legacy_hud(c))
        self.assertEqual(c["repo"],"S4TURN0zZ/Punch-Content")
        self.assertEqual(c["branch"],"main")
        with zipfile.ZipFile(e.APP/"bundled"/"punch-hud-1.8.9.jar") as z:
            self.assertIn("punch/legacy/PunchLegacy.class",z.namelist())
            self.assertEqual(z.read("punch/legacy/PunchLegacy.class")[6:8],bytes([0,52]))
        with self.assertRaises(e.Problem):e.import_optifine(c,"bad.jar",b"bad")
        with self.assertRaises(e.Problem):e.import_optifine(c,"OptiFine_1.8.9_HD_U_M5.jar",b"bad")
    def test_optifine_import_toggle(self):
        c=e.validate({"version":"1.8.9","mode":"forge"})
        name="OptiFine_1.8.9_HD_U_M5.jar"
        b=io.BytesIO()
        with zipfile.ZipFile(b,"w") as z:z.writestr("optifine/OptiFineForgeTweaker.class",b"fixture")
        target=e.instance(c)/"mods"/name
        target.unlink(missing_ok=True)
        target.with_name(name+".disabled").unlink(missing_ok=True)
        e.import_optifine(c,name,b.getvalue())
        self.assertTrue(target.is_file())
        e.toggle_mod(c,name)
        self.assertFalse(target.exists())
        with self.assertRaises(e.Problem):e.import_optifine(c,name,b.getvalue())
        e.toggle_mod(c,name+".disabled")
        self.assertTrue(target.is_file())
        target.unlink()

    def test_hud_bundle(self):
        with zipfile.ZipFile(e.APP/"bundled"/"punch-hud-1.21.1.jar") as z:
            self.assertIn("punch/Punch.class",z.namelist())
            self.assertEqual(json.loads(z.read("fabric.mod.json"))["id"],"punch_hud")
        self.assertTrue(e.hud_supported(e.validate({})))
        self.assertFalse(e.hud_supported(e.validate({"version":"1.8.9","mode":"classic"})))
    def test_module_config(self):
        c=e.validate({"mode":"fabric","modules":["hud","hud","performance"]})
        self.assertEqual(c["modules"],["hud","performance"])
        with self.assertRaises(e.Problem):e.validate({"modules":["unknown"]})

if __name__=="__main__":unittest.main()
