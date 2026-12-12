---
name: lane-balance
description: 레인 검출 결과(role)를 키로 삼아 보컬 레인 간 음량 밸런스를 맞추는 스킬. 리드/화음 대비를 원곡 기준으로 복원하고 fx_verify에서 독립 검증한다. "보컬 밸런스", "리드가 너무 작아", "화음이 묻혀", "성부 음량 맞춰" 요청에 로드. mix 단계 내부에 있지만 effect 강도(strength_scale)와 섞지 않는다. 코드: I:\code\haruharu\unmixer\lane_balance.py.
metadata:
  opencode/slash: "true"
---

# 레인 밸런스 (lane-balance)

2026-11-26 등록. `unmixing`(역할 검출)과 `music-mixing`(mix) 사이의 하위 스킬.
실행 코드: `I:\code\haruharu\unmixer\lane_balance.py::balance_lanes()`
상세 기록: `unmixing\레인-검출기.md`의 "레인 밸런스" 섹션.

## 체인 위치

```
lane-detector → RVC → effect → [lane-balance → mix] → fx_verify(독립 balance_ok)
```
- `assemble.py`가 `balance_lanes()`를 mix 직전에 호출한다.
- 독립 검증은 `fx_verify._vocal_balance()`가 `balance_ok`로 반환한다.
- **effect 강도 피드백(`strength_scale`)에 밸런스 게인을 섞지 않는다.**

## 방법

- **레인별 정적 레벨 복원(2026-11-27)**: active 구간의 `orig/eff` 평균비로
  RVC/effect가 바꾼 절대 음량을 먼저 되돌리고, 그 위에서 역할 게인을 재계산한다(이중 보정 방지).
- **검출 구간 소프트 게이트(2026-11-27)**: 레인에는 반주·기타 누출이 섞여 있으므로
  원본 레인 에너지 하위 20%~상위 60%로 0.15~1.0 게이트를 만들어
  **원음/화음으로 검출된 구간만 높이고 나머지는 낮게 유지**한다.
- role별 전역 레벨(같은 역할 레인의 에너지를 합쳐 원곡 대비) +
  프레임 상대 게인(10ms 엔벨로프, 9/5프레임 평활).
- `role_clip` 기본 2.5, 정적 게인 0.1~5.0, 최종 게인 0.1~5.0.
- `crest` 기반 `dynamic_ratio`는 **원곡 클리핑 시 오탐**이므로 밸런스 근거로 쓰지 않는다.

## 명령

단독 CLI는 없다. `assemble.py <BUS_manifest.json> --out <wav>`가 내부 호출한다.
리포트는 `BUS_*_report.json`의 `bus_envelope.lane_balance`와 각 레인의 `lane_balance`.

## 사례 기반 자기수정

- `skill_cases.tune("lane-balance", {"strength": strength, "role_clip": 2.5})`
- 성공 사례는 `assemble.py`가 `cid_base`로 `SC.record()`한다
  (outcome: `balance_ok` → score 1/0, meta: role_gain/role_contrast).
- 사례 <3건이면 기본값 유지, 변화폭 0.5~1.8배. 절대 임계 신설 금지.

## 실측 (Cry Cry, 2026-11-26)

- 자기검증(리드 0.5배 누출 주입): 게인 2.0, 대비 5.0→5.0 통과.
- 실제: 원본 대비 2.34 → 최종 2.226 (리드 0.97 / 화음 1.019), `balance_ok=True`.
