"""Win32 window primitives for Dockless. No audio/session file changes or code injection."""
import argparse
import ctypes as C
from ctypes import wintypes as W
import json
import os
from pathlib import Path
import subprocess
import sys
import time

if os.name != "nt":
    raise SystemExit("Windows only")
u = C.WinDLL("user32", use_last_error=True)
k = C.WinDLL("kernel32", use_last_error=True)
HWND = W.HWND
DWORD = W.DWORD
LP = C.c_ssize_t
CB = C.WINFUNCTYPE(W.BOOL, HWND, W.LPARAM)
WS_CHILD = 0x40000000
WS_POPUP = 0x80000000
WS_EX_MDICHILD = 0x40
CAPTION = 0x00C00000
THICKFRAME = 0x00040000
SYSMENU = 0x00080000
GWL_STYLE = -16
GWL_EXSTYLE = -20
SWP_NOZORDER = 4
SWP_NOACTIVATE = 16
SWP_FRAMECHANGED = 32

def api(dll, name, restype, *args):
    f = getattr(dll, name)
    f.restype, f.argtypes = restype, list(args)
    return f

enum_windows = api(u, "EnumWindows", W.BOOL, CB, W.LPARAM)
enum_children = api(u, "EnumChildWindows", W.BOOL, HWND, CB, W.LPARAM)
get_pid = api(u, "GetWindowThreadProcessId", DWORD, HWND, C.POINTER(DWORD))
get_text = api(u, "GetWindowTextW", C.c_int, HWND, W.LPWSTR, C.c_int)
get_class = api(u, "GetClassNameW", C.c_int, HWND, W.LPWSTR, C.c_int)
get_parent = api(u, "GetParent", HWND, HWND)
is_window = api(u, "IsWindow", W.BOOL, HWND)
is_visible = api(u, "IsWindowVisible", W.BOOL, HWND)
is_zoomed = api(u, "IsZoomed", W.BOOL, HWND)
is_iconic = api(u, "IsIconic", W.BOOL, HWND)
get_rect = api(u, "GetWindowRect", W.BOOL, HWND, C.POINTER(W.RECT))
screen_to_client = api(u, "ScreenToClient", W.BOOL, HWND, C.POINTER(W.POINT))
get_long = api(u, "GetWindowLongPtrW", LP, HWND, C.c_int)
set_long = api(u, "SetWindowLongPtrW", LP, HWND, C.c_int, LP)
set_parent = api(u, "SetParent", HWND, HWND, HWND)
set_pos = api(u, "SetWindowPos", W.BOOL, HWND, HWND, C.c_int, C.c_int, C.c_int, C.c_int, C.c_uint)
open_process = api(k, "OpenProcess", W.HANDLE, DWORD, W.BOOL, DWORD)
query_image = api(k, "QueryFullProcessImageNameW", W.BOOL, W.HANDLE, DWORD, W.LPWSTR, C.POINTER(DWORD))
close_handle = api(k, "CloseHandle", W.BOOL, W.HANDLE)

def pid_of(h):
    p = DWORD()
    get_pid(h, C.byref(p))
    return p.value

def string(fn, h):
    b = C.create_unicode_buffer(512)
    fn(h, b, len(b))
    return b.value

def style(h, index):
    C.set_last_error(0)
    x = get_long(h, index)
    if not x and C.get_last_error():
        raise C.WinError(C.get_last_error())
    return x & 0xFFFFFFFF

def rect(h):
    r = W.RECT()
    if not get_rect(h, C.byref(r)):
        raise C.WinError(C.get_last_error())
    return [r.left, r.top, r.right-r.left, r.bottom-r.top]

def image_path(pid):
    p = open_process(0x1000, False, pid) # PROCESS_QUERY_LIMITED_INFORMATION
    if not p:
        return ""
    try:
        b = C.create_unicode_buffer(32768)
        n = DWORD(len(b))
        return b.value if query_image(p, 0, b, C.byref(n)) else ""
    finally:
        close_handle(p)

def pro_tools_pid(pid):
    return Path(image_path(pid)).name.casefold() == "protools.exe"

def windows(pid):
    found = []
    @CB
    def child(h, _):
        if pid_of(h) == pid:
            found.append(int(h))
        return True
    @CB
    def top(h, _):
        if pid_of(h) == pid:
            found.append(int(h))
            enum_children(h, child, 0)
        return True
    enum_windows(top, 0)
    return list(dict.fromkeys(found))

def inspect(h):
    return {"hwnd":hex(h), "parent":hex(int(get_parent(h) or 0)),
            "class":string(get_class,h), "title":string(get_text,h),
            "visible":bool(is_visible(h)), "maximized":bool(is_zoomed(h)),
            "minimized":bool(is_iconic(h)), "rect":rect(h),
            "style":hex(style(h,GWL_STYLE)), "exstyle":hex(style(h,GWL_EXSTYLE)),
            "mdi_child":bool(style(h,GWL_EXSTYLE)&WS_EX_MDICHILD)}

def find_processes():
    command = "Get-Process -Name ProTools -ErrorAction SilentlyContinue | Select-Object -ExpandProperty Id"
    result = subprocess.run(["powershell.exe","-NoProfile","-NonInteractive","-Command",command],
                            capture_output=True, text=True, timeout=10,
                            creationflags=0x08000000)
    return [int(x.strip()) for x in result.stdout.splitlines() if x.strip().isdigit() and pro_tools_pid(int(x.strip()))]

def snapshot(pid):
    data=[]
    for h in windows(pid):
        try:
            data.append(inspect(h))
        except OSError:
            # Windows can disappear between enumeration and inspection.
            pass
    return data

def checked_set_style(h,index,value):
    C.set_last_error(0)
    set_long(h,index,LP(value))
    error=C.get_last_error()
    if error:
        raise C.WinError(error)
    if style(h,index) != value:
        raise RuntimeError("Window style did not match expected value.")

def checked_parent(h, parent):
    C.set_last_error(0)
    old=set_parent(h,parent)
    error=C.get_last_error()
    if not old and error:
        raise C.WinError(error)
    actual=int(get_parent(h) or 0)
    desktop=int(api(u,"GetDesktopWindow",HWND)() or 0)
    print("SetParent old=",hex(int(old or 0)),"actual=",hex(actual),"desktop=",hex(desktop),flush=True)
    if parent is None:
        if actual not in (0,desktop):
            raise RuntimeError("Unexpected parent after setting desktop.")
    elif actual != parent:
        raise RuntimeError("Parent did not match expected value.")

def position(h,x,y,w,hgt):
    if not set_pos(h,None,x,y,w,hgt,SWP_NOZORDER|SWP_NOACTIVATE|SWP_FRAMECHANGED):
        raise C.WinError(C.get_last_error())

def proposed_style(old):
    return ((old & ~WS_CHILD) | WS_POPUP | CAPTION | THICKFRAME | SYSMENU) & 0xFFFFFFFF

