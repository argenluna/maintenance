---
name: local-mixing
description: 로컬(오픈코드+로컬 LLM/Ollama) 환경에서 음악 변환을 안전하게 실행하는 전용 런처 스킬. music-mixing 체인을 그대로 따르되, 긴 로그 출력·한글 경로 깨짐·컨텍스트 한도 중단을 피하도록 run_convert.ps1로 auto_chain을 백그라운드/로그파일 기반으로 실행한다. "로컬 변환", "로컬에서 믹싱", "로컬 모델로 변환", "run_convert", "auto_chain 실행", "변환 돌려", "노래 바꿔줘" 요청이나 로컬 모델이 긴 출력으로 끊길 때 로드.
metadata:
  opencode/slash: "true"
---

# Local Mixing (로컬 실행용 음악 변환 스킬)

로컬 모델(RANA/Ollama 등)이 `music-mixing` 원본 규칙을 따르면서도, **출력 토큰 한도/한글 경로/긴 로그** 때문에 중단되지 않게 실행하는 래퍼 스킬이다.

> **필수: 실행 전 `QWEN_BEHAVIOR_RULES.md`(같은 폴더)를 먼저 읽고 그대로 따른다.** 긴 출력 금지, 로그는 파일만, 확인은 tail 40줄 1회.

## 원본 소유(중복 복사 금지)
- 음악 규칙의 원본은 `music-mixing` 스킬과 그 단계 스킬(`unmixing`/`voice-conversion`/`effect`/`effect-verification`/`master-volume`/`mk-cover`/`final-comparison`)이다.
- 이 스킬은 **실행 방법만** 정의한다. 파라미터/판정 규칙을 여기서 새로 만들지 말고 원본 스킬을 따른다.
- 체인 진입점(신규 mp3 1곡): `I:\code\haruharu\unmixer\auto_chain.py` (내부가 unmix→RVC→effect→mix→검증→master까지 수행).

## 행동 규칙 (반드시 준수)
- 상세: `I:\code\.opencode\skills\local-mixing\QWEN_BEHAVIOR_RULES.md`
- 핵심: 긴 로그/본문 채팅 출력 금지, `run_convert.ps1`만 사용, 확인은 `Get-Content -Tail 40` 1회, 실패 시 원인 1개만 고치고 재실행, 동일 오류 3회면 blocked 보고.

## 로컬 모델 제약 (반드시 지킬 것)
1. **긴 로그를 채팅에 출력하지 말 것.** `auto_chain` 출력은 길어서 `Response still truncated...`로 끊긴다.
2. **한글/공백 경로를 명령줄에 직접 길게 늘어놓지 말 것.** PowerShell 스크립트 인자(`-Source/-Work/-Title`)로만 전달한다.
3. **GPU 작업은 한 번에 하나.** 실행 전 `nvidia-smi`로 유휴 확인. 다른 체인/큐가 돌면 시작하지 않는다.
4. 작업 폴더/제목은 **ASCII/영문+숫자+언더스코어**를 우선 사용한다(한글 제목 자체는 `-Title`로 전달 가능하나, 폴더명은 안전한 ASCII 권장).
5. `--dry-run`은 납품 저장/태그를 건너뛰지만 작업 폴더·중간 산출물은 생성된다. 사용자가 "변환해줘"라고 하면 기본은 **실변환(`-DryRun` 없이)**.

## 실행 절차 (이 순서 그대로)

### 1) 입력 확인
- 소스 파일 존재 확인(리터럴 경로): `Test-Path -LiteralPath "H:\...mp3"`
- `ffprobe`로 길이/포맷 확인(선택).
- 기존 같은 제목 산출물이 있으면 덮어쓰기 위험을 사용자에게 1회 확인(신규 제목이면 확인 불필요).

### 2) 값 정하기
- `Source`: 원본 mp3 절대경로.
- `Work`: `I:\code\haruharu\bam\<safe_work_name>` (예: `stalker_ryuminhee_cover5key`)
- `Title`: 납품 파일명(확장자 제외). 신규 작업 저장은 `I:\Becomp song\<Title>.mp3` (`delivery_config.py` 기준). 수식어(`megumin/RVC/cover`) 금지.
- `KeyShift`: 남성 솔로곡이면 `key_match.py` 실측값, 아니면 `0`.

