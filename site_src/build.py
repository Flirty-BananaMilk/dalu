"""Dalu 웹사이트 만들기: site_src/ (문구, 스타일, 스크립트) -> docs/ (GitHub Pages 에 올라가는 정적 파일)

    python site_src/build.py

- 4개 언어 페이지(docs/ko, en, zh, ja)는 같은 틀에 strings.json 의 문구를 넣어 만든다.
- 모든 문구가 HTML 안에 그대로 들어 있어서 JavaScript 가 꺼져 있어도 내용이 보인다.
- 스크롤 연동 장면(고정 무대)의 구간은 아래 T 의 트랙 높이(svh)에서 계산해 CSS 로 쓴다.
- 앱 화면 이미지는 환경변수로 원본을 가리키면 webp 로 변환한다(APP_SHOTS = 정지 화면 PNG 폴더, SETTINGS_SHOTS = 설정 창 PNG 폴더).
"""
import json
import os
import re
import shutil
import sys
from html import escape
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "site_src"
OUT = ROOT / "docs"
ASSETS = OUT / "assets"
LANGS = ["ko", "en", "zh", "ja"]
BASE = "https://flirty-bananamilk.github.io/dalu/"
ITCH = "https://flirty-bananamilk.itch.io/dalu"
GH = "https://github.com/Flirty-BananaMilk/dalu"
S = json.loads((SRC / "strings.json").read_text(encoding="utf-8"))
ICONS = json.loads((SRC / "icons.json").read_text(encoding="utf-8"))      # 앱의 아이콘 세트에서 가져온 경로(탭 아이콘 설명용)
SCENES = ["music", "pomo", "shelf", "agenda", "buds"]
LYRICS = ["Streetlights bloom along the river.", "Every window hums a quiet tune.", "Carry me past the midnight bridges."]
# 장면별 트랙 높이(svh). 무대는 그 안에서 위에 고정된다.
T = {"hero": 320, "ph": 520, "lyr": 360, "ch": 560, "cp": 300, "gl": 330, "dk": 260}
HERO_FRAMES, DOCK_FRAMES = 44, 34
PHONE_SEQ = json.loads((SRC / "phone_seq.json").read_text(encoding="utf-8"))   # 폰 장면 프레임 수와 설명이 바뀌는 지점
PH_FROM, PH_TO = 0.04, 0.96          # 폰 장면에서 프레임이 흐르는 스크롤 구간
W3 = 3040          # 앱 화면 정지 이미지의 가장 큰 폭(레티나용)

STAMP = """/* Hallmark · shape: Pinned scenes, each driven by the scroll · genre: atmospheric · theme: custom · job: try · idea: "The page is the desktop: the real notch opens on a real wallpaper as you scroll." · vibe: "slate dusk, amber light, moving glass"
 * paper: oklch(15.5% 0.012 235) · accent: oklch(80% 0.13 78) · display: Funnel Display · body: Albert Sans · hero: a wallpaper stage where the notch opens frame by frame while the headline rises away · nav: one plain row above the first scene, wordmark left, languages and one action right · footer: ruled strip, wordmark, links, photo credits · imagery: screenshots (rendered from the app's own UI with sample data, 78 frames in two sequences), photographs 3 library · signature: the real notch unfolding with the scroll
 * axes: dark/geometric-sans/warm · posture: restrained · contrast: pass · fold: pass · v2.0.0 */
/* Hallmark · pre-emit critique: P4 H4 E4 S4 R3 V4 · weakest: R, five pinned scenes is a lot of choreography; kept because the user asked for Apple-style scroll scenes, and each scene has one idea */
/* Hallmark · waive 42 · nav is a wordmark left with languages and one action right, a plain row above the first scene · the languages are the nav's real content on a four-language page, so the common bar shape is the honest one */
/* Hallmark · dismissed 23 · the giant 9 beside the equalizer is the page's one graphic numeral, a real count of bands, set once in the accent */
/* Hallmark · answered F8 · the user asked for Apple-style scroll scenes, so several pinned scenes share one rule: a tall track, a sticky stage, the scroll as the timeline */
"""


# ---------------------------------------------------------------- 스크롤 구간 계산
def pin(t, v=100.0):
    """트랙 높이 t(svh), 화면 v(svh) 일 때 무대가 고정되는 구간을 cover 타임라인 %로."""
    return v / (t + v) * 100, t / (t + v) * 100


def pc(scene, f):
    a, b = pin(T[scene])
    return a + (b - a) * f


def rng(scene, f0, f1):
    return f"cover {pc(scene, f0):.2f}% cover {pc(scene, f1):.2f}%"


def crossfade(scene, name, sels, bounds, h, move=True, minop=0.0):
    """sels[i] 가 bounds 의 지점에서 차례로 바뀐다. 앞 것은 사라지고 다음 것이 나타난다(겹치는 구간 2h)."""
    css, n = [], len(sels)
    for i, sel in enumerate(sels):
        cs = 0.0 if i == 0 else pc(scene, bounds[i - 1] - h)
        ce = 100.0 if i == n - 1 else pc(scene, bounds[i] + h)
        span = ce - cs
        pts = []
        tf_in, tf_out = ("translateY(2.5svh)", "translateY(-2.5svh)") if move else ("none", "none")
        if i > 0:
            a1 = pc(scene, bounds[i - 1] + h)
            pts.append((0.0, minop, tf_in))
            pts.append(((a1 - cs) / span * 100, 1, "none"))
        else:
            pts.append((0.0, 1, "none"))
        if i < n - 1:
            b0 = pc(scene, bounds[i] - h)
            pts.append(((b0 - cs) / span * 100, 1, "none"))
            pts.append((100.0, minop, tf_out))
        else:
            pts.append((100.0, 1, "none"))
        kf = f"{name}-{i}"
        body = " ".join(f"{p:.2f}% {{ opacity: {o}; transform: {tf}; }}" for p, o, tf in pts)
        css.append(f"@keyframes {kf} {{ {body} }}")
        css.append(f"{sel} {{ animation: {kf} linear both; animation-timeline: --{scene}; animation-range: cover {cs:.2f}% cover {ce:.2f}%; }}")
    return "\n    ".join(css)


