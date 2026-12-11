"""폰 소리를 이 PC 로 돌려 들을 때(블루투스 → PC 스피커·이어폰)의 지연을 잰다.

폰은 '지금 재생 위치'만 알려 주고, 그 소리가 블루투스와 PC 버퍼를 거쳐 귀에 닿기까지의 시간은 모른다.
그래서 PC 로 들어오는 폰 소리의 크기를 짧게 기록해 두고, 폰이 '멈췄다' / '재생한다'고 알려 오면 그 기록을 되짚어
소리가 실제로 끊기거나 시작된 순간을 찾는다. 폰이 누른 시각과 그 순간의 차이에서, 폰이 이미 알려 주는 출력 지연(lat)을 뺀 것이 값이다.

되짚는 이유: 지연이 짧으면(0.5초 안팎) 폰의 알림이 PC 에 닿기 전에 소리가 이미 바뀌어 있다. 알림을 받고 나서 지켜보면
짧은 지연은 하나도 못 재고, 음악 앱이 늦게 켜진 경우만 값으로 남아 가사가 늦어졌다.

한계: 블루투스가 새로 연결되면 일시정지나 재생을 한 번 하기 전에는 값이 없다(보정하지 않는다). 같은 연결 안에서 지연이 바뀌면
다음 일시정지·재생 때 안다. 폰 앱은 상태가 바뀌고 0.2초(DEBOUNCE) 뒤에 시각을 찍는다고 본다. 곡이 마침 조용한 대목이면 못 찾거나 틀릴 수
있어, 최근 값 5개의 가운데 값을 쓴다.
"""
import collections
import threading
import time

ONSET = 0.003         # 이 크기를 넘으면 소리가 있는 것(무음일 때 값은 0.0001 안팎)
POLL = 0.05           # 소리 크기를 읽는 간격(초)
DEBOUNCE = 0.2        # 폰 앱(PhoneMedia.schedule)은 상태가 바뀐 뒤 이만큼 있다가 보내며 그때 시각을 찍는다
QUIET = 0.5           # 이만큼 조용해야 '끊김'(또는 시작 앞의 무음)으로 본다: 곡 속의 짧은 숨은 세지 않는다
BEFORE = 0.3          # 누른 시각보다 이만큼까지 앞선 변화는 받아들인다(시각을 옮기는 오차)
MAX_DELAY = 3.0       # 이보다 늦은 변화는 블루투스 지연이 아니라 곡의 무음·불러오는 시간으로 본다
SETTLE = MAX_DELAY + QUIET + 0.1          # 알림을 받고 이만큼 뒤에 기록을 본다
HISTORY = 12.0        # 기록해 두는 길이(초)
WATCH = 30.0          # watch() 가 마지막으로 불린 뒤 이만큼 더 기록하고 쉰다(PC 로 듣지 않으면 아무것도 읽지 않는다)
KEEP = 5              # 가운데 값을 구할 최근 측정 수
LEAD = 0.3            # 잰 지연에서 덜어 내는 시간(초): 화면에 그려지는 시간(실측 약 0.26초 늦음)과, 가사가 소리보다 살짝 먼저 켜지는 편이 자연스럽다는 점


