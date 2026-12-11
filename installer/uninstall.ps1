# Dalu 제거 스크립트 / Uninstaller
# 기본은 사용자 데이터(%APPDATA%\Dalu: 설정, 할 일, 가사 캐시)를 남긴다. -RemoveData 로 함께 지운다.
param(
    [string]$InstallDir = $PSScriptRoot,
    [string]$StartMenuDir = (Join-Path $env:APPDATA 'Microsoft\Windows\Start Menu\Programs'),
    [string]$RegistryRoot = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall',
    [string]$RunKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Run',
    [string]$DataDir = (Join-Path $env:APPDATA 'Dalu'),
    [string]$NotifyKey = 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Notifications\Settings',   # 시험용으로만 바꾼다
    [switch]$RemoveData,
    [switch]$Quiet,
    [switch]$FromTemp,
    [switch]$FromSetup,        # Setup.exe 가 시작시켰다: Setup.exe 가 끝나면서 잠금을 놓을 때까지 잠깐 기다린다
    [string]$LockName = 'Local\Dalu-Setup-Uninstall'   # 설치/제거가 동시에 돌지 않게 하는 이름 있는 잠금 (시험용으로만 바꾼다)
)
$ErrorActionPreference = 'Continue'
$AppName = 'Dalu'
$UninstallId = 'Dalu'
$RunName = 'Dalu'
$uiLang = if ($env:DALU_UI_LANG) { $env:DALU_UI_LANG } else { (Get-UICulture).TwoLetterISOLanguageName }      # ko | zh | ja | 그 밖은 영어
function T($k, $e, $z, $j) { switch ($uiLang) { 'ko' { $k } 'zh' { if ($z) { $z } else { $e } } 'ja' { if ($j) { $j } else { $e } } default { $e } } }
Add-Type -AssemblyName PresentationFramework