def legend_css():
    """점 장면: 아이콘이 나타난 뒤(프레임 0.06~0.5) 작은 아이콘 설명이 차례로 나타난다."""
    out = ["@keyframes lg-in { from { opacity: 0; transform: translateY(1.6svh); } to { opacity: 1; transform: none; } }"]
    out.append(f".dock .legendbox {{ animation: lg-in linear both; animation-timeline: --dk; animation-range: {rng('dk', 0.42, 0.5)}; }}")
    out.append(f".dock .legend__t:first-of-type {{ animation: lg-in linear both; animation-timeline: --dk; animation-range: {rng('dk', 0.44, 0.52)}; }}")
    n = len(S["en"]["dk_items"]) - 2          # 구석의 두 아이콘을 뺀 탭 아이콘 수
    for j in range(n):
        f0 = 0.47 + j * (0.25 / max(1, n - 1))
        out.append(f".dock .legend:nth-of-type(1) li:nth-child({j + 1}) {{ animation: lg-in linear both; animation-timeline: --dk; animation-range: {rng('dk', f0, f0 + 0.08)}; }}")
    out.append(f".dock .legend__t:nth-of-type(2) {{ animation: lg-in linear both; animation-timeline: --dk; animation-range: {rng('dk', 0.78, 0.84)}; }}")
    for j in range(2):
        f0 = 0.80 + j * 0.03
        out.append(f".dock .legend:nth-of-type(2) li:nth-child({j + 1}) {{ animation: lg-in linear both; animation-timeline: --dk; animation-range: {rng('dk', f0, f0 + 0.08)}; }}")
    return "\n    ".join(out)


def phone_css():
    """폰 장면: 프레임이 흐르는 동안 답장, 전화, 사진 설명이 차례로 바뀐다."""
    caps = [f".phone .phone__cap:nth-child({i + 1})" for i in range(3)]
    bounds = [PH_FROM + (PH_TO - PH_FROM) * m for m in PHONE_SEQ["marks"]]
    return crossfade("ph", "kf-ph", caps, bounds, 0.03)


def scene_css():
    words = sum(len(l.split()) for l in LYRICS)
    word_rules = []
    for j in range(words):
        f0 = 0.10 + 0.66 * j / words
        f1 = min(f0 + 0.66 / words * 1.7, 0.95)
        word_rules.append(f".lyrics .words span:nth-of-type({j + 1}) {{ animation-range: {rng('lyr', f0, f1)}; }}")
    pages = [f".chapter .pg:nth-child({i + 1})" for i in range(5)]
    rails = [f".chapter .rail li:nth-child({i + 1})" for i in range(5)]
    bounds = [(i + 1) / 5 for i in range(4)]
    gl_names = [f".glass .glass__names p:nth-child({i + 1})" for i in range(3)]
    gb = [0.36, 0.70]
    gl_imgs = "\n    ".join(
        f"@keyframes gl-img-{k} {{ from {{ opacity: 0; }} to {{ opacity: 1; }} }}\n    .glass .glass__stack img[data-wp=\"{w}\"] {{ animation: gl-img-{k} linear both; animation-timeline: --gl; animation-range: {rng('gl', gb[k - 1] - 0.07, gb[k - 1] + 0.07)}; }}"
        for k, w in ((1, "b"), (2, "c")))

    def track(s, sel):
        return f"{sel}.track {{ height: {T[s]}svh; view-timeline: --{s} block; }}"

    word_block = "\n    ".join(word_rules)
    pg_block = crossfade('ch', 'kf-pg', pages, bounds, 0.04)
    rail_block = crossfade('ch', 'kf-rail', rails, bounds, 0.04, move=False, minop=0.38)
    gl_block = crossfade('gl', 'kf-gl', gl_names, gb, 0.05)
    return f"""
/* ---- scroll scenes: only where scroll timelines exist and motion is welcome; everywhere else every scene is an ordinary block in its final state ---- */
@supports (animation-timeline: view()) {{
  @media (prefers-reduced-motion: no-preference) {{
    .seq__still {{ display: none; }}
    .seq__first {{ display: block; }}
    @keyframes fx-out {{ from {{ opacity: 1; transform: none; visibility: visible; }} to {{ opacity: 0; transform: translateY(-5svh); visibility: hidden; }} }}
    @keyframes fx-in {{ from {{ opacity: 0; transform: translateY(5svh); }} to {{ opacity: 1; transform: none; }} }}
    @keyframes fx-zoom {{ from {{ transform: scale(1); }} to {{ transform: scale(1.1); }} }}
    @keyframes word-on {{ from {{ opacity: 0.16; }} to {{ opacity: 1; }} }}
    .hero .stage, .phone .stage, .lyrics .stage, .chapter .stage, .compare .stage, .glass .stage, .dock .stage {{ position: sticky; top: var(--banner-height, 0px); height: 100svh; min-height: 0; }}
    {track('hero', '.hero')}
    .hero .bg {{ animation: fx-zoom linear both; animation-timeline: --hero; animation-range: cover 0% cover 100%; }}
    .hero__a {{ animation: fx-out linear both; animation-timeline: --hero; animation-range: {rng('hero', 0.36, 0.56)}; }}
    .hero__b {{ display: block; opacity: 0; animation: fx-in linear both; animation-timeline: --hero; animation-range: {rng('hero', 0.60, 0.80)}; }}

    {track('ph', '.phone')}
    .phone .stage {{ display: block; padding: 0; }}
    .phone .bg, .phone .scrim, .phone .seq {{ display: block; }}
    .phone .bg {{ animation: fx-zoom linear both; animation-timeline: --ph; animation-range: cover 0% cover 100%; }}
    .phone__a {{ position: absolute; inset: auto 0 var(--space-2xl) 0; z-index: 3; grid-template-columns: minmax(0, 6fr) minmax(0, 6fr); align-items: end; }}
    .phone__caps {{ display: grid; }}
    .phone__static {{ display: none; }}
    {phone_css()}

    {track('lyr', '.lyrics')}
    .lyrics .words span {{ animation: word-on linear both; animation-timeline: --lyr; }}
    {word_block}
    .lyrics__cap {{ opacity: 0; animation: fx-in linear both; animation-timeline: --lyr; animation-range: {rng('lyr', 0.80, 0.94)}; }}

    {track('ch', '.chapter')}
    .chapter .stage {{ display: grid; grid-template-rows: auto minmax(0, 1fr); gap: var(--space-lg); padding-block: var(--space-lg); }}
    .chapter__head {{ margin-bottom: 0; }}
    .chapter .pages {{ grid-template: minmax(0, 1fr) / minmax(0, 1fr); gap: 0; min-height: 0; }}
    .chapter .pg {{ grid-area: 1 / 1; grid-template-rows: minmax(0, 1fr) auto; min-height: 0; }}
    .chapter .pg figure {{ min-height: 0; display: grid; align-items: center; }}
    .chapter .pg img {{ height: auto; max-height: 100%; min-height: 0; }}
    {pg_block}
    {rail_block}

    {track('cp', '.compare')}
    .compare .stage {{ display: grid; grid-template-rows: auto minmax(0, 1fr); gap: var(--space-lg); padding-block: var(--space-lg); }}
    .compare .wipe {{ position: relative; display: grid; align-self: center; min-height: 0; gap: 0; }}
    .compare .wipe figure {{ grid-area: 1 / 1; position: relative; }}
    .compare .wipe figcaption {{ position: absolute; bottom: var(--space-md); margin: 0; padding: var(--space-xs) var(--space-md); border-radius: var(--radius-pill); background: color-mix(in oklab, var(--color-paper) 78%, transparent); color: var(--color-ink); }}
    .compare .wipe__a figcaption {{ left: var(--space-md); }}
    .compare .wipe__b figcaption {{ right: var(--space-md); }}
    @keyframes wipe-clip {{ from {{ clip-path: inset(0 0 0 100%); }} to {{ clip-path: inset(0 0 0 0%); }} }}
    @keyframes wipe-bar {{ from {{ transform: translateX(100%); }} to {{ transform: none; }} }}
    .compare .wipe__b {{ animation: wipe-clip linear both; animation-timeline: --cp; animation-range: {rng('cp', 0.14, 0.86)}; }}
    .compare .wipe__bar {{ display: block; animation: wipe-bar linear both; animation-timeline: --cp; animation-range: {rng('cp', 0.14, 0.86)}; }}

    {track('gl', '.glass')}
    .glass .stage {{ grid-template-rows: auto minmax(0, 1fr) auto; padding-block: var(--space-lg); }}
    .glass fieldset {{ display: none; }}
    .glass .glass__stack {{ min-height: 0; }}
    .glass .glass__stack img {{ height: auto; max-height: 100%; align-self: center; opacity: 0; transition: none; }}
    .glass .glass__stack img:first-child {{ opacity: 1; }}
    .glass .glass__names {{ display: grid; }}
    {gl_imgs}
    {gl_block}

    {track('dk', '.dock')}
    {legend_css()}
    .dock .bg {{ animation: fx-zoom linear both; animation-timeline: --dk; animation-range: cover 0% cover 100%; }}
  }}
}}
"""