class ListenDelay:
    def __init__(self, level, log=None, now=time.perf_counter, sleep=time.sleep):
        """level(): PC 에 들어오는 폰 소리 크기(0~1, 못 읽으면 None)."""
        self._level, self._log = level, log or (lambda s: None)
        self._now, self._sleep = now, sleep
        self._lock = threading.Lock()
        self._samples = collections.deque()          # (시각, 크기)
        self._until = 0.0
        self._sampler = None
        self._gen = 0
        self._hist = []
        self._extra = 0.0

    # ---- 값 -------------------------------------------------------------
    def extra(self):
        """잰 지연(초). 아직 잰 적이 없으면 0."""
        return self._extra

    def shift(self):
        """가사 위치에서 실제로 뺄 시간(초): 잰 지연 - LEAD. 아직 잰 적이 없으면 0."""
        return max(0.0, self._extra - LEAD) if self._hist else 0.0

    def reset(self):
        """블루투스가 새로 연결됐다: 지연이 다를 수 있으니 앞 연결에서 잰 값은 버린다."""
        with self._lock:
            self._hist, self._extra = [], 0.0

    def _recount(self):
        h = sorted(self._hist)
        n = len(h)
        self._extra = 0.0 if not n else (h[n // 2] if n % 2 else (h[n // 2 - 1] + h[n // 2]) / 2.0)

    # ---- 소리 크기 기록 ---------------------------------------------------
    def watch(self):
        """PC 로 폰 소리를 듣는 중이다: 소리 크기를 계속 기록해 둔다(부를 때마다 WATCH 초 연장)."""
        with self._lock:
            self._until = self._now() + WATCH
            if self._sampler is not None:
                return
            self._sampler = threading.Thread(target=self._run, daemon=True, name="listen-level")
        self._sampler.start()

    def _run(self):
        while True:
            with self._lock:
                if self._now() >= self._until:
                    self._sampler = None
                    self._samples.clear()
                    return
            try:
                self.sample()
            except Exception:
                pass
            self._sleep(POLL)

    def sample(self):
        a = self._now()
        v = self._level()
        b = self._now()
        if v is None:
            return
        with self._lock:
            self._samples.append(((a + b) / 2.0, v))
            while self._samples and self._samples[0][0] < b - HISTORY:
                self._samples.popleft()

    # ---- 측정 -----------------------------------------------------------
    def transition(self, at, lat, playing):
        """폰이 at(perf_counter 시각)에 재생(playing) 또는 멈춤을 알렸다: 잠시 뒤 기록에서 소리가 바뀐 순간을 찾는다."""
        self.watch()
        with self._lock:
            self._gen += 1
            gen = self._gen

        def run():
            self._sleep(max(0.0, at + SETTLE - self._now()))
            if gen == self._gen:          # 그사이 또 누르면 앞의 것은 어느 변화인지 알 수 없어 버린다
                self.judge(at, lat, playing)

        threading.Thread(target=run, daemon=True, name="listen-delay").start()

    def _edge(self, press, playing):
        """-> 누른 시각 부근에서 소리가 시작(playing)되거나 끊긴 첫 순간. 없으면 None."""
        with self._lock:
            s = list(self._samples)
        for i in range(1, len(s)):
            before, after = s[i - 1][1] > ONSET, s[i][1] > ONSET
            if before == after or after != playing:
                continue
            edge = (s[i - 1][0] + s[i][0]) / 2.0
            if not press - BEFORE <= edge <= press + MAX_DELAY:
                continue
            if playing:          # 앞이 QUIET 초 동안 조용했어야 한다
                if s[0][0] <= edge - QUIET and not any(v > ONSET for t, v in s[:i] if t >= edge - QUIET):
                    return edge
            else:                # 뒤가 QUIET 초 동안 조용해야 한다
                if s[-1][0] >= edge + QUIET and not any(v > ONSET for t, v in s[i:] if t <= edge + QUIET):
                    return edge
        return None

    def judge(self, at, lat, playing):
        """-> 'ok' | 'no-edge'(소리가 바뀐 순간을 못 찾음: PC 로 듣지 않거나 조용한 대목) | 'rejected'"""
        press = at - DEBOUNCE
        edge = self._edge(press, playing)
        what = "start" if playing else "stop"
        if edge is None:
            self._log(f"listen delay: no clear {what} of sound")
            return "no-edge"
        return self._accept(edge - press - max(0.0, lat), what)

    def _accept(self, d, what="start"):
        if not -(BEFORE + 0.2) <= d <= MAX_DELAY:
            self._log(f"listen delay: ignored {d * 1000:.0f} ms at {what} (not a plausible Bluetooth delay)")
            return "rejected"
        with self._lock:
            self._hist = (self._hist + [max(0.0, d)])[-KEEP:]
            self._recount()
            n, use = len(self._hist), self._extra
        self._log(f"listen delay: measured {d * 1000:.0f} ms at {what} (using {use * 1000:.0f} ms from the last {n})")
        return "ok"
