# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright (c) 2026 Flirty_BananaMilk — 상업적 이용 금지, 자세한 내용은 LICENSE
"""볼륨 믹서: 마스터 볼륨과 앱별 볼륨(Core Audio 세션)을 읽고 바꾼다. ctypes COM 만 쓴다(pythonnet/외부 패키지 없음).

- 마스터: IAudioEndpointVolume (기본 재생 장치)
- 앱별: IAudioSessionManager2 -> 세션 열거 -> ISimpleAudioVolume. 같은 프로세스의 세션(브라우저는 여럿)은 하나로 묶는다.
호출한 스레드에서 COM 을 초기화하고 끝나면 정리하므로 어느 스레드에서 불러도 된다. 모든 함수는 실패하면 None/False 를 돌려준다.
"""
import ctypes
import os
import re
import time
from ctypes import wintypes

import sysmon
from sysmon import _GUID, _guid, _release, _vcall

ole32 = ctypes.windll.ole32
ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]
kernel32 = ctypes.windll.kernel32
kernel32.OpenProcess.restype = ctypes.c_void_p
kernel32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
kernel32.CloseHandle.argtypes = [ctypes.c_void_p]
kernel32.QueryFullProcessImageNameW.argtypes = [ctypes.c_void_p, wintypes.DWORD, ctypes.c_wchar_p, ctypes.POINTER(wintypes.DWORD)]

_IID_IAudioSessionManager2 = _guid("{77AA99A0-1BD6-484F-8BC7-2C654C9A9B6F}")
_IID_IAudioSessionControl2 = _guid("{BFB7FF88-7239-4FC9-8FA2-07C950BE9C6D}")
_IID_ISimpleAudioVolume = _guid("{87CE5498-68D6-44E5-9215-6DA47EF883D8}")
_CLSCTX_ALL = 0x17
_PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
MAX_APPS = 16
PHONE_SUFFIX = " A2DP SNK"      # Windows 가 블루투스로 받는 폰 소리 세션의 표시 이름에 들어가는 표시

_KNOWN = {"chrome": "Chrome", "msedge": "Edge", "firefox": "Firefox", "brave": "Brave", "spotify": "Spotify", "cider": "Cider",
          "discord": "Discord", "vlc": "VLC", "teams": "Teams", "zoom": "Zoom", "slack": "Slack", "obs64": "OBS", "steam": "Steam",
          "windowscamera": "Camera", "msteams": "Teams", "wmplayer": "Media Player", "steamwebhelper": "Steam", "melon": "Melon", "kakaotalk": "KakaoTalk", "potplayermini64": "PotPlayer", "potplayer64": "PotPlayer"}


def pretty_name(exe_path_or_stem):
    """'C:\\...\\chrome.exe' -> 'Chrome'. 모르는 이름은 첫 글자를 대문자로."""
    stem = os.path.splitext(os.path.basename(exe_path_or_stem or ""))[0]
    key = re.sub(r"[^a-z0-9]", "", stem.lower())
    if key in _KNOWN:
        return _KNOWN[key]
    return (stem[:1].upper() + stem[1:]) if stem else ""


def _process_exe(pid):
    h = kernel32.OpenProcess(_PROCESS_QUERY_LIMITED_INFORMATION, False, pid)
    if not h:
        return ""
    try:
        buf = ctypes.create_unicode_buffer(520)
        n = wintypes.DWORD(520)
        return buf.value if kernel32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)) else ""
    finally:
        kernel32.CloseHandle(h)


class _PROCESSENTRY(ctypes.Structure):
    _fields_ = [("dwSize", wintypes.DWORD), ("cntUsage", wintypes.DWORD), ("th32ProcessID", wintypes.DWORD), ("th32DefaultHeapID", ctypes.c_size_t),
                ("th32ModuleID", wintypes.DWORD), ("cntThreads", wintypes.DWORD), ("th32ParentProcessID", wintypes.DWORD),
                ("pcPriClassBase", ctypes.c_long), ("dwFlags", wintypes.DWORD), ("szExeFile", ctypes.c_wchar * 260)]


