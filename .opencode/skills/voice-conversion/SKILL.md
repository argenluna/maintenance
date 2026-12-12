---
name: voice-conversion
description: RVC(Applio)로 보컬 음성 변환/음색 교체할 때. 음색 기반 +6 기본값(모델 내 소년 톤 기준점, 절대 높이 기준 없음, 원곡 화음 관계 유지), 원음·화음·반주·듀엣 불협화음 조정, 화음 조정 규칙 포함. "음성 변환", "보컬 커버", "RVC", "메구밍 보이스", "목소리 갈아끼우기", "index_rate", "protect", "f0 method", "불협화음", "음색 기반 +6", "소년 톤 기준점", "절대 높이 기준 없음", "원곡과 조화 유지", "화음 조정" 관련 요청에 로드. 하루하루 bam 세션(2026-10~)에서 검증된 실제 파라미터와 in-process 호출 코드 포함.
metadata:
  opencode/slash: "true"
---

# 음성 변환 (RVC) — 검증된 표준 파라미터

2026-10-18~20 세션에서 yeon/ily/ziae/holssi 4곡에 사용해 확정한 설정. **subprocess가 아니라 in-process 호출**이 표준.

## ⭐ 공용 피치 규칙 (2026-11-30 사용자 확정 — 파라미터표보다 우선)

별도의 주문이 없으면 **음색(화자 클러스터) 기준으로 +6을 기본값으로 잡되, 원음·화음·반주·듀엣과
불협화음이 생기면 그 부분만 조정**한다. (2026-11-29의 단순 "남자 +6 / 여자 0" 규칙을 대체)
- ⭐ **+6의 의미(2026-11-30 3차 보강)**: 사용자 원문 "내가 +6이라고 한 건 그게 이 모델에서
  가장 소년 같은 목소리 높이라서 말한거고. 높이에 대한 절대적인 기준은 없는 걸로 해도 돼".
  +6은 메구밍 모델 내 **소년 톤 기준점**일 뿐 **절대 높이 기준이 아니며**, **원곡 화음 관계 유지**를 기준으로
  반음은 +6에서 자유롭게 벗어날 수 있다(근거 없는 전 레인 일괄 이동 금지는 유지).
- RVC 파라미터표의 `pitch=0`은 음색 변환 기준값이며, 남자 레인 이동은 RVC `pitch`가 아니라
  변환 전 `rvc_ready.wav`의 구간 이동(`gender_pitch_rules.shift_segments`, formant preserved,
  PID 임시파일)으로 처리한다. `gpu_fix_queue` 의존은 제거됐다.
- **전 레인 일괄 +6 금지**, 여자 레인 기본 `pitch=0`, `key_shift=0` 기본은 그대로다.
- 성별(음색) 구분은 파일명/순서가 아니라 오디오 내용(ECAPA 화자 클러스터 + 클러스터별 pyin f0, 낮은 쪽=남자)으로 한다.
- 조정: `apply_default_lane_pitch(..., dissonance_context={...})`가 출처별 f0/음표와의
  불협화음을 검사해 해당 레인만 반음을 조정하고 `adjustments`에 근거를 남긴다.
  인자를 생략하면 종전 동작(음색 기준 남자 레인만 +6).
- 공용 구현/판정: `I:\code\haruharu\unmixer\gender_pitch_rules.py`,
  절차는 `music-mixing/SKILL.md`, 날짜·수치·근거는 `music-mixing/음악-믹싱.md` 상단.
- 사용자가 "그대로 / `pitch=0`"을 명시하면 사용자 주문이 기본값보다 우선한다.

## in-process RVC 호출 (이 코드가 정본 · 2026-11-07 재검증)

**⚠️ 실행 환경 (이걸 틀리면 바로 죽는다)**
- `C:\Program Files\Python310\python.exe` ❌ (`No module named 'noisereduce'`)
- **`D:\ApplioV3.2.9\env\python.exe`** ✅ + **작업 디렉터리 `D:\ApplioV3.2.9`** (아니면 `48000.json` 못 찾음)
- 현재 설치본(Applio 3.2.9)에는 `pipeline_audio`가 **없고** `convert_audio()` API를 씀. `c.vc`도 `get_vc()` 전엔 `None`

