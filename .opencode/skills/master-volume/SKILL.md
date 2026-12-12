---
name: master-volume
description: 모든 검증이 끝난 뒤 모든 곡의 음량을 -9 LUFS / TP -1 로 일괄 통일하는 스킬. "마스터 볼륨", "음량 통일", "음량 맞춰", "모든 노래 음량", "LUFS 맞추기", "최종 음량" 요청에 로드. 체인: unmix→RVC→effect→mix→effect-verification 1차→supplement-effect→effect-verification 2차→게이트→**master-volume**→I:\completesong 저장.
metadata:
  opencode/slash: "true"
---

# 마스터 볼륨 (Master Volume)

2026-11-25 등록. 실행 코드: `I:\code\haruharu\unmixer\master_unify_v3.py` (v1 `master_unify.py`는 폐기)
자동 체인에서는 `auto_chain.py`가 5단계에서 이 모듈을 직접 호출한다.
상세 기록: `마스터-볼륨.md`

## ⚠️ 체인 위치 (반드시 이 순서)

```
unmix → RVC → effect → mix
 → effect-verification 1차 → supplement-effect → effect-verification 2차
 → safety gate → converge → master-volume(이 스킬) → I:\Becomp song\<곡이름>.mp3 저장(신규)
 → mk-cover → final-comparison 검증 후 I:\completesong 승격
```

- **모든 검증이 끝난 뒤 한 번만** 적용한다. 곡마다 손으로 음량을 조절하지 않는다.
- 검증 전에 적용하면 음량 차이가 밴드/다이내믹 지표를 오염시킨다.
- `auto_chain.py`는 5단계에서 `master_unify_v3.py --target-i <LUFS>`를 호출한다(기본 `−9.0`).
- 원곡 LRA가 넓고 I가 낮은 곡(예: Baby Baby −13.7 / LRA 11.6, 스토커 −18.7 / LRA 14.6)에서
  `−9 LUFS` 강제가 다이내믹을 붕괴시키면 `CONVERGED.wav`(마스터 전) 기준으로 `--target-i` A/B를 돌려
  `rr_verify` 5축 ≤0.05를 통과하는 곡별 예외 목표를 채택한다(상세 `마스터-볼륨.md`).
- 배치 러너 `master_volume_batch.py _master_manifest.txt`로 전 곡을 한 번에 맞춘다.
  manifest 형식: `<검증끝난.wav>|<I:\Becomp song\곡이름.mp3>` (한 줄에 한 곡).

## 왜 필요한가

`loudnorm linear=true`는 피크가 높으면 목표 I를 못 맞춘다.
실측: Karma −9.00 / eight −9.00 / 홀씨 −9.48 / day by day −9.83 LUFS.
곡마다 음량이 다르면 사용자가 곡 바꿀 때마다 볼륨을 만져야 한다.

## 핵심 명령

```powershell
cd I:\code\haruharu\unmixer

# 1곡 (검증 끝난 WAV → 신규 저장소 I:\Becomp song)
python master_unify_v3.py _holssi_out\CONVERGED.wav "I:\Becomp song\홀씨.mp3"

# 곡별 음량 예외 지정 (고LRA 곡)
python master_unify_v3.py _babybaby_out\CONVERGED.wav "I:\Becomp song\Baby Baby.mp3" --target-i -13.7

# 여러 곡 일괄 (manifest: 한 줄에 "원본wav|목적mp3")
python master_volume_batch.py _master_manifest.txt
```

## 구현 원리 (`master_unify_v3.py` = v3 룩어헤드 리미터)

1. 4x 오버샘플 → 2ms 롤링 최대 엔벨로프로 피크를 잡는다.
2. `ceiling/ env` 게인을 `minimum_filter1d(30ms)`로 피크 전 15ms 룩어헤드,
   뒤 15ms 릴리즈. **샘플을 변형하지 않고 게인만 움직인다.**
3. 다운샘플 → 320k / 44.1kHz / stereo mp3.
4. 내부 게인 되먹임으로 I → −9, 외부 ceiling 되먹임으로 TP ≤ −1.
5. 최종 실측 I/TP/LRA를 JSON으로 출력.

### ⚠️ v1(tanh 웨이브셰이핑)는 사용 금지 — all-song crackle 원인
44.1kHz에서 `A.soft_limit`을 샘플 단위로 걸면 하모닉이 나이퀴스트 아래로
접혀 16kHz 이상 에너지가 **最大 19배** 증가하고, 크레스트 3.76→2.56으로
피크가 평평해져 "찢어지고 깨지는" 소리가 난다(4곡 전부 해당).
게인을 올리면서 peak를 낮추는 이중 되먹임이 리미터를 계속 세게 몰아붙인 것도 원인.
ffmpeg `alimiter`도 `level=disabled`가 먹지 않아 TP +0.37 dBFS로 튀었다.

### 대안 비교 (홀씨 기준, 2026-11-25)
| 방식 | I | TP | crest | 16kHz↑ 에너지 |
|---|---:|---:|---:|---:|
| 원본 | −9.88 | +0.93 | 3.76 | 1.0 |
| v1 tanh | −9.04 | −1.00 | 2.56 | **19.2배** |
| loudnorm 2-pass | −9.48 | −0.49 | 3.26 | 1.1배 |
| **v3 룩어헤드** | **−9.12** | **−1.17** | **2.96** | **0.6배** |

loudnorm은 깨지진 않지만 곡별 I가 −8.82~−10.18로 1.36dB 벌어져 음량 통일 실패.
v3는 4곡 I가 −8.97~−9.33(0.36dB)로 붙고 TP도 전부 −1 이하.

## 목표 / 허용오차

| 항목 | 목표 | 허용 |
|---|---|---|
| Integrated loudness | −9 LUFS | ±0.07 dB |
| True peak | ≤ −1 dBTP | −0.90 dBTP까지 |
| 포맷 | 320k mp3, 44.1kHz, stereo | — |

## 규칙

- 신규 작업은 `I:\Becomp song\<곡이름>.mp3`에 저장하고, 검증 통과 후 `I:\completesong`으로 승격한다.
- 곡 이름에 수식어 금지(`RVC`, `메구밍`, `cover` 등).
- 배치 실행 전 대상 목록을 사용자에게 확인한다.
- 모든 곡의 최종 I/TP를 표로 정리해 보고한다.
