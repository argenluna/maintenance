# RVC v2 샘플레이트(32k/40k/44.1k/48k/96k)가 음질·음역·감정 표현에 미치는 영향

> 조사일: 2026-11-24 · 대상: `meguminV2d_e420`(40k, config[-1]=40000) / `Megumin_e600_s5400`(48k, 고음만 교정·나머지 퇴행으로 폐기)
> 신뢰도 표기: ✅ 1차 소스(공식 문서·소스코드·config) 확인 / ⚠️ 커뮤니티 개인 경험(약한 근거) / 🔶 계산·추론(검증 필요)

---

## 0. 결론 요약

**"샘플레이트를 높이거나 낮추면 퀄리티가 좋아질까?" → 메구밍 고음 목적에서는 아니다.**

1. **병목은 Nyquist가 아니다.** 40k=20kHz, 48k=24kHz인데 문제 삼는 F0는 892~1061Hz다. 20배 이상 여유가 있다. 🔶 실제 병목은 `f0_max=1100Hz` 하드코딩 + 256칸 coarse F0 라벨 포화 + 학습 데이터의 고음 부족이다. ✅
2. **48k가 고음을 해결했다는 1차 근거는 없다.** 공식 대조 실험은 없고, 커뮤니티에는 오히려 "40k가 48k보다 낫다"는 보고가 있다. 기존 48k 재학습본이 퇴행한 결과와 일치한다. ✅/⚠️
3. **96k는 모델 샘플레이트로는 공식·Applio 모두 미지원.** 검색되는 96k는 *실시간 오디오 입출력 장치* 설정이지 모델 sr이 아니다. 강제 구현은 G/D pretrained·config·보코더 전부 처음부터 재학습 필요 → 비용 대비 이득 없음. ✅/🔶
4. **44.1k는 RVC v2 공식 미지원**(요청 이슈만 존재). Applio CLI는 44100을 받지만 전용 config/pretrained가 없다. ✅
5. **32k는 지연·VRAM엔 유리하지만 고역 해상도(mel 80)를 잃는다.** 저지연 실시간/저음 보컬용. 메구밍 고음에는 불리. ✅/🔶
6. **권장: 40k 유지 + F0 측 수정.** 추론 단계 고음 보정(Applio 3.7.x `rmvpe_high_register`)으로 먼저 확인 → 근본 해결은 고음 데이터 포함 + `f0_max` 상향 + 보정 라벨로 **처음부터** 재학습. sr 변경 시 나머지 프로그램(rtvc/ONNX/F0 추정기)을 맞추는 것보다 훨씬 저렴하고 효과적이다.

---

## 1. 조사 방법

- websearch는 HTTP 402로 전면 실패 → GitHub HTML/raw, 공식 docs, 저장소를 로컬 clone(`Z:\opencode\rvc-src` @ `81eed5e`, `Z:\opencode\applio-src` @ `445b0f6`)해 1차 소스 직접 대조.
- GitHub REST API는 IP rate limit 403 → HTML 경유.
- arXiv 2211.05139는 RVC 논문이 아니라 입자물리 논문으로 확인 → 폐기. RVC는 공식 저장소/wiki/이슈가 사실상 1차 근거.

---

## 2. 공식 지원 샘플레이트와 40k가 디폴트가 된 이유

