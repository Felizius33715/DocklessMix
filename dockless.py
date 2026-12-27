"""Dockless - independent native Mix window helper for Pro Tools 12.5."""
import sys
sys.dont_write_bytecode = True
if getattr(sys,"frozen",False) and sys.stdout is None:
    import os
    sys.stdout=open(os.devnull,"w",encoding="utf-8")
    sys.stderr=sys.stdout
import ctypes as C
from ctypes import wintypes as W
from pathlib import Path
import json
import tkinter as tk
from tkinter import ttk, messagebox
import time
import threading
import queue
import shutil
import subprocess
import win32_windows as w

BASE=Path(sys.executable if getattr(sys,"frozen",False) else __file__).resolve().parent
CFG=BASE/"window_layout.json"
MAIN_CLASS="DigiAppWndClass"
MDI_CLASS="DigiMDIWndClass"
LAB="Dockless Test"
VERSION="0.1.9"
# Original controller status strings remain stable; only presentation is translated.
EN={
    "GlazeWM не отпустил Mix. Повторите возврат.": "GlazeWM did not release Mix. Retry restoration.",
    "GlazeWM по-прежнему управляет Mix. Повторите возврат.": "GlazeWM still manages Mix. Retry restoration.",
    "Не удалось восстановить нормальный размер Mix. Попробуйте Window → Mix.": "Could not restore Mix to its normal size. Try Window → Mix.",
    "Pro Tools не открыт.": "Pro Tools is not open.",
    "Ожидание: Pro Tools занят или свёрнут.": "Waiting: Pro Tools is busy or minimized.",
    "Mix отделён. Edit и верхнее меню остаются в Pro Tools.": "Mix is detached. Edit and the main menu remain in Pro Tools.",
    "Откройте окно Mix (Window → Mix).": "Open the Mix window (Window → Mix).",
    "Откройте окно Edit (Window → Edit).": "Open the Edit window (Window → Edit).",
    "Mix и Edit относятся к разным сессиям; ничего не изменено.": "Mix and Edit belong to different sessions; nothing changed.",
    "Mix отделён; GlazeWM управляет им на выбранном мониторе.": "Mix is detached; GlazeWM manages it on the selected monitor.",
    "Сначала включите независимый Mix.": "Enable independent Mix first.",
    "Сначала верните окно Mix к обычному размеру.": "Restore Mix to its normal size first.",
    "Mix перенесён GlazeWM на выбранный монитор.": "GlazeWM moved Mix to the selected monitor.",
    "GlazeWM управляет Mix, но перенос не подтверждён.": "GlazeWM manages Mix, but the move was not confirmed.",
    "Перенос Mix не подтверждён Windows.": "Windows did not confirm the Mix transfer.",
    "Mix перенесён на выбранный монитор.": "Mix moved to the selected monitor.",
    "Выключено. Окна Pro Tools не изменены.": "Disabled. Pro Tools windows are unchanged.",
    "Окна без границ  /  Pro Tools 12.5": "Windows without boundaries  /  Pro Tools 12.5",
    "Светлая": "Light",
    "СОСТОЯНИЕ": "STATUS",
    "Микшер": "Mixer",
    "Включить независимый Mix": "Enable independent Mix",
    "Mix на выбранный монитор": "Mix to selected monitor",
    "Запомнить раскладку": "Remember layout",
    "Вернуть окна": "Recover windows",
    "Настройки": "Settings",
    "Язык / Language": "Language / Язык",
    "Монитор для Mix": "Mix monitor",
    "GlazeWM — управление микшером": "GlazeWM — mixer window management",
    "Защита от потери и схлопывания окон": "Protect against lost and collapsed windows",
    "Перемещать дополнительные панели влево": "Move additional panels to the left",
    "Восстанавливать раскладку при открытии сессии": "Restore layout when a session opens",
    "Разрешить все открытые сессии": "Allow all open sessions",
    "Скрыть  ·  Ctrl+Alt+F12": "Hide  ·  Ctrl+Alt+F12",
    "Скрыть (повторный запуск покажет окно)": "Hide (relaunch to show window)",
    "Сохраняйте копию проекта. Перед закрытием верните окна.": "Use a session copy. Restore windows before closing.",
    "Светлая ☀": "Light ☀",
    "Тёмная ☾": "Dark ☾",
    "Автоматически (соседний монитор)": "Automatic (adjacent monitor)",
    "Монитор": "Monitor",
    "  ·  основной": "  ·  primary",
    "Вернуть исходные окна": "Restore original windows",
    "Ошибка: ": "Error: ",
    "Выключено. Исходные окна возвращены.": "Disabled. Original windows restored.",
    "Выключить / вернуть окна": "Disable / restore windows",
    "Возвращено окон: ": "Recovered windows: ",
    "Размер Mix восстановлен по раскладке GlazeWM.": "Mix size restored from the GlazeWM layout.",
    "Защита размера Mix: ": "Mix size protection: ",
    "Защита границ: ": "Window boundary protection: ",
    "Раскладка сохранена на диске.": "Layout saved to disk."
}

def translate(message, language):
    message=str(message)
    if language!="en": return message
    if message in EN: return EN[message]
    for prefix in ("Ошибка: ", "Защита размера Mix: ", "Защита границ: ", "Возвращено окон: "):
        if message.startswith(prefix): return EN[prefix]+translate(message[len(prefix):],language)
    # Several restore failures may be joined with a semicolon.
    if "; " in message: return "; ".join(translate(p,language) for p in message.split("; "))
    return message