# 다른 앱의 화면·소리를 대신 돌리는 프로세스: 소리를 내거나 마이크를 쓰면 그 위의 앱 것이다(Cider 의 음악은 WebView2 에서 난다)
_HELPERS = {"msedgewebview2.exe"}


def process_table():
    """{pid: (부모 pid, 실행 파일 이름)} - 지금 도는 프로세스. 못 읽으면 {}."""
    k32 = ctypes.WinDLL("kernel32", use_last_error=True)
    k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    k32.Process32FirstW.argtypes = k32.Process32NextW.argtypes = [ctypes.c_void_p, ctypes.POINTER(_PROCESSENTRY)]
    k32.CloseHandle.argtypes = [ctypes.c_void_p]
    snap = k32.CreateToolhelp32Snapshot(0x2, 0)          # TH32CS_SNAPPROCESS
    if not snap or snap == ctypes.c_void_p(-1).value:
        return {}
    try:
        e = _PROCESSENTRY()
        e.dwSize = ctypes.sizeof(_PROCESSENTRY)
        out = {}
        ok = k32.Process32FirstW(snap, ctypes.byref(e))
        while ok:
            out[e.th32ProcessID] = (e.th32ParentProcessID, e.szExeFile)
            ok = k32.Process32NextW(snap, ctypes.byref(e))
        return out
    finally:
        k32.CloseHandle(snap)


def owner_pid(pid, table):
    """pid 가 도우미 프로세스면 그것을 띄운 앱의 pid, 아니면 pid 그대로."""
    seen = set()
    while pid in table and table[pid][1].lower() in _HELPERS and pid not in seen and table[pid][0] in table:
        seen.add(pid)
        pid = table[pid][0]
    return pid


def app_of(pid, table):
    """그 프로세스를 대표하는 앱 이름. Dalu 자신(과 Dalu 의 웹뷰)이면 None, 알 수 없으면 ''."""
    owner = owner_pid(pid, table)
    if pid == os.getpid() or owner == os.getpid():
        return None
    exe = _process_exe(owner) or (table.get(owner) or (0, ""))[1]
    return pretty_name(exe)


class _Com:
    """with 블록 동안 이 스레드의 COM 을 초기화한다."""
    def __enter__(self):
        self.hr = ole32.CoInitializeEx(None, 0)       # COINIT_MULTITHREADED; 0=처음, 1=이미 초기화됨, 음수=다른 모델로 이미 초기화(그래도 사용 가능)
        return self

    def __exit__(self, *a):
        if self.hr in (0, 1):
            ole32.CoUninitialize()


def _default_device(flow=0):
    enum = ctypes.c_void_p()
    dev = ctypes.c_void_p()
    hr = ole32.CoCreateInstance(ctypes.byref(sysmon._CLSID_MMDeviceEnumerator), None, _CLSCTX_ALL,
                                ctypes.byref(sysmon._IID_IMMDeviceEnumerator), ctypes.byref(enum))
    if hr != 0 or not enum.value:
        return None, None
    if _vcall(enum, 4, ctypes.c_long, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(enum, flow, 1, ctypes.byref(dev)) != 0 or not dev.value:
        _release(enum)
        return None, None
    return enum, dev


def _activate(dev, iid):
    out = ctypes.c_void_p()
    ok = _vcall(dev, 3, ctypes.c_long, ctypes.POINTER(_GUID), ctypes.c_ulong, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))(
        dev, ctypes.byref(iid), _CLSCTX_ALL, None, ctypes.byref(out)) == 0
    return out if ok and out.value else None


def _query(ptr, iid):
    out = ctypes.c_void_p()
    ok = _vcall(ptr, 0, ctypes.c_long, ctypes.POINTER(_GUID), ctypes.POINTER(ctypes.c_void_p))(ptr, ctypes.byref(iid), ctypes.byref(out)) == 0
    return out if ok and out.value else None


