"""Wake the local media scanner on directory changes, with a polling fallback."""
import os


class Changes:
    def __init__(self):
        self.handles={}
        if os.name!='nt':
            return
        import ctypes as ct
        from ctypes import wintypes as wt
        self.ct=ct
        kernel=ct.WinDLL('kernel32',use_last_error=True)
        self.open=kernel.FindFirstChangeNotificationW
        self.open.argtypes=[wt.LPCWSTR,wt.BOOL,wt.DWORD]
        self.open.restype=wt.HANDLE
        self.close_handle=kernel.FindCloseChangeNotification
        self.arm=kernel.FindNextChangeNotification
        for f in (self.arm,self.close_handle):
            f.argtypes=[wt.HANDLE]
            f.restype=wt.BOOL
        self.wait_many=kernel.WaitForMultipleObjects
        self.wait_many.argtypes=[wt.DWORD,ct.POINTER(wt.HANDLE),wt.BOOL,wt.DWORD]
        self.wait_many.restype=wt.DWORD

    def close(self):
        while self.handles:
            self.close_handle(self.handles.popitem()[1])

    def refresh(self,roots):
        if os.name!='nt':
            return
        for path in list(self.handles):
            if path not in roots:
                self.close_handle(self.handles.pop(path))
        for path in roots[:64]:
            if path not in self.handles:
                handle=self.open(str(path),False,0x01|0x08|0x10)
                if handle and handle!=self.ct.c_void_p(-1).value:
                    self.handles[path]=handle

    def wait(self,stop,pending):
        if not self.handles:
            stop.wait(.035 if pending else .18)
            return
        keys=list(self.handles)
        values=(self.ct.c_void_p*len(keys))(*self.handles.values())
        i=self.wait_many(len(keys),values,False,30 if pending else 300)
        if i<len(keys):
            if not self.arm(values[i]):
                self.close_handle(self.handles.pop(keys[i]))
            stop.wait(.012)  # coalesce a burst of CEF data and index updates
        elif i!=258:  # WAIT_TIMEOUT
            self.close()
            stop.wait(.05)
