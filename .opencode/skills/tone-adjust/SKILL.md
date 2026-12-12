---
name: tone-adjust
description: 보컬/믹스 톤 조절. "톤 매칭", "EQ", "리버브 제거/추가", "dereverb", "거친 소리", "글리치", "게이트", "리피트 노이즈", "시원하게", "베이스 정리", "랙 노이즈", "rms 정규화", "리미터" 요청에 로드. 하루하루 bam 세션의 7밴드 톤매칭, 합성 리버브, 게이트 기법 포함.
metadata:
  opencode/slash: "true"
---

# 톤 조절 (EQ/리버브/게이트/정규화)

2026-10-18~20 세션에서 검증된 톤 처리 전부. holssi_full.py 체인 순서가 정본.

## 처리 체인 순서 (holssi_full.py)

```
변환본 → 게이트(gate_from 분리보컬) → 저역 엔벨로프 재주입(env_replace_low)
→ 고역복원 hf_blend(기본 0, 원곡 고역 재주입 금지) → 보컬 EQ(HS_VEQ)
→ 리드 rms 자동매칭 gm → 화음 가산(선택) → 반주 합산(g_inst auto)
→ 합성 리버브(선택) → rms 정규화 → 리미터 → PCM_24 출력
```

## 7밴드 톤매칭 EQ (ily2_tone.py / ziae_final.py 공통)

```python
EDGES   = [0, 200, 1000, 3000, 6000, 10000, 16000, 22050]
QSET    = [0.7, 0.8, 1.0, 1.4, 1.8, 2.0, 0.7]
# 이터레이티브 톤매칭 4회, 밴드 gain ±12dB 클립 (과boost 방지)
```

## 보컬 피킹 EQ (HS_VEQ — 파이프 스펙)

```powershell
# 'f0,q,gain; f0,q,gain; ...' 형식 (RBJ peaking)
$env:HS_VEQ="3000,1.4,3.0; 8000,2.0,-2.0"
python holssi_full.py v16
```

## 합성 리버브 (보컬 공간감 — holssi_full.py HS_REVERB)

```powershell
$env:HS_REVERB="1,1.90,0.024"   # mode,T60s,pre-delay s
$env:HS_WETDB="-10.0"            # wet 레벨 dB (드라이 보컬 rms 대비)
$env:HS_REVWIDE="1.5"            # 사이드 강조 (원곡보컬 side/mid 1.25 근접)
python holssi_full.py v46
```
- IR: 지수감쇠 노이즈(seed=11), lp=7000Hz hp=200Hz 2차 버터워스, 초기반사 7개(3~80ms), pre 12ms
- 근거: 원곡 잔향-반주 상관 +0.9228 → 잔향은 반주와 무관이라 합성 재구성 가능

### ⚠️ "변환본이 악기 같다" → 리버브 부재가 1순위 suspect (2026-10-22 검증)

RVC 변환본이 신디/패드처럼 들릴 때 **EQ/화음보다 리버브 부재부터 확인**. 판정 3지표:

| 지표 | 원곡보컬(실측) | 드라이 렌더(실측) |
|------|---------------|------------------|
| side/mid (스테레오 폭) | **1.251** | 0.452 |
| L/R 상관 | **−0.221** | +0.661 |
| 잔향테일 | **0.650s** | 0.000s |

- 원곡은 **분리본 자체가 wet** (원곡mix = 1.335×보컬 + 1.335×반주 + 잔차 0.0%)
- **⚠️ UVR 분리 스템 자체가 이미 wet** — 여기에 합성 리버브를 크게 얹으면 이중 잔향이 되어 "효과 과다"로 들린다. 근사 원곡의 side/mid가 변환본보다 넓어도 **절대값을 목표로 잡지 말고 청각 판정 우선**. 과다 시 `t60 1.2 / wide 0 / wet −17` 수준으로 축소(2026-11-23 첫사랑 백아 v2, `bam\ofl\ofl_render_v2.py`).
- **⚠️ 리버브는 최종 rms 정규화 "이후"에 가산** — 정규화 전에 더하면 wet↑ 에 따라 보컬이 깎여 희석(0.186→0.153)
- 리버브는 **곡 전체** 적용 (구간 한정 아님)
- 리버브 후 **소프트 리미터**(0.95 이상 tanh) 필수 (PCM24 하드 클립 방지)
- 최적값: T60 1.90s / **pre-delay 24ms** / wet **−10dB** / wide 1.5 (사용자 A/B 4회)
- 측정 스크립트: `holssi_rev26.py`(상관/테일), `holssi_t60.py`(side/mid/T60), `holssi_ir26.py`(IR 추정)
- 상세: `톤-조절.md` → 합성 리버브 절

## 디리버브 (잔향 제거)