SAFE_SESSIONS={LAB}
def allowed_title(t,role,lab_only):
    prefix=role+": "
    return t.startswith(prefix) and (not lab_only or t[len(prefix):] in SAFE_SESSIONS)
CLIENT=w.api(w.u,"GetClientRect",W.BOOL,w.HWND,C.POINTER(W.RECT))
ENABLED=w.api(w.u,"IsWindowEnabled",W.BOOL,w.HWND)
HUNG=w.api(w.u,"IsHungAppWindow",W.BOOL,w.HWND)
SHOW=w.api(w.u,"ShowWindow",W.BOOL,w.HWND,C.c_int)
MONITOR=w.api(w.u,"MonitorFromRect",W.HANDLE,C.POINTER(W.RECT),W.DWORD)
MINFO=w.api(w.u,"GetMonitorInfoW",W.BOOL,W.HANDLE,C.c_void_p)
MONCB=C.WINFUNCTYPE(W.BOOL,W.HANDLE,W.HDC,C.POINTER(W.RECT),W.LPARAM)
ENUMMON=w.api(w.u,"EnumDisplayMonitors",W.BOOL,W.HDC,C.POINTER(W.RECT),MONCB,W.LPARAM)
class MonitorInfo(C.Structure):
    _fields_=[("cbSize",W.DWORD),("rcMonitor",W.RECT),("rcWork",W.RECT),("dwFlags",W.DWORD)]

def cls(h): return w.string(w.get_class,h)
def title(h): return w.string(w.get_text,h)
def parent(h): return int(w.get_parent(h) or 0)
def safe(h,pid,kind): return bool(w.is_window(h) and w.pid_of(h)==pid and cls(h)==kind)
def monitors():
    out=[]
    @MONCB
    def collect(h,dc,rect,arg):
        info=MonitorInfo(); info.cbSize=C.sizeof(info)
        if MINFO(h,C.byref(info)):
            r=info.rcWork
            out.append((r.left,r.top,r.right-r.left,r.bottom-r.top,bool(info.dwFlags&1)))
        return True
    ENUMMON(None,None,collect,0)
    return out

def clamp_rect(r):
    x,y,a,b=map(int,r)
    if a<150 or b<100: raise ValueError("Invalid window dimensions.")
    rr=W.RECT(x,y,x+a,y+b); h=MONITOR(C.byref(rr),2)
    info=MonitorInfo(); info.cbSize=C.sizeof(info)
    if not MINFO(h,C.byref(info)): raise OSError("Cannot detect monitor.")
    work=info.rcWork
    a=min(a,work.right-work.left); b=min(b,work.bottom-work.top)
    return [max(work.left,min(x,work.right-a)),max(work.top,min(y,work.bottom-b)),a,b]

MOUSE=w.api(w.u,"GetAsyncKeyState",C.c_short,C.c_int)

def child_bounds(main,r):
    # r is in parent client coordinates, NOT desktop coordinates.
    cr=W.RECT()
    if not CLIENT(main,C.byref(cr)): raise C.WinError(C.get_last_error())
    cw,ch=cr.right-cr.left,cr.bottom-cr.top
    if cw<150 or ch<100: return list(r)
    x,y,a,b=map(int,r)
    a=min(a,cw); b=min(b,ch)
    return [max(0,min(x,cw-a)),max(0,min(y,ch-b)),a,b]

def current_child_rect(main,h):
    x,y,a,b=w.rect(h); p=W.POINT(x,y)
    if not w.screen_to_client(main,C.byref(p)): raise C.WinError(C.get_last_error())
    return [p.x,p.y,a,b]

def title_in_work(r):
    x,y,a,b=r
    # At least a usable strip of the titlebar and its controls must be on one display.
    for mx,my,mw,mh,_ in monitors():
        if y>=my and y+24<=my+mh and min(x+a,mx+mw)-max(x,mx)>=min(160,a): return True
    return False

def recover_windows(lab_only=True):
    main,pid=get_main()
    if not main or HUNG(main) or not ENABLED(main) or w.is_iconic(main) or MOUSE(1)&0x8000:
        return 0
    n=0
    for h in w.windows(pid):
        if h==main or not w.is_visible(h) or w.is_iconic(h) or w.is_zoomed(h): continue
        kind=cls(h)
        if kind==MDI_CLASS:
            t=title(h)
            if not any(allowed_title(t,role,lab_only) for role in ("Mix","Edit")): continue
            if parent(h)==main:
                old=current_child_rect(main,h); cr=W.RECT(); CLIENT(main,C.byref(cr))
                x,y,a,b=old; reachable=(y>=0 and y+24<=cr.bottom and min(x+a,cr.right)-max(x,0)>=min(160,a))
                new=old if reachable else child_bounds(main,old)
            elif parent(h)==0 and not w.style(h,w.GWL_STYLE)&w.WS_CHILD:
                old=w.rect(h); new=old if title_in_work(old) else clamp_rect(old)
            else: continue
        elif kind=="DigiFloaterClass" and parent(h)==main and (not lab_only or bool(find_children(main,pid,True))):
            old=w.rect(h); new=old if title_in_work(old) else clamp_rect(old)
        else: continue
        if old!=new:
            if kind=="DigiFloaterClass": move_floater(h,new)
            else: w.position(h,*new)
            n+=1
    return n

