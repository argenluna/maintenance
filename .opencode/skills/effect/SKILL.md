---
name: effect
description: 범용 이펙트 자동화. "이펙트", "리버브", "컴프레서", "EQ", "딜레이", "게이트", "디에서", "오토튠", "하드튠", "멜로다인", "글리치", "패닝", "서라운드", "도플러", "마스터 버스", "원곡 이펙트 그대로", "이펙트 패턴 추출", "효과 자동 적용" 요청에 로드. unmix→RVC→effect→mix 체인의 effect 단계 담당. 228개 DSP 레지스트리 + 원본 파형 직접 전이 + 자동 감지/자기검증.
metadata:
  opencode/slash: "true"
---

# 이펙트 (Effect — 자동 감지·추출·적용)

2026-11-24 검증. 실행 코드: `I:\code\haruharu\unmixer\`
상세 기록: `이펙트.md` (갱신 규칙은 해당 문서 상단)

## ⚠️ 체인 위치 (반드시 이 순서)

```
unmix(스킬 unmixing) → RVC(스킬 voice-conversion) → effect(이 스킬) → mix(스킬 music-mixing) → effect-verification(스킬 effect-verification)
```

- `effect` 단계는 **원본 스텀에서 패턴/파장을 읽어 변환본에 입힌다.**
- 예전처럼 모든 레인에 리버브를 일괄 넣던 방식은 **삭제**됨 (`effects.apply_effects()`는 LEGACY 셸).
- 리버브/딜레이/EQ/다이내믹/팬 전부 감지된 것만, 감지된 만큼, 해당 레인에만 적용.
- 음정 수준은 이펙트 **보다 먼저** 맞춘다 (사용자 명시 순서 유지).

## 핵심 명령

```powershell
cd I:\code\haruharu\unmixer

# 1) 전체 228개 이펙트 레지스트리 조회 (실측 len(F.FX)==228)
python fx_engine.py

# 2) 자동 이펙트 (감지→추출→적용→자기검증) 1 레인
python auto_fx.py <원본스텀.wav> <RVC변환.wav> --mix <원곡.mp3> --target-f0 234 --out <출력.wav>

# 3) unmix→RVC→effect→mix 전체 조립
python assemble.py _tara_out2/manifest.json
# → _tara_out2/handoff/FINAL_verified.wav + _report.json
#   (mix 직후 effect-verification이 5축 검증 + 피드백 재조립까지 자동)
```

## 모듈 역할

| 파일 | 역할 |
|---|---|
| `fx_engine.py` | **228개** DSP 레지스트리 (다이내믹/EQ/리버브/딜레이/피치/모듈레이션/왜곡/스테레오/스펙트럴/시간편집/복원/모듈러/하드웨어/리듬/보컬믹싱 + 사용자 원목록 17개). `apply(name,y,sr,p)`, `extract(name,orig,sr)`, `apply_chain` |
| `fx_transfer.py` | 원본에서 실제 곡선·파형 추출(`extract`) → 변환본에 전이(`apply`). 엔벨로프/게이트/어택/팬/EQ/에코탭/리버브 꼬리 파형/f0 궤적 |
| `auto_fx.py` | 자동 판단 엔진. `auto_profile`이 신뢰도별 on/off·강도 결정, 자기검증 후 톤 강도 자동 축소/리미터 적용 |
| `assemble.py` | manifest의 convert 레인마다 auto_fx 호출 → 보존 레인과 합산 → 원곡 RMS 매칭 |
| `effects.py` | ⚠️ LEGACY. pitch_to/estimate_f0/match_level만 사용. 리버브 적용은 삭제 |

## 자동 감지 항목 (`fx_transfer.extract` → `detect`)

`reverb`(t60/wet), `delay`(4구간 일관성 검증 탭), `gate_stutter`(전환/초),
`eq`(밴드 에너지), `pan`(좌우상관), `distortion`(crest), `pitch_automation`(pyin f0)

자동 적용 결정 (`auto_profile`):
- env(0.85 고정)/onset/tone → 항상 (원본 곡선이 곧 곡의 다이내믹·EQ)
- gate → 신뢰도 0.45 이상, echo → 검증 탭 존재 시
- pan → **항상 off (센터 유지, 2026-11-27 확정)** — 보컬 레인에 풀믹스 팬을 얹으면 좌우 요동이 생김. 스테레오 폭은 `supplement-effect`의 풀믹스 mid/side에서 보컬 대역(300~3500Hz)을 보호한 채 복원.
- tail → wet 0.05 이상일 때만 (**일괄 금지**)
- pitch 궤적은 기본 off (전역 음정은 상위 assemble이 먼저 보정)
  - 2026-11-25 확인: pyin confidence 1.0 / 124점 궤적이 감지돼도 off다.
    **의도적** — RVC `pitch=0`이 입력 f0를 이미 전사하므로 재적용은 이중 보정.
    "skipped=pitch"는 누락 버그가 아님. 반면 gate/echo는 신뢰도 미달 off,
    tail은 적용됨. 보고할 때 이 셋을 구분할 것.
- ⚠️ 2026-11-25 체인 추가: 성부별 effect → 성부 합산 →
  **버스 엔벨로프 복원**(`assemble._restore_bus_envelope`, 원본 보컬버스 대비
  상대 매칭) → 반주 합산. 성부별 RMS만 맞추면 리드 0.779배 / 화음 0.977배로
  다이내믹이 20% 압축된다.

## 💾 메모리 규칙 (64GB 머신, 194초 곡 기준)

- 곡 전체 STFT/FFT/필터 금지. **청크 = 8~20초 + 50ms 크로스페이드 오버랩-애드.**
- `librosa.effects.pitch_shift` 전체 호출은 65.5GiB 할당 → `effects.pitch_to`가 8초 청크로 처리.
- `A.match_tone` 전곡 호출 금지 → `fx_transfer._tone_match_chunked` (20초에서 게인, 10초씩 적용).
- 리버브 잔차는 전곡 `dereverb`(STFT 수백 MB) 대신 **노래 끝난 직후 빈 구간의 원본 파형**만 최대 12초 보유.
- 참고 믹스는 `extract(..., light=True)` (팬/다이내믹만, STFT 생략).
- 레인 종료 시 `del` + `gc.collect()`.
- EDC 추정은 1/4 데시메이션 (`postprocess.estimate_reverb_profile`).

## 알려진 함정

- `A.gate_from()` / `A.match_tone()` 은 **튜플 반환** → `[0]` / `[0]` 안 쓰면 2D 배열로 터짐.
- `butter(bandpass)`는 `[lo, hi]` 필수. 단일 f0는 `f0/√2 ~ f0*√2`로 환산.
- `np.arange(n, np.float32)`는 stop 인자로 해석됨 → `np.arange(n, dtype=np.float32)`.
- yIN은 배음을 잡아 f0를 761Hz로 오탐 → pyin + 힌트 ±7반음.
- 단일 에코 탭이 300ms 초과면 대개 박자 → 탭 2개 이상 배수 간격 요구.
