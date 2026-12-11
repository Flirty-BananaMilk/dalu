// SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
// Copyright (c) 2026 Flirty_BananaMilk — 상업적 이용 금지, 자세한 내용은 LICENSE
// ========================================================
// 보조 노치 (아이폰 다이나믹 아일랜드처럼): 음악이 나오는 접힌 노치 옆에 작은 알약이 따로 붙는다.
//  - 큰 노치는 계속 음악(가사)을 보여 주고, 보조 노치는 지금 진행 중인 것을 보여 준다:
//    포모도로/타이머가 돌고 있으면 링 + 남은 시간, 스톱워치는 아이콘 + 지난 시간, 아니면 현재 시간 (설정 satellite: 끔 / 타이머만 / 타이머+시계).
//  - 보조 노치는 두 개(오른쪽이 먼저, 그 뒤에 왼쪽)이고, 하나에 정보를 최대 두 개까지 담는다(두 개를 담으면 폭이 넓어진다). 최대 네 개.
//    (포모도로 > 타이머 > 스톱워치 > 시계 순으로 앞선 것부터 오른쪽을 채우고 절반씩 나눈다: 3개면 오른쪽 둘 + 왼쪽 하나.)
//  - 누르면 노치가 펼쳐지며 그 페이지(타이머/스톱워치/포모도로)가 열린다.
//  - 큰 노치와 같은 스프링으로 따라다니도록, 큰 노치의 너비를 CSS 변수(--island-w)로 넘기고 left 를 그에 맞춰 전환한다.
//  - 왼쪽은 오른쪽 레이어를 좌우로 뒤집은 것이다(.goo-l, .sat-wrap-l: scaleX(-1)). 글자와 유리 화면은 다시 뒤집어 바르게 보인다.
// ========================================================
const SAT_GAP = 16;                 // 큰 노치와 물방울 사이 간격(px). 이보다 가까울 때만 물방울 필터의 '목'이 생긴다
const SAT_SETTLE_MS = 800;           // 큰 노치가 완전히 줄어든 뒤(스프링 0.62초 + 여유)에야 물방울이 나온다 (애니메이션 속도 설정에 따라 늘고 준다)
const SAT_SECOND_MS = 1500;          // 오른쪽이 나온 뒤 왼쪽이 나오기까지 (오른쪽이 나오고 큰 노치가 흔들리는 시간 1.5초)
const SAT_GOO_OFF_MS = 1500;         // 들어간 뒤 필터 레이어를 끄기까지 (들어가는 전환 0.95초 + 겉면이 사라지는 지연 1초 중 큰 쪽 + 여유)
const satScale = (ms) => (typeof PREF !== 'undefined' && PREF.animOff ? 30 : ms / ((typeof PREF !== 'undefined' && PREF.rate) || 1));
let satLastXf = 0;
let satLastView = null;
let satBaseW = 0;                     // 마지막 접힌 노치의 폭(물줄기·보조 노치의 기준)
const SAT_CARD_INSET = 10;            // 알림 카드로 바뀔 때 기준 폭은 카드보다 이만큼 좁게(좌우 5px 씩 카드 안쪽)
let satReadyAt = 0;
let satSlimWait = null;          // 슬림으로 가기 전에 보조 노치가 큰 노치로 들어가는 중(타이머) / 'done' = 다 들어갔다
let satReadyTimer = null;

// 새 정보 항목(D-day·날씨·성능)은 시계보다 앞선다: 많이 켜면 시계 같은 뒤 순서가 밀려난다(설정 > 모양 > 보조 노치에 띄울 정보에 경고가 있다)
const SAT_PRIORITY = { notif: 4, pomo: 3, timer: 2, stopwatch: 1, dday: 0.7, 'phone-file': 4.5, 'phone-miss': 0.8, weather: 0.6, 'perf-cpu': 0.5, 'perf-gpu': 0.45, 'perf-mem': 0.4, 'perf-net': 0.3, 'phone-batt': 0.35, clock: 0 };
const SAT_TEXT_KINDS = ['perf', 'weather', 'dday', 'phone'];          // 링 없이 글자만 있는 항목
function satExtraItems() {
  const out = [];
  if (typeof ddaySatItems === 'function') out.push(...ddaySatItems());
  if (typeof weatherSatItems === 'function') out.push(...weatherSatItems());
  if (typeof perfSatItems === 'function') out.push(...perfSatItems());
  if (typeof phoneSatItems === 'function') out.push(...phoneSatItems());
  if (typeof phoneFileSatItems === 'function') out.push(...phoneFileSatItems());          // 파일을 주고받는 동안 진행률
  return out;
}
// 윈도우 알림: 알림이 오면 왼쪽 자리에 작은 '동그라미'(종 + 빨간 점)가 뜬다 (내용은 보여 주지 않고, 왔다는 것만).
// 사라지지 않고 유지되다가, 동그라미를 누르거나 윈도우 알림 센터를 열거나 윈도우에서 알림을 다 처리하면 사라진다. 여러 개면 숫자.
const satNotif = { count: 0 };
function satNotifActive() { return !!(store.settings.winNotify) && satNotif.count > 0; }
function satNotify(apps) {
  if (!store.settings.winNotify) return;
  satNotif.count += Math.max(1, (apps && apps.length) || 1);
  renderSat();
}
function satNotifDismiss() { satNotif.count = 0; renderSat(); }
// 눌렀을 때: 윈도우 알림 센터를 열고(파이썬이 Win+N/Win+A 를 보낸다) 동그라미를 지운다
function satNotifOpen() {
  const api = typeof getApi === 'function' ? getApi() : null;
  if (api && api.open_notification_center) api.open_notification_center();
  satNotifDismiss();
}
// 자리: 보통은 r = 오른쪽(먼저), l = 왼쪽(나중). id = 지금 그 자리에 있는 항목 (우선순위 순으로 채운다)
// 노치를 화면 맨 오른쪽/왼쪽에 두면(설정 notchPos = 2 / -2) 바깥쪽에는 자리가 없어서, 두 보조 노치를 모두 안쪽에 둔다:
// 오른쪽 끝이면 l(가까운 쪽) + l2(그 바깥), 왼쪽 끝이면 r + r2. r2/l2 는 처음에 r/l 을 복제해서 만든다(아래 satCloneSlots).
const satSlots = [
  { name: 'r', side: 'r', rank: 0, ids: { sat: 'sat', layer: 'gooLayer', drop: 'gooDrop', neck: 'gooNeck', wrap: 'satWrap' }, delay: 0 },
  { name: 'l', side: 'l', rank: 0, ids: { sat: 'satL', layer: 'gooLayerL', drop: 'gooDropL', neck: 'gooNeckL', wrap: 'satWrapL' }, delay: SAT_SECOND_MS },
  { name: 'r2', side: 'r', rank: 1, ids: { sat: 'sat_r2', layer: 'gooLayer_r2', drop: 'gooDrop_r2', neck: 'gooNeck_r2', wrap: 'satWrap_r2' }, delay: SAT_SECOND_MS },
  { name: 'l2', side: 'l', rank: 1, ids: { sat: 'satL_l2', layer: 'gooLayerL_l2', drop: 'gooDropL_l2', neck: 'gooNeckL_l2', wrap: 'satWrapL_l2' }, delay: SAT_SECOND_MS },
];
for (const s of satSlots) Object.assign(s, { id: '', items: [], key: '', shown: false, width: 0, gooOffTimer: null, keepUntil: 0, keepTimer: null, holdW: 0, holdUntil: 0, holdTimer: null, px: -34, shownPx: 16 });

