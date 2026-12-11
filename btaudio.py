# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright (c) 2026 Flirty_BananaMilk — 상업적 이용 금지, 자세한 내용은 LICENSE
"""폰 소리를 이 PC 스피커로 듣기(블루투스).

윈도우는 기본으로는 폰의 '블루투스 스피커'(A2DP 수신) 역할을 하지 않는다. 그런데 앱이 `AudioPlaybackConnection` 연결을 열면(윈도우 10 2004 이상의 공개 API)
그동안만 이 PC 가 그 폰의 블루투스 스피커가 되고, 폰은 미디어 소리를 이 PC 의 기본 스피커로 보낸다. 연결을 닫거나 Dalu 가 끝나면 폰은 자기 스피커로 돌아간다.

- 이미 윈도우와 페어링된 폰에만 연결한다(새 기기를 찾거나 페어링하지 않는다). 윈도우 설정은 바꾸지 않는다.
- 소리는 윈도우의 블루투스 오디오가 그대로 나른다: Dalu 는 소리 내용을 받지도, 저장하지도, 처리하지도 않는다(연결을 열고 닫기만 한다).
- 설정(configure)을 켜 두면 '폰이 Dalu Link 에 연결돼 있는 동안' 알아서 연결을 연다: 끊기면 다시 연다. 실패하면 간격을 늘려 가며(20초 → 최대 5분) 다시 시도하고,
  윈도우가 막았거나(denied) 이 PC 가 못 하는 경우(unsupported)에는 다시 시도하지 않는다. 폰이 연결돼 있지 않은 동안에는 시도하지 않는다. 설정을 끄면 바로 닫는다.
- 실측(2026-12-04): 폰이 재생하지 않을 때 맺은 연결로도 재생을 시작하면 소리가 왔고(14:40), 짧게 멈췄다 이어 재생해도 같은 연결로 소리가 왔다. 앱을 막 다시 설치해 옛 연결이
  비정상으로 끝난 직후(14:00)에 맺은 연결로는 소리가 안 온 적이 한 번 있었다: 그럴 때는 스위치를 껐다 켜면 된다.
- 실측(2026-12-08): '열림' 상태인데 첫 재생이 무음인 연결이 세 번 있었고(폰이 재생하지 않을 때 연 연결), 재생 중에 다시 열면 소리가 왔다. 우리가 닫는 순간 폰의 재생이 멈추기도 했다.
  그래서 무음을 알아채면 다시 열고, 폰이 멈춰 있으면 '재생'을 보낸다. 쓰지 않는 연결을 미리 새로 여는 것은 효과가 없어서 하지 않는다(새로 연 연결도 첫 재생이 무음이었다, 14:45).
- 열기는 시간이 걸릴 수 있어서(최대 25초) 비동기로 하고, 상태는 status() 로 읽는다: off → opening → on, 실패하면 error(+코드).
- 전용 스레드에서 asyncio 루프를 돌린다(buds.py 와 같은 방식). WinRT 가 없는 환경이면 supported=False 로 이 기능만 빠진다.
"""
import asyncio
import threading
import time

OPEN_TIMEOUT = 25.0
AUTO_POLL = 3.0            # 켜 둔 동안 이 간격으로 '지금 열어야 하나' 본다
RETRY_FIRST = 20.0         # 연결에 실패한 뒤 처음 기다리는 시간(초), 실패가 이어질 때마다 두 배
RETRY_MAX = 300.0
RETRY_CLOSED = 5.0         # 폰 쪽에서 연결이 끊긴 뒤에는 바로 다시 열어 본다
# 연결은 열렸는데 소리가 안 오는 일이 있다(끊긴 직후 다시 연 연결). 껐다 켜면 풀리므로 알아채서 대신 해 준다
SILENT_CHECK = 0.7         # 초: 열려 있는 동안 이 간격으로 소리를 살핀다
SILENT_HITS = 3            # 폰은 재생 중이라는데 소리가 전혀 없던 확인이 이만큼 쌓이면
HEAL_WAIT = 1.5            # 닫고 이만큼 뒤에 다시 연다(한 연결에 한 번만)
RESUME_AFTER = 1.2         # 무음이라 다시 연 뒤 이만큼 지나도 폰이 멈춰 있으면 '재생'을 보낸다
SILENCE = 1e-6             # 이보다 크면 소리가 온 것

