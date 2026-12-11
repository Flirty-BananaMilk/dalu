# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright (c) 2026 Flirty_BananaMilk — 상업적 이용 금지, 자세한 내용은 LICENSE
"""설정(prefs): 기본값, 병합/검증, 저장, 윈도우 시작 프로그램 등록.

설정은 data.json 의 `settings`(그리고 `pomo`, `water`) 아래에 저장된다. 화면(JS)과 파이썬이 같은 값을 쓰므로
파이썬이 소비하는 키(외부 가사, 미디어 소스 우선순위, 전체화면 양보, 버즈 배터리 경고 기준 ...)의 기본값을 여기에 둔다.
화면 쪽 기본값/검증은 app.js(DEFAULT_STORE)와 settings.js(스키마)에 있고, 같은 키 이름을 쓴다.
"""
import time
import shutil
import copy
import json
import os
import sys
import re
import threading

# 파이썬이 직접 읽는 설정 키와 기본값 (화면 전용 키는 여기에 없어도 된다: 저장은 통째로 병합해서 한다)
LANGS = ("ko", "en", "zh", "ja")      # 지원하는 화면 언어(한국어, English, 简体中文, 日本語)

PY_DEFAULTS = {
    "extLyrics": True,          # Cider 가 아닌 앱의 곡 가사를 외부 서비스에서 찾는다
    "extApple": True,           # Cider 를 거쳐 Apple Music 에서 같은 곡의 가사를 찾는다 (Cider 가 켜져 있고 로그인돼 있을 때)
    "extNetease": True,
    "extLrclib": True,
    "smtcOn": True,             # Cider 외 앱(윈도우 미디어 세션)의 곡을 표시/제어
    "mediaPriority": "auto",    # 둘 다 재생 중일 때: auto(보던 쪽 유지) | cider | other
    "fullscreenMode": "yield",  # 전체화면 앱이 켜졌을 때: yield(노치 숨기기: 항상 위를 풀어 전체화면 앱 뒤로 물러남) | show(그대로 위에 둠)
    "winNotify": False,         # 윈도우 알림이 오면 보조 노치(작은 동그라미)로 알린다 (알림 내용은 읽지 않는다). 기본은 꺼짐
    "linkOn": False,            # Dalu Link(폰 앱) 연결을 쓴다: 켤 때만 이 PC 가 같은 네트워크의 폰 연결을 받는다
    "presenceLock": False,      # 폰이 블루투스 범위를 벗어나면(30초 뒤 알리고 10초 뒤) 화면을 잠근다
    "linkBt": True,             # 윈도우와 페어링된 폰이 블루투스로 접속해 오면 가까이 있다고 본다(자리 확인만: 알림·파일은 보내지 않는다)
    "linkRelayOn": False,       # 모바일 데이터 등 같은 네트워크가 아닌 폰도 중계 서버(암호화된 길)로 연결한다
    "linkRelay": "",            # (쓰지 않음: 예전 버전이 저장한 값이 있어도 읽기만 한다) 중계 서버는 기본 서버만 쓴다. 내용은 폰과 PC 사이에서 끝까지 암호화돼 서버는 읽지 못한다
    "linkClipPush": True,       # 이 PC 에서 복사한 글을 연결된 폰의 클립보드로도 보낸다(텍스트만, 비밀번호 관리자 '제외' 표시가 있으면 보내지 않음)
    "linkClipPull": True,       # 폰이 보낸 클립보드 글을 이 PC 의 클립보드에 넣는다
    "linkFileDir": "",          # 폰에서 받은 파일을 저장할 폴더(비우면 내 다운로드\Dalu)
    "phoneNotifyOff": "",        # 노치에 띄우지 않을 폰 앱(패키지 이름을 쉼표로): 표시 방식이 '모두'일 때
    "phoneNotifyMode": "all",    # 폰 알림 표시 방식: all(모든 앱, 위에서 끈 앱만 뺀다) | picked(아래 '고른 앱'만)
    "phoneNotifyOn": "",         # 표시 방식이 '고른 앱만'일 때 띄울 폰 앱(패키지 이름을 쉼표로)
    "phoneMedia": False,         # 폰에서 재생 중인 미디어(유튜브 뮤직·스포티파이 …)를 노치의 음악 플레이어에 보여 준다
    "linkMirror": False,         # PC 에서 폰 화면 보기(휴대폰 탭의 '화면 보기'): 폰에서 허용해야 시작된다. 기본 꺼짐
    "btaudioAutoDelay": True,    # 폰 소리를 PC 로 들을 때 소리가 늦게 들어오는 만큼 폰 음악의 가사를 맞춘다(일시정지·재생할 때마다 잰다)
    "micCamDot": True, "micCamHide": "", "linkBtAudio": False,        # 폰 소리를 이 PC 스피커로 듣기(블루투스): 켜 두면 폰이 연결돼 있는 동안 이 PC 가 폰의 블루투스 스피커가 된다. 기본 꺼짐
    "linkMirrorControl": False,  # 화면을 보면서 폰 조작(탭·드래그·글자)도 허용한다(위가 켜져 있을 때만). 기본 꺼짐
    "phoneButtons": "",          # 휴대폰 탭 버튼의 순서·구성(쉼표로 이은 이름): 비우면 기본. 노치에서 버튼을 길게 눌러 끌면 저장된다
    "powerButtons": "",          # 전원 탭 버튼의 순서
    "sysButtons": "",            # 시스템 탭 켜기/끄기 버튼(와이파이·블루투스·마이크)의 순서
    "phoneNotifyQuiet": False,   # 소리·진동이 없는(중요도 낮은) 폰 알림은 띄우지 않는다
    "linkNewPhoto": True,       # 폰에 새 사진·동영상이 생기면 노치로 알린다
    "linkFileAuto": True,       # 폰이 보낸 파일을 묻지 않고 받는다(연결된 내 폰만 보낼 수 있다)
    "linkPcCallAuto": True,     # PC로 통화 중 소리 자동 선택: 폰에서 걸고 받은 통화는 폰으로, Dalu 에서 걸고 받은 통화는 PC 로
    "pcCallMic": "",            # PC로 통화에 쓸 마이크(윈도우 녹음 장치 id). 비우면 윈도우 기본 통신 장치를 그대로 쓴다. 통화 중에만 바꾸고 끝나면 되돌린다
    "linkPcCall": False,        # PC로 통화: 폰의 블루투스 핸즈프리를 윈도우에 등록해 폰에 온 전화를 이 PC 의 스피커·마이크로 받고 건다(구성요소 설치와 윈도우 승인 1회 필요). 기본 꺼짐
    "phoneCallMedia": "duck",   # 전화가 오거나 통화 중일 때 PC 소리: off(그대로) | duck(볼륨을 20% 로 줄임) | pause(재생 중이면 멈춤). 끝나면 되돌린다
    "phoneNotify": True,        # 폰(휴대폰과 연결)의 알림을 노치에 띄운다: 알림 내용을 이 PC 안에서만 보여 준다(저장·전송 없음)
    "winNotifyIgnore": "",      # 윈도우 알림을 동그라미로 알리지 않을 앱 이름(쉼표로 구분, 부분 일치, 예: chrome, discord)
    "soundType": "system",      # 알림음 종류: system(윈도우 알림음) | custom(내 .wav 파일)
    "soundSystem": "Windows Proximity Notification.wav",   # soundType 이 system 일 때 쓰는 윈도우 알림음(C:\Windows\Media 의 파일 이름)
    "soundVolume": 80,          # 알림음 크기(%): 윈도우 음량과 별개로 소리 자체의 크기(100% 는 깨지지 않는 한도에서 가장 크게, 200% 까지는 리미터로 더 크게)
    "soundFile": "",            # soundType 이 custom 일 때 쓰는 .wav 파일 경로
    "glassFps": 60,             # 리퀴드 글래스 '전체'가 뒤 화면을 따라가는 빠르기: 60(부드럽게) | 30(CPU 를 덜 씀)
    "captureNotch": "show",     # 스크린샷·녹화·화면 공유에서 노치(리퀴드 글래스 '전체'일 때만 의미): show(보이기: 살아 있는 유리가 찍힘, 안 되는 PC 는 캡처 도구가 켜질 때만 정지 화면으로) | hide(숨기기)
    "clipboardOn": False,       # 클립보드 기록 (민감한 내용이 있을 수 있어 기본은 꺼짐)
    "calendarUrl": "",          # 캘린더(.ics) 주소 또는 파일 경로
    "calendarRemindMin": 10,    # 일정 시작 몇 분 전에 알릴지
    "meetingJoin": True,        # 회의 주소가 있는 일정은 3분 전에 참가 카드
    "budsWatch": True,          # 이어버드 제어 연결을 유지해 충전 상태·경고(땀/얼룩으로 충전 중지)를 받는다
    "budsLowPct": 20,           # 이어버드 배터리 부족 알림 기준(%)
    "btDevices": True,          # 갤럭시 버즈 말고 연결된 무선 음향 기기(헤드셋·스피커 등)의 배터리를 윈도우에서 읽어 보여 준다
    "weatherCity": "", "weatherLat": 0.0, "weatherLon": 0.0, "weatherUnit": "c",     # 날씨: 도시를 고른 사람이 그 도시 좌표(소수 둘째 자리)를 Open-Meteo 로 보낸다(PRIVACY.md)
    "weatherLocate": True,      # 내 위치(윈도우 위치 서비스)의 날씨를 보여 준다. 위치를 읽지 못하면 위에서 고른 도시를 쓴다(PRIVACY.md)
    "updateCheck": True,        # 앱을 켤 때와 6시간마다 공개 웹사이트의 version.json 하나를 읽어 새 버전이 나왔는지 알려 준다(설치 파일은 사용자가 누를 때만 받는다)
    "whatsNewNotify": True,      # 업데이트한 뒤 처음 켜면 바뀐 점을 노치에서 한 번 알리고, 열어 볼 때까지 칩을 둔다
    "airpodsScan": False,       # 에어팟이 연결돼 있을 때 주변 블루투스 광고 신호를 들어 왼쪽/오른쪽/케이스 배터리를 읽는다(기본 꺼짐)
    "upNext": True,             # Cider 대기열의 다음 곡을 읽는다
    "pluginsEnabled": "",   # 사용자가 추가한 플러그인 id(쉼표). 기본은 비어 있어 플러그인 탭이 보이지 않는다
    "glassNotch": "controls",   # 노치 리퀴드 글래스: off | controls(안의 버튼·타일만) | full(+본체가 뒤 화면을 비춤)
    "monitor": 0,               # 노치를 띄울 모니터의 식별 번호 (0 = 주 모니터, 기본). 그 번호가 없으면 주 모니터
    "uiScale": 100,             # 노치 크기 배율(%): 노치와 안의 모든 것이 함께 커지고 작아진다
    "notchPos": 0,              # 노치 가로 위치: 16:9 기준 화면을 5등분한 칸 단위. -2(맨 왼쪽) -1(조금 왼쪽) 0(가운데, 기본) 1(조금 오른쪽) 2(맨 오른쪽)
    "slimNotch": False,         # 접힌 큰 노치를 한 번 더 줄여, 화면 맨 위에 살짝 돌출된 가는 선만 남긴다 (마우스를 올리면 큰 노치가 펼쳐짐)
    "slimOnMaximized": False,    # 노치 아래의 창이 최대화되면 슬림 노치로 줄인다(마우스를 올리면 펼쳐짐)
    "hideInGames": True,        # DirectX/OpenGL/Vulkan 으로 그리는 전체화면 앱(게임)이 앞에 있으면 노치를 숨긴다
    "gameAlways": "",           # 쉼표로 구분한 실행 파일 이름: 전체화면이면 그래픽 검사 없이 항상 게임으로 본다 (예: mygame.exe)
    "gameNever": "",            # 쉼표로 구분한 실행 파일 이름: 전체화면이어도 게임으로 보지 않는다 (예: obs64.exe)
    "lang": "ko",
}
PRIORITIES = ("auto", "cider", "other")