def build_css():
    tokens = (SRC / "tokens.css").read_text(encoding="utf-8")
    base = (SRC / "base.css").read_text(encoding="utf-8")
    site = (SRC / "site.css").read_text(encoding="utf-8")
    return STAMP + "\n" + tokens + "\n" + base + "\n" + site + scene_css()


# ---------------------------------------------------------------- HTML
def H(x):
    """제목: | 는 줄바꿈해도 되는 자리(<wbr>)"""
    return escape(x).replace("|", "<wbr>")


def img(name, lang, wp, alt, sizes, w1, w2, h2, eager=False, extra=""):
    base = f"../assets/{name}-{wp}-{lang}" if wp else f"../assets/{name}-{lang}"
    srcset = f"{base}-{w1}.webp {w1}w, {base}-{w2}.webp {w2}w, {base}-{W3}.webp {W3}w"
    load = 'fetchpriority="high"' if eager else 'loading="lazy" decoding="async"'
    return f'<img src="{base}-{w1}.webp" srcset="{srcset}" sizes="{sizes}" width="{w2}" height="{h2}" alt="{escape(alt)}" {load}{extra}>'


def wp_credits():
    return ('<a href="https://commons.wikimedia.org/wiki/File:Mountain_lake,_Mylgval_mountain_cirque_before_sunset,_Caucasus_Mountains.jpg">Vyacheslav Argenberg</a> (CC BY 4.0), '
            '<a href="https://commons.wikimedia.org/wiki/File:Herbert_Lake_beim_Icefields_Parkway.jpg">Florian Fuchs</a> (CC BY 3.0), '
            '<a href="https://commons.wikimedia.org/wiki/File:Pumori,_Nepal,_Asia.jpg">Vyacheslav Argenberg</a> (CC BY 4.0), Wikimedia Commons')


def icon_svg(name):
    return (f'<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" '
            f'stroke-linejoin="round" aria-hidden="true" focusable="false">{ICONS[name]}</svg>')


def legend_html(t):
    """점 장면의 작은 아이콘 설명: 탭 아이콘들 + 구석의 두 아이콘."""
    items = t["dk_items"]

    def lis(rows):
        return "".join(f'<li><span class="legend__ic">{icon_svg(i)}</span><span class="legend__tx"><b>{escape(n)}</b><small>{escape(d)}</small></span></li>' for i, n, d in rows)

    return (f'<div class="container dock__b"><div class="legendbox">'
            f'<p class="legend__t">{escape(t["dk_tabs_h"])}</p><ul class="legend" role="list">{lis(items[:-2])}</ul>'
            f'<p class="legend__t">{escape(t["dk_corner_h"])}</p><ul class="legend legend--2" role="list">{lis(items[-2:])}</ul>'
            f'</div></div>')


def pos_html(t):
    """노치 위치·슬림·게임 숨김을 직접 눌러 보는 작은 시연(스크립트 없이 CSS :has 로 움직인다)."""
    ids = ["m2", "m1", "c0", "p1", "p2"]
    chips = "".join(f'<label class="chip"><input type="radio" name="pos" id="pos-{k}" value="{k}"{" checked" if k == "c0" else ""}>{escape(n)}</label>' for k, n in zip(ids, t["pos_names"]))
    cols = "".join(f"<span>{i + 1}</span>" for i in range(5))
    return f"""<section class="container band pos" aria-labelledby="pos-h">
    <div class="pos__head"><h2 id="pos-h">{H(t["pos_h"])}</h2><p class="lead">{escape(t["pos_p"])}</p></div>
    <div class="pos__demo">
      <div class="pos__screen" role="img" aria-label="{escape(t["pos_alt"])}">
        <img src="../assets/wp-dusk.webp" width="1920" height="1276" alt="" loading="lazy" decoding="async">
        <div class="pos__cols" aria-hidden="true">{cols}</div>
        <i class="pos__notch" aria-hidden="true"></i><i class="pos__sat pos__sat--a" aria-hidden="true"></i><i class="pos__sat pos__sat--b" aria-hidden="true"></i>
        <p class="pos__game" aria-hidden="true">{escape(t["pos_game_tag"])}</p>
      </div>
      <div class="pos__ctl">
        <fieldset><legend>{escape(t["pos_legend"])}</legend>{chips}</fieldset>
        <div class="pos__opts">
          <div class="pos__opt"><label class="chip"><input type="checkbox" id="pos-slim">{escape(t["pos_slim"])}</label><p>{escape(t["pos_slim_p"])}</p></div>
          <div class="pos__opt"><label class="chip"><input type="checkbox" id="pos-game">{escape(t["pos_game"])}</label><p>{escape(t["pos_game_p"])}</p></div>
        </div>
      </div>
    </div>
  </section>"""


