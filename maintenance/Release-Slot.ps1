# -*- coding: utf-8 -*-
# ============================================================
#  Auto Maintenance - 슬롯 빌드/공개 도우미 [로컬 운영 스크립트 / ZIP 미포함]
#  - 목적: 모든 버전을 **미리 빌드**해 두고, 배포 전 주에는 검증만 한 뒤
#          토요일 00:00 에 stable 또는 RC 를 **같은 명령**으로 공개한다.
#  - 안전: 기본은 아무것도 바꾸지 않는 --Plan/--Check. 공개는 -Publish 를 줘야만 한다.
#          기존 태그/릴리스/자산은 절대 삭제·덮어쓰지 않는다(존재하면 중단).
#  - UTF-8 BOM 유지 필수 (PowerShell 5.1)
# ============================================================
param(
  [Parameter(Position = 0)][string]$Version = '',
  [string]$Date = (Get-Date -Format 'yyyyMMdd'),
  [ValidateSet('stable', 'rc')][string]$Channel = 'stable',
  [int]$Rc = 1,
  [string]$NotesFile = '',
  [switch]$Plan,
  [switch]$Build,
  [switch]$Check,
  [switch]$Publish,
  [switch]$InstallLocal,
  [switch]$Force
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8

$root      = Split-Path -Parent $MyInvocation.MyCommand.Path
$dist      = Join-Path $root 'dist'
$prebuilt  = Join-Path $dist 'prebuilt'
$planFile  = Join-Path $root 'release-slots.json'
$versionFile = Join-Path $root 'VERSION'
$repo      = 'argenluna/maintenance'
$exitCode  = 0

# ZIP 에 넣는 파일 (v1.19.0 배포본과 동일한 21개 항목)
$packageFiles = @(
  'Simple maintenance\config.json',
  'Simple maintenance\maintenance.ps1',
  'tests\verify-helper-parity.ps1',
  '버전안내.ps1',
  '업데이트.ps1',
  'config.json',
  'feedback-token.txt',
  'feedback.ps1',
  'install.cmd',
  'install.ps1',
  'LICENSE',
  'newbie.txt',
  'README.md',
  'readme.txt',
  'run-maintenance.ps1',
  'run-now.ps1',
  'uninstall.ps1',
  'UPDATE_SCHEDULE.md',
  'update-common.ps1',
  'update.ps1',
  'AutoMaintenance_AutoUpdate.ps1',
  'VERSION'
)

function Say([string]$s) {
  $line = '[{0}] {1}' -f (Get-Date -Format 'HH:mm:ss'), $s
  Write-Host $line
  try { Add-Content -LiteralPath $log -Value $line -Encoding UTF8 } catch { }
}

function Fail([string]$s) {
  Write-Host ('FAIL  ' + $s) -ForegroundColor Red
  try { Add-Content -LiteralPath $log -Value ('FAIL  ' + $s) -Encoding UTF8 } catch { }
  $script:exitCode = 1
}

function Read-SlotPlan {
  if (-not (Test-Path -LiteralPath $planFile)) { return @() }
  try {
    $raw = Get-Content -LiteralPath $planFile -Raw -Encoding UTF8 | ConvertFrom-Json
    return @($raw.slots)
  } catch {
    Fail ("release-slots.json 읽기 실패: {0}" -f $_.Exception.Message)
    return @()
  }
}

function Get-Tag([string]$v, [string]$ch, [int]$n) {
  if ($ch -eq 'rc') { return ('v{0}-rc{1}' -f $v, $n) }
  return ('v{0}' -f $v)
}

function Get-ArtifactBase([string]$tag) {
  return ('AutoMaintenance_{0}_{1}' -f $tag, $Date)
}

function Assert-VersionFile([string]$v) {
  if (-not (Test-Path -LiteralPath $versionFile)) { Fail 'VERSION 파일이 없습니다.'; return $false }
  $first = ((Get-Content -LiteralPath $versionFile -Encoding UTF8) | Select-Object -First 1)
  if ([string]::IsNullOrWhiteSpace($first)) { Fail 'VERSION 1줄이 비었습니다.'; return $false }
  $first = $first.Trim()
  if ($first -ne $v) { Fail ("VERSION({0}) 와 지정 버전({1}) 이 다릅니다. 먼저 코드 버전을 맞추세요." -f $first, $v); return $false }
  return $true
}

# PS 5.1 파서 검사 + UTF-8 BOM 확인 (수정 후 순서 규칙과 동일)
function Test-PackageSources {
  $ok = $true
  $ps1 = @($packageFiles | Where-Object { $_ -match '\.ps1$' })
  foreach ($rel in $ps1) {
    $p = Join-Path $root $rel
    if (-not (Test-Path -LiteralPath $p)) { Fail ("누락: {0}" -f $rel); $ok = $false; continue }
    $tokens = $null; $errors = $null
    [void][System.Management.Automation.Language.Parser]::ParseFile($p, [ref]$tokens, [ref]$errors)
    if ($errors -and $errors.Count -gt 0) { Fail ("구문 오류 {0}: {1}" -f $rel, $errors[0].Message); $ok = $false }
    $bytes = [System.IO.File]::ReadAllBytes($p)
    $bom = ($bytes.Length -ge 3 -and $bytes[0] -eq 0xEF -and $bytes[1] -eq 0xBB -and $bytes[2] -eq 0xBF)
    if (-not $bom) { Fail ("BOM 없음: {0}" -f $rel); $ok = $false }
  }
  foreach ($rel in $packageFiles) {
    if (-not (Test-Path -LiteralPath (Join-Path $root $rel))) { Fail ("누락: {0}" -f $rel); $ok = $false }
  }
  return $ok
}

function Invoke-Build([string]$v) {
  if (-not (Assert-VersionFile $v)) { return }
  if (-not (Test-PackageSources)) { Say '빌드 중단: 원본 검사 실패'; return }
  $tag = Get-Tag $v $Channel $Rc
  $base = Get-ArtifactBase $tag
  if (-not (Test-Path -LiteralPath $prebuilt)) { $null = New-Item -ItemType Directory -Path $prebuilt -Force }
  $zip = Join-Path $prebuilt ($base + '.zip')
  if ((Test-Path -LiteralPath $zip) -and -not $Force) {
    Fail ("이미 있습니다(덮어쓰지 않음): {0} — 다른 날짜/이름을 쓰거나 파일을 옮기세요." -f $zip)
    return
  }
  $staging = Join-Path $prebuilt ('_stage_' + $base)
  if (Test-Path -LiteralPath $staging) { Remove-Item -LiteralPath $staging -Recurse -Force }
  $null = New-Item -ItemType Directory -Path $staging -Force
  foreach ($rel in $packageFiles) {
    $src = Join-Path $root $rel
    $dst = Join-Path $staging $rel
    $dir = Split-Path -Parent $dst
    if (-not (Test-Path -LiteralPath $dir)) { $null = New-Item -ItemType Directory -Path $dir -Force }
    Copy-Item -LiteralPath $src -Destination $dst -Force
  }
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  if (Test-Path -LiteralPath $zip) { Remove-Item -LiteralPath $zip -Force }
  [void][IO.Compression.ZipFile]::CreateFromDirectory($staging, $zip, [IO.Compression.CompressionLevel]::Optimal, $false)
  Remove-Item -LiteralPath $staging -Recurse -Force

  $hash = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant()
  $zipName = Split-Path -Leaf $zip
  Set-Content -LiteralPath ($zip + '.sha256') -Value ('{0}  {1}' -f $hash, $zipName) -Encoding ASCII

  $commit = ''
  try { $commit = (git -C (Split-Path -Parent $root) rev-parse --short HEAD) } catch { }
  $entryCount = 0
  $zr = [IO.Compression.ZipFile]::OpenRead($zip)
  $entryCount = @($zr.Entries).Count
  $zr.Dispose()
  $manifest = [ordered]@{
    tag        = $tag
    version    = $v
    channel    = $Channel
    date       = $Date
    zip        = $zipName
    bytes      = (Get-Item -LiteralPath $zip).Length
    entries    = $entryCount
    sha256     = $hash
    sourceHead = $commit
    builtAt    = (Get-Date).ToString('yyyy-MM-dd HH:mm:ss')
  }
  $manifestDir = Join-Path $prebuilt 'manifests'
  if (-not (Test-Path -LiteralPath $manifestDir)) { $null = New-Item -ItemType Directory -Path $manifestDir -Force }
  $manifestPath = Join-Path $manifestDir ($tag + '.json')
  $manifest | ConvertTo-Json | Set-Content -LiteralPath $manifestPath -Encoding UTF8

  Say ("빌드 완료 {0} — {1} bytes, 엔트리 {2}, sha256 {3}" -f $tag, $manifest.bytes, $entryCount, $hash.Substring(0, 16))
  Say ("아티팩트: dist\prebuilt\{0}" -f $zipName)
}

function Invoke-Check([string]$v) {
  $tag = Get-Tag $v $Channel $Rc
  $manifestPath = Join-Path (Join-Path $prebuilt 'manifests') ($tag + '.json')
  if (-not (Test-Path -LiteralPath $manifestPath)) { Fail ("매니페스트 없음: {0} (먼저 -Build)" -f $tag); return }
  $m = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
  $zip = Join-Path $prebuilt $m.zip
  if (-not (Test-Path -LiteralPath $zip)) { Fail ("ZIP 없음: {0}" -f $m.zip); return }
  $hash = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($hash -ne $m.sha256) { Fail ("해시 불일치 {0}: {1} != {2}" -f $tag, $hash, $m.sha256) } else { Say ("해시 일치 {0} — sha256 {1}" -f $tag, $hash.Substring(0, 16)) }
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  $zr = [IO.Compression.ZipFile]::OpenRead($zip)
  $names = @($zr.Entries | ForEach-Object { $_.FullName })
  $zr.Dispose()
  $missing = @($packageFiles | Where-Object { $names -notcontains $_ })
  if ($missing.Count -gt 0) { Fail ("ZIP 누락 {0}: {1}" -f $tag, ($missing -join ', ')) } else { Say ("구성 일치 {0} — {1}개 항목" -f $tag, $names.Count) }
  if ($m.version -ne $v) { Fail ("매니페스트 버전 불일치: {0} != {1}" -f $m.version, $v) }
}

function Show-Plan {
  $slots = Read-SlotPlan
  if ($slots.Count -eq 0) { Say 'release-slots.json 이 없거나 비었습니다.'; return }
  Say '슬롯  버전      배포일      상태      아티팩트'
  foreach ($s in $slots) {
    $tag = 'v' + [string]$s.version
    $manifestPath = Join-Path (Join-Path $prebuilt 'manifests') ($tag + '.json')
    $art = '미빌드'
    if (Test-Path -LiteralPath $manifestPath) {
      try {
        $m = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
        if (Test-Path -LiteralPath (Join-Path $prebuilt $m.zip)) { $art = ('{0} ({1:N0}B)' -f $m.zip, $m.bytes) } else { $art = 'ZIP 없음' }
      } catch { $art = '매니페스트 오류' }
    }
    Say ('{0,-4}  {1,-8}  {2,-10}  {3,-9} {4}' -f $s.slot, $s.version, $s.date, $s.status, $art)
  }
}

function Invoke-Publish([string]$v) {
  $tag = Get-Tag $v $Channel $Rc
  $manifestPath = Join-Path (Join-Path $prebuilt 'manifests') ($tag + '.json')
  if (-not (Test-Path -LiteralPath $manifestPath)) { Fail ("매니페스트 없음: {0} (먼저 -Build)" -f $tag); return }
  $m = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
  $zip = Join-Path $prebuilt $m.zip
  $sum = $zip + '.sha256'
  if (-not (Test-Path -LiteralPath $zip) -or -not (Test-Path -LiteralPath $sum)) { Fail ("아티팩트 누락: {0}" -f $m.zip); return }
  $hash = (Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash.ToLowerInvariant()
  if ($hash -ne $m.sha256) { Fail '해시가 매니페스트와 다릅니다. 다시 빌드하세요.'; return }

  $exists = $false
  try { $null = gh release view $tag --repo $repo 2>$null; $exists = $true } catch { $exists = $false }
  if ($exists) { Fail ("이미 공개된 태그입니다(덮어쓰기 금지): {0}" -f $tag); return }
  $remoteTag = ''
  try { $remoteTag = (git -C (Split-Path -Parent $root) ls-remote --tags origin ("refs/tags/" + $tag) 2>$null) } catch { }
  if ($remoteTag) { Fail ("원격에 태그가 이미 있습니다(덮어쓰기 금지): {0}" -f $tag); return }

  if (-not $NotesFile -or -not (Test-Path -LiteralPath $NotesFile)) {
    Fail ("릴리스 노트 파일이 필요합니다: -NotesFile <path> (현재: {0})" -f $NotesFile); return
  }
  $ghArgs = @('release', 'create', $tag, $zip, $sum, '--repo', $repo, '--title', ("Auto Maintenance " + $tag), '--notes-file', $NotesFile)
  # 태그는 현재 HEAD 커밋을 가리켜야 한다(기본 브랜치 HEAD 가 아닐 수 있음 — 기능 브랜치 작업).
  $headSha = ''
  try { $headSha = (git -C (Split-Path -Parent $root) rev-parse HEAD) } catch { }
  if ($headSha) { $ghArgs += @('--target', $headSha) }
  if ($Channel -eq 'rc') { $ghArgs += '--prerelease' } else { $ghArgs += '--latest' }
  Say ("공개 실행: gh {0}" -f ($ghArgs -join ' '))
  $out = & gh @ghArgs 2>&1
  if ($LASTEXITCODE -ne 0) { Fail ("공개 실패: {0}" -f (($out | Select-Object -Last 3) -join ' / ')); return }
  Say ("공개 완료 {0} (channel={1})" -f $tag, $Channel)
  Say ($out | Select-Object -Last 1)
}

function Invoke-InstallLocal([string]$v) {
  $tag = Get-Tag $v $Channel $Rc
  $manifestPath = Join-Path (Join-Path $prebuilt 'manifests') ($tag + '.json')
  if (-not (Test-Path -LiteralPath $manifestPath)) { Fail ("매니페스트 없음: {0}" -f $tag); return }
  $m = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
  $zip = Join-Path $prebuilt $m.zip
  $target = 'H:\AutoMaintenance_v' + $m.version
  if (Test-Path -LiteralPath $target) { Fail ("설치 폴더가 이미 있습니다(덮어쓰기 금지): {0}" -f $target); return }
  Add-Type -AssemblyName System.IO.Compression.FileSystem
  [IO.Compression.ZipFile]::ExtractToDirectory($zip, $target)
  Say ("압축 해제: {0}" -f $target)
  $inst = Join-Path $target 'install.ps1'
  if (-not (Test-Path -LiteralPath $inst)) { Fail 'install.ps1 이 없습니다.'; return }
  & powershell -NoProfile -ExecutionPolicy Bypass -File $inst -NoFirstRun -NoPause
  $code = $LASTEXITCODE
  if ($code -ne 0) { Fail ("install.ps1 exit {0}" -f $code) } else { Say ("install.ps1 exit 0 — {0}" -f $target) }
}

try {
  $log = Join-Path $prebuilt '_release.log'
  if (Test-Path -LiteralPath (Split-Path -Parent $log)) { } else { $log = Join-Path $env:TEMP 'release-slot.log' }

  if ($Plan -or (-not $Build -and -not $Check -and -not $Publish -and -not $InstallLocal)) {
    Show-Plan
    if (-not $Build -and -not $Check -and -not $Publish) { Say '계획만 표시했습니다(변경 없음). 빌드는 -Build, 공개는 -Publish.' }
  }
  if ($Build) {
    if ([string]::IsNullOrWhiteSpace($Version)) { Fail '-Build 에는 -Version 이 필요합니다.' }
    else { Invoke-Build $Version }
  }
  if ($Check) {
    if ([string]::IsNullOrWhiteSpace($Version)) { Fail '-Check 에는 -Version 이 필요합니다.' }
    else { Invoke-Check $Version }
  }
  if ($Publish) {
    if ([string]::IsNullOrWhiteSpace($Version)) { Fail '-Publish 에는 -Version 이 필요합니다.' }
    else { Invoke-Publish $Version }
  }
  if ($InstallLocal) {
    if ([string]::IsNullOrWhiteSpace($Version)) { Fail '-InstallLocal 에는 -Version 이 필요합니다.' }
    else { Invoke-InstallLocal $Version }
  }
} catch {
  Fail $_.Exception.Message
}

exit $exitCode
