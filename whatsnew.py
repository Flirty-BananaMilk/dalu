# SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
"""업데이트한 뒤에 보여 주는 '새로운 기능'.

버전을 올릴 때마다 NOTES 에 그 버전의 요약을 4개 언어로 쓴다(빠지면 installer/build_release.py 가 빌드를 멈춘다).
처음 설치한 사람에게는 띄우지 않는다. 설정 파일이 이미 있던 PC 에서 처음 보는 버전이면 '업데이트했다'고 본다
(1.2.0 까지는 본 버전을 기록하지 않았다). 본 기록은 이 PC 의 작은 파일 하나에만 남기고 어디로도 보내지 않는다.
"""
import json
import os

LANGS = ("ko", "en", "zh", "ja")
CHANGELOG_URL = "https://github.com/Flirty-BananaMilk/dalu/blob/main/CHANGELOG.md"

NOTES = {
    "1.3.0": {
        "ko": [
            "앱이 마이크·카메라를 쓰면 노치에 점이 떠요. 펼치면 마이크를 음소거할 수 있어요.",
            "화상 회의 3분 전에 ‘참가’ 버튼이 떠요.",
            "시스템 탭에서 볼륨을 길게 누르면 앱별 볼륨, 밝기를 길게 누르면 화면 설정이 열려요.",
            "폰 소리를 PC 스피커로 들어요. (설정 › Dalu Link › 소리)",
        ],
        "en": [
            "A dot shows while an app uses the microphone or camera. Open the notch to mute.",
            "A Join button appears 3 minutes before video meetings.",
            "On the system tab, hold the volume slider for per-app volume, or brightness for screen switches.",
            "Hear your phone on this PC's speakers (Settings › Dalu Link › Sound).",
        ],
        "zh": [
            "应用使用麦克风或摄像头时，刘海上显示圆点，展开即可静音。",
            "视频会议开始前 3 分钟显示“加入”按钮。",
            "在系统页长按音量可调节各应用音量，长按亮度可打开屏幕设置。",
            "用电脑扬声器听手机的声音（设置 › Dalu Link › 声音）。",
        ],
        "ja": [
            "アプリがマイクやカメラを使うとノッチに点が出ます。開くとミュートできます。",
            "ビデオ会議の3分前に「参加」ボタンが出ます。",
            "システムタブで音量を長押しするとアプリ別の音量、明るさを長押しすると画面設定が開きます。",
            "スマホの音をPCのスピーカーで聴けます（設定 › Dalu Link › サウンド）。",
        ],
    },
    "1.2.3": {
        "ko": [
            "‘PC로 통화’에 블루투스 페어링 방법을 안내해요. (설정 › Dalu Link › 전화: 단계별 안내와 ‘윈도우 블루투스 설정’ 열기 단추)",
            "폰을 나중에 페어링해도 스위치를 껐다 켜지 않고 저절로 연결돼요.",
            "‘노치 가로 위치’ 그림에서 누른 자리가 아니라 옆 자리가 골라지던 문제를 고쳤어요.",
        ],
        "en": [
            "“Calls on this PC” now explains how to pair your phone over Bluetooth (Settings › Dalu Link › Calls: step-by-step help and a button that opens Windows Bluetooth settings).",
            "If you pair the phone after turning the feature on, it now connects by itself — no need to switch it off and on.",
            "Fixed the “Notch position” picture picking a neighbouring slot instead of the one you clicked.",
        ],
        "zh": [
            "“在电脑上通话”现在会说明如何通过蓝牙配对手机（设置 › Dalu Link › 通话：分步说明，以及打开 Windows 蓝牙设置的按钮）。",
            "先开启功能、之后再配对手机时，现在会自动连接，无需关闭再打开开关。",
            "修复了“刘海水平位置”示意图中点击后选到相邻位置的问题。",
        ],
        "ja": [
            "「PCで通話」に Bluetooth でスマホをペアリングする手順を追加しました（設定 › Dalu Link › 通話：手順の案内と、Windows の Bluetooth 設定を開くボタン）。",
            "機能をオンにしたあとでスマホをペアリングしても、スイッチを入れ直さずに自動で接続されます。",
            "「ノッチの横位置」の図で、クリックした位置ではなく隣の位置が選ばれる問題を修正しました。",
        ],
    },
    "1.2.2": {
        "ko": [
            "노치 위쪽 모서리에 생기던 가는 흰 선을 없앴어요. (화면 배율이 125%·150% 같을 때 보였어요.)",
            "보조 노치가 나올 때 물줄기가 노치의 둥근 모서리 옆에서 잘려 보이던 작은 턱을 고쳤어요.",
        ],
        "en": [
            "Fixed a thin light line that could appear at the top corners of the notch (on screen scales such as 125% or 150%).",
            "Fixed a small step where the stream to a satellite pill leaves the notch's rounded corner.",
        ],
        "zh": [
            "修复了刘海顶部边角偶尔出现的细白线（在 125%、150% 等屏幕缩放下可见）。",
            "修复了副刘海弹出时，水流连接处在刘海圆角旁出现小台阶的问题。",
        ],
        "ja": [
            "ノッチの上の角に出ることがあった細い白い線を直しました（画面の拡大率が 125%・150% などのときに見えました）。",
            "サブノッチが出るとき、水の筋がノッチの丸い角のそばで切れて見えた小さな段差を直しました。",
        ],
    },
    "1.2.1": {
        "ko": [
            "리퀴드 글래스를 켜도 스크린샷·녹화·화면 공유에 노치가 보여요. 알림 내용도 함께 보이니, 원치 않으면 설정 › 모양에서 ‘가리기’를 고르세요. (윈도우 버전에 따라 다를 수 있어요)",
            "창을 최대화하면 슬림 노치로 줄이기: 설정 › 일반에서 켜세요.",
            "글래스 움직임을 60fps·30fps 중에서 고를 수 있고, 설정 창이 CPU를 훨씬 덜 써요.",
            "설정 › 정보에서 버그와 제안을 바로 보낼 수 있어요.",
            "늦게 준비되는 가사는 준비되는 대로 보여 줘요. 4개 언어의 어색한 줄바꿈도 다듬었어요.",
            "폰 앱 Dalu Link 0.4.7: 앱 안에서 언어를 고를 수 있어요.",
        ],
        "en": [
            "With Liquid Glass on, the notch now appears in screenshots, recordings and screen sharing. Notification text shows too; choose “Hidden” under Settings › Appearance if you prefer. (May vary by Windows version.)",
            "Slim notch over maximized windows: turn it on under Settings › General.",
            "Pick 60 fps or 30 fps for the glass, and the settings window uses far less CPU.",
            "Send bug reports and ideas from Settings › About.",
            "Lyrics that are prepared late appear as soon as they are ready, and awkward line breaks are fixed in all four languages.",
            "Phone app Dalu Link 0.4.7: choose the language inside the app.",
        ],
        "zh": [
            "开启液态玻璃时，刘海现在也会出现在截图、录屏和屏幕共享中。通知内容同样可见；如不希望显示，请在 设置 › 外观 中选择“隐藏”。（可能因 Windows 版本而异）",
            "窗口最大化时缩为纤细刘海：在 设置 › 常规 中开启。",
            "玻璃动画可选 60fps 或 30fps，设置窗口占用的 CPU 大幅减少。",
            "可在 设置 › 关于 中直接发送问题和建议。",
            "准备较慢的歌词一就绪就会显示，并修正了四种语言中别扭的换行。",
            "手机应用 Dalu Link 0.4.7：可在应用内选择语言。",
        ],
        "ja": [
            "リキッドグラスをオンにしていても、ノッチがスクリーンショット・録画・画面共有に映るようになりました。通知の内容も映るので、避けたい場合は 設定 › 外観 で「隠す」を選んでください。（Windows のバージョンにより異なる場合があります）",
            "ウィンドウを最大化するとスリムノッチに：設定 › 一般 でオンにできます。",
            "ガラスの動きは 60fps と 30fps から選べます。設定ウィンドウの CPU 使用量も大きく減りました。",
            "設定 › このアプリについて から不具合や提案を送れます。",
            "準備に時間がかかる歌詞は準備ができ次第表示します。4 言語の不自然な改行も直しました。",
            "スマホアプリ Dalu Link 0.4.7：アプリ内で言語を選べます。",
        ],
    },
}


