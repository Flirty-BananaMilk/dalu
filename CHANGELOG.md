# Changelog

Versions are `MAJOR.MINOR.PATCH` (for example 1.2.0).
- **MAJOR**: large changes where settings are not compatible
- **MINOR**: new features (new setting keys; existing settings keep working)
- **PATCH**: bug fixes only

To raise the version: ① write a `## <new version>` entry in this file → ② change `APP_VERSION` in `dalu.py` → ③ run `python installer/build_release.py` (the build stops if they differ). The installer file name and the version shown by the installer both follow `APP_VERSION`.

## 1.3.0
- **Layout and wording polish across the notch and settings.** Texts that were cut off now fit (phone audio and earbud notices, launcher names), the to-do and weather messages keep their line breaks, the weather time follows the 12/24-hour setting, file names break between words, the phone buttons centre their last row, the pin no longer covers the call microphone list, scroll arrows no longer sit on the page dots, and Korean/Japanese/English wording was tidied.
- **See when an app uses your microphone or camera.** While one does, the closed notch shows a dot (orange: microphone, green: camera) and tells you once which app started. Open the notch to see the app names and mute the microphone. Muting turns off every active Windows microphone (so an app that uses a non-default one is silenced too); the app's own mute button will not change, and the camera cannot be turned off from here. The mute stays until you press Unmute. Microphone use is read from the Windows audio sessions and camera use from Windows' camera activity notifications, so a program that bypasses them is not shown, and the thinnest notch style shows no dot. Switch: Settings › Notifications.
- **Join meetings from the notch.** For calendar events with a Zoom, Google Meet, Teams or Webex link, a card with a Join button appears 3 minutes before the start, and the agenda tab shows a Join button on those rows. While the notch is open, the same Join button is on the banner at its top. Only https links of those four services are opened. Needs a calendar address; switch under the calendar settings.
- **Volume for each app.** Press and hold the volume slider on the system tab to set the volume of each app that is using sound, including the phone's audio when it plays on this PC. Click an app's icon to mute it. 100 % is the maximum. Apps that play through an embedded web view (such as Cider) are listed under their own name, which also lets "lower PC sound during a phone call" reach them.
- **Screen switches.** Press and hold the brightness slider for Night light, Dark mode, Transparency and a shortcut to Display settings. On a PC whose brightness cannot be changed, a "Screen" row opens the same panel. Windows has no official way to switch Night light, so if a Windows update changes how it is stored, that tile opens the Night light settings page instead.
- **Hear the phone's audio on this PC.** New switch under Settings › Dalu Link › Sound: "Hear phone audio on this PC". While it is on and the phone is connected to Dalu, this PC acts as the phone's Bluetooth speaker, so the phone's music and video sound plays through the PC's speakers. It connects by itself (and again after the phone goes away and comes back). Turning the switch off sends the sound back to the phone. The loudness of the sound is set by the phone's own volume for this PC, so turn the phone's volume up. It uses Windows' own Bluetooth audio, so Dalu never receives, stores or processes the sound, and it only connects to a phone that is already paired with this PC. The settings show the connection status, and the notch tells you when it connects or why it could not (for example when the phone's Bluetooth "Audio" switch for this PC is off). A failed attempt is retried with growing pauses (20 seconds up to 5 minutes), except when Windows refuses the connection. If the connection is open but no sound arrives while the phone reports that it is playing, Dalu reconnects once by itself (this needs the phone's media to be shown in Dalu). Needs Windows 10 (2004) or later and a Bluetooth radio. Phone calls are not part of this (calls stay on "Calls on this PC").
- **Choose which apps the microphone/camera indicator shows.** With several apps, click the strip to see them all and press "Hide" on one; hidden apps can be turned back on in the settings.
- **Press-and-hold shows itself.** A ring fills where you hold (volume, brightness, Wi-Fi, Bluetooth, and the call mute button).
- **Fewer tabs on a fresh install** (music, timer, shelf, system, power, phone, weather); the rest can be turned on in the settings, and adding a first plugin or shortcut shows its tab. Existing installs keep their tabs.
- Fixed uneven spacing between the music visualizer bars, a thin line across the notch with Liquid Glass "Full", a scroll bar that flashed in the per-app volume list, and a side notch that could be cut off.
- The "same router" wording of the phone link texts (the PC may use a cable) is now in all four languages.

## 1.2.3
- **"Calls on this PC" now tells you how to pair the phone.** Under Settings › Dalu Link › Calls, while the phone is not connected, Dalu shows four short steps for pairing it with this PC over Bluetooth, and a button that opens Windows Bluetooth settings. The steps disappear once the phone is connected (and stay hidden when the feature is off or not available on the PC). Available in all four languages.
- **"Calls on this PC" now connects by itself after you pair the phone.** Before, Dalu tried to register the phone only once when the switch was turned on (or Dalu started); if the phone was not paired yet, it never tried again, so you had to turn the switch off and on or restart Dalu after pairing. It now keeps trying (every 5 s at first, up to every 30 s) until the phone is reachable, and stops when you turn the feature off.
- **Fixed the "Notch position" picture picking the wrong slot.** Each of the five slots had an invisible click zone wider than itself and the zones overlapped, so on scaled or tall screens a click on a slot could pick its right-hand neighbour (and near a boundary on any screen). Clicking anywhere on the picture now picks the nearest slot, and the slot you are about to pick lights up.

## 1.2.2
- **Fixed a thin light line at the top corners of the notch.** On some screen scales (such as 125%, 150% or 250%) the two pieces of each ear and the notch body met on a half pixel, so the picture behind showed through as a hairline. The ears now overlap the body slightly.
- **Fixed a small step where the stream between the notch and a satellite pill leaves the notch.** The cut-out that clears the notch had square corners while the notch's lower corners are round, so the stream root was sliced off straight next to the corner. The cut-out is now rounded like the notch in every theme (it already was with Liquid Glass "Full"), with a small overlap so no seam shows along the corner.
- **Dalu Link 0.4.8** (included): the phone app no longer closes by itself when you disconnect from a PC or pair with a new one by scanning the QR code.

## 1.2.1
- **The notch now appears live in screenshots, recordings and screen sharing even with Liquid Glass "Full".** Before, the notch window was hidden from all capture so that it would not reflect itself, so it was missing or shown with a frozen background. Now the notch window is left out **only while Dalu reads the screen behind it**. The first method that works is chosen: ① the window exclusion of Windows screen capture (recent Windows only), ② the window exclusion list of the Windows magnifier (documented as no longer supported, so a Windows update may break it), ③ otherwise the old way (hidden, and shown with a frozen background only while a capture tool is in use). The method in use is shown in the "Status" line under Settings › Appearance. **① was checked on a Windows 11 PC (26H2, 26300) with screenshots and NVIDIA overlay recording, ② on a Windows 10 (22H2) virtual machine with screenshots.** Other Windows versions, other recorders and a physical Windows 10 PC have not been checked.
- When the collapsed notch turns slim while satellite pills are out, they **go back into the large notch first**, then it shrinks to a line. Coming back, the notch grows first and the pills come out.
- **Slim notch over maximized windows** (Settings › General › Fullscreen, off by default): when the window under the notch is maximized, the notch shrinks to a thin line so it doesn't cover browser tabs and the like. Hovering expands it, and notifications and calls enlarge it. Not applied to windows snapped to half the screen or not maximized.
- **Glass frame rate (60 fps / 30 fps)** under Settings › Appearance. 60 fps by default; 30 fps uses less CPU while the background is moving.
- Much lower CPU and memory use while the settings window is open: the PC call status check (PowerShell) runs only when the feature is on and its page is visible, and the background glow no longer moves. Making the background picture is faster too.
- **Send a bug report or idea** (Settings › About): write and send it from the app; there is also a report page on the website and issue forms on GitHub. Only when you press "Send" are the type, text, contact (optional), Dalu and Windows versions and language sent (no files, screenshots or logs; see PRIVACY.md).
- **Lyrics**: for songs whose lyrics Cider prepares late, they are shown as soon as they are ready instead of waiting for the next try (up to 20 s), checked once a second. "Loading lyrics" is centred in the lyrics area. Cider's own response time is unchanged.
- **Four languages polished**: fixed awkward line breaks (mid-word breaks, one or two characters left alone) in the settings window and website, added the missing Chinese and Japanese plugin descriptions, and made the phone's app download page (Korean only before) available in four languages.
- **What's new after updating**: the notch tells you once after an update, and the highlights are under Settings › About in four languages. Not shown on a fresh install, and can be turned off.
- **Dalu Link 0.4.7**: choose the app's language inside the app (same as the phone, 한국어, English, 简体中文, 日本語); the "Find my phone" notification category is translated.
- **Note: screen sharing and recordings also show the notch and notification content.** If you don't want that, set Settings › Appearance › "Notch in screenshots & video" to "Hidden". The choices are now "Shown" (default) and "Hidden"; the former "Auto" becomes "Shown".

## 1.2.0
- **Calls on this PC (Bluetooth hands-free, experimental)**: answer and make phone calls with this PC's speakers and microphone (Settings › Dalu Link, "Calls on this PC", **off by default**). The notch's answer, decline, hang up, mute and dial buttons work as before, and the call card's "Sound" button moves the audio between phone and PC. Windows handles the call audio; Dalu does not listen, record or store it. The first time, the required component is installed and Windows asks for approval once (uninstalling removes the registration). A phone's hands-free can be registered by only one app, so it can't be used with Phone Link on the same phone; if Phone Link used it, remove the phone from the PC and pair again. If not ready or on failure, the phone app is used as before. Checked on this PC (Windows 11 Insider build) for answering, dialling, mute and switching; not yet on other PCs or builds.
- **Settings reorganized**: the Dalu Link page is grouped into Connection, Calls, Notifications, Music, Files & photos, Clipboard and Screen with calls near the top; other pages reordered and regrouped; "New version notice" moved to About and fullscreen / game settings to General. Descriptions shortened in all languages, and Korean ones use one speaking style. The confusingly named satellite section was renamed.
- **Fullscreen setting reduced to two choices**: "Hide the notch" (behind the app) and "Keep it". Old values map to "Hide the notch". The rarely used **app filter was removed**. "Preview the next song" is marked (Cider), and "Receive files from the phone without asking" renamed to "Receive files from the phone".
- **Photo and sticker previews in phone notifications**: thumbnails in the notch band and small pictures in the reply card for messengers that attach them (phone app 0.3.9+). Uses Android's standard fields, so it works across apps; emoticons without a picture show as text. Sent shrunk over the encrypted connection, shown only, not stored. In conversation notifications the photo sits at its own message (0.4.3+).
- **Phone presence and screen lock (Bluetooth, phone app 0.4.0+)**: detects whether a phone already paired with Windows is nearby. **Only that signal goes over Bluetooth; no notifications, clipboard or files.** "Check presence with Bluetooth" (on) and "Lock when my phone moves away" (off): after 30 s away the notch warns and locks 10 s later (cancelled if you return). Only locks, never unlocks; never locks if Bluetooth is off or never connected. The data connection (network → relay) is unchanged and switches back to the local network within 20 s. The phone asks for "Nearby devices" once.
- **Sound follows where you call from (calls on this PC)**: calls made or answered on the phone stay on the phone, those from Dalu use the PC (a brief switch may be audible right after a phone call starts). Decided once per call; the "Sound" button is never overridden. Can be turned off.
- **Notification buttons (phone app 0.4.1+)**: the notification's own buttons (such as "Dismiss", "Snooze", "Mark as read") appear in the notch card (up to 3) and the phone presses them. Input actions are excluded; buttons that open an app are marked "↗" and may be blocked by Android (experimental). Only button names are sent.
- **Background vocals for NetEase / LRCLIB lyrics**: parenthesised words are separated into secondary lines like Cider's (full-width brackets too); word timing is kept; section marks such as "(Chorus)" and unmatched brackets are left alone. Cached lyrics are converted when read.
- **Removed the phone app's "sound test" and "PC remote control"**, the matching PC setting and code; the PC no longer accepts control commands from the phone ("Find my phone" remains).
- **Choose the call microphone** in Settings › Calls or by holding the mute button during a PC call; only during the call is Windows' default communications recording device switched, then restored (on the next run if interrupted).
- Answer and decline are in the same places in the expanded card as collapsed (decline left, answer right).
- Undo timed app blocks (1 / 6 / 24 h) from Settings › Dalu Link › Notifications.
- Water tab spacing tidied.
- Faster file transfer even with slow phone replies; faster receiving in phone app 0.4.5; photos sent from the PC aren't reported as new.
- Unified header buttons with the pin button and unified battery / weather time text.
- Call audio: restored to the intended side if Windows moves it right after connecting (once, within 4 s); the sound button disables automatic choice for that call; calls from Dalu through the phone app also use the PC; a stray "ended" for another call id no longer clears the active call.
- Typed keypad digits shown next to the number; keypad icon dots equal.
- Notification card spacing, white "Answer" text, small notification button pills.
- **Lyrics**: bracketed words within Cider / Apple Music lines shown as secondary lyrics; no "Up Next" while repeating one track.
- Fixed the top and ears changing colour while dragging a file.
- **Keypad during PC calls**: a 3×4 keypad opens below the notch for phone menus; in-call buttons are round icons in the centre.
- **"Copied number" when dialling**: a phone number on the clipboard is offered at the top (not dialled automatically; password-manager exclusions respected).
- Smooth button transition when answering; PC call state applied at once.
- **Safer settings import**: calendar address, enabled plugins and received-files folder not applied; sound files only from local drives (a network path in someone else's file could leak Windows sign-in data).
- **Agenda**: reads Windows-style Outlook / Exchange time zone names; follows BYMONTHDAY, multiple BYDAY and BYSETPOS in yearly rules.
- Volume applies to 24 / 32-bit alert sounds; `$` in titles no longer garbles messages.
- With two phones connected, one disconnecting keeps the other's status, transfers and calls.
- **Less stutter when expanding**: no more GPU read-back when making the glass shape; stutters are logged as numbers; the first expansion is pre-drawn invisibly at start (the notch appears about 2 s later) and the embedded browser uses its previous graphics engine.
- Upload / download progress notifications ring only once (10 minutes for percentage ones; 30 s for others that only change numbers; conversations and completion still show).
- **Phone app 0.4.6**: closes the call screen it opened with Back only while the call continues and the phone app is in front; reads speaker / Bluetooth from the audio system and doesn't invert action-style labels; a rejected update file no longer stays "downloading"; copy notices recognised even when the copied text contains negative words.

## 1.1.1
- **Removed the notch border line** (Liquid Glass "Full" rim and its setting, and the pills' outline).
- **Removed the eye character** and its idle-time setting: without music the large notch always shows the clock.
- With satellite pills on, the large notch keeps the clock (timers show only in the pills).
- **Apps that keep updating one notification no longer ring endlessly** (such as audio message playback): a new notification replacing an old one from the same app counts as an update, and after four rings in 10 s the app stays quiet (content isn't read).
- Fixed an empty row and small button in the phone app settings when no phone is connected (hidden rows overridden by `display:flex`, also the weather "My location" row).

## 1.1.0
- **Block an app's phone notifications for 1, 6 or 24 hours** from the notch card; nothing is sent to the PC meanwhile and it ends automatically, surviving restarts.
- **The notification center opens on the notch's monitor** (also if already open or its title is unknown).
- **Removed global hotkeys** (plugins can still send key combinations).
- **Fixes from a full audit**: the earbud settings page swallowing notch events, temporary files possibly created outside Downloads from phone file numbers, calendar alarm blocks overwriting titles and old daily or Outlook time zone events disappearing, a missing first lyric word, plugin arguments with spaces, long calendar addresses cut, clipboard size limit and "don't sync" marks, an unresponsive media session freezing track info, and several races and safety issues in phone connection, relay and install scripts. Phone app 0.3.8 (excludes password-manager "sensitive" copies, avoids running out of memory on large images, no crashes on odd notifications, SMS send failures shown, call waiting).
- **View the phone screen on the PC** (**off by default**): the phone asks, and after Android's screen-share permission it appears live (H.264, up to about 720×1280) with a persistent Stop notification; closing the window or losing the connection ends it. With **control allowed** (off by default) clicks tap, drag swipes, the wheel scrolls, right-click goes back, plus back / home / recents / shade and text (needs the phone's accessibility service). Not stored; encrypted phone ↔ PC only.
- **Show the phone's playing media in the player** (off by default) with controls, lyrics and source switching between Cider, other PC apps and the phone.
- **Lyric sync offset** (−2000 to +2000 ms).
- NetEase's "pure music" placeholder is no longer shown as lyrics.
- Phone album art sent for apps that give only an address; position doesn't freeze when playback speed is reported as 0.
- **Phone media lyric sync**: clocks aligned, wireless transfer time and the phone's **output latency** (hundreds of ms on Bluetooth) compensated, small seeks and buffering end reported at once, position frozen while buffering.
- Separate phone-music offset (−1500 to +1500 ms).
- Settings: behaviour sections moved to "Animation", page renamed "Appearance", long descriptions shortened.
- **Phone app update** from inside the app (0.3.0+): the PC sends a newer APK over the encrypted connection, the phone checks hash, signature and version and opens Android's installer; nothing is downloaded from the internet. Older apps reinstall once via the QR.
- The connection service restarts after update or reboot more reliably.
- Fixed black fragments beside the notch when collapsing while pills were hiding.
- Narrowest settings window: slider rows, long sidebar names and buttons fit; Chinese / Japanese wrap between characters.
- Completed translations.
- Fixed descenders (g, j, p, q, y) clipped in one-line text.
- Cards and panels move above the tab icon row.
- **Phone app "Dalu Link" (Android), so Phone Link is no longer needed**: notifications in the notch with replies, find phone, ringer mode and Do Not Disturb from the PC, two-way clipboard and battery. Off by default; the APK ships with Dalu and downloads over Wi-Fi by QR. **Works over mobile data or isolated Wi-Fi** through an optional relay (Cloudflare Worker, separate project) that sees only ciphertext; finds the PC again when its address changes; multiple single-use 5-minute QR codes. **Clipboard sync** (copies from the phone detected through accessibility, or sent by tile, share menu or button; text only, 100,000 characters, excluded copies not sent). TLS with a pinned certificate and QR pairing; notifications and copied text are not stored (PRIVACY.md). New dependencies `cryptography`, `segno`, `websockets`.
- **Choose notifications per app**: all apps except turned-off ones or only chosen ones, optionally excluding silent ones; load the phone's app list; filtered apps' content is never sent. "Turn off this app" button on cards. Fixed saving app lists over 200 characters.
- **Phone tab**: ringer mode, Do Not Disturb (with permission, no false success), find phone, battery. Removed old Phone Link window automation. **Calls**: answer, decline, hang up, dial or search contacts; missed calls. While a call rings or is active the collapsed notch shows who and for how long with answer / decline / hang-up pills; the card has speaker and mute (re-read to confirm). PC media is lowered (per app, 20%) or paused and restored. Speaker and recording are pressed by the accessibility service on the phone's call screen only when asked. Speaker, mute and recording state follow the phone, with recording time. **Phone notification cards** expand on hover, group group chats by room and sender with the app icon, and reply to the latest.
- **File transfer with the phone**: send button or drop onto "Send to phone"; share from the phone to Downloads\Dalu. Progress, speed and cancel on the phone tab and collapsed notch with sounds. 192 KiB chunks, size and SHA-256 verified, up to 8 GB, safe names; only sizes logged.
- **Browse phone photos and videos** (thumbnails, filters, up to 20 at once); only photos and videos are visible; lists not stored.
- **New photo notice** (on by default); nothing moves until you choose.
- **SMS**: recent threads, replies and new messages (needs permission; sent messages don't appear in the SMS app; no MMS / RCS). Phone tab buttons in 4 columns.
- **Control the PC from the phone** (off by default): media, volume, lock, screen off, sleep only.
- Fixed overlap and stuck states found by random testing (560 steps) and aligned small-notch icons.
- Usability: reordered phone and power buttons; drag outlines also on the phone drop area even with the shelf tab hidden; paused art dims; smaller cards without repeated bands for the open room; Wi-Fi "more below" arrow; taller notch window for large cards (240 → 360px); a **Dalu Link settings tab** with per-app switches; drawn icons on the phone remote screen.
- **System tab**: battery, volume, brightness (when adjustable), Wi-Fi, Bluetooth and microphone.
- **Power tab**: lock, screen off and sleep at once; sign out, restart and shut down need a second press within 3 s.
- **Pick Wi-Fi and Bluetooth inside the notch** by holding the tile; passwords go only to Windows; paired Bluetooth devices connect / disconnect (BLE-only devices not listed).
- **Performance tab**: CPU, GPU, memory and network with 60 s graphs; only physical adapters counted.
- **Weather tab**: current, high / low, 3 days and air quality (Open-Meteo). Your location via Windows (10-minute cache, not stored) or a chosen city; only coordinates rounded to about 1 km leave the PC; names from `api.bigdatacloud.net`. Measured air quality first (AirKorea in Korea, nearest OpenAQ station within 25 km elsewhere), otherwise model values marked "estimated". Keys are built into the app (not in the repository). Documented in 4 languages.
- **D-day inside Agenda** with star, done and delete; custom D-days in settings.
- No popups while adjusting from the System tab; battery icon fills; power button hints; glass-style toggles.
- Scrolling lists with per-type Bluetooth icons.
- **Satellite pill items**: nearest D-day, weather, CPU / GPU / memory / network (up to 3, with warnings); clicking opens the tab.
- Fixed black edges on wide pills (capture widened to 1040px) and clipped text on width changes.
- Removed the volume mixer page and hotkey and the "info widgets" page; **picture picker for the collapsed notch style**, glass, agenda view and page transition; settings dim when their tab is off.
- Satellite pills also appear without music (the clock pill only on the music view).
- **Weather icons** in the satellite pill (sun, cloud, rain, snow, fog, lightning, night); the compact clock setting moved under the collapsed notch style, the D-day list into a card, and weather and notification descriptions shortened.
- Cleaned up all languages (about 180 unused translations removed).
- Redrawn picker pictures and shorter descriptions.
- **Alert sounds**: default "Windows Proximity Notification", normalised loudness (up to 200% with a limiter, default 80%).
- Fixed missing page dots on Weather, browser outlines on Agenda buttons, overlapping D-day inputs; power order.
- Plugins duplicating System / Power removed ("Volume" gone, "System" became "Windows tools").
- The notch sinking under windows was fixed first in 1.0.4.
- New dependencies: `winrt-Windows.Devices.Radios`, `winrt-Windows.Devices.Geolocation`.
- Fixed the secondary-lyric shadow shrinking late (max 57 → 21px, normal 17).

## 1.0.4
Fourth fix release (one problem: the notch getting covered).
- **The notch staying under other windows**: the call that re-raises the window (SetWindowPos) passed the 64-bit handle wrongly and Windows rejected it (error 1400), so it could not come back after another program changed the order, nor after fullscreen apps. Fixed, and checked every 3 s without taking focus (not while hidden for games or in "yield" fullscreen mode).

## 1.0.3
- **To-do dates**: date button (default "Today", up to a year ahead); a date alone means 09:00. Dates shown and sorted; adding a past time doesn't ring; dated to-dos ring once. Undated ones behave as before.
- **New version notice and in-app update**: announced once, checked from About, and **"Update now" downloads, installs and restarts** keeping settings; files that don't match the SHA-256 and size in `version.json` are deleted. Only from GitHub releases and only when pressed. Reads only `version.json` at start and every 6 h; an "Update" chip stays on the expanded notch. Can be turned off. Users of 1.0.2 and earlier need to install this one manually.
- **Battery of other wireless audio devices** from the value Windows already has; several devices selectable; low-battery notice. Matches Windows on Galaxy Buds3 Pro; other models not tested.
- **AirPods battery** (off by default): passive advertisement scan while connected, numbers only. **Not yet tested with real AirPods.**
- Fixed slim mode expanding without hovering (hover area shrunk to the line).
- New dependency: `winrt-Windows.Devices.Bluetooth.Advertisement`.
- **Alert sounds**: synthesized tones replaced by Windows sounds from `C:\Windows\Media` (default) or your .wav; length setting removed; settings moved to Notifications.
- **Picture pickers** for notch position (real monitor proportions), theme and satellite pills.
- Matching icons for Num Lock / Scroll Lock; **Insert key** notice.
- Fixed the shadow darkening after the notch shrank with pills (measured difference 0) and a dark band beside it; softer shelf drop area.
- Consecutive notices keep the band and swap content (0.22 s grace).
- Satellite pill padding reduced from 17 to 12px and made equal.
- The notification center is moved to the notch's monitor.
- Notch position slots evenly spaced, still keeping the expanded notch on screen.
- **Removed the green dot and status text on plugin cards** ("Playing…", "Not making sound").
- Fixed the setting that turns off the **Insert key** notice not working, and alert sounds possibly staying silent when the Windows sound choice fell back to the synthesizer.
- **Settings cleanup**: shortened 21 long descriptions (with translations), moved four song notices to Lyrics & Media and four page-dot icon settings to the Tabs section.
- **Colour band below the collapsed Liquid Glass notch and mismatched curve colours at both ends**: the refraction strength (46px) suited the 140px expanded notch, so on the 32px collapsed notch the edges pulled the picture from outside into view. When the refraction width is reduced by element size, the strength is now reduced to 1.1 times that width. The expanded notch and the "Refraction strength" setting are unchanged.
- **Square shadow block, steps and a gap beside the large notch as a satellite pill came out**: the droplet layer masked the notch area with a hard 12px band that cut the shadow. The layer is split so the notch body is removed before the shadow is made (3px band left); measured shadow difference 0. The notch hole is narrowed 2px on each side while the neck moves, closing a thin gap.
- **The notch staying covered by other windows**: it was raised again only at start and when fullscreen apps changed; now checked every 3 s and raised without taking focus (not while hidden for games or in "yield" mode).

## 1.0.2
Second fix release after publishing (user reports and a settings check).

- **A secondary lyric line (parenthesis echo) half cut off when closing**: the line faded while the small notch shrank, so visible letters hit the shrinking bottom edge. The line now disappears first (0.1 s), then the notch shrinks (it doesn't close if another secondary line follows at once).
- **Two motion problems when a notice band (volume, popups) disappears**: ① band text clipped as the notch shrank → text fades first (about 0.12 s), then the notch shrinks and content rises. ② Album light not moving with the content and jumping down by the band height, leaving a black strip and hard line at the top → the music, shelf and plugin page lights were missing from the rule overriding the `margin-top` transition; restored. The light stays at the top while the band leaves.
- **The flag button dimming late when switching to the stopwatch**: disabled buttons became fully bright at the end of the page entrance and then dimmed. The entrance now ends at the element's own opacity (same for other disabled buttons).
- **The notch collapsing while a notice popup was showing**: it now checks the mouse after the popup is gone and keeps the notch until then.
- **Earbuds: a disconnected bud looking on**: with one bud in the case and disconnected (wear state 0 = disconnected, 4 = closed case) old battery / charging stayed bright. The wear state dims that bud (40%) and hovering says "Disconnected" (also in the Settings › Earbuds status card).
- **Empty space under the "Advanced" and "Equalizer" cards on the earbuds settings page**: message lines no longer take a row when empty. All cards and rows on all settings pages were measured; no more such cases.
- **Setting the timer directly**: clicking the large time opens the same picker as to-dos (hours : minutes, − value +, wheel, Done / Cancel). Minutes in steps of 5, hours 0–10, total 1 min–10 h. −1 / +1 / +5 unchanged; doesn't open while running.
- **Monitor for the notch: numbers and picker**: numbers followed device names (DISPLAY1, 2, 5) and skipped; they now match Windows Settings › Display identification numbers (1, 2, 3), checked against this PC. Saved numbers are migrated once (disconnected monitors become the primary). Instead of "Primary / 1 / 2 / 5" buttons, **connected monitors are drawn in their real layout and proportions and picked by clicking** (16:10, 4:3, portrait, ultrawide, stacked, up to 5). The notch's monitor has a small notch mark, and "Primary monitor" below is the default.
- **Configurable alert sounds** (Settings › General): the old PC speaker beep (0.1 s per note, no volume) was short and quiet. Sounds are now synthesized: **type** (chime, bell, marimba, soft), **length**, **volume** (10–100%, separate from Windows), **your file** (.wav up to 10 MB / 30 s, used for all alerts), **preview**. Focus, water and to-do alerts have different melodies. If the file is missing or unreadable the default chime plays.
- **Removed unused settings**: manual "capture mode" (`Ctrl+Alt+P`, Settings › Notifications › "Capture mode notice"). Automatic capture (PrintScreen, Win+Shift+S, recorders, NVIDIA keys) does the same, chosen under Settings › Appearance › "Notch in screenshots & video" (Hidden / Auto / Shown). All 122 settings were checked one by one (no setting key unused in code; the three leftovers were capture-mode related).

## 1.0.1
First fix release after publishing (four animation / behaviour problems found from reports and testing).

- **Content jumping when a notice band appeared or left** (all pages): only the album art moved smoothly while title, artist, slider, dots, pin button and other tabs' content jumped 38px in one frame. `margin-top` was missing from the transition rule used while a page is open; all elements now move with the same spring as the art and notch height. Frame measurements on five pages match the art (max 39.3px, 3.9px per frame).
- **Page dots disappearing while a notice band was up**: hovering the invisible dots opened the icon dock, lengthening the notch without large icons. Dots now show during notices and the dock opens normally.
- **Unpinning collapsed the notch even with the mouse over it**: it now stays and collapses as soon as the mouse leaves (as before when the mouse is outside).
- **Settings › Page transition "Fade" wasn't a fade**: the new page appeared instantly, nearly indistinguishable from "Slide" (slide moves 36px, fade 0). Fade now fades in over about 0.4 s in place. Slide unchanged.

## 1.0.0
**First public release.** Numbers made before publishing (1.1 – 1.9.0) were internal development numbers, so public versions start again at 1.0.0. The pre-release history below is kept.

### Features added before publishing (from tester feedback)
- **Horizontal notch position** (Settings › Display, `notchPos`): one of five places across a 16:9 screen: Far left / Left / Center (default) / Right / Far right. Moves only horizontally. Column width is 1/5 of the 16:9 width for the monitor height (actual width on narrower screens), and the position is pulled inwards so the **expanded** notch (based on the widest 560px shelf) stays on screen. At the far ends there is no room outside for pills, so both pills (up to four items) are placed in **one row on the inner side** (the first next to the notch, the second beyond it), the outer one passing behind and following width changes. The notch window grew from 740px to 1040px (transparent, click region limited to the notch shape, so it covers nothing).
- **Slim notch** (Settings › Display, `slimNotch`, off by default): shrinks the collapsed notch to an empty thin line (92×6px) at the top; hovering the generous invisible area around it (164×14px) expands the notch. No pills in this state; notices appear briefly and return to slim. Independent of position.
- **Hide during games** (Settings › Display › Fullscreen, `hideInGames`, on by default): hides only when the front window covers the monitor and its process loaded a **DirectX (9–12), OpenGL or Vulkan** DLL. It returns after the game, and background capture stops while hidden. Ordinary fullscreen apps such as YouTube, video players, browsers and presentations don't count (default exclusions: browsers, VLC / PotPlayer / MPC / mpv, Office, video calls and remote access; Chromium-based (Electron / CEF / WebView2) and WPF apps are recognised by their framework DLLs; Store apps count only when Windows reports "DirectX fullscreen"). Those follow the existing "When a fullscreen app is on" setting. Windows reporting "DirectX fullscreen" also counts, and if the DLL list can't be read (anti-cheat) covering the monitor is enough. Name executables under **Always treat as games** (`gameAlways`) or **Never treat as games** (`gameNever`, which wins). Only app and graphics DLL names are read. Windowed games not covering the monitor aren't detected.
- **Right-click menu**: "Toggle compact mode" replaced by **"Toggle slim mode"** (same setting as Display › Slim notch). Compact stays in Settings.
- **Stopwatch laps** (Timer › Stopwatch): the flag button records laps while running, stacked in the free space on the right (newest on top): number, total time, time since the previous lap (`+`), to a tenth. With three or more, fastest is green and slowest red. Up to 99, scrollable. Disabled while paused; reset clears. Not saved.
- **Glass transparency** (Settings › Appearance, `glassClear`, 0–100%, default 50%): how transparent the notch is with Liquid Glass "Full". Large notch, pills and neck change together; the top black band stays. The default matches the earlier look (4 languages).
- **Installer when already installed or run twice**: asks **Update (reinstall for the same version) / Uninstall / Cancel** instead of installing again (over the same folder, so no two copies). `Setup.exe -Uninstall` also uninstalls. Running twice or during uninstall reports another install in progress (`-Quiet` updates without asking).

### Fixed before publishing (clipping after boot, right-click menu)
- **Long titles overlapping the source button** (user report): the title width now avoids the real button width, ellipsized if needed (unchanged with a single source).
- **Stale background for over 3 s after re-expanding with Liquid Glass "Full"** (user report): in a multipart `<img>` stream Chromium shows a part only when the next begins, so the last change waited for another frame (3–8 s). Frames are sent twice; in the real app the delay fell from about 3.3 s to 0.4 s (the expand animation) over six repeats.
- **Bottom sometimes clipped when expanding** (user report): ① the spring overshoots and the click region's 10px margin could cut it at high elasticity (1.7px at 160%, up to 7px at 200%) → the margin follows elasticity. ② Region calls could run unordered in Python and an old smaller region overwrite the latest → calls are numbered, old ones dropped, processed one at a time and applied once more after the transition.
- **Removed "Show / hide lyrics" from the right-click menu** (the lyrics button and Settings remain).
- **Square patches on Liquid Glass buttons**: size was measured during the entrance scale, making a 50×24 filter on an 88×41 button. Layout size (`offsetWidth/Height`) is measured instead.
- **Liquid Glass showing a blank background with "Shown"**: the first frame was frozen even if blank after boot. A nearly single-colour frame isn't frozen; it waits for a real one (frozen anyway after 8 s). Settings explain that "Shown" freezes the background and recommend "Auto".
- **Content jumping under the band when switching tabs during a popup**: the tab animation overrode the downward `translate`; the offset is kept during transitions. Clipped popup text tops fixed.
- Title and artist moved up 5–6px away from the play buttons.
- **Quick clicks in Settings being swallowed or lagging** (all settings), three causes: ① the whole screen recomputed on every change (up to 50 ms at 4× CPU slowdown) → only changed parts update (click handling 121 ms → 1–6 ms, full redraw 52 → 0.5 ms). ② The notch picked changes up late (140 ms batching + polling) → toggles, choices and buttons send after 30 ms and the notch fetches at once. ③ Save requests could arrive out of order → one at a time, merging changes (25 rapid clicks: one request in flight, final value matches).
- **Earbud custom equalizer sliders reacting much later**: ① each curve send waited 3 s for an acknowledgement the buds never send (measured about 3.0 s on Buds3 Pro) → 0.05 s, now about 0.1 s (5 per second); 12 rapid curves matched what was read back and restored. ② It sent only 0.35 s after release → now sends while moving, one at a time with the latest value, 80 ms apart, and immediately on release (reset too).
- **The slim notch's hover area not receiving the mouse**: the transparent area lacked pointer events, so only the 6px line worked. Fixed and checked with the real mouse (expands 60px to the side, returns when leaving).
- **At most 6 buttons per plugin** (3×2 tiles): Spotify lost "search current track", Volume the 75% preset, App launcher Figma and Epic Games. JSON plugins use the first 6 `actions` (limit was 24); noted in the plugin guide.
- **Content staying 38px low after returning to the media tab as a popup left**: band offset and tab animation both moved `translate` with overlapping transitions. The offset now uses `margin-top`, which no animation touches. Not reproducible in headless tests (45 random runs) even before, so the real screen still needs confirming; a safeguard corrects a stuck band state within 1 s.
- **One notice style**: expanded notices were small grey bubbles unlike the collapsed pill; now the same layout as a **band at the top of the notch** (the notch grows 38px, content moves down, returns later). Repeating notices such as volume update in place. Album / page light continues behind the band. The notch window grew from 200 to 240px.
- **Corner radius lagging while collapsing**: `--r` was missing from the transition list, so outline and glass jumped while corners followed slowly.
- **Right-click menu clipped after a few seconds** (introduced during development): the new window-size self-repair shrank the enlarged menu window; height isn't checked while the menu is open.
- **Bottom clipped after auto-start at boot**: DPI was derived from the pywebview screen width, which flickered between 1.5 and 1.0 after boot. Now uses the system DPI (`GetDpiForSystem`) and per-monitor DPI, and a watcher re-fixes the window size every 3 s if it differs.

### Fixed in the final pre-release check
- **A developer PC path and old name in one place of the build**: leftover pywebview debug logging was copied into `runtime`. Removed, and the build now stops if any text file in `app` + `runtime` contains this PC's user path or the old name.
- Translated the monitor picker's first button left as "Primary" in Chinese and Japanese.
- **Settings cleanup**: ① removed "Center the notch"; ② notice duration in seconds (default 3.2 s) instead of percent (`peekTime` → `peekDur`); ③ shortened the capture description; ④ moved "Clock in the small notch" under "Small notch"; ⑤ explained Slide vs Fade; ⑥ removed the "Applied" message on earbud changes.
- **Bottom clipped when the tab icons folded back to dots**: the click region shrank before the notch; now grows at once and shrinks after the animation.
- **Hover the page dots for tab icons**: resting on the dots (0.13 s) turns them into 20px icon buttons and extends the notch 23px (names on hover). Can be turned off; delays (`tabDockDelay` 130 ms, `tabDockLeave` 260 ms) and margin (`tabDockMargin` 10px) adjustable.
- **License set to PolyForm Noncommercial 1.0.0**: free personal use and modification, no commercial use; name and icon excluded (`TRADEMARK.md`), official downloads and SHA-256 in `SECURITY.md`; SPDX headers added.
- **Chinese / Japanese check**: all 11 settings pages, 11 notch pages and notices rendered in 4 languages. Fixed an empty capture-mode icon, a mid-word wrap of a Japanese noise-cancelling label and truncated capture notices.
- **All 116 settings checked**: notice duration not applying to track-change and text notices; 24-hour off affecting only the clock; three duplicated earbud toggles merged; outdated descriptions; window title not changing with language.
- **A bright translucent band sometimes left around the expanded notch**: only visible on the real screen. The culprit was the rim line (`.rimring`) occasionally clipped wrongly by GPU compositing; moved to its own layer (`will-change`).
- **Left notification dot appearing before the large notch finished collapsing** without music; the wait now applies, and an unnecessary 1.5 s extra wait was removed.
- **The source button flashing on expand** with a single source: the entrance animation overrode its hidden state. Also shown only after two sources persist over 1.2 s; sources are logged.
- **Clipboard list drawn on one line**: the item class name `clip` collided with the notch frame.
- **Notch stuck open after leaving an input**: the to-do input now closes on focus loss or 15 s idle.
- **Click-through doing nothing**: the whole window also needed the pass-through style; turning it on shows how to turn it off (Ctrl over the notch).
- **Invisible volume button** on the music page and volume / source buttons popping out early.
- Lists (clipboard, agenda, shortcuts, plugins) losing their entrance animation when data arrived late; water hour ticks animate too.
- The English water page "Settings" button covering the "09" tick (icon only now).
- File shelf cards' top and × clipped on hover.
- Korean two-line button labels now break at spaces.

### New
- **Settings redraws briefly showing empty or default earbud equalizer, mixer and app list**: last known values are kept and shown at once; the 3 s preset table read removed.
- **Capture settings merged** into one "Hidden / Auto / Shown" row (Auto = former automatic capture, default).
- **Earbud equalizer and advanced settings**: ① presets and a **9-band custom** curve (63 Hz–16 kHz, −10 to +10) sent to the buds; ② **noise control with one earbud** (same setting as Samsung's app, confirmed on Buds3 Pro; Buds2 / Buds2 Pro / Buds3 read the same place but only Buds3 Pro was tested). Samsung's gaming mode needs a Samsung codec and is not included (Buds3 Pro didn't answer the command).
- Unified the Korean spelling of "earbuds".
- **NVIDIA recording failing "because of Python"**: Liquid Glass "Full" excluded the notch from capture and NVIDIA refused desktop recording (`NVFBC_ERROR_PROTECTED_CONTENT`). Choosing **Shown** under "Notch in screenshots & video" (default then "Hidden") captures the notch and allows recording (frozen background). Capture-mode hotkey can be turned off; NVIDIA's `Alt+F9` detected.
- **New to-do time picker** inside the notch (± buttons or wheel, 5-minute steps, clear time) instead of the browser's popup.
- **Week / month view in Agenda**, with past events, arrows, today by month name; default view and week start in settings.
- **To-do early reminder** 5 / 10 / 15 minutes before (off by default).
- **Snooze** from the clock button on to-dos and water (default 10 min).
- **"Apps that notified" list** in Settings › Notifications with per-app switches; only app names and counts are remembered (see `PRIVACY.md`).
- **"Capture mode notice"** can be turned off.
- **"Notch border line"** can be turned off with Liquid Glass "Full".
- Settings window taskbar icon and title now Dalu instead of Python, grouped as Dalu.
- New app icon as the settings window logo.

### Checks made for this release
- Automatic and visual checks of clipping, overlap and overflow across 4 languages × 12 notch pages and 11 settings pages (only the English overlap above).
- Animations checked frame by frame: collapse / expand, 11 page transitions, peek, toasts, pills, to-do / water / shelf / volume / plugins.
- Soft-lock checks: hovering, rapid in/out, right-click menu, to-do input, volume popover, and returning to normal after 160 random actions, including with the real mouse on the notch monitor.

### Features in this version
- Music (Cider, Windows media control apps): word-synced lyrics, controls, volume, album-colour and glass themes, Liquid Glass.
- Focus and daily life: Pomodoro, timer / stopwatch, water, to-dos, agenda (.ics), clipboard history (optional), file shelf, shortcuts, plugins.
- System notices (volume, brightness, Caps Lock, input language, charger, network, headphones, earbuds), Windows notification dot, satellite pills, Samsung earbud battery and noise control.
- 4 languages, installer (Setup.exe) and portable zip, privacy notice (`PRIVACY.md`).

---
## Pre-release development history (internal numbers 1.x – 1.9.0)

## 1.9.0
### Icon
- **New app icon**: a notch hanging against a night sky with a crescent moon below (moon = "dal" in Korean). Tray and installer use the same picture.
- Chinese text that used Apple's term "灵动岛" now says "刘海" (notch).
- **Release documents**: added `PRIVACY.md` (4 languages) and an "unofficial project / trademarks" note in the README; `INSTALL.md` explains the SmartScreen warning and SHA-256 check in 4 languages; the build writes `Dalu-<version>-SHA256.txt`. LICENSE copyright is "Dalu authors".

### Added
- **4 languages: Korean, English, Simplified Chinese, Japanese** across the notch, settings, plugins, notices, tray and installer. First run follows the Windows language (English otherwise); change in Settings or the right-click menu. Per-language fonts and slider units; missing text shows English. Add new text to `i18n_cjk.js` too.
- **"Apps to ignore"** for the notification dot (comma separated, partial names allowed).

### Changed
- **Settings cleanup**: removed "Turn off all animations" (same as the "Off" preset), fixed a hard-coded hotkey in the capture description, shortened the notification description, added missing descriptions.
- Web shortcut names, launcher suggestions and "(No title)" events are localized.
- Plugin JSON accepts `zh` and `ja` for `name` / `desc` / `label` (English if omitted).
- Chinese / Japanese earphone and headphone device names are recognised.

### Fixed
- **"Click-through" doing nothing**: `WS_EX_TRANSPARENT` alone isn't enough; combined with the layered style so clicks pass through. A notice explains how to turn it off (Ctrl over the notch).
- File shelf cards and × clipped on hover (area enlarged with matching padding).
- Music page volume button invisible until volume was touched.

## 1.8.11
### Fixed
- **Fixed the real cause of the music panel (and other pages) sometimes showing square edges.** Liquid Glass lens filter ids were built from the cache size, so after cleaning up temporary filters (gc) a differently shaped filter (including one with corner radius 0) got the same id. With duplicate ids the browser uses the first filter, so when a radius-0 square lens was used the edge refraction band looked square (sometimes, depending on the order of transitions). Ids now only increase and never collide. (Restoring the frame radius in 1.8.10 was needed too, but this was the root cause.)
- **Plugin connection dots**: plugins where connection means nothing (volume, system, web shortcuts and so on) no longer have a dot (a grey off dot used to remain). Only plugins with a connection state (Cider, Spotify, Discord, Apple Music, browser media) show it: green when connected, grey otherwise.

## 1.8.10
### Fixed
- **Square edges sometimes seen when entering the music panel**: when the Liquid Glass lens was reapplied for a new size it read the corner radius from the notch frame, which 1.8.9 had set to 0, so the edge refraction band became square. Restored the radius.
- **Plugin (and launcher) buttons clipped at the scroll area edge while growing in**: during the spring they exceeded the area by up to about 3px. The area is 8px wider on all sides with the same padding (button positions unchanged).
- **Plugin green light (connected)**: now only for plugins where connection matters (Cider, Spotify, Discord, Apple Music, browser media) and only when actually connected. Plugins needing no connection have none, and "not connected" states such as "Cider is not running" no longer light it (the status text is still shown).

## 1.8.9
### Fixed
- **The large notch's content sticking out about 1px beyond the border** (all tabs, collapsed too) and **the ear-side line distorting, thinning or disappearing during expanding, collapsing and wobbling**, fixed structurally.
  - The shape that clips the content and the border line are made from the same path (CSS `shape()`). Drawn with fractional coordinates without rounding, so the content edge and the outer edge of the line always coincide, the thickness is constant (2 pixels at 150% scale) and the ear curve, side and bottom corner are one unbroken path. The bottom line's brightness also fades into the side colour along the corner (the seam used to show).
  - Removed the cause of the inner reference point shifting up to 1px while moving (the transparent `border` that reserved the ear area was rounded down to whole physical pixels). That is why it matched only when fully expanded.
  - Older WebView (Chromium below 135, no `shape()`) falls back to the old way.
- **Side lines under the ears appearing cut when expanding with a satellite pill, and both sides appearing cut when the pill made the notch wobble**: the neck hole for the pill removed the line while expanding, after the neck had snapped, and when bulges appeared on alternate sides. Now it opens only while the neck is actually connected in the collapsed state, only as wide as the neck (above the ear curve unchanged), and not while expanding.

## 1.8.8
### Fixed
- **The ear border line not matching the large notch during expanding / collapsing and while it wobbled as pills came out.** Why it matched only when fully expanded:
  - Drawing the line as mask pieces rounded each piece separately when the width and ear size were fractional (while moving), so thickness varied by 1–3 pixels and the mask shaved the outer pixel. The line is now drawn with an inset box shadow and border so its thickness is constant (whole physical pixels), and the ear curve joins the side line tangentially. The shaping mask cuts 1px further out so the line isn't shaved.
  - Removed dimming only the side line while a pill moved (the ear curve stayed, so they looked separate). Clearing the line on the side where the neck attaches is unchanged.
- Measured frame by frame at 100% / 125% / 150% / 200% scale over the whole expand / collapse range and fractional wobble (0.25–4.2px): line thickness left and right and the ear-to-side alignment stay constant.

## 1.8.7
### Fixed
- **The white border of the large notch (Liquid Glass + album theme) off by about a pixel**: ① at scales such as 150% a 1px line is 1.5 physical pixels, so the left line drew 2 and the right 1. Thickness is now a whole number of physical pixels (2 at 150%) so left, right and bottom match. ② The ear curve edge was about 0.4px outside the straight side, causing a one-pixel kink where they join (edges of curve, line and bottom corner now align).

## 1.8.6
### Fixed
- **The large notch and ears are now one object.** In 1.8.5 the content (light) reached the ears, but the glass body (refraction lens, base, theme colour) and the border were still drawn inside the notch rectangle, so the boundary showed up close.
  - The glass body now extends into the ear area so the lens, dark glass base and theme (Black / Glass / Album colour) cover notch and ears as one sheet (measured at the top-right corner: ear (15,25,40) / notch beside it (16,28,44)).
  - The rim reflection is one unbroken outline from ear curve to side to bottom corner instead of separate lines. Clearing the line where a pill touches is unchanged.
- This replaces 1.8.5's extra glass paint on the ears.

## 1.8.5
### Fixed
- **Ears (the concave corners beside the top of the notch) painted separately and looking split from the notch, fixed structurally.** They were painted apart from the notch, so the album-colour light (blue at the top right, for example) and glass base didn't reach them (notch blue, ear black) and the vertical side line ran up to ear height. The frame holding the notch content now extends into the ear area and only the shape is clipped to notch body + ear curves, so album light, page light and glass continue into the ears (also without Liquid Glass). The inner ear curve has a thin glass rim joined to the side reflection, and the vertical line at ear height is gone.
- Replaces the 1.8.4 ear gradient.

## 1.8.4
### Fixed
- **Visibly fixed ears not following Liquid Glass / theme.** 1.8.3 painted them using colours for the full notch height, and the top of the collapsed notch is black, so ears still looked almost black. Now within their own height they go from black at the top (joining the bezel) to the theme / album colour at the bottom (joining the notch side), with a thin glass reflection on the inner curve.

## 1.8.3
### Fixed
- **Liquid Glass and theme not applied to the ears**: they were flat translucent black, unlike the top of the collapsed notch (showing the screen behind, shading into the theme colour). With Liquid Glass "Full" the ears are real elements painted with the same material as the body (background + same gradient, all themes). Ear size changes with the same spring as the notch.
- The large notch's colour band (`--gb-*`) transition was overridden by another rule, so colours jumped on collapse / expand; fixed.

## 1.8.2
### Fixed
- **Ears**: ① their shape distorting briefly when the notch collapsed (size now uses the same spring as the notch; only the curve radius used to change at once); ② with Liquid Glass "Full" ears use the same translucent material as the notch top (black 0.92) and the side reflection leaves the ear region empty so ear and notch read as one.
- Widened the `body` box to the full window width (room for the notch to move).
- **The ends of the large notch and the neck root looking clipped by a square** because the clip region was rectangular: with Liquid Glass "Full" the hole for the large notch had square corners and didn't match its rounded corners and neck root while wobbling or being pulled. The hole and body silhouette now use the same radius (transitioning with the same spring), and the neck and bulge glass colours use the same height reference so they don't look like black wedges.
- **A hard square sliding sideways when the notch was pulled, making the side look cut**: a round bulge (same droplet filter layer) is attached to the neck root on the pulled side, so the side swells towards the pill and the neck flares at both ends. The swelling depends on pull and neck thickness, and the rim is cleared as wide as the swelling.

## 1.8.1
### Fixed
- **Rebuilt the large notch, neck and satellite pill as "one droplet".** Drawing them separately felt off and caused a gap between notch and neck. They are now computed together every frame.
  - **Out**: the neck stretches as the pill leaves the side, **the large notch is pulled towards it**, and when the neck snaps it is released and **sways and settles**.
  - **In**: the pill approaches as if drawn, the neck forms, the notch is pulled that way and sways after absorbing it.
  - The neck is attached from the notch side to the pill every frame with no gap; body and clip region move with the same values. The left pill is a mirror.
  - **The rim reflection splitting the body**: where a neck or pill touches, the rim is cleared roundly to the neck thickness (no hard boundary when entering either), and the side rim is dimmed while moving so wobble doesn't look cut. More sways after the neck snaps.
- **Timer / stopwatch selector ellipse sometimes misplaced**: when fonts changed late or a hidden page appeared, button width changed but the ellipse kept the old size; it now realigns whenever a button resizes.

## 1.8.0
### Changed
- **The notification dot stays.** It used to disappear after 8 s; now it stays until you click it, open the Windows notification center or handle all new notifications in Windows. A **red dot** sits at the top right of the bell, with a number for two or more.
- **Clicking it opens the Windows notification center** (Win+N on 11, Win+A on 10; left alone if already open).
- **Liquid Glass "Full" + album colour theme apply to the large notch like the pills.** The collapsed notch is 32px high, so the old colour band (based on 140px) looked almost black. Collapsed it now shows glass + theme colour at the pill's proportions and eases back when expanded (same for Black / Glass).
### Fixed
- **Sides cut or gaps with the neck while the notch wobbled with Liquid Glass**: the hole stayed in place while the notch moved; body, neck and hole now follow the notch's actual motion (also within wobble caused by the other pill).
- The notification dot's **bell pushed off centre** (an empty text slot took space).
- The timer / stopwatch **selector ellipse** looking odd mid-way because of overshooting spring; now a non-overshooting curve.

## 1.7.0
### Added
- **Windows notifications shown as a small dot.** When a messenger or other app notifies, a round pill with a bell appears beside the large notch (left) for about 8 s. The number grows with more notifications; click to dismiss. Also beside the small notch without music.
  - Titles and content are neither read nor stored; only whether there is a new notification and from which app (all on this PC).
  - Off by default: Settings › Notifications › "Show Windows notifications as a small dot". Notification access must be allowed in Windows Settings › Privacy & security › Notifications.
  - Notifications already waiting when turned on don't count as new.

## 1.6.1
### Fixed
- **A gap between the neck and the large notch**: while wobbling, neck and body followed the same value coarsely and drifted a few px; they now read the notch's actual motion every frame. The neck also reaches to the pill's position (wide pills bouncing far used to look detached).
- **A wide satellite pill cut midway while the notch expanded**: the click / draw region isn't shrunk while the pill goes in.
- **Pills entering ignoring the notch corner radius**: hidden pills sit small and low in the straight middle of the side, grow vertically as they come out and thin first as they go in.

## 1.6.0
### Changed
- **Up to two items per satellite pill** (four in all). The clock stays visible with timer and stopwatch on: earlier items fill the right side first, split in half (three: two right + one left). With two items a pill is wider with a divider, and clicking a side opens that item's page.
### Fixed
- **Album art and lyric line clipped by the bottom corner while collapsing**: the spring dipped below the collapsed height and came back (especially at slow speed); only collapsing no longer overshoots. The bounce on expanding is unchanged.
- With slow animation the click region shrank before the collapse finished and could clip (the timing now follows animation speed).

## 1.5.0
### Added
- **Up to two satellite pills.** The right one comes out first, then the left (about 1 s later). The first item (Pomodoro > timer > stopwatch > clock) goes right, the next left. The left one comes out as a mirror image and wobbles the other way.
- **Timer and stopwatch at the same time.** They are independent: leave one running and start, stop or reset the other from another tab; a tab shows a small dot while it runs elsewhere. (Switching tabs used to reset it.)
- **Automatic capture mode**: reduces the problem of the notch not appearing in screenshots and recordings with Liquid Glass "Full". Pressing `PrintScreen`, `Win+Shift+S`, `Win+Alt+R` or `Win+Shift+R`, or running OBS or Bandicam, turns capture mode on (the notch is captured and the background pauses). Can be turned off in Settings. A very quick `PrintScreen` may be missed.
- Added `LICENSE` (MIT) to the source.
### Changed
- **Removed the shrinking ring from the stopwatch** (it restarted every minute and meant nothing). A blue stopwatch icon blinks while it runs and dims when stopped. The chip inside the collapsed notch does the same.

## 1.4.0
### Changed
- **Blocking notch dragging now really works.** In 1.3.0 the window library's default dragging remained, so it still moved (don't distribute 1.3.0).
- Removed "Reset notch position" from the right-click menu. Resetting is only the "Center the notch" button in Settings › Display.
### Added
- **Settings window animation is adjusted separately from the notch.** Turn it on / off and set speed under Settings › Animation › "Settings window". Slowing the notch doesn't affect the settings window; only the animation preview follows the notch setting.

## 1.3.0
### Changed
- **The notch can no longer be dragged.** It stays at the top centre of the chosen monitor and realigns when the monitor layout changes.
- **Drag the progress bar to seek.** While dragging, the bar and times follow your hand and playback jumps on release. A single click also seeks, and dragging outside the bar is limited to start–end.

## 1.2.0
### Added
- **Apple Music lyrics (through Cider)**: with Cider running and signed in to Apple Music, tracks playing in other apps such as Spotify or a browser are looked up on Apple Music and word-synced lyrics are fetched. Tried first, then NetEase and LRCLIB. Can be turned off in Settings › Lyrics. Skipped without any effect if Cider is missing or closed.
- The app never handles Apple servers or tokens itself; it only calls the local Cider API on your PC.

## 1.1.0
### Added
- **Notch size** setting (Settings › Display, 80–200%): the notch and its text, buttons, lyrics and satellite pills scale together. The top-centre position is kept.
- The installer recognises updates: if a newer version is installed it asks before downgrading.

## 1.0.0
- First release: a phone-style island overlay, Cider / media controls, word-synced lyrics, timer and Pomodoro, notifications, earbud (Galaxy Buds) battery and noise control, plugins, Liquid Glass, satellite pills (droplets), settings window, installer.
