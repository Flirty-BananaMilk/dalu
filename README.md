# Dalu (Windows Notch Overlay)

A notch that sits at the top centre of your Windows screen, an overlay inspired by the notch UI on phones: music with word-by-word lyrics, timers and Pomodoro, notifications, earbud battery, system and power controls, an Android phone link (notifications, calls, files), plugins and Liquid Glass.

It works with Apple Music / Cider (port 10767) and also shows media from other apps (Spotify, browsers and so on). Besides lyrics and playback controls it includes Pomodoro, a water tracker, a file shelf, to-dos and system notices (volume, brightness, Caps Lock, input language, charger, network, headphones). With an Android phone connected (Dalu Link) you can also handle the phone's notifications, calls and files from the notch.

> **Dalu is an unofficial personal project**, not affiliated with or endorsed by Apple, Cider, Spotify, Samsung, Discord, Microsoft or any service or company it mentions. All trademarks belong to their owners. Lyrics and artwork belong to their services / rights holders and are not redistributed by the app. Privacy (what leaves your PC): see [`PRIVACY.md`](PRIVACY.md).

**Bugs & ideas**: use Settings › About › Bugs & ideas in the app, the [feedback page](https://flirty-bananamilk.github.io/dalu/en/feedback.html) or a [GitHub issue](https://github.com/Flirty-BananaMilk/dalu/issues/new/choose). Report security problems privately (see [SECURITY.md](SECURITY.md)).

## 📜 License and official downloads

- **The source code is under [PolyForm Noncommercial 1.0.0](LICENSE).** You are **free to take it, use it and change it for yourself**; **selling it or other commercial use is not permitted.** (If you need commercial use, ask first in the comments of the itch.io page.)
- **The name "Dalu" and the app icon are not covered by the license.** If you share a modified version, use a different name and icon → [`TRADEMARK.md`](TRADEMARK.md).
- **Get the official installer only from the author's itch.io page or this repository's [GitHub releases](../../releases)** ("Update now" inside the app also downloads from the GitHub release). Compare what you download with the published SHA-256 → [`SECURITY.md`](SECURITY.md).

## 📦 Install

1. Run **`Dalu-<version>-Setup.exe`**. (The app is not code-signed; if Windows warns you, choose *More info › Run anyway*.)
2. That's it. No administrator rights and no Python needed (the runtime is included). The notch appears at the top centre of the screen.
3. To try it without installing, unzip `…-portable.zip` and run `Run.cmd`. To uninstall, use *Settings › Apps › Dalu*.

Details (requirements, updating, security): [`installer/INSTALL.md`](installer/INSTALL.md).

**Building a release**: `python installer/build_release.py` creates Setup.exe and a portable zip in `dist/` (it copies this PC's Python 3.10 and the packages in `requirements.txt`).

## 📁 Files

| File | Role |
| --- | --- |
| `dalu.py` | Entry point, Win32 window handling (click region, hiding from the taskbar, click-through, yielding to fullscreen), JS bridge, storage (`data.json`), file shelf (drop / drag-out), alert sounds |
| `cider_client.py` | Cider REST client: playback state, fetching and parsing lyrics, repeat and shuffle |
| `sysmon.py` | System monitoring (ctypes only): Caps Lock, input language, volume / mute, brightness, power, network, audio output device, idle time, fullscreen and maximized windows |
| `smtc.py` | Windows media sessions (SMTC): reads the track playing in apps other than Cider (title, artist, art, position) and controls play / pause / previous / next / seek (and repeat, shuffle). Needs `winrt-Windows.Media.Control` |
| `lyric_providers.py` | Finds lyrics for tracks from other apps in external services (NetEase word / line sync, LRCLIB line sync / plain text) and picks the best. Matches title and length, caches locally (`%APPDATA%\Dalu\lyrics_cache`; "not found" results for one day) |
| `updatecheck.py` | New-version notice and in-app update: reads only `version.json` on the public website at start and every 6 hours (can be turned off), and only when you press "Update now" downloads the installer from the GitHub release, checks its hash and size, and installs it |
| `feedback.py` | Sends a bug report or idea, only when you press "Send" in Settings › About |
| `whatsnew.py` | The "What's new" highlights shown after an update (4 languages; add an entry for every version) |
| `audiomix.py` | Volume: master and per-app volume / mute (Core Audio, ctypes). The system tab and the notch popover use the master volume; plugins (such as Discord mute) use per-app control |
| `btaudio.py` / `listendelay.py` | Playing the phone's audio on this PC (Bluetooth A2DP) / measuring how late that sound arrives, so lyrics stay in step |
| `privacyuse.py` / `winlook.py` | Which apps are using the microphone or camera / the Night light, Dark mode and Transparency switches |
| `gamewatch.py` | Game detection (whether the fullscreen app in front uses DirectX / OpenGL / Vulkan): reads only the executable name and the names of loaded DLLs |
| `chimes.py` | Alert sounds: plays this PC's Windows sounds (`C:\Windows\Media`) or your own .wav with volume control, and synthesizes a default chime when the chosen sound can't be used |
| `prefs.py` / `monitors.py` / `tray.py` | Saving, validating settings and start-up registration / monitor choice (Windows identification numbers 1, 2, 3 …, picked on a drawing of your layout) / tray icon |
| `PRIVACY.md` | What leaves your PC (4 languages). Included in the installed app |
| `appicon.py` | Draws the app icon (night sky + notch + crescent) in code. The tray icon and the installer's `.ico` use the same picture |
| `settings.html` `settings.js` `settings_schema.js` `settings.css` | Settings window (all items are defined in `settings_schema.js`) |
| `deskcap.py` / `glasscap.py` / `glass.js` / `notchglass.js` | Reading the screen behind the notch (Liquid Glass "Full") / the ways of reading it without the notch window / refraction lens library / applying it to the notch |
| `plugins.py` / `keys.py` / `clipwatch.py` / `calendar_ics.py` | Plugin registry (built-in + your JSON) / sending key combinations / clipboard history / reading calendars (.ics) |
| `features2.js` / `prefs_shared.js` / `prefs.js` | Timer, clipboard, agenda, shortcuts and plugin pages, volume popover, source switching / functions shared by the settings window and the notch / applying settings |
| `buds.py` | Bluetooth earbuds: battery (left / right / case over BLE GATT) and Samsung Galaxy Buds noise control, equalizer (presets, 9 bands) and one-earbud noise control (RFCOMM). Needs `winrt-*` packages |
| `audiolevels.py` | Live audio band levels for the visualizer (WASAPI loopback + Goertzel, pure Python) |
| `linkserver.py` / `filexfer.py` / `phone.js` | PC side of Dalu Link: phone connection server (TLS with a pinned certificate fingerprint, QR pairing, relay) / sending and receiving files / phone tab, calls and notification cards |
| `pccall.py` / `pccall/` / `micdev.py` | Calls on this PC (Bluetooth hands-free): manages the helper `DaluCall.exe` (C#, built with `pccall/build_pccall.py`) / switches the Windows communications recording device only during a call |
| `btlink.py` | Bluetooth presence: only finds out whether the paired phone is nearby (sends no notifications or files) |
| `phonemirror.py` / `clipimg.py` / `clipfiles.py` | Phone screen view window / reading and writing images and files on the clipboard |
| `index.html` / `island.css` | Markup / styles |
| `app.js` | Core: state machine, storage, i18n (Korean and English text), lyrics rendering, notices (peek), visualizer |
| `i18n_cjk.js` | Simplified Chinese and Japanese translations and the language list (`LANGS`), picking text per language (`locOf`). Add zh and ja here whenever you add ko and en (otherwise English is shown) |
| `features.js` | Pomodoro, water, to-dos, shelf, system event handling |
| `main.js` | Start-up and input (hover, wheel, buttons, dragging the progress bar, context menu) |

## 🧭 Notch states (`data-s`)

| State | Size | When |
| --- | --- | --- |
| `idle` | 150×30 | No track: a clock (remaining time while a Pomodoro runs) |
| `mini` | 300×32 | Collapsed default: art + one live lyric line + (Pomodoro chip) + visualizer |
| `peek` | 340×62 / 310×60 / 240×40 | Track changes, system and feature notices, short messages |
| `music` | 420×140 | Expanded on hover: art, controls (shuffle, previous, play, next, repeat, lyrics toggle), progress bar (drag to seek) |
| `lyrics` | 520×140 | Instead of `music` when lyrics are on: album-colour ambient light + vertical lyric list |
| `pomo` `todo` | 420×140 | Click the dots below or use the wheel to change pages (hovering the dots turns them into tab icons) |
| `water` | 420×154 | Water tracker page |
| `shelf` | 560×172 | File shelf: fixed-width cards (104px), file names up to two lines |
| `buds` | 420×140 | Only while earbuds are connected: three battery rings + four noise control modes |

## ✨ Features

- **Lyrics**: streaming (Cider) lyrics first (word sync > line sync); click a line to jump there. The **lyrics button** (or Settings) turns them on and off; when off, only the track information is shown.
- **Music from any app**: if Cider is playing, Cider (with lyrics) is shown; otherwise the track another app publishes to Windows media controls, with the same controls. The side that is playing wins; if both play, the one you were viewing stays; if both are paused, the shown track stays (`smtc.choose_source`). Works with Cider closed. For other apps' tracks NetEase and LRCLIB are queried together with title, artist and length, and the best lyrics are used in the order word sync > line sync > unsynced (only track information is sent to those services; repeat lookups are cached). A length difference over 4 seconds (live / remix) is treated as another version and skipped. If an app does not support repeat / shuffle, those buttons are dimmed.
- **Key notices and Up Next**: Num / Scroll Lock notices, track information when you press media keys, and an **Up Next** preview before a track ends (Cider queue; not shown while repeating one track). All can be turned on and off in Settings.
- **Shuffle / repeat**: repeat cycles off → all → one (the same order as Apple Music).
- **Visualizer**: reacts to five bands, low to high, of the PC's output audio. The sound is used only to compute band levels, is not stored or sent, and is computed only while visible. If unavailable it falls back to its own irregular motion. (It reacts to all sound from the PC, not only Cider.)
- **Earbuds (Galaxy Buds)**: shows battery in a notice when connected; on their page you see left / right / case battery and set the noise control mode (Off, Ambient sound, Adaptive, Active noise cancelling). Warns on low battery (20%). AirPods battery is read only if you turn it on in Settings (see below).
- **Animation**: with lyrics on, the control panel moves left and the lyrics fade in from the right; turning them off reverses it. One album art element moves and resizes between collapsed → notice → music → lyrics; pages change with a directional slide and staggered items. Follows the Windows "animation effects" setting.
- **Pomodoro** focus / break with an alert sound when done (Settings › Notifications › Alert sound: Windows sounds or your .wav, volume, preview). **Water** bottle size, goal, reminder interval and hours, hourly chart. **To-dos** with timed reminders. **File shelf**: drag from Explorer, drag a card out to another app, click to open.
- **Microphone / camera indicator**: a dot while an app uses the microphone (orange) or camera (green); open the notch for the app names and a Mute button, and hide apps you don't care about.
- **Join meetings**: for calendar events with a Zoom, Google Meet, Teams or Webex link, a Join button appears 3 minutes before the start (needs a calendar address).
- **Volume for each app**: press and hold the volume slider on the system tab. **Screen switches** (Night light, Dark mode, Transparency, Display settings): press and hold the brightness slider. A ring fills where you hold.
- **Stopwatch laps**: in the timer tab, the flag button records laps; number, total and lap time stack on the right (fastest lap green, slowest red).
- **System notices**: volume, brightness (built-in laptop panel), Caps Lock, input language, charger plugged / unplugged, low battery, internet connected / lost, headphones connected.
- **Fullscreen apps** make the notch give up "always on top".
- Settings, to-dos, history and the shelf are stored only in `%APPDATA%\Dalu\island\data.json` (this PC). Change the language in Settings or from the notch's right-click menu.

## 📱 Dalu Link (Android phone)

Install the **Dalu Link** app on your phone and connect with the QR code in Settings › Dalu Link (the installer file ships inside Dalu). Off by default. See [`PRIVACY.md`](PRIVACY.md) for what is exchanged.

- **Connection**: directly to the PC on the same network (TLS, pinned PC certificate fingerprint). With "Connect over mobile data" the traffic goes through a relay and stays end-to-end encrypted between phone and PC. Bluetooth is used for hands-free calls, for playing the phone's audio on this PC, and **to check whether the phone is nearby** (and can lock the screen when the phone moves away).
- **Notifications**: show phone notifications in the notch and reply. Photo previews carried by notifications, notification buttons, per-app on / off and timed blocking (undo in Settings).
- **Calls**: answer, decline and hang up from the notch; call a number or contact. Read and send text messages (SMS).
- **Calls on this PC** (experimental, off by default): registers the phone's Bluetooth hands-free with Windows so calls use this PC's speakers and microphone (keypad, call microphone choice, sound follows where you call from). Windows handles the call audio. The first time, a component is installed and Windows asks for approval once. A phone's hands-free can be registered by only one app, so it can't be used together with Phone Link for the same phone. Tested on only one Windows 11 Insider build.
- **Hear the phone's audio on this PC** (off by default, Settings › Dalu Link › Sound): the PC acts as the phone's Bluetooth speaker, so the phone's music and videos play through the PC's speakers.
- **Files and photos**: two-way file transfer (size and SHA-256 checked), pick photos and videos from the phone, new photo notice.
- **Also**: clipboard sync, phone battery / ringer mode / Do Not Disturb / find my phone, showing and controlling the phone's current track, viewing the phone screen (off by default), lowering or pausing PC sound during calls.
- The phone app's source is a separate project and is not in this repository.

## 🔧 Implementation notes

- **No stutter on the first expansion**: right after start the notch is expanded and collapsed once while invisible so graphics effects are prepared (the notch appears about 2 seconds later; `warmUp` in `app.js`). The installed build starts the embedded browser (WebView2) with `--disable-skia-graphite` (`installer/build_release.py`). If an expansion stutters, only numbers are written to `app.log` as `ui: notch expand stuttered`.
- **Delivering lyrics**: `get_state(known_lyrics_version)` includes lyrics only when the version changed. On a track change `lyrics: null` is sent so the previous lyrics disappear at once.
- **Fetching lyrics**: a separate thread asks by catalog ID (then library ID) with an 8 second timeout. While waiting for the next try it checks once a second whether Cider has the current track's lyrics ready, and shows them at once. If Cider answers `404 LYRICS_NOT_FOUND` twice, "No lyrics" is shown; on timeouts and other uncertain results it retries for about 30 seconds and then a few more times every 20 seconds. Reasons for failure and the time it took are written to `app.log`.
- **Local TTML**: `%APPDATA%\Dalu\lyrics\*.ttml` is used only when streaming lyrics are line-synced or missing (file name containing title + artist, or file name equal to the title).
- **Unsynced lyrics** are shown as a static, scrollable list without highlighting.
- **pythonnet caution**: `sysmon.py` and `audiolevels.py` use ctypes only. Creating .NET objects on another thread while the web view initializes .NET kills the process with `NullReferenceException`.
- **Click-through mode**: the window no longer receives the mouse, so **move the cursor over it and press Ctrl to turn it off**.
- **Right-click menu**: the window grows while it is open and returns when it closes (click outside / Esc / focus lost).
- **Window size constants**: `EXPANDED_*` / `NOTCH_*` in `dalu.py`, `STATES` in `app.js` and the `.island[data-s=...]` sizes in `island.css` must match.
- **Window size correction**: pywebview makes a frameless window smaller than requested (about 37px in height and 14px in width at 150% DPI), which would put the notch off centre, so `recenter_window()` sets the exact size and position right after the window appears.
- **Click region and shadow**: only the notch + ears + spring overshoot margin (`ear + 12px` left and right, about 10px below) is clickable; the rest passes through. The window is clipped to that region, so the notch shadow must be small enough to end inside it.
- **Word spacing**: lyric words carry `space` (whether a space followed) so syllable-synced lyrics don't split into "Hel lo".

## 🎧 Earbud notes

- **Battery**: the GATT Battery Service (0x180F) of the connected BLE device is read every 20 seconds. Left / right / case are told apart by each characteristic's Presentation Format descriptor (Bluetooth SIG namespace `0x010D` left, `0x010E` right, `0x0110` external = case).
- **Noise control**: Samsung Buds' own protocol (RFCOMM service `2e73a4ad-332d-41fc-90e2-16bef06523f2`): send `SET_NOISE_CONTROLS(0x78)` and wait for the acknowledgement (`0x42`). A frame is `FD | length (2 bytes LE) | id | payload | CRC16-XMODEM (LE) | DD`, verified against real Galaxy Buds3 Pro traffic. The control connection is **opened when you open the buds page** (the first connection sets up the Bluetooth link and takes 2–6 s) and kept only for 60 s after last use (to collide less with the phone's Galaxy Wearable app). While connected a mode change takes about 0.1 s. The service discovery (SDP) result is cached: querying `UNCACHED` every time took 1.5–5 s and sometimes failed with "service not found". **The second byte of the acknowledgement (`0x42`) is not a status code: it is 0 or echoes the applied mode number**, and both count as success (`ack_ok`). Reading only 0 as success used to show "failed" for every mode but Off. Any other value is retried up to twice. Step timings and failure reasons go to `app.log`.
- **Limits**: no message was found that reports the buds' current noise control mode, so the selection shown is **the last value set in this app** (changes made on the phone or touchpad are not reflected). Mode numbers (0 off · 1 ANC · 2 ambient · 3 adaptive) are defined only in `MODE_*` in `buds.py` and `BUDS_MODES` in `features.js`.
- **Other wireless audio devices (1.0.3)**: for connected headsets, earphones and speakers other than Galaxy Buds, `btdevices.py` reads the Windows device property `{104EA319-6EE2-4701-BD47-8DDBF425BBE5} 2` (0–100, the value shown in Settings › Bluetooth & devices, filled by Windows from the HFP battery indicator or the BLE battery service) through CfgMgr32 and shows battery only (no mode changes). Audio devices are recognised by the device node's service UUIDs (A2DP sink 110B, hands-free 111E, headset 1108, LE Audio ASCS 184E and VCS 1844) and only connected nodes are used (disconnected ones hold old values). If a device reports nothing, only the connection is shown.
- **AirPods (1.0.3)**: Windows does not report AirPods battery, so only when you turn on Settings › Earbuds › AirPods battery (off by default), and **only while AirPods are connected**, Dalu passively scans Bluetooth advertisements (Apple manufacturer data 0x004C, 27-byte proximity pairing) for left / right / case battery and charging (implemented from the descriptions in the open-source WinPods (MIT)). The address changes every 15 minutes, so devices are chosen in two stages: for the first 4 seconds the strongest signal (-72 dBm or better); afterwards only signals that continue from that device (same model, battery values within one step (10%) of the last ones), which filters out other people's AirPods nearby (it starts over after 45 s without a matching signal). The last value is kept for 2 minutes. The method and signal layout were learned from the descriptions in the open-source [AirPodsDesktop](https://github.com/SpriteOvO/AirPodsDesktop) (GPL-3.0) and WinPods (MIT); no code was taken (the licenses differ). Closing the case stops the signal. Noise control is not supported because Windows can't open the L2CAP channel. **Left / right direction still needs checking with real AirPods** (tested with synthetic signals only).
- Without `winrt-*` these services turn themselves off quietly and everything else keeps working.

## ⚡ Performance notes (measured)

- **Don't register `dragover` as a Python DOM event**: it fires dozens of times a second while dragging, and pywebview crosses the bridge and creates a thread for each, which dropped the screen to about 10 fps (33 frames in 3 seconds instead of 180). Only a `drop` listener is needed to collect paths.
- **Shelf thumbnails are downscaled in Python** (`get_thumbs`, PIL, reduced JPEG decoding, disk cache `thumbs/`). Using originals (tens of MB) directly in `<img>` decoded them on the UI thread and stalled over 250 ms.
- Dropped paths are fetched at once with `pollNow()` instead of waiting for the next poll (about 17 ms from drop to card).
- Frame intervals stay at 16.7 ms (60 fps) in the real WebView2 window during expanding / collapsing, lyrics toggle, page changes and visualizer.
- **Stutter while another program uses the GPU** (video playback and so on): reproduced under GPU load with a DevTools trace (`PipelineReporter`; 0.9% dropped frames, p50 22 ms) and brought down to 0.1% / 16.7 ms by cutting costly effects: no `blur` filter on layer transitions (the background is pure black, so it had no effect), invisible layers use `visibility:hidden`, ambient animation only on music / lyrics while playing, no `backdrop-filter` on toasts, and no pointless `will-change: width, height`.
- **One page per wheel / trackpad gesture**: a fixed 380 ms lock used to let one inertial trackpad scroll (events for over a second) flip nine pages and keep restarting the animation (measured). Now events count as one gesture until they pause for 170 ms, and a page changes once when the total passes 50 (a direction change starts over; at least 350 ms between consecutive changes). Mouse wheel notches change one page each. The amount of lyrics does not affect transition cost (about 3 ms synchronous even with 400 lines).
- **Updating notices**: for continuously changing notices such as volume and brightness, if one is already shown only the bar and number change and the time is extended (`key` in `notify`).

## 🚀 Running and start-up registration

- **Command**:
  ```powershell
  pythonw.exe "<app folder>\dalu.py"
  ```
  (All `.py` / `.js` / `.css` files and `index.html` must be in the same folder.)
- **Dependencies**: `pip install -r requirements.txt` (pywebview, the `winrt-*` packages for earbuds and media sessions, and Pillow)
- **Start-up registration**:
  - `%APPDATA%\Microsoft\Windows\Start Menu\Programs\Startup\Dalu.lnk`
  - Registry: `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` (`Dalu`)

## 🧩 Tabs, shortcuts and plugins

- **Tabs**: Settings › Appearance › Tabs lets you **reorder, add and remove** notch pages (Music, Pomodoro, Timer, Water, Shelf, To-do, Clipboard, Agenda, Shortcuts, System, Power, Performance, Weather, Plugins, Earbuds). Dots and wheel follow that order. Clipboard, Agenda and Earbuds appear only when usable (at least one tab must remain).
- **System / Power tabs**: System has battery (PCs with a battery), volume and mute slider, brightness slider (only with a built-in laptop screen or a monitor supporting DDC/CI), and Wi-Fi (connected name), Bluetooth and microphone switches. On Power, lock, screen off and sleep run at once; sign out, restart and shut down need a second press within 3 seconds. Code: `sysctl.py` (read / change) and `sys_get`, `sys_do`, `power_do` in `dalu.py`; UI: `initSystemTabs` in `features2.js`.
- **Wi-Fi / Bluetooth picker**: press and hold the Wi-Fi or Bluetooth tile in the System tab to open a list inside the notch (`wifi_list` / `wifi_connect` / `bt_list` / `bt_set` in `sysctl.py`; UI around `spkOpen` in `features2.js`).
- **Performance and Weather tabs, D-day in Agenda**: `perf.py` (CPU / GPU (PDH) / memory / network, ctypes), `geoloc.py` (Windows location service, winrt), `weather.py` (Open-Meteo weather + air quality: AirKorea in Korea, nearby OpenAQ station measurements elsewhere (the key is read from `service_keys.json`, which `servicekeys.py` puts into the build and which is not in the repository), model values if none are available. Requested only with your location or a chosen city; coordinates to two decimals). D-day lives in the **Agenda tab** (`ddayRows` / `ddayStarButton` in `features2.js`), saved with `dday_get` / `dday_set` in `dalu.py` and `prefs.clean_dday`. Satellite pill items are in `satExtraItems` in `satellite.js` (priority `SAT_PRIORITY`, up to 3).
- **Shortcuts page**: register programs, files, folders or addresses with a name and icon in Settings › Plugins & Shortcuts and open them with one click from the notch's Shortcuts page (common ones such as Notepad and Calculator can be added at once). Arguments are supported.
- **Plugins page (notch)**: the chosen plugin's colour orb, name and live status (green dot when connected) on the left, action tiles on the right, and a plugin switcher dock below. Each plugin has its own colour.
- **Plugin settings**: only plugins you **add** as cards in Settings › Plugins & Shortcuts appear in the notch (reorder with ‹ › on the card; connection status is live).
  - **Built-in**: Cider (controls only Cider, whatever the playing source), Spotify (controls only the Spotify session through Windows media controls, no login), Discord (mute and volume of Discord, microphone on / off), Volume (presets, mute), System (microphone, lock, screenshot, desktop, Task Manager, screen off), Track tools (copy track info, search YouTube / lyrics), quick timers, web shortcuts.
  - **Make your own**: put a `.json` file in `%APPDATA%\Dalu\plugins` ("Open plugin folder" in Settings) and press "Reload". The **Install example** button creates `my-tools.json` there (it does not overwrite an existing one). The original is `plugin_examples/my-tools.json`.
    ```json
    {"id": "mytools", "name": "My tools", "icon": "🛠", "actions": [
      {"label": "Notepad", "icon": "📝", "run": "notepad.exe"},
      {"label": "Notion", "icon": "🌐", "open": "https://www.notion.so"},
      {"label": "Copy signature", "copy": "Best regards, Alex"},
      {"label": "Task Manager", "keys": "Ctrl+Shift+Esc"}]}
    ```
    Action types: `open` (address, file, folder or protocol) · `run` (+`args`, runs a program without a shell) · `copy` (puts text on the clipboard) · `keys` (sends a key combination). The id may use lowercase letters, digits, `-` and `_`; ids of built-in plugins are rejected. Files in this folder run with your permissions, so only add ones you trust.

## 📋 Volume, clipboard, agenda and more

- **Volume**: the speaker button on the music page (slider, mute), **Ctrl + wheel** (2% steps even when collapsed). The slider follows the keyboard volume keys.
- **Source switching**: when Cider and another app play at once, pick with the source button on the music page (returns to automatic when that source has no track).
- **Clipboard history** (off by default): text only, kept in memory only (never written to disk); copies marked "exclude from history" by password managers and the like are not stored.
- **Agenda**: enter Google Calendar's "secret address in iCal format" (or an `.ics` file) to see the next 7 days and be reminded N minutes before (read only; recurring events and time zones supported). Don't show that address to others. It is not included in settings export.
- **When a fullscreen app is on**: choose to hide the notch (it goes behind the app) or keep it. Fullscreen games are detected separately and hide it.
- **Hide during games** (Settings › General › Fullscreen, on by default): hides only when the window covering the monitor is an app (game) using DirectX / OpenGL / Vulkan (`gamewatch.py`). YouTube, video players and browsers in fullscreen don't count. Only the app name and the names of loaded graphics DLLs are read. For games that aren't detected, or apps that must not hide it, name the executable yourself.
- **Export / import settings** (Settings › About): save and restore settings as JSON (to-dos, shelf and water history are not included). On import the calendar address, enabled plugins and the received-files folder are not applied, and alert sound files are accepted only as paths on this PC's drives.

## 🔮 Liquid Glass (settings window)

Small controls in the settings window (buttons, switch and slider knobs, selection bars, icon orbs) are lenses that **refract the background at their edges**, not just blurred glass (`glass.js`: a displacement map drawn on canvas + SVG `feDisplacementMap`, with colour fringing). Edge reflections and the mouse-following highlight are CSS. Large cards use reflections only, for cost. Where refraction is unavailable it falls back to blur + translucency. For the notch see "Liquid Glass notch" below.

## 🕒 Compact notch

Settings › Appearance › Collapsed notch style › Compact makes the collapsed notch smaller and shows **the current time** in the middle while music plays (can be turned off with "Clock in the compact notch").

## 🔮 Liquid Glass notch

Settings › Appearance › **Liquid Glass notch**: Off / Controls / Full.

- **Controls** (default): play buttons, pill buttons, tiles and chips inside the notch become refracting lenses. Album-colour light behind them bends at the edges, a reflection runs along the border and the highlight follows the mouse.
- **Full**: in addition, the notch body shows the screen behind it (`deskcap.py`). The notch window is transparent, so CSS can't read what is under it; Python captures a small picture of the screen behind the notch and passes it on (see "Background stream" below), and the page draws it blurred and refracted at the edges. The top stays black to join the bezel and it clears towards the bottom.
  - **Glass transparency** (Settings › Appearance, 0–100%, default 50%): higher shows the screen behind more clearly, lower is darker and more opaque. Applies to the large notch, satellite pills and the neck between them; the top black band is unchanged. The default matches the earlier look.
  - So that the notch does not reflect itself, **the notch window is left out only while Dalu reads the screen behind it**. Screenshots, recordings and screen sharing therefore capture the live glass notch. The first method that works is used automatically (`glasscap.py`):
    1. **The window exclusion list of Windows screen capture** (`IDisplayGraphicsCaptureSession.SetWindowExclusionList`): only on recent Windows.
    2. **The window exclusion list of the Magnification API**: for PCs without method 1. Windows documents these functions as no longer supported, so a Windows update may break it.
    3. If neither works, **the old way**: the notch window is hidden from all capture (`SetWindowDisplayAffinity`, Windows 10 2004 or later), and only while you use `PrintScreen`, `Win+Shift+S` or a recorder it is shown with the background frozen (`capturewatch.py`). NVIDIA recording may refuse to record the desktop when a window is hidden; in that case don't use "Hidden", start with `Alt+F9`.
  - **Glass frame rate** (Settings › Appearance, 60 fps / 30 fps, default 60): 30 fps uses less CPU while the background is moving.
  - **Notch in screenshots & video** (Settings › Appearance, Shown / Hidden): **Shown** by default. **Screen sharing and recordings also show notification content**; if you don't want that, choose **Hidden** (always hidden from capture). The method in use is shown in the "Status" line there.
  - Method 1 was checked on a Windows 11 (26H2, 26300) PC with screenshots and NVIDIA overlay recording, method 2 on a Windows 10 (22H2) virtual machine. Other versions and recorders still need checking.
  - If unsupported, or before the first frame arrives, the original black notch is shown.

## 🎞 Background stream (Liquid Glass notch "Full")

Pushing frames into the web view by script tops out around 30 per second, so Python serves a `multipart/x-mixed-replace` image stream on `127.0.0.1` at a random port and random address, and the notch page loads it directly with `<img>`. The target is the chosen frame rate while the background moves; after more than a second without change it rests at 10 fps. It can't be opened without the token in the address and is not reachable from outside your PC.

## 🎤 Background vocals (echo / ad-lib)

In TTML lyrics, echoes and ad-libs arrive as `role="x-bg"` spans or as lines in parentheses. These overlapped the main line in time, used to take over before the main line ended, or lost their inner words.

- They are parsed separately into `lyrics.bg` and the parentheses removed (`cider_client.py`: recognises the Cider API's `isBackground`, `(...)` lines that start overlapping the previous line even without the mark, and TTML `x-bg`). Tracks without main lyrics are left alone.
- **Compact view**: only when an echo lasts 0.8 s or more does the notch stretch down a little (32 → 56px) to show it as a small line with word highlighting under the main line, then fold back. The first row (art, lyric, bars) stays. Shorter echoes are skipped so the notch doesn't jitter.
- **Lyric list (expanded)**: inserted in small type under the main line and lit while sung.

## 📐 Notch size and position

- Settings › Appearance › **Notch size** (80–200%): the notch and its text, buttons, lyrics and satellite pills grow and shrink together, using the WebView2 `ZoomFactor` and resizing the window to match.
- The notch **cannot be dragged**. Instead choose Settings › Appearance › Position › **Notch position**: five places across a 16:9 screen (Far left / Left / Center (default) / Right / Far right). The **expanded** notch, not the collapsed one, is kept inside the screen, and at the far ends both satellite pills line up on the inner side.
- **Slim notch** (Settings › Appearance › Collapsed notch style › Slim, off by default): shrinks the collapsed notch to a thin line at the top; hovering expands the large notch (satellite pills don't appear in this state).
- **Slim notch over maximized windows** (Settings › General, off by default): when the window under the notch is maximized, the notch turns slim automatically (`sysmon.py`). Windows snapped to half the screen don't count.
- Animation settings for the notch and the settings window are **separate** (Settings › Animation). Only the animation preview follows the notch setting.

## 🏝 Satellite pills (droplets)

Next to the collapsed notch, small **droplet-shaped pills** float separately (`satellite.js`). The large notch keeps showing lyrics; the pills show what is in progress.

- With a Pomodoro or timer running: ring + remaining time; stopwatch: **icon** + elapsed time (it has no end, so no shrinking ring); otherwise the current time. Click to expand the notch to that page.
- **Two pills, up to two items each** (four in all): the right one comes out first, then the left about a second later. Earlier items (Pomodoro > timer > stopwatch > clock) fill the right side first and are split in half (1: right / 2: one each / 3: two right + one left / 4: two each). A pill with two items is wider with a divider, and clicking a side opens that item's page. Timer and stopwatch are independent. The left side is the right layer mirrored (`.goo-l`, `.sat-wrap-l`), so the notch's wobble is mirrored too.
- **Coming out**: it starts small inside the large notch, is pushed out, forms a narrow "neck" with the notch that then snaps, the droplet separates and bounces once. Leaving is the reverse. (An SVG blur + threshold "metaball" filter joins the shapes only when close; it is on only while the droplet moves, so it costs nothing otherwise. When the large notch is transparent glass, its area is masked out so it doesn't block what is behind.)
- **Detail**: the large notch, neck and pill are computed as **one droplet** and drawn every frame (`satPlanOut` / `satPlanIn` in `satellite.js`: pill position p, how far the notch is pulled, neck thickness). The pill comes out from **behind** the side of the large notch only after the notch has **fully shrunk** (about 0.8 s). **Out**: the neck stretches as it leaves the side, the notch is **pulled** towards it and released when the neck snaps, then **sways and settles**. **In**: the neck forms as it approaches, the notch is pulled that way and sways after absorbing it. The neck is attached from the notch's side to the pill every frame with no gap, and the notch body and clip region move with the same values. With Liquid Glass "Full" the neck and droplet are filled with dark glass showing the screen behind. Motion scales with the animation speed setting. Theme and Liquid Glass follow the large notch. With animation off there is no pull or sway.
- Settings › Appearance › **Satellite pill**: Off / Timer only / Timer + clock (default). While on, the old timer chip inside the large notch is not used (the notch doesn't widen).
- With the compact notch and "Clock in the compact notch" on, the clock stays there and the droplet shows only the timer.

## 🔔 Windows notification dot (`winnotif.py`)

Settings › Notifications › Windows app notifications › **Show beside the notch** (off by default). When another app's Windows notification arrives, a **round** pill with a bell icon and a **red dot** appears beside the large notch (on the left; a number in the dot when there are two or more). It stays until you **click it, which opens the Windows notification center**, or until you open the center yourself or handle all new notifications in Windows. It uses the same droplet motion (also beside the small notch when no music plays).

- Reads the notification list every 1.5 s through Windows `UserNotificationListener` (`winrt-Windows.UI.Notifications.Management`) and treats ids not seen before as new. Notification **content (title, body) is neither read nor stored**; only ids and app names are used. Notifications already waiting when you turn it on are not treated as new.
- Whether the notification center is open is judged by whether the foreground window is the notification center of `ShellExperienceHost` (every 0.4 s, only while new ones are waiting). To open it, `Win+N` is sent on Windows 11 and `Win+A` on 10 (not if it is already open).
- Notification access must be allowed in Windows Settings › Privacy & security › Notifications (asked once if not set; quietly turned off if refused).

## 🔌 Third-party app plugins

- **Apple Music** (Windows app): play / previous / next / shuffle / repeat (all and one shown separately). **Browser media**: controls YouTube, YouTube Music and Netflix playing in Chrome, Edge, Firefox, Brave, Whale and others. Both use Windows media sessions, so no login is needed.
- **Steam**: library, store, friends, downloads, settings. **App launcher**: Slack, Notion, Telegram, Obsidian, VS Code, Teams.
- Apps that aren't installed are marked "Not installed" and don't open when pressed (the registered address scheme is checked first so Windows' "can't find app" window doesn't appear).

## 🌐 Languages

The app supports Korean, English, Simplified Chinese and Japanese. On first run it follows the Windows display language (English if it is none of Korean, Chinese or Japanese); change it in Settings › General › Language or from "Language" in the notch's right-click menu.

- On-screen text: `I18N` in `app.js` (ko, en) and `I18N_CJK` in `i18n_cjk.js` (zh, ja). Settings window text: `STR` in `settings.js` (ko, en) and `STR_CJK`; setting items and plugin names / descriptions use `L(ko, en)` with translations looked up in `TR_CJK` by the **English original** (text with inserted values passes `L(ko, en, zh, ja)`).
- Missing text is shown in English (Korean if there is no English).
- **A plugin has at most 6 buttons** (action tiles are 3 columns × 2 rows, visible without scrolling). The same applies to built-in and JSON plugins; only the first 6 `actions` are used.
- Plugin JSON (`name`, `desc`, `label`) may give text per language as `{ "ko": "...", "en": "...", "zh": "...", "ja": "..." }` (`zh` and `ja` optional).