def move_floater(h,dest):
    # Native floating panels own their size. Never send WM_SIZE/FRAMECHANGED.
    x,y,a,b=w.rect(h)
    r=clamp_rect([int(dest[0]),int(dest[1]),a,b])
    if not w.set_pos(h,None,r[0],r[1],0,0,0x0001|w.SWP_NOZORDER|w.SWP_NOACTIVATE):
        raise C.WinError(C.get_last_error())

def sorted_monitors(): return sorted(monitors(),key=lambda r:(r[0],r[1]))

def monitor_choice(rows,index=None):
    if not rows: raise RuntimeError("No monitor available.")
    if isinstance(index,int) and 0<=index<len(rows): return rows[index]
    primary=next((i for i,row in enumerate(rows) if row[4]),0)
    return rows[primary+1] if primary+1<len(rows) else rows[max(0,primary-1)]

def monitor_default(index=None):
    x,y,a,b,_=monitor_choice(sorted_monitors(),index)
    return [x+8,y+8,max(150,a-16),b-16]

def right_default(): return monitor_default()


def left_default(h):
    m=monitors()
    x,y,a,b,_=min(m,key=lambda r:r[0])
    _,_,ww,hh=w.rect(h)
    return clamp_rect([x+12,y+12,min(ww,a-24),min(hh,b-24)])

def floaters(main,pid):
    out={}
    allowed={"Memory Locations","Undo History","System Usage","Disk Usage",
             "Beat Detective","Event Operations","Color Palette","Big Counter",
             "Automation","Video Universe","Task Manager","Metadata Inspector"}
    for h in w.windows(pid):
        if cls(h)!="DigiFloaterClass" or not w.is_visible(h) or parent(h)!=main:
            continue
        t=title(h)
        if t in allowed:
            out[t]=h
        elif not t:
            _,_,a,b=w.rect(h)
            if 330<=a<=420 and 125<=b<=165: out["Transport"]=h
    return out

def load_config():
    try:
        obj=json.loads(CFG.read_text("utf-8"))
        if not isinstance(obj,dict): return {}
        return {k:r for k,r in obj.items() if isinstance(k,str) and isinstance(r,list) and len(r)==4 and all(type(a)==int for a in r)}
    except (OSError,ValueError,TypeError):
        pass
    return {}

def get_main():
    mains=[]
    @w.CB
    def collect(h,_):
        if cls(h)==MAIN_CLASS and w.is_visible(h) and w.pro_tools_pid(w.pid_of(h)):
            mains.append((int(h),w.pid_of(h)))
        return True
    w.enum_windows(collect,0)
    return mains[0] if len(mains)==1 else (None,None)

def find_children(main,pid,lab_only=True):
    roles={}
    for h in w.windows(pid):
        if cls(h)!=MDI_CLASS or parent(h)!=main or not w.is_visible(h):
            continue
        t=title(h)
        for role in ("Mix","Edit"):
            if allowed_title(t,role,lab_only):
                roles[role]=h
    return roles

def glaze_cli(*args):
    exe=shutil.which("glazewm.exe") or shutil.which("glazewm")
    if not exe: return None
    try:
        cmd=subprocess.run([exe,*args],capture_output=True,text=True,encoding="utf-8",errors="replace",creationflags=0x08000000,timeout=2)
        if cmd.returncode: return None
        return json.loads(cmd.stdout)
    except (OSError,ValueError,subprocess.TimeoutExpired): return None

def glaze_match(h,wait=False):
    for _ in range(8 if wait else 1):
        data=glaze_cli("query","windows")
        if not data or not data.get("success",True): return None
        row=next((i for i in data.get("data",{}).get("windows",[]) if i.get("handle")==h),None)
        if row: return row
        if wait: time.sleep(.15)
    return None

def glaze_move_to(h,target):
    row=glaze_match(h,True)
    if not row: return False
    data=glaze_cli("query","monitors")
    ms=data.get("data",{}).get("monitors",[]) if data else []
    if not ms: return False
    tx,ty,tw,th=target
    cx,cy=tx+tw/2,ty+th/2
    mon=min(ms,key=lambda x:(x["x"]+x["width"]/2-cx)**2+(x["y"]+x["height"]/2-cy)**2)
    ws=next((x for x in mon.get("children",[]) if x.get("isDisplayed")),None)
    if not ws: return False
    result=glaze_cli("command","--id",row["id"],"move","--workspace",ws["name"])
    if not result or not result.get("success",True): return False
    for _ in range(8):
        x,y,a,b=w.rect(h)
        if mon["x"]<=x<mon["x"]+mon["width"] and mon["y"]<=y<mon["y"]+mon["height"]: return True
        time.sleep(.15)
    return False

def glaze_release(h):
    row=glaze_match(h)
    if row:
        result=glaze_cli("command","--id",row["id"],"ignore")
        if not result or not result.get("success",True): raise RuntimeError("GlazeWM не отпустил Mix. Повторите возврат.")
        for _ in range(8):
            if not glaze_match(h): return
            time.sleep(.1)
        raise RuntimeError("GlazeWM по-прежнему управляет Mix. Повторите возврат.")

def collapsed_tile(actual,row):
    # Respect intentional small tiles, floating placement, hidden workspaces, and minimization.
    if not row or row.get("state",{}).get("type")!="tiling" or row.get("displayState")!="shown" or row.get("activeDrag"):
        return False
    _,_,aw,ah=actual
    tw,th=row.get("width",0),row.get("height",0)
    return tw>=600 and th>=500 and aw<=400 and ah<=400 and aw<tw*.6 and ah<th*.6