// 같은 쪽에 두 번째 보조 노치를 놓기 위해 r / l 의 레이어(물줄기·겉면)를 복제한다 (id 는 접미사를 붙여 겹치지 않게)
function satCloneSlots() {
  for (const [src, dst, sfx] of [['gooLayer', 'gooLayer_r2', '_r2'], ['satWrap', 'satWrap_r2', '_r2'], ['gooLayerL', 'gooLayerL_l2', '_l2'], ['satWrapL', 'satWrapL_l2', '_l2']]) {
    const el = document.getElementById(src);
    if (!el || document.getElementById(dst)) continue;
    const c = el.cloneNode(true);
    c.id = dst;
    c.querySelectorAll('[id]').forEach((n) => { n.id = n.id + sfx; });
    el.parentNode.insertBefore(c, el.nextSibling === null ? null : el.nextSibling);
  }
}
satCloneSlots();

// 노치 가로 위치(설정 notchPos: -2 맨 왼쪽 ... 2 맨 오른쪽). 맨 끝에서는 보조 노치를 모두 안쪽에 둔다.
const satPos = () => Math.max(-2, Math.min(2, Math.round(Number(store.settings.notchPos) || 0)));
function satLayout() {
  const by = (n) => satSlots.find((s) => s.name === n);
  const p = satPos();
  if (p >= 2) return [by('l'), by('l2')];
  if (p <= -2) return [by('r'), by('r2')];
  return [by('r'), by('l')];
}
// 이 자리의 보조 노치가 자리 잡았을 때 큰 노치 옆면에서 안쪽 끝까지의 거리: 같은 쪽의 안쪽 보조 노치 뒤에 놓이는 자리(rank 1)는 그만큼 더 바깥이다
const SAT_STACK_GAP = 8;
function satShownPxOf(slot) {
  if (!slot.rank) return SAT_GAP;
  const near = satSlots.find((s) => s.side === slot.side && !s.rank);
  return near && near.shown ? SAT_GAP + near.width + SAT_STACK_GAP : SAT_GAP;
}
function satEls(slot) {
  const e = {};
  for (const k of Object.keys(slot.ids)) e[k] = document.getElementById(slot.ids[k]);
  return e;
}

function satMode() {
  const v = store.settings.satellite;
  return v === 'off' || v === 'timer' ? v : 'full';
}
function satOn() { return satMode() !== 'off'; }

// 진행 중인 타이머류 목록 (우선순위 순). 접힌 노치 칩과 보조 노치가 같이 쓴다
function timerItems() {
  const out = [];
  if (pomoActive()) {
    out.push({ id: 'pomo', kind: pomo.mode === 'break' ? 'pomo-break' : 'pomo', page: 'pomo', running: !!pomo.running,
               text: `${pad2(Math.floor(pomo.remaining / 60))}:${pad2(pomo.remaining % 60)}`, pct: pomo.total > 0 ? (pomo.remaining / pomo.total) * 100 : 100 });
  }
  if (tmrActiveOf('timer')) {
    const s = tmrS.timer;
    out.push({ id: 'timer', kind: 'timer', page: 'timer', running: s.running, text: fmtClock(s.remaining), pct: s.total > 0 ? (s.remaining / s.total) * 100 : 100 });
  }
  if (tmrActiveOf('stopwatch')) {      // 스톱워치는 끝이 없어서 줄어드는 링을 쓰지 않는다 (아이콘으로 보여 준다)
    const s = tmrS.stopwatch;
    out.push({ id: 'stopwatch', kind: 'stopwatch', page: 'timer', running: s.running, text: fmtClock(s.elapsed), pct: 100 });
  }
  return out;
}

// 접힌 노치 칩: 가장 앞선 하나
function chipInfo() {
  const it = timerItems()[0];
  return it ? Object.assign({ active: true }, it) : { active: false, id: '', kind: '', page: 'music', text: '', pct: 100, running: false };
}

const SAT_RING_COLOR = { pomo: 'var(--red)', 'pomo-break': 'var(--green)', timer: '#ffb340', stopwatch: '#4da3ff' };

// 지금 보여 줄 후보: 우선순위 순(포모도로 > 타이머 > 스톱워치 > 시계), 최대 네 개
function satCandidates(v, settled) {
  if (satSlimWait && satSlimWait !== 'done') return [];          // 슬림이 되기 전: 모두 큰 노치 안으로
  const list = [];
  // 전화가 오거나 통화 중: 원래 띄워져 있던 작은 노치들 대신 받기 / 거절 / 끊기 버튼이 된다(보조 노치 설정과 상관없이)
  const callItems = typeof phoneCallSatItems === 'function' ? phoneCallSatItems() : [];
  if (callItems.length && satCollapsedView(v) && settled) return callItems;
  if (satNotifActive() && (v === 'mini' || v === 'idle' || v === 'pet') && settled) {
    list.push({ id: 'notif', kind: 'notif', page: 'music', running: false, text: '', pct: 100, count: satNotif.count });
  }
  if (!satOn() || !satCollapsedView(v) || !settled) return list;          // 음악이 없을 때(시계/눈 화면)도 타이머·정보 알약은 나온다
  list.push(...timerItems());
  list.push(...satExtraItems());
  if (v === 'mini' && satMode() === 'full' && !(compactMode && store.settings.compactClock !== false) && typeof lastClockHtml === 'string' && lastClockHtml) {          // 시계 알약은 음악 화면에서만(시계 화면은 큰 노치가 이미 시계를 보여 준다)
    list.push({ id: 'clock', kind: 'clock', page: 'music', running: false, text: '', html: lastClockHtml, pct: 100 });
  }
  return list.sort((a, b) => (SAT_PRIORITY[b.id] || 0) - (SAT_PRIORITY[a.id] || 0));          // 우선순위 숫자가 큰 것부터(같으면 순서를 바꾸지 않는다)
}