```powershell
# WPE (holssi_dereverb.py) — 잔향 지표(P20 바닥/변조폭) 측정 후
python holssi_dereverb.py strong     # taps=24, delay=3, reg=0.02
# mild(taps=8,reg=0.05)는 librosa.istft np.float AttributeError로 실패 — 쓰지 말 것
# DNN 모델: dereverb_mel_band_roformer_anvuew_sdr_19.1729.ckpt (reverb/noreverb 2출력)
# 최종 방식: 드라이 블렌드 60% (vsrc_dry 60% + wet 잔향 유지)
```

## 게이트/글리치/랙 노이즈

- `gate_from(분리보컬 vocals 스템)`: 비보컬 구간(인트로 등) 차단. holssi v12 개방률 81.2%
- 자음 보존율(1.5~6k 밴드)로 변형 비교 → 떨어지면 기각 (ziae: v31 0.626 vs v33 0.565 → v31 채택)
- 랙/글리치: ziae_glitch.py 계열 (게이트→엔벨로프→스플라이스 3단). 구간 단위 스플라이스는 ziae_splice33.py 참고
- WPE mild 실패 외 환경 이슈 없음. 항상 `sys.stdout.reconfigure(encoding='utf-8')`

## 레벨/리미터 (공통 수식)

```python
g  = rms(lead) / rms(vrefm)                  # 리드: 분리보컬 rms 매칭 (auto)
g_inst = rms(cl)/rms(vrefm)                  # 반주: 원곡 비율 유지 (또는 고정 float)
tgt = rms(원곡) * 0.9671                      # 최종 rms 목표 (LOUD)
mix = np.where(a>0.90, sign*(0.90+(a-0.90)/(1+(a-0.90))), mix)   # 포화 곡선 리미터
mix *= min(1.0, 0.985/peak)                  # 피크 방지
# 출력: float32 clip ±3.0 → PCM_24, 44100Hz
```
holssi v12 실측: `gm=0.9352, g_inst=0.9900, rms=0.2105, tgt=0.2680`.

### ⭐ 최종 음량 평탄화 — 모든 납품본 default (2026-11-23 확정)

- 위 rms/peak 정규화는 **곡 내부 레벨**만 맞춘다. **곡 사이 음량**은 반드시 2패스 loudnorm으로 맞춘다.
- ⚠️ 아래 LRA=7 2패스는 **과거 bam 세션 기준**. 현재 납품 체인은 `master-volume`
  스킬(`master_unify_v3.py`, I=−9 / TP=−1, LRA 고정 없음)을 쓰고 `auto_chain.py`가 호출한다.
- 목표 (과거 기준) **I=−9 LUFS / TP=−1 dBTP / LRA=7**, mp3 320k/44100/stereo (업로드용은 I=−14).
- 1패스 `loudnorm=I=-9:TP=-1:LRA=7:print_format=json` → 2패스에 `measured_I/TP/LRA/thresh` + `offset=<target_offset>` 주입 → 디코드 mp3 재검증.
- **평탄화 = 평균 음량 통일**, 곡 안 다이내믹(LRA)은 유지. LRA >10 LU로 게인 캡에 걸릴 때만 전단 압축(`acompressor=0.01/20/1/50`) + `LRA=20` 예외.
- MP3 재인코딩 시 TP가 +1~2 dBTP 솟으므로 **internal TP=−1이어도 디코드 TP를 다시 측정**할 것. ffmpeg 8.1의 `print_format=summary`는 JSON을 안 뱉는다.
- ⚠️ **고크레스트 예외(2026-11-23)**: `measured_TP`가 −1.0dBTP를 넘으면 2패스의 `linear=true`가 dynamic 폴백해 LRA가 4 이하로 붕괴한다. 전단 압축 대신 `volume=+9dB,alimiter=limit=0.74:level=disabled` 그리드로 LRA 보존(첫사랑 백아 실측 I −9.54/TP −0.55/LRA 4.7, `bam\ofl\ofl_finalize.py`).
- 상세 실측·예외 처리: `톤-조절.md` 상단 "대량 mp3 음량 일괄 정규화" 절. 스크립트: `I:\code\normalize_audio\`.

## mp3 납품 (인코딩 후 재검증 필수)

> 신규 작업은 `I:\Becomp song\<곡명>.mp3` 저장 후 `final-comparison` 검증을 거쳐 `I:\completesong`으로 승격한다(`delivery_config.py`). 아래 `I:\completesong` 예시는 과거 bam 세션 기준.

```powershell
c:\ffmpeg\bin\ffmpeg.exe -i work\xxx.wav -c:a libmp3lame -q:a 0 "I:\completesong\곡명.mp3"
python ziae_checkmp3.py    # 인코딩 후에도 패치 구간 유지 확인
```

상세 실험 기록(veq/tilt/range/hi/peaks/comb/sub)은 `톤-조절.md` 참고.