class Snapshot:
    def __init__(self,h,main,pid):
        if not safe(h,pid,MDI_CLASS) or parent(h)!=main:
            raise RuntimeError("Window identity changed.")
        self.was_zoomed=bool(w.is_zoomed(h)); self.was_iconic=bool(w.is_iconic(h))
        if self.was_zoomed or self.was_iconic:
            SHOW(h,9)
            if w.is_zoomed(h) or w.is_iconic(h) or parent(h)!=main:
                raise RuntimeError("Не удалось восстановить нормальный размер Mix. Попробуйте Window → Mix.")
        self.h=h; self.main=main; self.pid=pid; self.glazed=False
        self.style=w.style(h,w.GWL_STYLE); self.ex=w.style(h,w.GWL_EXSTYLE)
        x,y,a,b=w.rect(h); p=W.POINT(x,y)
        if not w.screen_to_client(main,C.byref(p)): raise C.WinError(C.get_last_error())
        self.rect=[p.x,p.y,a,b]
        self.session_title=title(h)
        if not self.style&w.WS_CHILD: raise RuntimeError("Not an original child window.")
    def live(self):
        return safe(self.h,self.pid,MDI_CLASS) and safe(self.main,self.pid,MAIN_CLASS)
    def restore(self):
        if not self.live(): return
        h=self.h
        if self.glazed: glaze_release(h)
        if HUNG(h): raise RuntimeError("Pro Tools is not responding; retry after it responds.")
        if w.is_zoomed(h) or w.is_iconic(h): SHOW(h,9)
        target_style=self.style if w.is_visible(h) else self.style & ~0x10000000
        w.checked_set_style(h,w.GWL_STYLE,target_style)
        if parent(h)!=self.main: w.checked_parent(h,self.main)
        w.checked_set_style(h,w.GWL_EXSTYLE,self.ex)
        w.position(h,*child_bounds(self.main,self.rect))
        if parent(h)!=self.main or w.style(h,w.GWL_STYLE)!=target_style or w.style(h,w.GWL_EXSTYLE)!=self.ex:
            raise RuntimeError("Window restoration not verified.")
        if self.was_zoomed and w.is_visible(h): SHOW(h,3)
        elif self.was_iconic and w.is_visible(h): SHOW(h,6)
    def detach(self,dest,glaze_compat=False):
        try:
            w.checked_parent(self.h,None)
            if glaze_compat:
                self.glazed=True
                SHOW(self.h,0)
                w.checked_set_style(self.h,w.GWL_STYLE,(w.proposed_style(self.style)&~(w.WS_POPUP|0x10000000)) | 0x00020000 | 0x00010000)
                w.checked_set_style(self.h,w.GWL_EXSTYLE,(self.ex & ~(0x40|0x80|0x08000000)) | 0x00040000)
                w.position(self.h,*clamp_rect(dest))
                SHOW(self.h,4)
            else:
                w.checked_set_style(self.h,w.GWL_STYLE,w.proposed_style(self.style))
                w.position(self.h,*clamp_rect(dest))
            if parent(self.h) or w.style(self.h,w.GWL_STYLE)&w.WS_CHILD:
                raise RuntimeError("Native detachment failed.")
        except BaseException:
            if not w.is_visible(self.h): SHOW(self.h,4)
            self.restore()
            raise