# ---------------------------------------------------------------------- 마스터
def master_get(flow=0):
    """{'volume': 0~1, 'muted': bool} 또는 None. flow=1 이면 기본 마이크(녹음 장치)."""
    with _Com():
        enum = dev = vol = None
        try:
            enum, dev = _default_device(flow)
            if not dev:
                return None
            vol = _activate(dev, sysmon._IID_IAudioEndpointVolume)
            if not vol:
                return None
            sc = ctypes.c_float()
            mute = ctypes.c_int()
            if _vcall(vol, 9, ctypes.c_long, ctypes.POINTER(ctypes.c_float))(vol, ctypes.byref(sc)) != 0:
                return None
            _vcall(vol, 15, ctypes.c_long, ctypes.POINTER(ctypes.c_int))(vol, ctypes.byref(mute))
            return {"volume": round(sc.value, 4), "muted": bool(mute.value)}
        except Exception:
            return None
        finally:
            _release(vol), _release(dev), _release(enum)


def master_set(volume=None, muted=None, flow=0):
    """마스터 볼륨(0~1)/음소거를 설정한다(flow=1 이면 마이크). 성공하면 True."""
    with _Com():
        enum = dev = vol = None
        try:
            enum, dev = _default_device(flow)
            vol = _activate(dev, sysmon._IID_IAudioEndpointVolume) if dev else None
            if not vol:
                return False
            ok = True
            if volume is not None:
                v = max(0.0, min(1.0, float(volume)))
                ok &= _vcall(vol, 7, ctypes.c_long, ctypes.c_float, ctypes.c_void_p)(vol, ctypes.c_float(v), None) == 0
            if muted is not None:
                ok &= _vcall(vol, 14, ctypes.c_long, ctypes.c_int, ctypes.c_void_p)(vol, 1 if muted else 0, None) == 0
            return bool(ok)
        except Exception:
            return False
        finally:
            _release(vol), _release(dev), _release(enum)


def master_step(delta):
    """마스터 볼륨을 delta(예: +0.02)만큼 바꾼다. 새 값을 돌려준다."""
    cur = master_get()
    if cur is None:
        return None
    new = max(0.0, min(1.0, cur["volume"] + float(delta)))
    if cur["muted"] and delta > 0:
        master_set(muted=False)
    return new if master_set(volume=new) else None


# ---------------------------------------------------------------------- 앱별
def _sessions(dev):
    """기본 장치의 모든 세션 -> [{pid, state, system, ctl2(COM, 호출자가 해제), vol(COM)}]. COM 포인터는 호출자가 해제한다."""
    mgr = _activate(dev, _IID_IAudioSessionManager2)
    if not mgr:
        return [], None
    en = ctypes.c_void_p()
    out = []
    if _vcall(mgr, 5, ctypes.c_long, ctypes.POINTER(ctypes.c_void_p))(mgr, ctypes.byref(en)) != 0 or not en.value:
        _release(mgr)
        return [], None
    n = ctypes.c_int()
    _vcall(en, 3, ctypes.c_long, ctypes.POINTER(ctypes.c_int))(en, ctypes.byref(n))
    try:
        return _collect_sessions(en, n, out), (mgr, en)
    except Exception:
        _free(out, (mgr, en))          # 도중에 예외가 나도 이미 모은 COM 포인터를 돌려 준다
        raise


def _display_name(ctl):
    """세션이 스스로 정한 표시 이름(없으면 ''). IAudioSessionControl::GetDisplayName - 받은 문자열은 CoTaskMemFree 로 돌려 준다."""
    p = ctypes.c_void_p()
    if _vcall(ctl, 4, ctypes.c_long, ctypes.POINTER(ctypes.c_void_p))(ctl, ctypes.byref(p)) != 0 or not p.value:
        return ""
    try:
        return ctypes.wstring_at(p.value)
    finally:
        ole32.CoTaskMemFree(p)


def phone_name(display):
    """폰 블루투스 소리 세션이면 폰 이름, 아니면 ''. 표시 이름은 '마이크(<폰 이름> A2DP SNK)' 꼴(앞 낱말은 윈도우 언어를 따른다)."""
    d = (display or "").strip()
    i = d.upper().rfind(PHONE_SUFFIX.upper())
    if i < 0 or d[i + len(PHONE_SUFFIX):].strip() not in ("", ")"):
        return ""
    head = d[:i]
    return (head.split("(", 1)[1] if "(" in head else head).strip()