PHONE_SHOTS = ["phonereply", "phonecall", "phonephotos"]
NEW13_SHOTS = ["new13audio", "new13mic", "new13meet", "new13volume", "new13screen"]


def phone_seq_html(lang, alt):
    n, w, h = PHONE_SEQ["frames"], PHONE_SEQ["width"], PHONE_SEQ["height"]
    d, name = "../assets/seq", f"phone-{lang}"
    return (f'<div class="seq"><img class="seq__still" src="{d}/{name}-00.webp" width="{w}" height="{h}" alt="" loading="lazy" decoding="async">'
            f'<img class="seq__first" src="{d}/{name}-00.webp" width="{w}" height="{h}" alt="{escape(alt)}" loading="lazy" decoding="async">'
            f'<canvas data-seq="{name}" data-n="{n}" data-from="{PH_FROM}" data-to="{PH_TO}" data-src="{d}" width="{w}" height="{h}" role="img" aria-label="{escape(alt)}" hidden></canvas></div>')


def phone_html(t, lang):
    """폰 기능 구역: 알림 답장, 걸려 온 전화, 폰 사진. 화면 사진은 앱의 화면을 예시 데이터로 찍은 것."""
    rows = "".join(
        f'<li class="phone__row"><figure class="shot rise">{img(sc, lang, "dusk", c[2], "(min-width: 60rem) 820px, 100vw", 1140, 2280, 912)}</figure>'
        f'<div class="phone__text"><h3>{escape(c[0])}</h3><p>{escape(c[1])}</p></div></li>' for sc, c in zip(PHONE_SHOTS, t["ph_cards"]))
    caps = "".join(f'<li class="phone__cap"><h3>{escape(c[0])}</h3><p>{escape(c[1])}</p></li>' for c in t["ph_cards"])
    note = escape(t["ph_note"])
    return (f'<section class="track phone" aria-labelledby="ph-h"><div class="stage">'
            f'<img class="bg" src="../assets/wp-peak.webp" width="1920" height="1353" alt="" loading="lazy" decoding="async"><div class="scrim scrim--bottom"></div>'
            f'{phone_seq_html(lang, t["ph_cards"][0][2])}'
            f'<div class="container phone__a"><div class="phone__head"><h2 id="ph-h">{H(t["ph_h"])}</h2><p class="lead">{escape(t["ph_p"])}</p></div>'
            f'<div class="phone__side"><ol class="phone__caps">{caps}</ol><p class="note note--fine">{note}</p></div></div>'
            f'<div class="container phone__static"><ul class="phone__list" role="list">{rows}</ul><p class="note note--fine">{note}</p></div>'
            f'</div></section>')


def new13_html(t, lang):
    """1.3 새 기능: 그림 + 짧은 설명 다섯 장(첫 장은 넓게). 그림은 앱 화면을 예시 데이터로 찍은 것."""
    cards = "".join(
        f'<li class="new13__card{" new13__card--wide" if i == 0 else ""}"><figure class="shot">{img(sc, lang, "dusk", c[2], "(min-width: 60rem) 820px, 100vw", 1140, 2280, 912)}</figure>'
        f'<div><h3>{escape(c[0])}</h3><p>{escape(c[1])}</p></div></li>' for i, (sc, c) in enumerate(zip(NEW13_SHOTS, t["n13_cards"])))
    return (f'<section class="container band new13" aria-labelledby="n13-h"><div class="new13__head"><h2 id="n13-h">{H(t["n13_h"])}</h2><p class="lead">{escape(t["n13_p"])}</p></div>'
            f'<ul class="new13__grid" role="list">{cards}</ul></section>')


def seq(name, n, frm, to, alt):
    """프레임 묶음 자리. 스크립트가 없으면 마지막 프레임(펼친 모습)을, 스크롤 연출이 켜지면 첫 프레임부터 보여 준다."""
    d = "../assets/seq"
    return (f'<div class="seq"><img class="seq__still" src="{d}/{name}-{n - 1:02d}.webp" width="1800" height="720" alt="{escape(alt)}" fetchpriority="low">'
            f'<img class="seq__first" src="{d}/{name}-00.webp" width="1800" height="720" alt="{escape(alt)}">'
            f'<canvas data-seq="{name}" data-n="{n}" data-from="{frm}" data-to="{to}" data-src="{d}" width="1800" height="720" role="img" aria-label="{escape(alt)}" hidden></canvas></div>')


