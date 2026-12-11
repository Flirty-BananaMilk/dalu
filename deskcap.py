# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright (c) 2026 Flirty_BananaMilk — 상업적 이용 금지, 자세한 내용은 LICENSE
"""노치 뒤의 화면을 작게 찍어 노치 본체를 '유리'처럼 보이게 하는 도구 (설정 > 노치 리퀴드 글래스 > 전체).

- 창이 투명해서 CSS 의 backdrop-filter 로는 바탕화면을 읽을 수 없다. 그래서 노치 뒤의 화면을 직접 찍어 작은 그림으로 화면(HTML)에 넘긴다.
- 노치 창 자신이 찍히면(노치가 노치를 비춤) 안 된다. 방법은 세 가지이고 위에서부터 되는 것을 쓴다.
    1) wgc: 윈도우 화면 캡처의 창 제외 목록(최신 윈도우)   2) mag: 돋보기 API 의 창 제외 목록   -> glasscap.py
       둘 다 노치를 다른 캡처에서 숨기지 않아, 스크린샷·녹화·화면 공유에 살아 있는 유리가 찍힌다.
    3) gdi: 둘 다 안 되면 SetWindowDisplayAffinity(WDA_EXCLUDEFROMCAPTURE)로 노치 창을 모든 캡처에서 빼고 읽는다.
       이때는 캡처 도구가 켜진 동안만 뒤 화면을 얼려 두고 노치를 보이게 한다(capturewatch.py).
- 설정 '캡처·녹화에서 노치: 숨기기'를 고르면 항상 3) 으로 읽고 얼리지도 않는다.
- 굴절이 보일 만큼은 선명해야 해서 작은 크기(555x150)로 줄여 넘긴다.
"""
import base64
import ctypes
import http.server
import json
import os
import secrets
import socketserver
import sys
import struct
import threading
import time
import zlib
from ctypes import wintypes

try:
    import glasscap
except Exception:          # 새 방식 모듈이 없거나 읽지 못해도 예전 방식은 동작한다
    glasscap = None

WDA_NONE = 0x0
WDA_EXCLUDEFROMCAPTURE = 0x11
SRCCOPY = 0x00CC0020
CAPTUREBLT = 0x40000000
HALFTONE = 4
DIB_RGB_COLORS = 0

_user32 = ctypes.WinDLL("user32", use_last_error=True)
_gdi32 = ctypes.WinDLL("gdi32", use_last_error=True)
_user32.GetDC.argtypes = [wintypes.HWND]
_user32.GetDC.restype = wintypes.HDC
_user32.ReleaseDC.argtypes = [wintypes.HWND, wintypes.HDC]
_user32.SetWindowDisplayAffinity.argtypes = [wintypes.HWND, wintypes.DWORD]
_user32.SetWindowDisplayAffinity.restype = wintypes.BOOL
_gdi32.CreateCompatibleDC.argtypes = [wintypes.HDC]
_gdi32.CreateCompatibleDC.restype = wintypes.HDC
_gdi32.DeleteDC.argtypes = [wintypes.HDC]
_gdi32.SelectObject.argtypes = [wintypes.HDC, wintypes.HGDIOBJ]
_gdi32.SelectObject.restype = wintypes.HGDIOBJ
_gdi32.DeleteObject.argtypes = [wintypes.HGDIOBJ]
_gdi32.SetStretchBltMode.argtypes = [wintypes.HDC, ctypes.c_int]
_gdi32.StretchBlt.argtypes = [wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int,
                              wintypes.HDC, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.DWORD]
_gdi32.StretchBlt.restype = wintypes.BOOL
_gdi32.CreateDIBSection.argtypes = [wintypes.HDC, ctypes.c_void_p, wintypes.UINT, ctypes.POINTER(ctypes.c_void_p), wintypes.HANDLE, wintypes.DWORD]
_gdi32.CreateDIBSection.restype = wintypes.HBITMAP