```python
# -*- coding: utf-8 -*-
import sys
sys.stdout.reconfigure(encoding='utf-8')
sys.path.insert(0, r"D:\ApplioV3.2.9")
import soundfile as sf, numpy as np
from rvc.infer.infer import VoiceConverter

PTH = r"D:\ApplioV3.2.9\rvc\models\pretraineds\custom\meguminV2d_e420.pth"
IDX = r"C:\Users\dal04\AppData\Roaming\Replay\com.replay.Replay\models\meguminv2d_e420\added_IVF3146_Flat_nprobe_1_v2.index"

c = VoiceConverter()
c.get_vc(PTH, 0)        # ★ 모델 로드 먼저 (이때 vc 파이프라인 생성)
c.vc.f0_max = 1100      # 저역 보컬 옥타브 방지용 (B/반주 트랙에만 2200)
c.convert_audio(inp, tmp, PTH, IDX,
                pitch=0, f0_method="crepe", index_rate=0.3, volume_envelope=1,
                protect=0.33, hop_length=160, embedder_model="contentvec",
                export_format="WAV", f0_file=None)

# ★ 출력은 40 kHz 모노 (meguminV2d tgt_sr=40000). 44.1k로 반드시 리샘플
y, sr = sf.read(tmp, always_2d=True)
if sr != 44100:                      # soxr_hq 리샘플
    from scipy.signal import resample_poly; from math import gcd
    g = gcd(sr, 44100); y = resample_poly(y, 44100//g, sr//g, axis=0)
sf.write(out, y.astype('f4'), 44100, subtype="PCM_24")
```
- `sf.write(out, audio, 44100)`로 40k 오디오에 44.1k 라벨을 붙이면 **+1.69반음/10% 빨라짐** → 이게 예전 기록의 "RVC 실측 음정 = 명목 ×1.10"의 정체. 리샘플하면 원본 대비 **median 0.00반음**

## 확정 파라미터표

| 파라미터 | 기본값 | 의미/검증 결과 |
|----------|--------|----------------|
| `pitch` | **0** | 원곡 키 유지. 음색만 변환. transpose 쓰면 반주와 키 불일치 |
| `index_rate` | **0.3** | 0=음색 완전자유 / 1=원곡 음색 과잉. 발음 문제 시 0.0 비교(프로텍트 0.50 병행) |
| `protect` | **0.33** | 자음 보호. 발음 튀면 0.50으로 A/B |
| `f0_method` | **crepe** | 저역(0~350Hz)에서 rmvpe 대비 ≤1반음 적중 95.7% vs 83.9% — crepe 압도 |
| `f0_max` | **미강제(`None`)** | 2026-12-01 기본 제거(`--f0-max 0`). 양수 지정 시에만 `c.vc.f0_max` + `f0_mel_max` 함께 설정 |
| `hop_length` | 160 | 고정 |
| `volume_envelope` | 1 | 고정 |
| `embedder_model` | contentvec | 고정 |
| `silence_gate` | **True** | 원 레인 0.05초 프레임 RMS 기준 무음 환각 차단. 2026-12-01 보정: 조용한 레인 절단(Baby Baby voice_3 67% 무음)을 막기 위해 `eff_floor = min(orig_rms_floor, max(p80 * 0.08, 1e-4))` 상대 바닥 + `gate_hysteresis=True` + 15ms 램프 적용 |
| `orig_rms_floor` | **0.003 (상한)** | 상대 바닥 상한. 큰 레인(p80>0.038)은 0.003 유지, 조용한 레인은 p80×8%로 자동 하향 |
| `preserve_part_ratio` | **True** | 변환 후 레인 RMS를 원 레인 대비 `max_ratio_drift` 안으로 복원. `preserve_active_floor`(기본 0.006)도 조용한 레인에서 `min(0.006, max(5e-4, p75*0.35))` 상대 보정(gate floor와 독립 유지) |
| `max_ratio_drift` | **1.3** | 사례집 tune 값. `target=clip(conv_rms, orig_rms/1.3, orig_rms*1.3)` |