class Controller:
    def __init__(self):
        self.mix=None; self.edit=None; self.floats={}
        self.saved=load_config()
        self.glaze_compat=False
        self.monitor_index=None
        self.last_tile_repair=0.0
    def apply(self,lab_only=True,move_floats=False):
        main,pid=get_main()
        if main is None: return "Pro Tools не открыт."
        if HUNG(main) or not ENABLED(main) or w.is_iconic(main):
            return "Ожидание: Pro Tools занят или свёрнут."
        if self.mix:
            if not self.mix.live():
                self.mix=None; self.edit=None; self.floats={}
            elif parent(self.mix.h)==0 and w.is_visible(self.mix.h) and title(self.mix.h)==self.mix.session_title:
                if move_floats: self.arrange_floaters(main,pid)
                return "Mix отделён. Edit и верхнее меню остаются в Pro Tools."
            elif parent(self.mix.h)==main:
                self.restore()
            else:
                self.restore()
        roles=find_children(main,pid,lab_only)
        if "Mix" not in roles:
            return "Откройте окно Mix (Window → Mix)."
        if "Edit" not in roles:
            return "Откройте окно Edit (Window → Edit)."
        h=roles["Mix"]
        if title(h)[5:] != title(roles["Edit"])[6:]:
            return "Mix и Edit относятся к разным сессиям; ничего не изменено."
        self.mix=Snapshot(h,main,pid)
        try:
            self.mix.detach(self.saved.get("Mix") or monitor_default(self.monitor_index), self.glaze_compat)
            # Keep Edit and the main menu at their existing size and position.
            if move_floats: self.arrange_floaters(main,pid)
            if self.glaze_compat and glaze_move_to(h,monitor_default(self.monitor_index)):
                return "Mix отделён; GlazeWM управляет им на выбранном мониторе."
        except BaseException:
            self.restore()
            raise
        return "Mix отделён. Edit и верхнее меню остаются в Pro Tools."
    def arrange_floaters(self,main,pid):
        if len(monitors())<3: return
        x,y,a,b,_=min(monitors(),key=lambda r:r[0]); cursor=y+490
        for fh,(fpid,fmain,role,original) in self.floats.items():
            if safe(fh,fpid,"DigiFloaterClass") and w.is_visible(fh):
                fx,fy,fw,fhgt=w.rect(fh)
                if x<=fx<x+a: cursor=max(cursor,fy+fhgt+12)
        entries=sorted(floaters(main,pid).items(),key=lambda item:item[0] not in self.saved)
        for role,h in entries:
            if h in self.floats or w.is_iconic(h) or w.is_zoomed(h): continue
            original=w.rect(h)
            _,_,ww,hh=original
            dest=self.saved.get(role)
            if dest is None:
                if cursor+hh>y+b: continue
                dest=[x+12,cursor,min(ww,a-24),min(hh,b-24)]
            self.floats[h]=(pid,main,role,original)
            move_floater(h,dest)
            fx,fy,fw,fhgt=w.rect(h)
            if x<=fx<x+a: cursor=max(cursor,fy+fhgt+12)
    def restore(self):
        errors=[]
        for h,(pid,main,role,original) in list(self.floats.items()):
            try:
                if safe(h,pid,"DigiFloaterClass") and parent(h)==main and w.is_visible(h): move_floater(h,original)
                self.floats.pop(h,None)
            except Exception as e: errors.append(str(e))
        for name in ("edit","mix"):
            snap=getattr(self,name)
            if snap:
                try:
                    snap.restore()
                    setattr(self,name,None)
                except Exception as e:
                    errors.append(str(e))
        if errors: raise RuntimeError("; ".join(errors))
    def repair_collapsed_tile(self):
        snap=self.mix
        if not snap or not snap.glazed or not snap.live() or parent(snap.h)!=0:
            return False
        h=snap.h
        if not w.is_visible(h) or w.is_iconic(h) or w.is_zoomed(h) or HUNG(h) or MOUSE(1)&0x8000:
            return False
        actual=w.rect(h)
        if actual[2]>400 or actual[3]>400 or time.monotonic()-self.last_tile_repair<3:
            return False
        row=glaze_match(h)
        if not collapsed_tile(actual,row): return False
        self.last_tile_repair=time.monotonic()
        # Use the entire tile expected by GlazeWM. Pro Tools can enforce its own maximum.
        # Apply only to this window, not other tiles or workspaces.
        a=row["width"]; b=row["height"]
        dest=clamp_rect([row["x"],row["y"],a,b])
        if not w.set_pos(h,None,*dest,w.SWP_NOZORDER|w.SWP_NOACTIVATE): return False
        new=w.rect(h)
        return new[2]>400 and new[3]>400
    def remember(self):
        if not self.mix or not self.mix.live() or parent(self.mix.h)!=0:
            raise RuntimeError("Сначала включите независимый Mix.")
        h=self.mix.h
        if w.is_iconic(h) or w.is_zoomed(h):
            raise RuntimeError("Сначала верните окно Mix к обычному размеру.")
        self.saved={"Mix":w.rect(h)}
        for fh,(pid,main,role,original) in self.floats.items():
            if safe(fh,pid,"DigiFloaterClass") and parent(fh)==main and w.is_visible(fh): self.saved[role]=w.rect(fh)
        CFG.write_text(json.dumps(self.saved,indent=2),encoding="utf-8")
    def default(self,lab_only=True,move_floats=False):
        self.saved["Mix"]=monitor_default(self.monitor_index)
        if not self.mix or not self.mix.live() or parent(self.mix.h)!=0:
            result=self.apply(lab_only,move_floats)
            if not self.mix or not self.mix.live() or parent(self.mix.h)!=0:
                raise RuntimeError(result)
        h=self.mix.h
        if self.mix.glazed and glaze_match(h):
            if glaze_move_to(h,self.saved["Mix"]): return "Mix перенесён GlazeWM на выбранный монитор."
            raise RuntimeError("GlazeWM управляет Mix, но перенос не подтверждён.")
        if w.is_iconic(h) or w.is_zoomed(h): SHOW(h,9)
        w.position(h,*self.saved["Mix"])
        actual=w.rect(h)
        target=self.saved["Mix"]
        # Check actual placement; never claim success for a blocked move.
        if parent(h)!=0 or not title_in_work(actual) or abs(actual[0]-target[0])>32 or abs(actual[1]-target[1])>32:
            raise RuntimeError("Перенос Mix не подтверждён Windows.")
        return "Mix перенесён на выбранный монитор."

class Hotkey:
    """A registered, non-repeating shortcut; no keyboard hook or logging."""
    def __init__(self):
        self.events=queue.Queue(); self.ready=threading.Event(); self.available=False; self.tid=0
        self.thread=threading.Thread(target=self.run,daemon=True); self.thread.start()
        self.ready.wait(1)
    def run(self):
        reg=w.api(w.u,"RegisterHotKey",W.BOOL,w.HWND,C.c_int,W.UINT,W.UINT)
        unreg=w.api(w.u,"UnregisterHotKey",W.BOOL,w.HWND,C.c_int)
        getmsg=w.api(w.u,"GetMessageW",C.c_int,C.POINTER(W.MSG),w.HWND,W.UINT,W.UINT)
        self.tid=w.api(w.k,"GetCurrentThreadId",W.DWORD)()
        self.available=bool(reg(None,1,0x4003,0x7B))
        self.ready.set()
        if not self.available: return
        msg=W.MSG()
        try:
            while getmsg(C.byref(msg),None,0,0)>0:
                if msg.message==0x0312 and msg.wParam==1: self.events.put(True)
        finally: unreg(None,1)
    def close(self):
        if self.available and self.tid:
            w.api(w.u,"PostThreadMessageW",W.BOOL,W.DWORD,W.UINT,W.WPARAM,W.LPARAM)(self.tid,0x0012,0,0)

