# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright (c) 2026 Flirty_BananaMilk — 상업적 이용 금지, 자세한 내용은 LICENSE
"""PC로 통화: 폰의 블루투스 핸즈프리를 윈도우에 등록해서, 폰에 온 전화를 이 PC 의 스피커·마이크로 받고 거는 기능.

구조: 통화 API 는 패키지 신원이 있는 프로그램만 열 수 있어서, 작은 도우미(pccall/DaluCall.exe, 희소 패키지 Dalu.PcCall 신원)를 따로 띄우고
표준입출력으로 JSON 한 줄씩 주고받는다(자세한 명령·이벤트는 pccall/DaluCall.cs 맨 위). 통화 '소리'는 윈도우가 PC 스피커·마이크와 직접 이어 주므로
Dalu 도 도우미도 소리를 다루지 않는다(녹음·저장·전송 없음). 번호·이름은 이 모듈이 읽지 않는다(폰 앱 연결에서 받은 것을 화면이 쓴다).

구성요소 설치(install): 서명 인증서(공개 인증서만)를 윈도우가 신뢰하게 하는 일은 관리자 승인(UAC) 한 번이 필요하고, 그 뒤 패키지를 현재 사용자에게 등록한다.
"""
import ctypes
import json
import os
import subprocess
import sys
import threading
import time

PKG_NAME = "Dalu.PcCall"
CERT_THUMB = "9CDE9A1922785CEA06AED09BED569666A3BA4BCE"       # 서명 인증서(공개) 지문: 이 인증서로 서명한 패키지만 신뢰한다
ACK_TIMEOUT = 12
RETRY_FIRST, RETRY_MAX = 5.0, 30.0          # 등록·연결이 안 됐을 때 다시 시도하는 간격(초): 처음 5초, 점점 늘려 최대 30초
MAX_RESTARTS = 4                    # 1분 안에 도우미가 이만큼 죽으면 더 살리지 않는다
_NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0x08000000)


def _ps(script, timeout=60):
    """PowerShell 한 줄 실행 -> (종료코드, 출력). 창을 띄우지 않는다."""
    script = "[Console]::OutputEncoding = [System.Text.Encoding]::UTF8; " + script          # 한국어 윈도우에서 출력이 cp949 로 나와 깨지지 않게
    r = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass", "-Command", script],
                       capture_output=True, timeout=timeout, creationflags=_NOWIN)
    return r.returncode, (r.stdout or b"").decode("utf-8", "replace").strip()


def component_dir(base):
    """도우미·패키지·인증서가 있는 폴더(설치본: 앱 폴더\\pccall, 개발 중: pccall\\build)."""
    for d in (os.path.join(base, "pccall"), os.path.join(base, "pccall", "build")):
        if os.path.exists(os.path.join(d, "DaluCall.exe")):
            return d
    return os.path.join(base, "pccall")


def setup_state(cdir):
    """구성요소 상태: {files, trusted, registered, version}. 느리므로(파워셸) 스레드에서 부른다."""
    files = all(os.path.exists(os.path.join(cdir, n)) for n in ("DaluCall.exe", "DaluCall.msix", "DaluPcCall.cer"))
    trusted = registered = False
    version = ""
    try:
        _, out = _ps("(Get-ChildItem Cert:\\LocalMachine\\TrustedPeople | Where-Object { $_.Thumbprint -eq '%s' } | Measure-Object).Count" % CERT_THUMB, 30)
        trusted = out.strip() == "1"
        _, out = _ps("$p = Get-AppxPackage %s; if ($p) { $p.Version + '|' + $p.InstallLocation }" % PKG_NAME, 30)
        if out and "|" in out:
            registered = True
            version = out.split("|")[0]
    except Exception:
        pass
    return {"files": files, "trusted": trusted, "registered": registered, "version": version}


