---
name: unmixing
description: 입력 mp3 1개를 보컬 레인 여러 개로 자동 분리하고 **오디오 내용으로 역할을 검출**하는 독립 프로그램. sep_gpu 분리 → lane_detector(이름/순서 무관, mixed 검출) → mixed 레인 NMF 재분해 → RVC로 넘김. 음색 기반 +6(모델 내 소년 톤 기준점, 절대 높이 기준 없음, 원곡 화음 관계 유지), 원음·화음·반주·듀엣 불협화음 조정, 화음 조정 규칙 연결 포함. "언믹싱", "보컬 분리", "성부 분리", "몇 명 부르는지", "혼합 레인", "레인 역할 검출", "mp3에서 레인 뽑기", "불협화음", "음색 기반 +6", "소년 톤 기준점", "절대 높이 기준 없음", "원곡과 조화 유지", "화음 조정" 요청에 로드. 실행 코드는 I:\code\haruharu\unmixer\.
metadata:
  opencode/slash: "true"
---

# 언믹싱 (독립 프로그램)

**mixing ≠ unmixing.** 이 스킬은 "분리 + 역할 검출"만 담당한다.
RVC 변환·레벨 재정합·리버브·loudnorm·납품은 `music-mixing` / `auto_chain.py` 담당.

- **실행 코드**: `I:\code\haruharu\unmixer\`
  (`lane_detector.py`, `bus_pipeline_det.py`, `cues.py`, `lane_case_library.py`, `lane_balance.py`)
- **상세 문서**: 이 폴더의 `언믹싱.md`, `레인-검출기.md`, `수렴-과정.md`
- **추론 환경**: `I:\code\haruharu\uvr_env\Scripts\python.exe` (분리), 시스템 python (검출/조립)

## 절대 원칙 (2026-11-26 사용자 확정)

1. **입력은 사용자가 주는 mp3 1개.** `H:\` 원본 스텀은 진단용일 뿐 프로그램 입력이 아니다.
2. **이름/순서로 역할을 미리 확정하지 않는다.**
   "A=메인, B=서브, C=높은화음, D=낮은화음" 같은 하드코딩은 폐기.
   `voice_0..3` 같은 파일명도 단서로 쓰지 않고 **오디오 내용만**으로 판정한다.
3. **혼합 레인(mixed)을 명시적으로 검출**한다. 섞여 있으면 NMF로 재분해해 각각 처리.
4. **절대 임계 금지.** 모든 특징은 곡/레인 내부 z-score·백분위로 자기 보정한다.
   (과거 `pyin voiced 0.65` 절대임계가 전 레인 오분류)
5. **가수 레인만 RVC 변환.** 반주·삽입음은 원곡 스테레오를 보존한다.
6. 검출 결과는 사례집에 남겨 **다음 곡 검출에 되먹인다** (아래 사례 항목).

> ⭐ **변환 피치 연결 규칙 (2026-11-30 사용자 확정 — 11-29 규칙 대체)**: 별도 주문이
> 없으면 이 스킬이 넘긴 레인 중 **음색(화자 클러스터) 기준 남자 레인에 +6을 기본**으로 하고,
> 원음·화음·반주·듀엣과 불협화음이 생기면 그 레인만 조정해 RVC 변환한다.
> 여자 레인 기본 `pitch=0`, 전 레인 일괄 +6 금지, `key_shift=0` 기본은 유지.
> 음색 판정은 파일명/순서가 아니라 오디오(ECAPA 화자 클러스터 + 클러스터별 f0, 낮은 쪽=남자)로
> 하고, 공용 구현은 `I:\code\haruharu\unmixer\gender_pitch_rules.py`
> (`apply_default_lane_pitch`의 `dissonance_context` / `adjustments`).
> 절차는 `music-mixing/SKILL.md`, 날짜·수치·근거는 `music-mixing/음악-믹싱.md` 상단.
> ⭐ **+6의 의미(2026-11-30 3차 보강)**: "내가 +6이라고 한 건 그게 이 모델에서 가장 소년 같은
> 목소리 높이라서 말한거고. 높이에 대한 절대적인 기준은 없는 걸로 해도 돼" — +6은 모델 내
> 소년 톤 기준점일 뿐 절대 높이 기준이 아니며, **원곡 화음 관계 유지**를 기준으로 반음은 자유롭게
> 벗어날 수 있다(근거 없는 전 레인 일괄 이동 금지는 유지).

## 레인 모델 (사전 확정 아님 — 검출 결과)

| 역할 | 의미 | 변환 |
|---|---|---|
| `lead` | 메인보컬(그룹이면 N개), 애드립 | O |
| `sub` | 서브보컬 | O |
| `harm_hi` / `harm_lo` | 높은/낮은 화음 | O |
| `back_vox` | 가수가 부른 코러스·백보컬 | O |
| `mixed` | 한 레인에 리드+화음 등이 섞임 → NMF 재분해 | 분해 후 O |
| `inst` | 반주 (보컬 아님) | X |

## 현재 파이프라인 (`bus_pipeline_det.py`)

```
mp3 1개
 ├─ sep_gpu.py (uvr_env) → _sep/vocal_bus.wav + _sep/instrumental.wav
 ├─ lane_detector.detect()  ← 이름/순서 무관, 내용 기반
 │    · pyin f0 궤적 / 유성도 / 자음(1.5~6k) / 비배음 다중 f0 / L-R 상관 / MFCC
 │    · 곡 내 z-score → 역할 점수 + mixed + confidence + 시간 타임라인
 │    · 사례집(lane_cases.json) 사전 30% 블렌딩 + 자기지도 HGB 미세조정
 ├─ mixed 레인 → cues.nmf_harmonic_decompose(n_sources=2) → 분해본 각각 RVC
 ├─ inst는 변환 제외 (스테레오 보존)
 └─ assemble.py → lane_balance → RVC 검증(quick) → effect → mix → fx_verify(5축+밸런스)
     ↑ 전체 체인은 auto_chain.py가 한 번에 실행
