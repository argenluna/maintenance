---
name: phoneme-verification
description: RVC 변환 후 발음(음소 라벨)이 원곡에서 얼마나 보존됐는지 검증하는 스킬. 음색 일치도는 보지 않고, 원본 대비 상대적인 라벨 일치도·포먼트 거리 증가 배율만 판정한다. "발음 이상", "음소 뒤집힘", "모음이 바뀜", "한국어 발음 검증", "포먼트 이동" 요청에 로드. 코드: I:\code\haruharu\unmixer\phoneme_verify.py.
metadata:
  opencode/slash: "true"
---

# 음소 검증 (phoneme-verification)

2026-11-26 등록. `rvc-verification`의 발음 전용 보조 스킬 (음정/타이밍은 rvc-verification,
음색 절대비교는 금지). 실행 코드: `I:\code\haruharu\unmixer\phoneme_verify.py`
상세 기록: `rvc-verification\RVC-검증.md` (2026-11-24 2차, test_all 8/8).

## 체인 위치 (독립 / 선택 진단)

```
unmix → RVC → rvc-verification(음정/타이밍) → [선택: phoneme-verification(발음, 이 스킬)]
  → effect → mix → effect-verification
```
- ⚠️ `auto_chain.py` 기본 자동 체인에는 포함되지 않는다(독립 CLI 및 `test_all.py` 검증). 발음 뒤집힘·모음 왜곡 의심 시 단독 실행한다.
- 발음 문제가 나오면 RVC `index_rate`/`protect`/전처리 소스로 되돌린다. 이펙트로 고치지 않는다.

## 절대 원칙

- **절대 임계 금지.** 라벨 일치도 + 포먼트 거리의 **원본 대비 증가 배율**만 쓴다.
  과거 `nearest_dist_floor`(절대 거리 하한)는 제거됨 (메구밍은 포먼트가 원래 다름).
- 문헌 포먼트 값은 라벨 좌표계로만 사용 — 원곡 음색과 절대비교 금지.
- 화자 임베딩은 `timbre_reference_only` 기록용, 판정 스코어에서 제외.

## 명령

```powershell
cd I:\code\haruharu\unmixer
python phoneme_verify.py <원본.wav> <변환.wav> --sr 44100 --json <report.json>
# --bank <megumin_bank.json> : 포먼트 뱅크 지정 (없으면 내장 기준)
```

## 사례 기반 자기수정

- 임계: `label_match_floor=0.60`, `dist_increase_ratio=2.5` 등.
- `skill_cases.tune("phoneme-verification", TH)` → 성공 사례 가중 중앙값으로 미세 조정.
  사례 <3건이면 기본값 유지, 변화폭 0.5~1.8배.
- `SC.record("phoneme-verification", case_id, TH, outcome)` — 곡마다 case_id 분리.
- `test_all.py` 8/8 검증 완료 (phoneme은 상대판정 모드).