def page(lang):
    t = S[lang]
    h = t["htmllang"]
    alt_links = "\n".join(f'<link rel="alternate" hreflang="{S[l]["htmllang"]}" href="{BASE}{l}/">' for l in LANGS)
    alt_links += f'\n<link rel="alternate" hreflang="x-default" href="{BASE}en/">'
    cjk = {"ko": "Noto+Sans+KR", "zh": "Noto+Sans+SC", "ja": "Noto+Sans+JP"}.get(lang)
    fonts = "family=Funnel+Display:wght@600&family=Albert+Sans:wght@400;600" + (f"&family={cjk}:wght@400;600" if cjk else "")
    cur = ' aria-current="page"'
    nav_langs = "".join('<li><a href="../%s/" hreflang="%s" lang="%s"%s>%s</a></li>' % (l, S[l]["htmllang"], S[l]["htmllang"], cur if l == lang else "", escape(S[l]["name"])) for l in LANGS)
    mark = '<svg width="22" height="14" viewBox="0 0 22 14" aria-hidden="true" focusable="false"><path d="M0 0h22v6a8 8 0 0 1-8 8H8a8 8 0 0 1-8-8z" fill="currentColor"/></svg>'
    words = ""
    for li, line in enumerate(LYRICS):
        words += " ".join(f"<span>{escape(w)}</span>" for w in line.split())
        if li < len(LYRICS) - 1:
            words += "<br>"
    pages = "".join(
        f'<li class="pg" id="pg-{sc}"><figure class="shot">{img(sc, lang, "dusk", t["pages"][i]["alt"], "(min-width: 60rem) 1312px, 100vw", 1140, 2280, 900)}</figure>'
        f'<div class="pg__text"><h3>{H(t["pages"][i]["h"])}</h3><p>{escape(t["pages"][i]["p"])}</p></div></li>\n' for i, sc in enumerate(SCENES))
    rail = "".join(f'<li><a href="#pg-{SCENES[i]}" data-i="{i}">{escape(t["pages"][i]["name"])}</a></li>' for i in range(5))
    wps, keys = ["a", "b", "c"], ["dusk", "mist", "peak"]
    chips = "".join(f'<label class="chip"><input type="radio" name="wp" id="wp-{w}" value="{w}"{" checked" if i == 0 else ""}>{escape(t["wps"][i])}</label>' for i, w in enumerate(wps))
    gimgs = "".join(img("music", lang, k, t["glass_alt"] if i == 0 else "", "(min-width: 60rem) 1312px, 100vw", 1140, 2280, 900, extra=f' data-wp="{w}"') for i, (w, k) in enumerate(zip(wps, keys)))
    names = "".join(f"<p>{escape(n)}</p>" for n in t["wps"])
    rows = "".join(f"<div><dt>{escape(a)}</dt><dd>{escape(b)}</dd></div>" for a, b in t["rows"])
    foot_links = "".join(f'<li><a href="{u}">{escape(n)}</a></li>' for n, u in [
        (t["f_itch"], ITCH), (FEEDBACK[lang]["link"], "feedback.html"), ("GitHub", GH), (t["f_license"], GH + "/blob/main/LICENSE"), (t["f_privacy"], GH + "/blob/main/PRIVACY.md"), (t["f_trademark"], GH + "/blob/main/TRADEMARK.md")])
    dl, srcb = escape(t["dl"]), escape(t["src"])
    return f"""<!doctype html>
<html lang="{h}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{escape(t["title"])}</title>
<meta name="description" content="{escape(t["desc"])}">
<meta name="color-scheme" content="dark">
<link rel="canonical" href="{BASE}{lang}/">
<meta property="og:type" content="website"><meta property="og:site_name" content="Dalu">
<meta property="og:title" content="{escape(t["title"])}"><meta property="og:description" content="{escape(t["desc"])}">
<meta property="og:url" content="{BASE}{lang}/"><meta property="og:image" content="{BASE}assets/music-dusk-{lang}-1140.webp">
<meta name="twitter:card" content="summary_large_image">
{alt_links}
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 22 14'%3E%3Cpath d='M0 0h22v6a8 8 0 0 1-8 8H8a8 8 0 0 1-8-8z' fill='%23f1e7d4'/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{fonts}&display=swap">
<link rel="preload" as="image" href="../assets/wp-dusk.webp" fetchpriority="high">
<link rel="stylesheet" href="../assets/site.css">
<script src="../assets/site.js" defer></script>
</head>
<body>
<a class="skip" href="#main">{escape(t["skip"])}</a>
<header class="nav">
  <nav class="container nav__row" aria-label="Dalu">
    <div class="chip-bar"><a class="wordmark" href="./" aria-label="Dalu">{mark}<span>Dalu</span></a></div>
    <div class="chip-bar"><ul class="langs" aria-label="{escape(t["navlang"])}">{nav_langs}</ul><a class="btn btn--primary" href="{ITCH}">{dl}</a></div>
  </nav>
</header>
<main id="main">
  <section class="track hero" aria-labelledby="hero-h">
    <div class="stage">
      <img class="bg" src="../assets/wp-dusk.webp" width="1920" height="1276" alt="" fetchpriority="high">
      <div class="scrim scrim--bottom"></div><div class="scrim scrim--top"></div>
      {seq("hero", HERO_FRAMES, 0.03, 0.52, t["seq_alt"])}
      <div class="container hero__a"><h1 id="hero-h">{H(t["h1"])}</h1><div class="hero__side"><p class="lead">{escape(t["lead"])}</p><div class="actions"><a class="btn btn--primary" href="{ITCH}">{dl}</a><a class="btn btn--secondary" href="{GH}">{srcb}</a></div></div></div>
      <div class="container hero__b" aria-hidden="true"><p class="big">{H(t["hero_b"])}</p></div>
    </div>
  </section>

  {new13_html(t, lang)}

  {phone_html(t, lang)}

  <section class="track lyrics" aria-labelledby="lyr-h">
    <div class="stage">
      <img class="bg" src="../assets/wp-mist.webp" width="1920" height="1280" alt="" loading="lazy" decoding="async">
      <div class="scrim scrim--all"></div>
      <div class="container lyrics__in"><h2 id="lyr-h">{H(t["lyr_h"])}</h2><p class="words" lang="en">{words}</p><p class="lyrics__cap">{escape(t["lyr_cap"])}</p></div>
    </div>
  </section>

  <section class="track chapter" aria-labelledby="ch-h">
    <div class="stage container">
      <div class="chapter__head"><h2 id="ch-h">{H(t["ch_h"])}</h2><ul class="rail" aria-label="{escape(t["rail_label"])}">{rail}</ul></div>
      <ol class="pages">
{pages}      </ol>
    </div>
  </section>

  <section class="track compare" aria-labelledby="cp-h">
    <div class="stage container">
      <div class="compare__head"><h2 id="cp-h">{H(t["cp_h"])}</h2><p class="lead">{escape(t["cp_p"])}</p></div>
      <div class="wipe">
        <figure class="shot wipe__a">{img("glassoff", "en", "dusk", t["cp_alt_off"], "(min-width: 60rem) 1312px, 100vw", 1140, 2280, 900)}<figcaption>{escape(t["cp_off"])}</figcaption></figure>
        <figure class="shot wipe__b">{img("music", "en", "dusk", t["cp_alt_on"], "(min-width: 60rem) 1312px, 100vw", 1140, 2280, 900)}<figcaption>{escape(t["cp_on"])}</figcaption></figure>
        <span class="wipe__bar" aria-hidden="true"></span>
      </div>
    </div>
  </section>

  <section class="track glass" aria-labelledby="gl-h">
    <div class="stage container">
      <div class="glass__head"><h2 id="gl-h">{H(t["gl_h"])}</h2><p class="lead">{escape(t["gl_p"])}</p><fieldset><legend>{escape(t["glass_legend"])}</legend>{chips}</fieldset></div>
      <figure class="shot glass__stack">{gimgs}</figure>
      <div class="glass__names" aria-hidden="true">{names}</div>
    </div>
  </section>

  <section class="track dock" aria-labelledby="dk-h">
    <div class="stage">
      <img class="bg" src="../assets/wp-peak.webp" width="1920" height="1353" alt="" loading="lazy" decoding="async">
      <div class="scrim scrim--bottom"></div>
      {seq("dock", DOCK_FRAMES, 0.06, 0.5, t["dock_alt"])}
      <div class="container dock__a"><h2 id="dk-h">{H(t["dk_h"])}</h2><p class="lead">{escape(t["dk_p"])}</p></div>
      {legend_html(t)}
    </div>
  </section>

  {pos_html(t)}

  <section class="container band buds" aria-labelledby="bd-h">
    <div class="buds__row"><p class="num-big" aria-hidden="true">{escape(t["bd_num"])}</p><div class="buds__text"><h2 id="bd-h">{H(t["bd_h"])}</h2><p class="lead">{escape(t["bd_p"])}</p><p class="note note--fine">{escape(t["bd_note"])}</p></div></div>
    <figure class="shot shot--window rise"><img src="../assets/settings-buds_eq-{lang}-900.webp" srcset="../assets/settings-buds_eq-{lang}-900.webp 900w, ../assets/settings-buds_eq-{lang}-1600.webp 1600w, ../assets/settings-buds_eq-{lang}-2400.webp 2400w" sizes="(min-width: 60rem) 1120px, 100vw" width="1600" height="WIN_H" alt="{escape(t["buds_alt"])}" loading="lazy" decoding="async"></figure>
  </section>

  <section class="container band" aria-labelledby="st-h">
    <div class="settings__head"><h2 id="st-h">{H(t["st_h"])}</h2><p class="lead">{escape(t["st_p"])}</p></div>
    <figure class="shot shot--window rise"><img src="../assets/settings-look-{lang}-900.webp" srcset="../assets/settings-look-{lang}-900.webp 900w, ../assets/settings-look-{lang}-1600.webp 1600w, ../assets/settings-look-{lang}-2400.webp 2400w" sizes="(min-width: 60rem) 1120px, 100vw" width="1600" height="WIN_H" alt="{escape(t["set_alt"])}" loading="lazy" decoding="async"></figure>
  </section>

  <section class="container get" aria-labelledby="gt-h">
    <div class="get__well rise">
      <div><h2 id="gt-h">{H(t["gt_h"])}</h2><p class="lead">{escape(t["gt_p"])}</p><div class="actions" style="margin-top: var(--space-xl)"><a class="btn btn--primary" href="{ITCH}">{dl}</a><a class="btn btn--secondary" href="{GH}">{srcb}</a></div></div>
      <div class="get__side"><dl class="facts">{rows}</dl><p class="note">{escape(t["note"])}</p></div>
    </div>
  </section>
</main>
<footer class="container foot">
  <div class="foot__row"><a class="wordmark" href="./" aria-label="Dalu">{mark}<span>Dalu</span></a><ul>{foot_links}</ul></div>
  <p data-credits>{escape(t["f_photos"])}: {wp_credits()}.</p>
  <p>{escape(t["f_legal"])}</p>
</footer>
</body>
</html>
"""