class _BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [("biSize", wintypes.DWORD), ("biWidth", wintypes.LONG), ("biHeight", wintypes.LONG), ("biPlanes", wintypes.WORD),
                ("biBitCount", wintypes.WORD), ("biCompression", wintypes.DWORD), ("biSizeImage", wintypes.DWORD),
                ("biXPelsPerMeter", wintypes.LONG), ("biYPelsPerMeter", wintypes.LONG), ("biClrUsed", wintypes.DWORD),
                ("biClrImportant", wintypes.DWORD)]


def set_excluded(hwnd, on):
    """창을 화면 캡처에서 뺀다/되돌린다. 지원하지 않으면(Windows 10 2004 미만) False."""
    try:
        return bool(_user32.SetWindowDisplayAffinity(hwnd, WDA_EXCLUDEFROMCAPTURE if on else WDA_NONE))
    except Exception:
        return False


def grab_rgb(x, y, w, h, out_w, out_h):
    """화면의 (x,y,w,h) 물리 픽셀 영역을 out_w x out_h 로 줄여 찍는다. (위에서 아래, BGR, 줄당 out_w*3 바이트) 실패하면 None."""
    if w < 4 or h < 4 or out_w < 1 or out_h < 1:
        return None
    hdc = _user32.GetDC(None)
    if not hdc:
        return None
    mdc = hbm = old = None
    try:
        mdc = _gdi32.CreateCompatibleDC(hdc)
        bi = _BITMAPINFOHEADER(ctypes.sizeof(_BITMAPINFOHEADER), out_w, -out_h, 1, 32, 0, 0, 0, 0, 0, 0)
        bits = ctypes.c_void_p()
        hbm = _gdi32.CreateDIBSection(hdc, ctypes.byref(bi), DIB_RGB_COLORS, ctypes.byref(bits), None, 0)
        if not hbm or not bits.value:
            return None
        old = _gdi32.SelectObject(mdc, hbm)
        _gdi32.SetStretchBltMode(mdc, HALFTONE)
        if not _gdi32.StretchBlt(mdc, 0, 0, out_w, out_h, hdc, int(x), int(y), int(w), int(h), SRCCOPY | CAPTUREBLT):
            return None
        raw = ctypes.string_at(bits.value, out_w * out_h * 4)
    finally:
        if mdc and old:
            _gdi32.SelectObject(mdc, old)
        if hbm:
            _gdi32.DeleteObject(hbm)
        if mdc:
            _gdi32.DeleteDC(mdc)
        _user32.ReleaseDC(None, hdc)
    out = bytearray(out_w * out_h * 3)
    out[0::3] = raw[0::4]
    out[1::3] = raw[1::4]
    out[2::3] = raw[2::4]
    return bytes(out)


def to_png(rgb_bgr, w, h):
    """BGR 바이트를 PNG 로 (표준 라이브러리만 사용). 브라우저가 어디서나 읽는 형식이라 BMP 의 자잘한 호환 문제를 피한다.
    압축하지 않고(0단계) 담는다: 이 컴퓨터 안에서만 오가는 작은 그림이라 크기보다 만드는 시간이 중요하다(압축하면 한 장에 3~6배 더 걸려
    뒤 화면이 계속 움직일 때 CPU 를 많이 먹었다)."""
    rgb = bytearray(rgb_bgr)
    rgb[0::3] = rgb_bgr[2::3]
    rgb[2::3] = rgb_bgr[0::3]
    stride, view = w * 3, memoryview(rgb)
    raw = b"\x00" + b"\x00".join([view[i:i + stride] for i in range(0, stride * h, stride)])          # 줄마다 앞에 필터 번호 0

    def chunk(tag, data):
        body = tag + data
        return struct.pack(">I", len(data)) + body + struct.pack(">I", zlib.crc32(body) & 0xFFFFFFFF)

    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 2, 0, 0, 0))
            + chunk(b"IDAT", zlib.compress(raw, 0)) + chunk(b"IEND", b""))


