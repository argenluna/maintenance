---
name: supplement-effect
description: mix 후 풀믹스에만 적용하는 보충 이펙트 스킬. "보충 이펙트", "서플먼트", "믹싱 후 효과", "누락된 효과 보충", "풀믹스 EQ", "스테레오 폭 복원" 요청에 로드. effect-verification 1차가 남긴 보충 목록(post_mix)만 적용하고, effect-verification 2차 + 원곡 대비 거리 게이트로 검증한다. 체인: unmix→RVC→effect→mix→effect-verification(1차)→**supplement-effect**→effect-verification(2차)→마스터링.
metadata:
  opencode/slash: "true"
---

# 보충 이펙트 (Supplement Effect)

2026-11-25 검증. 실행 코드: `I:\code\haruharu\unmixer\`
상세 기록: `보충-이펙트.md`

## ⚠️ 체인 위치 (반드시 이 순서)

```
unmix → RVC → effect(레인별) → mix
  → effect-verification 1차   ← 누락/미적용 검출 + 보충 목록 작성
  → supplement-effect(이 스킬) ← 목록 중 post_mix 항목만 풀믹스에 적용
  → effect-verification 2차   ← 재검증
  → safety gate (원곡 대비 거리 비교)
  → converge → master-volume (기본 −9 LUFS / TP −1, 고LRA 곡 예외 가능)
  → I:\Becomp song 저장(신규) → mk-cover → final-comparison 검증 후 I:\completesong 승격
```

- **무조건 다 넣지 않는다.** 1차 검증이 남긴 `supplement_list` 중
  `applicable=true`(post_mix) 항목만 `--plan`으로 넘겨 적용한다.
- 목록에 없는 항목은 절대 건드리지 않는다.
- 1차 검증이 분류한 `pre_mix` 항목(tone/tail/env/onset 등)은
  **assemble.py의 기존 피드백(`max_rounds=2`) 소관**이다. 새 루프를 만들지 않는다.
  `no_action`(gate/echo/pitch 의도적 off)은 기록만 남긴다.

## 왜 필요한가

`effect` 스킬은 **성부별 스텀**에서 EQ/팬을 읽어 입힌다. 반주가 섞인 최종
풀믹스의 밴드 비율·스테레오 폭은 그대로 어긋난다.

- eight 실측: 고역 −2.7dB, side/mid 0.469 → 0.381,
  `band_error 0.0602 → 0.0604`(레인별 tone 매칭 개선 0).
- 4성부가 전부 모노라 팬 곡선 전이는 오히려 lr_corr 0.640 → 0.748로 상승.
  스테레오는 풀믹스 mid/side에서 복원해야 한다.

## 핵심 명령

```powershell
cd I:\code\haruharu\unmixer

# 전체 체인 (1차검증 → 보충 → 2차검증 → 게이트)
python run_supplement_chain.py _eight_out\BUS_RAPFIX.wav <원곡.mp3> _eight_out rapfix

# 개별 실행
python fx_verify.py <mix.wav> <원곡> --no-fix          # 1차 + 보충 목록 JSON
python supplement_effect.py <mix.wav> <원곡> --out <보충.wav> --plan <1차.json>
python fx_verify.py <보충.wav> <원곡> --no-fix         # 2차
python supplement_guard.py <1차.json> <2차.json>       # 거리 게이트
```

## 보충 항목 (전부 원곡 대비 상대값)

| 항목 | 근거 | 보수적 제한 |
|---|---|---|
| `band_eq` | 1차 `tone_death`의 `deficit_to_original_db` | 60%씩 3회, 총 cap 3dB |
| `stereo_width` | `lr_corr_final > lr_corr_original` | 원곡의 100~95%, side gain ≤1.3 |
| `reverb_tail` | `tail_energy_ratio < 0.85` | RMS 정규화 **이후**, 감지된 것만 |
| `vocal_band` | `vocal_band_ratio < floor` | 원곡 비율 회복까지만 |

## 안전 장치

1. **측정량만 보충** — 추정으로 마음대로 넣지 않는다.
2. **답안지 거리 게이트** — `supplement_guard.py`가 1차/2차의
   `distance(0~1, 원곡과의 차이)`를 비교해 개선됐을 때만 채택.
   crest/raw clicks 같은 절대 지표는 오탐이므로 쓰지 않는다
   (clicks는 원곡 대비 30% 급증 시에만 거부).
3. **롤백** — 거부 시 재시도 없이 보충 전 믹스로 되돌리고 종료.
   회귀는 assemble 쪽만(≤2회), supplement는 1회로 고정.
4. **원본 보호** — 모든 산출물은 별도 후보. 신규 저장은 `I:\Becomp song`, `I:\completesong` 교체/승격은 검증 및 사용자 확인 후.