| 항목 | RVC 공식 | Applio 3.7.2 |
|---|---|---|
| v2 config 파일 | `configs/v2/32k.json`, `48k.json`만 존재. **40k.json 없음**(404) → 40k는 `train/process_ckpt.py`에 하드코딩 | `rvc/configs/{24000,32000,40000,48000}.json` |
| UI/CLI 선택지 | `sr_dict = {"32k":32000,"40k":40000,"48k":48000}` / `choices=["32k","40k","48k"]`, Gradio 기본값 `"48k"` (이슈 #2321 인용) | CLI `click.Choice(["32000","40000","44100","48000"])` (`core.py:1020`) |
| 44.1k | ❌ 미지원 (추가 요청 이슈 #2321만) | CLI에서 받지만 전용 config/pretrained 없음 |
| 96k | ❌ | ❌ (단, 실시간 장치 sr 선택지에 96000 존재 — 모델 sr 아님) |
| G/D pretrained | `f0G40k/f0D40k`가 **기본**, 32k/48k 별도 | `f0G/D24k`(RefineGAN), 32k, 40k, 48k |

**왜 40k가 사실상 표준인가 (✅)**
- 공식 위키 학습 절차의 기본 pretrained가 `pretrained/f0G40k.pth`, `f0D40k.pth`다. 즉 40k가 아니면 G/D를 따로 준비해야 한다.
- Applio 공식 문서: *"Sampling Rate: Match the architecture and G/D pretrainings. Desktop exposes 32, 40, 44.1, and 48 kHz where supported; not every combination supports all four."*
- Applio pretrained 문서: *"A 48 kHz pretrained pair cannot simply be selected for a 40 kHz experiment."*
- 개발자 RVC-Boss 답변(이슈 #514): 32k를 잠시 없앤 이유는 *"I find a better config for 32k and 48k, and the quality of v1 32k is not very good"* → 0618 버전에서 v2-32k/48k 추가. 즉 **sr 자체보다 config/pretrained 성숙도가 품질을 좌우**한다는 공식 인정.
- RVC FAQ Q18: *"Do not change the sampling rate and then continue training. If it is necessary to change, the exp name should be changed and the model will be trained from scratch."* → sr 변경은 이어 학습 불가.

**config 스냅샷 (✅ 실제 파일)**

| | 24k | 32k | 40k | 48k |
|---|---|---|---|---|
| filter_length | 1024 | 1024 | 2048 | 2048 |
| hop_length | 240 | 320 | 400 | 480 |
| n_mel_channels | 80 | 80 | 125 | 128 |
| segment_size | 8640 | 12800 | 12800 | 17280 |
| upsample_rates | [10,6,2,2] | [10,8,2,2] | [10,10,2,2] | [12,10,2,2] |
| upsample_kernel | [20,12,4,4] | [20,16,4,4] | [16,16,4,4] | [24,20,4,4] |

upsample 곱은 각각 240/320/400/480 = hop_length와 일치한다. **sr만 바꾸면 feature 길이가 어긋나 tensor 크기 에러가 난다**(FAQ Q18의 24 vs 16 계열). ⚠️ RVC 공식 `process_ckpt.py`의 export용 48k config는 `[10,6,2,2,2]` 5단계로 `configs/v2/48k.json`의 `[12,10,2,2]`와 다르다 → **config 출처를 섞지 말 것.**

---

## 3. 48k가 고음에 유리한가 / 불리한가 — 양쪽 보고

### 48k 쪽 근거
- 이론적으로 mel 128(40k는 125), 더 넓은 upsample kernel([24,20,...]), 24kHz Nyquist → 고역 표현 여유는 존재. ✅(config 사실) / 🔶(음질 귀결은 추론)
- 공식 저장소가 48k config와 `f0G48k/f0D48k`를 실제로 배포한다 = 지원되는 선택지다. ✅

### 40k 쪽 / 48k 문제 보고
| 근거 | 내용 | 신뢰도 |
|---|---|---|
| [이슈 #514](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/issues/514) | 질문자: *"Considering 40khz sounds better than 48khz, is this because upsampling introduces duplicate data… makes the output voice sound 'more robotic'… Or is it just harder for machine learning to replicate higher frequencies without noise, even if you give it 'real' 48khz?"* / *"I wonder if 44khz training would be better, but if 40khz was chosen because it helps outputs sound cleaner without losing much precision."* 개발자는 sr 비교 실측 대신 32k config 개선 이야기만 함 | ⚠️ 개인 관찰, 반박 없음 |
| [이슈 #2321](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/issues/2321) | 48k+24bit 조합에 문제가 많고 40k/44.1k 워크플로를 선호한다는 댓글(개인 경험) | ⚠️ |
| [이슈 #2490](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/issues/2490) | `mute48k.wav` 경로 에러 등 48k 특정 버그 보고 | ⚠️ |
| 사용자 실측 (2026-11-24) | `Megumin_e600_s5400`(48k, 600ep/5400step)은 **고음만 교정되고 나머지 퇴행** → 폐기 | ✅ 이 환경 실측 |
| Applio 공식 문서 | *"Preprocessing resamples recordings to the training rate… **Resampling cannot create missing high-frequency detail.**"* | ✅ |

**공식 대조 실험 없음 (✅).** RVC wiki 「对照实验·实验记录」의 대조 항목은 FAISS `nprobe`/top8 가중 혼합(고주파 자극·치찰음 완화)과 backbone C768L12(호흡·치아 전류음 개선) 위주이고, **샘플레이트 대조 실험은 없다.** 따라서 "48k가 고음을 고쳤다"는 근거도, "48k가 반드시 나쁘다"는 근거도 1차 소스로는 없다. 다만 현재 증거는 **40k 유지 쪽으로 기운다.**

---

## 4. 병목 진단: Nyquist(20k/24k) vs F0(1kHz) — 여기가 핵심

### 4-1. F0 자체는 sr 병목이 아니다 🔶(단순 계산)
- 40k Nyquist 20kHz / 48k 24kHz / 96k 48kHz.
- 목표 F0 892~1061Hz는 Nyquist의 5% 미만. 96k로 올려도 F0 표현엔 이득 없음.
- 오히려 16k 분석 경로가 별개다. ✅ Applio architecture 문서: *"The file path loads audio at 16 kHz for analysis… this is separate from the model's synthesis rate."* 소스코드도 `SAMPLE_RATE_16K = 16000`, HuBERT/ContentVec feature는 16k 오디오에서 뽑는다. **합성 sr을 올려도 content feature 해상도는 그대로.**

### 4-2. 실제 병목 3가지 ✅

**(a) `f0_max = 1100` 하드코딩**
- RVC: `infer/vc/pipeline.py:75`, `train/dataset/extract_f0.py:62`
- Applio: `rvc/train/extract/extract.py:43`, `rvc/infer/pipeline.py:196`
- CREPE도 50~1100Hz 범위로 호출된다. 1061Hz는 상한에서 **39Hz**밖에 안 남는다.

**(b) coarse F0 라벨 256칸 포화** — 실제 코드 계산 결과:

```
f0_mel = 1127*ln(1+f/700)
label  = (f0_mel - mel(50)) * 254 / (mel(1100) - mel(50)) + 1 , clamp 1..255
```

| F0 | 700Hz | 892Hz | 1046.5Hz(C6) | **1061Hz** | 1100Hz | 1250Hz |
|---|---|---|---|---|---|---|
| 라벨 | 182 | 219 | 246 | **249** | 255(clamp) | 255(clamp) |

→ 메구밍 목표 구간은 **라벨 219~249**, 상한까지 6칸뿐. 1100Hz 초과는 전부 255로 뭉개져 **고음 구분 불가**. 이 맵은 sr과 무관하므로 96k로 바꿔도 달라지지 않는다. ✅

**(c) 학습 데이터 분포** (pthmod 실측, `megumin_clean` 700s)
- F0 p95=522Hz, p99=571Hz, max=1041.7Hz. 목표 892~1061Hz는 꼬리/미달 구간.
- 리샘플링은 없는 정보를 만들지 못하므로(Applio 문서) 48k/96k로 바꿔도 이 데이터 한계는 유지.

### 4-3. 결정적 발견: Applio 3.7.x의 고음 보정 기능 ✅

`rvc/lib/predictors/f0.py` + `tabs/settings/sections/rmvpe_high_register.py` + `assets/config_template.json`에서 확인:

- RMVPE는 **약 1040Hz 초과에서 f/2 또는 f/3을 자신 있게 출력**하는 옥타브 오류를 낸다(주석: *"vocal pitch corpora tops out near C6, so for higher notes the salience net confidently reports f/2 or f/3 instead"*). → 메구밍 1046.5Hz(C6)/1061Hz가 정확히 이 구간.
- 해결: 옥타브 다운 리샘플 오디오로 **2차 RMVPE 패스**를 돌려 옥타브 클래스만 교정.
  - `true_pitch`: 실제 피치를 기록, `f0_ceil`에서 cap(기본 1250Hz). 주석: *"models trained on stock rmvpe labels cannot synthesize above that and collapse"* → **이 모드는 보정 라벨로 학습한 모델용**.
  - `fold`: 반 피치 드라이브로 호환 → **기존 모델(미보정 라벨 학습)에 추론만 적용할 때 안전**.
- 설정: `assets/config.json`의 `rmvpe_high_register = {enabled, mode, f0_ceil}`. UI 경로 **Settings → RMVPE high-register correction**, `f0_ceil` 조정 범위 **1000~2000Hz**.
- ⚠️ 현재 이 환경은 Applio **3.2.9** + CREPE 기반이므로 이 기능이 없다. 3.7.x로 올리거나 동일 로직을 이식해야 한다. **RMVPE 전용**이므로 CREPE를 쓰면 적용 불가 — 추론 추정기를 RMVPE로 바꾸는 것이 선행 조건.

---

## 5. 96k는 가능한가

| 질문 | 답 | 근거 |
|---|---|---|
| 공식/Applio가 96000을 모델 sr로 지원? | ❌ | RVC `sr_dict` 32/40/48, Applio config 24/32/40/48, CLI Choice 최대 48000 ✅ |
| 인터넷에서 보이는 96k는? | 실시간 오디오 **장치** 샘플레이트 (`tabs/settings/sections/realtime_audio.py:75`: 44100/48000/88200/96000/176400/192000). 모델 sr과 무관 ✅ |
| config만 바꾸면? | ❌ upsample 곱·hop·n_mel·filter_length·segment_size가 전부 연동. 예: 96k는 product 960/hop 960, filter 4096, mel ~256 level 필요 🔶 |
| pretrained는? | `f0G96k/f0D96k` 없음. G/D를 처음부터 재학습해야 함 ✅ |
| 3060 12GB에서? | 연산·메모리 수 배 증가, batch 축소 필요. 이론상 불가 아님 🔶 |
| 음질 이득? | 목표 1kHz대 F0에는 없음. 리샘플링이 고역을 창조하지 못함 ✅ |

**결론: 96k 전환은 "나머지 프로그램을 다 맞추겠다"는 의지로도 해결되지 않는다.** pretrained가 없어서 학습 파이프라인 전체를 새로 만들어야 하고, 만들어도 병목(F0 cap/라벨/데이터)은 그대로다.

---

## 6. 32k가 유리한 케이스 / 불리한 케이스

- ✅ 유리: hop 320, filter 1024, mel 80, segment 12800 → 40k 대비 연산·메모리 약 20~36% 절감 🔶. 실시간 저지연 모니터링, VRAM 부족, 고역이 중요하지 않은 저음/거친 보컬. 개발자도 v2용 config를 개선해 32k를 복귀시킴(이슈 #514).
- ✅ 불리: mel 80(40k 125)으로 고역 밴드 수 감소, Nyquist 16kHz. **메구밍 휘슬/고음 목적에는 역방향.**
- ⚠️ 과거 v1 32k 품질이 나빴다는 개발자 코멘트는 v1 기준이며 v2는 개선됨.

## 7. 44.1k

- RVC v2 공식 미지원. 추가 요청이 [이슈 #2321](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/issues/2321)에 있음.
- Applio CLI는 `44100`을 받지만 전용 config/pretrained가 없어 48k config를 그대로 쓰면 upsample 곱(480) ≠ hop(441) 불일치. ⚠️ 커뮤니티 일부는 44.1k 워크플로 선호라고 하나 1차 근거 없음.

---

## 8. 메구밍 고음·감정 목적 최종 권장안

| 단계 | 조치 | 기대 효과 | 비용 |
|---|---|---|---|
| 0 | **`meguminV2d_e420`(40k) 유지.** 48k/96k 전환 중단 | 퇴행 재발 방지 | 0 |
| 1 | 추론 F0 보정 시도: Applio 3.7.x `rmvpe_high_register` **`mode=fold`, `f0_ceil=1100~1250`**, 추정기 RMVPE. 현재 3.2.9 → 업그레이드 필요 | 1040Hz 초과 옥타브 오류 교정, 재학습 없이 고음 확인 | 낮음 |
| 2 | 효과 있으면 근본 해결: 892~1100Hz 구간이 충분한 데이터로 **`f0_max` 상향 + 보정 라벨 `true_pitch`로 처음부터 재학습**(40k 유지, `f0G40k/f0D40k` 사용) | 라벨 249 포화 해소 | 중간(~수십 분) |
| 3 | 감정 표현은 별도 문제. RVC에 감정 라벨 입력 없음 — 원본 F0/에너지/리듬이 운반. sr 변경으로 개선 불가 | 기대 없음 | — |
| 4 | 그래도 48k를 시도한다면 FAQ Q18 준수: **새 exp + G/D 48k + config 전체 + rtvc ONNX 재내보내기 + F0 추정기 재설정**. 고음은 여전히 별도 수정 필요 | 낮음 | 높음 |

**한 문장 결론:** 샘플레이트를 바꾸는 대신 **F0 상한(1100Hz)과 256칸 라벨, 그리고 1kHz대 학습 데이터**를 고쳐야 한다. 40k는 그대로 두면 된다.

---

## 9. 근거 URL / 소스 목록

### 공식 문서·소스 (✅)
- https://raw.githubusercontent.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/main/configs/v2/48k.json
- https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/tree/main/configs/v2 (32k/48k만 존재 확인, 40k.json 404)
- https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/wiki/Instructions-and-tips-for-RVC-training (기본 pretrained f0G40k/f0D40k, 16k HuBERT)
- https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/wiki/FAQ-(Frequently-Asked-Questions) (Q10, Q11, **Q18 sr 변경 시 처음부터 재학습**)
- https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/wiki/%E5%AF%B9%E7%85%A7%E5%AE%9E%E9%AA%8C%C2%B7%E5%AE%9E%E9%AA%8C%E8%AE%B0%E5%BD%95 (공식 대조 실험에 sr 항목 없음)
- https://docs.applio.org/getting-started/training/ (리샘플링은 없는 고역을 만들지 못함, sr은 architecture/G-D와 매칭)
- https://docs.applio.org/reference/architecture/ (16k 분석 경로, 추론 sr 목록, RMVPE/FCPE/CREPE/Swift)
- https://docs.applio.org/getting-started/pretrained/ (48k pretrained를 40k에 쓸 수 없음)
- https://docs.applio.org/ (유지보수 모드 안내)
- 로컬 clone: `Z:\opencode\rvc-src` @ `81eed5e` (`infer/vc/pipeline.py`, `train/dataset/extract_f0.py`, `webui.py:279`, `train/process_ckpt.py`)
- 로컬 clone: `Z:\opencode\applio-src` @ `445b0f6` (`rvc/configs/*.json`, `core.py:1020`, `rvc/lib/predictors/f0.py`, `tabs/settings/sections/rmvpe_high_register.py`, `assets/config_template.json`)

### 이슈·커뮤니티 (⚠️)
- https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/issues/514 — 40k vs 48k 품질 질문, 개발자 답변
- https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/issues/1565 — 왜 40k/48k인가, 32/40/48 실존 확인
- https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/issues/2321 — 44.1k 지원 요청, `sr_dict`/UI 기본값 코드
- https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/issues/2490 — mute48k.wav 경로 에러
- https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/issues/2689 — 좋은 데이터에도 로보틱 아웃풋
- https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/issues/119 — S-letter 메탈릭 노이즈
- Reddit 검색은 403 차단 → 미수집.

### 계산·추론 (🔶)
- coarse F0 라벨 매핑_table은 위 소스코드 수식에 실제 값 대입한 결과(검증 가능).
- 32k 절감률, 96k config 스케일업은 아키텍처 비율 기반 추정.