# 병합할 수 있는 최상위 섹션 (그 밖의 키는 무시: 설정 창이 선반/할 일 같은 데이터를 건드리지 못하게)
PATCH_SECTIONS = ("settings", "pomo", "water")


def clean_launcher(items):
    """바로가기 목록 검증: 최대 24개, 이름/대상이 있는 것만, 길이 제한, id 는 영숫자."""
    out, seen = [], set()
    for i, raw in enumerate(items if isinstance(items, list) else []):
        if not isinstance(raw, dict):
            continue
        name = str(raw.get("name") or "").strip()[:30]
        target = str(raw.get("target") or "").strip()[:500]
        if not name or not target or "\n" in target or "\r" in target:
            continue
        iid = "".join(ch for ch in str(raw.get("id") or "") if ch.isalnum())[:16] or f"s{i}"
        while iid in seen:
            iid += "x"
        seen.add(iid)
        out.append({"id": iid, "name": name, "icon": str(raw.get("icon") or "").strip()[:16], "target": target,
                    "args": str(raw.get("args") or "").strip()[:300]})
        if len(out) >= 24:
            break
    return out
def clean_dday(items):
    """D-day 목록 검증: 최대 40개, 이름이 있고 날짜(YYYY-MM-DD)가 올바른 것만, 이름은 30자까지. done = 완료 표시, cal = 일정에서 별로 표시한 것."""
    import datetime
    out, seen = [], set()
    for i, raw in enumerate(items if isinstance(items, list) else []):
        if not isinstance(raw, dict):
            continue
        name = " ".join(str(raw.get("name") or "").split())[:30]
        date = str(raw.get("date") or "").strip()[:10]
        try:
            datetime.date.fromisoformat(date)
        except ValueError:
            continue
        if not name:
            continue
        iid = "".join(ch for ch in str(raw.get("id") or "") if ch.isalnum())[:16] or f"d{i}"
        while iid in seen:
            iid += "x"
        seen.add(iid)
        out.append({"id": iid, "name": name, "date": date, "done": bool(raw.get("done")), "cal": bool(raw.get("cal"))})
        if len(out) >= 40:
            break
    return out


