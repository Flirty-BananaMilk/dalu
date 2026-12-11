# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright (c) 2026 Flirty_BananaMilk — 상업적 이용 금지, 자세한 내용은 LICENSE
"""노치 뒤의 화면을 '노치 창만 빼고' 읽는 방법들 (deskcap.py 가 쓴다).

노치 창을 다른 캡처에서 숨기지 않으므로 스크린샷·녹화·화면 공유에 살아 있는 유리가 그대로 찍힌다.

- Wgc: Windows.Graphics.Capture 모니터 캡처 + IDisplayGraphicsCaptureSession.SetWindowExclusionList (최신 윈도우에만 있다)
- Mag: 돋보기(Magnification) API 의 창 제외 목록 (위 기능이 없는 윈도우용. 윈도우 문서상 지원이 중단된 함수라 언제든 안 될 수 있다)

규칙: 한 객체의 모든 호출(open 포함)은 같은 스레드(캡처 스레드)에서 한다. (돋보기는 안에서 전용 스레드를 쓴다)
grab(x, y, w, h) 는 화면의 물리 픽셀 영역을 out_w x out_h 로 줄인 BGR 바이트를 돌려준다. 새 화면이 없으면 None.
못 쓰는 환경이면 Unavailable, 쓰던 중에 망가지면 CaptureLost.
"""
import ctypes as C
import queue
import threading
import time
import uuid
from ctypes import wintypes as W


class Unavailable(Exception):
    """이 PC 에서는 이 방법을 쓸 수 없다."""


class CaptureLost(Exception):
    """쓰던 캡처가 끊겼다(그래픽 장치 변경 등). 다시 열면 될 수 있다."""


_user32 = C.WinDLL("user32", use_last_error=True)
_gdi32 = C.WinDLL("gdi32", use_last_error=True)
_kernel32 = C.WinDLL("kernel32", use_last_error=True)


class _BIH(C.Structure):
    _fields_ = [("biSize", W.DWORD), ("biWidth", W.LONG), ("biHeight", W.LONG), ("biPlanes", W.WORD), ("biBitCount", W.WORD),
                ("biCompression", W.DWORD), ("biSizeImage", W.DWORD), ("biXPelsPerMeter", W.LONG), ("biYPelsPerMeter", W.LONG),
                ("biClrUsed", W.DWORD), ("biClrImportant", W.DWORD)]


_gdi32.CreateCompatibleDC.argtypes = [W.HDC]
_gdi32.CreateCompatibleDC.restype = W.HDC
_gdi32.DeleteDC.argtypes = [W.HDC]
_gdi32.CreateDIBSection.argtypes = [W.HDC, C.c_void_p, W.UINT, C.POINTER(C.c_void_p), W.HANDLE, W.DWORD]
_gdi32.CreateDIBSection.restype = W.HBITMAP
_gdi32.SelectObject.argtypes = [W.HDC, W.HGDIOBJ]
_gdi32.SelectObject.restype = W.HGDIOBJ
_gdi32.DeleteObject.argtypes = [W.HGDIOBJ]
_gdi32.SetStretchBltMode.argtypes = [W.HDC, C.c_int]
_gdi32.StretchDIBits.argtypes = [W.HDC] + [C.c_int] * 8 + [C.c_void_p, C.c_void_p, W.UINT, W.DWORD]


