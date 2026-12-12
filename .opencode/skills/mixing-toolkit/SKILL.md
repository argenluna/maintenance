---
name: mixing-toolkit
description: 하루하루 bam 보컬 리메이크의 공용 자동화 진입점. 곡별 스크립트 대신 config.json 하나로 분석→분리→RVC변환→진단→후처리→AB→납품 전체 워크플로우를 실행/재개하고, 문제 발생 시 진단 자동화로 처방까지 낸다. "믹싱 자동화", "도구킷", "전체 파이프라인 돌려", "다음 곡 같은 방식으로", "진단 리포트", "믹싱 스킬 정리" 요청에 로드. 실행 코드는 I:\code\haruharu\mixing_toolkit\ 에 있음.
metadata:
  opencode/slash: "true"
---

# 믹싱 도구킷 (공용 RVC 워커 + 2-스템 워크플로우)

> ⚠️ 파이프라인 경계 (2026-12-01 정리): 현재 신규 곡의 주력 전체 자동화 진입점은
> `I:\code\haruharu\unmixer\auto_chain.py`(4레인 내용 검출 → 혼성 음색피치 → RVC →
> 밸런스 → 이펙트 → 보충 → 수렴 → 마스터 → `I:\Becomp song`)이다.
> 이 도구킷(`mixing_toolkit\`)은 `auto_chain`/`bus_pipeline_det`이 공용으로 호출하는
> **`rvc_convert.py` 워커**와, 이미 M/B 스템이 분리된 곡의 2-스템 수동/재개 워크플로우를 담당한다.

기존 4개 스킬(`music-mixing`, `voice-conversion`, `pitch-adjust`, `tone-adjust`)에서
**검증되어 중복되던 부분**을 모아 실행 가능한 도구킷으로 만든 것이다.
곡마다 하드코딩 스크립트를 새로 쓰지 않고 `config.json`만 바꿔 전체를 돌린다.

- **실행 코드**: `I:\code\haruharu\mixing_toolkit\` (audio / diagnose / rvc_convert / pipeline / cli)
- **기본 납품 경로**: `I:\Becomp song` (2026-12-01 `pipeline.py` 동기화; 승격 후 `I:\completesong`)
- **상세 문서**: 이 폴더의 `믹싱-도구킷.md`

## 언제 이 스킬을 쓰는가

- 새 곡을 **처음부터 끝까지** 자동으로 돌릴 때 (기본 = 전체 워크플로우)
- 진행 중이던 곡을 **재개**할 때 (`--resume`)
- "악기 같다 / 가사 뭉개짐 / 삑 / 옥타브 어긋남" 등 **문진단을 자동화**할 때
- 기존 곡별 스크립트를 공용화·정리할 때

## 핵심 원칙

1. **기본은 전체 파이프라인 자동** — 문제가 있을 때만 진단 자동화로 폴백.
2. **상태 저장/재개** — 각 스테이지 성공 시 `work\pipeline_state.json`에 기록, 재실행 시 건너뜀.
3. **진단 플래그 = 중단 신호** — `qa`/`check`에서 플래그가 나오면 `work\diagnosis_*.md`에 처방을 남기고 멈춤. 리포트 확인 → 수정 → `--resume`.
4. **검증식만 사용** — 파라미터/임계값은 기존 세션에서 실측 확정된 값 (아래 표 참조).
5. **Applio `convert_audio()`는 파일 경로만 받는다** — ndarray 전달 시 `file.strip()` 에러.
   청크는 임시 WAV로 써서 경로를 전달 (`rvc_convert.py` 2026-11-23 수정).
6. **원곡이 없으면 근사 참조를 만든다** — `instrumental + 0.745*(M+B)/2`를 `source.original`에 지정.
   없으면 render 타깃 RMS가 0.27 하드코딩으로 과부스트된다. `pre_separated=true`도 명시할 것.

## 파이프라인 스테이지

```
init → preflight → analyze → sep → convert → qa → render → check → ab → deliver
```

| 스테이지 | 내용 | 자동 SKIP 조건 |
|---|---|---|
| preflight | 입력/도구 확인 + "이미 분리된 보컬" 판정 | — |
| analyze | `analyze_orig.py` 통합 분석 (f0/옥타브/잔향 리포트) | pre_separated |
| sep | `sep_gpu.py` 2단계 분리 | pre_separated |
| convert | Applio in-process RVC (**보컬+화음만** 변환, 23s 청크) | — |
| qa | 변환본 f0/옥타브/자음/삑 진단 → 플래그 | — |
| render | 게이트→spur_clamp→엔벨로프→7밴드 톤매칭→**반주(기타·배경음·삽입음) 원곡 그대로 합산**→리버브→정규화→리미터 | — |
| check | 최종 믹스 리버브/클립/레벨 진단 → 플래그 | — |
| ab | 1400Hz 비프 A/B 클립 | 원곡 없으면 생략 |
| deliver | mp3 320k/44100/stereo/peak −1.0dB + 디코드 재검증 | — |

## 바로 쓰는 명령

```powershell
$PY = "C:\Program Files\Python310\python.exe"
$env:PYTHONPATH = "I:\code\haruharu"

# 새 곡: config 생성 → source.* 채우기 → 전체 실행
& $PY -m mixing_toolkit.cli init "I:\code\haruharu\bam\새곡" --name 새곡
& $PY -m mixing_toolkit.cli run  "I:\code\haruharu\bam\새곡\config.json"

# 계획만 확인 / 재개 / 상태
& $PY -m mixing_toolkit.cli run    "...\config.json" --dry-run
& $PY -m mixing_toolkit.cli run    "...\config.json" --resume
& $PY -m mixing_toolkit.cli status "...\config.json"

# 독립 진단 (파이프라인 없이)
& $PY -m mixing_toolkit.cli diagnose pair "원곡보컬.wav" "변환본.wav"
& $PY -m mixing_toolkit.cli diagnose mix  "원곡.wav" "렌더.wav"
& $PY -m mixing_toolkit.cli diagnose src  "리드.wav" "화음.wav" "원곡보컬.wav"
```

## 변환 범위 (중요)

- **`source.lead` (리드) + `source.back` (화음)** → RVC 변환 대상.
- **`source.instrumental` (기타·배경음·삽입음/effect 전부)** → **변환하지 않고 원곡 그대로** 합산.
  원곡 레벨을 그대로 유지하려면 `mix.inst_gain = 1.0` (기본 템플릿 적용값).
  `"auto"`로 두면 보컬 RMS 기준으로 반주 게인이 조정되므로 "원곡 그대로"가 아님.
- 분리 스템이 없다면 `analyze`/`sep` 스테이지가 `sep_gpu.py`로 `(vocals)/(other)` →
  `(Vocals)/(Instrumental)` 2단계 분리를 수행해 위 레이어를 자동 생성한다.

## 검증 확정값 (도구킷 기본값)

| 항목 | 값 | 근거 |
|---|---|---|
| RVC | `crepe`, index 0.30, protect 0.33, f0max 1100, 23s 청크+1s XF | 분리변환 > 합쳐변환, 저역 crepe 우위 |
| 원곡 보컬 비율 | `0.745×(M+B)` | lstsq 설명률 98.2% |
| 게이트 | fl 0.003 / fu 0.010 | 0.015/0.05는 조용한 어택 손실 |
| env_replace_low | 제로위상(`sosfiltfilt`), ratio 상한 1.7, 스무딩 30ms | 인과 필터 시 2.6~2.9kHz 삑 |
| 톤매칭 | 7밴드, 강도 0.7, 고역 상한(hfcap) 선택 | 자음 보존율이 최종 채택 기준 |
| 리버브 | 정규화 **이후** 가산, T60 1.6s / pre 24ms / wide 1.3 / wet −11dB, 채널별 다른 IR | 원곡 side/mid 1.25·L/R −0.22 재현 |
| 피치 QA | \|d\|≤1반음 ≥95%, 옥타브오류 ≤3% | holssi_qa.py |
| 스퓨리어스 | 2.5kHz+ 단일빈 비율>0.25 & rms>0.01 | spectral_flatness 단독은 과검출 |
| 무음돌출 | src rms<0.008 & out>0.025·gain | `diagnose.py` (아라비안 나이트 검증 규칙) |
| 납품 | mp3 320k / 44100 / stereo / peak −1.0dBFS + 디코드 재검증 | 세션 규격 |

## 진단 플래그 → 처방 (자동 리포트)

`diagnose.py`가 리포트에 "처방"을 자동으로 써준다. 주요 플래그:

- `octave_error` → HP400 + even/odd 규칙 교정 f0 주입 재변환
- `consonant_loss` → 문제 구간 원곡 3~10kHz −14dB 가산 + Whisper 교차확인
- `spurious_or_protrusion` → pitch_repair OFF / 제로위상 env / GATE_SM 단축 / spur_clamp
- `whistle_octave_drop` → f0비 1.8~2.3 & >1000Hz 프레임에 +12반음 후처리
- `dry_render` → rms 정규화 이후 리버브 가산 (wetdb/wide 재확인)
- `level_drop` → 소스 rms 확인 후 무해 판정 or 구간 레벨 정합

## 하위 스킬 (상세 파라미터 필요 시 로드)

- **voice-conversion** — RVC 파라미터/모델/f0 파일 주입 상세
- **pitch-adjust** — 옥타브 판정, f0 하이브리드, 화음 마스크
- **tone-adjust** — 7밴드 EQ, 리버브, 게이트, 정규화/리미터
- **music-mixing** — 곡별 진행 기록 overall

## 기록 규칙 — 공용 / 곡별 분리 (필수)

스킬에 기록할 때는 **재사용 가능한 공용 규칙**과 **특정 곡에만 적용할 사항**을 반드시 따로 쓴다.
한 섹션에 섞지 말 것.

### A. 공용 스킬에 들어갈 것 (모든 곡 재사용)
- 위 "변환 범위", "검증 확정값", "진단 플래그 → 처방", 파이프라인 스테이지 정의
- 도구킷 자체의 새 명령/버그 수정/검증 수치 → `SKILL.md` 또는 `믹싱-도구킷.md`
- 하위 도메인 발견 → `voice-conversion` / `pitch-adjust` / `tone-adjust` 각 상세 MD
- **곡명·경로·날짜·특정 수치 튜닝은 공용에 쓰지 않는다**

### B. 각 곡에 적용할 것 (곡별 기록)
- 해당 곡의 `config.json` (`I:\code\haruharu\bam\<곡>\config.json`) — source 경로,
  곡별로 다른 `inst_gain` / 리버브 / 구간 마스크 / f0_file 등 **값의 인스턴스**
- 곡별 진행·버전 이력·결과 → `music-mixing\음악-믹싱.md`의 "### 곡명 (날짜)" 섹션
- 곡별 예외 처방(예: "이 곡만 반주 게인 1.0", "이 구간만 원곡 삽입음 유지")는
  **공용 규칙을 바꾸지 말고 해당 곡 config / 곡 섹션에만** 기록

### 구분 예시
| 상황 | 기록 위치 |
|---|---|
| "보컬+화음만 변환, 반주·삽입음은 원곡 그대로" (일반 규칙) | **A** 공용 SKILL.md |
| "홀씨 곡은 반주 게인 1.0, 143~150s 구간 원곡 보컬 유지" | **B** 홀씨 config + 음악-믹싱.md |

### 공통
- UTF-8 유지, 추가 후 변경 파일 요약을 사용자에게 보고