MAX_STRING = 600          # 캘린더 주소(Outlook 등)나 긴 .wav 경로가 잘리지 않게
LONG_KEYS = {"phoneNotifyOff": 30000, "phoneNotifyOn": 30000}      # 폰 앱 목록(패키지 이름 쉼표 목록)은 길 수 있다: 이 키들만 더 긴 글을 허용한다


def deep_merge(base, patch):
    """patch 의 값을 base 에 재귀적으로 덮어쓴다 (base 를 바꾸지 않고 복사본을 돌려준다)."""
    out = copy.deepcopy(base)
    for k, v in (patch or {}).items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = deep_merge(out[k], v)
        else:
            out[k] = copy.deepcopy(v)
    return out


def clean_patch(patch):
    """설정 창에서 온 패치를 걸러낸다: 허용된 섹션만, 값은 JSON 기본형(너무 긴 문자열 제외)만."""
    out = {}
    if not isinstance(patch, dict):
        return out

    def ok(v, depth=0):
        if depth > 3:
            return False
        if isinstance(v, (bool, int, float)) or v is None:
            return True
        if isinstance(v, str):
            return len(v) <= MAX_STRING
        if isinstance(v, dict):
            return all(isinstance(k, str) and len(k) <= 64 and ok(x, depth + 1) for k, x in v.items())
        return False

    for sec in PATCH_SECTIONS:
        v = patch.get(sec)
        if not isinstance(v, dict):
            continue
        long_vals = {k: x for k, x in v.items() if sec == "settings" and k in LONG_KEYS and isinstance(x, str) and len(x) <= LONG_KEYS[k]}
        rest = {k: x for k, x in v.items() if k not in long_vals}
        if ok(rest):
            out[sec] = dict(rest, **long_vals)
    return out