def _run_elevated(exe, params, timeout=120):
    """관리자 권한(UAC 승인 창)으로 프로그램을 실행하고 끝나기를 기다린다 -> (실행됐나, 종료코드). 사용자가 거절하면 (False, None)."""
    class SEI(ctypes.Structure):
        _fields_ = [("cbSize", ctypes.c_ulong), ("fMask", ctypes.c_ulong), ("hwnd", ctypes.c_void_p), ("lpVerb", ctypes.c_wchar_p), ("lpFile", ctypes.c_wchar_p),
                    ("lpParameters", ctypes.c_wchar_p), ("lpDirectory", ctypes.c_wchar_p), ("nShow", ctypes.c_int), ("hInstApp", ctypes.c_void_p),
                    ("lpIDList", ctypes.c_void_p), ("lpClass", ctypes.c_wchar_p), ("hkeyClass", ctypes.c_void_p), ("dwHotKey", ctypes.c_ulong),
                    ("hIcon", ctypes.c_void_p), ("hProcess", ctypes.c_void_p)]
    sei = SEI()
    sei.cbSize = ctypes.sizeof(SEI)
    sei.fMask = 0x40            # SEE_MASK_NOCLOSEPROCESS
    sei.lpVerb = "runas"
    sei.lpFile = exe
    sei.lpParameters = params
    sei.nShow = 0
    if not ctypes.windll.shell32.ShellExecuteExW(ctypes.byref(sei)):
        return False, None
    k32 = ctypes.windll.kernel32
    k32.WaitForSingleObject(sei.hProcess, int(timeout * 1000))
    code = ctypes.c_ulong(1)
    k32.GetExitCodeProcess(sei.hProcess, ctypes.byref(code))
    k32.CloseHandle(sei.hProcess)
    return True, int(code.value)


def install(cdir, log=lambda m: None):
    """구성요소 설치: (1) 서명 인증서 신뢰(관리자 승인 1회, 이미 신뢰하면 건너뜀) (2) 패키지를 현재 사용자에게 등록. -> {ok, step, error}
    step/error: files(구성요소 파일 없음) / uac(승인 거절) / trust(인증서 신뢰 실패) / register(패키지 등록 실패)"""
    st = setup_state(cdir)
    if not st["files"]:
        return {"ok": False, "step": "files", "error": "missing"}
    cer = os.path.join(cdir, "DaluPcCall.cer")
    if not st["trusted"]:
        log("pccall: asking Windows to trust the Dalu PC Call certificate (one UAC prompt)")
        ran, code = _run_elevated(os.path.join(os.environ.get("SystemRoot", r"C:\Windows"), "System32", "certutil.exe"), '-addstore -f TrustedPeople "%s"' % cer)
        if not ran:
            return {"ok": False, "step": "uac", "error": "declined"}
        if code != 0:
            return {"ok": False, "step": "trust", "error": "certutil %s" % code}
        if not setup_state(cdir)["trusted"]:
            return {"ok": False, "step": "trust", "error": "not trusted"}
    msix = os.path.join(cdir, "DaluCall.msix")
    # 같은 패키지가 다른 위치(앱을 옮겨 설치했거나 개발용 등록)로 이미 등록돼 있으면 위치를 바꿔 다시 등록할 수 없다(0x80073D0B): 먼저 지운다.
    # 지워도 도우미가 다음에 시작할 때 핸즈프리를 다시 등록한다.
    _ps("Get-AppxPackage %s | Remove-AppxPackage" % PKG_NAME, 90)
    code, out = _ps("try { Add-AppxPackage -Path '%s' -ExternalLocation '%s' -ForceUpdateFromAnyVersion -ErrorAction Stop; 'OK' } catch { 'ERR ' + $_.Exception.Message }" % (msix.replace("'", "''"), cdir.replace("'", "''")), 120)
    if "OK" not in out.splitlines()[-1:]:
        log("pccall: register failed: %s" % out[-200:])
        return {"ok": False, "step": "register", "error": out[-200:]}
    return {"ok": True, "step": "", "error": ""}


def uninstall(log=lambda m: None):
    """패키지 등록을 지운다(인증서 신뢰는 그대로 둔다: 지우려면 관리자 승인이 또 필요해서 별도로)."""
    code, out = _ps("Get-AppxPackage %s | Remove-AppxPackage; (Get-AppxPackage %s | Measure-Object).Count" % (PKG_NAME, PKG_NAME), 60)
    return {"ok": out.strip().endswith("0")}