def _collect_sessions(en, n, out):
    for i in range(n.value):
        ctl = ctypes.c_void_p()
        if _vcall(en, 4, ctypes.c_long, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(en, i, ctypes.byref(ctl)) != 0 or not ctl.value:
            continue
        ctl2 = _query(ctl, _IID_IAudioSessionControl2)
        vol = _query(ctl, _IID_ISimpleAudioVolume)
        state = ctypes.c_int(-1)
        _vcall(ctl, 3, ctypes.c_long, ctypes.POINTER(ctypes.c_int))(ctl, ctypes.byref(state))
        pid = wintypes.DWORD(0)
        system = False
        if ctl2:
            _vcall(ctl2, 14, ctypes.c_long, ctypes.POINTER(wintypes.DWORD))(ctl2, ctypes.byref(pid))
            system = _vcall(ctl2, 15, ctypes.c_long)(ctl2) == 0       # IsSystemSoundsSession: S_OK(0) = 시스템 소리
        out.append({"pid": pid.value, "state": state.value, "system": system, "ctl": ctl, "ctl2": ctl2, "vol": vol, "phone": phone_name(_display_name(ctl))})
    return out


def _free(sessions, holders):
    for s in sessions:
        _release(s["vol"]), _release(s["ctl2"]), _release(s["ctl"])
    if holders:
        _release(holders[1]), _release(holders[0])


def list_apps():
    """[{id, pid, name, volume, muted, active, system, phone}] — 프로세스별로 묶은 오디오 세션 (활성 > 이름 순). 만료된 세션(state 2)은 뺀다.
    phone=True 는 블루투스로 PC 가 받고 있는 폰 소리(이름은 폰 이름)."""
    with _Com():
        enum = dev = None
        sessions, holders = [], None
        try:
            enum, dev = _default_device()
            if not dev:
                return None
            sessions, holders = _sessions(dev)
            groups = {}
            for s in sessions:
                if s["state"] == 2 or not s["vol"]:
                    continue
                key = "system" if s["system"] else f"pid:{s['pid']}"
                g = groups.setdefault(key, {"id": key, "pid": s["pid"], "system": s["system"], "vols": [], "muted": False, "active": False, "phone": ""})
                g["phone"] = g["phone"] or s.get("phone") or ""
                v = ctypes.c_float()
                m = ctypes.c_int()
                if _vcall(s["vol"], 4, ctypes.c_long, ctypes.POINTER(ctypes.c_float))(s["vol"], ctypes.byref(v)) == 0:
                    g["vols"].append(v.value)
                if _vcall(s["vol"], 6, ctypes.c_long, ctypes.POINTER(ctypes.c_int))(s["vol"], ctypes.byref(m)) == 0:
                    g["muted"] = g["muted"] or bool(m.value)
                g["active"] = g["active"] or s["state"] == 1
            apps = []
            table = process_table()
            for g in groups.values():
                name = ""
                if not g["system"]:
                    name = g["phone"] or app_of(g["pid"], table)          # 웹뷰에서 나는 소리는 그 앱 이름으로
                    if name is None:
                        continue                      # 이 앱 자신(알림음, 노치·설정 창의 웹뷰)은 믹서에 보이지 않는다
                apps.append({"id": g["id"], "pid": g["pid"], "name": name or ("system" if g["system"] else f"PID {g['pid']}"),
                             "system": g["system"], "phone": bool(g["phone"]), "volume": round(max(g["vols"]) if g["vols"] else 1.0, 4), "muted": g["muted"], "active": g["active"]})
            apps.sort(key=lambda a: (not a["active"], a["system"], a["name"].lower()))
            return apps[:MAX_APPS]
        except Exception:
            return None
        finally:
            _free(sessions, holders)
            _release(dev), _release(enum)


def set_app(app_id, volume=None, muted=None):
    """list_apps 의 id(하나 또는 여러 개)로 지정한 앱(같은 프로세스의 모든 세션)의 볼륨(0~1)/음소거를 바꾼다."""
    ids = {app_id} if isinstance(app_id, str) else set(app_id or ())
    with _Com():
        enum = dev = None
        sessions, holders = [], None
        try:
            enum, dev = _default_device()
            if not dev:
                return False
            sessions, holders = _sessions(dev)
            hit = False
            for s in sessions:
                key = "system" if s["system"] else f"pid:{s['pid']}"
                if key not in ids or not s["vol"] or s["state"] == 2:
                    continue
                okv = True          # COM 결과를 확인한다(실패해도 성공으로 답하던 것)
                if volume is not None:
                    okv = _vcall(s["vol"], 3, ctypes.c_long, ctypes.c_float, ctypes.c_void_p)(s["vol"], ctypes.c_float(max(0.0, min(1.0, float(volume)))), None) == 0 and okv
                if muted is not None:
                    okv = _vcall(s["vol"], 5, ctypes.c_long, ctypes.c_int, ctypes.c_void_p)(s["vol"], 1 if muted else 0, None) == 0 and okv
                hit = hit or okv
            return hit
        except Exception:
            return False
        finally:
            _free(sessions, holders)
            _release(dev), _release(enum)


# 소리를 낸다기보다 소리를 받아 가기만 하는 배경 프로세스(녹화 도우미): 앱별 볼륨 화면에서는 뺀다
_VIEW_HIDE = {"nvcontainer", "rtkuwp", "rtkauduservice64"}          # 녹화 도우미·사운드 카드 설정 프로그램


def merge_by_name(apps):
    """list_apps 결과를 화면용으로 묶는다: 같은 이름(프로세스가 여럿인 앱)은 한 줄(ids 에 전부).
    순서: 폰 소리, 지금 소리 내는 앱, 나머지(이름 순), 시스템 소리."""
    rows = {}
    for a in apps:
        name = str(a.get("name", ""))
        if not a.get("system") and not a.get("phone") and name.lower() in _VIEW_HIDE:
            continue
        key = "system" if a.get("system") else ("phone:" if a.get("phone") else "app:") + name.lower()
        row = rows.setdefault(key, {"key": key, "ids": [], "name": name, "parts": [], "active": False,
                                    "system": bool(a.get("system")), "phone": bool(a.get("phone"))})
        row["ids"].append(a["id"])
        row["parts"].append(a)
        row["active"] = row["active"] or a["active"]
    for row in rows.values():
        parts = row.pop("parts")
        heard = [a for a in parts if a["active"]] or parts          # 보이는 값은 지금 소리를 내는 것의 값(조용한 본체 프로세스의 100%가 아니라)
        row["volume"] = max(a["volume"] for a in heard)
        row["muted"] = all(a["muted"] for a in heard)
    return sorted(rows.values(), key=lambda r: (not r["phone"], r["system"], not r["active"], r["name"].lower()))


# ---------------------------------------------------------------------- 마이크
def mic_get():
    """기본 마이크의 {'volume','muted'} 또는 None(마이크 없음)."""
    return master_get(flow=1)


def mic_toggle_mute():
    """기본 마이크 음소거를 뒤집는다. 새 상태(True=음소거됨)를 돌려주고, 마이크가 없으면 None."""
    cur = mic_get()
    if cur is None:
        return None
    new = not cur["muted"]
    return new if master_set(muted=new, flow=1) else None


class _PKEY(ctypes.Structure):
    _fields_ = [("fmtid", _GUID), ("pid", ctypes.c_ulong)]


class _PROPVARIANT(ctypes.Structure):
    _fields_ = [("vt", ctypes.c_ushort), ("r1", ctypes.c_ushort), ("r2", ctypes.c_ushort), ("r3", ctypes.c_ushort), ("val", ctypes.c_void_p), ("pad", ctypes.c_void_p)]


def _device_id(dev):
    p = ctypes.c_void_p()
    if _vcall(dev, 5, ctypes.c_long, ctypes.POINTER(ctypes.c_void_p))(dev, ctypes.byref(p)) != 0 or not p.value:
        return ""
    try:
        return ctypes.wstring_at(p.value)
    finally:
        ole32.CoTaskMemFree(p)


def _device_name(dev):
    """장치의 표시 이름(PKEY_Device_FriendlyName)."""
    store = ctypes.c_void_p()
    if _vcall(dev, 4, ctypes.c_long, ctypes.c_ulong, ctypes.POINTER(ctypes.c_void_p))(dev, 0, ctypes.byref(store)) != 0 or not store.value:
        return ""
    value = _PROPVARIANT()
    try:
        key = _PKEY(_guid("{A45C254E-DF1C-4EFD-8020-67D146A850E0}"), 14)
        if _vcall(store, 5, ctypes.c_long, ctypes.POINTER(_PKEY), ctypes.POINTER(_PROPVARIANT))(store, ctypes.byref(key), ctypes.byref(value)) != 0:
            return ""
        return ctypes.wstring_at(value.val) if value.vt == 31 and value.val else ""          # VT_LPWSTR
    finally:
        ole32.PropVariantClear(ctypes.byref(value))
        _release(store)


def _each_mic(fn):
    """켜져 있는 녹음 장치마다 fn(장치 id, 이름, IAudioEndpointVolume). 폰 블루투스 소리(A2DP SNK)는 마이크가 아니므로 건너뛴다.
    (그것까지 음소거하면 PC 로 듣던 폰 소리가 끊긴다)"""
    enum = ctypes.c_void_p()
    if ole32.CoCreateInstance(ctypes.byref(sysmon._CLSID_MMDeviceEnumerator), None, _CLSCTX_ALL,
                              ctypes.byref(sysmon._IID_IMMDeviceEnumerator), ctypes.byref(enum)) != 0 or not enum.value:
        return False
    coll = ctypes.c_void_p()
    try:
        if _vcall(enum, 3, ctypes.c_long, ctypes.c_int, ctypes.c_ulong, ctypes.POINTER(ctypes.c_void_p))(enum, 1, 1, ctypes.byref(coll)) != 0 or not coll.value:
            return False
        n = ctypes.c_uint()
        _vcall(coll, 3, ctypes.c_long, ctypes.POINTER(ctypes.c_uint))(coll, ctypes.byref(n))
        for i in range(n.value):
            dev = ctypes.c_void_p()
            if _vcall(coll, 4, ctypes.c_long, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p))(coll, i, ctypes.byref(dev)) != 0 or not dev.value:
                continue
            vol = None
            try:
                name = _device_name(dev)
                if PHONE_SUFFIX.strip() in name.upper():
                    continue
                vol = _activate(dev, sysmon._IID_IAudioEndpointVolume)
                if vol:
                    fn(_device_id(dev), name, vol)
            finally:
                _release(vol), _release(dev)
        return True
    finally:
        _release(coll), _release(enum)