FEEDBACK_URL = "https://dalu-feedback.dalu-link-relay.workers.dev/report"          # 앱의 feedback.py 와 같은 곳
ISSUES = GH + "/issues/new/choose"
FEEDBACK = {
    "ko": dict(link="버그·제안", title="버그 신고·개선 제안 | Dalu", h="알려 주세요.", p="버그나 있었으면 하는 기능을 적어 보내면 만든 사람에게 바로 가요. GitHub 계정이 있으면 GitHub 이슈로 남겨도 좋아요.",
               bug="버그", idea="제안", kind="종류", text="내용", text_ph="어떤 상황에서 무엇이 잘못됐는지, 또는 어떤 기능이 있으면 좋을지 적어 주세요.", version="Dalu 버전 (선택)", contact="답을 받을 연락처 (선택)",
               note="적은 내용만 보내요. 만든 사람의 서버를 거쳐 비공개 Discord 채널로 전달돼요. 보안 문제는 여기 말고 GitHub 의 비공개 제보를 써 주세요.", send="보내기", gh="GitHub 이슈로 쓰기", back="처음으로",
               ok="보냈어요. 고마워요!", sending="보내는 중…", bad="내용을 5자 이상 2000자 이하로 써 주세요.", many="너무 여러 번 보냈어요. 나중에 다시 시도해 주세요.", notready="접수 창구가 아직 준비되지 않았어요. GitHub 로 보내 주세요.", fail="보내지 못했어요. 잠시 뒤에 다시 시도해 주세요.", noscript="이 양식은 자바스크립트가 필요해요. GitHub 이슈를 써 주세요."),
    "en": dict(link="Feedback", title="Report a bug or suggest an idea | Dalu", h="Tell me.", p="Describe a bug or something you would like Dalu to do, and it goes straight to the developer. If you have a GitHub account, an issue there works too.",
               bug="Bug", idea="Idea", kind="Type", text="Details", text_ph="What were you doing and what went wrong? Or what would you like Dalu to do?", version="Dalu version (optional)", contact="Contact for a reply (optional)",
               note="Only what you type is sent. It goes through the developer's server to a private Discord channel. For security problems use GitHub's private report instead.", send="Send", gh="Write a GitHub issue", back="Home",
               ok="Sent. Thank you!", sending="Sending…", bad="Write between 5 and 2000 characters.", many="Too many reports. Please try again later.", notready="The report service is not ready yet. Please use GitHub.", fail="Could not send. Please try again in a moment.", noscript="This form needs JavaScript. Please use a GitHub issue."),
    "zh": dict(link="反馈", title="反馈问题或提出建议 | Dalu", h="告诉我吧。", p="写下遇到的问题或希望 Dalu 增加的功能，会直接发给开发者。如果有 GitHub 账号，也可以提交 Issue。",
               bug="问题", idea="建议", kind="类型", text="内容", text_ph="在什么情况下出现了什么问题？或者希望增加什么功能？", version="Dalu 版本（选填）", contact="回复用联系方式（选填）",
               note="只发送你填写的内容，经开发者的服务器转到私人 Discord 频道。安全问题请使用 GitHub 的私密报告。", send="发送", gh="在 GitHub 提交 Issue", back="首页",
               ok="已发送，谢谢！", sending="正在发送…", bad="请输入 5 到 2000 个字符。", many="发送次数过多，请稍后再试。", notready="反馈服务尚未就绪，请使用 GitHub。", fail="发送失败，请稍后再试。", noscript="此表单需要 JavaScript，请使用 GitHub Issue。"),
    "ja": dict(link="フィードバック", title="不具合報告・提案 | Dalu", h="教えてください。", p="不具合や欲しい機能を書いて送ると、開発者に直接届きます。GitHub アカウントがあれば Issue でも大丈夫です。",
               bug="不具合", idea="提案", kind="種類", text="内容", text_ph="どんな状況で何がうまくいきませんでしたか？欲しい機能でもかまいません。", version="Dalu のバージョン（任意）", contact="返信先（任意）",
               note="入力した内容だけを送ります。開発者のサーバーを経由して非公開の Discord チャンネルに届きます。セキュリティの問題は GitHub の非公開報告を使ってください。", send="送信", gh="GitHub の Issue を書く", back="ホーム",
               ok="送信しました。ありがとうございます！", sending="送信中…", bad="5〜2000文字で入力してください。", many="送信が多すぎます。しばらくしてからお試しください。", notready="受付の準備がまだできていません。GitHub をご利用ください。", fail="送信できませんでした。少し待ってからお試しください。", noscript="このフォームには JavaScript が必要です。GitHub の Issue をご利用ください。"),
}