class FrameStream:
    """가장 최근 프레임을 multipart/x-mixed-replace 스트림으로 내보내는 작은 로컬 서버(127.0.0.1, 무작위 포트, 무작위 주소).
    화면(<img>)이 이 주소를 열어 두면 브라우저가 프레임을 직접 받아 그린다 — 파이썬이 프레임마다 웹뷰에 스크립트를 실행시킬 필요가 없어 60fps 가 가능하다."""

    BOUNDARY = "deskframe"

    def __init__(self):
        self._cv = threading.Condition()
        self._frame, self._seq, self._open = None, 0, True
        self.token = secrets.token_urlsafe(12)
        outer = self

        class Handler(http.server.BaseHTTPRequestHandler):
            protocol_version = "HTTP/1.1"

            def log_message(self, *a):
                pass

            def do_GET(self):
                if self.path.split("?")[0] != "/" + outer.token:
                    self.send_error(404)
                    return
                self.send_response(200)
                self.send_header("Content-Type", "multipart/x-mixed-replace; boundary=" + outer.BOUNDARY)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Connection", "close")          # 스트림이 끝나면 연결과 스레드도 끝나게(HTTP/1.1 유지 연결로 남지 않게)
                self.end_headers()
                self.close_connection = True
                seen = 0
                try:
                    while True:
                        with outer._cv:
                            outer._cv.wait_for(lambda: not outer._open or outer._seq != seen, timeout=5)
                            if not outer._open:
                                return
                            if outer._seq == seen:
                                continue          # 5초 대기가 시간 초과로 끝났을 뿐 새 프레임이 없다: 같은 프레임을 다시 보내지 않는다
                            frame, seen = outer._frame, outer._seq
                        if frame is None:
                            continue
                        part = (b"--" + outer.BOUNDARY.encode() + b"\r\nContent-Type: image/png\r\nContent-Length: "
                                + str(len(frame)).encode() + b"\r\n\r\n" + frame + b"\r\n")
                        # 같은 프레임을 연달아 두 번 보낸다: Chromium 은 multipart 이미지의 한 조각을 '다음 조각이 시작될 때' 비로소 화면에 올린다.
                        # 한 번만 보내면 마지막으로 바뀐 화면이 다음 프레임(= 뒤 화면이 또 바뀔 때)이 올 때까지 안 보여서, 뒤 화면이 멈춘 뒤 노치를 다시 펼치면
                        # 몇 초 동안 옛 화면이 비쳤다. 두 번째 사본이 첫 사본을 바로 완성시키고, 둘은 같은 그림이라 보이는 것은 그대로다.
                        self.wfile.write(part + part)
                        self.wfile.flush()
                except (OSError, ValueError):
                    return

        class Server(socketserver.ThreadingMixIn, http.server.HTTPServer):
            daemon_threads = True

            def handle_error(self, request, client_address):
                # 화면이 새로고침되거나 닫혀서 스트림 연결이 끊기는 건 정상이다: 로그에 긴 오류를 남기지 않는다
                if isinstance(sys.exc_info()[1], (ConnectionError, TimeoutError, OSError)):
                    return
                super().handle_error(request, client_address)

        self._server = Server(("127.0.0.1", 0), Handler)
        self.port = self._server.server_address[1]
        threading.Thread(target=self._server.serve_forever, daemon=True, name="desk-stream").start()

    @property
    def url(self):
        return f"http://127.0.0.1:{self.port}/{self.token}"

    def publish(self, png):
        with self._cv:
            self._frame, self._seq = png, self._seq + 1
            self._cv.notify_all()

    def close(self):
        with self._cv:
            self._open = False
            self._cv.notify_all()
        try:
            self._server.shutdown()
            self._server.server_close()
        except Exception:
            pass