// 보조 노치는 두 개(오른쪽, 왼쪽)이고, 하나에 정보를 최대 두 개까지 담는다(두 개일 때는 폭이 넓어진다).
// 앞선 항목부터 오른쪽을 채우되 절반씩 나눈다: 1개 -> 오른쪽 / 2개 -> 오른쪽·왼쪽 한 개씩 / 3개 -> 오른쪽 둘 + 왼쪽 하나 / 4개 -> 둘씩
function satSplit(cands) {
  const notif = cands.find((c) => c.id === 'notif');
  if (notif) return [cands.filter((c) => c !== notif).slice(0, 2), [notif]];      // 알림 동그라미는 왼쪽 자리를 혼자 쓴다
  const n = Math.min(4, cands.length);
  const r = Math.ceil(n / 2);
  return [cands.slice(0, r), cands.slice(r, n)];
}

const SAT_PAD_W = 24;        // 보조 노치 좌우 여백 합
const SAT_DIV_W = 15;        // 두 정보 사이(구분선 포함)
const SAT_CHAR_W = 7.4;      // 숫자 한 글자 폭
function satInnerWidth(item, textLen, ampm) {
  return (item.kind === 'clock' || SAT_TEXT_KINDS.includes(item.kind) ? 6 : 20) + textLen * SAT_CHAR_W + (ampm ? 10 : 0);
}

// .sat-in 안에 정보 칸 두 개(+ 구분선)를 만든다. 첫 칸은 원래 있던 링/아이콘/글자를 그대로 쓴다.
function satEnsureCells(el) {
  const inn = el && el.querySelector('.sat-in');
  if (!inn || inn.dataset.cells === '2') return;
  const first = document.createElement('div');
  first.className = 'sat-item';
  while (inn.firstChild) first.appendChild(inn.firstChild);
  first.insertAdjacentHTML('beforeend', '<svg class="bell-ico" viewBox="0 0 24 24"><path d="M12 22c1.1 0 2-.9 2-2h-4c0 1.1.9 2 2 2zm6-6v-5c0-3.07-1.63-5.64-4.5-6.32V4c0-.83-.67-1.5-1.5-1.5s-1.5.67-1.5 1.5v.68C7.64 5.36 6 7.92 6 11v5l-2 2v1h16v-1l-2-2z"/></svg><b class="bell-n"></b>');
  const div = document.createElement('i');
  div.className = 'sat-div';
  const second = first.cloneNode(true);
  second.classList.add('second');
  inn.append(first, div, second);
  inn.dataset.cells = '2';
}

// 한 칸을 채운다. 글자 수와 AM/PM 여부를 돌려준다 (폭 계산용)
function satFillCell(cell, item) {
  const ring = cell.querySelector('.sat-ring');
  const sw = cell.querySelector('.sw-ico');
  const label = cell.querySelector('.sat-t');
  const isNotif = item.kind === 'notif';
  const bell = cell.querySelector('.bell-ico'), badge = cell.querySelector('.bell-n');
  if (bell) bell.style.display = isNotif ? 'block' : 'none';
  if (badge) {          // 빨간 점은 항상, 둘 이상이면 점 안에 숫자
    badge.style.display = isNotif ? 'grid' : 'none';
    badge.textContent = isNotif && item.count > 1 ? (item.count > 9 ? '9+' : String(item.count)) : '';
    badge.classList.toggle('dot', isNotif && !(item.count > 1));
  }
  label.style.display = isNotif ? 'none' : '';          // 비어 있는 글자 칸도 간격(gap)을 차지해서 종이 가운데에서 밀렸다
  const isText = SAT_TEXT_KINDS.includes(item.kind);
  const isTimer = item.kind !== 'clock' && !isNotif && !isText;
  const isSw = item.kind === 'stopwatch';
  ring.style.display = isTimer && !isSw ? 'block' : 'none';
  sw.style.display = isSw ? 'block' : 'none';
  if (isTimer && !isSw) { ring.style.setProperty('--c', SAT_RING_COLOR[item.kind] || 'var(--red)'); ring.style.setProperty('--p', item.pct.toFixed(2)); }
  if (isNotif) label.textContent = '';
  else if ((item.parts || item.icon) && isText) {          // 'D-Day | 이름' 처럼 칸 안에서 가는 세로 막대로 나누고, 날씨는 앞에 날씨 아이콘을 붙인다
    label.textContent = '';
    if (item.icon && typeof uiIconSvg === 'function') {
      const ic = document.createElement('span'); ic.className = 'sat-ic ' + String(item.icon).replace(/[^a-z]/g, ''); ic.innerHTML = uiIconSvg(item.icon, 14) || '';
      label.appendChild(ic);
    }
    (item.parts || [item.text]).forEach((p, i) => {
      if (i) { const b = document.createElement('span'); b.className = 'sat-bar'; label.appendChild(b); }
      const sp = document.createElement('span'); sp.textContent = p; label.appendChild(sp);
    });
  } else if (isTimer || isText) label.textContent = item.text; else label.innerHTML = item.html;
  cell.dataset.kind = item.kind;
  cell.dataset.run = item.running ? '1' : '0';
  const txt = label.textContent || '';
  return { len: txt.length + (item.parts ? 1 : 0), ampm: /AM|PM/.test(txt) };
}

// 접힌 상태의 뷰: 음악이 있으면 mini, 없으면 idle(시계)/pet. 어느 쪽이든 큰 노치가 다 줄어든 뒤에야 보조 노치가 나온다
const satCollapsedView = (v) => v === 'mini' || v === 'idle' || v === 'pet';