def feedback_page(lang):
    t, s = FEEDBACK[lang], S[lang]
    h = s["htmllang"]
    cjk = {"ko": "Noto+Sans+KR", "zh": "Noto+Sans+SC", "ja": "Noto+Sans+JP"}.get(lang)
    fonts = "family=Funnel+Display:wght@600&family=Albert+Sans:wght@400;600" + (f"&family={cjk}:wght@400;600" if cjk else "")
    cur = ' aria-current="page"'
    nav_langs = "".join('<li><a href="../%s/feedback.html" hreflang="%s" lang="%s"%s>%s</a></li>' % (l, S[l]["htmllang"], S[l]["htmllang"], cur if l == lang else "", escape(S[l]["name"])) for l in LANGS)
    mark = '<svg width="22" height="14" viewBox="0 0 22 14" aria-hidden="true" focusable="false"><path d="M0 0h22v6a8 8 0 0 1-8 8H8a8 8 0 0 1-8-8z" fill="currentColor"/></svg>'
    data = " ".join(f'data-{k}="{escape(t[k])}"' for k in ("ok", "sending", "bad", "many", "notready", "fail"))
    e = {k: escape(v) for k, v in t.items()}
    return f"""<!doctype html>
<html lang="{h}">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{e["title"]}</title>
<meta name="description" content="{e["p"]}">
<meta name="color-scheme" content="dark">
<link rel="canonical" href="{BASE}{lang}/feedback.html">
<link rel="icon" href="data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' viewBox='0 0 22 14'%3E%3Cpath d='M0 0h22v6a8 8 0 0 1-8 8H8a8 8 0 0 1-8-8z' fill='%23f1e7d4'/%3E%3C/svg%3E">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?{fonts}&display=swap">
<link rel="stylesheet" href="../assets/site.css">
<script src="../assets/feedback.js" defer></script>
</head>
<body>
<header class="nav nav--page">
  <nav class="container nav__row" aria-label="Dalu">
    <div class="chip-bar"><a class="wordmark" href="./" aria-label="Dalu">{mark}<span>Dalu</span></a></div>
    <div class="chip-bar"><ul class="langs" aria-label="{escape(s["navlang"])}">{nav_langs}</ul><a class="btn btn--secondary" href="./">{e["back"]}</a></div>
  </nav>
</header>
<main class="container fbpage">
  <div class="fbpage__head"><h1>{H(t["h"])}</h1><p class="lead">{e["p"]}</p></div>
  <form id="fb" class="fbform" data-url="{FEEDBACK_URL}" data-lang="{lang}" {data} novalidate>
    <fieldset><legend>{e["kind"]}</legend><label class="chip"><input type="radio" name="kind" value="bug" checked>{e["bug"]}</label><label class="chip"><input type="radio" name="kind" value="idea">{e["idea"]}</label></fieldset>
    <label for="fb-text">{e["text"]}</label><textarea id="fb-text" name="text" rows="7" maxlength="2000" required placeholder="{e["text_ph"]}"></textarea>
    <div class="fbform__row"><label for="fb-ver">{e["version"]}<input id="fb-ver" name="version" inputmode="decimal" maxlength="12" placeholder="1.2.1"></label><label for="fb-contact">{e["contact"]}<input id="fb-contact" name="contact" maxlength="120" autocomplete="off"></label></div>
    <p class="fbform__trap" aria-hidden="true"><label>website<input name="website" tabindex="-1" autocomplete="off"></label></p>
    <p class="note note--fine">{e["note"]}</p>
    <div class="actions"><button type="submit" class="btn btn--primary">{e["send"]}</button><a class="btn btn--secondary" href="{ISSUES}">{e["gh"]}</a></div>
    <p id="fb-status" class="fbform__status" role="status" aria-live="polite"></p>
    <noscript><p class="note">{e["noscript"]}</p></noscript>
  </form>
</main>
</body>
</html>
"""


def root_page():
    links = "".join(f'<li><a href="{l}/" hreflang="{S[l]["htmllang"]}" lang="{S[l]["htmllang"]}">{escape(S[l]["name"])}</a></li>' for l in LANGS)
    alt = "\n".join(f'<link rel="alternate" hreflang="{S[l]["htmllang"]}" href="{BASE}{l}/">' for l in LANGS)
    return f"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Dalu</title>
