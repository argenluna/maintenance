---
name: rvc-verification
description: RVC 변환 직후 "원곡의 노래 information이 얼마나 보존됐는가"를 검증하는 스킬 (음색 제외). "변환 제대로 됐나", "원곡이랑 음정 맞나", "메구밍으로 바꾼 뒤 원곡 일치도", "RVC 검증", "음정 틀린 구간 찾아줘", "어긋남 사례집" 요청에 로드. 체인: unmix→RVC→**rvc verification**→effect→mix→effect verification.
metadata:
  opencode/slash: "true"
---

# RVC 검증 (RVC Verification)

2026-11-24 검증. 실행 코드: `I:\code\haruharu\unmixer\rvc_verify.py`
사례집: `I:\code\haruharu\unmixer\case_library.py` (`_calibration/cases.json`)
상세 기록: `RVC-검증.md`

## ⚠️ 체인 위치 (반드시 이 순서)

```
unmix → RVC → rvc verification(이 스킬) → effect → mix → effect verification
```

- effect verification은 "이펙트가 원곡 대비 어떤가"만 본다.
- **이 스킬은 그 전에** "RVC가 원곡의 음정·타이밍·다이내믹을 얼마나 보존했는가"를 본다.
- 사용자는 최종본만 듣기 때문에, 변환 직후 성공/실패 + 근거를 리포트로 남겨야 한다.
- **음색은 검증하지 않는다** (사용자 명시: "음색 제외하고 원곡과 얼마나 일치하는가").
  화자 임베딩은 `timbre_reference_only`에만 기록하고 일치도 스코어에서 제외.

## 검증 축 (원곡 스텀 대비 상대 지표, 0=완벽)

| 축 | 잡는 것 | 지표 |
|---|---|---|
| `pitch_accuracy` | 음정/선율 | lag 보정 f0 상관, 반음 오차(±7 클램프), 유성 커버리지 |
| `timing_alignment` | 시간 밀림 | cross-correlation 최적 lag(ms) |
| `artifacts` | 깨짐 | 6k+ 고역, f0 계단성 **증가분**, **청크 경계 ±20ms 국소 불연속** |
| `alignment` | 리듬/동기 | 엔벨로프 상관, 발성 구간 무음률 |
| `dynamics` | 구역 뭉개짐 | crest 비율 |

⭐ `original_fidelity` = 5축 중 **최대 오차** (가장 나쁜 축이 곧 원곡 일치도).

## 🔬 방법론 버전 이력 (사례집으로 수렴)

| 버전 | 개선 | 사례집 F1 |
|---|---|---|
| v1 | f0 상관 단순 비교 | — (음정 맞아도 상관 0.108 오진) |
| v2 | lag 보정 + ±7반음 클램프 | 0.500 (오탐 2건) |
| v3 | pyin voiced-prob 게이트 + 청크경계 불연속 | 0.667 (오탐 1건) |
| **v4** | **저신뢰 구간 "판정 불가" 처리(감점 없음)** | **1.000 (오탐 0, 회귀 0)** |

## 핵심 명령

```powershell
cd I:\code\haruharu\unmixer

# 1) 변환본 단독 검증 (원본 스텀 vs 변환본, 음색 제외)
python rvc_verify.py _tara_out2/lead_0.wav `
  _tara_out2/handoff/work_lead_0/conv_M_1100_i030_p33_crepe.wav --no-embed --json rep.json

# 2) 사례집 — 어긋남 위치를 라벨링해 모은다
python case_library.py list
python case_library.py add --case-json 새사례.json
python case_library.py rescore          # 현재 검증기(v4)로 전 사례 재채점
python case_library.py report           # precision/recall + 이전 버전 대비 회귀 검사
#   → 회귀 0건이어야 새 버전 채택. report의 "adoptable": true 확인.

# 3) 전체 체인 (assemble.py가 레인마다 rvc verification 자동 실행, auto_chain.py가 경고/최악 fidelity + gate_drop_guard를 리포트에 집계)
python assemble.py _tara_out2/manifest.json
#   → 리포트의 lanes[].rvc_verification.original_fidelity 확인
#   → auto_chain_report.json의 steps.detect_rvc_mix.rvc_warn_lanes / steps.gate_drop_guard 확인
```

## 💡 사례집이 수렴하는 이유

음색 유사도(주관)와 달리 **원곡 일치도는 계산 가능한 기준(reference)이 있는 측정 문제**다.
그래서 정답을 사람이 안 붙여도 된다:
- 원본에 알려진 변형(+2반음, 0.1초 지연, 0.7배 압축)을 가한 가짜 변환본 → 검증기 캘리브레이션
- A곡 A1 구간, B곡 B1-1 구간처럼 **위치+원인 라벨**을 모아 재채점
- 새 방법론이 이전에 잡히던 걸 놓치면 **회귀**로 자동 거부 → 오차가 단조 감소

## 알려진 함정 (전부 사례집에서 발견)

1. 순수 사인파로 lag 테스트하면 주기 모호성으로 2배 검출 → **멜로디**로 테스트할 것.
2. chirp(선형 램프)는 밀림에 불변이라 lag 0으로 나옴 → 부적합.
3. pyin을 긴 오디오 전체에 호출하면 transition 행렬 오류 → 8초 윈도우 4개.
4. 전역 파형 클릭 비교는 디리버브 스텀 vs RVC 노이즈 때문에 +8231 오탐 → 청크 경계(스텝 22.0s = 23−1s)만. 무음 게이트 구간에서 `local=1e-9` 폭주(23만배 오탐)를 막기 위해 `local` 바닥 `max(local_med, rms*0.01, 1e-5)` 적용(2026-12-01).
5. 아웃트로(유성 커버리지 <55%)는 f0가 없어 판정 불가 → 결함으로 점수화 금지.
6. `fmin=86`은 44.1k/1024 프레임에서 2주기 미만(86.133Hz)이라 경고 발생 → `max(87.0, 2*sr/1024+0.5)` 사용(2026-12-01).
7. `analyze()`는 모듈 전역 `TH`를 변이시키지 않고 지역 사본에서만 튜닝 임계를 사용한다(2026-12-01).
