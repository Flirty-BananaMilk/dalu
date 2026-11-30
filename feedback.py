# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
# Copyright (c) 2026 Flirty_BananaMilk — 상업적 이용 금지, 자세한 내용은 LICENSE
"""버그·제안 보내기 (설정 › 정보). 사용자가 '보내기'를 눌렀을 때만 한 번 보낸다.

보내는 것: 종류(버그/제안), 사용자가 쓴 글, 사용자가 적은 연락처(선택), Dalu 버전, Windows 버전, 화면 언어. 그 밖의 파일·기록·화면은 보내지 않는다.
받는 곳: 만든 사람의 접수 서버(Cloudflare Worker) 한 곳. 서버가 만든 사람의 비공개 Discord 채널로 전달한다.
"""
import json
import os
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request

URL = "https://dalu-feedback.dalu-link-relay.workers.dev/report"
ISSUES_URL = "https://github.com/Flirty-BananaMilk/dalu/issues/new/choose"
MIN_TEXT, MAX_TEXT, MAX_CONTACT = 5, 2000, 120
COOLDOWN = 30.0
_lock = threading.Lock()
_last = [0.0]


def windows_version():
    """'Windows 11 26300.9974' 모양. 컴퓨터·사용자 이름은 들어가지 않는다."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"SOFTWARE\Microsoft\Windows NT\CurrentVersion", 0, winreg.KEY_READ | winreg.KEY_WOW64_64KEY) as k:
            def val(name):
                try:
                    return winreg.QueryValueEx(k, name)[0]
                except OSError:
                    return ""
            build = str(val("CurrentBuildNumber"))
            name = "Windows 11" if build.isdigit() and int(build) >= 22000 else "Windows 10"
            ubr = val("UBR")
            return f"{name} {build}{'.' + str(ubr) if ubr != '' else ''}".strip()
    except Exception:
        return "Windows" if sys.platform == "win32" else sys.platform


def _target():
    """보낼 주소. 시험할 때만 DALU_FEEDBACK_URL 로 이 컴퓨터(127.0.0.1)의 가짜 서버를 쓸 수 있다."""
    test = os.environ.get("DALU_FEEDBACK_URL", "")
    if test:
        u = urllib.parse.urlsplit(test)
        if u.scheme == "http" and u.hostname == "127.0.0.1":
            return test
    return URL


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None          # 다른 주소로 넘기면 따라가지 않는다


def send(kind, text, contact, version, lang, opener=None, now=time.monotonic):
    """한 건 보낸다. 반환 {"ok": bool, "error": "" | bad_text | wait | too_many | not_ready | network}."""
    if kind not in ("bug", "idea"):
        kind = "bug"
    text = str(text or "").replace("\r\n", "\n").strip()
    contact = " ".join(str(contact or "").split())[:MAX_CONTACT]
    if not MIN_TEXT <= len(text) <= MAX_TEXT:
        return {"ok": False, "error": "bad_text"}
    with _lock:
        if _last[0] and now() - _last[0] < COOLDOWN:
            return {"ok": False, "error": "wait"}
        body = json.dumps({"kind": kind, "text": text, "contact": contact, "version": version, "os": windows_version(),
                           "lang": lang if lang in ("ko", "en", "zh", "ja") else "", "source": "app"}, ensure_ascii=False).encode("utf-8")
        if len(body) > 8000:
            return {"ok": False, "error": "bad_text"}
        req = urllib.request.Request(_target(), data=body, method="POST", headers={"Content-Type": "application/json", "User-Agent": f"Dalu/{version}"})
        try:
            op = opener or urllib.request.build_opener(_NoRedirect()).open
            with op(req, timeout=12) as r:
                res = json.loads(r.read(4096).decode("utf-8"))
            if res.get("ok") is True:
                _last[0] = now()
                return {"ok": True, "error": ""}
            return {"ok": False, "error": "network"}
        except urllib.error.HTTPError as e:
            return {"ok": False, "error": "too_many" if e.code == 429 else "not_ready" if e.code in (404, 503) else "bad_text" if e.code in (400, 413) else "network"}
        except Exception:
            return {"ok": False, "error": "network"}