def mics():
    """[{id, name, muted}] - 켜져 있는 녹음 장치 전부. 읽지 못하면 None."""
    out = []

    def one(dev_id, name, vol):
        m = ctypes.c_int()
        if _vcall(vol, 15, ctypes.c_long, ctypes.POINTER(ctypes.c_int))(vol, ctypes.byref(m)) == 0:
            out.append({"id": dev_id, "name": name, "muted": bool(m.value)})

    with _Com():
        try:
            return out if _each_mic(one) else None
        except Exception:
            return None


def mics_mute(ids, muted):
    """ids 의 녹음 장치를 음소거/해제한다. 하나라도 바꾸지 못하면 False."""
    ids = set(ids or ())
    done = []

    def one(dev_id, name, vol):
        if dev_id in ids:
            done.append(_vcall(vol, 14, ctypes.c_long, ctypes.c_int, ctypes.c_void_p)(vol, 1 if muted else 0, None) == 0)

    with _Com():
        try:
            return bool(_each_mic(one) and done and all(done))
        except Exception:
            return False


def default_mic_ids():
    """기본 마이크와 기본 통신 마이크의 id."""
    out = []
    with _Com():
        enum = ctypes.c_void_p()
        try:
            if ole32.CoCreateInstance(ctypes.byref(sysmon._CLSID_MMDeviceEnumerator), None, _CLSCTX_ALL,
                                      ctypes.byref(sysmon._IID_IMMDeviceEnumerator), ctypes.byref(enum)) != 0 or not enum.value:
                return out
            for role in (0, 2):          # eConsole, eCommunications
                dev = ctypes.c_void_p()
                if _vcall(enum, 4, ctypes.c_long, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(enum, 1, role, ctypes.byref(dev)) == 0 and dev.value:
                    i = _device_id(dev)
                    if i and i not in out:
                        out.append(i)
                    _release(dev)
            return out
        except Exception:
            return out
        finally:
            _release(enum)


def capture_users():
    """지금 마이크를 쓰는 앱 이름들(녹음 장치의 '활성' 오디오 세션). Dalu 자신과 폰 블루투스 소리는 뺀다. 읽지 못하면 None."""
    pids = []
    with _Com():
        enum = coll = ctypes.c_void_p()
        try:
            enum = ctypes.c_void_p()
            if ole32.CoCreateInstance(ctypes.byref(sysmon._CLSID_MMDeviceEnumerator), None, _CLSCTX_ALL,
                                      ctypes.byref(sysmon._IID_IMMDeviceEnumerator), ctypes.byref(enum)) != 0 or not enum.value:
                return None
            coll = ctypes.c_void_p()
            if _vcall(enum, 3, ctypes.c_long, ctypes.c_int, ctypes.c_ulong, ctypes.POINTER(ctypes.c_void_p))(enum, 1, 1, ctypes.byref(coll)) != 0 or not coll.value:
                return None
            n = ctypes.c_uint()
            _vcall(coll, 3, ctypes.c_long, ctypes.POINTER(ctypes.c_uint))(coll, ctypes.byref(n))
            for i in range(n.value):
                dev = ctypes.c_void_p()
                if _vcall(coll, 4, ctypes.c_long, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p))(coll, i, ctypes.byref(dev)) != 0 or not dev.value:
                    continue
                try:
                    if PHONE_SUFFIX.strip() in _device_name(dev).upper():
                        continue
                    sessions, holders = _sessions(dev)
                    try:
                        pids += [s["pid"] for s in sessions if s["state"] == 1 and s["pid"] and not s["system"]]
                    finally:
                        _free(sessions, holders)
                finally:
                    _release(dev)
        except Exception:
            return None
        finally:
            _release(coll), _release(enum)
    return names_of(pids)