def notes_for(version):
    """그 버전의 4개 언어 요약. 하나라도 비어 있으면 없는 것으로 본다."""
    n = NOTES.get(version)
    if not n or not all(n.get(lang) and all(isinstance(x, str) and x.strip() for x in n[lang]) for lang in LANGS):
        return None
    return {lang: list(n[lang]) for lang in LANGS}


def _parse(v):
    try:
        return tuple(int(x) for x in str(v).split("."))
    except ValueError:
        return None


class WhatsNew:
    """announce(): 처음 보는 새 버전이면 한 번만 True. 목록은 설정 › 정보에서 언제든 본다."""

    def __init__(self, state_path, version, existing_install, log=None):
        self._path = state_path
        self._log = log or (lambda m: None)
        self.version = version
        self.notes = notes_for(version)
        old = self._read()
        if old is None:                       # 기록이 없다: 쓰던 PC 면 업데이트, 아니면 새로 설치
            due = bool(existing_install)
        elif old["version"] == version:
            due = not old["announced"]
        else:                                 # 버전이 바뀌었다. 낮춘 경우(다시 옛 버전)에는 알리지 않는다
            a, b = _parse(version), _parse(old["version"])
            due = bool(a and b and a > b)
        self._st = {"version": version, "announced": not (due and self.notes)}
        if old != self._st:
            self._save()

    def _read(self):
        try:
            with open(self._path, encoding="utf-8-sig") as f:
                d = json.load(f)
            return {"version": str(d["version"]), "announced": bool(d["announced"])}
        except (OSError, ValueError, KeyError, TypeError):
            return None

    def _save(self):
        try:
            os.makedirs(os.path.dirname(self._path) or ".", exist_ok=True)
            tmp = self._path + ".tmp"
            with open(tmp, "w", encoding="utf-8") as f:
                json.dump(self._st, f)
            os.replace(tmp, self._path)
        except OSError as e:
            self._log(f"whatsnew: could not save ({type(e).__name__})")

    def announce(self):
        if self._st["announced"]:
            return False
        self._st["announced"] = True
        self._save()
        return True

    def get(self):
        return {"version": self.version, "notes": self.notes}