function renderSat(nextView) {
  const els0 = satEls(satSlots[0]);
  if (!els0.sat) return;
  const v = nextView || view;
  document.documentElement.dataset.sat = satOn() ? '1' : '0';
  const now = performance.now();
  const xf = (typeof phoneXferMiniOn === 'function' && phoneXferMiniOn()) ? 1 : 0;
  if (v !== satLastView || xf !== satLastXf) {
    // 접힌 뷰끼리 바뀌는 것(파일 전송 화면이 켜지고 꺼지며 idle <-> mini 가 되는 경우)은 보조 노치를 숨기지 않는다
    const stayCollapsed = (xf || satLastXf) && satCollapsedView(satLastView) && satCollapsedView(v);
    satLastView = v; satLastXf = xf;
    satReadyAt = satCollapsedView(v) && !stayCollapsed && !(typeof phoneCallSatItems === 'function' && phoneCallSatItems().length) ? now + satScale(SAT_SETTLE_MS) : 0;
  }      // 전화가 올 때는 기다리지 않는다      // 접히는 도중에는 아직 나오지 않는다 (음악이 없는 idle/pet 도 마찬가지: 예전에는 mini 만 기다려서, 알림 동그라미가 큰 노치가 다 줄어들기 전에 떠 물줄기가 끊겨 보였다)
  const settled = now >= satReadyAt;
  const g = geometryFor(v);          // 곧 바뀔 뷰의 크기로 (바뀌기 전의 옛 너비로 위치를 잡으면 물방울이 엉뚱한 쪽에서 나온다)
  const h = g.h > 40 ? 28 : Math.max(22, g.h - 4);          // 큰 노치가 에코 줄 때문에 늘어나도 물방울은 한 줄 높이
  const rs = document.documentElement.style;
  // 접힌 노치보다 좁은 알림 카드(마이크·카메라 점으로 노치가 318·330px 이 되면 310px 카드가 더 좁다)로 바뀔 때는 기준을 카드 안쪽으로 당긴다:
  // 그대로 두면 물줄기가 카드에 닿지 않아 허공에서 잘려 보였다.
  if (satCollapsedView(v)) satBaseW = g.w;
  else if (satBaseW) rs.setProperty('--island-w', `${Math.min(satBaseW, g.w - SAT_CARD_INSET)}px`);
  if (v === 'mini' || v === 'idle' || v === 'pet') {          // 물방울은 접힌 노치 기준이다: 펼쳐지는 동안 숨는 자리가 늘어나는 노치의 끝을 따라 밀려가지 않게 마지막 접힌 크기를 유지한다
    rs.setProperty('--island-w', `${g.w}px`);
    rs.setProperty('--island-h', `${g.h}px`);
    rs.setProperty('--island-r', `${v === 'mini' ? (g.h > 40 ? 20 : (compactMode ? 14 : 15)) : 14}px`);      // 큰 노치의 아래 모서리 반지름 (가림 영역과 몸통 실루엣이 같은 곡선을 따른다)
  }
  rs.setProperty('--sat-h', `${h}px`);
  rs.setProperty('--sat-gap', `${SAT_GAP}px`);

  const cands = satCandidates(v, settled);
  const split = satSplit(cands);
  const lay = satLayout();          // [먼저 나오는 자리, 나중에 나오는 자리] (노치 위치에 따라 r/l 이거나 같은 쪽의 안쪽·바깥)
  satSlots.forEach((s) => { s.items = []; s.id = ''; });
  lay.forEach((s, i) => { s.items = split[i].map((c) => c.id); s.id = s.items[0] || ''; });
  let nextWake = 0;
  let anyChanged = false;
  satSlots.forEach((slot) => { slot.shownPx = satShownPxOf(slot); });
  satSlots.forEach((slot) => {
    const i = lay.indexOf(slot);
    if (i < 0) { if (satRenderSlot(slot, [], v, g, h)) anyChanged = true; return; }       // 이 위치에서 쓰지 않는 자리는 비운다
    const slotReady = satReadyAt + satScale(i === 1 && split[0].length === 0 ? 0 : (i === 1 ? SAT_SECOND_MS : 0));      // 두 번째 자리는 첫 번째가 나오고 큰 노치가 흔들리는 시간을 기다린다 — 첫 번째가 없으면 기다릴 이유가 없다
    const slotSettled = now >= slotReady;
    if (split[i].length && !slotSettled) nextWake = Math.max(nextWake, slotReady - now + 30);
    if (satRenderSlot(slot, slotSettled ? split[i] : [], v, g, h)) anyChanged = true;
  });
  satSlots.forEach((slot) => { slot.shownPx = satShownPxOf(slot); });          // 안쪽 칸의 폭·표시가 위에서 정해졌으니 바깥 칸의 거리를 다시 계산한다(처음 그릴 때 안쪽 칸이 비어 있어 두 칸이 같은 자리에 겹치던 것)
  satSlots.forEach((slot) => {          // 자리 잡은 보조 노치의 거리가 바뀌면(안쪽 보조 노치의 폭이 바뀜) 부드럽게 옮긴다
    if (slot.shown && !satAnims.has(slot) && Math.abs(slot.px - slot.shownPx) > 0.5) { satSetPx(slot, slot.shownPx); anyChanged = true; }
  });
  if (satCollapsedView(v) && !settled && !satReadyTimer) nextWake = Math.max(nextWake, satReadyAt - now + 30);
  if (nextWake > 0 && !satReadyTimer) satReadyTimer = setTimeout(() => { satReadyTimer = null; renderSat(); }, nextWake);
  if (anyChanged) scheduleRegion(true);
}

// 보조 노치가 자리 잡은 채 폭만 바뀔 때(예: D-day 가 빠져 두 칸 -> 한 칸): 폭은 튕기지 않는 곡선으로 줄이고(좁아질 때 아래로 튕겨 글자 끝이 잘리던 것),
// 글자는 폭이 다 바뀐 뒤에 스며든다(넓어질 때 아직 좁은 알약 안에서 글자 양끝이 잘려 보이던 것). 애니메이션을 끈 경우에는 건드리지 않는다.
function satResizeFx(slot, e) {
  if (typeof PREF !== 'undefined' && PREF.animOff) return;
  const els = [e.layer, e.wrap, e.sat];
  clearTimeout(slot.resizeTimer);
  els.forEach((x) => { if (x) { x.classList.remove('rsin'); x.classList.add('rs'); } });
  slot.resizeTimer = setTimeout(() => {
    els.forEach((x) => { if (x) { x.classList.remove('rs'); x.classList.add('rsin'); } });
    slot.resizeTimer = setTimeout(() => els.forEach((x) => x && x.classList.remove('rsin')), satScale(400));
  }, satScale(480));
}