> ⚠️ 위 4개는 `handoff.py`가 `rvc_*.json`에 넘기고 `mixing_toolkit/rvc_convert.py::post_level()`이 적용한다.
> `bus_pipeline_det.py`는 `rvc_ready` 생성 직후 `gender_pitch_rules.py`를 자동 호출해 혼성 곡의 남자 레인만 +6(불협화음 조정 포함)을 적용하고, 여성 솔로·남성 솔로곡은 자동 스킵한다(`--no-gender-pitch`로 비활성화 가능).
> 자세한 실측·파일 위치는 `음성-변환.md` 2026-11-27 / 2026-12-01 항목.

## 변환 소스 선택 (중요)

- **분리 M/B 각각 변환이 표준** — holssi QA: 분리 v12 = |차|≤1반음 **97.7%** / 옥타브 1.0% vs 합쳐변환 상회 실패
- 소스는 2단계 분리(`sep_gpu.py`) 산출물: `sep\step1\(vocals)_...wav`(리드) / `step2\(...)` 사용
- 원곡 보컬 ≈ **0.745×(M+B)** (lstsq 설명률 98.2%) → 최종 믹스는 `0.745*(conv_M+conv_B)`

## 파일명 태그 규칙 (변환본 추적)

```python
tag = "%d_i%03d_p%02d_%s" % (int(f0max), int(round(index_rate*100)), int(round(protect*100)), f0m)
# 예: conv_M_1100_i030_p33_crepe.wav  → f0max1100, index 0.30, protect 0.33, crepe
```

## 파라미터 실패/성공 기록 (로그 근거)

- holssi v12 (i030_p33_crepe, 분리): QA 97.7% → **최종 채택 계열**
- holssi v13 (합쳐변환+rmvpe): 하회 → 기각
- ziae i00_pr50 (index 0.0, protect 0.50): 발음 교체 후보로 A/B 했음 (`pron_ab.log`)
- f0 파일 주입: `f0_file`에 "time,f0" 텍스트 (`%.3f,%.3f`, 10ms 격자) → 옥타브 교정 f0로 재변환

## 실시간 변환기 (rtvc) — 전체문맥 + 단일 CUDA Graph (기본 `fused`, 2026-11-25)

