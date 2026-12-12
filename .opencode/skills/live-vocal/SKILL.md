---
name: live-vocal
description: 라이브/직접 녹음(m4a·wav) 보컬을 원곡 반주에 박자·음정을 맞춰 메구밍 음색으로 변환하는 스킬. "라이브 녹음", "라이브 보컬", "내가 부른 녹음", "녹음 파일 변환", "소음 제거", "노이즈 제거", "박자 정렬", "박자 맞춰", "음정 정렬", "원곡 반주에 얹어", "m4a 변환", "클릭 제거", "딜레이 정렬" 요청에 로드. 원곡 분리(언믹싱)는 하지 않고, 디클릭→디노이즈→원곡 타임라인 정렬→참조 f0 주입 RVC→톤/리버브/레벨 믹스→마스터→태그 순서로 처리한다. 코드: I:\code\haruharu\unmixer\live_prep.py, live_convert.py, live_mix.py.
metadata:
  opencode/slash: "true"
---

# 라이브 보컬 변환 (live-vocal)

2026-12-12 등록(다섯째 손가락 라이브 실측). `music-mixing` 진입 후 이 스킬로 분기한다.

실행 코드(모두 `I:\code\haruharu\unmixer\`):
- `live_prep.py` — 디클릭 → 디노이즈 → HPF → 원곡 정렬 → 목표 f0
- `live_convert.py` — 청크별 f0_file 주입 RVC (EI_F0_MODE=abs)
- `live_mix.py` — 톤매칭/리버브/레벨 → 원곡 재구성 RMS 정합
- 마스터·태그: `master_unify_v4.py` → `mk_cover.py`

## 언제 쓰나 / 안 쓰나

- 쓴다: 보컬 단독 녹음(반주 bleed 없음). 원곡 반주는 기존 `_sep\instrumental.wav`를 그대로 쓴다.
- 안 쓴다: 반주가 섞여 들어온 녹음 → 먼저 `unmixing`으로 분리한다.
- 전제: 같은 곡의 `_sep\vocal_bus.wav`(비교·레벨 기준)와 `_sep\instrumental.wav`(반주)가
  이미 있어야 한다. 없으면 먼저 `music-mixing` 표준 체인으로 그 곡을 언믹싱한다.

## 파이프라인 (실측 검증)

### 1) 입력 진단 (반드시 먼저)
- 구조: 원곡과 같은 테이크인지(길이·무음 구간·유성 구간), 라이브→원곡 상수 오프셋,
  옥타브 오프셋(남녀 키 차이)을 잰다.
- 다섯째 실측: 217.5s vs 원곡 216.6s, 상수 오프셋 **0.62s**, 라이브가 원곡보다 **정확히 −1옥타브**.
  ±6/±12 같은 추측 대신 **f0 실측**으로 정한다.
- 템포가 일정하면(20s 창별 lag 편차 < 60ms) DTW 없이 **상수 오프셋**만 쓴다.
  전역 DTW는 무음 구간에서 오정렬되므로 쓰지 않는다.
- ⚠️ **새로 녹음한 파일은 템포 드리프트가 있을 수 있다 (2026-12-12 3차 실측).**
  다섯째 새 녹음은 속도비 1.00315로 빨라 꼬리에서 ~0.9초 밀렸다.
  상수 오프셋만 쓰면 후반 구절의 음정 보정이 엉뚱한 음을 당긴다.
  반드시 창별 lag를 재고 기울기가 있으면 `live_warp.py`로 먼저 워프한다 (§2 앞).

### 1.5) live_warp.py (드리프트 교정)
```powershell
& 'D:\ApplioV3.2.9\env\python.exe' -u 'I:\code\haruharu\unmixer\live_warp.py' `
  '<raw.wav>' '<원곡 voice_0.wav>' '<raw_warped.wav>'
```
- 2단계 측정: 전역 오프셋(±25s) → 20초 창별 lag(중심 ±1.2s),
  lag(t)=a·t+b 가중 피팅(잔차 >0.15s 점 제외), 3차 보간 워프.
  이전 정렬 prep이 있으면 그걸 참조하면 창 상관이 더 높다.
- 기울기 |a| < 0.0005면 워프 생략하고 상수 오프셋만 써도 된다.
- 워프 후 잔차 lag가 ±60ms 이내인지 확인한다 (다섯째 3차: 최대 55ms).
- ⚠️ 선형 피팅 후 잔차가 구간별로 몰리면(특정 구간만 +0.2s 등) `--piecewise`로
  창별 lag를 보간한다. 다섯째 4차: 후반 +0.22s → piecewise 후 잔차 ±20ms.
  참조는 이전 정렬 prep이 유리하다.

### 2) live_prep.py
```powershell
& 'D:\ApplioV3.2.9\env\python.exe' -u 'I:\code\haruharu\unmixer\live_prep.py' `
  '<raw.wav>' '<workdir>' '<원곡 voice_0.wav>' '<원곡 _sep\instrumental.wav>'
```
- 디클릭: 10ms 중앙값 대비 6배 + 0.15 초과이면서 폭 5ms 이하인 구간만 보간.
  긴 구간은 음(attack)이므로 건드리지 않는다. (1차에서 126개를 오검출 → 이 조건으로 축소)
- 디노이즈: `noisereduce` stationary, `prop_decrease=0.7`, n_fft 2048.
- HPF 55Hz 2차.
- 정렬: RMS 엔벨로프(5ms hop) 상호상관, ±1.2s. 정렬 후 잔차 0 확인(`align_after`).
- 목표 f0: 라이브 f0×2(옥타브) × 2^(shift/1200), shift = −smooth(라이브−원곡 편차), ±250cent 클램프,
  에너지 게이트(10ms 격자, `thr=max(0.0025, p95×0.02)`)로 무음 프레임은 0.
  → `live_f0.txt` (t,f0 10ms 격자, 값이 곧 최종 출력 Hz)
- ⚠️ 게이트를 샘플 단위 RMS로 계산할 때 `np.repeat(act, 441)` 금지(길이 폭발 → gate 0).
  `scipy.ndimage.uniform_filter1d`로 샘플 단위 게이트를 만든다.
- ⚠️ **옥타브는 파일마다 실측한다.** prep의 ×2는 −1옥타브 녹음 전용이다.
  캐시의 raw cents(live−ref) 중앙값이 −1200 근처일 때만 맞고,
  0 근처면 ×2를 빼야 한다. (다섯째 3차: −1252cent → ×2 유지)

### 3) live_convert.py
```powershell
& 'D:\ApplioV3.2.9\env\python.exe' -u 'I:\code\haruharu\unmixer\live_convert.py' `
  '<workdir>\live_prep.wav' '<workdir>\live_f0.txt' '<workdir>\live_conv.wav' --chunk 20 --xfade 1
```
- `EI_F0_MODE=abs` + `f0_file`로 **참조 멜로디를 주입**한다. `pitch=0`, `f0_method=crepe`,
  `index_rate=0.3`, `protect=0.33`, 모델 `meguminV2d_e420`.
- ⚠️ 청크 변환 시 f0 파일을 **청크 구간만 잘라** 넘긴다(전체 파일을 매 청크에 넘기면 오작동).
- ⚠️ Applio는 상대경로 `rvc\configs\48000.json`을 열므로 스크립트에서 `os.chdir(r"D:\ApplioV3.2.9")`.
- ⚠️ 인덱스 경로는 `...\models\meguminv2d_e420\...index` (meguv2d 아님).
- 청크 경계 1s 크로스페이드. 산출물 JSON에 청크별 gain/rms 기록.
- 스모크 테스트: `--start 20 --dur 40`으로 40초만 먼저 변환해 f0 일치 확인 후 전곡.
- ⚠️ prep peak가 0.6 이하면 변환 전에 peak ~0.9로 게인업한다 (새 녹음은 작게 녹음되는 경우가 많음).
  f0 캐시/게이트는 상대 레벨 기준이라 무영향. 다섯째 3차: 0.568→0.90 적용.

#### 버전 선택: hig(올린 버전) / org(녹음본 음정)
- **hig** (기본): `live_f0.txt` = 녹음 f0×옥타브 × 보정 shift. 검증은 목표/원곡 대비.
- **org**: f0 = 캐시의 `fl` 그대로 (`alive & fl>0`만, 클립 50–1100). 박자 워프·노이즈·de-breath는
  hig와 동일하게 적용하고 음정 보정·옥타브 업만 끈다. 검증은 폴딩 없이 녹음본 fl 대비
  (abs50 ≥ 0.95). 저음역 RVC는 HPSS 잡음이 크다 (4차: hig −16.1 vs org −10.6dB).
- 두 버전을 다 만들면 믹스/마스터 출력을 버전별 이름으로 분리하고
  납품 파일도 `(라이브 hig)`, `(라이브 org)`처럼 접미사로 나눈다.
  ⚠️ `live_mix.py`는 출력명이 고정이라 버전별로 실행 후 즉시 rename한다.
  긴 잡의 출력을 `Select-Object -First`로 자르면 프로세스가 중간에 죽는다 — 로그로 리디렉션.

### 4) live_mix.py
```powershell
& 'D:\ApplioV3.2.9\env\python.exe' -u 'I:\code\haruharu\unmixer\live_mix.py' `
  '<workdir>\live_conv.wav' '<workdir>' --wet -18 --t60 1.5 --tone 0.5 --debreath -9
```
- 톤매칭: `mixing_toolkit.audio.match_tone` (원곡 vocal_bus 기준, strength 0.5, HF cap (5, 3.0)).
- **de-breath (2026-12-12 추가)**: `--debreath -9`는 `live_f0_cache.npz`의 무성음 run(≥0.12s)만
  양끝 40ms ramp로 −9dB 감쇠한다. 유성 구간 변화 −0.001dB, 숨소리 구간 −8.6dB(실측).
- ⚠️ **conv 출력에 noisereduce를 다시 걸지 않는다.** 이미 prep에서 NR 0.7을 했고,
  추가 NR은 noise/harm을 −14.6→−9.6dB로 악화시킨다(보컬만 깎임).
  무음 게이트·익스팬더도 효과 없음(무음 잔여음이 이미 −70dBFS).
- 리버브: `synthesize_reverb` t60 1.5 / wet −18dB (라이브 원본은 잔향 거의 없음).
- 레벨: **원곡 vocal_bus(활성) / instrumental RMS 비**를 그대로 재현(0.936 실측),
  최종은 원곡 재구성(vocal_bus+inst) RMS에 맞춘다(라이브만 원곡보다 크거나 작게 두지 않는다).
- 하드 리밋은 peak>0.99일 때만.

### 5) 마스터 + 태그
```powershell
Set-Location 'I:\code\haruharu\unmixer'
& 'D:\ApplioV3.2.9\env\python.exe' -u 'master_unify_v4.py' '<workdir>\live_mix.wav' '<workdir>\live_master.mp3'
# 복사 후 태그(제목에 (라이브) 유지)
```
- 마스터 기준은 다른 곡과 동일: **−9 LUFS / TP −1**.
- 태그: `C:\...\Python311\python.exe`에 `mutagen` 설치해 `mk_cover.tag()` 재사용.
  최종 TIT2를 가진 파일을 그대로 넘기면 가사 파일을 못 찾아 USLT가 생기지 않는다.
  가사가 정확할 때만 원제목으로 조회하도록 TIT2를 잠시 바꿨다가 되돌린다.
  ⚠️ `_lyrics\<제목>.txt`가 잘못된 가사면 굽지 않는다(다섯째: '너랑 나' 가사 오류).

## 검증 (이 순서로)
1. 변환 직후: 출력 f0 vs 목표 f0 (abs50 ≥ 0.95), 출력 f0 vs 원곡 리드 (abs50 ≥ 0.90).
   다섯째 실측: vs 목표 98.5%, vs 리드 92.6%(abs100 97.8%), IQR 25cent.
2. 정렬 잔차: 20s 창별 lag 중앙값 0, 편차 ±45ms 이내(다섯째 실측).
3. 7밴드 스펙트럼 차(원곡 재구성 대비). HF −1~−2dB는 이 프로젝트 표준 허용 범위.
4. **잡음 누출 검사**: 원곡 vocal_bus 활동 마스크와 라이브 conv를 비교한다.
   원곡 무음 & conv > −45dB가 1s 이상이면 누출로 보고 원인을 본다.
   다섯째 2차: 총 0.4s뿐(정상). conv의 HPSS noise/harm은 스튜디오 conv와 비교해 판정한다.
5. `final_compare.py <완성> <원곡> --skip-lyrics --no-plot`로 통합 비교.
   다섯째 라이브: distance 0.5554 / fail. 기존 납품들(0.38~0.53, fail 포함)과 같은 대역이며,
   라이브라 화음 레인이 없고 원곡 자체가 −18.5 LUFS로 조용해 에너지 축 차이가 크다.
6. 납품 전 `master_unify` loudnorm 재측정(−9.0±0.1, TP ≤ −1).

## 한계 / 남는 차이 (사용자에게 먼저 알린다)
- **화음 레인 없음**: 원곡이 3성부여도 라이브 1명이면 1성부. 필요하면 원곡 화음 레인을
  별도로 변환해 얹거나, 라이브 보컬에서 화음을 합성해야 한다(자동화 미구현).
- **가사 USLT**: `_lyrics\다섯째_손가락.txt` 자체가 '너랑 나' 가사로 잘못 채워져 있었다
  (기존 납품과 동일, 이번 작업의 회귀 아님). 정확한 가사 원문이 필요하면 교체 후 재태그.
- 라이브 특유의 호흡·셔플·장식음은 원곡 f0로 당기므로 일부 사라진다(의도된 정렬).