# 오류 코드(화면 문구는 notch 쪽 phoneBtAudio_<코드>, 설정 상태 줄): unsupported 이 PC 는 못 함 · nodevice 페어링된 폰 없음 · timeout 폰이 응답 안 함 · denied 윈도우가 막음 · closed 연결이 끊김 · failed 그 밖의 실패
ERRORS = ("unsupported", "nodevice", "timeout", "denied", "closed", "failed")
NO_RETRY = ("unsupported", "denied")


def pick_device(devices, prefer_name=""):
    """연결할 폰을 고른다. devices: [{"id", "name", "connected"(선택)}]. 없으면 None.
    우선순위: 지금 연결되어 있는 것 → 이름이 prefer_name 과 같거나 서로 포함하는 것 → 맨 앞의 것. 후보가 하나뿐이면 그것."""
    devs = [d for d in (devices or []) if d and d.get("id")]
    if not devs:
        return None
    if len(devs) == 1:
        return devs[0]
    pn = str(prefer_name or "").strip().lower()

    def matches(d):
        n = str(d.get("name", "")).strip().lower()
        # 서로 포함하면 같은 폰으로 본다(폰이 알려 주는 이름과 블루투스 이름이 조금 다를 수 있다). 짧은 이름(1~2자)은 우연히 들어맞기 쉬워 뒤쪽 포함은 보지 않는다
        return bool(pn and n and (pn in n or (len(n) >= 3 and n in pn)))
    named = [d for d in devs if matches(d)]
    connected = [d for d in devs if d.get("connected")]
    for group in (list(x for x in connected if x in named), connected, named):
        if group:
            return group[0]
    return devs[0]


class _WinrtBackend:
    """실제 윈도우 연결. 테스트에서는 같은 모양의 가짜 객체로 바꾼다."""

    def __init__(self):
        self._conn = None
        self._gen = 0                  # close() 마다 올린다: 그 전에 시작한 열기가 늦게 성공해도 쓰지 않는다
        self._gen_lock = threading.Lock()

    @staticmethod
    def available():
        try:
            from winrt.windows.media.audio import AudioPlaybackConnection  # noqa: F401
            from winrt.windows.devices.enumeration import DeviceInformation  # noqa: F401
            return True
        except Exception:
            return False

    async def list_devices(self):
        from winrt.windows.media.audio import AudioPlaybackConnection
        from winrt.windows.devices.enumeration import DeviceInformation
        found = await DeviceInformation.find_all_async_aqs_filter(AudioPlaybackConnection.get_device_selector())
        out = []
        for d in found:
            out.append({"id": d.id, "name": str(d.name or "")})
        return out

    async def open(self, device_id, on_closed):
        """연결을 열고 결과 코드를 돌려준다: 'ok', 'stale'(여는 사이에 닫기를 불렀다) 또는 오류 코드. 열린 연결은 self._conn 에 둔다."""
        from winrt.windows.media.audio import AudioPlaybackConnection, AudioPlaybackConnectionOpenResultStatus, AudioPlaybackConnectionState
        with self._gen_lock:
            gen = self._gen
        conn = AudioPlaybackConnection.try_create_from_id(device_id)
        if conn is None:
            return "failed"

        def changed(sender, _args):
            try:
                if sender.state == AudioPlaybackConnectionState.CLOSED:
                    on_closed()
            except Exception:
                pass
        conn.add_state_changed(changed)
        conn.start()
        try:
            res = await asyncio.wait_for(conn.open_async(), OPEN_TIMEOUT)
        except asyncio.TimeoutError:
            self._dispose(conn)
            return "timeout"
        st = res.status
        if st == AudioPlaybackConnectionOpenResultStatus.SUCCESS:
            with self._gen_lock:
                stale = gen != self._gen
                old = None
                if not stale:
                    old, self._conn = self._conn, conn
            if stale:
                self._dispose(conn)          # 그 사이에 껐다: 이 연결은 버린다(남겨 두면 폰이 PC 스피커에 계속 잡힌다)
                return "stale"
            if old is not None:
                self._dispose(old)
            return "ok"
        self._dispose(conn)
        if st == AudioPlaybackConnectionOpenResultStatus.REQUEST_TIMED_OUT:
            return "timeout"
        if st == AudioPlaybackConnectionOpenResultStatus.DENIED_BY_SYSTEM:
            return "denied"
        return "failed"

    @staticmethod
    def _dispose(conn):
        try:
            conn.close()
        except Exception:
            pass

    def close(self):
        with self._gen_lock:
            self._gen += 1
            c, self._conn = self._conn, None
        if c is not None:
            self._dispose(c)


