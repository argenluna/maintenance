---
name: effect-verification
description: effect 적용 후 mix 단계 직후 품질 검증 스킬. "이펙트 검증", "효과 과적용", "이펙트 중첩", "노래 깨짐", "음색 죽음", "보컬 묻힘", "밋밋하다", "효과 부족", "이펙트 더 줘", "이펙트 줄여", "최종 검증" 요청에 로드. unmix→RVC→effect→mix→**effect verification** 체인의 마지막 단계. 5축 자동 진단 + 로컬 보정 + strength 피드백 재조립.
metadata:
  opencode/slash: "true"
---

# 이펙트 검증 (Effect Verification)

2026-11-24 검증. 실행 코드: `I:\code\haruharu\unmixer\fx_verify.py`
상세 기록: `이펙트-검증.md` (갱신 규칙은 해당 문서 상단)

## ⚠️ 체인 위치 (반드시 이 순서)

```
unmix → RVC → effect → mix → effect verification 1차(이 스킬)
  → supplement-effect(보충 목록 중 post_mix만) → effect verification 2차(이 스킬)
  → safety gate(원곡 대비 거리) → converge → master-volume(음량 통일) → I:\Becomp song 저장(신규)
```

- 1차 검증은 `supplement_list`(post_mix)와 `pre_mix`를 분류해 남긴다.
  `pre_mix`는 assemble.py 기존 피드백 소관 — 여기서 재진입하지 않는다.
- 2차 검증 후 `supplement_guard.py`가 원곡 대비 거리 0~1을 비교해
  개선됐을 때만 채택, 아니면 보충 전 믹스로 롤백. 상세 `supplement-effect` 스킬.

- `effect`(적용)와 **별개 스킬**. 적용은 `effect` 스킬, 검증은 이 스킬이 담당.
- 검증이 `pass`면 그대로 진행, 문제면 **두 가지** 보정 경로를 제공한다:
  1. `strength_scale` — `assemble.py`의 표준 경로(`apply_fix=False`). effect 단계로 되돌려 강도를 바꿔 **재조립**(최대 2라운드, 점수 변화 없으면 조기 종료).
  2. `local_fix` — 단독 CLI(`fx_verify.py` 기본)에서 최종 믹스에 직접 가하는 안전 보정. 자동 체인(`assemble.py`/`auto_chain.py`)에서는 사용하지 않는다.
- `analyze()`는 모듈 전역 `TH`를 변이시키지 않고 지역 사본에서만 사례 튜닝을 적용한다(2026-12-01 수정).

## 5축 검증 (전부 원곡 대비 상대 지표)

| 축 | 잡는 증상 | 주요 지표 | 기본 임계 |
|---|---|---|---|
| `over_application` | 이펙트 중첩·과강도 | 밴드 +dB, 고역잔향 배율, 엔벨로프 변조 배율, 좌우상관 차이 | +6dB / 1.9배 / 1.8배 / 0.28 |
| `corruption` | 깨짐·클립·무음 | NaN, peak, 발성구간 무음률, 엔벨로프 상관 (딸깍은 게이트 제외, 2026-11-28) | 0.999 / 12% / 0.55 |
| `tone_death` | 음색 죽음·고역 손실 | 6k+ dB, 감쇠 밴드 수 | **−2.0dB / −2.5dB** (2026-11-25 강화) |
| `vocal_buried` | 보컬이 이펙트에 묻힘 | 보컬대역(300~3.5k) 비율, 이펙트/보컬 비율 | 0.68배 / 1.6배 |
| `under_application` | 밋밋·효과 부족 | 다이내믹(crest) 비율, 변조 비율 | **0.88 / 0.60** (2026-11-25 강화) |

⚠️ 2026-11-25: 기존 임계(−7dB / 0.70)는 eight의 `dynamic_ratio 0.813`(19% 압축)과
고역 −2.06dB를 `pass`로 통과시킨 **거짓 pass**였다. 사용자가 체감한 결함을
검증기가 잡지 못하면 임계를 고칠 것. (전부 원곡 대비 상대값 유지, 절대 임계 금지)

판정: `pass` / `adjusted`(로컬 보정) / `rerun_needed`(effect 재조립 필요).

## 핵심 명령

```powershell
cd I:\code\haruharu\unmixer

# 1) 검증만 (진단 리포트 + 로컬 보정본 생성)
python fx_verify.py <최종.wav> <원곡.mp3> --out <검증본.wav> --report-out <리포트.json>

# 2) 진단만 (오디오 안 바꾸고 리포트 JSON만 저장)
python fx_verify.py <최종.wav> <원곡.mp3> --no-fix --report-out <리포트.json>

# 3) 전체 체인 (자동 검증 + 피드백 재조립까지)
python assemble.py _tara_out2/manifest.json
# → handoff/FINAL_verified.wav + FINAL_verified_report.json
#   report의 verification / feedback_rounds 확인

# 4) 피드백 없이 검증만 붙이려면
python assemble.py _tara_out2/manifest.json --no-feedback
```

## Python API

```python
import fx_verify as V
rep = V.analyze(final, original, sr)          # 진단만
out, rep = V.verify(final, original, sr)      # 로컬 보정까지
scale = rep["strength_scale"]                 # effect 재조립용 배율
# assemble.py가 내부적으로 auto_fx(..., strength_scale=scale) 재호출
```

## 💾 메모리 규칙

- 전곡 FFT 금지. 8초 Welch 4구간 평균 + 20만 샘플 통계 + 엔벨로프 1/4 데시메이션.
- 로컬 보정도 6초 청크 + 25ms 크로스페이드 오버랩-애드.
- 194초 곡도 검증 단독 수 초, 피크 수십 MB.

## 알려진 함정

- 딸깍 판정은 **절대 임계 금지** — 원곡에 이미 노이즈가 있으면 오탐.
  반드시 상대 비교할 것. 다만 2026-11-28에 `spikes`(전체해상도 로컬 메디안 편차)도
  곡별 RMS/타격 밀도에 흔들려 10곡 중 8곡을 오검출(원곡도 2~4만회)했다.
  → `corruption` 게이트에서 제외하고 `metrics.spike_delta` 기록용으로만 유지.
  딸깍 의심은 청취 확인 후 곡별 디클릭 스크립트로 처리한다.
- 밴드/고역 비교도 원곡 대비 **상대 dB**만 쓴다. 절대 dB은 곡마다 기준이 다름.
- `local_fix`는 마지막 수단. 근본 해결은 `strength_scale`로 effect 강도를 다시 조정하는 것.
- **가사 누락은 5축이 놓친다 (2026-11-28)**: `rr_verify.py`에 `lyric_drop`
  항목(`lyric_drop_scan.py`, 0.1초 RMS·원곡 상위 40% 활성·비율 0.35)을 추가했다.
  다만 조용한 프레이즈는 반주에 묻혀 이 지표도 0이 나올 수 있으므로
  "가사가 안 나온다"는 청취 신고가 오면 레인 단계 `silence_gate`
  (`handoff.py`의 `orig_rms_floor`, 기본 0.003)를 별도로 의심할 것.
