---
name: lane-detector
description: 분리된 보컬 레인의 "역할"을 파일명/순서가 아니라 오디오 내용으로 검출하는 스킬. mixed(혼합) 레인을 찾아 NMF 재분해까지 연결한다. "레인 검출", "어느 레인이 메인이야", "화음 레인 찾아줘", "섞인 레인", "혼합 보컬 분해" 요청에 로드. unmixing의 하위 단계이며 사례 기반 자기수정(skill_cases)을 한다. 코드: I:\code\haruharu\unmixer\lane_detector.py.
metadata:
  opencode/slash: "true"
---

# 레인 역할 검출 (lane-detector)

2026-11-26 등록. `unmixing`의 하위 스킬. 실행 코드: `I:\code\haruharu\unmixer\lane_detector.py`
상세 기록: `unmixing\레인-검출기.md` (이 스킬의 상세 이력은 그 문서가 기준).

## 체인 위치

```
unmix(sep_gpu) → lane-detector(이 스킬) → mixed면 cues.nmf_harmonic_decompose
  → RVC → rvc-verification → effect → mix → effect-verification
```
전체 체인은 `auto_chain.py` / `bus_pipeline_det.py`가 호출한다.

## 절대 원칙

- 이름(`M M`, `M B`, `voice_0..3`)이나 순서로 역할을 확정하지 않는다.
  A=메인/B=서브/C=높은화음/D=낮은화음 같은 하드코딩은 폐기.
- **내용만** 판단: pyin f0 궤적(4096/1024), 유성도/연속 run, 1.5~6kHz 자음,
  비배음 다중 f0(혼합 증거), L/R 상관(side/mid), MFCC 40차 화자 동일성.
- 곡 내부 z-score → sigmoid. **절대 임계 신설 금지**
  (과거 `pyin voiced 0.65` 단일 임계가 전 레인 오분류).
- mixed 점수는 `2.0·poly_frac_z + 0.4·side_mid_z + …`.
  예전 `poly_mean_z` 항은 제거됨(다중 피크 평균이 판단을 흐림).
- 역할: `lead` / `sub` / `harm_hi` / `harm_lo` / `back_vox` / `mixed` / `inst`.
  `inst`는 RVC 변환 제외.

## 명령

```powershell
cd I:\code\haruharu\unmixer
python lane_detector.py <레인폴더> --glob 'voice_*.wav' --report <report.json> --inst <반주.wav>
```

## 사례 기반 자기수정

- 사례: `_calibration/lane_cases.json` (레인별 특징 + 체인 결과 evidence)
  + `_calibration/skill_cases/lane-detector.json` (파라미터 `blend`, 기본 0.30).
- `skill_cases.tune()`이 성공 사례(score≥0.5)의 가중 중앙값으로 사례집 블렌드 비율을
  미세 조정. 사례 <3건이면 기본값 유지, 변화폭은 0.5~1.8배.
- `label_source`에 출처를 명시할 것. 검출기 자기출력만 라벨로 쓰면 순환검증이다.

## 알려진 한계

- 완전히 같은 음정/음소로 겹친 성부는 물리적 단서가 없다(멀티트랙 있을 때만 100%).
- pyin이 노이즈에 불안정하면 중립 처리하고 화음 쪽으로 보수 감.
- 실패 구간은 사례 등록 후 사전으로 보정한다 (절대 임계로 때우지 않는다).