IMPORT_SKIP = ("calendarUrl", "pluginsEnabled", "linkFileDir")          # 남이 만든 설정 파일로 바뀌면 안 되는 것: 접속할 주소, 켤 플러그인, 받은 파일이 저장될 폴더


def clean_imported(patch):
    """가져온 설정 파일(clean_patch 를 거친 것)에서 위험할 수 있는 값을 뺀다. 알림음 파일은 이 PC 의 드라이브 경로(C: 로 시작)만 남긴다:
    네트워크 공유 폴더 주소는 여는 것만으로 윈도우 로그인 정보가 그 서버에 전해질 수 있다."""
    out = dict(patch)
    s = out.get("settings")
    if isinstance(s, dict):
        s = {k: v for k, v in s.items() if k not in IMPORT_SKIP}
        sound = s.get("soundFile")
        if "soundFile" in s and sound != "" and not (isinstance(sound, str) and LOCAL_DRIVE_RE.match(sound)):
            del s["soundFile"]
        if s:
            out["settings"] = s
        else:
            del out["settings"]
    return out


LOCAL_DRIVE_RE = re.compile(r"^[A-Za-z]:[\\/](?![\\/])")


class Prefs:
    """파이썬 쪽이 읽는 설정의 메모리 사본. 스레드 안전."""

    def __init__(self, data=None):
        self._lock = threading.Lock()
        self._settings = dict(PY_DEFAULTS)
        self.update_from_data(data or {})

    def update_from_data(self, data):
        s = (data or {}).get("settings") if isinstance(data, dict) else None
        with self._lock:
            merged = dict(PY_DEFAULTS)
            if isinstance(s, dict):
                merged.update(s)
            if "fullscreenMode" not in (s or {}) and isinstance(s, dict) and s.get("fullscreenYield") is False:
                merged["fullscreenMode"] = "show"        # 예전 설정(전체화면 양보 끔)을 새 방식으로 옮긴다
            if merged.get("fullscreenMode") not in ("yield", "show"):          # 예전의 hide·hidepeek(숨기기) 는 yield(전체화면 앱 뒤로 물러남)로 옮긴다
                merged["fullscreenMode"] = "yield"
            for hk in ("calendarUrl", "pluginsEnabled", "soundFile", "micCamHide"):
                merged[hk] = str(merged.get(hk) or "")[:MAX_STRING]
            try:
                merged["calendarRemindMin"] = max(1, min(120, int(merged.get("calendarRemindMin", 10))))
            except Exception:
                merged["calendarRemindMin"] = 10
            if merged.get("glassFps") not in (30, 60):
                merged["glassFps"] = 60
            if merged.get("captureNotch") not in ("hide", "show"):          # 1.2.0 까지의 "auto" 는 "show" 가 이어받는다
                merged["captureNotch"] = "show"
            if merged.get("soundType") not in ("system", "custom"):      # 예전에 고른 합성음(차임·벨·마림바·부드럽게)은 윈도우 소리로 바뀐다
                merged["soundType"] = "system"
            if not isinstance(merged.get("soundSystem"), str) or not merged.get("soundSystem") or len(merged["soundSystem"]) > 120:
                merged["soundSystem"] = "Windows Proximity Notification.wav"
            try:
                merged["soundVolume"] = max(10, min(200, int(round(float(merged.get("soundVolume", 80))))))
            except Exception:
                merged["soundVolume"] = 80
            merged["winNotifyIgnore"] = str(merged.get("winNotifyIgnore") or "")[:MAX_STRING]
            if merged.get("lang") not in LANGS:
                merged["lang"] = "ko"
            if merged.get("glassNotch") not in ("off", "controls", "full"):
                merged["glassNotch"] = "controls"
            if merged.get("mediaPriority") not in PRIORITIES:
                merged["mediaPriority"] = "auto"
            try:
                merged["budsLowPct"] = max(5, min(50, int(merged.get("budsLowPct", 20))))
            except Exception:
                merged["budsLowPct"] = 20
            try:
                merged["monitor"] = max(0, min(32, int(merged.get("monitor", PY_DEFAULTS["monitor"]))))
            except Exception:
                merged["monitor"] = PY_DEFAULTS["monitor"]
            try:
                merged["notchPos"] = max(-2, min(2, int(round(float(merged.get("notchPos", 0))))))
            except Exception:
                merged["notchPos"] = 0
            try:
                merged["uiScale"] = max(80, min(200, int(round(float(merged.get("uiScale", 100))))))
            except Exception:
                merged["uiScale"] = 100
            self._settings = merged

    def get(self, key, default=None):
        with self._lock:
            return self._settings.get(key, PY_DEFAULTS.get(key, default))

    def snapshot(self):
        with self._lock:
            return dict(self._settings)