class App:
    def __init__(self):
        self.c=Controller(); self.hotkey=Hotkey()
        self.root=tk.Tk(); self.root.title("Dockless Mix")
        self.root.withdraw(); self.root.attributes("-toolwindow",True); self.root.attributes("-topmost",True)
        self.root.resizable(False,False)
        self.running=False
        self.any_project=tk.BooleanVar(value=True)
        self.auto=tk.BooleanVar(value=False)
        self.move_floats=tk.BooleanVar(value=False)
        self.guard=tk.BooleanVar(value=True)
        self.glaze=tk.BooleanVar(value=bool(shutil.which("glazewm.exe") or shutil.which("glazewm")))
        self.state_source="Выключено. Окна Pro Tools не изменены."
        self.state=tk.StringVar(value=self.state_source)
        self.toggle_source="Включить независимый Mix"
        self.language="ru"
        self.theme="dark"
        self.monitor_index=None
        self.theme_file=BASE/"dockless_settings.json"
        try:
            pref=json.loads(self.theme_file.read_text("utf-8")); value=pref.get("theme")
            if value in ("dark","light"): self.theme=value
            lang=pref.get("language")
            if lang in ("ru","en"): self.language=lang
            index=pref.get("monitor")
            if type(index) is int and index>=0: self.monitor_index=index
        except (OSError,ValueError,AttributeError): pass
        self.style=ttk.Style(self.root); self.style.theme_use("clam")
        self.style.configure(".",font=("Segoe UI",10))
        f=ttk.Frame(self.root,padding=20); f.pack(fill="both",expand=True)
        header=ttk.Frame(f); header.pack(fill="x",pady=(0,12))
        brand=ttk.Frame(header); brand.pack(side="left")
        ttk.Label(brand,text="Dockless Mix",style="Title.TLabel").pack(anchor="w")
        ttk.Label(brand,text="Окна без границ  /  Pro Tools 12.5",style="Muted.TLabel").pack(anchor="w")
        self.theme_btn=ttk.Button(header,text="Светлая",style="Quiet.TButton",command=self.toggle_theme); self.theme_btn.pack(side="right",anchor="n")
        status=ttk.Frame(f,style="Card.TFrame",padding=14); status.pack(fill="x",pady=(0,12))
        ttk.Label(status,text="СОСТОЯНИЕ",style="Caption.TLabel").pack(anchor="w",pady=(0,4))
        ttk.Label(status,textvariable=self.state,style="Status.TLabel",wraplength=410).pack(anchor="w",fill="x")
        controls=ttk.Frame(f,style="Card.TFrame",padding=14); controls.pack(fill="x",pady=(0,12))
        ttk.Label(controls,text="Микшер",style="Section.TLabel").pack(anchor="w",pady=(0,8))
        self.toggle=ttk.Button(controls,text="Включить независимый Mix",style="Accent.TButton",command=self.toggle_mode); self.toggle.pack(fill="x",pady=(0,7))
        ttk.Button(controls,text="Mix на выбранный монитор",style="Secondary.TButton",command=self.default).pack(fill="x",pady=(0,7))
        row=ttk.Frame(controls,style="Card.TFrame"); row.pack(fill="x"); row.columnconfigure((0,1),weight=1,uniform="actions")
        ttk.Button(row,text="Запомнить раскладку",style="Secondary.TButton",command=self.remember).grid(row=0,column=0,sticky="ew",padx=(0,4))
        ttk.Button(row,text="Вернуть окна",style="Secondary.TButton",command=self.recover).grid(row=0,column=1,sticky="ew",padx=(4,0))
        settings=ttk.Frame(f,style="Card.TFrame",padding=14); settings.pack(fill="x",pady=(0,12))
        ttk.Label(settings,text="Настройки",style="Section.TLabel").pack(anchor="w",pady=(0,6))
        ttk.Label(settings,text="Язык / Language",style="Status.TLabel").pack(anchor="w",pady=(0,3))
        self.language_box=ttk.Combobox(settings,state="readonly",style="Card.TCombobox",values=("Русский","English"))
        self.language_box.pack(fill="x",pady=(0,7)); self.language_box.current(1 if self.language=="en" else 0)
        self.language_box.bind("<<ComboboxSelected>>",self.select_language)
        ttk.Label(settings,text="Монитор для Mix",style="Status.TLabel").pack(anchor="w",pady=(0,3))
        self.monitor_box=ttk.Combobox(settings,state="readonly",style="Card.TCombobox",postcommand=self.refresh_monitors)
        self.monitor_box.pack(fill="x",pady=(0,7)); self.refresh_monitors()
        self.monitor_box.bind("<<ComboboxSelected>>",self.select_monitor)
        ttk.Checkbutton(settings,text="GlazeWM — управление микшером",variable=self.glaze,style="Card.TCheckbutton").pack(anchor="w",pady=3)
        ttk.Checkbutton(settings,text="Защита от потери и схлопывания окон",variable=self.guard,style="Card.TCheckbutton").pack(anchor="w",pady=3)
        ttk.Checkbutton(settings,text="Перемещать дополнительные панели влево",variable=self.move_floats,style="Card.TCheckbutton").pack(anchor="w",pady=3)
        ttk.Checkbutton(settings,text="Восстанавливать раскладку при открытии сессии",variable=self.auto,style="Card.TCheckbutton").pack(anchor="w",pady=3)
        self.scope=ttk.Checkbutton(settings,text="Разрешить все открытые сессии",variable=self.any_project,style="Card.TCheckbutton"); self.scope.pack(anchor="w",pady=3)
        footer=ttk.Frame(f); footer.pack(fill="x")
        ttk.Label(footer,text=f"v{VERSION}  •  PREVIEW",style="Muted.TLabel").pack(side="left")
        self.hide_btn=ttk.Button(footer,text="Скрыть  ·  Ctrl+Alt+F12",style="Quiet.TButton",command=self.hide); self.hide_btn.pack(side="right")
        if not self.hotkey.available: self.hide_btn.configure(text="Скрыть (повторный запуск покажет окно)")
        ttk.Label(f,text="Сохраняйте копию проекта. Перед закрытием верните окна.",style="Muted.TLabel",wraplength=430).pack(anchor="w",pady=(10,0))
        self.static_labels={}
        self.collect_labels(f)
        self.refresh_language()
        self.apply_theme()
        self.root.protocol("WM_DELETE_WINDOW",self.close); self.root.bind("<Escape>",lambda e:self.close())
        self.root.after(1200,self.tick); self.root.after(100,self.poll_hotkey)
        self.root.update_idletasks(); width=max(490,self.root.winfo_reqwidth()); height=self.root.winfo_reqheight()
        self.root.geometry(f"{width}x{height}+40+80"); self.root.deiconify(); self.root.update_idletasks()
        if len(monitors())>=2:
            x,y,a,b,_=min(monitors(),key=lambda r:r[0])
            wrapper=w.api(w.u,"GetAncestor",w.HWND,w.HWND,W.UINT)(self.root.winfo_id(),2)
            if wrapper: w.position(wrapper,x+18,y+30,width+12,height+36)
    def tr(self,message):
        return translate(message,self.language)
    def collect_labels(self,widget):
        for child in widget.winfo_children():
            if child not in (self.toggle,self.theme_btn) and "text" in child.keys() and not ("textvariable" in child.keys() and child.cget("textvariable")):
                value=child.cget("text")
                if value: self.static_labels[child]=value
            self.collect_labels(child)
    def refresh_language(self):
        for widget,source in self.static_labels.items(): widget.configure(text=self.tr(source))
        self.toggle.configure(text=self.tr(self.toggle_source))
        self.state.set(self.tr(self.state_source))
        self.refresh_monitors()
        self.apply_theme()
        self.root.update_idletasks()
        self.root.geometry(f"{max(490,self.root.winfo_reqwidth())}x{self.root.winfo_reqheight()}")
    def select_language(self,event=None):
        self.language="en" if self.language_box.current()==1 else "ru"
        self.refresh_language()
        self.save_preferences()
    def set_status(self,message):
        self.state_source=str(message)
        self.state.set(self.tr(self.state_source))
    def set_toggle(self,message):
        self.toggle_source=message
        self.toggle.configure(text=self.tr(message))
    def apply_theme(self):
        dark=self.theme=="dark"
        bg,card,textc,muted,border,secondary,hover=("#10141f","#1a2030","#edf1f9","#9caac0","#313d55","#263149","#364664") if dark else ("#edf2f9","#ffffff","#1c2940","#53667f","#d7e0ed","#e9eff8","#dce6f6")
        accent="#3b73e8"; accent_hover="#5085f1"; st=self.style
        self.root.configure(bg=bg)
        st.configure("TFrame",background=bg); st.configure("Card.TFrame",background=card,relief="flat")
        st.configure("TLabel",background=bg,foreground=textc)
        st.configure("Title.TLabel",background=bg,foreground=textc,font=("Segoe UI Semibold",24))
        st.configure("Muted.TLabel",background=bg,foreground=muted,font=("Segoe UI",9))
        st.configure("Section.TLabel",background=card,foreground=textc,font=("Segoe UI Semibold",12))
        st.configure("Caption.TLabel",background=card,foreground=muted,font=("Segoe UI Semibold",9))
        st.configure("Status.TLabel",background=card,foreground=textc,font=("Segoe UI",10))
        for name,base,fg,active in (("Accent.TButton",accent,"#ffffff",accent_hover),("Secondary.TButton",secondary,textc,hover),("Quiet.TButton",bg,muted,secondary)):
            st.configure(name,background=base,foreground=fg,bordercolor=base,lightcolor=base,darkcolor=base,focuscolor=border,relief="flat",padding=(10,8),font=("Segoe UI Semibold",10))
            st.map(name,background=[("pressed",active),("active",active)],foreground=[("disabled",muted)])
        st.configure("Card.TCheckbutton",background=card,foreground=textc,indicatorcolor=secondary,indicatorrelief="flat",padding=(2,2),focuscolor=card)
        st.map("Card.TCheckbutton",background=[("active",card)],foreground=[("disabled",muted)],indicatorcolor=[("selected",accent),("!selected",secondary)])
        st.configure("Card.TCombobox",fieldbackground=secondary,background=secondary,foreground=textc,arrowcolor=textc,bordercolor=border,padding=5)
        st.map("Card.TCombobox",fieldbackground=[("readonly",secondary)],foreground=[("readonly",textc)])
        self.root.option_add("*TCombobox*Listbox.background",secondary); self.root.option_add("*TCombobox*Listbox.foreground",textc)
        self.theme_btn.configure(text=self.tr("Светлая ☀" if dark else "Тёмная ☾"))
    def refresh_monitors(self):
        rows=sorted_monitors(); labels=[self.tr("Автоматически (соседний монитор)")]
        for i,(x,y,wid,hei,is_primary) in enumerate(rows):
            labels.append(f"{self.tr('Монитор')} {i+1}  ·  {wid}×{hei}"+(self.tr("  ·  основной") if is_primary else ""))
        self.monitor_box.configure(values=labels)
        if self.monitor_index is not None and self.monitor_index>=len(rows): self.monitor_index=None
        self.monitor_box.current(0 if self.monitor_index is None else self.monitor_index+1)
    def select_monitor(self,event=None):
        i=self.monitor_box.current(); self.monitor_index=None if i<=0 else i-1
        self.save_preferences()
    def save_preferences(self):
        try: self.theme_file.write_text(json.dumps({"theme":self.theme,"monitor":self.monitor_index,"language":self.language}),encoding="utf-8")
        except OSError: pass
    def toggle_theme(self):
        self.theme="light" if self.theme=="dark" else "dark"; self.apply_theme()
        self.save_preferences()
    def fail(self,e):
        self.running=False
        self.set_toggle("Вернуть исходные окна" if self.c.mix or self.c.edit or self.c.floats else "Включить независимый Mix")
        self.scope.configure(state="disabled" if self.c.mix or self.c.edit or self.c.floats else "normal")
        self.set_status("Ошибка: "+str(e))
    def toggle_mode(self):
        if self.running or self.c.mix or self.c.edit or self.c.floats:
            try:
                self.c.restore()
                self.running=False; self.set_status("Выключено. Исходные окна возвращены.")
                self.set_toggle("Включить независимый Mix"); self.scope.configure(state="normal")
            except Exception as e: self.fail(e)
            return
        try:
            self.c.glaze_compat=self.glaze.get()
            self.c.monitor_index=self.monitor_index
            result=self.c.apply(not self.any_project.get(),self.move_floats.get())
            self.running=bool(self.c.mix and self.c.mix.live() and parent(self.c.mix.h)==0) or self.auto.get()
            self.set_status(result)
            self.scope.configure(state="disabled" if self.running else "normal")
            self.set_toggle("Выключить / вернуть окна" if self.running else "Включить независимый Mix")
        except Exception as e:self.fail(e)
    def hide(self):
        self.root.withdraw()
    def poll_hotkey(self):
        try:
            while self.hotkey.events.get_nowait():
                if self.root.state()=="withdrawn": self.root.deiconify(); self.root.lift()
                else: self.root.withdraw()
        except queue.Empty: pass
        self.root.after(100,self.poll_hotkey)
    def recover(self):
        try:
            n=recover_windows(not self.any_project.get()); self.set_status(f"Возвращено окон: {n}.")
        except Exception as e: self.set_status(str(e))
    def tick(self):
        if self.guard.get():
            try:
                if self.c.repair_collapsed_tile(): self.set_status("Размер Mix восстановлен по раскладке GlazeWM.")
            except Exception as e: self.set_status("Защита размера Mix: "+str(e))
        if self.guard.get():
            try: recover_windows(not self.any_project.get())
            except Exception as e: self.set_status("Защита границ: "+str(e))
        if self.running and self.auto.get():
            try:self.set_status(self.c.apply(not self.any_project.get(),self.move_floats.get()))
            except Exception as e:self.fail(e)
        self.root.after(1200,self.tick)
    def remember(self):
        try:self.c.remember();self.set_status("Раскладка сохранена на диске.")
        except Exception as e:self.set_status(str(e))
    def default(self):
        try:
            self.c.glaze_compat=self.glaze.get()
            self.c.monitor_index=self.monitor_index
            self.set_status(self.c.default(not self.any_project.get(),self.move_floats.get()))
            self.running=True
            self.scope.configure(state="disabled")
            self.set_toggle("Выключить / вернуть окна")
        except Exception as e:self.set_status(str(e))
    def close(self):
        try:self.c.restore();self.hotkey.close();self.root.destroy()
        except Exception as e:self.fail(e)
    def run(self):
        try:self.root.mainloop()
        finally:self.c.restore();self.hotkey.close()