class BtAudio:
    def __init__(self, log=None, backend=None, notify=None):
        self._log = log or (lambda s: None)
        self._backend = backend if backend is not None else _WinrtBackend()
        self._notify = notify            # 상태가 사용자에게 알릴 만큼 바뀌면 부른다: {"state": "on"|"error", "device", "error"}
        self._lock = threading.Lock()
        self._loop = None
        self._thread = None
        self._auto_future = None
        self._state = "off"          # off | opening | on | error
        self._error = ""
        self._device = ""
        self.opens = 0               # 연결이 열린 횟수(새 연결이면 소리 지연이 달라질 수 있다)
        self._seq = 0                # 열기를 시작할 때마다 올린다: 늦게 끝난 옛 열기가 새 상태를 덮지 않게
        self._supported = None
        self._auto = False
        self._link_ok = lambda: False
        self._prefer = lambda: ""
        self._fails = 0
        self._next_try = 0.0
        self._err_told = False       # 같은 실패가 이어지는 동안 알림은 한 번만
        self._playing = lambda: False          # 폰이 지금 재생 중이라고 하는가
        self._level = lambda: None             # PC 에 들어오는 폰 소리 크기(모르면 None)
        self._silent = 0
        self._healed = False         # 무음이라 한 번 다시 열었다(소리가 오거나 새 상황이 되기 전에는 또 하지 않는다)
        self._resume = None                    # 폰에 '재생'을 보낸다
        self._healing = False        # 무음이라 닫고 다시 여는 중
        self._reopen_at = 0.0        # 그때 다시 열 시각
        self._resume_at = 0.0
        self._opened_at = 0.0

    # ---------------------------------------------------------------- 상태
    def supported(self):
        if self._supported is None:
            try:
                self._supported = bool(self._backend.available())
            except Exception:
                self._supported = False
        return self._supported

    def status(self):
        """{supported, auto(켜 둠), waiting(켜 뒀는데 폰이 Dalu Link 에 연결되길 기다리는 중), state, device, error}"""
        with self._lock:
            auto, state, err, dev, link_ok = self._auto, self._state, self._error, self._device, self._link_ok
            if auto and state == "off" and self._reopen_at:
                state = "opening"          # 닫고 다시 여는 잠깐 사이
        waiting = False
        if auto and state in ("off", "error") and err not in NO_RETRY:
            try:
                waiting = not bool(link_ok())
            except Exception:
                waiting = True
        return {"supported": self.supported(), "auto": auto, "waiting": waiting, "state": state, "device": dev, "error": err}

    def _set(self, seq, state, error="", device=None):
        told = None
        with self._lock:
            if seq != self._seq:
                return False
            self._state = state
            self._error = error if state == "error" else ""
            if device is not None:
                self._device = device
            if state == "on":
                self._err_told = False
                self._fails = 0
                healed, self._healing = self._healing, False
                self._opened_at = time.time()
                self._resume_at = self._opened_at + RESUME_AFTER if healed else 0.0
                told = {"state": "on", "device": self._device, "error": ""}
            elif state == "error" and (error == "closed" or not self._err_told):
                self._err_told = True
                told = {"state": "error", "device": self._device, "error": error}
        if told is not None and self._notify is not None:
            try:
                self._notify(told)
            except Exception:
                pass
        return True

    # ---------------------------------------------------------------- 스레드
    def _ensure_loop(self):
        with self._lock:
            if self._loop is not None:
                return self._loop
            loop = asyncio.new_event_loop()
            ready = threading.Event()

            def run():
                asyncio.set_event_loop(loop)
                ready.set()
                loop.run_forever()
            t = threading.Thread(target=run, daemon=True, name="btaudio")
            t.start()
            ready.wait(5)
            self._loop, self._thread = loop, t
            return loop

    # ---------------------------------------------------------------- 켜기 · 끄기
    def _start_open(self, prefer_name):
        """연결 열기를 시작한다(끝나길 기다리지 않는다). 이미 열리는 중이거나 열려 있으면 아무것도 안 한다."""
        with self._lock:
            if self._state in ("opening", "on"):
                return False
            self._seq += 1
            seq = self._seq
            self._state, self._error = "opening", ""
            self._reopen_at = 0.0
        asyncio.run_coroutine_threadsafe(self._open(seq, str(prefer_name or "")), self._ensure_loop())
        return True

    def set(self, on, prefer_name=""):
        """직접 켜고 끈다(자동 모드가 아닐 때, 또는 시험). 켜면 열기를 시작하고 바로 상태를 돌려준다."""
        if not self.supported():
            with self._lock:
                self._seq += 1
                self._state, self._error = "error", "unsupported"
            return self.status()
        if on:
            self._start_open(prefer_name)
        else:
            self._close_now()
        return self.status()

    def _close_now(self):
        with self._lock:
            self._seq += 1
            self._state, self._error, self._device = "off", "", ""
            self._healing, self._reopen_at, self._resume_at = False, 0.0, 0.0
        try:
            self._backend.close()
        except Exception as e:
            self._log(f"btaudio close failed: {type(e).__name__}")

    async def _open(self, seq, prefer_name):
        try:
            devs = await self._backend.list_devices()
            pick = pick_device(devs, prefer_name)
            if pick is None:
                self._failed(seq, "nodevice")
                return
            self._set(seq, "opening", device=str(pick.get("name") or ""))
            res = await self._backend.open(pick["id"], lambda: self._on_closed(seq))
            if res == "ok":
                if not self._set(seq, "on"):
                    self._backend.close()          # 기다리는 사이에 사용자가 껐다: 방금 연 연결을 닫는다
                else:
                    self.opens += 1
                    self._log("btaudio: connection opened")
            elif res == "stale":
                with self._lock:
                    stuck = seq == self._seq and self._state == "opening"
                if stuck:
                    self._failed(seq, "failed")
            else:
                self._failed(seq, res if res in ERRORS else "failed")
                self._log(f"btaudio: open failed ({res})")
        except Exception as e:
            self._log(f"btaudio open error: {type(e).__name__}")
            self._failed(seq, "failed")

    def _failed(self, seq, code):
        """열기 실패: 상태를 error 로 하고, 다음에 다시 시도할 때를 정한다(자동 모드에서만 쓰인다)."""
        if self._set(seq, "error", code):
            with self._lock:
                self._fails += 1
                delay = min(RETRY_MAX, RETRY_FIRST * (2 ** (self._fails - 1)))
                self._healing = False
                self._next_try = time.time() + delay

    def _on_closed(self, seq):
        """폰이 연결을 끊었거나 블루투스가 끊겼다."""
        if self._set(seq, "error", "closed"):
            self._log("btaudio: connection closed by the phone")
            with self._lock:
                self._next_try = time.time() + RETRY_CLOSED
                self._silent, self._healed = 0, False
                self._healing, self._reopen_at, self._resume_at = False, 0.0, 0.0
            try:
                self._backend.close()
            except Exception:
                pass

    # ---------------------------------------------------------------- 자동 모드
    def configure(self, enabled, link_ok=None, prefer=None, playing=None, level=None, resume=None):
        """켜 두기/끄기. enabled 이면 link_ok()(폰이 Dalu Link 에 연결돼 있나)가 참인 동안 알아서 연결을 열고 유지한다.
        prefer() 는 폰 이름(여러 후보 중 고르는 데 쓴다). playing()/level() 을 주면 '열렸지만 무음'을 알아채 다시 연다.
        resume() 은 폰에 '재생'을 보낸다. 같은 값으로 다시 불러도 괜찮다."""
        enabled = bool(enabled)
        with self._lock:
            if link_ok is not None:
                self._link_ok = link_ok
            if prefer is not None:
                self._prefer = prefer
            if playing is not None:
                self._playing = playing
            if level is not None:
                self._level = level
            if resume is not None:
                self._resume = resume
            was = self._auto
            self._auto = enabled
            if enabled and not was:
                self._fails, self._next_try, self._err_told = 0, 0.0, False
                self._silent, self._healed = 0, False
        if enabled:
            if not self.supported():
                self._seq_bump_error("unsupported")
                return
            self._ensure_auto_loop()
        elif was or self._state != "off":
            self._close_now()

    def _seq_bump_error(self, code):
        with self._lock:
            self._seq += 1
            seq = self._seq
        self._set(seq, "error", code)

    def _ensure_auto_loop(self):
        with self._lock:
            if self._auto_future is not None and not self._auto_future.done():
                return
        loop = self._ensure_loop()
        fut = asyncio.run_coroutine_threadsafe(self._auto_loop(), loop)
        with self._lock:
            self._auto_future = fut

    async def _auto_loop(self):
        waited = 0.0
        while True:
            step = min(SILENT_CHECK, AUTO_POLL)
            await asyncio.sleep(step)
            waited += step
            try:
                if waited >= AUTO_POLL - 1e-9 or (self._reopen_at and time.time() >= self._reopen_at):
                    waited = 0.0
                    self._auto_step()
                self._listen_step()
                self._resume_step()
            except Exception as e:
                self._log(f"btaudio auto error: {type(e).__name__}")

    def _listen_step(self):
        """열려 있는데 폰은 재생 중이라 하고 PC 에는 소리가 전혀 안 들어오면, 연결을 한 번 닫았다 다시 연다."""
        with self._lock:
            if not self._auto or self._state != "on":
                self._silent = 0
                return
            playing, level, seq = self._playing, self._level, self._seq
        try:
            if not playing():
                return          # 멈춰 있으면 판단하지 않는다(쌓인 것은 둔다: 재생하자마자 도로 멈추는 폰이 있다)
            heard = level()
        except Exception:
            return
        if heard is None:
            return
        with self._lock:
            if seq != self._seq:
                return
            if heard > SILENCE:
                self._silent, self._healed = 0, False
                return
            if self._healed:
                return
            self._silent += 1
            if self._silent < SILENT_HITS:
                return
            self._silent, self._healed = 0, True
            age = time.time() - self._opened_at
        self._log(f"btaudio: connected but silent while the phone plays, reconnecting (open for {age:.0f}s)")
        self._close_now()
        with self._lock:
            self._healing = True
            self._next_try = self._reopen_at = time.time() + HEAL_WAIT

    def _resume_step(self):
        with self._lock:
            if not self._resume_at or time.time() < self._resume_at:
                return
            self._resume_at = 0.0
            if not self._auto or self._state != "on":
                return
            playing, resume = self._playing, self._resume
        try:
            if resume is not None and not playing():
                resume()
                self._log("btaudio: asked the phone to resume playback")
        except Exception as e:
            self._log(f"btaudio resume failed: {type(e).__name__}")

    def _auto_step(self):
        with self._lock:
            if not self._auto:
                return
            state, err, due, link_ok, prefer = self._state, self._error, self._next_try, self._link_ok, self._prefer
        if state in ("opening", "on"):
            return
        try:
            ok = bool(link_ok())
        except Exception:
            ok = False
        if not ok:
            with self._lock:
                self._fails, self._next_try = 0, 0.0          # 폰이 돌아오면 바로 시도한다
                self._reopen_at, self._healing = 0.0, False          # 다시 열기를 기다리던 중에 폰이 끊겼다: "연결 중"에 머물지 않고 폰을 기다린다
            return
        if state == "error" and err in NO_RETRY:
            return
        if time.time() < due:
            return
        try:
            name = str(prefer() or "")
        except Exception:
            name = ""
        self._start_open(name)

    def close(self):
        """앱을 끝낼 때: 연결을 닫고 루프를 멈춘다."""
        with self._lock:
            self._auto = False
            fut, self._auto_future = self._auto_future, None
        if fut is not None:
            fut.cancel()
        try:
            self._close_now()
        except Exception:
            pass
        with self._lock:
            loop, self._loop = self._loop, None
        if loop is not None:
            try:
                loop.call_soon_threadsafe(lambda: loop.call_later(0.05, loop.stop))          # 취소한 자동 루프가 마무리될 틈을 준다
            except Exception:
                pass