// 접힌 노치가 슬림으로 바뀔 때의 순서: 보조 노치가 나와 있으면 먼저 큰 노치 안으로 흡수시키고, 그다음에 큰 노치가 가는 선이 된다.
// (한꺼번에 하면 큰 노치가 먼저 줄어 보조 노치가 허공에서 사라져 보였다.) next = 계산된 다음 뷰 -> 지금 보여 줄 뷰.
function satBeforeSlim(next) {
  if (next !== 'slim' || view === 'slim') {          // 슬림으로 가는 게 아니거나(펼침·되돌리기) 이미 슬림: 기다리던 것은 그만둔다
    if (satSlimWait) { clearTimeout(satSlimWait); satSlimWait = null; }
    return next;
  }
  if (satSlimWait === 'done') { satSlimWait = null; return next; }
  if (satSlimWait) return view;
  if (!satCollapsedView(view) || !satSlots.some((slot) => slot.shown)) return next;
  satSlimWait = setTimeout(() => { satSlimWait = 'done'; updateView(); }, satScale(SAT_DROP_MS.in) + 60);
  return view;
}

// 한 자리(보조 노치 하나)를 그린다. items: 담을 정보 0~2개. 모양이 바뀌었으면 true
function satRenderSlot(slot, items, v, g, h) {
  const e = satEls(slot);
  if (!e.sat) return false;
  satEnsureCells(e.sat);
  const show = items.length > 0;
  const key = [h, (v === 'mini' || v === 'idle' || v === 'pet') ? g.w : 0].concat(items.map((it) => [it.kind, it.text, it.html || '', it.running, it.count || 0, it.tone || ''].join(':'))).join('|');
  if (key === slot.key) return false;
  slot.key = key;
  if (show) {
    const cells = e.sat.querySelectorAll('.sat-item');
    const div = e.sat.querySelector('.sat-div');
    let w = SAT_PAD_W;
    let measured = 0, estimated = 0;
    items.forEach((it, i) => { const m = satFillCell(cells[i], it); cells[i].style.display = 'flex'; estimated += satInnerWidth(it, m.len, m.ampm); measured += cells[i].offsetWidth; });
    // 글자 폭은 어림(글자 수 x 7.4px)이 아니라 실제로 잰 값을 쓴다: 어림값은 실제보다 넓어서(특히 스톱워치+시계) 양쪽 여백이 남았다. 아직 레이아웃이 없어 잴 수 없으면(0) 어림값.
    w += measured > 0 ? measured : estimated;
    if (items[0].kind === 'notif') w = h;          // 알림은 옆으로 긴 알약이 아니라 동그라미
    const prevW = slot.width;
    for (let i = items.length; i < cells.length; i++) cells[i].style.display = 'none';
    div.style.display = items.length > 1 ? 'block' : 'none';
    if (items.length > 1) w += SAT_DIV_W;
    slot.width = Math.round(w);
    if (slot.shown && slot.width < prevW) satHoldWidth(slot, prevW);          // 좁아지는 중: 알약이 다 줄어들 때까지 클릭/그리기 영역은 넓은 쪽 그대로 둔다
    if (slot.shown && prevW > 0 && Math.abs(prevW - slot.width) > 2) satResizeFx(slot, e);          // 자리 잡은 채 폭만 바뀔 때: 글자가 잘려 보이지 않게
    e.sat.dataset.kind = items[0].kind;
    const prevTone = e.sat.dataset.tone || '';
    if (items[0].tone) e.sat.dataset.tone = items[0].tone; else delete e.sat.dataset.tone;
    // 받기(초록) -> 끊기(빨강)처럼 단추 색이 바뀔 때: 색을 섞으면 탁한 갈색이 되므로, 새 색이 왼쪽에서 오른쪽으로 쓸고 지나가게 한다(전에는 한 프레임에 갑자기 바뀌었다)
    if (slot.shown && prevTone && items[0].tone && prevTone !== items[0].tone && typeof anim === 'function') {
      const col = { ans: 'rgba(38, 201, 112, 0.96)', end: 'rgba(240, 70, 86, 0.96)' };
      if (col[prevTone] && col[items[0].tone]) {
        e.sat.style.setProperty('--sat-from', col[prevTone]);
        const done = () => e.sat.style.removeProperty('--sat-from');
        const wa = anim(e.sat, [{ '--sat-p': '-16%' }, { '--sat-p': '120%' }], { duration: 380, easing: 'cubic-bezier(0.45, 0, 0.2, 1)', fill: 'none' });
        if (wa) wa.finished.then(done, done); else done();
      }
    }
    e.sat.dataset.run = items[0].running ? '1' : '0';
    e.sat.dataset.n = String(items.length);
    // 폭은 이 자리의 레이어마다 따로 둔다 (두 자리가 서로 다른 폭을 가질 수 있다)
    e.layer.style.setProperty('--sat-w', `${slot.width}px`);
    e.wrap.style.setProperty('--sat-w', `${slot.width}px`);
  }
  const changed = slot.shown !== show;
  slot.shown = show;
  if (show) {
    clearTimeout(slot.gooOffTimer);
    if (!e.layer.classList.contains('on')) { e.layer.classList.add('on'); void e.layer.offsetWidth; }      // 숨어 있던 자리(큰 노치 안쪽)에서 출발하도록 한 프레임 먼저 그린다
  } else if (changed) {
    clearTimeout(slot.gooOffTimer);
    slot.gooOffTimer = setTimeout(() => e.layer.classList.remove('on'), satScale(SAT_GOO_OFF_MS));                           // 흡수되는 전환이 끝난 뒤 레이어를 끈다(필터 비용)
    slot.keepUntil = performance.now() + satScale(SAT_GOO_OFF_MS);                                                           // 그때까지는 클릭/그리기 영역을 줄이지 않는다
    clearTimeout(slot.keepTimer);
    slot.keepTimer = setTimeout(() => scheduleRegion(true), satScale(SAT_GOO_OFF_MS) + 40);
  }
  e.sat.classList.toggle('show', show);
  e.drop.classList.toggle('show', show);
  if (changed) satDroplet(show ? 'out' : 'in', slot, !slot.rank && (v === 'mini' || v === 'idle' || v === 'pet'));      // 노치가 펼쳐지는 중에 들어갈 때는 큰 노치를 끌거나 흔들지 않는다(보조 노치만 들어간다)
  return changed || show;
}

