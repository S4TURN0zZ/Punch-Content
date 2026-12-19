import json,tempfile,unittest
from pathlib import Path
from maintenance import cleanup,MaintenanceError

class MaintenanceTest(unittest.TestCase):
    def fixture(self,root):
        (root/"prism-data/instances/world/.minecraft/saves").mkdir(parents=True)
        (root/"prism-data/instances/world/.minecraft/saves/level.dat").write_text("world")
        for folder in ("prism-data","prism-engine"):
            (root/folder).mkdir(exist_ok=True)
            for n in ("accounts.json","accounts.json.bak","accounts.old.json"):
                (root/folder/n).write_text("FIXTURE_TOKEN")
        (root/"settings.json").write_text('{"provider":"prism","premium_name":"Player"}')
    def test_keep_clears_both_account_locations(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/"PunchClient";self.fixture(root)
            cleanup(root)
            self.assertFalse(list(root.rglob("accounts*")))
            self.assertFalse((root/"settings.json").exists())
            self.assertEqual((root/"prism-data/instances/world/.minecraft/saves/level.dat").read_text(),"world")
            cleanup(root)
    def test_full_removes_only_punch(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/"PunchClient";self.fixture(root)
            outside=Path(temp)/"PrismLauncher";outside.mkdir();(outside/"accounts.json").write_text("preserve")
            cleanup(root,True)
            self.assertFalse(root.exists());self.assertEqual((outside/"accounts.json").read_text(),"preserve")
    def test_reject_linked_root(self):
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)/"PunchClient";external=Path(temp)/"Other";external.mkdir()
            try:root.symlink_to(external,target_is_directory=True)
            except (OSError,NotImplementedError):self.skipTest("Symlinks unavailable")
            with self.assertRaises(MaintenanceError):cleanup(root,True)
            self.assertTrue(external.exists())
