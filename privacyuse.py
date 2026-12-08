# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright (c) 2026 Flirty_BananaMilk — 상업적 이용 금지, 자세한 내용은 LICENSE
"""마이크·카메라를 지금 쓰는 앱. 둘 다 일반 권한으로 되고 아무것도 바꾸지 않는다.

- 마이크: 녹음 장치의 오디오 세션 중 '활성'인 것(audiomix.capture_users).
- 카메라: Media Foundation 의 카메라 활동 알림(MFCreateSensorActivityMonitor). 쓰는 프로세스가 바뀔 때마다 윈도우가 알려 준다.
(개인 정보 설정의 사용 기록(ConsentStore)은 최신 Windows 에서 갱신이 멈춰 쓰지 않는다.)
못 보는 것: 장치를 윈도우의 이 길을 거치지 않고 직접 여는 프로그램.
"""
import ctypes
import threading
from ctypes import wintypes

import audiomix
from sysmon import _guid, _release, _vcall

_HRESULT = ctypes.c_long
_QI = ctypes.WINFUNCTYPE(_HRESULT, ctypes.c_void_p, ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p))
_REF = ctypes.WINFUNCTYPE(ctypes.c_ulong, ctypes.c_void_p)
_ONREPORT = ctypes.WINFUNCTYPE(_HRESULT, ctypes.c_void_p, ctypes.c_void_p)


class _Vtbl(ctypes.Structure):
    _fields_ = [("qi", _QI), ("addref", _REF), ("release", _REF), ("report", _ONREPORT)]


class _Callback(ctypes.Structure):
    _fields_ = [("vtbl", ctypes.POINTER(_Vtbl))]


class CameraWatch:
    """카메라를 쓰는 프로세스를 지켜본다. start() 뒤에는 pids() 가 지금 쓰는 프로세스들을 돌려준다."""

    def __init__(self, log=None):
        self._log = log or (lambda s: None)
        self._lock = threading.Lock()
        self._devices = {}              # 카메라(장치 경로) -> 지금 영상을 받는 pid 들
        self._monitor = ctypes.c_void_p()
        self.available = False
        wanted = {bytes(_guid("{00000000-0000-0000-C000-000000000046}")), bytes(_guid("{DE5072EE-DBE3-46DC-8A87-B6F631194751}"))}

        def query(this, riid, out):
            if ctypes.string_at(riid, 16) in wanted:
                out[0] = this
                return 0
            out[0] = None
            return -2147467262          # E_NOINTERFACE

        # 이 객체는 파이썬이 갖고 있으므로 참조 수로 지우지 않는다
        self._vtbl = _Vtbl(_QI(query), _REF(lambda this: 1), _REF(lambda this: 1), _ONREPORT(self._on_report))
        self._callback = _Callback(ctypes.pointer(self._vtbl))

    def start(self):
        """지켜보기 시작. 부른 스레드는 살아 있어야 한다(그 스레드에서 COM 을 켠다). 성공하면 True."""
        try:
            ctypes.windll.ole32.CoInitializeEx(None, 0)
            if ctypes.windll.mfplat.MFStartup(0x00020070, 0) != 0:
                return False
            create = ctypes.WinDLL("mfsensorgroup").MFCreateSensorActivityMonitor
            create.restype = _HRESULT
            create.argtypes = [ctypes.c_void_p, ctypes.POINTER(ctypes.c_void_p)]
            hr = create(ctypes.byref(self._callback), ctypes.byref(self._monitor))
            if hr != 0 or not self._monitor.value:
                self._log(f"camera watch not available (0x{hr & 0xffffffff:08X})")
                return False
            hr = _vcall(self._monitor, 3, _HRESULT)(self._monitor)          # Start
            if hr != 0:
                self._log(f"camera watch did not start (0x{hr & 0xffffffff:08X})")
                return False
            self.available = True
            return True
        except Exception as e:
            self._log(f"camera watch error: {type(e).__name__}")
            return False

    def stop(self):
        if self.available:
            try:
                _vcall(self._monitor, 4, _HRESULT)(self._monitor)
            except Exception:
                pass
            self.available = False

    def pids(self):
        with self._lock:
            return [pid for pids in self._devices.values() for pid in pids]

    def _on_report(self, this, report):
        try:
            rep = ctypes.c_void_p(report)
            count = wintypes.ULONG()
            _vcall(rep, 3, _HRESULT, ctypes.POINTER(wintypes.ULONG))(rep, ctypes.byref(count))
            for i in range(count.value):
                dev = ctypes.c_void_p()
                if _vcall(rep, 4, _HRESULT, wintypes.ULONG, ctypes.POINTER(ctypes.c_void_p))(rep, i, ctypes.byref(dev)) != 0 or not dev.value:
                    continue
                try:
                    self._read_device(dev, i)
                finally:
                    _release(dev)
        except Exception as e:
            self._log(f"camera report error: {type(e).__name__}")
        return 0

    def _read_device(self, dev, index):
        link = ctypes.create_unicode_buffer(1024)
        written = wintypes.ULONG()
        _vcall(dev, 4, _HRESULT, ctypes.c_void_p, wintypes.ULONG, ctypes.POINTER(wintypes.ULONG))(dev, link, 1024, ctypes.byref(written))
        count = wintypes.ULONG()
        _vcall(dev, 5, _HRESULT, ctypes.POINTER(wintypes.ULONG))(dev, ctypes.byref(count))
        pids = []
        for j in range(count.value):
            act = ctypes.c_void_p()
            if _vcall(dev, 6, _HRESULT, wintypes.ULONG, ctypes.POINTER(ctypes.c_void_p))(dev, j, ctypes.byref(act)) != 0 or not act.value:
                continue
            try:
                pid, streaming = wintypes.ULONG(), wintypes.BOOL()
                _vcall(act, 3, _HRESULT, ctypes.POINTER(wintypes.ULONG))(act, ctypes.byref(pid))
                _vcall(act, 4, _HRESULT, ctypes.POINTER(wintypes.BOOL))(act, ctypes.byref(streaming))
                if streaming.value and pid.value:
                    pids.append(pid.value)
            finally:
                _release(act)
        key = link.value or f"camera {index}"
        with self._lock:
            if pids:
                self._devices[key] = pids
            else:
                self._devices.pop(key, None)


def snapshot(camera=None):
    """{'mic': [앱 이름...], 'cam': [앱 이름...]}. camera 는 start() 한 CameraWatch."""
    return {"mic": audiomix.capture_users() or [],
            "cam": audiomix.names_of(camera.pids()) if camera is not None else []}
