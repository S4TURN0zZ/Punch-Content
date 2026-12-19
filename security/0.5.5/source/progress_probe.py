"""Read the actual Qt progress bar via Windows UI Automation; never estimate."""
import base64, os, subprocess, threading, time
from pathlib import Path

SCRIPT=r"""
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$cond=[System.Windows.Automation.PropertyCondition]::new([System.Windows.Automation.AutomationElement]::ControlTypeProperty,[System.Windows.Automation.ControlType]::ProgressBar)
while (($line=[Console]::ReadLine()) -ne $null) {
  $parts=$line.Split('|')
  $answer='none'
  try {
    $hwnd=[IntPtr]([Int64]$parts[0]);$pidExpected=[int]$parts[1]
    $root=[System.Windows.Automation.AutomationElement]::FromHandle($hwnd)
    if ($root.Current.ProcessId -eq $pidExpected) {
      $bars=$root.FindAll([System.Windows.Automation.TreeScope]::Descendants,$cond)
      $bar=$null
      # Qt's globalProgressBar precedes the per-download bars in ProgressDialog.ui.
      foreach($b in $bars) { if($b.Current.AutomationId -match '(^|[./:])globalProgressBar$'){ $bar=$b;break } }
      if ($null -eq $bar -and $bars.Count -gt 0){$bar=$bars.Item(0)}
      if ($null -ne $bar) {
        $pattern=$null
        if ($bar.TryGetCurrentPattern([System.Windows.Automation.RangeValuePattern]::Pattern,[ref]$pattern)) {
          $min=$pattern.Current.Minimum;$max=$pattern.Current.Maximum;$value=$pattern.Current.Value
          if ($max -gt $min -and $value -ge $min -and $value -le $max) {
            $answer=[string][int][Math]::Round(100*($value-$min)/($max-$min))
          }
        } elseif ($bar.TryGetCurrentPattern([System.Windows.Automation.ValuePattern]::Pattern,[ref]$pattern)) {
          $v=$pattern.Current.Value
          if ($v -match '^\s*(\d{1,3})\s*%\s*$' -and [int]$Matches[1] -le 100){$answer=$Matches[1]}
        }
      }
    }
  } catch {}
  [Console]::WriteLine($parts[0]+'|'+$answer)
}
"""
def parse_reply(line):
    parts=line.strip().split('|')
    if len(parts)!=2 or not parts[0].isdigit() or len(parts[0])>20:return None
    value=int(parts[1]) if parts[1].isdigit() and len(parts[1])<=3 else None
    return int(parts[0]),value if value is not None and 0<=value<=100 else None

class Probe:
    def __init__(self,pid):
        self.pid=pid;self.proc=None;self.lock=threading.Lock();self.pending=False
        self.latest=None;self.last_query=0
        if os.name!='nt':return
        shell=Path(os.environ.get('SystemRoot',r'C:\Windows'))/'System32/WindowsPowerShell/v1.0/powershell.exe'
        code=base64.b64encode(SCRIPT.encode('utf-16le')).decode('ascii')
        self.proc=subprocess.Popen([str(shell),'-NoLogo','-NoProfile','-NonInteractive','-EncodedCommand',code],
            stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.DEVNULL,text=True,encoding='utf-8',errors='replace',
            creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
        threading.Thread(target=self._reader,daemon=True).start()
    def _reader(self):
        try:
            for line in self.proc.stdout:
                reply=parse_reply(line)
                with self.lock:
                    self.pending=False
                    if reply:self.latest=(*reply,time.monotonic())
        except Exception:pass
    def tick(self,handle):
        if not self.proc or self.proc.poll() is not None or handle is None:return None
        with self.lock:
            now=time.monotonic()
            if not self.pending and now-self.last_query>=1:
                self.pending=True;self.last_query=now
                try:self.proc.stdin.write(f'{handle}|{self.pid}\n');self.proc.stdin.flush()
                except (OSError,ValueError):self.pending=False
            row=self.latest
            return row[1] if row and row[0]==handle and now-row[2]<4 else None
    def close(self):
        if self.proc:
            try:
                if self.proc.poll() is None:self.proc.terminate();self.proc.wait(timeout=2)
            except Exception:
                try:self.proc.kill();self.proc.wait(timeout=2)
                except Exception:pass
