# -*- coding: utf-8 -*-
# ============================================================
#  Auto Maintenance - 주간 자동 업데이트 래퍼 (설치본 공용 / 버전 폴더 상위)
#  - 예약 작업(OpenCode-Maintenance-AutoUpdate-Weekly, 토 00:05)이 이 파일을 실행한다.
#  - 가장 최신 설치 폴더의 업데이트.ps1 을 찾아 -NoPause 로 넘긴다.
#    버전이 몇 개 뒤처져 있어도 최신 안정본으로 바로 설치한다(중간 버전 경유 없음).
#  - 이 파일은 상위 폴더에 두어 버전 폴더가 바뀌어도 예약 작업 경로가 흔들리지 않는다.
#  - 결과는 같은 폴더의 AutoMaintenance_AutoUpdate.log 에 남긴다.
# ============================================================
[Console]::OutputEncoding = [Text.Encoding]::UTF8

$baseDir = if ($PSScriptRoot) { $PSScriptRoot } else { Split-Path -Parent $MyInvocation.MyCommand.Definition }
$log = Join-Path $baseDir 'AutoMaintenance_AutoUpdate.log'

function L([string]$s) {
  $line = '[{0}] {1}' -f (Get-Date -Format 'yyyy-MM-dd HH:mm:ss'), $s
  try { Add-Content -LiteralPath $log -Value $line -Encoding UTF8 } catch { }
}

L '자동 업데이트 시작'
$dirs = @(Get-ChildItem -LiteralPath $baseDir -Directory -ErrorAction SilentlyContinue |
  ForEach-Object {
    if ($_.Name -match '^AutoMaintenance_v([0-9]+\.[0-9]+\.[0-9]+)') {
      [pscustomobject]@{ Path = $_.FullName; Ver = [version]$Matches[1] }
    }
  } | Sort-Object Ver -Descending)
$updater = $null
foreach ($d in $dirs) {
  $p = Join-Path $d.Path '업데이트.ps1'
  if (Test-Path -LiteralPath $p) { $updater = $p; break }
  $p2 = Join-Path $d.Path 'update.ps1'
  if (Test-Path -LiteralPath $p2) { $updater = $p2; break }
}
if (-not $updater) { L '실패: 업데이트 스크립트를 찾지 못했습니다.'; exit 1 }

L "실행: $updater"
try {
  & powershell.exe -NoProfile -ExecutionPolicy Bypass -File $updater -NoPause 2>&1 | ForEach-Object { L $_ }
  L "업데이트 스크립트 종료 코드: $LASTEXITCODE"
  exit $LASTEXITCODE
} catch {
  L ('오류: ' + $_.Exception.Message)
  exit 1
}
