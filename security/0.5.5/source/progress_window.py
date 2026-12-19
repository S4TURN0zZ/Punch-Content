"""Minimize only known progress dialogs of the Prism process launched by Punch."""
import re
import unicodedata
from dataclasses import dataclass

def is_progress_title(title):
    # Exact known progress dialog caption with optional official launcher suffix.
    title = unicodedata.normalize("NFC",title).casefold().strip()
    return bool(re.fullmatch(r"(?:please wait|por favor,? esper[aáe]|espera por favor)(?:\s*(?:\.\.\.|…))?(?:\s*[-–—]\s*prism launcher(?:\s+[\d.]+)?)?",title))

@dataclass(frozen=True)
class Window:
    handle:int
    title:str
    qt:bool
    visible:bool
    minimized:bool

class ProgressMonitor:
    def __init__(self,windows,minimize,restore):
        self.windows=windows; self.minimize=minimize; self.restore=restore
        self.managed=set(); self.progress_handle=None

    def tick(self,show=False):
        current={w.handle:w for w in self.windows()}
        self.progress_handle=next((w.handle for w in current.values() if w.qt and is_progress_title(w.title) and (w.visible or w.handle in self.managed)),None)
        for h in tuple(self.managed):
            w=current.get(h)
            if not w:
                self.managed.discard(h)
            elif show or not (w.qt and is_progress_title(w.title)):
                self.restore(h)
                self.managed.discard(h)
        if show:return
        for w in current.values():
            if w.qt and w.visible and not w.minimized and is_progress_title(w.title):
                self.minimize(w.handle)
                self.managed.add(w.handle)

def windows_monitor(pid):
    """All HWND operations check process ownership, including restore."""
    import os
    if os.name!="nt":return None
    import ctypes
    from ctypes import wintypes as w
    user32=ctypes.WinDLL("user32",use_last_error=True)
    callback=ctypes.WINFUNCTYPE(w.BOOL,w.HWND,w.LPARAM)
    def bind(name,types,restype):
        fn=getattr(user32,name);fn.argtypes=types;fn.restype=restype;return fn
    enum=bind("EnumWindows",[callback,w.LPARAM],w.BOOL)
    owner=bind("GetWindowThreadProcessId",[w.HWND,ctypes.POINTER(w.DWORD)],w.DWORD)
    get_text=bind("GetWindowTextW",[w.HWND,w.LPWSTR,ctypes.c_int],ctypes.c_int)
    get_class=bind("GetClassNameW",[w.HWND,w.LPWSTR,ctypes.c_int],ctypes.c_int)
    is_visible=bind("IsWindowVisible",[w.HWND],w.BOOL)
    is_iconic=bind("IsIconic",[w.HWND],w.BOOL)
    ancestor=bind("GetAncestor",[w.HWND,w.UINT],w.HWND)
    show_window=bind("ShowWindowAsync",[w.HWND,ctypes.c_int],w.BOOL)
    def owned(h):
        current=w.DWORD()
        return bool(owner(h,ctypes.byref(current))) and current.value==pid
    def list_windows():
        result=[]
        @callback
        def collect(h,_):
            if owned(h):
                t=ctypes.create_unicode_buffer(512);c=ctypes.create_unicode_buffer(128)
                get_text(h,t,len(t));get_class(h,c,len(c))
                result.append(Window(int(h),t.value,c.value.startswith("Qt"),bool(is_visible(h)),bool(is_iconic(h))))
            return True
        enum(collect,0)
        return result
    # Remove only the taskbar tab belonging to the progress dialog.
    # Failing to initialize Shell taskbar COM leaves ordinary minimization available.
    taskbar=None; com_initialized=False
    try:
        import uuid
        class GUID(ctypes.Structure):
            _fields_=[("data",ctypes.c_ubyte*16)]
            @classmethod
            def parse(cls,value):return cls.from_buffer_copy(uuid.UUID(value).bytes_le)
        ole=ctypes.OleDLL("ole32")
        ole.CoInitializeEx.argtypes=[ctypes.c_void_p,w.DWORD];ole.CoInitializeEx.restype=ctypes.c_long
        ole.CoCreateInstance.argtypes=[ctypes.POINTER(GUID),ctypes.c_void_p,w.DWORD,ctypes.POINTER(GUID),ctypes.POINTER(ctypes.c_void_p)];ole.CoCreateInstance.restype=ctypes.c_long
        ole.CoUninitialize.argtypes=[];ole.CoUninitialize.restype=None
        hr=ole.CoInitializeEx(None,2)
        com_initialized=hr in (0,1)
        obj=ctypes.c_void_p()
        clsid=GUID.parse("56FDF344-FD6D-11d0-958A-006097C9A090")
        iid=GUID.parse("56FDF342-FD6D-11d0-958A-006097C9A090")
        if ole.CoCreateInstance(ctypes.byref(clsid),None,1,ctypes.byref(iid),ctypes.byref(obj))>=0 and obj.value:
            table=ctypes.cast(obj,ctypes.POINTER(ctypes.POINTER(ctypes.c_void_p))).contents
            def method(i,*args,ret=ctypes.c_long):
                return ctypes.WINFUNCTYPE(ret,ctypes.c_void_p,*args)(table[i])
            if method(3)(obj)>=0:taskbar=(obj,method(4,w.HWND),method(5,w.HWND),method(2,ret=w.ULONG))
            else:method(2,ret=w.ULONG)(obj)
    except Exception:pass
    removed=set();owner_tabs=set()
    def remove_tab(h):
        if taskbar and owned(h):
            try:
                if taskbar[2](taskbar[0],h)>=0:removed.add(h)
            except Exception:pass
    def remove_owner(h):
        root=ancestor(h,3) # GA_ROOTOWNER
        if root and root!=h and owned(root) and (not is_visible(root) or is_iconic(root)):
            remove_tab(root)
            if root in removed:owner_tabs.add(root)
    def restore_tab(h):
        if h in removed and taskbar and owned(h):
            try:taskbar[1](taskbar[0],h)
            except Exception:pass
        removed.discard(h);owner_tabs.discard(h)
    def minimize(h):
        if not owned(h):return
        show_window(h,7)
        remove_tab(h);remove_owner(h)
    def restore(h):
        if not owned(h):removed.discard(h);return
        show_window(h,9)
        restore_tab(h)
        for root in tuple(owner_tabs):restore_tab(root)
    monitor=ProgressMonitor(list_windows,minimize,restore)
    original_tick=monitor.tick
    import time
    last_sweep=0
    def tick(show=False):
        nonlocal last_sweep
        original_tick(show)
        if not show and taskbar and time.monotonic()-last_sweep>1:
            last_sweep=time.monotonic()
            for h in tuple(monitor.managed):
                if owned(h) and is_iconic(h):
                    remove_tab(h);remove_owner(h)
            for root in tuple(owner_tabs):
                if not owned(root) or (is_visible(root) and not is_iconic(root)):restore_tab(root)
            for h in tuple(removed):
                if not owned(h):removed.discard(h)
    monitor.tick=tick
    def close():
        for h in tuple(removed):
            if h in owner_tabs:restore_tab(h)
            elif owned(h):restore(h)
            else:removed.discard(h)
        if taskbar:
            try:taskbar[3](taskbar[0])
            except Exception:pass
        if com_initialized:ole.CoUninitialize()
    monitor.close=close
    return monitor
