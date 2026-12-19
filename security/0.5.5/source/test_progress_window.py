import unittest
from progress_probe import parse_reply
from progress_window import Window,ProgressMonitor,is_progress_title

class ProgressTest(unittest.TestCase):
    def test_progress_probe_protocol(self):
        self.assertEqual(parse_reply("42|0"),(42,0))
        self.assertEqual(parse_reply("42|31"),(42,31))
        self.assertEqual(parse_reply("42|101"),(42,None))
        self.assertEqual(parse_reply("42|none"),(42,None))
        self.assertIsNone(parse_reply("unexpected"))
    def test_spanish_and_english_captions(self):
        for text in ("Por favor, esperá... - Prism Launcher 12.0.0","Por favor, espera… - Prism Launcher 12.0.0","Please wait... - Prism Launcher 12.0.0"):
            self.assertTrue(is_progress_title(text),text)
        for text in ("Microsoft account","Error - Prism Launcher 12.0.0","Prism Launcher 12.0.0","Minecraft","Please wait to sign in"):
            self.assertFalse(is_progress_title(text),text)
    def test_only_progress_can_be_minimized_and_restored(self):
        rows=[Window(1,"Por favor, esperá... - Prism Launcher 12.0.0",True,True,False),
              Window(2,"Microsoft",True,True,False),
              Window(3,"Please wait...",False,True,False)]
        minimized=[];restored=[]
        monitor=ProgressMonitor(lambda:rows,minimized.append,restored.append)
        monitor.tick();self.assertEqual(minimized,[1])
        rows[0]=Window(1,"Error - Prism Launcher 12.0.0",True,True,True)
        monitor.tick();self.assertEqual(restored,[1])
        rows[0]=Window(1,"Please wait...",True,True,False)
        monitor.tick();rows[0]=Window(1,"Please wait...",True,True,True)
        monitor.tick(show=True)
        self.assertEqual(restored,[1,1]);self.assertEqual(minimized,[1,1])

    @unittest.skipUnless(__import__('os').name=='nt','Windows native API')
    def test_windows_api_initialization_and_probe_script_syntax(self):
        import os,subprocess
        from pathlib import Path
        from progress_window import windows_monitor
        from progress_probe import SCRIPT
        monitor=windows_monitor(os.getpid())
        self.assertIsNotNone(monitor)
        try:monitor.tick(show=True)
        finally:monitor.close()
        shell=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32/WindowsPowerShell/v1.0/powershell.exe'
        proc=subprocess.run([str(shell),'-NoProfile','-NonInteractive','-Command',
            '$tokens=$null;$errors=$null;[System.Management.Automation.Language.Parser]::ParseInput(([Console]::In).ReadToEnd(),[ref]$tokens,[ref]$errors)|Out-Null;if($errors.Count){exit 1}'],
            input=SCRIPT,text=True,capture_output=True,timeout=20)
        self.assertEqual(proc.returncode,0,proc.stderr)