<meta name="description" content="{escape(S["en"]["desc"])}">
<meta name="color-scheme" content="dark">
<link rel="canonical" href="{BASE}">
{alt}
<link rel="stylesheet" href="assets/site.css">
<script>try {{ var m = {{ ko: 'ko', zh: 'zh', ja: 'ja' }}[(navigator.language || 'en').slice(0, 2).toLowerCase()] || 'en'; location.replace(m + '/'); }} catch (e) {{}}</script>
</head>
<body>
<main class="container" style="min-height:100svh;display:grid;align-content:center;gap:var(--space-xl)">
  <h1>Dalu</h1>
  <ul class="langs" style="font-size:var(--text-lg)">{links}</ul>
</main>
</body>
</html>
"""


def convert_assets():
    from PIL import Image, ImageDraw
    shot_dir = os.environ.get("APP_SHOTS")
    if shot_dir:
        for old in ASSETS.glob("*.webp"):
            if not old.name.startswith(("settings-", "wp-")):
                old.unlink()
        for f in sorted(Path(shot_dir).glob("site_*.png")):
            lang, wp, scene = f.stem[5:].split("_", 2)
            im = Image.open(f).convert("RGB")
            if scene.startswith("phone"):          # 폰 화면은 노치가 크게 보이도록 가운데만 남긴다(760x300 중 600x240)
                k = im.width / 760.0
                im = im.crop((round(80 * k), 0, round(680 * k), round(240 * k)))
            for w in (1140, 2280, W3):
                tw = min(w, im.width)          # 원본이 더 작으면 그 크기로 줄이되 파일 이름은 정해진 폭으로 둔다(HTML 의 srcset 이 늘 이 이름을 가리킨다)
                im.resize((tw, round(im.height * tw / im.width)), Image.LANCZOS).save(ASSETS / f"{scene}-{wp}-{lang}-{w}.webp", "WEBP", quality=84, method=6)
    shots = os.environ.get("SETTINGS_SHOTS")
    if shots:
        for k in ("buds_eq", "look"):
            for lang in LANGS:
                im = Image.open(Path(shots) / f"{k}_{lang}.png").convert("RGBA")
                f = im.width / 1960.0
                im = im.crop((round(38 * f), round(38 * f), round(1922 * f), round(1324 * f)))
                mask = Image.new("L", im.size, 0)
                ImageDraw.Draw(mask).rounded_rectangle((0, 0, im.width - 1, im.height - 1), radius=round(60 * f), fill=255)
                im.putalpha(mask)
                for w in (900, 1600, 2400):
                    im.resize((w, round(im.height * w / im.width)), Image.LANCZOS).save(ASSETS / f"settings-{k}-{lang}-{w}.webp", "WEBP", quality=86, method=6)
    wps = SRC / "wallpapers"
    names = {"dusk": "mountain-lake-mylgval-mountain-cirque-before-sunset-caucasus-1920.jpg", "mist": "herbert-lake-beim-icefields-parkway-1920.jpg", "peak": "pumori-nepal-asia-1920.jpg"}
    if wps.exists():
        for k, f in names.items():
            if (wps / f).exists():
                im = Image.open(wps / f).convert("RGB")
                im.save(ASSETS / f"wp-{k}.webp", "WEBP", quality=58 if k == "dusk" else 66, method=6)


def write_version(out=None):
    """docs/version.json: 앱이 하루에 한 번 읽는 '최신 버전' 파일(updatecheck.py). 버전은 dalu.py 의 APP_VERSION.
    이 파일을 올리면 그보다 낮은 버전을 쓰는 사람들에게 새 버전 알림이 간다: itch 에 새 설치 파일을 올린 **뒤에** 만들어 올린다."""
    m = re.search(r'^APP_VERSION\s*=\s*"(\d+\.\d+\.\d+)"', (ROOT / "dalu.py").read_text(encoding="utf-8"), re.M)
    if not m:
        raise SystemExit("APP_VERSION 을 dalu.py 에서 찾지 못했습니다")
    ver = m.group(1)
    data = {"version": ver, "url": ITCH}
    setup = ROOT / "dist" / f"Dalu-{ver}-Setup.exe"
    if setup.exists():       # 앱 안 업데이트가 받을 파일: GitHub 릴리스에 같은 이름으로 올린 Setup.exe 의 해시와 크기(이 파일 그대로 올려야 한다)
        import hashlib
        data["download"] = {"url": f"https://github.com/Flirty-BananaMilk/dalu/releases/download/v{ver}/{setup.name}",
                            "sha256": hashlib.sha256(setup.read_bytes()).hexdigest(), "size": setup.stat().st_size}
    out = Path(out) if out else OUT / "version.json"
    out.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    return ver


def main():
    from PIL import Image
    ASSETS.mkdir(parents=True, exist_ok=True)
    convert_assets()
    (ASSETS / "site.css").write_text(build_css(), encoding="utf-8")
    shutil.copyfile(SRC / "site.js", ASSETS / "site.js")
    shutil.copyfile(SRC / "feedback.js", ASSETS / "feedback.js")
    for lang in LANGS:
        (OUT / lang).mkdir(exist_ok=True)
    win_h = Image.open(ASSETS / "settings-look-en-1600.webp").height
    for lang in LANGS:
        (OUT / lang / "index.html").write_text(page(lang).replace("WIN_H", str(win_h)), encoding="utf-8")
        (OUT / lang / "feedback.html").write_text(feedback_page(lang), encoding="utf-8")
    (OUT / "index.html").write_text(root_page(), encoding="utf-8")
    (OUT / ".nojekyll").write_text("", encoding="utf-8")
    used = set()
    for f in OUT.rglob("*.html"):
        used |= set(re.findall(r"assets/([A-Za-z0-9_.-]+\.webp)", f.read_text(encoding="utf-8")))
    for f in ASSETS.glob("*.webp"):
        if f.name not in used:
            f.unlink()
    print("built", len(list(OUT.rglob("*.html"))), "pages; css", (ASSETS / "site.css").stat().st_size, "bytes")


if __name__ == "__main__":
    if sys.argv[1:] == ["version"]:       # 사이트는 그대로 두고 version.json 만 새로 쓴다(새 버전을 itch 에 올린 뒤)
        print("version.json ->", write_version())
    else:
        main()          # version.json 은 그대로 둔다: 출시 때만 `build.py version` 으로 쓴다(사이트만 고치다 출시 전 버전이 알림에 실리던 것)