// ========================================================
// 큰 노치 + 물줄기 + 보조 노치는 '하나의 물방울'이다
// 셋을 따로 움직이지 않고, 하나의 진행(u: 0~1)에서 한꺼번에 계산해 매 프레임 그린다:
//   p     보조 노치의 안쪽 끝이 큰 노치 옆면에서 얼마나 떨어졌나(px, 음수 = 노치 안쪽)
//   pull  큰 노치가 보조 노치 쪽으로 끌려간 거리(px)
//   thick 물줄기의 굵기(0~1)
// 나올 때(out):  보조 노치가 노치 안쪽에서 옆면으로 빠져나온다 -> 더 나가면서 물줄기가 늘어나고 큰 노치가 그쪽으로 끌려간다(당겨진 만큼)
//                -> 물줄기가 끊어지는 순간 큰 노치가 놓여 좌우로 흔들리며 잦아들고, 보조 노치도 제자리로 출렁이며 자리를 잡는다.
// 들어갈 때(in): 보조 노치가 끌리듯 다가오며 물줄기가 생기고 큰 노치가 그쪽으로 살짝 당겨진다 -> 안으로 빨려 들어가면 큰 노치가 좌우로 흔들린다.
// 왼쪽 보조 노치는 거울상이다: 왼쪽으로 당기고, 오른쪽으로 흔들린다(레이어가 뒤집혀 있어 레이어 안의 값은 같다).
// ========================================================
const SAT_PX_HIDDEN = -34;       // 숨어 있을 때 보조 노치의 안쪽 끝 (큰 노치 안쪽)
const SAT_PX_SHOWN = SAT_GAP;    // 자리 잡았을 때
const SAT_SNAP = 26;             // 물줄기가 끊어지는 거리
const SAT_PULL_OUT = 4.2;        // 나올 때 큰 노치가 끌려가는 최대 거리(px)
const SAT_PULL_IN = 2.8;         // 들어갈 때
const SAT_DROP_MS = { out: 1500, in: 1300 };
const SAT_NECK_BACK = 14;        // 물줄기가 큰 노치 안쪽으로 파고드는 길이(노치 뒤에 가려져 있다)
const SAT_NECK_OVERLAP = 8;      // 물방울 안쪽으로 겹치는 길이(필터가 둘을 이어 붙이도록)

const _c01 = (x) => Math.max(0, Math.min(1, x));
const _lerp = (a, b, t) => a + (b - a) * t;
const _smooth = (t) => { t = _c01(t); return t * t * (3 - 2 * t); };
const _inQ = (t) => t * t;
const _outQ = (t) => 1 - (1 - t) * (1 - t);

// 같은 쪽의 바깥 자리(rank 1)는 더 멀리 나가야 한다: 계획은 그대로 'q'(큰 노치 기준 거리)로 짜고, 실제 거리 p 는 q 에 off 를 서서히 더해 구한다
const satMapP = (q, off) => (off ? q + off * _smooth((q - SAT_PX_HIDDEN) / (SAT_PX_SHOWN - SAT_PX_HIDDEN)) : q);
function satUnmapP(p, off) {
  if (!off) return p;
  let lo = Math.min(p, p - off), hi = Math.max(p, p - off);          // satMapP 는 q 에 대해 늘기만 하므로 이분법으로 푼다(고정점 반복은 바깥 자리에서 두 값을 오가며 수렴하지 않았다)
  for (let i = 0; i < 30; i++) {
    const mid = (lo + hi) / 2;
    if (satMapP(mid, off) < p) lo = mid; else hi = mid;
  }
  return (lo + hi) / 2;
}

// u(0~1) -> { p, pull, thick }
function satPlanOut(p0) {
  const A = 0.15, B = 0.4;                        // A: 노치 안쪽에서 나옴 / B: 물줄기가 끊어지는 순간
  const pA = Math.max(p0, -6);
  return (u) => {
    let p;
    if (u < A) p = _lerp(p0, pA, _inQ(u / A));
    else if (u < B) p = _lerp(pA, SAT_SNAP, _outQ((u - A) / (B - A)));
    else { const t = (u - B) / (1 - B); p = SAT_PX_SHOWN + (SAT_SNAP - SAT_PX_SHOWN) * Math.exp(-3.4 * t) * Math.cos(2 * Math.PI * 1.15 * t); }
    let pull, thick;
    if (u < B) {
      pull = SAT_PULL_OUT * _smooth((p + 2) / (SAT_SNAP + 2));                       // 늘어난 만큼 큰 노치가 끌려온다
      thick = _c01((p + 14) / 10) * (1 - 0.88 * _smooth(p / SAT_SNAP));              // 나오면서 굵게 이어지고, 늘어날수록 가늘어진다
    } else {
      const t = (u - B) / (1 - B);
      pull = SAT_PULL_OUT * Math.exp(-1.8 * t) * Math.cos(2 * Math.PI * 2.5 * t);    // 끊어지면 놓여서 좌우로 여러 번 흔들리며 잦아든다
      thick = 0.12 * (1 - _smooth((u - B) / 0.06));                                  // 가늘어진 물줄기가 툭 끊어진다
    }
    return { p, pull, thick };
  };
}
function satPlanIn(p0) {
  const A = 0.25, B = 0.5;                        // A: 끌리듯 다가옴 / B: 안으로 다 들어간 순간
  const pA = Math.min(p0, 6);
  return (u) => {
    let p;
    if (u < A) p = _lerp(p0, pA, _inQ(u / A));
    else if (u < B) p = _lerp(pA, SAT_PX_HIDDEN, _inQ((u - A) / (B - A)));
    else p = SAT_PX_HIDDEN;
    let pull, thick;
    if (u < B) {
      pull = SAT_PULL_IN * _smooth((16 - p) / 14);                                   // 다가올수록 큰 노치가 그쪽으로 당겨진다
      thick = _smooth((16 - p) / 12) * (1 - _smooth((-6 - p) / 14));                 // 가까워지면 물줄기가 생기고, 안으로 들어가면 사라진다
    } else {
      const t = (u - B) / (1 - B);
      pull = SAT_PULL_IN * Math.exp(-1.8 * t) * Math.cos(2 * Math.PI * 2.0 * t);      // 흡수된 뒤 큰 노치가 출렁인다
      thick = 0;
    }
    return { p, pull, thick };
  };
}

const satAnims = new Map();       // slot -> { plan, t0, total, kind, sway }
let satRaf = 0;