# ---------------------------------------------------------------------- 윈도우 시작 프로그램
RUN_KEY = r"Software\Microsoft\Windows\CurrentVersion\Run"
RUN_NAME = "Dalu"
LNK_NAME = "Dalu.lnk"


def startup_folder():
    return os.path.join(os.environ.get("APPDATA", ""), "Microsoft", "Windows", "Start Menu", "Programs", "Startup")


def launch_command(script_path):
    """콘솔 창이 안 뜨도록 pythonw 로 실행하는 명령."""
    exe = sys.executable
    base = os.path.basename(exe).lower()
    if base == "python.exe":
        cand = os.path.join(os.path.dirname(exe), "pythonw.exe")
        if os.path.exists(cand):
            exe = cand
    return f'"{exe}" "{script_path}"'


APPROVED_KEY = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"


def _approved_key(run_key, approved_key):
    """작업 관리자 '시작 앱'이 켜고 끈 상태를 적는 키. 시험용 run_key 를 쓰면 진짜 키는 건드리지 않는다."""
    return approved_key or (APPROVED_KEY if run_key == RUN_KEY else run_key + "\\Approved")


def _turned_off_in_windows(approved_key):
    """작업 관리자나 설정 > 앱 > 시작에서 끄면 Run 값은 그대로 두고 여기의 첫 바이트만 홀수가 된다."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, approved_key) as k:
            value = winreg.QueryValueEx(k, RUN_NAME)[0]
        return bool(value) and bool(value[0] & 1)
    except Exception:
        return False


def autostart_enabled(run_key=RUN_KEY, startup_dir=None, approved_key=None):
    """로그인 때 실제로 실행되는가 (레지스트리 Run 항목 — 윈도우에서 끄지 않은 것 — 또는 시작프로그램 폴더의 바로가기). 인자는 테스트용."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, run_key) as k:
            try:
                winreg.QueryValueEx(k, RUN_NAME)
                if not _turned_off_in_windows(_approved_key(run_key, approved_key)):
                    return True
            except FileNotFoundError:
                pass
    except Exception:
        pass
    try:
        return os.path.exists(os.path.join(startup_dir or startup_folder(), LNK_NAME))
    except Exception:
        return False


