# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright (c) 2026 Flirty_BananaMilk — 상업적 이용 금지, 자세한 내용은 LICENSE
"""통화용 마이크 고르기(윈도우 코어 오디오): 쓸 수 있는 녹음 장치 목록을 읽고, 윈도우의 '기본 통신 장치'(녹음)를 읽고 바꾼다.

PC로 통화(블루투스 핸즈프리)의 소리는 윈도우가 이어 주기 때문에 통화 API 에는 마이크를 고르는 기능이 없다. 그래서 통화 중에만 '기본 통신 녹음 장치'를
사용자가 고른 마이크로 바꾸고, 통화가 끝나면 원래대로 되돌린다(dalu.py 가 한다). 이 파일은 그 바탕이 되는 읽기·쓰기만 한다.
- 기본 통신 장치 바꾸기는 문서화되지 않은 윈도우 인터페이스(IPolicyConfig)를 쓴다(윈도우 소리 설정·여러 소리 전환 프로그램이 쓰는 같은 방법).
- 바꾸는 것은 '통신' 역할 하나뿐이다. '기본 장치' 역할은 건드리지 않는다.
"""
import ctypes

import sysmon
from sysmon import _CLSCTX_ALL, _GUID, _vcall, _release

ole32 = ctypes.windll.ole32
ole32.CoTaskMemFree.argtypes = [ctypes.c_void_p]

E_CAPTURE = 1                   # EDataFlow.eCapture
E_CONSOLE, E_MULTIMEDIA, E_COMMUNICATIONS = 0, 1, 2          # ERole
DEVICE_STATE_ACTIVE = 1

_CLSID_PolicyConfig = sysmon._guid("{870AF99C-171D-4F9E-AF0D-E63DF40C2BC9}")
_IID_IPolicyConfig = sysmon._guid("{F8679F50-850A-41CF-9C72-430F290290C8}")


class _Com:
    def __enter__(self):
        self.hr = ole32.CoInitializeEx(None, 0)
        return self

    def __exit__(self, *a):
        if self.hr in (0, 1):
            ole32.CoUninitialize()


def _enumerator():
    enum = ctypes.c_void_p()
    hr = ole32.CoCreateInstance(ctypes.byref(sysmon._CLSID_MMDeviceEnumerator), None, _CLSCTX_ALL,
                                ctypes.byref(sysmon._IID_IMMDeviceEnumerator), ctypes.byref(enum))
    return enum if hr == 0 and enum.value else None


def _device_id(dev):
    pid = ctypes.c_wchar_p()
    if _vcall(dev, 5, ctypes.c_long, ctypes.POINTER(ctypes.c_wchar_p))(dev, ctypes.byref(pid)) == 0 and pid.value:
        s = pid.value
        ole32.CoTaskMemFree(pid)
        return s
    return ""


def _device_name(dev):
    store = ctypes.c_void_p()
    try:
        if _vcall(dev, 4, ctypes.c_long, ctypes.c_ulong, ctypes.POINTER(ctypes.c_void_p))(dev, 0, ctypes.byref(store)) != 0 or not store.value:
            return ""
        pv = (ctypes.c_ubyte * 24)()
        if _vcall(store, 5, ctypes.c_long, ctypes.POINTER(sysmon._PROPERTYKEY), ctypes.c_void_p)(
                store, ctypes.byref(sysmon._PKEY_FriendlyName), ctypes.addressof(pv)) != 0:
            return ""
        name = ""
        if ctypes.c_ushort.from_buffer(pv).value == 31:          # VT_LPWSTR
            ptr = ctypes.c_void_p.from_buffer(pv, 8).value
            if ptr:
                name = ctypes.wstring_at(ptr)
        ole32.PropVariantClear(ctypes.byref(pv))
        return name
    finally:
        _release(store)


def default_id(role=E_COMMUNICATIONS):
    """기본 녹음 장치(역할: 통신/기본)의 id. 없으면 ''."""
    with _Com():
        enum, dev = _enumerator(), ctypes.c_void_p()
        try:
            if not enum:
                return ""
            if _vcall(enum, 4, ctypes.c_long, ctypes.c_int, ctypes.c_int, ctypes.POINTER(ctypes.c_void_p))(enum, E_CAPTURE, role, ctypes.byref(dev)) != 0 or not dev.value:
                return ""
            return _device_id(dev)
        except Exception:
            return ""
        finally:
            _release(dev), _release(enum)


def list_capture():
    """쓸 수 있는(켜져 있는) 녹음 장치 [{id, name}]. 읽지 못하면 []."""
    out = []
    with _Com():
        enum, coll = _enumerator(), ctypes.c_void_p()
        try:
            if not enum:
                return []
            if _vcall(enum, 3, ctypes.c_long, ctypes.c_int, ctypes.c_ulong, ctypes.POINTER(ctypes.c_void_p))(enum, E_CAPTURE, DEVICE_STATE_ACTIVE, ctypes.byref(coll)) != 0 or not coll.value:
                return []
            n = ctypes.c_uint()
            if _vcall(coll, 3, ctypes.c_long, ctypes.POINTER(ctypes.c_uint))(coll, ctypes.byref(n)) != 0:
                return []
            for i in range(min(int(n.value), 32)):
                dev = ctypes.c_void_p()
                try:
                    if _vcall(coll, 4, ctypes.c_long, ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p))(coll, i, ctypes.byref(dev)) != 0 or not dev.value:
                        continue
                    did = _device_id(dev)
                    if did:
                        out.append({"id": did, "name": _device_name(dev) or did})
                finally:
                    _release(dev)
            return out
        except Exception:
            return out
        finally:
            _release(coll), _release(enum)


def set_default_communications(device_id):
    """기본 통신 녹음 장치를 바꾼다. 성공하면 True. 목록에 없는 id 는 거절한다."""
    if not device_id or device_id not in {d["id"] for d in list_capture()}:
        return False
    with _Com():
        pc = ctypes.c_void_p()
        try:
            if ole32.CoCreateInstance(ctypes.byref(_CLSID_PolicyConfig), None, _CLSCTX_ALL, ctypes.byref(_IID_IPolicyConfig), ctypes.byref(pc)) != 0 or not pc.value:
                return False
            # IPolicyConfig::SetDefaultEndpoint(PCWSTR deviceId, ERole role): 13 번째 메서드(IUnknown 3 + 10)
            hr = _vcall(pc, 13, ctypes.c_long, ctypes.c_wchar_p, ctypes.c_int)(pc, device_id, E_COMMUNICATIONS)
            return hr == 0
        except Exception:
            return False
        finally:
            _release(pc)