class Waiter:
    """짧은 시간을 정확히 쉰다. time.sleep 은 파이썬 3.10(윈도우)에서 약 15.6ms 단위라 '16.7ms 쉬기'가 31ms 가 되어
    60fps 로 읽으려던 것이 32fps 였다. 윈도우의 고해상도 대기 타이머(Windows 10 1803 이상)를 쓰고, 없으면 time.sleep."""

    def __init__(self):
        self._k = ctypes.WinDLL("kernel32", use_last_error=True)
        self._k.CreateWaitableTimerExW.argtypes = [ctypes.c_void_p, wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD]
        self._k.CreateWaitableTimerExW.restype = wintypes.HANDLE
        self._k.SetWaitableTimer.argtypes = [wintypes.HANDLE, ctypes.POINTER(ctypes.c_longlong), wintypes.LONG, ctypes.c_void_p, ctypes.c_void_p, wintypes.BOOL]
        self._k.WaitForSingleObject.argtypes = [wintypes.HANDLE, wintypes.DWORD]
        self._k.CloseHandle.argtypes = [wintypes.HANDLE]
        try:
            self.handle = self._k.CreateWaitableTimerExW(None, None, 0x00000002, 0x1F0003)          # HIGH_RESOLUTION, TIMER_ALL_ACCESS
        except Exception:
            self.handle = None

    def sleep(self, seconds):
        if self.handle:
            due = ctypes.c_longlong(-max(1, int(seconds * 1e7)))          # 음수 = 지금부터 100ns 단위
            if self._k.SetWaitableTimer(self.handle, ctypes.byref(due), 0, None, None, False):
                self._k.WaitForSingleObject(self.handle, int(seconds * 1000) + 100)
                return
        time.sleep(seconds)

    def close(self):
        if self.handle:
            self._k.CloseHandle(self.handle)
            self.handle = None


class Guard:
    """네이티브 캡처를 여는 도중에 프로그램이 죽으면 다음 실행에서 그 방법을 건너뛴다(켜자마자 죽는 일이 되풀이되지 않게). 새 버전이 되면 다시 시도한다."""

    def __init__(self, path, version):
        self.path, self.version = path, version
        self.bad = {}
        if not path:
            return
        try:
            with open(path, encoding="utf-8") as f:
                d = json.load(f)
            self.bad = {k: v for k, v in dict(d.get("bad") or {}).items() if v == version}
            crashed = d.get("opening")
            if crashed:
                self.bad[str(crashed)] = version
                self._write(None)
        except Exception:
            pass

    def blocked(self, name):
        return name in self.bad

    def opening(self, name):
        self._write(name)

    def opened(self):
        self._write(None)

    def _write(self, opening):
        if not self.path:
            return
        try:
            tmp = self.path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump({"opening": opening, "bad": self.bad}, f)
            os.replace(tmp, self.path)
        except Exception:
            pass