function satSetPx(slot, px) {
  slot.px = px;
  const e = satEls(slot);
  if (e.layer) e.layer.style.setProperty('--px', `${px.toFixed(2)}px`);
  if (e.wrap) e.wrap.style.setProperty('--px', `${px.toFixed(2)}px`);
}
function satNeckReset(slot) {
  const e = satEls(slot);
  if (e.neck) { e.neck.style.width = ''; e.neck.style.scale = ''; e.neck.style.translate = ''; }
}

// 시작: kind 'out' | 'in'. sway=false 면 큰 노치는 끌려가거나 흔들리지 않는다(노치가 펼쳐지는 중에 들어갈 때).
function satDroplet(kind, slot, sway) {
  const e = satEls(slot);
  if (!e.layer) return;
  const off = Math.max(0, (slot.shownPx || SAT_PX_SHOWN) - SAT_PX_SHOWN);          // 같은 쪽 바깥 자리: 더 멀리 나간다
  const final = kind === 'out' ? SAT_PX_SHOWN + off : SAT_PX_HIDDEN;
  if (typeof PREF !== 'undefined' && PREF.animOff) { satAnims.delete(slot); satSetPx(slot, final); satNeckReset(slot); return; }
  const p0 = Number.isFinite(slot.px) ? slot.px : (kind === 'out' ? SAT_PX_HIDDEN : SAT_PX_SHOWN + off);
  const q0 = satUnmapP(p0, off);
  const base = kind === 'out' ? satPlanOut(q0) : satPlanIn(q0);
  const plan = off ? (u) => { const r = base(u); return Object.assign({}, r, { p: satMapP(r.p, off) }); } : base;
  satAnims.set(slot, { plan, t0: performance.now(), total: SAT_DROP_MS[kind] / ((typeof PREF !== 'undefined' && PREF.rate) || 1), kind, sway: sway !== false, final });
  if (!satRaf) satRaf = requestAnimationFrame(satStep);
}

// 큰 노치 옆면 마스크 확장(--goo-pad): 물줄기가 움직이는 동안(anim)은 -2px 로 즉시(구멍이 노치보다 양옆 2px 좁아 물줄기 뿌리가 노치 가장자리 밑으로 2px 겹친다: 0 이면 두 레이어의 가장자리가 만나는 자리에 머리카락 같은 틈과 모서리 쐐기가 보였다), 자리 잡으면 8px 로 0.3초에 걸쳐 천천히(모서리 그림자 보정)
function gooPad(anim) {
  const st = document.documentElement.style;
  st.setProperty('--goo-dur', anim ? '0s' : '0.3s');
  st.setProperty('--goo-pad', anim ? '-2px' : '8px');
}

// 큰 노치의 실루엣(.goo-body)은 물줄기가 '자리 잡은 접힌 노치'와 이어지는 동안에만 그린다.
// 실루엣은 접힌 노치의 목표 폭(--island-w)으로 고정돼 있어서, 펼친 노치를 접는 중에는 진짜 노치가 스프링으로 목표보다 잠깐 좁아질 때(탄성 설정)
// 양옆으로 2~3px 씩 검게 비어져 나왔다(보조 노치가 들어가던 중에 접으면 레이어가 아직 켜져 있어 그대로 보였다). 펼쳐져 있거나 아직 줄어드는 중이면 숨긴다.
let satBodyLive = null;
function satBodyOn(on) {
  if (on === satBodyLive) return;
  satBodyLive = on;
  document.documentElement.classList.toggle('goo-live', on);
}

function satStep(now) {
  gooPad(!!satAnims.size);
  satBodyOn(satAnims.size > 0 && satCollapsedView(satLastView || view) && performance.now() >= satReadyAt);      // 물줄기가 이어지는 동안은 옆면을 비우지 않는다(뿌리가 끊기지 않게). 0 으로 가는 것은 즉시(전환 없이): 0.3초 전환이 걸리면 알약이 나오는 첫 순간에 마스크가 남아 물줄기 뿌리가 잘린다
  const res = new Map();
  let dx = 0;                                           // 큰 노치의 화면 기준 가로 이동량(오른쪽 +)
  for (const [slot, a] of satAnims) {
    const u = Math.min(1, (now - a.t0) / a.total);
    const r = a.plan(u);
    // 큰 노치가 당겨지는 쪽 옆면의 물줄기 뿌리가 부푼다(둥근 덩어리): 당겨진 만큼 + 물줄기가 굵을수록
    const pullHere = a.sway ? Math.max(0, r.pull) : 0;
    const br = pullHere > 0.15 || r.thick > 0.03 ? Math.min(13, pullHere * 2.3 + r.thick * 3.5) : 0;
    res.set(slot, { u, r, a, br });
    if (a.sway) dx += (slot.side === 'l' ? -1 : 1) * r.pull;
  }
  // 큰 노치는 한 번에 한 값으로 움직이고, 몸통·가림 영역·물줄기도 같은 값을 쓴다 (한 덩어리)
  island.style.translate = dx ? `${dx.toFixed(2)}px 0` : '';
  // 큰 노치의 테두리 띠: 물줄기/보조 노치가 닿은 자리를 비우고(한 덩어리), 움직이는 동안 옆 띠를 흐리게 한다
  // 선을 비우는 구멍은 '지금 실제로 물줄기가 이어져 있는 동안, 그 폭'에만 낸다. 접힌 노치의 옆면 직선은 y=10~17px 로 짧아서, 구멍이 크거나 물줄기가 끊어진 뒤에도 남아 있으면
  // 옆면 선이 통째로 사라진 것처럼 보였다. 큰 노치가 펼쳐지는 중(sway=false)에는 물줄기가 없으므로 열지 않는다.
  let holeR = -6, holeL = -6;
  for (const [slot, st] of res) {
    if (!st.a.sway) continue;
    let r = st.r.thick > 0.03 ? st.r.thick * 8 + 2 : -6;
    // (부푼 덩어리 때문에는 열지 않는다: 큰 노치가 출렁이는 동안 양쪽에서 번갈아 생겼다 사라져 옆면 선이 깜빡이며 잘려 보였다)
    if (slot.side === 'l') holeL = Math.max(holeL, r); else holeR = Math.max(holeR, r);
  }
  island.style.setProperty('--rim-hr', `${holeR.toFixed(1)}px`);
  island.style.setProperty('--rim-hl', `${holeL.toFixed(1)}px`);
  island.style.setProperty('--rim-side', satAnims.size ? '0.3' : '1');
  for (const slot of satSlots) {
    const e = satEls(slot);
    if (!e.layer) continue;
    const layerDx = (slot.side === 'l' ? -1 : 1) * dx;       // 왼쪽 레이어는 뒤집혀 있어서 레이어 안의 값은 화면과 부호가 반대다
    const px = `${layerDx.toFixed(2)}px`;
    const body = e.layer.querySelector('.goo-body');
    if (body) body.style.translate = layerDx ? `${px} 0` : '';
    if (layerDx) { e.layer.style.setProperty('--hole-dx', px); if (e.wrap) e.wrap.style.setProperty('--hole-dx', px); }
    else { e.layer.style.removeProperty('--hole-dx'); if (e.wrap) e.wrap.style.removeProperty('--hole-dx'); }
    const st = res.get(slot);
    if (!st) { if (e.neck) { e.neck.style.translate = ''; } e.layer.style.removeProperty('--br'); continue; }
    satSetPx(slot, st.r.p);
    e.layer.style.setProperty('--br', `${st.br.toFixed(2)}px`);
    e.layer.style.setProperty('--bdx', px);
    // 물줄기: 큰 노치 옆면(노치와 같이 움직임)에서 보조 노치의 안쪽 끝까지 이어 붙인다
    const len = Math.max(0, st.r.p + SAT_NECK_OVERLAP + SAT_NECK_BACK - layerDx);
    if (e.neck) {
      e.neck.style.translate = layerDx ? `${px} 0` : '';
      e.neck.style.width = `${len.toFixed(1)}px`;
      e.neck.style.scale = `1 ${(Math.max(0, st.r.thick) * 1.1).toFixed(3)}`;
    }
  }
  for (const [slot, st] of res) {
    if (st.u >= 1) { satAnims.delete(slot); satSetPx(slot, st.a.final); satNeckReset(slot); }
  }
  if (satAnims.size) { satRaf = requestAnimationFrame(satStep); return; }
  satRaf = 0;
  gooPad(false);
  satBodyOn(false);
  island.style.translate = '';
  island.style.removeProperty('--rim-hr'); island.style.removeProperty('--rim-hl'); island.style.removeProperty('--rim-side');
  for (const slot of satSlots) {
    const e = satEls(slot);
    const body = e.layer && e.layer.querySelector('.goo-body');
    if (body) body.style.translate = '';
    if (e.layer) { e.layer.style.removeProperty('--hole-dx'); e.layer.style.removeProperty('--br'); e.layer.style.removeProperty('--bdx'); }
    if (e.wrap) e.wrap.style.removeProperty('--hole-dx');
  }
}