# 자기 자신이 설치 폴더 안에 있으면 지울 수 없으니, 임시 폴더에 복사해서 거기서 다시 실행한다
if (-not $FromTemp -and $PSScriptRoot -and ($PSScriptRoot.TrimEnd('\') -ieq $InstallDir.TrimEnd('\'))) {
    $tmp = Join-Path $env:TEMP ('dalu-uninstall-' + [guid]::NewGuid().ToString('N').Substring(0, 8) + '.ps1')
    Copy-Item $PSCommandPath $tmp -Force
    # Start-Process 는 배열 인자를 따옴표 없이 이어 붙인다: 공백이 든 경로(기본 설치 위치도 그렇다)는 직접 따옴표로 감싸야 한다
    function Q($v) { '"' + ([string]$v -replace '(\\+)$', '$1$1') + '"' }          # 끝의 역슬래시는 닫는 따옴표를 가리므로 두 배로(뒤 인자가 경로 안으로 합쳐지던 것)
    $argList = '-NoProfile -ExecutionPolicy Bypass -File ' + (Q $tmp) + ' -InstallDir ' + (Q $InstallDir) + ' -StartMenuDir ' + (Q $StartMenuDir) + ' -RegistryRoot ' + (Q $RegistryRoot) + ' -RunKey ' + (Q $RunKey) + ' -DataDir ' + (Q $DataDir) + ' -NotifyKey ' + (Q $NotifyKey) + ' -LockName ' + (Q $LockName) + ' -FromTemp'
    if ($FromSetup) { $argList += ' -FromSetup' }
    if ($RemoveData) { $argList += ' -RemoveData' }
    if ($Quiet) { $argList += ' -Quiet' }
    Start-Process powershell.exe -ArgumentList $argList -WindowStyle Hidden
    exit 0
}

# 설치/제거가 이미 돌고 있으면(제거를 두 번 눌렀거나 설치 중이면) 겹쳐 실행하지 않는다. 임시 사본에서 다시 실행된 뒤(= 실제 작업을 하는 프로세스)에 잠금을 잡는다.
$script:LockMutex = New-Object System.Threading.Mutex($false, $LockName)
$got = $false
$waitMs = if ($FromSetup) { 15000 } else { 0 }
try { $got = $script:LockMutex.WaitOne($waitMs) } catch [System.Threading.AbandonedMutexException] { $got = $true }
if (-not $got) {
    if (-not $Quiet) { [void][System.Windows.MessageBox]::Show((T "다른 설치 또는 제거가 이미 진행 중이에요. 끝난 뒤에 다시 실행해 주세요." "Another install or uninstall of Dalu is already running. Please try again when it has finished." "已有另一个 Dalu 安装或卸载正在进行。请等它结束后再试。" "別の Dalu のインストールまたはアンインストールがすでに実行中です。終わってからもう一度実行してください。"), $AppName, 'OK', 'Information') }
    if ($FromTemp) { Start-Process cmd.exe -ArgumentList ('/c ping -n 3 127.0.0.1 >nul & del /f /q "' + $PSCommandPath + '"') -WindowStyle Hidden }
    exit 2
}

if (-not $Quiet) {
    $r = [System.Windows.MessageBox]::Show((T "$AppName 를 제거할까요?" "Uninstall ${AppName}?" "要卸载 $AppName 吗？" "$AppName をアンインストールしますか？"), $AppName, 'YesNo', 'Question')
    if ($r -ne 'Yes') {
        if ($FromTemp) { Start-Process cmd.exe -ArgumentList ('/c ping -n 3 127.0.0.1 >nul & del /f /q "' + $PSCommandPath + '"') -WindowStyle Hidden }          # 임시 복사본을 남기지 않는다
        exit 0
    }
    if (-not $RemoveData) {
        $r2 = [System.Windows.MessageBox]::Show((T "설정, 할 일, 가사 캐시 같은 내 데이터도 함께 지울까요?`n(아니요를 고르면 데이터는 남겨 두어 나중에 다시 설치해도 그대로 쓸 수 있어요.)" "Also delete your data (settings, to-dos, lyric cache)?`n(Choose No to keep it for a future reinstall.)" "是否同时删除你的数据（设置、待办、歌词缓存）？`n（选择`“否`”会保留数据，以后重新安装时可继续使用。）" "設定・タスク・歌詞キャッシュなどのデータも一緒に削除しますか？`n（「いいえ」を選ぶとデータは残り、再インストールしてもそのまま使えます。）"), $AppName, 'YesNo', 'Question')
        if ($r2 -eq 'Yes') { $RemoveData = $true }
    }
}

# 실행 중이면 끈다 (설치 폴더 안의 프로세스만)
$prefix = ($InstallDir.TrimEnd('\') + '\').ToLowerInvariant()
Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.ExecutablePath -and $_.ExecutablePath.ToLowerInvariant().StartsWith($prefix) } | ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }
Start-Sleep -Milliseconds 800

# 집중 모드로 알림을 꺼 둔 채 제거하면 되돌릴 '다음 실행'이 없다: 여기서 되돌린다(아직 우리가 끈 상태일 때만)
$dndState = Join-Path $DataDir 'island\dnd_state.json'
if (Test-Path $dndState) {
    try {
        $prev = (Get-Content $dndState -Raw | ConvertFrom-Json).prev
        $toast = 'NOC_GLOBAL_SETTING_TOASTS_ENABLED'
        if ((Get-ItemProperty -Path $NotifyKey -Name $toast -ErrorAction Stop).$toast -eq 0) {
            if ($null -eq $prev) { Remove-ItemProperty -Path $NotifyKey -Name $toast } else { Set-ItemProperty -Path $NotifyKey -Name $toast -Value ([int]$prev) }
        }
        Remove-Item $dndState -Force
    } catch {}
}

# 시작 프로그램 항목: 우리가 설치한 것을 가리킬 때만 지운다
try {
    $cur = (Get-ItemProperty -Path $RunKey -Name $RunName -ErrorAction Stop).$RunName
    if ($cur -and $cur.ToLowerInvariant().Contains($prefix)) { Remove-ItemProperty -Path $RunKey -Name $RunName -ErrorAction SilentlyContinue }
} catch {}
# PC로 통화 구성요소(희소 패키지 Dalu.PcCall)의 등록을 푼다. 진짜 설치(기본 제거 프로그램 위치)이고 이 설치본이 구성요소를 들여왔을 때만: 시험용 임시 설치는 이 PC 의 등록을 건드리지 않는다.
# 인증서 신뢰(LocalMachine\TrustedPeople)는 관리자 권한이 필요해서 그대로 둔다(윈도우 '인증서 관리'에서 지울 수 있다).
if ($RegistryRoot -eq 'HKCU:\Software\Microsoft\Windows\CurrentVersion\Uninstall' -and (Test-Path (Join-Path $InstallDir 'app\pccall\DaluCall.msix'))) {
    try { Get-AppxPackage -Name 'Dalu.PcCall' -ErrorAction SilentlyContinue | Remove-AppxPackage -ErrorAction SilentlyContinue } catch {}
}
# 바로가기 / 제거 프로그램 등록
Remove-Item -Path (Join-Path $StartMenuDir "$AppName.lnk") -Force -ErrorAction SilentlyContinue
Remove-Item -Path (Join-Path $StartMenuDir "Startup\$AppName.lnk") -Force -ErrorAction SilentlyContinue          # 예전 버전이 시작 프로그램 폴더에 둔 바로가기
Remove-Item -Path (Join-Path $RegistryRoot $UninstallId) -Recurse -Force -ErrorAction SilentlyContinue
# 사용자 데이터
if ($RemoveData -and (Test-Path $DataDir)) { Remove-Item -Path $DataDir -Recurse -Force -ErrorAction SilentlyContinue }

# 설치 폴더는 이 스크립트가 끝난 뒤에 지운다 (PowerShell 이 쓰던 파일이 없으니 바로 지워도 되지만, 안전하게 잠깐 기다린다)
Start-Sleep -Milliseconds 300
# Dalu 가 놓은 것만 지운다. 폴더 자체는 비었을 때만 지운다(같은 폴더의 다른 파일은 그대로 둔다)
foreach ($n in 'app', 'runtime', 'uninstall.ps1', 'dalu.ico', 'THIRD_PARTY_NOTICES.txt', 'VERSION.txt') {
    Remove-Item -LiteralPath (Join-Path $InstallDir $n) -Recurse -Force -ErrorAction SilentlyContinue
}
if ((Test-Path -LiteralPath $InstallDir) -and @(Get-ChildItem -LiteralPath $InstallDir -Force -ErrorAction SilentlyContinue).Count -eq 0) { Remove-Item -LiteralPath $InstallDir -Force -ErrorAction SilentlyContinue }
$left = @('app', 'runtime' | ForEach-Object { Join-Path $InstallDir $_ } | Where-Object { Test-Path -LiteralPath $_ })
if ($left.Count) {          # 아직 잠긴 파일이 있으면 잠시 뒤에 다시 지운다. 마지막 rmdir 는 /s 없이: 빈 폴더일 때만 지워진다
    $cmd = '/c ping -n 3 127.0.0.1 >nul'
    foreach ($p in $left) { $cmd += ' & rmdir /s /q "' + $p + '"' }
    Start-Process cmd.exe -ArgumentList ($cmd + ' & rmdir "' + $InstallDir + '"') -WindowStyle Hidden
}
if (-not $Quiet) { [void][System.Windows.MessageBox]::Show((T '제거했어요.' 'Uninstalled.' '已卸载。' 'アンインストールしました。'), $AppName, 'OK', 'Information') }
if ($FromTemp) { Start-Process cmd.exe -ArgumentList ('/c ping -n 3 127.0.0.1 >nul & del /f /q "' + $PSCommandPath + '"') -WindowStyle Hidden }
