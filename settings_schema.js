// SPDX-License-Identifier: PolyForm-Noncommercial-1.0.0
// Copyright (c) 2026 Flirty_BananaMilk — 상업적 이용 금지, 자세한 내용은 LICENSE
// ========================================================
// 설정 항목 정의 (설정 창이 이걸 보고 화면을 만든다). 항목을 추가하려면 여기에 한 줄만 넣으면 된다.
//   path: 'settings' | 'pomo' | 'water'  (data.json 의 섹션)   key: 'a.b' 처럼 점으로 중첩 가능
//   type: toggle | slider | seg | button | info | custom
//   enabledIf(data): false 면 흐리게 하고 못 건드리게 한다
// 기본값(def)은 app.js 의 DEFAULT_STORE 와 같아야 한다 (테스트가 둘을 비교한다).
// ========================================================
const L = (ko, en) => ({ ko, en });
const pct = (v) => `${v}%`;
const ms = (v) => (v >= 1000 ? `${(v / 1000).toFixed(v % 1000 ? 1 : 0)}초` : `${v}ms`);
const msEn = (v) => (v >= 1000 ? `${(v / 1000).toFixed(v % 1000 ? 1 : 0)}s` : `${v}ms`);

const SETTINGS_PAGES = [
  {
    id: 'general', icon: 'sliders', title: L('일반', 'General'),
    sections: [
      { title: L('기본', 'Basics'), items: [
        { id: 'lang', type: 'seg', path: 'settings', key: 'lang', def: 'ko', label: L('언어', 'Language'),
          options: [{ v: 'ko', label: L('한국어', '한국어') }, { v: 'en', label: L('English', 'English') }, { v: 'zh', label: L('简体中文', '简体中文') }, { v: 'ja', label: L('日本語', '日本語') }] },
        { id: 'autostart', type: 'toggle', special: 'autostart', label: L('윈도우 시작 시 자동 실행', 'Launch at Windows startup'), },
      ] },
      { title: L('시계', 'Clock'), items: [
        { id: 'clock24', type: 'toggle', path: 'settings', key: 'clock24', def: true, label: L('24시간제', '24-hour clock'), },
        { id: 'clockSeconds', type: 'toggle', path: 'settings', key: 'clockSeconds', def: false, label: L('초 표시', 'Show seconds') },
      ] },
      { title: L('전체화면', 'Fullscreen'), items: [
        { id: 'fullscreenMode', type: 'seg', path: 'settings', key: 'fullscreenMode', def: 'yield', label: L('전체화면 앱이 켜지면', 'When a fullscreen app is on'),
          options: [{ v: 'yield', label: L('노치 숨기기', 'Hide the notch') }, { v: 'show', label: L('그대로 두기', 'Keep it') }],
           },
        { id: 'hideInGames', type: 'toggle', path: 'settings', key: 'hideInGames', def: true, label: L('게임 중에는 노치 숨기기', 'Hide the notch in games'),
          desc: L('전체화면 게임을 자동으로 알아봐요.', 'Fullscreen games are detected automatically.') },
        { id: 'gameAlways', type: 'text', path: 'settings', key: 'gameAlways', def: '', placeholder: L('예: mygame.exe, emulator.exe', 'e.g. mygame.exe, emulator.exe'), indent: true, enabledIf: (d) => d.settings.hideInGames,
          label: L('항상 게임으로 볼 앱', 'Always treat as a game'),
          desc: L('실행 파일 이름을 쉼표로 구분해요.', 'Executable names, comma-separated.') },
        { id: 'gameNever', type: 'text', path: 'settings', key: 'gameNever', def: '', placeholder: L('예: obs64.exe', 'e.g. obs64.exe'), indent: true, enabledIf: (d) => d.settings.hideInGames,
          label: L('게임으로 보지 않을 앱', 'Never treat as a game'),
          desc: L('실행 파일 이름을 쉼표로 구분해요.', 'Executable names, comma-separated.') },
      ] },
      { title: L('앱', 'App'), items: [
        { id: 'restart', type: 'button', action: 'restart', label: L('앱 재시작', 'Restart app'), btn: L('재시작', 'Restart'),
          desc: L('설정이 이상하게 적용될 때 다시 시작해 보세요.', 'Try this if something does not look right.') },
      ] },
    ],
  },
  {
    id: 'media', icon: 'music', title: L('가사·미디어', 'Lyrics & Media'),
    sections: [
      { title: L('가사', 'Lyrics'), items: [
        { id: 'lyricsOn', type: 'toggle', path: 'settings', key: 'lyricsOn', def: true, label: L('가사 표시', 'Show lyrics'), },
        { id: 'wordSync', type: 'toggle', path: 'settings', key: 'wordSync', def: true, label: L('단어 단위 하이라이트', 'Word-by-word highlight'), enabledIf: (d) => d.settings.lyricsOn },
        { id: 'lyricSize', type: 'slider', path: 'settings', key: 'lyricSize', def: 100, min: 70, max: 140, step: 5, fmt: pct,
          label: L('가사 글자 크기', 'Lyric size'), enabledIf: (d) => d.settings.lyricsOn },
        { id: 'lyricOffset', type: 'slider', path: 'settings', key: 'lyricOffset', def: 0, min: -2000, max: 2000, step: 50,
          fmt: (v) => (v > 0 ? '+' : '') + v + ' ms', label: L('가사 싱크 보정', 'Lyric sync offset'),
          desc: L('가사가 늦으면 +, 빠르면 −', '+ if lyrics are late, − if early.'),
          enabledIf: (d) => d.settings.lyricsOn },
        { id: 'lyricGlow', type: 'toggle', path: 'settings', key: 'lyricGlow', def: true, label: L('가사 글로우', 'Lyric glow'),
          desc: L('지금 부르는 단어에 은은한 빛을 줘요.', 'A soft glow on the word being sung.'), enabledIf: (d) => d.settings.lyricsOn },
        { id: 'clearCache', type: 'button', action: 'clearCache', label: L('가사 캐시 지우기', 'Clear lyric cache'), btn: L('지우기', 'Clear'),
          desc: L('찾은 가사와 “없음” 결과를 모두 지우고, 다음에 다시 찾아요.', 'Forgets found lyrics and “not found” results.') },
      ] },
      { title: L('시각 효과', 'Visuals'), items: [
        { id: 'visualizer', type: 'toggle', path: 'settings', key: 'visualizer', def: true, label: L('음악 비주얼라이저', 'Music visualizer'),
          desc: L('PC 소리에 맞춰 움직이는 막대예요. 끄면 CPU를 아껴요.', 'Bars that follow system audio. Off saves CPU.') },
        { id: 'vizGain', type: 'slider', indent: true, path: 'settings', key: 'vizGain', def: 100, min: 50, max: 200, step: 10, fmt: pct, label: L('비주얼라이저 민감도', 'Visualizer sensitivity'),
          enabledIf: (d) => d.settings.visualizer },
        { id: 'artGlow', type: 'toggle', path: 'settings', key: 'artGlow', def: true, label: L('앨범 색 배경빛', 'Album-colored glow'), },
        { id: 'glowStrength', type: 'slider', indent: true, path: 'settings', key: 'glowStrength', def: 100, min: 30, max: 160, step: 10, fmt: pct, label: L('배경빛 세기', 'Glow strength'),
          enabledIf: (d) => d.settings.artGlow },
      ] },
      { title: L('곡 알림', 'Track pop-ups'), items: [
        { id: 'n_track', type: 'toggle', path: 'settings', key: 'notify.track', def: true, label: L('곡이 바뀔 때 표시', 'Peek when the track changes'), },
        { id: 'mediaKeys', type: 'toggle', path: 'settings', key: 'mediaKeys', def: true, label: L('미디어 키를 누르면 곡 표시', 'Show the track on media keys'), },
        { id: 'upNext', type: 'toggle', path: 'settings', key: 'upNext', def: true, label: L('다음 곡 미리 보기 (Cider)', 'Up next (Cider)'),
           },
        { id: 'upNextSec', type: 'slider', indent: true, path: 'settings', key: 'upNextSec', def: 12, min: 5, max: 40, step: 1, fmt: (v) => `${v}초 전`, fmtEn: (v) => `${v}s before the end`,
          label: L('미리 보기 시점', 'When to show it'), enabledIf: (d) => d.settings.upNext },
      ] },
      { title: L('다른 앱의 음악', 'Other apps'), items: [
        { id: 'smtcOn', type: 'toggle', path: 'settings', key: 'smtcOn', def: true, label: L('다른 앱의 재생 정보 표시', 'Show media from other apps'),
          desc: L('Spotify·브라우저 같은 앱의 음악을 보여 주고 제어해요.', 'Shows and controls music from Spotify, browsers and more.') },
        { id: 'mediaPriority', type: 'seg', path: 'settings', key: 'mediaPriority', def: 'auto', label: L('둘 다 재생 중일 때', 'When both are playing'),
          options: [{ v: 'auto', label: L('보던 쪽 유지', 'Keep current') }, { v: 'cider', label: L('Cider 우선', 'Prefer Cider') }, { v: 'other', label: L('다른 앱 우선', 'Prefer other')}],
          enabledIf: (d) => d.settings.smtcOn },
        { id: 'extLyrics', type: 'toggle', path: 'settings', key: 'extLyrics', def: true, label: L('외부 가사 검색', 'Search lyrics online'),
          desc: L('Cider가 아닌 앱의 곡 제목·아티스트·길이를 가사 서비스에 보내 가사를 찾아요.', 'Sends the title, artist and length of non-Cider tracks to lyric services.'),
          enabledIf: (d) => d.settings.smtcOn },
        { id: 'extApple', type: 'toggle', path: 'settings', key: 'extApple', def: true, label: L('Apple Music (Cider 경유)', 'Apple Music (via Cider)'),
          desc: L('Cider가 켜져 있으면 Apple Music 가사(단어 싱크)를 Cider에서 받아 와요.', 'With Cider running, fetches word-synced Apple Music lyrics through it.'), indent: true,
          enabledIf: (d) => d.settings.smtcOn && d.settings.extLyrics },
        { id: 'extNetease', type: 'toggle', path: 'settings', key: 'extNetease', def: true, label: L('NetEase', 'NetEase'),
          desc: L('단어 싱크가 있는 곡이 많고 한·일·중 곡에 강해요.', 'Often has word-level sync; strong for Asian songs.'), indent: true,
          enabledIf: (d) => d.settings.smtcOn && d.settings.extLyrics },
        { id: 'extLrclib', type: 'toggle', path: 'settings', key: 'extLrclib', def: true, label: L('LRCLIB', 'LRCLIB'),
          desc: L('오픈 가사 DB예요. 서양권 곡에 강해요.', 'Open lyrics database; strong for Western songs.'), indent: true,
          enabledIf: (d) => d.settings.smtcOn && d.settings.extLyrics },
      ] },
    ],
  },
  {
    id: 'notify', icon: 'bell', title: L('알림', 'Notifications'),
    sections: [
      { title: L('시스템', 'System'), items: [
        { id: 'n_volume', type: 'toggle', path: 'settings', key: 'notify.volume', def: true, label: L('볼륨', 'Volume') },
        { id: 'n_brightness', type: 'toggle', path: 'settings', key: 'notify.brightness', def: true, label: L('밝기', 'Brightness') },
        { id: 'n_power', type: 'toggle', path: 'settings', key: 'notify.power', def: true, label: L('충전기 연결/해제', 'Charger plugged / unplugged') },
        { id: 'n_battery_low', type: 'toggle', path: 'settings', key: 'notify.battery_low', def: true, label: L('배터리 부족', 'Low battery') },
        { id: 'n_net', type: 'toggle', path: 'settings', key: 'notify.net', def: true, label: L('인터넷 연결/끊김', 'Internet connected / lost') },
        { id: 'n_audio', type: 'toggle', path: 'settings', key: 'notify.audio_device', def: true, label: L('헤드폰·오디오 출력 변경', 'Headphones / audio output') },
      ] },
      { title: L('키보드', 'Keyboard'), items: [
        { id: 'n_caps', type: 'toggle', path: 'settings', key: 'notify.caps', def: true, label: L('Caps Lock', 'Caps Lock') },
        { id: 'n_num', type: 'toggle', path: 'settings', key: 'notify.num', def: true, label: L('Num Lock', 'Num Lock') },
        { id: 'n_scroll', type: 'toggle', path: 'settings', key: 'notify.scroll', def: true, label: L('Scroll Lock', 'Scroll Lock') },
        { id: 'n_insert', type: 'toggle', path: 'settings', key: 'notify.insert', def: true, label: L('Insert 키', 'Insert key'),
           },
        { id: 'n_lang', type: 'toggle', path: 'settings', key: 'notify.lang', def: true, label: L('입력 언어 전환', 'Input language') },
      ] },
      { title: L('이어버드·무선 기기', 'Earbuds & wireless devices'), items: [
        { id: 'n_buds', type: 'toggle', path: 'settings', key: 'notify.buds', def: true, label: L('이어버드 연결', 'Earbuds connected') },
        { id: 'n_buds_low', type: 'toggle', path: 'settings', key: 'notify.buds_low', def: true, label: L('이어버드 배터리 부족', 'Earbuds low battery') },
        { id: 'n_buds_alert', type: 'toggle', path: 'settings', key: 'notify.buds_alert', def: true, label: L('이어버드 충전 중지 경고', 'Earbuds charging-stopped warning'),
          desc: L('땀이나 얼룩으로 충전이 멈추면 알려 줘요. “충전 상태·경고 항상 받기”가 필요해요.', 'Warns when sweat or a stain stops charging. Needs “Always watch charging status & warnings”.'),
          enabledIf: (d) => d.settings.budsWatch },
        { id: 'n_bt_low', type: 'toggle', path: 'settings', key: 'notify.bt_low', def: true, label: L('다른 무선 기기 배터리 부족', 'Other wireless devices low battery'),
          enabledIf: (d) => d.settings.btDevices },
      ] },
      { title: L('표시 방식', 'Behavior'), items: [
        { id: 'peekDur', type: 'slider', path: 'settings', key: 'peekDur', def: 3200, min: 1000, max: 8000, step: 200, fmt: ms, fmtEn: msEn, label: L('알림 표시 시간', 'Alert duration'), },
        { id: 'testNotify', type: 'button', action: 'testNotify', label: L('테스트 알림', 'Send a test alert'), btn: L('보내기', 'Send') },
      ] },
      { title: L('알림음', 'Alert sound'), items: [
        { id: 'sound', type: 'toggle', path: 'settings', key: 'sound', def: true, label: L('알림음', 'Alert sound'),
          desc: L('포모도로 종료, 물 마시기 알림 등에서 소리를 내요.', 'Play a chime for the Pomodoro timer and water reminders.') },
        { id: 'soundType', type: 'seg', path: 'settings', key: 'soundType', def: 'system', label: L('알림음 종류', 'Alert sound type'), indent: true, enabledIf: (d) => d.settings.sound,
          options: [{ v: 'system', label: L('윈도우 소리', 'Windows sound') }, { v: 'custom', label: L('내 파일', 'My file') }], },
        { id: 'soundSystem', type: 'select', optionsFrom: 'systemSounds', path: 'settings', key: 'soundSystem', def: 'Windows Proximity Notification.wav', indent: true, enabledIf: (d) => d.settings.sound && d.settings.soundType !== 'custom',
          label: L('윈도우 알림음', 'Windows sound'),
           },
        { id: 'soundVolume', type: 'slider', path: 'settings', key: 'soundVolume', def: 80, min: 10, max: 200, step: 5, fmt: pct, label: L('알림음 크기', 'Alert volume'), indent: true, enabledIf: (d) => d.settings.sound,
          desc: L('윈도우 음량과 별개예요.', 'Separate from the Windows volume.') },
        { id: 'soundFile', type: 'text', path: 'settings', key: 'soundFile', def: '', wide: true, placeholder: L('예: C:\\Sounds\\ding.wav', 'e.g. C:\\Sounds\\ding.wav'), indent: true, enabledIf: (d) => d.settings.sound && d.settings.soundType === 'custom',
          label: L('알림음 파일 (.wav)', 'Sound file (.wav)'),
          desc: L('.wav만 쓸 수 있어요 (10MB·30초까지).', '.wav only (up to 10 MB, 30 s).') },
        { id: 'pickSound', type: 'button', action: 'pickSound', indent: true, enabledIf: (d) => d.settings.sound && d.settings.soundType === 'custom', label: L('알림음 파일 고르기', 'Choose a sound file'), btn: L('찾아보기…', 'Browse…') },
        { id: 'testChime', type: 'button', action: 'testChime', indent: true, enabledIf: (d) => d.settings.sound, label: L('알림음 들어 보기', 'Listen to the alert'), btn: L('재생', 'Play') },
      ] },
      { title: L('윈도우 앱 알림', 'Windows app notifications'), items: [
        { id: 'winNotify', type: 'toggle', path: 'settings', key: 'winNotify', def: false, label: L('노치 옆에 표시', 'Show beside the notch'),
          desc: L('다른 앱의 알림을 노치 옆 동그라미로 알려요. 윈도우의 알림 접근 허용이 필요해요.', 'Shows a bell circle by the notch for other apps’ alerts. Needs Windows notification access.') },
        { id: 'winNotifyIgnore', type: 'text', path: 'settings', key: 'winNotifyIgnore', def: '', placeholder: L('예: chrome, discord', 'e.g. chrome, discord'),
          label: L('알림을 무시할 앱', 'Apps to ignore'),
          desc: L('쉼표로 구분해요. 앱 이름 일부만 써도 돼요.', 'Comma-separated; part of a name is enough.'),
          indent: true, enabledIf: (d) => d.settings.winNotify },
        { id: 'winNotifyApps', type: 'custom', component: 'winApps' },
      ] },
    ],
  },
  {
    id: 'look', icon: 'palette', title: L('모양', 'Appearance'),
    sections: [
      { title: L('테마', 'Theme'), items: [
        { id: 'theme', type: 'tiles', path: 'settings', key: 'theme', def: 'black', label: L('테마', 'Theme'),
          options: [{ v: 'black', pv: 'black', label: L('검정', 'Black') }, { v: 'glass', pv: 'glass', label: L('유리', 'Glass') }, { v: 'tint', pv: 'tint', label: L('앨범 색', 'Album tint') }],
          desc: L('유리: 가장자리에 빛이 돌아요.\n앨범 색: 앨범 색으로 물들어요.', 'Glass: a rim light.\nAlbum tint: colors the notch from the album art.') },
        { id: 'glassNotch', type: 'tiles', path: 'settings', key: 'glassNotch', def: 'controls', label: L('노치 리퀴드 글래스', 'Liquid Glass notch'),
          options: [{ v: 'off', pv: 'gl-off', label: L('끔', 'Off') }, { v: 'controls', pv: 'gl-ctrl', label: L('컨트롤', 'Controls') }, { v: 'full', pv: 'gl-full', label: L('전체', 'Full') }],
          desc: L('컨트롤: 버튼이 유리가 돼요.\n전체: 노치 본체도 뒤 화면을 비춰요.', 'Controls: buttons become glass.\nFull: the whole notch also reflects the screen behind it.') },
        { id: 'glassStrength', type: 'slider', path: 'settings', key: 'glassStrength', def: 100, min: 0, max: 200, step: 10, fmt: pct, label: L('굴절 세기', 'Refraction strength'),
          indent: true, enabledIf: (d) => d.settings.glassNotch !== 'off' },
        { id: 'glassClear', type: 'slider', path: 'settings', key: 'glassClear', def: 50, min: 0, max: 100, step: 5, fmt: pct, label: L('글래스 투명도', 'Glass transparency'),
          indent: true, enabledIf: (d) => d.settings.glassNotch === 'full' },
        { id: 'captureNotch', type: 'seg', path: 'settings', key: 'captureNotch', def: 'auto', label: L('캡처·영상 녹화에서 노치', 'Notch in screenshots & video'),
          desc: L('“표시”로 하면 노치 뒤 화면이 정지돼요.', 'With “Shown”, the screen behind the notch freezes.'),
          options: [{ v: 'hide', label: L('가리기', 'Hidden') }, { v: 'auto', label: L('자동', 'Auto') }, { v: 'show', label: L('표시', 'Shown') }],
          indent: true, enabledIf: (d) => d.settings.glassNotch === 'full' },
      ] },
      { title: L('노치', 'Notch'), items: [
        { id: 'notchStyle', type: 'tiles', special: 'notchStyle', def: 'normal', label: L('접힌 노치 모양', 'Collapsed notch style'),
          options: [{ v: 'normal', pv: 'ns-normal', label: L('기본', 'Normal') }, { v: 'compact', pv: 'ns-compact', label: L('작은 노치', 'Compact') }, { v: 'slim', pv: 'ns-slim', label: L('슬림 노치', 'Slim') }],
          desc: L('작은 노치: 접힌 노치가 더 작아요.\n슬림 노치: 가는 선만 남고 올리면 펼쳐져요.', 'Compact: a smaller collapsed notch.\nSlim: a thin line; hover to expand.') },
        { id: 'slimNotch', type: 'hidden', path: 'settings', key: 'slimNotch', def: false },
        { id: 'compact', type: 'hidden', path: 'settings', key: 'compact', def: false },
        { id: 'compactClock', type: 'toggle', path: 'settings', key: 'compactClock', def: true, label: L('작은 노치에서 시계 표시', 'Clock in the compact notch'), indent: true,
          enabledIf: (d) => d.settings.compact },
        { id: 'uiScale', type: 'slider', path: 'settings', key: 'uiScale', def: 100, min: 80, max: 200, step: 5, fmt: pct,
          label: L('노치 크기', 'Notch size'), },
        { id: 'satellite', type: 'tiles', path: 'settings', key: 'satellite', def: 'full', label: L('보조 노치', 'Satellite pill'),
          options: [{ v: 'off', pv: 'sat-off', label: L('끔', 'Off') }, { v: 'timer', pv: 'sat-timer', label: L('타이머만', 'Timer only') }, { v: 'full', pv: 'sat-full', label: L('타이머+시계', 'Timer + clock') }],
          desc: L('노치 옆에 타이머와 시계를 보여 줘요.', 'Shows your timers and the time beside the notch.') },
      ] },
      { title: L('위치', 'Position'), items: [
        { id: 'monitor', type: 'monmap', path: 'settings', key: 'monitor', def: 0, label: L('노치를 띄울 모니터', 'Show the notch on'),
          descFn: 'monitors' },
        { id: 'notchPos', type: 'posmap', path: 'settings', key: 'notchPos', def: 0, label: L('노치 가로 위치', 'Notch position'),
          options: [{ v: -2, label: L('맨 왼쪽', 'Far left') }, { v: -1, label: L('왼쪽', 'Left') }, { v: 0, label: L('가운데', 'Center') }, { v: 1, label: L('오른쪽', 'Right') }, { v: 2, label: L('맨 오른쪽', 'Far right') }],
          desc: L('그림에서 노치의 가로 위치를 골라요.', 'Pick the notch\'s horizontal position on the monitor.') },
      ] },
      { title: L('탭 구성', 'Tabs'), items: [
        { id: 'tabOrder', type: 'hidden', path: 'settings', key: 'tabOrder', def: 'music,pomo,timer,water,shelf,todo,clip,agenda,launcher,sys,power,perf,weather,phone,plugins,buds' },
        { id: 'tabHidden', type: 'hidden', path: 'settings', key: 'tabHidden', def: '' },
        { id: 'tabsConfig', type: 'custom', component: 'tabs' },
        // 탭 안 버튼의 순서는 노치에서 직접 끌어 바꾼다(화면에 항목은 없고, 설정 창이 열릴 때 값을 읽도록 숨은 항목으로 둔다)
        { id: 'phoneButtons', type: 'hidden', path: 'settings', key: 'phoneButtons', def: '' },
        { id: 'powerButtons', type: 'hidden', path: 'settings', key: 'powerButtons', def: '' },
        { id: 'sysButtons', type: 'hidden', path: 'settings', key: 'sysButtons', def: '' },
        { id: 'resetButtons', type: 'button', action: 'resetButtons', label: L('탭 안의 버튼 위치', 'Button positions in tabs'), btn: L('되돌리기', 'Reset'),
          desc: L('노치의 시스템·전원·휴대폰 탭에서 버튼을 길게 눌러 끌면 위치가 바뀌어요.', 'On the notch’s System, Power or Phone tab, press, hold and drag a button.') },
        { id: 'tabDock', type: 'toggle', path: 'settings', key: 'tabDock', def: true, label: L('마우스를 올리면 탭 아이콘 표시', 'Show tab icons on hover'), },
        { id: 'tabDockDelay', type: 'slider', indent: true, path: 'settings', key: 'tabDockDelay', def: 130, min: 0, max: 800, step: 10, fmt: ms, fmtEn: msEn, enabledIf: (d) => d.settings.tabDock !== false,
          label: L('아이콘 나타나는 시간', 'Icons appear after'), desc: L('0이면 바로 바뀌어요.', '0 is instant.') },
        { id: 'tabDockLeave', type: 'slider', indent: true, path: 'settings', key: 'tabDockLeave', def: 260, min: 0, max: 2000, step: 10, fmt: ms, fmtEn: msEn, enabledIf: (d) => d.settings.tabDock !== false,
          label: L('아이콘 사라지는 시간', 'Icons disappear after'), },
        { id: 'tabDockMargin', type: 'hidden', path: 'settings', key: 'tabDockMargin', def: 10 },
      ] },
      { title: L('보조 노치에 띄울 정보', 'Info in the satellite pills'), items: [
        { id: 'satDday', type: 'toggle', path: 'settings', key: 'satDday', def: false, group: 'satwidget', tab: 'agenda', label: L('가장 가까운 D-day', 'Nearest D-day'), },
        { id: 'satWeather', type: 'toggle', path: 'settings', key: 'satWeather', def: false, group: 'satwidget', tab: 'weather', label: L('날씨', 'Weather'), },
        { id: 'satPerfCpu', type: 'toggle', path: 'settings', key: 'satPerfCpu', def: false, group: 'satwidget', tab: 'perf', label: L('CPU 사용률', 'CPU usage') },
        { id: 'satPerfMem', type: 'toggle', path: 'settings', key: 'satPerfMem', def: false, group: 'satwidget', tab: 'perf', label: L('메모리 사용률', 'Memory usage') },
        { id: 'satPerfGpu', type: 'toggle', path: 'settings', key: 'satPerfGpu', def: false, group: 'satwidget', tab: 'perf', label: L('GPU 사용률', 'GPU usage'), },
        { id: 'satPerfNet', type: 'toggle', path: 'settings', key: 'satPerfNet', def: false, group: 'satwidget', tab: 'perf', label: L('네트워크 속도', 'Network speed'), },
        { id: 'satPhoneBatt', type: 'toggle', path: 'settings', key: 'satPhoneBatt', def: false, group: 'satwidget', tab: 'phone', label: L('폰 배터리 잔량', 'Phone battery') },
        { id: 'satPhoneMissed', type: 'toggle', path: 'settings', key: 'satPhoneMissed', def: false, group: 'satwidget', tab: 'phone', label: L('부재중 전화 수', 'Missed calls'),
          desc: L('부재중 전화가 있을 때만 나타나요.', 'Only shows while there are missed calls.') },
        { id: 'satWarn', type: 'custom', component: 'satWarn' },
      ] },
    ],
  },
  {
    id: 'anim', icon: 'sparkle', title: L('애니메이션', 'Animation'),
    sections: [
      { title: L('미리보기', 'Preview'), items: [
        { id: 'animPreview', type: 'custom', component: 'animPreview' },
      ] },
      { title: L('노치', 'Notch'), items: [
        { id: 'animPreset', type: 'seg', special: 'animPreset', label: L('프리셋', 'Preset'),
          options: [{ v: 'off', label: L('끔', 'Off') }, { v: 'minimal', label: L('최소', 'Minimal') }, { v: 'normal', label: L('보통', 'Normal') }, { v: 'lively', label: L('화려', 'Lively') }, { v: 'custom', label: L('직접', 'Custom'), disabled: true }],
          desc: L('아래 항목을 바꾸면 “직접”이 돼요.', 'Changing the options below switches to “Custom”.') },
        { id: 'animSpeed', type: 'slider', path: 'settings', key: 'animSpeed', def: 100, min: 50, max: 200, step: 10, fmt: (v) => `${(v / 100).toFixed(1)}×`,
          label: L('속도', 'Speed'), enabledIf: (d) => !d.settings.animOff },
        { id: 'bounce', type: 'slider', path: 'settings', key: 'bounce', def: 100, min: 0, max: 200, step: 10, fmt: pct,
          label: L('튕김', 'Bounce'), enabledIf: (d) => !d.settings.animOff },
        { id: 'entrance', type: 'toggle', path: 'settings', key: 'entrance', def: true, label: L('항목이 차례로 나타나는 연출', 'Staggered entrance'),
          desc: L('페이지가 열릴 때 글자·버튼이 하나씩 떠올라요.', 'Items rise in one after another when a page opens.'), enabledIf: (d) => !d.settings.animOff },
        { id: 'pageAnim', type: 'tiles', path: 'settings', key: 'pageAnim', def: 'slide', label: L('페이지 전환', 'Page transition'),
          options: [{ v: 'slide', pv: 'pg-slide', label: L('밀면서 전환', 'Slide') }, { v: 'fade', pv: 'pg-fade', label: L('페이드', 'Fade') }],
          desc: L('밀면서 전환: 옆에서 밀려 들어와요.\n페이드: 제자리에서 서서히 바뀌어요.', 'Slide: the new page moves in from the side.\nFade: it changes in place.'), enabledIf: (d) => !d.settings.animOff },
        { id: 'animOff', type: 'hidden', path: 'settings', key: 'animOff', def: false },      // 프리셋 “끔”이 바꾸는 값(화면에는 따로 항목을 두지 않는다)
      ] },
      { title: L('펼침/접힘', 'Expand & collapse'), items: [
        { id: 'hoverDelay', type: 'slider', path: 'settings', key: 'hoverDelay', def: 0, min: 0, max: 800, step: 50, fmt: ms, fmtEn: msEn,
          label: L('마우스를 올린 뒤 펼침 지연', 'Delay before expanding on hover'), desc: L('실수로 스칠 때 펼쳐지는 것을 막아 줘요.', 'Avoids expanding when the cursor just passes by.') },
        { id: 'collapseDelay', type: 'slider', path: 'settings', key: 'collapseDelay', def: 850, min: 200, max: 2500, step: 50, fmt: ms, fmtEn: msEn,
          label: L('마우스를 뗀 뒤 접힘 지연', 'Delay before collapsing'), },
        { id: 'idleMin', type: 'slider', path: 'settings', key: 'idleMin', def: 2, min: 1, max: 10, step: 1, fmt: (v) => `${v}분`, fmtEn: (v) => `${v} min`,
          label: L('일시정지 후 시계로 돌아가기까지', 'Return to the clock after pausing'), },
      ] },
      { title: L('설정 창', 'Settings window'), items: [
        { id: 'setAnim', type: 'toggle', path: 'settings', key: 'setAnim', def: true, label: L('애니메이션', 'Animation'),
          desc: L('이 설정 창의 움직임만 켜고 꺼요. 노치 애니메이션과는 별개예요.', 'Only this window’s own motion. Independent of the notch animation settings above.') },
        { id: 'setAnimSpeed', type: 'slider', indent: true, path: 'settings', key: 'setAnimSpeed', def: 100, min: 50, max: 200, step: 10, fmt: (v) => `${(v / 100).toFixed(1)}×`,
          label: L('속도', 'Speed'),
          enabledIf: (d) => d.settings.setAnim !== false },
      ] },
    ],
  },
  {
    id: 'tools', icon: 'clip', title: L('클립보드·일정·날씨', 'Clipboard, Agenda & Weather'),
    nav: L('클립보드·일정·날씨', 'Clip, Agenda, Weather'),
    sections: [
      { title: L('클립보드 기록', 'Clipboard history'), tab: 'clip', items: [
        { id: 'clipboardOn', type: 'toggle', path: 'settings', key: 'clipboardOn', def: false, label: L('클립보드 기록 사용', 'Keep a clipboard history'),
          desc: L('복사한 글을 클립보드 페이지에 모아요. 메모리에만 있고 저장하지 않아요.', 'Collects what you copy on the Clipboard page. Kept in memory only, never saved.') },
        { id: 'clipClearNow', type: 'button', indent: true, action: 'clipClear', label: L('기록 모두 지우기', 'Clear history now'), btn: L('지우기', 'Clear'), enabledIf: (d) => d.settings.clipboardOn },
      ] },
      { title: L('캘린더 (읽기 전용)', 'Calendar (read-only)'), tab: 'agenda', items: [
        { id: 'calendarUrl', type: 'text', path: 'settings', key: 'calendarUrl', def: '', placeholder: L('iCal(.ics) 주소 또는 파일 경로', 'iCal (.ics) address or file path'), wide: true,
          label: L('캘린더 주소', 'Calendar address'),
          desc: L('구글 캘린더의 “iCal 형식의 비공개 주소”를 붙여 넣으세요. 남에게 공개하지 마세요.', 'Paste your Google Calendar “Secret address in iCal format”. Keep it private.') },
        { id: 'calendarRemindMin', type: 'slider', path: 'settings', key: 'calendarRemindMin', def: 10, min: 1, max: 60, step: 1, fmt: (v) => `${v}분 전`, fmtEn: (v) => `${v} min before`,
          label: L('일정 알림 시점', 'Remind me'), enabledIf: (d) => !!String(d.settings.calendarUrl || '').trim() },
        { id: 'agendaView', type: 'tiles', path: 'settings', key: 'agendaView', def: 'list', label: L('일정 보기 방식', 'Agenda view'),
          options: [{ v: 'list', pv: 'ag-list', label: L('목록', 'List') }, { v: 'week', pv: 'ag-week', label: L('주', 'Week') }, { v: 'month', pv: 'ag-month', label: L('월', 'Month') }],
          desc: L('주·월 보기는 지난 일정도 보여요.', 'Week and month views also show past days.'),
          enabledIf: (d) => !!String(d.settings.calendarUrl || '').trim() },
        { id: 'weekStart', type: 'seg', path: 'settings', key: 'weekStart', def: 'sun', label: L('한 주의 시작', 'Week starts on'),
          options: [{ v: 'sun', label: L('일요일', 'Sunday') }, { v: 'mon', label: L('월요일', 'Monday') }],
          enabledIf: (d) => !!String(d.settings.calendarUrl || '').trim() },
        { id: 'calendarTest', type: 'button', action: 'calendarTest', label: L('지금 불러오기', 'Load now'), btn: L('불러오기', 'Load'),
          desc: L('주소가 맞는지 확인하고 앞으로 7일의 일정 수를 알려 줘요.', 'Checks the address and reports how many events are in the next 7 days.'), enabledIf: (d) => !!String(d.settings.calendarUrl || '').trim() },
      ] },
      { title: L('D-day', 'D-day'), tab: 'agenda', items: [
        { id: 'ddayEditor', type: 'custom', component: 'ddayEditor', card: true },
      ] },
      { title: L('날씨', 'Weather'), tab: 'weather', items: [
        { id: 'weatherLocate', type: 'toggle', path: 'settings', key: 'weatherLocate', def: true, label: L('내 위치의 날씨 보기', 'Use my location for the weather'),
          desc: L('이 PC의 위치로 날씨를 보여 줘요(저장 안 함). 알 수 없으면 아래 도시를 써요.', 'Shows weather for this PC’s location (not stored). If unknown, the city below is used.') },
        { id: 'weatherCity', type: 'custom', component: 'weatherCity' },
        { id: 'weatherCityName', type: 'hidden', path: 'settings', key: 'weatherCity', def: '' },          // 고른 도시(이름·좌표)도 같은 이유로 여기 있어야 창을 다시 열 때 보인다
        { id: 'weatherLat', type: 'hidden', path: 'settings', key: 'weatherLat', def: 0 },
        { id: 'weatherLon', type: 'hidden', path: 'settings', key: 'weatherLon', def: 0 },
        { id: 'weatherUnit', type: 'seg', path: 'settings', key: 'weatherUnit', def: 'c', label: L('온도 단위', 'Temperature unit'),
          options: [{ v: 'c', label: L('°C', '°C') }, { v: 'f', label: L('°F', '°F') }] },
      ] },
    ],
  },
  {
    id: 'link', icon: 'phone', title: L('Dalu Link', 'Dalu Link'),
    sections: [
      { title: L('연결', 'Connection'), tab: 'phone', items: [
        { id: 'linkOn', type: 'toggle', path: 'settings', key: 'linkOn', def: false,
          label: L('폰 앱으로 연결', 'Connect with the phone app'),
           },
        { id: 'linkBt', type: 'toggle', indent: true, path: 'settings', key: 'linkBt', def: true, enabledIf: (d) => d.settings.linkOn,
          label: L('블루투스로 자리 확인', 'Check presence over Bluetooth'),
          desc: L('폰이 가까이 있는지만 알아요. 알림·파일은 보내지 않아요.', 'Only checks if your phone is near. Nothing else goes over Bluetooth.') },
        { id: 'presenceLock', type: 'toggle', indent: true, path: 'settings', key: 'presenceLock', def: false, enabledIf: (d) => d.settings.linkOn && d.settings.linkBt,
          label: L('폰이 멀어지면 화면 잠금', 'Lock when my phone moves away'),
          desc: L('30초 멀어지면 알리고, 10초 뒤에 잠가요.', 'Warns after 30 s away, then locks 10 s later.') },
        { id: 'linkRelayOn', type: 'toggle', indent: true, path: 'settings', key: 'linkRelayOn', def: false, enabledIf: (d) => d.settings.linkOn,
          label: L('모바일 데이터로 연결', 'Connect over mobile data'),
          desc: L('내용은 끝까지 암호화돼요. 켠 뒤 QR을 새로 찍어 주세요.', 'End-to-end encrypted. Scan a new QR after turning it on.') },
        { id: 'linkRelay', type: 'hidden', path: 'settings', key: 'linkRelay', def: '' },          // 중계 서버는 우리 서버만 쓴다(주소 칸은 없앴다)
        { id: 'linkPair', type: 'custom', component: 'linkPair', card: true },
      ] },
      { title: L('전화', 'Calls'), tab: 'phone', items: [
        { id: 'linkPcCall', type: 'toggle', path: 'settings', key: 'linkPcCall', def: false,
          label: L('PC로 통화', 'Calls on this PC'),
          desc: L('블루투스로 폰과 연결해 PC의 스피커·마이크로 통화해요.', 'Talk through this PC’s speakers and mic over Bluetooth.'),
          enabledIf: (d) => d.settings.linkOn },
        { id: 'linkPcCallAuto', type: 'toggle', indent: true, path: 'settings', key: 'linkPcCallAuto', def: true, enabledIf: (d) => d.settings.linkOn && d.settings.linkPcCall,
          label: L('건 쪽에서 소리 내기', 'Sound follows where I call'),
          desc: L('폰에서 걸고 받으면 폰으로, Dalu에서 하면 PC로 나와요.', 'Calls on the phone stay there; calls from Dalu play on the PC.') },
        { id: 'pcCallMic', type: 'select', optionsFrom: 'callMics', indent: true, path: 'settings', key: 'pcCallMic', def: '', enabledIf: (d) => d.settings.linkOn && d.settings.linkPcCall,
          label: L('통화 마이크', 'Call microphone'),
          desc: L('PC로 통화할 때 쓸 마이크예요. 통화 중에만 바꾸고 끝나면 되돌려요. 통화 카드의 음소거 버튼을 길게 눌러도 바꿀 수 있어요.', 'Microphone used for calls on this PC. It is switched only during a call and put back afterwards.') },
        { id: 'pcCallStatus', type: 'note', indent: true, descFn: 'pcCall', label: L('상태', 'Status'), desc: L('', ''),
          enabledIf: (d) => d.settings.linkOn && d.settings.linkPcCall },
        { id: 'phoneCallMedia', type: 'seg', path: 'settings', key: 'phoneCallMedia', def: 'duck',
          label: L('전화가 오면 PC 소리', 'PC sound during calls'),
          options: [{ v: 'off', label: L('그대로', 'Leave it') }, { v: 'duck', label: L('줄이기', 'Lower') }, { v: 'pause', label: L('멈추기', 'Pause') }] },
      ] },
      { title: L('알림', 'Notifications'), tab: 'phone', items: [
        { id: 'phoneNotify', type: 'toggle', path: 'settings', key: 'phoneNotify', def: true,
          label: L('폰 알림 표시', 'Show phone notifications'),
           },
        { id: 'phoneNotifyMode', type: 'seg', path: 'settings', key: 'phoneNotifyMode', def: 'all', enabledIf: (d) => d.settings.phoneNotify !== false,
          label: L('표시할 알림', 'Which notifications to show'),
          options: [{ v: 'all', label: L('모든 앱', 'All apps') }, { v: 'picked', label: L('고른 앱만', 'Chosen apps only') }] },
        { id: 'phoneNotifyQuiet', type: 'toggle', path: 'settings', key: 'phoneNotifyQuiet', def: false, enabledIf: (d) => d.settings.phoneNotify !== false,
          label: L('소리·진동 없는 알림은 제외', 'Skip silent notifications'),
           },
        { id: 'phoneNotifyApps', type: 'custom', component: 'phoneApps', enabledIf: (d) => d.settings.phoneNotify !== false },
        // 앱 목록 두 개는 화면에 항목이 없는 숨은 설정이다. 그래도 여기 있어야 설정 창이 열릴 때 저장된 값을 읽는다(설정 창은 이 목록에 없는 키를 건너뛴다:
        // 없으면 창을 다시 열 때 끈 앱이 모두 켜진 것처럼 보이고, 하나를 누르면 그 앱 하나만 저장돼 나머지가 지워졌다)
        { id: 'phoneNotifyOff', type: 'hidden', path: 'settings', key: 'phoneNotifyOff', def: '' },
        { id: 'phoneNotifyOn', type: 'hidden', path: 'settings', key: 'phoneNotifyOn', def: '' },
      ] },
      { title: L('음악', 'Music'), tab: 'phone', items: [
        { id: 'phoneMedia', type: 'toggle', path: 'settings', key: 'phoneMedia', def: false,
          label: L('폰 음악 표시', 'Show phone music'),
          desc: L('폰 앱의 ‘알림 접근’이 필요해요.', 'Needs “Notification access” on the phone.'),
          enabledIf: (d) => d.settings.linkOn },
        { id: 'phoneLyricOffset', type: 'slider', path: 'settings', key: 'phoneLyricOffset', def: 0, min: -1500, max: 1500, step: 50, indent: true,
          fmt: (v) => (v > 0 ? '+' : '') + v + ' ms', label: L('폰 음악의 가사 싱크 보정', 'Lyric sync offset for phone music'),
          enabledIf: (d) => d.settings.linkOn && d.settings.phoneMedia },
      ] },
      { title: L('파일·사진', 'Files & photos'), tab: 'phone', items: [
        { id: 'linkFileAuto', type: 'toggle', path: 'settings', key: 'linkFileAuto', def: true,
          label: L('폰이 보낸 파일 받기', 'Receive files sent from the phone'),
           },
        { id: 'openFileFolder', type: 'button', action: 'openFileFolder', label: L('받은 파일 폴더 열기', 'Open the folder of received files'), btn: L('열기', 'Open'),
          desc: L('받은 파일은 기본으로 내 다운로드\\Dalu 폴더에 저장돼요.', 'Received files go to Downloads\\Dalu by default.') },
        { id: 'linkNewPhoto', type: 'toggle', path: 'settings', key: 'linkNewPhoto', def: true,
          label: L('새 사진 알림', 'New photo alerts'),
           },
      ] },
      { title: L('클립보드', 'Clipboard'), tab: 'phone', items: [
        { id: 'linkClipPush', type: 'toggle', path: 'settings', key: 'linkClipPush', def: true,
          label: L('PC에서 복사한 글 보내기', 'Send text copied on this PC'),
          desc: L('비밀번호 관리자에서 복사한 것은 보내지 않아요.', 'Copies from password managers are not sent.') },
        { id: 'linkClipPull', type: 'toggle', path: 'settings', key: 'linkClipPull', def: true,
          label: L('폰에서 복사한 글 받기', 'Receive text copied on the phone'),
          desc: L('자동으로 받으려면 폰 앱의 ‘복사 감지’가 필요해요.', 'Automatic transfer needs “Copy detection” in the phone app.') },
      ] },
      { title: L('화면', 'Screen'), tab: 'phone', items: [
        { id: 'linkMirror', type: 'toggle', path: 'settings', key: 'linkMirror', def: false,
          label: L('PC에서 폰 화면 보기', 'View the phone screen on this PC'),
          desc: L('시작할 때마다 폰에서 허용해야 해요.', 'You allow it on the phone each time.'),
          enabledIf: (d) => d.settings.linkOn },
        { id: 'linkMirrorControl', type: 'toggle', path: 'settings', key: 'linkMirrorControl', def: false, indent: true,
          label: L('폰 조작 허용', 'Allow control'),
          desc: L('폰 앱의 ‘복사 감지’가 필요해요.', 'Needs “Copy detection” in the phone app.'),
          enabledIf: (d) => d.settings.linkOn && d.settings.linkMirror },
      ] },
    ],
  },
  {
    id: 'plugins', icon: 'puzzle', title: L('플러그인·바로가기', 'Plugins & Shortcuts'),
    sections: [
      { items: [
        { id: 'pluginsEnabled', type: 'hidden', path: 'settings', key: 'pluginsEnabled', def: '' },
        { id: 'pluginsCatalog', type: 'custom', component: 'plugins' },
      ] },
      { title: L('내 바로가기', 'My shortcuts'), items: [
        { id: 'launcherEditor', type: 'custom', component: 'launcher' },
      ] },
    ],
  },
  {
    id: 'focus', icon: 'timer', title: L('집중·물·할 일', 'Focus, Water & To-do'),
    sections: [
      { title: L('포모도로', 'Pomodoro'), tab: 'pomo', offNote: { when: (d) => d.settings.focusDnd === false, text: L('집중 중 방해 금지가 꺼져 있어요. 집중하는 동안에도 윈도우 알림이 와요.', 'Do Not Disturb is off while focusing, so Windows notifications still arrive.') }, items: [
        { id: 'focusDnd', type: 'toggle', path: 'settings', key: 'focusDnd', def: true, label: L('집중 시간 동안 방해 금지', 'Do Not Disturb while focusing'),
          desc: L('집중하는 동안 윈도우 방해 금지를 켜고, 끝나면 원래대로 돌려요.', 'Turns on Windows Do Not Disturb while you focus and restores it afterwards.') },
        { id: 'focusMin', type: 'slider', path: 'pomo', key: 'focusMin', def: 25, min: 5, max: 90, step: 5, fmt: (v) => `${v}분`, fmtEn: (v) => `${v} min`, label: L('집중 시간', 'Focus length') },
        { id: 'breakMin', type: 'slider', path: 'pomo', key: 'breakMin', def: 5, min: 1, max: 30, step: 1, fmt: (v) => `${v}분`, fmtEn: (v) => `${v} min`, label: L('휴식 시간', 'Break length') },
      ] },
      { title: L('물 마시기', 'Water'), tab: 'water', offNote: { when: (d) => !d.water.enabled, text: L('물 마시기가 꺼져 있어요. 켜기 전에는 알림이 오지 않고, 물 탭에도 꺼져 있다고 표시돼요.', 'Water is off. No reminders arrive and the Water tab says it is off until you turn it on.') }, items: [
        { id: 'waterOn', type: 'toggle', path: 'water', key: 'enabled', def: true, label: L('물 마시기', 'Water'),
           },
        { id: 'goalMl', type: 'slider', indent: true, path: 'water', key: 'goalMl', def: 2000, min: 500, max: 5000, step: 100, fmt: (v) => `${(v / 1000).toFixed(1)} L`, label: L('하루 목표', 'Daily goal'), enabledIf: (d) => d.water.enabled },
        { id: 'bottleMl', type: 'slider', indent: true, path: 'water', key: 'bottleMl', def: 250, min: 100, max: 1000, step: 50, fmt: (v) => `${v} ml`, label: L('한 번에 마시는 양', 'Glass size'), enabledIf: (d) => d.water.enabled },
        { id: 'intervalMin', type: 'slider', indent: true, path: 'water', key: 'intervalMin', def: 60, min: 15, max: 180, step: 15, fmt: (v) => `${v}분`, fmtEn: (v) => `${v} min`,
          label: L('알림 간격', 'Reminder interval'), enabledIf: (d) => d.water.enabled },
        { id: 'startHour', type: 'slider', indent: true, path: 'water', key: 'startHour', def: 9, min: 0, max: 23, step: 1, fmt: (v) => `${v}시`, fmtEn: (v) => `${v}:00`,
          label: L('알림 시작 시각', 'Reminders start'), enabledIf: (d) => d.water.enabled },
        { id: 'endHour', type: 'slider', indent: true, path: 'water', key: 'endHour', def: 21, min: 1, max: 23, step: 1, fmt: (v) => `${v}시`, fmtEn: (v) => `${v}:00`,
          label: L('알림 종료 시각', 'Reminders end'), enabledIf: (d) => d.water.enabled },
      ] },
      { title: L('할 일', 'To-do'), tab: 'todo', offNote: { when: (d) => d.settings.todoRemind === false, text: L('마감 알림이 꺼져 있어요. 할 일 탭은 그대로 쓸 수 있지만 마감 시각에 알려 주지 않아요.', 'Due-date reminders are off. The To-do tab still works but will not alert you when a task is due.') }, items: [
        { id: 'todoRemind', type: 'toggle', path: 'settings', key: 'todoRemind', def: true, label: L('마감 알림', 'Due-date reminders'), },
        { id: 'todoLeadMin', type: 'seg', indent: true, path: 'settings', key: 'todoLeadMin', def: 0, label: L('마감 미리 알림', 'Heads-up before due'),
          options: [{ v: 0, label: L('끔', 'Off') }, { v: 5, label: L('5분 전', '5 min') }, { v: 10, label: L('10분 전', '10 min') }, { v: 15, label: L('15분 전', '15 min') }],
          enabledIf: (d) => d.settings.todoRemind !== false },
        { id: 'snoozeMin', type: 'slider', path: 'settings', key: 'snoozeMin', def: 10, min: 5, max: 60, step: 5, fmt: (v) => `${v}분`, fmtEn: (v) => `${v} min`,
          label: L('미루기 시간', 'Snooze length'),
          desc: L('알림의 시계 버튼을 누르면 이만큼 미뤄요.', 'The clock button on a reminder snoozes it this long.') },
      ] },
    ],
  },
  {
    id: 'buds', icon: 'headphones', title: L('이어버드', 'Earbuds'),
    sections: [
      { title: L('상태', 'Status'), items: [{ id: 'budsStatus', type: 'custom', component: 'budsStatus' }] },
      { title: L('소리', 'Sound'), items: [{ id: 'budsEq', type: 'custom', component: 'budsEq' }] },
      { title: L('고급', 'Advanced'), items: [{ id: 'budsAdvanced', type: 'custom', component: 'budsAdvanced' }] },
      { title: L('다른 무선 기기', 'Other wireless devices'), items: [
        { id: 'btDevices', type: 'toggle', path: 'settings', key: 'btDevices', def: true, label: L('무선 기기 배터리 표시', 'Show wireless device battery'),
          desc: L('갤럭시 버즈가 아닌 블루투스 기기의 배터리를 이어버드 탭에 보여 줘요.', 'Shows other Bluetooth devices’ battery on the Earbuds tab.') },
        { id: 'airpodsScan', type: 'toggle', indent: true, path: 'settings', key: 'airpodsScan', def: false, label: L('에어팟 배터리 (좌·우·케이스)', 'AirPods battery (left, right, case)'),
          desc: L('에어팟이 연결된 동안 블루투스 신호에서 배터리를 읽어요. 저장·전송은 없어요.', 'Reads AirPods battery from Bluetooth signals while connected. Nothing is stored or sent.'),
          enabledIf: (d) => d.settings.btDevices },
      ] },
      { title: L('알림', 'Alerts'), items: [
        { id: 'budsLowPct', type: 'slider', path: 'settings', key: 'budsLowPct', def: 20, min: 5, max: 50, step: 5, fmt: pct, label: L('배터리 부족 알림 기준', 'Low-battery threshold'),
          desc: L('알림을 켜고 끄는 건 설정 › 알림에서 해요.', 'Turning the alert on or off is under Settings › Notifications.'),
          enabledIf: (d) => d.settings.notify.buds_low },
        { id: 'budsWatch', type: 'toggle', path: 'settings', key: 'budsWatch', def: true, label: L('충전 상태·경고 항상 받기', 'Always watch charging status & warnings'),
          desc: L('연결을 유지해 충전 상태와 경고를 놓치지 않아요. 삼성 앱이 쓰는 중엔 안 돼요.', 'Keeps the connection open for charging warnings. Not while the Samsung app uses it.') },
      ] },
    ],
  },
  {
    id: 'about', icon: 'info', title: L('정보', 'About'),
    sections: [
      { title: L('앱 정보', 'About'), items: [{ id: 'aboutInfo', type: 'custom', component: 'about' }] },
      { title: L('업데이트', 'Update'), items: [
        { id: 'updateCheck', type: 'toggle', path: 'settings', key: 'updateCheck', def: true, label: L('새 버전 알림', 'Notify me of new versions'),
          desc: L('켤 때와 6시간마다 공개 웹사이트에서 최신 버전 번호를 확인해요.', 'Checks the public website for the latest version number at launch and every 6 hours.') },
        { id: 'checkUpdate', type: 'button', action: 'checkUpdate', label: L('업데이트 확인', 'Check for updates'), btn: L('지금 확인', 'Check now'), },
        { id: 'applyUpdate', type: 'button', action: 'applyUpdate', label: L('지금 업데이트', 'Update now'), btn: L('업데이트', 'Update'),
          desc: L('설정과 기록은 그대로예요.', 'Settings and data stay.'),
          enabledIf: () => typeof ABOUT !== 'undefined' && !!(ABOUT && ABOUT.update && ABOUT.update.version) },
      ] },
      { title: L('관리', 'Maintenance'), items: [
        { id: 'exportSettings', type: 'button', action: 'exportSettings', label: L('설정 내보내기', 'Export settings'), btn: L('내보내기', 'Export'),
          desc: L('설정을 파일로 저장해요. 할 일·선반·물 기록과 캘린더 주소는 빠져요.', 'Saves your settings to a file, without to-dos, shelf, water log or the calendar address.') },
        { id: 'importSettings', type: 'button', action: 'importSettings', label: L('설정 가져오기', 'Import settings'), btn: L('가져오기', 'Import'),
          desc: L('현재 설정은 덮어써져요.', 'Replaces the current settings.') },
        { id: 'openData', type: 'button', action: 'openData', label: L('데이터 폴더 열기', 'Open data folder'), btn: L('열기', 'Open'), },
        { id: 'openLog', type: 'button', action: 'openLog', label: L('로그 보기', 'Show log file'), btn: L('보기', 'Show') },
        { id: 'resetAll', type: 'button', action: 'resetAll', danger: true, label: L('모든 설정 초기화', 'Reset all settings'), btn: L('초기화', 'Reset'),
          desc: L('설정을 기본값으로 되돌려요. 할 일·선반·물 기록은 지워지지 않아요.', 'Restores defaults. To-dos, shelf and water log are kept.') },
      ] },
    ],
  },
];

// 구역에 tab 이 적혀 있으면 그 구역의 모든 항목이 그 탭을 따른다(탭이 꺼져 있으면 설정 창이 자동으로 막고 이유를 알려 준다)
for (const page of SETTINGS_PAGES) for (const sec of page.sections) if (sec.tab) for (const it of sec.items) if (!it.tab) it.tab = sec.tab;

// 모든 항목의 기본값 -> { settings: {...}, pomo: {...}, water: {...} }
function schemaDefaults() {
  const out = { settings: {}, pomo: {}, water: {} };
  for (const page of SETTINGS_PAGES) for (const sec of page.sections) for (const it of sec.items) {
    if (it.path && it.key && 'def' in it) setPath(out[it.path], it.key, it.def);
  }
  return out;
}

if (typeof module !== 'undefined') module.exports = { SETTINGS_PAGES, schemaDefaults };