# 앱이 아니라 윈도우의 소리 배관이거나 Dalu 의 통화 도우미: 마이크·카메라 표시에 올리지 않는다
_NOT_APPS = {"svchost", "audiodg", "dalucall"}


def names_of(pids):
    """pid 들 -> 앱 이름 목록(순서대로, 같은 이름은 한 번, Dalu 자신·배관 프로세스·알 수 없는 것은 뺀다)."""
    if not pids:
        return []
    table = process_table()
    out = []
    for pid in pids:
        name = app_of(pid, table)
        if name and name.lower() not in _NOT_APPS and name not in out:
            out.append(name)
    return out


def phone_level(samples=8, gap=0.04):
    """블루투스로 PC 가 받는 폰 소리의 지금 크기(0~1). 그 세션이 없으면 0.0, 읽지 못하면 None."""
    with _Com():
        enum = dev = None
        sessions, holders, meters = [], None, []
        try:
            enum, dev = _default_device()
            if not dev:
                return None
            sessions, holders = _sessions(dev)
            iid = _guid("{C02216F6-8C67-4B5B-9D00-D008E73E0064}")          # IAudioMeterInformation
            meters = [m for m in (_query(s["ctl"], iid) for s in sessions if s["phone"] and s["state"] != 2) if m]
            best, value = 0.0, ctypes.c_float()
            for _ in range(samples if meters else 0):
                for meter in meters:
                    if _vcall(meter, 3, ctypes.c_long, ctypes.POINTER(ctypes.c_float))(meter, ctypes.byref(value)) == 0:
                        best = max(best, value.value)
                if best > 0:
                    break
                time.sleep(gap)
            return best
        except Exception:
            return None
        finally:
            for meter in meters:
                _release(meter)
            _free(sessions, holders)
            _release(dev), _release(enum)


def apps_matching(name_part):
    """이름에 name_part(대소문자 무시)가 들어 있는 오디오 앱들의 id 목록."""
    low = name_part.lower()
    return [a["id"] for a in (list_apps() or []) if low in a["name"].lower()]