실시간(마이크→가상케이블) 변환이 필요하면 `I:\code\rtvc\` 를 쓴다. VCClient 는 출력 큐가 무제한이라 3초 지연이 고착되므로 쓰지 않는다.

```powershell
I:\code\rtvc\run_gui.bat                              # 바탕화면 바로가기 — config.json 기본 preset=fused
I:\code\rtvc\run.bat --preset fused                   # past800+hop40+future400, 추론 med 20ms, 지연 ~486ms
I:\code\rtvc\run.bat --preset fused_fast              # future200 → 지연 ~286ms (MCD 1.2dB 트레이드오프)
python live_test.py 12 --preset fused --force
python app.py --preset fused --bench record_final_input.wav
python app.py --preset fused_realtime --exclusive-out --bench record_final_input.wav  # 체감 ≈196ms
python app.py --preset fused_fast --bench-fast --no-declick --bench in.wav --out-wav out.wav  # A/B용
```

- **기본은 `fused`** (`fused_stream_engine.py`): 전체문맥(과거800+홉40+미래400) 연산을 **단일 CUDA Graph** 로 캡처.
  eager StreamEngine 의 추론 med 60ms/p95 96ms → **med 20ms/p95 22ms**, 파형 동일(corr 0.99998).
  벤치 지연 542→486ms, under 0, 1.00x realtime. hop 은 ContentVec 프레임(20ms) 정수배만 허용 → 40ms.
- **배치/훼이즈드에서 지연 = future + hop + 출력버퍼 + 추론 + 장치버퍼**. past 는 이미 지난 오디오라 지연에 안 들어간다.
  `fused` ~486ms / `fused_fast` ~286ms / `fused_realtime`(hop20/future100/out20) **~146ms** /
  `fused_min`(future50) **~96ms**. 음질은 future400 > 200 > 100 > 50 순(MCD 0/1.21/1.45/1.71dB).
- **VB-CABLE 왕복은 별도**: 공유 102~111ms → WASAPI exclusive 48~52ms (`--exclusive-out`, 출력만).
  2026-11-29 재측정(디클릭 ON, drops 0): 앱추정 `fused_realtime` 147ms / `fused_min` 97ms.
  체감은 realtime+exclusive ≈**197ms**, min+exclusive ≈**147ms**.
  음질 우선=realtime+exclusive, 150ms 하한 준수=min+exclusive(SPK 0.30~0.32로 같은화자권).
- **3기준(대화 레이턴시/발음·억양/음질) 동시 충족 최적 = `fused_min` + `--exclusive-out` + declick ON**
  (체감 147ms, F0 corr 0.971~0.979, SPK 0.300~0.324, drops 0). `future20`(117ms)은
  tilt_corr 0.650으로 억양 왜곡·SPK 여유 얇음 → 탈락. `fused_realtime`(197ms)는 150ms 초과.
  VB-CABLE 블록 64/128/256/512/1024 = 52.67/51.06/54.35/59.62/72.25ms → 128이 최적, 조정 여지 없음.
  ⚠️ 하한 실측(2026-11-29): `future=0`은 무음 출력, 최소 20ms(ContentVec 1프레임).
  `future20`은 앱 66ms+케이블 51ms≈117ms(SPK 0.269~0.274), `target_out` 20→5ms는
  지연 개선 없음(출력버퍼가 병목 아님). 지연 0은 구조상 불가.
- **`declick`은 2026-11-29부터 기본 ON** (`app.py`/`config.json`/GUI). 타건 임펄스를
  RVC 입력에서 20ms 프레임·crest≥5로 찾아 16ms 봉합 → 클릭 45~63% 감소,
  hf/mid −6~16%. ECAPA 메구밍 유사도는 오히려 +0.02~+0.04 상승, F0 상관 0.971.
  `fused` 경로에서는 declick ON이면 `kb_mode`가 무시된다. A/B는 `--no-declick`.
  저지연일수록 효과가 커서 `fused_min`은 SPK 0.2201(경계)→0.3006/0.3243로
  같은화자권 복귀. 청취 세트 `_ab_listen5_final/`.
- ⚠️ RVC flow noise로 동일 설정 반복 실행도 파형 상관 ≈ 0 → 단일 파형/MCD로 판정 금지.
  클릭 수·hf/mid·SPK를 2회 이상 반복 측정할 것. `--bench-fast`는 지연 수치 무의미.
- 화자유사도 판정은 절대값 금지 — 메구밍 학습 WAV 자체가 p10 0.014~p90 0.600.
  같은화자 하한(leave-one-out p10)=0.233. `spk_calibrate.py`로 캘리브레이션 후 비교.
  F0는 반드시 FCPE(`f0_check.py`)로 측정 — YIN은 애니 고음에서 옥타브 오검출.
- 구 `clear`(그래프 모드 hop20/look10)는 여전히 선택 가능하지만 **기본 아님**. 한국어 자음은 전체문맥 경로가 더 정확.
- ⚠️ **`extreme`(hop15) 사용 금지**: 추론 11.9ms vs hop 15ms 여유 ~3ms → 백로그/드롭 누적, "시작하다 끊김" 재현. GUI 에 비권장 경고 표기.
- ⚠️ **실시간 스레드에서 GPU 동기화 금지**: 예전 `keepalive()` 의 `.item()` 이 55~80ms CPU 블록 → 언더런 폭증. `replay()` 만 큐에 넣고 동기화 없음(2026-11-18 수정, 언더런 58→24/15s).
- ⚠️ **`WdmSyncIoctl GLE=0x492` = COM 초기화 누락 (2026-11-18 확정)**: 같은 장치도 메인 스레드에선 성공, **워커 스레드에선 무조건 실패**. WASAPI(PortAudio)는 스트림 여는 스레드에 COM 초기화 필요 → `app.py::start()` 시작에 `ctypes.windll.ole32.CoInitializeEx(None, 0x2)` (STA), `stop()` 에서 `_com_owned` 플래그로 `CoUninitialize()` (메인 스레드 S_FALSE 는 해제 안 함). (초기 "pin 점유" 오진 폐기.) `app.py::_open_streams()` 는 실패 시 `close()` + 0.8초×3 재시도(방어용), GUI finally 도 `r.stop()` + `_set_running_ui(False)`. **COinit 없인 GUI 에서 시작 100% 실패**하므로 절대 제거 금지.
- ⚠️ **`app.py::start()` 는 블록형**(`while self.running` 루프)이라 테스트 땐 타이머로 `r.running=False` 설정할 것(안 하면 리턴 안 함).
- ★ **noise 는 "매 holistic 랜덤"도, "완전 고정"도 아닌 슬라이딩 (2026-11-19 최종)**:
  - 매 hop `noise.normal_()` → 같은 음소가 매번 다른 파형 → 발음 뭉개짐(§초기 증상).
  - 완전 고정 → 같은 오디오가 윈도우 내 다른 위치로 밀릴 때 다른 noise 가 곱해져
    크로스페이드 불일치 → **울림/지지직/금속음**.
  - 정답: 절대 시간 축의 긴 noise 시퀀스(`noise_long` 65536fr)를 두고 hop 마다
    `nfhop = round(T1*hop_ms/win_ms) = round(38*20/400) = 2` 프레임씩 밀어 `g["noise"].copy_()`.
    hop 20ms(정수 프레임)라 겹치는 구간이 동일 noise 공유. A/B 측정 경계점프/내부점프
    비율 **고정 1.09 → 슬라이딩 0.74**. 그래프는 고정 주소 버퍼 참조라 copy_ 만으로 갱신.
  - index/protect 를 바꿔도 안 고쳐지면 파이프라인(noise/framing/gate)을 의심. 음질 검증값
    index 0.3 / protect 0.33 (protect 1.0 은 자음보호 꺼짐이라 오히려 뭉개짐 가속).
  - ❌ **f0 median 스무딩은 오히려 음정을 계단처럼 만들어 기계음 유발 → 제거됨**. (한때 넣었다가 되돌림)
  - ★ **게이트 판정 창이 임계값보다 중요 (측정)**: 400ms 전체 RMS 로 판정하면 키보드 클릭
    (15ms)을 평균내 **잡음 구간 게이트 100% 개방**, thr -55 로 올려도 95.8%.
    **최근 1홉(20ms) RMS + 2홉 sustain** (`gate_sustain_hops=2`, `gate_db=-50`) 로
    잡음 개방 5.8%, 음성 20ms 내 개방. 행오버 8홉 유지(말끝 보존).
    (sustain 3 은 개방 동일하고 음성만 40ms 지연 → 2 가 유리. -80 이하는 재발 위험)
  - ⚠️ **클리핑은 배제됨**: amp 0.05~0.35, gain 1.15/1.0 모두 clip 0.000%, peak 0.3~0.63.
  - ⚠️ **그래프 캡처도 `@torch.no_grad()` 필수**: 모듈 상단 `torch.set_grad_enabled(False)` 는 스레드 로컬이라 GUI 워커 스레드에선 안 먹는다. 캡처(`prepare()`)·`convert()`·`keepalive()` 에 데코레이터 없으면 미분 연산이 `requires_grad` 텐서를 만들어 `numpy()` 크래시. D2H 는 `.detach().cpu().numpy()`.
  - ★ **hop 은 반드시 ContentVec 프레임 20ms(320smp@16k)의 정수배**: hop 25ms=1.25프레임은 매 홉마다 위상이 0.25fr 밀려 기계음·끊김·파형요동의 근본 원인. `clear` 는 hop 20(정확히 1프레임), `target_out_ms` 도 20. `app.py::__init__` 에 hop→20ms배수, window→hop배수 자동 보정 가드 있음. 이전 "hop 15 실패"도 같은 맥락. **hop 은 지연 노브가 아니라 구조적 제약**.
  - ★ **잡음 증폭의 진짜 원인 (2026-11-19 측정)**: 완전 무음→출력 -63dB(무해)이나 **잡음 -58dB→출력 -27.8dB(+31dB 폭증)**, 깨끗한 sine -30dB는 감쇠. FCPE는 잡음에 유성 0%로 f0 무관 → **HubERT feature가 광대역 잡음을 음성으로 읽어 보코더가 증폭**. 게이트/noise/framing/볼륨으로 안 잡힘. noisereduce는 14.7ms+음성6dB손실로 실시간 부적합. `under N` 로그는 진짜 출력 언더런(끊김).
  - **동시 녹음 진단**: `record_path` 지정 시 `record_input.wav`(마이크 원본 48kHz)도 자동 생성. `python _analyze_record.py [record.wav]` 로 입력 vs 출력 RMS/상관/클리핑 분석 → 입력잡음 vs RVC생성 잡음 판정. **WAV는 [정지]를 눌러야 close/flush — 체크만 해제하면 0바이트.**
  - ★ **최종 잡음/키보드 대응 = 스펙트럼 기울기 게이트 (2026-11-19 확정, DESIGN §6.15)**: 실녹음 측정으로 확인.
    - 고역 아티팩트(3-8k +22dB, 8k+ +32dB) → **출력 로우패스 7500Hz** (둘 다 -16dB).
    - 상시 저역 잡음(100-300Hz -32dB) → **하이패스 150Hz**.
    - 키보드: `gate_db=-47`, `hang=3`, `input_gain=0.35`로 말(-43)/키보드(-51) 간격 8dB.
    - ❌ **FCPE 유성 게이트 금지**: 키보드 임펄스를 유성으로 오인(74% > 말 67%) → `voiced_min=0`.
    - ✅ **`tilt_min_db=+2.0`**: `E(100-300Hz)-E(300-3kHz)`. 말 +13dB 통과, 키보드 -4dB 차단. 최종 키보드 출력 -240dB(완전무음), 말 -18.9dB 유지. 사용자 청취 확인.
    - `engine.py` CUDA graph가 `(audio, voiced)` 튜플 반환, `app.py::step()`이 FFT 6400점(<0.1ms)으로 기울기 계산해 변환 결과 무음 덮어쓰기. `gui.py`에 하이패스/로우패스/유성하한/기울기하한 슬라이더.
    - ⚠️ "RMS로 끊김 0%"는 착시일 수 있음 — `under`/`drop` 로그와 버퍼를 반드시 같이 확인.
  - ★ **말 시작 시 끊김 = keepalive GPU 경쟁 (2026-11-19 확정, DESIGN §6.16)**: 방송/듀얼GPU/램 모두 배제됨(방송은 RX9070, RVC는 RTX3060 분리 / RAM 22GB 여유 / 우선순위 무영향). 추적 로그로 **말 시작 순간에만 under 급증** 확인 → 게이트 닫힌 중 GPU 유휴 후 콜드스타트 + 상시 keepalive replay가 첫 추론과 경쟁.
    - A/B: 상시 200ms under146/drop15 → 40ms under58/drop8 → 완전OFF under36/drop1(시작 스파이크 290ms 1회) → **첫 3초만 under16/drop0/max169ms (최적)**.
    - 구현: `app.py::step()` 에 `hops < 150 and hops%2==0` 일 때만 keepalive. `target_out_ms` 30→40.
    - `gui.py::_log` 가 `_rtvc_trace.log` 에도 즉시 기록 + `_poll` 이 under/drop 증가분 200ms 해상도 기록 (1초 평균은 순간 스파이크를 놓침).
    - ⚠️ non-blocking keepalive도 첫 추론과 GPU 경쟁하면 언더런 유발 — 상시 warm 유지가 항상 좋은 건 아님.
- CPU 단독은 불가(실측: net_g FP32 CPU 275.7ms/400ms 윈도우)
- **출력 = `CABLE Input`(VB-Cable WASAPI 공유), 가상 마이크 = `CABLE Output`** — **Windows 기본 녹음 장치도 `CABLE Output` 으로 설정 완료**(게임 대응, 3역할 모두). 앱 입력은 Titan 직접 지정이라 피드백 없음. 앱 꺼지면 가상 마이크 무음. VAC1(WDM-KS)이 ~12ms 빠르지만 흔들림(med 105/115)이 커 기본 아님. (초기 "WDM-KS 핀 영구 고장" 기록은 **프로브 결함**으로 폐기: sounddevice 는 **WDM-KS 장치를 콜백 없이 열 수 없다** → 콜백을 넘기면 VAC 정상.)
  - 기본 마이크 재설정/되돌리기: `powershell -STA -ExecutionPolicy Bypass -File I:\code\rtvc\_ui_set_exact.ps1 -Wanted "CABLE Output"` (`"Titan Studio Pro"` 로 되돌림), 확인 `_query_default_mic.ps1`. `IPolicyConfig` COM 은 이 PC 에서 미등록(`0x80040154`)이라 `mmsys.cpl` UI 자동화 사용.
- 지연 누적은 **설계상 불가**(in_buf≤25/out_buf≤90/eps±500ppm 상한). 큰 값은 `dev_lat`(WASAPI 44ms/MME 112ms/BT 더 큼) 때문. **지연 워치독** 내장(제어 버퍼 in+out 90ms 3초 지속 시 링버퍼 플러시)

**GUI 조정 창 (2026-11-18)**: `I:\code\rtvc\run_gui.bat` (tkinter, 추가 패키지 불필요) — 장치/음색/음량/게이트/preset/녹음/상태를 창에서 조정. 조정 항목은 **피치(음높이, 반음)** · **마이크 음량**(input_gain) · **출력 음량(상대에게)**(output_gain) · **모니터 음량(내가 듣는 소리)**(monitor_gain) · 게이트. pitch·index·protect·게인은 **실행 중 실시간 반영**(CUDA Graph 상주 텐서 `fill_`; 게인은 콜백이 매번 읽음 → **지연 0ms 추가**), hop/window 는 정지 후 시작 시 반영. **모니터 음량은 '모니터' 장치를 골라야 들린다**(미선택 시 GUI 가 경고 표시, `config.json` `monitor_device` 기본 `null`). 바탕화면 '메구밍 실시간 변환기 (rtvc)' 바로가기가 이 런처를 가리킨다.

상세 A/B 기록과 f0 파일 생성법은 `음성-변환.md` 참고.

## 🔗 체인 위치 (2026-11-24 확정)
```
unmix(분리) → RVC(이 스킬) → effect(자동 이펙트) → mix(합산/음량) → effect-verification(검증)
```
- RVC 변환 직후 **effect 스킬**이 원곡의 이펙트 패턴/파형을 변환본에 전이한다.
- mix 뒤 **effect-verification 스킬**이 과적용/깨짐/음색죽음/보컬묻힘/밋밋함을 검증하고
  문제 시 effect 강도 피드백으로 재조립한다. `I:\code\.opencode\skills\effect-verification\`
  `I:\code\.opencode\skills\effect\` — `python assemble.py <manifest>` 로 전체 체인 실행.
- ⛔ **`megumin_range40k` 계열은 2026-11-26 사용자 결정으로 중단·폐기.** 위 40k/44.1k
  밴드 경고는 참고 이력이며, 새 작업에서는 절대 이 모델을 쓰지 않는다.
  현재 변환 모델은 **`meguminV2d_e420`만**, 오프라인 체인 RVC는
  `pitch=0 / f0_method=crepe / index_rate=0.3 / protect=0.33 / f0_max=1100`.
  (rtvc 실시간 GUI의 pitch 설정은 별개 역사적 설정이며 오프라인 체인에 적용하지 않는다.)