class DeskCapture:
    """노치 뒤 화면을 읽어 바뀐 화면만 스트림으로 넘긴다. 읽는 방법(method)은 "wgc" | "mag" | "gdi"."""

    OUT_W, OUT_H = 555, 192         # 1040x360(CSS px = 창 크기) 영역의 축소본 (굴절이 보이려면 너무 뭉개지면 안 된다)
    MAX_FAILS = 3                   # 새 방식이 이만큼 연달아 실패하면 다음 방식으로 넘어간다
    SLEEP_GAP = 5.0                 # 반복 사이가 이만큼 벌어졌으면(절전에서 돌아옴) 캡처를 새로 연다

    def __init__(self, get_hwnd, get_rect, push, log=None, interval=0.5, guard_path=None, version="", backends=None):
        self._get_hwnd, self._get_rect, self._push = get_hwnd, get_rect, push
        self._log = log or (lambda *_: None)
        self._interval = interval
        self._on = False
        self._hwnd = None
        self._excluded_hwnd = None          # SetWindowDisplayAffinity 로 숨겨 둔 창 (gdi 방식일 때만)
        self._thread = None
        self._last = None
        self._stream = None
        self._frozen = False
        self._frozen_until = 0.0
        self._thaw_timer = None
        self._lock = threading.RLock()          # enable/freeze/thaw 가 서로 다른 스레드(화면·캡처 감시·타이머)에서 불린다
        self._visible = True          # 설정 '캡처·녹화에서 노치': 보이기(True) / 숨기기(False)
        self.method = ""
        self.supported = True
        self._guard = Guard(guard_path, version)
        if backends is None:
            backends = list(glasscap.LIVE) if glasscap is not None else []
            forced = os.environ.get("DALU_GLASS_BACKEND", "").strip().lower()          # 시험용: wgc | mag | gdi
            if forced:
                backends = [b for b in backends if b.name == forced]
        self._backends = backends

    # ---- 켜고 끄기
    def enable(self, on):
        thread = None
        with self._lock:
            if not on and self._on:
                thread = self._thread
            result = self._enable(on)
        if thread is not None and thread is not threading.current_thread():
            thread.join(timeout=1.0)          # 네이티브 자원은 만든 스레드가 닫는다(잠금을 놓고 기다린다)
        return result

    def _enable(self, on):
        """켜면 읽기 시작, 끄면 멈추고 되돌린다. 켜기에 성공했는지 돌려준다."""
        if on and not self._on:
            hwnd = self._get_hwnd()
            if not hwnd:
                return False
            self._hwnd = hwnd
            candidates = [b for b in self._backends if self._visible and not self._guard.blocked(b.name)]
            if not candidates:
                if not self._use_gdi(hwnd):
                    return False
            else:
                self.method = ""
                set_excluded(hwnd, False)          # 이전에 숨겨 두었으면 되돌린다
                self.supported = True
            self._on = True
            self._last = None
            self._t_on = time.perf_counter()
            self._stream = FrameStream()
            self._gen = getattr(self, "_gen", 0) + 1          # 껐다 바로 켜도 옛 스레드가 이어 돌지 않게 세대를 올린다
            self._thread = threading.Thread(target=self._loop, args=(self._gen, candidates), daemon=True, name="desk-capture")
            self._thread.start()
            self._log("deskcap: on" + ("" if candidates else " (notch window hidden from screen capture)"))
        elif not on and self._on:
            self._on = False
            self._frozen = False
            self._cancel_thaw()
            if self._stream is not None:
                self._stream.close()
                self._stream = None
            if self._excluded_hwnd:
                set_excluded(self._excluded_hwnd, False)
                self._excluded_hwnd = None
            self.method = ""
            self._log("deskcap: off")
        return self._on or not on

    def _use_gdi(self, hwnd):
        if not set_excluded(hwnd, True):
            self.supported = False
            self._log("deskcap: SetWindowDisplayAffinity failed — see-through notch body unavailable")
            return False
        self._excluded_hwnd = hwnd
        self.method = "gdi"
        self.supported = True
        return True

    def set_visible(self, on):
        """설정 '캡처·녹화에서 노치'. 켜 둔 상태에서 바뀌면 읽는 방법을 다시 고른다."""
        on = bool(on)
        if on == self._visible:
            return
        running = self._on
        if running:
            self.enable(False)
        self._visible = on
        if running:
            self.enable(True)

    @property
    def needs_capture_watch(self):
        """노치를 숨겨서 읽는 중인데 사용자는 보이기를 원한다: 캡처 도구가 켜지는 동안만 보여 줘야 한다."""
        return self._on and self._visible and self.method == "gdi"

    def set_fps(self, fps):
        """설정 '글래스 움직임': 뒤 화면이 움직이는 동안 읽는 빠르기(60 또는 30). 30 이면 CPU 를 덜 쓴다. 켜 둔 채로 바로 바뀐다."""
        self.ACTIVE_GAP = 1 / 30.0 if fps == 30 else 1 / 60.0

    def status(self):
        """설정 화면용."""
        return {"on": self._on, "method": self.method, "visible": self._visible}

    # ---- 캡처 모드 (gdi 방식에서만)
    def _cancel_thaw(self):
        if self._thaw_timer is not None:
            self._thaw_timer.cancel()
            self._thaw_timer = None

    def freeze(self, seconds):
        with self._lock:
            return self._freeze(seconds)

    def _freeze(self, seconds):
        """캡처 모드: 지금 화면을 얼려 두고(뒤 화면 갱신 멈춤) 노치 창을 화면 캡처에 다시 보이게 한다. seconds 뒤에 자동으로 원래대로.
        노치가 자기 자신을 비추는 되먹임은 화면을 얼려 두는 동안 생기지 않는다. 새 방식(항상 보임)이거나 숨기기 설정이면 할 일이 없다 -> False."""
        if not self.needs_capture_watch or not self._excluded_hwnd:
            return False
        was = self._frozen
        self._frozen = True
        set_excluded(self._excluded_hwnd, False)
        self._cancel_thaw()
        now = time.monotonic()
        until = max(self._frozen_until if was else 0.0, now + max(1.0, float(seconds)))      # 이미 더 길게 켜 둔 캡처 모드(녹화용)를 짧은 요청이 줄이지 않는다
        self._frozen_until = until
        self._thaw_timer = threading.Timer(until - now, self.thaw)
        self._thaw_timer.daemon = True
        self._thaw_timer.start()
        if not was:          # 이미 켜져 있을 때(자동 캡처 모드가 계속 연장할 때)는 로그를 반복하지 않는다
            self._log(f"deskcap: capture mode on for {seconds:.0f}s (notch visible to screenshots)")
        return True

    def thaw(self):
        with self._lock:
            self._thaw()

    def _thaw(self):
        self._cancel_thaw()
        was = self._frozen
        self._frozen = False
        self._frozen_until = 0.0
        if self._on and self._excluded_hwnd:
            set_excluded(self._excluded_hwnd, True)
        if was:
            self._log("deskcap: capture mode off")

    @property
    def frozen(self):
        return self._frozen

    def frame(self):
        """지금 한 장을 찍어 PNG data URL 로 (테스트/진단용, 보통의 화면 읽기)."""
        rect = self._get_rect()
        if not rect:
            return None
        rgb = grab_rgb(*rect, self.OUT_W, self.OUT_H)
        if rgb is None:
            return None
        return "data:image/png;base64," + base64.b64encode(to_png(rgb, self.OUT_W, self.OUT_H)).decode("ascii")

    # ---- 읽는 반복
    ACTIVE_GAP = 1 / 60.0            # 화면이 움직이는 동안의 목표 간격 (60fps, set_fps 로 30fps)
    IDLE_GAP = 0.1                   # 한동안 안 바뀌면 10fps 로 낮춰 CPU 를 아낀다
    IDLE_GAP_EVENT = 1 / 30.0        # wgc 는 새 화면이 있는지만 묻는 것이라 가벼워서 더 자주 본다(다시 움직일 때 늦지 않게)
    IDLE_AFTER = 1.0
    RETRY_GAP = 0.004                # wgc: 아직 새 화면이 안 왔으면 잠깐 뒤에 다시 본다(다음 박자까지 기다리면 한 장씩 놓친다)
    CONFIRM_LOOPS = 3                # 새 방식을 연 뒤 이만큼 무사히 돌면 '여는 중' 표시를 지운다

    def _current(self, gen):
        return self._on and (gen is None or gen == getattr(self, "_gen", gen))

    def _open_next(self, gen, candidates):
        """남은 방법 중 되는 것을 연다. 모두 안 되면 gdi 로 간다. 반환: 새 방식 객체 또는 None(gdi)."""
        while candidates and self._current(gen):
            cls = candidates.pop(0)
            self._guard.opening(cls.name)
            try:
                backend = cls(self._hwnd, self.OUT_W, self.OUT_H)
            except Exception as e:
                self._guard.opened()
                self._log(f"deskcap: {cls.name} not usable here ({e})")
                continue
            with self._lock:
                if self._current(gen):
                    self.method = cls.name
            self._log(f"deskcap: reading with {cls.name} (notch stays visible to screenshots and recordings)")
            return backend
        with self._lock:
            if self._current(gen) and self.method != "gdi":
                if not self._use_gdi(self._hwnd):
                    self.method = ""
                    self._log("deskcap: no way to read the screen behind the notch")
        return None

    def _loop(self, gen=None, candidates=()):
        """뒤 화면이 움직이는 동안은 60fps 로 읽어 바뀐 프레임만 넘기고, 1초 넘게 안 바뀌면 쉰다."""
        candidates = list(candidates)
        prev, last_change = None, time.perf_counter()
        self._url_at = time.perf_counter()
        self.stats = {"frames": 0, "since": time.perf_counter()}
        backend, fails, confirm = None, 0, 0
        if candidates:
            backend = self._open_next(gen, candidates)
            confirm = self.CONFIRM_LOOPS
        last_loop = time.monotonic()
        waiter = Waiter()
        try:
            while self._current(gen):
                t0 = time.perf_counter()
                now = time.monotonic()
                if backend is not None and now - last_loop > self.SLEEP_GAP:          # 절전에서 돌아왔다: 새로 연다
                    cls = type(backend)
                    backend.close()
                    candidates.insert(0, cls)
                    backend = self._open_next(gen, candidates)
                    confirm = self.CONFIRM_LOOPS
                last_loop = now
                try:
                    rect = self._get_rect()
                    rgb = None
                    if backend is not None:
                        try:
                            if rect is None:
                                backend.pause()
                            else:
                                rgb = backend.grab(*rect)
                                if rgb is not None:
                                    fails = 0
                            if confirm:          # 노치가 숨겨진 동안에도 지운다: 그때 강제 종료되면 다음 실행에서 이 방법이 막히던 것
                                confirm -= 1
                                if not confirm:
                                    self._guard.opened()
                        except Exception as e:
                            fails += 1
                            self._log(f"deskcap: {backend.name} failed ({fails}/{self.MAX_FAILS}): {e}")
                            cls = type(backend)
                            backend.close()
                            self._guard.opened()
                            if fails < self.MAX_FAILS:
                                candidates.insert(0, cls)          # 같은 방법을 다시 연다
                                time.sleep(0.3)
                            else:
                                fails = 0
                            backend = self._open_next(gen, candidates)
                            confirm = self.CONFIRM_LOOPS
                    elif self.method == "gdi":
                        rgb = grab_rgb(*rect, self.OUT_W, self.OUT_H) if (rect and not self._frozen) else None      # 캡처 모드 중에는 찍지 않는다(되먹임 방지, 마지막 화면 유지)
                    if rgb is not None and rgb != prev and self._current(gen):
                        prev = rgb
                        last_change = t0
                        png = to_png(rgb, self.OUT_W, self.OUT_H)
                        stream = self._stream
                        if stream is not None:
                            stream.publish(png)
                        first = self._last is None
                        self._last = True
                        if first and stream is not None:
                            self._push(stream.url)          # 화면에 스트림 주소를 한 번 알린다 (이후 프레임은 브라우저가 직접 받는다)
                            self._log(f"deskcap: streaming at {stream.url.rsplit('/', 1)[0]}/... first frame after {t0 - self._t_on:.2f}s ({len(png)} bytes)")
                        self.stats["frames"] += 1
                    st = self._stream          # 한 번만 읽는다(그 사이 다른 스레드가 끄면 None 이 되므로)
                    if st is not None and self._last and t0 - self._url_at > 3.0:
                        self._url_at = t0
                        self._push(st.url)        # 화면이 새로 고쳐졌어도 다시 연결되도록 주기적으로 알린다 (같은 주소면 화면이 무시한다)
                except Exception as e:
                    self._log(f"deskcap error: {e!r}")
                if t0 - self.stats["since"] >= 10.0:
                    if self.stats["frames"] >= 20:                  # 움직임이 있었던 구간만 기록
                        self._log(f"deskcap: {self.stats['frames'] / (t0 - self.stats['since']):.0f} frames/s over the last {t0 - self.stats['since']:.0f}s ({self.method})")
                    self.stats = {"frames": 0, "since": t0}
                idle = self.IDLE_GAP_EVENT if self.method == "wgc" else self.IDLE_GAP
                active = (t0 - last_change) < self.IDLE_AFTER
                if active and rgb is None and self.method == "wgc":
                    waiter.sleep(self.RETRY_GAP)
                else:
                    gap = self.ACTIVE_GAP if active else idle
                    waiter.sleep(max(0.001, gap - (time.perf_counter() - t0)))
        finally:
            waiter.close()
            if backend is not None:
                backend.close()
                self._guard.opened()