### 3) 실행 (긴 로그는 파일로)
런처: `I:\code\haruharu\unmixer\run_convert.ps1` (UTF-8). **반드시 백그라운드/로그파일 방식**으로 실행하고, 채팅에는 상태 한 줄만 보고한다.

```powershell
# 실변환
powershell -ExecutionPolicy Bypass -File "I:\code\haruharu\unmixer\run_convert.ps1" `
  -Source "H:\십센치 10cm - 스토커 Stalker 류민희 COVER 5KEY.mp3" `
  -Work   "I:\code\haruharu\bam\stalker_ryuminhee_cover5key" `
  -Title  "스토커_류민희_COVER_5KEY"

# 드라이런(납품 저장/태그 생략, 산출물은 생성)
powershell -ExecutionPolicy Bypass -File "I:\code\haruharu\unmixer\run_convert.ps1" `
  -Source "..." -Work "..." -Title "..." -DryRun

# 무효과(raw): 레인 분리→RVC 변환만. 이펙트·보충·수렴·마스터·음량맞춤 전부 생략.
# 피크가 1.0을 넘을 수 있으니 auto_chain_report.json의 steps.final_check.clip_pct_final 확인.
powershell -ExecutionPolicy Bypass -File "I:\code\haruharu\unmixer\run_convert.ps1" `
  -Source "..." -Work "..." -Title "..." -Raw
```

실행 후 확인 포인트(파일로만 확인, 채팅에 로그 덤프 금지):
- 로그: `<Work>\run_convert.log` 의 마지막 줄에 `EXIT 0`/`EXIT <code>`
- 리포트: `<Work>\auto_chain_report.json`
- 납품(실변환): `I:\Becomp song\<Title>.mp3` 존재/크기/mtime
- 실패 시: `run_convert.log`의 **마지막 40줄만** 읽어 원인 요약(전체 로그 붙여넣기 금지)

### 4) 결과 보고 (짧게)
보고에는 이것만 포함:
- 실행 여부/EXIT 코드
- 납품본 경로 + 크기 + 길이(ffprobe)
- `auto_chain_report.json`의 verdict/주요 이슈 요약
- 실패면 마지막 오류 1~3줄과 다음 조치

## 이번 대상(사용자 요청) 기본값
- Source: `H:\십센치 10cm - 스토커 Stalker 류민희 COVER 5KEY.mp3`
- Work: `I:\code\haruharu\bam\stalker_ryuminhee_cover5key`
- Title: `스토커_류민희_COVER_5KEY`
- KeyShift: `0` (남성 솔로로 판명되면 재실행 시 실측값 사용)

## 주의
- 신규 완성본은 `I:\Becomp song`에만 저장(기존 `I:\completesong` 덮어쓰기 금지).
- `auto_chain`/`bus_pipeline_det`/`delivery_config.py` 등 기존 스크립트 인코딩·로직은 변경하지 않는다.
- GPU가 바쁜데 강행하지 말 것(큐/lock 규칙은 전역 AGENTS.md 준수).

## 9. Qwen 운영자 위임 (토큰 절감 모드, 2026-12-09)

목적: Big Pickle 토큰을 줄이기 위해 실행·감시는 로컬 Qwen 서브에이전트가 맡는다.
Qwen 서브에이전트는 별도 컨텍스트를 쓰므로, **최종 보고 몇 줄만** 상위 모델 토큰을 소모한다.

- 한글 인자/감시 로직은 스크립트에 고정한다(9B가 한글 경로를 직접 타이핑하지 않게).
  - `I:\code\haruharu\unmixer\yst_song.ps1` : `-Mode start|status|run`, job JSON만 받는다.
  - `I:\code\haruharu\unmixer\yst_song_summary.py` : 완료/진행 요약 8줄 이내(UTF-16 로그 자동 판독).
  - job JSON: `{source, work, title, key_shift}` → 작업폴더 `_job.json`.
- 실행은 **예약 작업(Register-ScheduledTask)** 으로 띄운다. 서브에이전트가 idle이 되면
  자식 프로세스가 정리되어 detached 실행이 죽는 문제(2026-12-09 스토커 사례)를 피한다.
- 프로토콜: Qwen에 `start` → `status` 반복(STATUS=RUNNING 이면 계속) → `_summary.txt` 그대로 보고.
- 상위 모델은 `_summary.txt`(7줄)만 검수한다: exit, final_check, tone_death/corruption, lyrics survival, LUFS/TP, gate_drop.