class Manager:
    """도우미 프로세스를 띄우고 통화를 제어한다. emit(dict) 로 상태 변화를 알린다: {"type":"pc_call","status":{...}}"""

    def __init__(self, exe_path, emit, log, popen=subprocess.Popen):
        self._exe = exe_path
        self._emit = emit
        self._log = log
        self._popen = popen
        self._lock = threading.Lock()
        self._proc = None
        self._rid = 0
        self._waits = {}
        self._enabled = False
        self._restarts = []
        self._st = self._fresh()
        self._calls = {}          # id -> 통화. 윈도우는 한 통화를 여러 ID 로 알려 주고 옛 ID 의 끝을 따로 보낸다: ID 별로 들고 있어야 진행 중인 통화가 지워지지 않는다

    @staticmethod
    def _fresh():
        return {"running": False, "identity": "", "started": False, "registered": False, "connected": False, "routing": "", "device": "",
                "error": "", "detail": "", "call": None}

    # ---------------- 상태 ----------------
    def status(self):
        with self._lock:
            s = dict(self._st)
            s["call"] = dict(s["call"]) if s["call"] else None
            s["ready"] = bool(s["running"] and s["started"] and s["registered"] and s["connected"])
            return s

    _CALL_ORDER = ("Talking", "Dialing", "Incoming", "Held")          # 여러 통화 ID 가 있으면 이 순서로 '지금 통화'를 고른다

    def _call_event(self, call):
        """통화 하나(ID)의 상태가 바뀌었다. 끝난 ID 만 지우고, 남은 것 가운데 가장 앞선 상태를 지금 통화로 알린다(없으면 None)."""
        with self._lock:
            self._calls.pop(call["id"], None)
            if call["status"] not in ("Ended", ""):
                self._calls[call["id"]] = call          # 맨 뒤에 넣는다: 같은 상태면 가장 최근에 바뀐 것
            best = None
            for c in self._calls.values():
                rank = self._CALL_ORDER.index(c["status"]) if c["status"] in self._CALL_ORDER else len(self._CALL_ORDER)
                if best is None or rank <= best[0]:
                    best = (rank, c)
            self._st["call"] = best[1] if best else None
        self._notify()

    def _set(self, **kw):
        with self._lock:
            self._st.update(kw)
        self._notify()

    def _notify(self):
        try:
            self._emit({"type": "pc_call", "status": self.status()})
        except Exception:
            pass

    # ---------------- 시작·끝 ----------------
    def start(self, device_id=None):
        """도우미를 띄우고 등록·연결을 시작한다(백그라운드). 이미 떠 있으면 아무것도 안 한다.
        device_id 를 주면 기억해 두고, 도우미가 죽어 다시 띄울 때도 같은 폰을 쓴다."""
        with self._lock:
            self._enabled = True
            if device_id:
                self._device_id = device_id
            device_id = getattr(self, "_device_id", None)
            if self._proc is not None and self._proc.poll() is None:
                return True
            if not os.path.exists(self._exe):
                self._st.update(error="missing", detail="")
                ok = False
            else:
                ok = True
        if not ok:
            self._notify()
            return False
        try:
            p = self._popen([self._exe], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=_NOWIN, cwd=os.path.dirname(self._exe))
        except Exception as e:
            self._log("pccall: spawn failed: %s" % type(e).__name__)
            self._set(running=False, error="spawn", detail=type(e).__name__)
            return False
        with self._lock:
            off = not self._enabled
            twin = not off and self._proc is not None and self._proc.poll() is None
            if not (off or twin):
                self._proc = p
                self._calls = {}
                self._st = dict(self._fresh(), running=True)
        if off or twin:          # 띄우는 사이에 껐거나 다른 쪽이 먼저 띄웠다: 남지 않게 바로 내린다
            try:
                p.kill()
            except Exception:
                pass
            return twin
        threading.Thread(target=self._read_loop, args=(p, device_id), daemon=True, name="pccall-read").start()
        self._notify()
        return True

    def stop(self):
        with self._lock:
            self._enabled = False
            p = self._proc
            self._proc = None
        if p is not None:
            try:
                p.stdin.write((json.dumps({"cmd": "quit"}) + "\n").encode("utf-8"))
                p.stdin.flush()
            except Exception:
                pass
            try:
                p.wait(timeout=2)
            except Exception:
                try:
                    p.kill()
                except Exception:
                    pass
        with self._lock:
            self._calls = {}
            self._st = self._fresh()
            for ev in self._waits.values():
                ev[0].set()
        self._notify()

    # ---------------- 도우미와 말하기 ----------------
    def _write(self, obj):
        p = self._proc
        if p is None or p.poll() is not None:
            return False
        try:
            p.stdin.write((json.dumps(obj, ensure_ascii=False) + "\n").encode("utf-8"))
            p.stdin.flush()
            return True
        except Exception:
            return False

    def request(self, cmd, timeout=ACK_TIMEOUT, **kw):
        """명령을 보내고 ack 를 기다린다 -> {ok, error}"""
        with self._lock:
            self._rid += 1
            rid = self._rid
            ev = (threading.Event(), [None])
            self._waits[rid] = ev
        try:
            if not self._write(dict(kw, cmd=cmd, rid=rid)):
                return {"ok": False, "error": "notrunning"}
            if not ev[0].wait(timeout):
                return {"ok": False, "error": "timeout"}
            a = ev[1][0]
            if a is None:
                return {"ok": False, "error": "stopped"}
            return {"ok": bool(a.get("ok")), "error": str(a.get("error", ""))}
        finally:
            with self._lock:
                self._waits.pop(rid, None)

    def _read_loop(self, p, device_id):
        started_sent = False
        try:
            for raw in p.stdout:
                try:
                    m = json.loads(raw.decode("utf-8", "replace"))
                except Exception:
                    continue
                if not isinstance(m, dict):
                    continue
                ev = m.get("ev")
                if ev == "hello":
                    ident = str(m.get("identity", ""))
                    self._set(identity=ident)
                    if not ident:
                        self._set(error="no_identity")          # 패키지가 등록돼 있지 않아 통화 API 가 열리지 않는다
                    elif not started_sent:
                        started_sent = True
                        threading.Thread(target=self._start_cmd, args=(device_id, p), daemon=True, name="pccall-start").start()
                elif ev == "state":
                    sig = (bool(m.get("connected")), str(m.get("routing", "")))
                    if sig != getattr(self, "_state_sig", None):          # 통화가 PC 에 안 보일 때 원인을 알 수 있게: 블루투스 핸즈프리 연결이 바뀌면 남긴다
                        self._state_sig = sig
                        self._log("pccall: hands-free %s (%s)" % ("connected" if sig[0] else "not connected", sig[1] or "?"))
                    self._set(started=bool(m.get("started")), registered=bool(m.get("registered")), connected=bool(m.get("connected")),
                              routing=str(m.get("routing", "")), device=str(m.get("device", "")))
                elif ev == "call":
                    self._call_event({"id": str(m.get("id", "")), "status": str(m.get("status", "")), "audio": str(m.get("audio", "")), "muted": bool(m.get("muted"))})
                elif ev == "call_end":
                    self._call_event({"id": str(m.get("id", "")), "status": "Ended"})
                elif ev == "error":
                    self._set(error=str(m.get("code", "")), detail=str(m.get("detail", ""))[:80])
                elif ev == "ack":
                    rid = m.get("rid")
                    with self._lock:
                        w = self._waits.get(rid)
                    if w is not None:
                        w[1][0] = m
                        w[0].set()
        except Exception as e:
            self._log("pccall: read loop ended: %s" % type(e).__name__)
        self._on_exit(p)

    def _start_cmd(self, device_id, proc=None):
        """도우미에게 등록·연결을 시킨다. 안 되면(폰을 아직 페어링하지 않았거나 블루투스가 꺼져 있음) 스위치를 껐다 켜지 않아도 되게
        연결될 때까지 점점 간격을 늘려 가며 다시 시도한다(기능을 끄거나 도우미가 끝나면 멈춘다). start 는 여러 번 불러도 안전하다."""
        delay, said = RETRY_FIRST, None
        while True:
            kw = {"id": device_id} if device_id else {}
            r = self.request("start", timeout=30, **kw)
            if r["ok"]:
                self._set(error="", detail="")
                if said:
                    self._log("pccall: connected after retrying")
                return
            err = r["error"]
            if err in ("notrunning", "stopped"):
                return
            if err and err not in ("denied", "register_failed", "no_device"):
                self._set(error=err)          # denied / register_failed / no_device 는 도우미가 이미 error 이벤트로 알렸다
            if err != said:
                said = err
                self._log("pccall: not connected yet (%s); will keep trying" % (err or "?"))
            waited = 0.0
            while waited < delay:
                with self._lock:
                    alive = self._enabled and self._proc is not None and (proc is None or self._proc is proc) and self._proc.poll() is None
                if not alive:
                    return
                time.sleep(0.2)
                waited += 0.2
            delay = min(RETRY_MAX, delay * 1.6)

    def _on_exit(self, p):
        with self._lock:
            mine = self._proc is p
            if mine:
                self._proc = None
            enabled = self._enabled
            for ev in self._waits.values():
                ev[0].set()
        if not mine:
            return
        self._set(running=False, started=False, connected=False, call=None)
        if not enabled:
            return
        now = time.time()
        self._restarts = [t for t in self._restarts if now - t < 60] + [now]
        if len(self._restarts) > MAX_RESTARTS:
            self._log("pccall: helper keeps exiting; giving up")
            self._set(error="crashed")
            return
        time.sleep(1.5)
        self._log("pccall: helper exited; restarting")
        self.start()

    # ---------------- 통화 제어 ----------------
    def answer(self):
        return self.request("answer")

    def reject(self):
        return self.request("reject")

    def end(self):
        return self.request("end")

    def mute(self, on):
        return self.request("mute", on=bool(on))

    def dtmf(self, key):
        return self.request("dtmf", key=str(key))

    def route(self, to):
        return self.request("route", to="remote" if to == "remote" else "local")

    def dial(self, number):
        return self.request("dial", timeout=20, number=str(number))

    def unregister(self):
        return self.request("unregister")
