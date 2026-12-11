# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright (c) 2026 Flirty_BananaMilk — 상업적 이용 금지, 자세한 내용은 LICENSE
"""화면 설정(시스템 탭에서 밝기를 길게 누르면): 야간 모드 · 다크 모드 · 투명 효과. 현재 사용자(HKCU)의 윈도우 설정만 바꾼다.

- 다크 모드·투명 효과: 윈도우 설정 앱이 쓰는 레지스트리 값을 바꾸고, 바뀌었다고 알린다(WM_SETTINGCHANGE 'ImmersiveColorSet').
- 야간 모드: 윈도우가 공개한 방법이 없다. 상태 기록(CloudStore 의 바이너리)이 아는 꼴일 때만 바꾸고, 모르는 꼴이면 손대지 않는다
  (그때 snapshot()['night'] 는 None 이고, 화면의 야간 모드 칸은 윈도우의 야간 모드 설정 창을 연다).
읽기·쓰기·알림은 모듈 함수(_read/_write/_broadcast) 하나씩을 거치므로 시험에서 바꿔 끼울 수 있다.
"""
import ctypes
import threading
import time
import winreg
from ctypes import wintypes

PERSONALIZE = r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize"
NIGHT_KEY = (r"Software\Microsoft\Windows\CurrentVersion\CloudStore\Store\DefaultAccount\Current"
             r"\default$windows.data.bluelightreduction.bluelightreductionstate\windows.data.bluelightreduction.bluelightreductionstate")
PAGES = {"display": "ms-settings:display", "night": "ms-settings:nightlight"}          # 여는 것이 허용된 설정 창


def _read(key, name):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key) as k:
            return winreg.QueryValueEx(k, name)[0]
    except OSError:
        return None


def _write(key, name, kind, value):
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, key, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, name, 0, kind, value)
        return True
    except OSError:
        return False


def _broadcast():
    """열려 있는 창들에 '색 설정이 바뀌었다'고 알린다. 응답 없는 창이 있어도 부른 쪽이 기다리지 않게 따로 돈다."""
    def run():
        try:
            fn = ctypes.windll.user32.SendMessageTimeoutW
            fn.argtypes = [wintypes.HWND, wintypes.UINT, wintypes.WPARAM, wintypes.LPCWSTR, wintypes.UINT, wintypes.UINT, ctypes.c_void_p]
            fn(0xFFFF, 0x001A, 0, "ImmersiveColorSet", 0x0002, 200, None)          # HWND_BROADCAST, WM_SETTINGCHANGE, SMTO_ABORTIFHUNG
        except Exception:
            pass
    threading.Thread(target=run, daemon=True).start()


# ---------------------------------------------------------------------- 야간 모드 기록
# 꼴: "CB 01 00" + 8~17 번째 머리 + [18]=안쪽 길이 + "CB 01 00" + (켜져 있으면 "10 00") + 나머지.  [10..14] 는 바뀐 시각(초, 5바이트 가변 정수)
def night_parse(data):
    """True=켜짐, False=꺼짐, None=모르는 꼴(손대지 않는다)."""
    if not isinstance(data, (bytes, bytearray)) or len(data) < 30:
        return None
    d = bytes(data)
    if d[0:4] != b"CB\x01\x00" or d[15:18] != b"\x2a\x2b\x0e" or d[19:23] != b"CB\x01\x00":
        return None
    if not all(d[i] & 0x80 for i in range(10, 14)) or d[14] & 0x80:
        return None
    if d[23:25] == b"\x10\x00":
        return True
    return False if d[23:25] == b"\xd0\x0a" else None


def night_blob(data, on, now=None):
    """지금 기록 data 를 켜짐/꺼짐 on 으로 바꾼 새 기록(바꿀 것이 없거나 모르는 꼴이면 None)."""
    cur = night_parse(data)
    if cur is None or cur == bool(on):
        return None
    d = bytearray(data)
    if not 2 <= d[18] + (2 if on else -2) <= 0x7F:          # 길이가 한 바이트를 넘는 기록은 이 방식으로 고치지 않는다(망가뜨리지 않게)
        return None
    if on:
        d[23:23] = b"\x10\x00"
        d[18] += 2
    else:
        del d[23:25]
        d[18] -= 2
    old = sum((d[10 + i] & 0x7F) << (7 * i) for i in range(5))
    stamp = max(int(time.time() if now is None else now), old + 1)          # 이전 기록보다 새것이어야 윈도우가 받아들인다
    for i in range(5):
        d[10 + i] = ((stamp >> (7 * i)) & 0x7F) | (0x80 if i < 4 else 0)
    return bytes(d)


# ---------------------------------------------------------------------- 밖에서 쓰는 것
def snapshot():
    """{'night': bool|None, 'dark': bool|None, 'glass': bool|None} - None 은 이 PC 에서 읽을 수 없음."""
    apps = _read(PERSONALIZE, "AppsUseLightTheme")
    system = _read(PERSONALIZE, "SystemUsesLightTheme")
    glass = _read(PERSONALIZE, "EnableTransparency")
    unread = apps is None and system is None
    apps = 1 if apps is None else apps          # 값이 없으면 윈도우 기본인 밝은 모드
    system = 1 if system is None else system
    return {"night": night_parse(_read(NIGHT_KEY, "Data")),
            "dark": None if unread else (not apps and not system),
            "glass": None if glass is None else bool(glass)}


def set_value(name, on):
    """name: 'night' | 'dark' | 'glass'. 성공하면 True."""
    on = bool(on)
    if name == "night":
        data = _read(NIGHT_KEY, "Data")
        if night_parse(data) is None:
            return False
        if night_parse(data) == on:
            return True
        return _write(NIGHT_KEY, "Data", winreg.REG_BINARY, night_blob(data, on))
    if name == "dark":
        ok = _write(PERSONALIZE, "AppsUseLightTheme", winreg.REG_DWORD, 0 if on else 1)
        ok = _write(PERSONALIZE, "SystemUsesLightTheme", winreg.REG_DWORD, 0 if on else 1) and ok
    elif name == "glass":
        ok = _write(PERSONALIZE, "EnableTransparency", winreg.REG_DWORD, 1 if on else 0)
    else:
        return False
    if ok:
        _broadcast()
    return ok