class Shrinker:
    """메모리에 있는 BGRA 그림 조각을 GDI 로(파이썬 반복 없이) out_w x out_h 안의 원하는 자리에 줄여 넣는다."""

    def __init__(self, out_w, out_h):
        self.w, self.h = out_w, out_h
        self.dc = _gdi32.CreateCompatibleDC(None)
        self.bits = C.c_void_p()
        bi = _BIH(C.sizeof(_BIH), out_w, -out_h, 1, 32, 0, 0, 0, 0, 0, 0)
        self.bmp = _gdi32.CreateDIBSection(self.dc, C.byref(bi), 0, C.byref(self.bits), None, 0)
        if not self.bmp or not self.bits.value:
            if self.bmp:
                _gdi32.DeleteObject(self.bmp)
            _gdi32.DeleteDC.argtypes = [W.HDC]
            _gdi32.DeleteDC(self.dc)
            raise Unavailable("CreateDIBSection failed")
        self.old = _gdi32.SelectObject(self.dc, self.bmp)
        _gdi32.SetStretchBltMode(self.dc, 4)          # HALFTONE

    def draw(self, pointer, stride, src_w, src_h, dx=0, dy=0, dw=None, dh=None):
        """pointer: 위에서 아래로 놓인 32비트 BGRA, 한 줄 stride 바이트."""
        bi = _BIH(C.sizeof(_BIH), stride // 4, -src_h, 1, 32, 0, 0, 0, 0, 0, 0)
        _gdi32.StretchDIBits(self.dc, dx, dy, self.w if dw is None else dw, self.h if dh is None else dh,
                             0, 0, src_w, src_h, pointer, C.byref(bi), 0, 0x00CC0020)

    def clear(self):
        C.memset(self.bits, 0, self.w * self.h * 4)

    def bgr(self):
        raw = C.string_at(self.bits, self.w * self.h * 4)
        out = bytearray(self.w * self.h * 3)
        out[0::3] = raw[0::4]
        out[1::3] = raw[1::4]
        out[2::3] = raw[2::4]
        return bytes(out)

    def close(self):
        if self.dc:
            _gdi32.SelectObject(self.dc, self.old)
            _gdi32.DeleteObject(self.bmp)
            _gdi32.DeleteDC(self.dc)
            self.dc = None


# ====================================================================== Windows.Graphics.Capture
# 인터페이스 ID 와 메서드 순서는 윈도우의 System32\WinMetadata\Windows.Graphics.winmd 에서 읽은 값이다.
_IID = {
    "IUnknown": "00000000-0000-0000-c000-000000000046", "IInspectable": "af86e2e0-b12d-4c6a-9c5a-d7aa65101e90",
    "IAgileObject": "94ea2b94-e9cc-49e0-c0ff-ee64ca8f5b90", "IClosable": "30d5a829-7fa4-4026-83bb-d75bae4ea99e",
    "IDXGIDevice": "54ec77fa-1377-44e6-8c32-88fd5f44c84c", "ID3D11Texture2D": "6f15aaf2-d208-4e89-9ab4-489535d34f9c",
    "DxgiAccess": "a9b3d012-3df2-4ee3-b8d1-8695f457d3c1", "ItemInterop": "3628e81b-3cac-4c60-b7f4-23ce0e0c3356",
    "Item": "79c3f95b-31f7-4ec2-a464-632ef5d30760", "PoolStatics2": "589b103f-6bbc-5df5-a991-02e28b3b66d5",
    "Frame3": "71616dc8-fea5-5741-a3d8-591acc39a9ee", "Session2": "2c39ae40-7d2e-5044-804e-8b6799d4cf9e",
    "Session3": "f2cdd966-22ae-5ea1-9596-3a289344c3be", "DisplaySession": "bb91f61b-218a-587d-8580-2701a74c0525",
    # IIterable<WindowId>, IIterator<WindowId> (WinRT 매개 변수 형식의 정해진 계산식으로 만든 값)
    "IterableWindowId": "745698bf-22ad-5c0d-b0e0-07d35a1c9719", "IteratorWindowId": "ba0a30a1-c082-5671-ac07-7aaa4f269670",
}
_HR = C.c_long
_E_NOINTERFACE, _E_NOTIMPL, _E_BOUNDS = -2147467262, -2147467263, -2147483637


class _GUID(C.Structure):
    _fields_ = [("b", C.c_ubyte * 16)]


def _guid(name):
    g = _GUID()
    C.memmove(g.b, uuid.UUID(_IID[name]).bytes_le, 16)
    return g


def _call(ptr, index, argtypes, *args, what="", restype=_HR):
    """COM 객체의 index 번째 메서드를 부른다."""
    if not ptr:
        raise CaptureLost(f"{what}: null object")
    vtbl = C.cast(ptr, C.POINTER(C.POINTER(C.c_void_p))).contents
    r = C.WINFUNCTYPE(restype, C.c_void_p, *argtypes)(vtbl[index])(ptr, *args)
    if restype is _HR and r < 0:
        raise CaptureLost(f"{what or index} failed 0x{r & 0xffffffff:08x}")
    return r


def _release(ptr):
    if ptr:
        _call(ptr, 2, [], what="Release", restype=C.c_ulong)


def _qi(ptr, name):
    out = C.c_void_p()
    _call(ptr, 0, [C.POINTER(_GUID), C.POINTER(C.c_void_p)], C.byref(_guid(name)), C.byref(out), what=f"QueryInterface {name}")
    return out


def _close_and_release(ptr):
    """IClosable.Close 뒤에 Release. 정리 중의 실패는 무시한다."""
    if not ptr:
        return
    try:
        c = _qi(ptr, "IClosable")
        try:
            _call(c, 6, [], what="Close")
        finally:
            _release(c)
    except CaptureLost:
        pass
    try:
        _release(ptr)
    except CaptureLost:
        pass


class _ComStruct(C.Structure):
    _fields_ = [("vtbl", C.c_void_p)]


class _ComObject:
    """파이썬으로 만든 아주 작은 WinRT 객체(윈도우에 창 목록을 넘길 때만 쓴다). 수명은 파이썬이 관리한다."""

    def __init__(self, iids, methods):
        self.iids = {uuid.UUID(_IID[n]).bytes_le for n in iids}
        base = [
            (C.WINFUNCTYPE(_HR, C.c_void_p, C.POINTER(_GUID), C.POINTER(C.c_void_p)), self._query),
            (C.WINFUNCTYPE(C.c_ulong, C.c_void_p), lambda this: 2),
            (C.WINFUNCTYPE(C.c_ulong, C.c_void_p), lambda this: 1),
            (C.WINFUNCTYPE(_HR, C.c_void_p, C.c_void_p, C.c_void_p), lambda this, a, b: _E_NOTIMPL),
            (C.WINFUNCTYPE(_HR, C.c_void_p, C.c_void_p), lambda this, a: _E_NOTIMPL),
            (C.WINFUNCTYPE(_HR, C.c_void_p, C.POINTER(C.c_int)), self._trust),
        ]
        self.funcs = [t(f) for t, f in base + methods]
        self.table = (C.c_void_p * len(self.funcs))(*[C.cast(f, C.c_void_p) for f in self.funcs])
        self.obj = _ComStruct(C.cast(self.table, C.c_void_p))
        self.ptr = C.c_void_p(C.addressof(self.obj))

    def _query(self, this, riid, ppv):
        if bytes(riid.contents.b) in self.iids:
            ppv[0] = this
            return 0
        ppv[0] = None
        return _E_NOINTERFACE

    def _trust(self, this, level):
        level[0] = 0
        return 0


def _window_id_list(hwnds, keep):
    """IIterable<WindowId>. 만든 객체는 keep 목록에 담아 캡처 세션이 닫힐 때까지 살려 둔다."""
    ids = [int(h) for h in hwnds]

    def iterator():
        pos = [0]

        def current(this, out):
            if pos[0] >= len(ids):
                return _E_BOUNDS
            out[0] = ids[pos[0]]
            return 0

        def has(this, out):
            out[0] = 1 if pos[0] < len(ids) else 0
            return 0

        def move(this, out):
            pos[0] = min(pos[0] + 1, len(ids))
            out[0] = 1 if pos[0] < len(ids) else 0
            return 0

        def many(this, cap, items, actual):
            n = min(cap, len(ids) - pos[0])
            for i in range(n):
                items[i] = ids[pos[0] + i]
            pos[0] += n
            actual[0] = n
            return 0

        it = _ComObject(["IUnknown", "IInspectable", "IAgileObject", "IteratorWindowId"], [
            (C.WINFUNCTYPE(_HR, C.c_void_p, C.POINTER(C.c_uint64)), current),
            (C.WINFUNCTYPE(_HR, C.c_void_p, C.POINTER(C.c_ubyte)), has),
            (C.WINFUNCTYPE(_HR, C.c_void_p, C.POINTER(C.c_ubyte)), move),
            (C.WINFUNCTYPE(_HR, C.c_void_p, C.c_uint32, C.POINTER(C.c_uint64), C.POINTER(C.c_uint32)), many),
        ])
        keep.append(it)
        return it

    def first(this, out):
        out[0] = iterator().ptr.value
        return 0

    obj = _ComObject(["IUnknown", "IInspectable", "IAgileObject", "IterableWindowId"], [(C.WINFUNCTYPE(_HR, C.c_void_p, C.POINTER(C.c_void_p)), first)])
    keep.append(obj)
    return obj


class _SizeInt32(C.Structure):
    _fields_ = [("w", C.c_int32), ("h", C.c_int32)]


class _TexDesc(C.Structure):
    _fields_ = [("Width", C.c_uint), ("Height", C.c_uint), ("MipLevels", C.c_uint), ("ArraySize", C.c_uint), ("Format", C.c_uint),
                ("SampleCount", C.c_uint), ("SampleQuality", C.c_uint), ("Usage", C.c_uint), ("BindFlags", C.c_uint),
                ("CPUAccessFlags", C.c_uint), ("MiscFlags", C.c_uint)]


class _Box(C.Structure):
    _fields_ = [("left", C.c_uint), ("top", C.c_uint), ("front", C.c_uint), ("right", C.c_uint), ("bottom", C.c_uint), ("back", C.c_uint)]


class _Mapped(C.Structure):
    _fields_ = [("pData", C.c_void_p), ("RowPitch", C.c_uint), ("DepthPitch", C.c_uint)]


class _MonitorInfo(C.Structure):
    _fields_ = [("cbSize", W.DWORD), ("rcMonitor", W.RECT), ("rcWork", W.RECT), ("dwFlags", W.DWORD)]


_user32.MonitorFromPoint.argtypes = [W.POINT, W.DWORD]
_user32.MonitorFromPoint.restype = W.HMONITOR
_user32.GetMonitorInfoW.argtypes = [W.HMONITOR, C.POINTER(_MonitorInfo)]


def monitor_at(x, y):
    """(hmonitor, (left, top, right, bottom)) : 점에 가장 가까운 모니터."""
    h = _user32.MonitorFromPoint(W.POINT(int(x), int(y)), 2)
    info = _MonitorInfo(C.sizeof(_MonitorInfo))
    if not h or not _user32.GetMonitorInfoW(h, C.byref(info)):
        raise CaptureLost("monitor not found")
    r = info.rcMonitor
    return h, (r.left, r.top, r.right, r.bottom)


def crop_to_monitor(rect, mon, out_w, out_h):
    """rect=(x,y,w,h) 와 모니터 영역의 겹치는 부분 -> (모니터 안 좌표 sx, sy, sw, sh, 출력 안의 자리 dx, dy, dw, dh). 겹치지 않으면 None."""
    x, y, w, h = rect
    l, t, r, b = mon
    ix, iy = max(x, l), max(y, t)
    ix2, iy2 = min(x + w, r), min(y + h, b)
    if w < 4 or h < 4 or ix2 - ix < 4 or iy2 - iy < 4:
        return None
    dx, dy = round((ix - x) * out_w / w), round((iy - y) * out_h / h)
    dw, dh = round((ix2 - x) * out_w / w) - dx, round((iy2 - y) * out_h / h) - dy
    return ix - l, iy - t, ix2 - ix, iy2 - iy, dx, dy, max(1, dw), max(1, dh)


class Wgc:
    """모니터 하나를 캡처하면서 노치 창만 제외 목록에 넣는다."""

    name = "wgc"
    FIRST_FRAME_TIMEOUT = 3.0

    def __init__(self, hwnd, out_w, out_h):
        self.hwnd, self.out_w, self.out_h = int(hwnd), out_w, out_h
        self._combase = C.WinDLL("combase")
        self._d3d11 = C.WinDLL("d3d11")
        self._dev = self._ctx = self._winrt = None
        self._item = self._pool = self._session = self._staging = None
        self._staging_size = None
        self._keep = []
        self._key = None
        self._region = None
        self._iteration = 0
        self._got_frame = False
        self._started = 0.0
        self._shrink = None
        try:
            self._combase.RoInitialize(1)
            self._shrink = Shrinker(out_w, out_h)
            self._open_device()
            self._check_support()
        except Unavailable:
            self.close()
            raise
        except (CaptureLost, OSError, AttributeError) as e:
            self.close()
            raise Unavailable(str(e)) from e

    # ---- 장치
    def _open_device(self):
        self._dev, self._ctx = C.c_void_p(), C.c_void_p()
        create = self._d3d11.D3D11CreateDevice
        create.argtypes = [C.c_void_p, C.c_int, C.c_void_p, C.c_uint, C.c_void_p, C.c_uint, C.c_uint, C.POINTER(C.c_void_p), C.c_void_p, C.POINTER(C.c_void_p)]
        create.restype = _HR
        if create(None, 1, None, 0x20, None, 0, 7, C.byref(self._dev), None, C.byref(self._ctx)) < 0:
            raise Unavailable("D3D11CreateDevice failed")
        dxgi = _qi(self._dev, "IDXGIDevice")
        try:
            wrap = self._d3d11.CreateDirect3D11DeviceFromDXGIDevice
            wrap.argtypes = [C.c_void_p, C.POINTER(C.c_void_p)]
            wrap.restype = _HR
            self._winrt = C.c_void_p()
            if wrap(dxgi, C.byref(self._winrt)) < 0:
                raise Unavailable("CreateDirect3D11DeviceFromDXGIDevice failed")
        finally:
            _release(dxgi)

    def _factory(self, cls, name):
        hs = C.c_void_p()
        make = self._combase.WindowsCreateString
        make.argtypes = [W.LPCWSTR, C.c_uint32, C.POINTER(C.c_void_p)]
        make.restype = _HR
        if make(cls, len(cls), C.byref(hs)) < 0:
            raise Unavailable("WindowsCreateString failed")
        get = self._combase.RoGetActivationFactory
        get.argtypes = [C.c_void_p, C.POINTER(_GUID), C.POINTER(C.c_void_p)]
        get.restype = _HR
        out = C.c_void_p()
        hr = get(hs, C.byref(_guid(name)), C.byref(out))
        free = self._combase.WindowsDeleteString
        free.argtypes = [C.c_void_p]
        free(hs)
        if hr < 0:
            raise Unavailable(f"{cls} 0x{hr & 0xffffffff:08x}")
        return out

    def _check_support(self):
        """주 모니터로 세션을 만들어 창 제외 기능이 있고 노란 테두리를 끌 수 있는지 확인한다(캡처는 시작하지 않는다)."""
        h, mon = monitor_at(0, 0)
        self._create_session(h)
        self._close_session()

    def _create_session(self, hmonitor):
        interop = self._factory("Windows.Graphics.Capture.GraphicsCaptureItem", "ItemInterop")
        try:
            self._item = C.c_void_p()
            _call(interop, 4, [W.HMONITOR, C.POINTER(_GUID), C.POINTER(C.c_void_p)], hmonitor, C.byref(_guid("Item")), C.byref(self._item), what="CreateForMonitor")
        finally:
            _release(interop)
        size = _SizeInt32()
        _call(self._item, 7, [C.POINTER(_SizeInt32)], C.byref(size), what="get_Size")
        statics = self._factory("Windows.Graphics.Capture.Direct3D11CaptureFramePool", "PoolStatics2")
        try:
            self._pool = C.c_void_p()
            _call(statics, 6, [C.c_void_p, C.c_int, C.c_int, _SizeInt32, C.POINTER(C.c_void_p)], self._winrt, 87, 2, size, C.byref(self._pool), what="CreateFreeThreaded")
        finally:
            _release(statics)
        self._session = C.c_void_p()
        _call(self._pool, 10, [C.c_void_p, C.POINTER(C.c_void_p)], self._item, C.byref(self._session), what="CreateCaptureSession")
        # 창 제외 기능
        try:
            display = _qi(self._session, "DisplaySession")
        except CaptureLost as e:
            raise Unavailable("this Windows has no capture window exclusion list") from e
        try:
            lst = _window_id_list([self.hwnd], self._keep)
            it = C.c_uint64()
            _call(display, 6, [C.c_void_p, C.POINTER(C.c_uint64)], lst.ptr, C.byref(it), what="SetWindowExclusionList")
            self._iteration = it.value
        finally:
            _release(display)
        # 마우스 커서는 찍지 않는다
        try:
            s2 = _qi(self._session, "Session2")
            try:
                _call(s2, 7, [C.c_ubyte], 0, what="IsCursorCaptureEnabled")
            finally:
                _release(s2)
        except CaptureLost:
            pass
        # 화면 둘레의 노란 테두리를 끌 수 없으면 이 방법은 쓰지 않는다
        try:
            s3 = _qi(self._session, "Session3")
            try:
                _call(s3, 7, [C.c_ubyte], 0, what="put_IsBorderRequired")
                v = C.c_ubyte(1)
                _call(s3, 6, [C.POINTER(C.c_ubyte)], C.byref(v), what="get_IsBorderRequired")
            finally:
                _release(s3)
        except CaptureLost as e:
            raise Unavailable("capture border cannot be turned off") from e
        if v.value:
            raise Unavailable("capture border cannot be turned off")

    def _close_session(self):
        _close_and_release(self._session)
        _close_and_release(self._pool)
        if self._item:
            try:
                _release(self._item)
            except CaptureLost:
                pass
        self._session = self._pool = self._item = None
        self._keep = []
        self._key = None

    def pause(self):
        """노치가 숨겨진 동안: 화면 캡처 자체를 멈춘다."""
        self._close_session()

    # ---- 캡처
    def _open_for(self, hmonitor, key):
        self._close_session()
        self._create_session(hmonitor)
        _call(self._session, 6, [], what="StartCapture")
        self._key, self._got_frame, self._started = key, False, time.monotonic()

    def _next_frame(self):
        """가장 새 프레임(밀린 것은 버린다). 없으면 None."""
        last = None
        for _ in range(4):
            f = C.c_void_p()
            _call(self._pool, 7, [C.POINTER(C.c_void_p)], C.byref(f), what="TryGetNextFrame")
            if not f:
                break
            _close_and_release(last)
            last = f
        return last

    def _applied(self, frame):
        """이 프레임이 제외 목록이 적용된 뒤의 그림인가."""
        try:
            f3 = _qi(frame, "Frame3")
        except CaptureLost:
            return True          # 번호를 알려 주지 않는 윈도우: 목록은 캡처를 시작하기 전에 넣었다
        try:
            v = C.c_uint64()
            _call(f3, 6, [C.POINTER(C.c_uint64)], C.byref(v), what="ConfigurationIteration")
            return v.value >= self._iteration
        finally:
            _release(f3)

    def grab(self, x, y, w, h):
        hmon, mon = monitor_at(x + w // 2, y + 2)
        key = (hmon, mon)
        region = (x, y, w, h)
        # 다른 모니터로 옮겼거나 해상도가 바뀌었거나, 읽을 자리가 바뀌었으면 새로 연다(열자마자 첫 화면이 온다)
        if self._session is None or key != self._key or region != self._region:
            self._open_for(hmon, key)
            self._region = region
        frame = self._next_frame()
        if frame is None:
            if not self._got_frame and time.monotonic() - self._started > self.FIRST_FRAME_TIMEOUT:
                raise CaptureLost("no frame from the capture session")
            return None
        surface = access = tex = None
        try:
            if not self._applied(frame):
                return None
            part = crop_to_monitor(region, mon, self.out_w, self.out_h)
            if part is None:
                return None
            sx, sy, sw, sh, dx, dy, dw, dh = part
            surface = C.c_void_p()
            _call(frame, 6, [C.POINTER(C.c_void_p)], C.byref(surface), what="get_Surface")
            access = _qi(surface, "DxgiAccess")
            tex = C.c_void_p()
            _call(access, 3, [C.POINTER(_GUID), C.POINTER(C.c_void_p)], C.byref(_guid("ID3D11Texture2D")), C.byref(tex), what="GetInterface")
            if self._staging_size != (sw, sh):
                _release(self._staging)
                self._staging = None
                desc = _TexDesc(sw, sh, 1, 1, 87, 1, 0, 3, 0, 0x20000, 0)
                made = C.c_void_p()
                _call(self._dev, 5, [C.POINTER(_TexDesc), C.c_void_p, C.POINTER(C.c_void_p)], C.byref(desc), None, C.byref(made), what="CreateTexture2D")
                self._staging, self._staging_size = made, (sw, sh)
            box = _Box(sx, sy, 0, sx + sw, sy + sh, 1)
            _call(self._ctx, 46, [C.c_void_p, C.c_uint, C.c_uint, C.c_uint, C.c_uint, C.c_void_p, C.c_uint, C.POINTER(_Box)],
                  self._staging, 0, 0, 0, 0, tex, 0, C.byref(box), what="CopySubresourceRegion", restype=None)
            mapped = _Mapped()
            _call(self._ctx, 14, [C.c_void_p, C.c_uint, C.c_int, C.c_uint, C.POINTER(_Mapped)], self._staging, 0, 1, 0, C.byref(mapped), what="Map")
            try:
                if (dx, dy, dw, dh) != (0, 0, self.out_w, self.out_h):
                    self._shrink.clear()
                self._shrink.draw(mapped.pData, mapped.RowPitch, sw, sh, dx, dy, dw, dh)
            finally:
                _call(self._ctx, 15, [C.c_void_p, C.c_uint], self._staging, 0, what="Unmap", restype=None)
            self._got_frame = True
            return self._shrink.bgr()
        finally:
            for obj in (tex, access, surface):
                try:
                    _release(obj)
                except CaptureLost:
                    pass
            _close_and_release(frame)

    def close(self):
        try:
            self._close_session()
            for obj in (self._staging, self._winrt, self._ctx, self._dev):
                if obj:
                    _release(obj)
        except Exception:
            pass
        self._staging = self._winrt = self._ctx = self._dev = None
        self._staging_size = None
        if self._shrink is not None:
            self._shrink.close()
            self._shrink = None


# ====================================================================== Magnification API
class _MagHeader(C.Structure):
    _fields_ = [("width", W.UINT), ("height", W.UINT), ("format", _GUID), ("stride", W.UINT), ("offset", W.UINT), ("cbSize", C.c_size_t)]


_MAG_CALLBACK = C.WINFUNCTYPE(W.BOOL, W.HWND, C.c_void_p, _MagHeader, C.c_void_p, _MagHeader, W.RECT, W.RECT, W.HRGN)
_user32.CreateWindowExW.argtypes = [W.DWORD, W.LPCWSTR, W.LPCWSTR, W.DWORD, C.c_int, C.c_int, C.c_int, C.c_int, W.HWND, W.HMENU, W.HINSTANCE, C.c_void_p]
_user32.CreateWindowExW.restype = W.HWND
_user32.DestroyWindow.argtypes = [W.HWND]
_user32.PeekMessageW.argtypes = [C.c_void_p, W.HWND, W.UINT, W.UINT, W.UINT]
_user32.DispatchMessageW.argtypes = [C.c_void_p]
_kernel32.GetModuleHandleW.argtypes = [W.LPCWSTR]
_kernel32.GetModuleHandleW.restype = W.HMODULE


class _MagService:
    """돋보기 컨트롤을 가진 전용 스레드(앱에 하나). 컨트롤은 크기마다 한 번만 만들고 앱이 끝날 때까지 다시 쓴다.

    시험에서 확인한 윈도우 쪽 문제 두 가지를 피하는 구조다.
    - 컨트롤을 만들 때마다 메모리 약 1MB 와 핸들 7개가 남고 지워도 돌아오지 않는다 -> 지우고 새로 만들지 않는다.
    - 쓰던 컨트롤의 크기를 키우면 프로그램이 죽는다(access violation) -> 크기를 바꾸지 않고, 크기마다 따로 만든다.
    돋보기 창은 만든 스레드에서만 다뤄야 하므로 모든 호출을 이 스레드에서 한다."""

    def __init__(self):
        self._jobs = queue.Queue()
        self._ready = threading.Event()
        self.error = None
        self._controls = {}          # (w, h) -> [컨트롤 창, 제외 목록에 넣어 둔 창]
        self._shrinkers = {}         # (out_w, out_h) -> Shrinker
        self._want = None            # 지금 읽는 중: (w, h, Shrinker)
        self._got = False
        threading.Thread(target=self._run, daemon=True, name="magnifier").start()
        if not self._ready.wait(3.0):
            self.error = self.error or "magnifier did not start"

    def _run(self):
        try:
            self._mag = C.WinDLL("Magnification.dll")
            self._mag.MagSetImageScalingCallback.argtypes = [W.HWND, _MAG_CALLBACK]
            self._mag.MagSetWindowSource.argtypes = [W.HWND, W.RECT]
            self._mag.MagSetWindowFilterList.argtypes = [W.HWND, W.DWORD, C.c_int, C.POINTER(W.HWND)]
            if not self._mag.MagInitialize():
                raise Unavailable("MagInitialize failed")
            self._callback = _MAG_CALLBACK(self._on_image)
            self._inst = _kernel32.GetModuleHandleW(None)
            self._host = _user32.CreateWindowExW(0x80000 | 0x80, "Static", "dalu-mag-host", 0x80000000, 0, 0, 0, 0, None, None, self._inst, None)      # 보이지 않는 창
            if not self._host:
                raise Unavailable("magnifier host window failed")
        except Exception as e:
            self.error = str(e)
            self._ready.set()
            return
        self._ready.set()
        msg = C.create_string_buffer(64)
        while True:
            try:
                job = self._jobs.get(timeout=0.1)
            except queue.Empty:
                job = None
            if job is not None:
                fn, box, done = job
                try:
                    box.append((True, fn()))
                except Exception as e:
                    box.append((False, e))
                done.set()
            while _user32.PeekMessageW(msg, None, 0, 0, 1):
                _user32.DispatchMessageW(msg)

    def call(self, fn, timeout=3.0):
        box, done = [], threading.Event()
        self._jobs.put((fn, box, done))
        if not done.wait(timeout):
            raise CaptureLost("magnifier thread is not responding")
        ok, value = box[0]
        if ok:
            return value
        raise value

    def _on_image(self, hwnd, src, header, dst, dst_header, unclipped, clipped, dirty):
        try:
            want = self._want
            if want is not None and src and (header.width, header.height) == want[:2]:
                want[2].draw(C.c_void_p(src + header.offset), header.stride, header.width, header.height)
                self._got = True
        except Exception:
            pass
        return True

    # ---- 아래는 이 스레드에서만 불린다
    def grab(self, hwnd, x, y, w, h, out_w, out_h):
        control = self._controls.get((w, h))
        if control is None:
            ctl = _user32.CreateWindowExW(0, "Magnifier", "mag", 0x40000000 | 0x10000000, 0, 0, w, h, self._host, None, self._inst, None)
            if not ctl:
                raise Unavailable("magnifier control failed")
            if not self._mag.MagSetImageScalingCallback(ctl, self._callback):
                _user32.DestroyWindow(ctl)
                raise Unavailable("magnifier callback refused")
            control = self._controls[(w, h)] = [ctl, None]
        if control[1] != hwnd:
            if not self._mag.MagSetWindowFilterList(control[0], 0, 1, (W.HWND * 1)(hwnd)):
                raise Unavailable("magnifier filter list refused")
            control[1] = hwnd
        shrink = self._shrinkers.get((out_w, out_h))
        if shrink is None:
            shrink = self._shrinkers[(out_w, out_h)] = Shrinker(out_w, out_h)
        self._want, self._got = (w, h, shrink), False
        try:
            self._mag.MagSetWindowSource(control[0], W.RECT(x, y, x + w, y + h))          # 콜백이 이 안에서 불린다
            msg = C.create_string_buffer(64)
            while _user32.PeekMessageW(msg, None, 0, 0, 1):
                _user32.DispatchMessageW(msg)
            return shrink.bgr() if self._got else None
        finally:
            self._want = None


_mag_service = None
_mag_service_lock = threading.Lock()


def _magnifier():
    global _mag_service
    with _mag_service_lock:
        if _mag_service is None:
            service = _MagService()
            if service.error:
                raise Unavailable(service.error)
            _mag_service = service
        return _mag_service


class Mag:
    """돋보기 컨트롤(보이지 않는 창)에 노치 창을 제외 목록으로 주고, 그려지는 그림을 콜백으로 받는다."""

    name = "mag"
    MAX_MISSES = 5

    def __init__(self, hwnd, out_w, out_h):
        self.hwnd, self.out_w, self.out_h = int(hwnd), out_w, out_h
        self._misses = 0
        self._service = _magnifier()

    def grab(self, x, y, w, h):
        if w < 4 or h < 4:
            return None
        rgb = self._service.call(lambda: self._service.grab(self.hwnd, x, y, w, h, self.out_w, self.out_h))
        if rgb is None:
            self._misses += 1
            if self._misses >= self.MAX_MISSES:
                raise CaptureLost("magnifier gives no image")
            return None
        self._misses = 0
        return rgb

    def pause(self):
        pass

    def close(self):
        pass          # 컨트롤은 다음에 다시 쓴다(_MagService)


LIVE = (Wgc, Mag)          # 위에서부터 차례로 시도한다