def launch():
    create=w.api(w.k,"CreateMutexW",W.HANDLE,C.c_void_p,W.BOOL,W.LPCWSTR)
    C.set_last_error(0)
    mutex=create(None,False,"Local\\PTWindowLayout_Prototype_12_5")
    if not mutex: raise C.WinError(C.get_last_error())
    if C.get_last_error()==183:
        # Only raise our own window; no changes to other apps.
        find=w.api(w.u,"FindWindowW",w.HWND,W.LPCWSTR,W.LPCWSTR)
        setfg=w.api(w.u,"SetForegroundWindow",W.BOOL,w.HWND)
        h=find("TkTopLevel","Dockless Mix") or find("TkTopLevel","Dockless") or find("TkTopLevel","PT Window Layout — эксперимент")
        if h:
            SHOW(h,9)
            setfg(h)
        w.close_handle(mutex)
        return
    try: App().run()
    finally: w.close_handle(mutex)

if __name__=="__main__":
    if "--self-test" in sys.argv:
        r=right_default(); assert len(r)==4 and r[2]>150 and r[3]>100
        assert len(clamp_rect(r))==4
        assert w.proposed_style(w.WS_CHILD)&w.WS_CHILD==0
        assert title_in_work(clamp_rect([20000,-20000,500,500]))
        print("4 checks passed. No Pro Tools windows were changed.")
    else:
        launch()