```

## 핵심 명령

```powershell
cd I:\code\haruharu\unmixer

# 1) 분리만 (GPU)
I:\code\haruharu\uvr_env\Scripts\python.exe I:\code\haruharu\sep_gpu.py "원곡.mp3" "_작업폴\_sep"

# 2) 검출만 (역할 리포트)
python lane_detector.py _작업폴 --glob 'voice_*.wav' --report _작업폴\lane_report.json

# 3) 검출 → mixed NMF 분해 → RVC → 밸런스/조립
python bus_pipeline_det.py _작업폴 --input "원곡.mp3" --sources 4

# 4) 전체 체인 (분리~태그~사례등록까지)
python auto_chain.py "원곡.mp3" _작업폴 "제목" [--key-shift N]
```

## 사례 기반 자기수정

- `_calibration/lane_cases.json` — 레인별 역할 + 검출 특징 + 체인 결과 evidence.
  검출기 자기출력만 라벨로 쓰면 순환검증이므로 `label_source`에 출처를 명시한다.
- `_calibration/auto_cases.json` — 곡 전체 지표(역할/밸런스/보충 게이트/수렴/마스터).
- `_calibration/skill_cases/lane-detector.json` — 성공 사례의 가중 중앙값으로
  사례집 블렌드 비율(기본 0.30)을 미세 조정. 사례 <3건이면 기본값 유지,
  변화폭은 기본값의 0.5~1.8배 (절대 임계 신설 금지).
- ⚠️ JSON은 해당 스킬이 `SC.record()`를 호출할 때 **지연 생성**된다. 2026-11-26 감사
  시점에는 `effect.json` / `effect-verification.json` / `rvc-verification.json`만 존재.
- `lane_balance.py` 역시 `skill_cases`로 strength/role_clip을 되먹는다.

## 알려진 한계

- 레인 이름이 같아도 내용이 다르면 다른 역할로 검출된다 (의도된 동작).
- pyin은 노이즈가 많으면 판정 불가 → 중립 처리. 같은 가수 쪽(화음)으로 보수 감.
- 같은 음정/음소로 완전히 겹친 성부는 물리적 구분 단서가 없다
  (원본 멀티트랙이 있을 때만 100%).
- 70~80초 전 레인 `inst`, 128~138초 고역 노이즈 추적 같은 실패 구간은
  사례 등록 후 검출기 사전으로 보정한다.

## 과거 연구 (보관 — 현재 미사용)

2026-11-24의 `UNMIXX 2-way 순차 peel-off`, `cluster_singers()` f0 궤적 그룹화,
`cluster_inserts()` MFCC 음색 클러스터, `--singers 20` 지정 방식은
**현재 `bus_pipeline_det.py`에서 쓰지 않는다.** 상세 이력은 `언믹싱.md` "보관" 섹션에 남긴다.

## 작업 종료 시

새 발견/파라미터/검증 결과는 `언믹싱.md` 상단 갱신 규칙에 따라 추가할 것.
역할 검출 변경은 `레인-검출기.md`와 `음악-믹싱.md`에도 한 줄 반영.