// 클릭 가능 영역(SetWindowRgn)에 보조 노치를 포함시킨다 (큰 노치 가운데 기준 좌우로 얼마나 나가는지)
// 들어가는 중(slot.keepUntil 전까지)에도 영역을 유지한다: 큰 노치가 펼쳐지며 영역이 먼저 줄어들면, 아직 노치 쪽으로 움직이는 물방울이 영역 경계에 잘린다.
const satHolds = (s) => s.shown || performance.now() < (s.keepUntil || 0);
// 알약이 좁아질 때 영역(SetWindowRgn)을 새 폭으로 바로 줄이면, 아직 줄어드는 중인 알약의 끝이 잘린 모양으로 보인다.
// 폭 전환(island.css 의 .rs, 0.45초)이 끝날 때까지 이전 폭으로 영역을 잡고, 끝나면 다시 맞춘다.
const SAT_HOLD_MS = 700;
const satRegionW = (s) => (performance.now() < (s.holdUntil || 0) ? Math.max(s.width, s.holdW) : s.width);
function satHoldWidth(slot, from) {
  const ms = Math.max(SAT_HOLD_MS, satScale(SAT_HOLD_MS));          // 애니메이션을 빠르게 해도 CSS 의 폭 전환 시간보다 짧아지지 않게
  slot.holdW = performance.now() < slot.holdUntil ? Math.max(slot.holdW, from) : from;
  slot.holdUntil = performance.now() + ms;
  clearTimeout(slot.holdTimer);
  slot.holdTimer = setTimeout(() => scheduleRegion(true), ms + 40);
}
// side 쪽에서 큰 노치 옆면으로부터 가장 멀리 나가는 거리 (없으면 -1)
function satExtent(side) {
  let m = -1;
  for (const s of satSlots) if (s.side === side && satHolds(s)) m = Math.max(m, (s.shownPx || SAT_GAP) + satRegionW(s));
  return m;
}
function satRegionRight(g, pad) {
  const ext = satExtent('r');
  if (ext < 0) return 0;
  return (window.innerWidth + g.w) / 2 + ext + pad;
}
function satRegionLeft(g, pad) {
  const ext = satExtent('l');
  if (ext < 0) return Infinity;
  return (window.innerWidth - g.w) / 2 - ext - pad;
}

function initSatellite() {
  for (const slot of satSlots) {
    const el = document.getElementById(slot.ids.sat);
    if (!el) continue;
    satEnsureCells(el);
    el.addEventListener('click', (e) => {
      e.stopPropagation();
      const cell = e.target.closest && e.target.closest('.sat-item');
      const id = slot.items[cell && cell.classList.contains('second') ? 1 : 0] || slot.id;      // 정보가 둘이면 누른 쪽의 페이지
      if (id === 'phone-call-answer') { if (typeof phoneCallAct === 'function') phoneCallAct('answer'); return; }          // 받기 / 끊기: 노치를 펼치지 않고 바로
      if (id === 'phone-call-end') { if (typeof phoneCallAct === 'function') phoneCallAct('end'); return; }
      if (id === 'notif') { satNotifOpen(); return; }      // 알림 동그라미: 누르면 윈도우 알림 센터가 열리고 동그라미는 사라진다
      if (!/^phone/.test(id) && typeof phoneS !== 'undefined') phoneS.noAutoUntil = Date.now() + 900;          // 다른 보조 노치를 눌러 펼쳤다: 새 사진 알림이 이 펼침을 가로채 휴대폰 탭을 열지 않게
      if (typeof triggerExpand === 'function') triggerExpand();
      if (id === 'timer' || id === 'stopwatch') { tmrSetMode(id); setPage('timer'); }
      else if (/^perf/.test(id)) setPage('perf');
      else if (/^phone/.test(id)) setPage('phone');
      else if (id === 'weather') setPage('weather');
      else if (id === 'dday') setPage('agenda');
      else setPage(id === 'pomo' ? 'pomo' : 'music');
    });
  }
  setInterval(() => renderSat(), 1000);      // 시계/타이머 글자 갱신 (값이 같으면 DOM 을 건드리지 않는다)
}