def set_autostart(enabled, script_path, run_key=RUN_KEY, startup_dir=None, approved_key=None):
    """켜기: Run 키에 등록하고 시작프로그램 폴더의 바로가기는 지워 중복 실행을 막는다. 끄기: 둘 다 지운다. 성공 여부를 돌려준다."""
    try:
        import winreg
        lnks = [os.path.join(startup_dir or startup_folder(), LNK_NAME)]
        with winreg.CreateKey(winreg.HKEY_CURRENT_USER, run_key) as k:
            if enabled:
                winreg.SetValueEx(k, RUN_NAME, 0, winreg.REG_SZ, launch_command(script_path))
            else:
                try:
                    winreg.DeleteValue(k, RUN_NAME)
                except FileNotFoundError:
                    pass
        if enabled:          # 윈도우에서 꺼 둔 표시가 있으면 지운다(안 지우면 Run 값을 다시 써도 실행되지 않는다)
            try:
                with winreg.OpenKey(winreg.HKEY_CURRENT_USER, _approved_key(run_key, approved_key), 0, winreg.KEY_SET_VALUE) as k:
                    winreg.DeleteValue(k, RUN_NAME)
            except FileNotFoundError:
                pass
        for lnk in lnks:
            if os.path.exists(lnk):
                os.remove(lnk)
        return True
    except Exception:
        return False


# ---------------------------------------------------------------- 데이터 파일(data.json) 읽기·쓰기
# 한 번 못 읽었다고 빈 값 위에 저장하면 할 일·물 기록·선반이 모두 사라진다. 그래서:
#  - 쓸 때마다 직전의 정상 파일을 .bak 으로 남긴다.
#  - 내용이 깨졌으면 그 파일을 .damaged-날짜 로 옮겨 두고 .bak 으로 되살린다.
#  - 지금 못 읽으면(다른 프로그램이 잡고 있음) 덮어쓰지 않는다.
DATA_READ_TRIES = 8
DATA_READ_WAIT = 0.15
_data_fix_lock = threading.Lock()
_data_local = threading.local()          # 이 스레드가 방금 읽은 것이 믿을 수 없었는가(다른 스레드의 읽기가 바꾸지 않게 스레드마다 따로)


def data_unread():
    """이 스레드의 마지막 읽기가 '지금 못 읽음'이었는가. 그 값 위에 저장하면 안 된다."""
    return getattr(_data_local, "unread", False)


def set_data_unread(flag):
    _data_local.unread = bool(flag)


def _read_object(path, max_bytes, tries=DATA_READ_TRIES):
    """파일이 없으면 FileNotFoundError, 지금 못 읽으면 OSError, 내용이 깨졌으면 ValueError."""
    for i in range(tries):
        try:
            if os.path.getsize(path) > max_bytes:
                raise ValueError("too large")
            with open(path, encoding="utf-8-sig") as f:          # 메모장 등으로 저장해 BOM 이 붙어도 읽는다
                data = json.load(f)
            break
        except FileNotFoundError:
            raise
        except RecursionError:
            raise ValueError("nested too deeply")
        except OSError:
            if i == tries - 1:
                raise
            time.sleep(DATA_READ_WAIT)
    if not isinstance(data, dict):
        raise ValueError("not an object")
    return data


def _read_backup(path, max_bytes):
    try:
        return _read_object(path + ".bak", max_bytes, tries=2)
    except (OSError, ValueError):
        return None


def read_data(path, max_bytes, log=lambda s: None):
    """-> (data, state). state: "ok" | "missing"(처음) | "restored"(깨져서 백업으로 되살림) | "reset"(깨졌고 백업 없음)
    | "busy"(지금 못 읽음, data 는 백업) | "locked"(지금 못 읽고 백업도 없음). "busy"·"locked" 일 때는 덮어쓰면 안 된다."""
    data, state = _read_data(path, max_bytes, log)
    set_data_unread(state in ("busy", "locked"))
    return data, state


def _read_data(path, max_bytes, log):
    try:
        return _read_object(path, max_bytes), "ok"
    except FileNotFoundError:
        with _data_fix_lock:          # 다른 스레드가 깨진 파일을 치우고 백업으로 되살리는 중일 수 있다: 끝난 뒤에 다시 본다
            if not os.path.exists(path):
                return None, "missing"
        return _read_data(path, max_bytes, log)
    except OSError as e:
        log(f"data file cannot be read right now: {type(e).__name__}")
    except ValueError:
        with _data_fix_lock:
            try:
                return _read_object(path, max_bytes), "ok"          # 다른 스레드가 벌써 고쳤다
            except FileNotFoundError:
                pass
            except OSError:
                bak = _read_backup(path, max_bytes)
                return bak, "busy" if bak is not None else "locked"
            except ValueError as e:
                aside = path + ".damaged-" + time.strftime("%Y%m%d-%H%M%S")
                try:
                    os.replace(path, aside)
                except OSError:
                    bak = _read_backup(path, max_bytes)
                    return bak, "busy" if bak is not None else "locked"
                log(f"data file was damaged ({e}); kept as {os.path.basename(aside)}")
            bak = _read_backup(path, max_bytes)
            if bak is None:
                return None, "reset"
            try:
                shutil.copyfile(path + ".bak", path)
                log("data file restored from the backup")
            except OSError as e:
                log(f"data restore failed: {type(e).__name__}")
            return bak, "restored"
    bak = _read_backup(path, max_bytes)
    return bak, "busy" if bak is not None else "locked"


def write_data(path, raw, max_bytes):
    """직전의 정상 파일을 .bak 으로 남기고, 임시 파일에 쓴 뒤 바꿔치기한다(쓰는 도중 꺼져도 깨지지 않게)."""
    try:
        _read_object(path, max_bytes, tries=1)
        shutil.copyfile(path, path + ".bak.tmp")
        os.replace(path + ".bak.tmp", path + ".bak")
    except (OSError, ValueError):
        pass
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(raw)
        f.flush()
        os.fsync(f.fileno())          # 전원이 나가도 빈 파일이 남지 않게 디스크에 내린 뒤 바꾼다
    os.replace(tmp, path)
