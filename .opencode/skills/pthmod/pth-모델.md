# pth-모델 상세 기록 (메구밍 RVC)

> ⛔ **2026-11-26 사용자 확정 — 모델 사용 범위**: 변환에는 `meguminV2d_e420`만 쓴다.
> `megumin_range40k` / `megumin_range40k_clean` 계열은 **중단·폐기**되었고 재학습도 종료했다.
> 아래에 남은 range40k 학습·배포·`pitch=4` 기록은 **참고용 이력**이며 현재 파이프라인에서
> 쓰지 않는다. 오프라인 체인의 현재 RVC 값은 `pitch=0 / crepe / i0.30 / p0.33 / f0max1100`.
> (rtvc 실시간 GUI의 과거 pitch=4 설정은 별개 이력으로, 오프라인 체인에 적용하지 않는다.)

> 갱신 규칙: 새 경로·수치·명령·검증 결과가 나오면 이 파일에 덧붙인다. 날짜를 명시할 것.
> 최초 작성 2026-11-24 (subagent 조사). 상세 원본은 이 문서가 기준.
> 2026-11-24 추가: §7 샘플레이트(32/40/44.1/48/96k) 조사. 보고서 원본: 이 폴더 `RVC_samplerate_report_ko.md` (§9 근거 URL 전체).
> 2026-11-24 추가: §11 일본 인터넷 라디오·공식 사이트 조사 (archive.org `konosuba_radio_202602` 22.93h 발견, §9·§10은 유지).

## 0. 2026-11-29 — ANNAv2 모델 사용 (2026-11-26 확정의 예외)

- 사용자 요청: `H:\KARA LUPIN HanRomEng Color Coded Lyrics.mp3`를
  **메구밍과 ANNA로 각각 변환**. 완성본 이름은 메구밍 `LUPIN`,
  ANNA는 뒤에 붙여 `LUPIN ANNA`(사용자 확정).
- 지침 우선순위에 따라 **현재 사용자 요청이 2026-11-26의 "메구밍만 사용"을
  덮는다**. 이 예외는 이번 KARA LUPIN 건에 한정하며 기본값은 여전히 메구밍.
- 실측 `ANNAv2.pth`: `D:\ApplioV3.2.9\rvc\models\pretraineds\custom\ANNAv2.pth`
  (57.6MB). `OrderedDict` 키 `[weight, config, epoch, step, sr, f0, version,
  creation_date, model_hash]`, **sr=48000 / f0=1 / version=v2 / config[-1]=48000**
  (메구밍 `meguminV2d_e420`는 sr=40000). 48k 모델이라 출력 리샘플 경로를
  검증할 것(pthmod 원칙 6: 40k 유지가 기본이나 이번은 사용자 지정 모델).
- 전용 index: `C:\Users\dal04\AppData\Roaming\Replay\com.replay.Replay\models\annav2\anna.index`
  (122.7MB). ⚠️ `meguminv2d_e420\anna.index`, `yepi\anna.index`도 동일 크기로
  존재 — **annav2 폴더의 것만** 물릴 것(원칙 4 화자 오염 방지).
- 코드: `auto_chain.py`에 `--model`/`--index` 옵션 추가(기본 빈값 = 기존 메구밍
  유지), `bus_pipeline_det.py` → `handoff.py`로 그대로 전달.
  `python -m py_compile auto_chain.py` 통과.
- 실행: GPU 3회 연속 유휴 확인 후 두 체인을 순차 등록(메구밍 → ANNA).
  가사는 `_lyrics\LUPIN.txt`(LRCLIB 1503자)를 `LUPIN ANNA.txt`로 복사해
  양쪽 USLT가 동일하게 들어가도록 준비.

## 1. 설치 현황 (2026-11-24 실측)

| 경로 | 정체 | 학습 가능? |
|---|---|---|
| `D:\ApplioV3.2.9\` | Applio 3.2.9 전체 (Gradio `app.py`, `tabs\train\train.py`, `core.py` CLI, `rvc\train\{preprocess,extract,train,process}`) | ✅ 유일한 실제 학습 엔진 |
| `D:\ApplioV3.2.9\env\python.exe` | Python 3.10.16 / torch 2.3.1+cu121 / faiss-cpu 1.7.3 / torchcrepe / transformers 4.44.2 | ✅ |
| `I:\code\haruharu\applio\` | 변환 결과 WAV 9개뿐 (코드/모델 없음) | ❌ |
| `I:\code\haruharu\M2SVC\` | MIDI+가사→SVC 소스. Python3.8 / MuseScore3 / RVC.zip 미설치 | ❌ (설치 필요) |
| `I:\code\haruharu\TIGER\` | 음성 분리/향상 모델 (VC 아님) | ❌ |
| `I:\code\haruharu\{femme_variants,megumin_variants,rvc_variants,orig_femme_variants}\` | 변환 결과 WAV | ❌ |
| `I:\code\rtvc\` | 실시간 VC. `models\megumin_net_g.onnx` 105.5MB + `contentvec.onnx` 360MB | ❌ (재학습 후 ONNX 재내보내기 필요) |
| `D:\VOICE MODEL\`, `C:\Users\dal04\AppData\Roaming\Replay\com.replay.Replay\models\` | .pth/.index 저장고 | — |
| So-VITS / DDSP / diffusion VC | 미설치 (`pip list`에 없음) | ❌ |

GPU: RTX 3060 12GB (nvidia-smi free 11916MiB), 드라이버 621.14. 디스크 D 448GB / I 107GB 여유.

## 2. 모델/인덱스 실측

| 모델 | sr | version | 크기 | 비고 |
|---|---|---|---|---|
| `meguminV2d_e420.pth` (Applio custom + Replay) | 40000 | v2 | 52.67MB | 주력. config 마지막 값 40000 |
| `Megumin_e600_s5400.pth` (`I:\...\kuma6\Megumin\`) | 48000 | v2 | 54.92MB | 자체학습, 600ep/5400step |
| `G_Megumin40k_init.pth` / `G_Megumin48k_init.pth` | — | raw ckpt | 69.7/72MB | **추론 불가**(top key `model`, 560 tensors) |
| `megumin_net_g.onnx` (`I:\code\rtvc\models`) | — | ONNX | 105.5MB | 실시간용 |

인덱스(faiss 실측):
- `added_IVF3146_Flat_nprobe_1_v2.index` → `ntotal=122722`, `d=768`, `nlist=3146` = **약 40.9분(50fps 기준) 원본 학습 코퍼스**. 메구밍 주력 모델의 실제 데이터 규모.
- `added_IVF251_Flat_nprobe_1_Megumin_v2.index` → `ntotal=9824`, `nlist=251` = **약 3.3분**, 자체학습본(205s 데이터)과 대응.
- Replay의 `meguminv2d_e420` 폴더에는 anna/YEPI/kobov2/Rie/IUs 인덱스가 함께 들어 있음 → 잘못 물리면 음색 오염.

⚠️ exported .pth는 `enc_q.*` 103개가 제거된 457 tensors. raw G ckpt는 560 tensors. 따라서 export본을 그대로 `--custom_pretrained` G로 쓰면 `load_state_dict(strict=True)` 실패. 재학습 시 raw init(560)에 export본(457)을 덮어쓰고 `enc_q.*`만 init에서 유지해야 함.

## 3. 학습 데이터 실측

- `D:\ApplioV3.2.9\logs\megumin_clean\`: 700s(11:40), 2.5s×280클립, 40kHz mono, contentvec, `f0`/`f0_voiced`/`extracted`(124×768/클립). 모델 5e/355s, 10e/710s, 15e/1065s 보존.
  - 실제 로그 `I:\code\haruharu\bam\ag\work\train_megumin_only_log.txt`: pitch 추출 14.50s + embedding 13.16s, 71 step/epoch, 29~32s/epoch → 15 epoch 약 7.5분.
  - F0(f0_voiced, Hz) 분포: min 34.6 / p5 100.7 / p50 354.2 / p95 522.2 / p99 571.4 / max 1041.7. 추출 cap `f0_min=50`, `f0_max=1100` → 이 밖은 구조적 미대응.
- `logs\kuma48b_hi\`: 205s, 82클립, 48kHz, 12개 sid 라벨, 106 filelist 줄. `Megumin_e600_s5400.pth` 대응.
- `logs\kuma40_hi` / `kuma48_hi`: 45s, 15 sid 라벨.
- 원본 메구밍 유튜브 커버 MP3가 PC에 일부 존재: BLUE 233.7s, BLUE(Girl band) 237.9s, 사랑하게 될 거야 165.0s, 입춘 248.5s, 별 보러 가자 214.3s, 녹음 6.8s = 고유 약 18.4분. (I:\CRIS_* 백업은 중복)

### ⚠️ 결정적 버그: 문자열 sid는 모두 0으로 붕괴
`rvc\train\data_utils.py::get_sid()`가 `int(sid)`를 수행하고 실패 시 0으로 폴백한다.
실제 filelist sid는 `lead`, `harm`, `verseA`, `whistle1`, `pain42`, `pop190r0` 등 문자열 → 전부 sid=0으로 학습됨. 로그에 `Error converting speaker ID` 4392회 기록.
즉 기존 "12감정/스타일 멀티 모델"은 **sid 슬롯이 실제로 분리되지 않음**. 감정/스타일 분리 학습을 하려면 슬라이스 파일명 접두를 `0_`, `1_`, `2_`... 숫자로 바꿔야 함 (`preparing_files.generate_filelist()`가 파일명 첫 토큰을 sid로 씀). `spk_embed_dim=109` → 최대 109슬롯. 추론은 `core.py infer --sid N` / `c.get_vc(pth, sid)`.

## 3.5 범용 모델 조건 (Applio 노래 변환 + rtvc 실시간 공용, 사용자 요청)

**`.pth` 하나로 양쪽 모두 커버 가능** — `I:\code\rtvc\engine.py:87-97`가 `.pth`를 직접 로드하고
`config[-1]`에서 `tgt_sr`을 자동 읽는다. `export_onnx.py`의 ONNX는 CPU 폴백/벤치용,
실시간은 torch CUDA Graph다.

| 항목 | Applio | rtvc | 조건 |
|---|---|---|---|
| 모델 로드 | `get_vc()` → Synthesizer | `torch.load` → Synthesizer | 동일 `.pth` |
| 샘플레이트 | `config[-1]` | `engine.py:88` config[-1], 40k→48k GPU 리샘플 | **40k 권장** |
| f0 추정 | crepe/rmvpe 자유 | `engine.py:108` **FCPE만** (rmvpe 미구현) | 모델은 `f0=1`이면 무관 |
| ContentVec | 768차원 | `engine.py:34,101` 768 | `enc_p` 입력 768 고정 |
| index | `index_rate` | `engine.py:132-141` GPU FP16 상주 | `d=768` FAISS |

### 상세 호환 조사 (2026-11-24, 코드 실측)
- **f0_max 1100 / FCPE / ContentVec은 모두 16k·Hz 도메인이라 모델 SR과 무관** —
  `pipeline.py:145-148`, `engine.py:210-212`, `fcpe.pt` mel SR=16000 확인.
  따라서 48k로 바꿔도 이 3곳 수정 불필요.
- **Applio 정식 SR = 32/40/48k 뿐**: `rvc\configs\{32000,40000,48000}.json`,
  UI choices(`tabs\train\train.py:327-333,917`), 프리트레인 `f0G/D{32,40,48}k.pth`.
  48k config: hop 480, n_mel 128, upsample `[12,10,2,2]`(곱 480). 48k 모델 실존
  (`ANNAv2.pth`, `Megumin_e600_s5400.pth`).

**48k로 바꾸는 건 "기술적으로 쉽다"는 뜻이다 (음질상 권장 아님!)** — Applio 수정 없음.
rtvc도 `engine.py` 수정 불필요(`config[-1]` 자동 + `out_sr==tgt_sr`이면 GPU 리샘플 생략).
rtvc `config.json`에 `"model_pth": "...48k모델.pth"` 넣고 재시작 → 그래프 자동 재캡처
(로그 `-> 18240smp@48000Hz` 확인). `export_onnx.py:16-17` PTH/OUT은 CPU 폴백용이라 선택.
**⚠️ 하지만 §7 음질 조사 결과 48k는 고음을 고치지 못하고 기존 48k 재학습본은 퇴행했으므로
최종 선택은 40k 유지다. 위 내용은 "만약 바꾼다면 이렇게 하면 된다"는 호환성 참고용.**

**96k 전환 (실험적, Applio 공사 필요)** — 신규 `96000.json`(hop 960, upsample 곱 960),
`config.py:5-9` 등록, `train.py:330,917,925` UI choices, `logs\mute\sliced_audios\mute96000.wav`,
`f0G/D96k.pth`(없음 → custom_pretrained or 스크래치) 필요. rtvc는 `config[-1]=96000`만
들어있으면 코드 수정 없이 로드되나 디코더 출력 2배(추론 ~12~14ms / hop 20ms 예산 거의 소진),
장치가 96k 거부 시 48k 폴백 → 이득 소실. **음질 이득 없으므로 비권장.**

## 3.6 한국어 발음 주입 경로 (조사 2026-11-24)

**RVC는 톤만 바꾸고 발음은 소스가 들고 온다** ([Issue #880](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/issues/880)).
근본 원인은 HuBERT/ContentVec가 **영어 음소 클러스터**로 학습되어 한국어 받침·경음·장단음이
인코더 단계에서 이미 양자화 손실된다는 것. 개발자도 중국어+노래로 ContentVec 재학습 후
"개선됐지만 인상적이진 않다"고 인정([#2148](https://github.com/RVC-Project/Retrieval-based-Voice-Conversion-WebUI/issues/2148)).

| 순위 | 경로 | 발음 | 음색 | 3060 |
|---|---|---|---|---|
| 1 | **MeloTTS(KR) → RVC** | ⭐⭐⭐⭐ | ⭐⭐⭐⭐⭐ | 매우 여유, CPU 실시간 |
| 2 | OpenVoice V2 → RVC | ⭐⭐⭐⭐ | ⭐⭐⭐⭐ | 여유 |
| 3 | CosyVoice 3 0.5B → RVC | ⭐⭐⭐⭐⭐ | ⭐⭐⭐⭐ | 추정 8~10GB, WSL2 권장 |
| 탈락 | Bark | ⭐⭐⭐ | custom VC 미지원 | 8~12GB |

- 실전: 가사 3~8초 분할 → MeloTTS → ffmpeg `-ar 40000 -ac 1` → 0.2~0.3초 무음 패드 →
  RVC(crepe/rmvpe, index 0.3, protect 0.33) → 믹싱 파이프라인.
- ⚠️ `--cleanup-mode speech` **금지** (공식: "Speech may remove singing").
- 우선순위: 입력 1.5~6kHz 자음 대역 보존 → 고역 복원 → (필요시) 언어별 ContentVec 재학습
  → FreeSVC/Phoneme 기반 전환. `.pth`만 재학습하는 건 근본 원인을 못 건드린다.
- Applio는 `korean-hubert-base` 임베더를 지원하지만 **추론만 바꾸면 안 됨** —
  contentvec 768로 학습된 생성기라 학습부터 바꿔야 함.

## 4. 구조적 한계 요약

- RVC는 content embedding + F0 + sid → 음색. **감정 라벨 입력 없음**. 감정은 원본 소스의 F0/에너지/리듬을 그대로 물려받음. 중립 소스에서 감정을 "생성"할 수 없음.
- 단일 F0/프레임 + 단일 음색 → 동시 2음성(하모니/코러스/폴리포니) 표현 불가.
- 속삭임/쉰목/그로울/크릭/휘슬은 HuBERT 계열 OOD + F0 추정 실패 → 별도 타깃 데이터로 학습해도 완전 재현 어려움. 1100Hz 초과 휘슬은 f0 cap 때문에 불가.
- 포먼트 이동은 추론 후처리(`--formant_shifting`, `assets\formant_shift\{f2m,m2f,random}.json`)일 뿐 학습된 감정 모델이 아님.

## 5. 바로 시도 가능한 명령 (실행하지 않음)

```powershell
cd /d D:\ApplioV3.2.9
# (1) 추론 파라미터/청크
env\python.exe core.py infer --input_path in.wav --output_path out.wav --pth_path rvc\models\pretraineds\custom\meguminV2d_e420.pth --index_path "C:\Users\dal04\AppData\Roaming\Replay\com.replay.Replay\models\meguminv2d_e420\added_IVF3146_Flat_nprobe_1_v2.index" --f0_method crepe --index_rate 0.3 --protect 0.33 --hop_length 160 --split_audio True --sid 0
# (2) 인덱스 재생성
env\python.exe core.py index --model_name megumin_clean --index_algorithm Auto
# (3) 재학습 3단계 (사전처리→특징→학습)
env\python.exe core.py preprocess --model_name megumin_v3 --dataset_path D:\ApplioV3.2.9\assets\datasets\MeguminEmo --sample_rate 40000 --cpu_cores 8 --cut_preprocess Automatic --process_effects False --noise_reduction False --chunk_len 3.0 --overlap_len 0.3
env\python.exe core.py extract --model_name megumin_v3 --f0_method rmvpe --hop_length 128 --cpu_cores 8 --gpu 0 --sample_rate 40000 --embedder_model contentvec --include_mutes 2
env\python.exe core.py train --model_name megumin_v3 --vocoder HiFi-GAN --total_epoch 100 --save_every_epoch 10 --batch_size 4 --sample_rate 40000 --gpu 0 --pretrained True --custom_pretrained True --g_pretrained_path rvc\models\pretraineds\custom\G_Megumin40k_init.pth --d_pretrained_path rvc\models\pretraineds\hifi-gan\f0D40k.pth --index_algorithm Auto
# (4) 포먼트/오토튠
... --formant_shifting True --formant_qfrency 1.0 --formant_timbre 1.2 --f0_autotune True --f0_autotune_strength 0.3
```

## 6. 결론 (2026-11-24)

현재 PC의 "모든 음역·감정·특수 상황 대응"은 **불가**. 기존 주력 모델은 약 41분 코퍼스에서 학습되어 일반 노래/연기에는 강하지만, 감정 조건 입력이 없고 특수 발성/폴리포니/1100Hz 초과 음역은 구조적으로 막혀 있다. 재학습은 12GB VRAM에서 700s 기준 약 10분이면 가능하나 **새로운 메구밍 감정/특수 발성 데이터가 PC에 없다**. 현실적 최적해는 (a) 추론 파라미터 + (b) 인덱스 재생성 + (c) 숫자 sid 기반 재학습 + (f) 후처리의 조합이며, 나머지는 새 데이터/ext-아키텍처 설치가 전제다.

## 7. 샘플레이트 조사 (2026-11-24, 1차 소스 대조)

**결론: 고음 해결을 위해 sr을 바꾸지 말 것. 40k 유지 + F0 측 수정이 정답.**

- RVC 공식은 `sr_dict = {32k,40k,48k}`(UI 기본값 48k), v2 config 파일은 32k/48k뿐이며 40k는 `process_ckpt.py` 하드코딩. `f0G40k/f0D40k`가 기본 pretrained라 40k가 사실상 표준. 44.1k 미지원(요청 이슈 #2321), 96k 미지원. ✅
- Applio 3.7.2: config 24/32/40/48k, CLI Choice `32000/40000/44100/48000`. 코드에서 보이는 96000은 **실시간 오디오 장치** sr이지 모델 sr 아님. ✅
- **Nyquist는 병목 아님**: 40k 20kHz / 48k 24kHz ≫ 목표 892~1061Hz. 분석 경로는 항상 16k(HuBERT/ContentVec)라 합성 sr을 올려도 content 해상도 동일. ✅
- **진짜 병목**: (a) `f0_max=1100` 하드코딩(RVC `infer/vc/pipeline.py:75`, `train/dataset/extract_f0.py:62`; Applio `extract.py:43`, `infer/pipeline.py:196`), (b) 256칸 coarse F0 라벨 — 수식 대입 결과 892Hz→219, C6(1046.5)→246, 1061Hz→249, 1100Hz→255 clamp, (c) 학습 코퍼스 p99=571Hz/max=1041.7Hz. ✅
- **48k 고음 해결 근거 없음**: 공식 대조 실험에 sr 항목 없음. 이슈 #514는 "40k가 48k보다 낫다"는 관찰, 개발자도 32k/48k config 미성숙 인정. Applio 문서: "Resampling cannot create missing high-frequency detail." 사용자 48k 재학습본도 고음 외 퇴행. ✅/⚠️
- **⭐ 결정적 발견 — Applio 3.7.x `rmvpe_high_register`** (`rvc/lib/predictors/f0.py`, `tabs/settings/sections/rmvpe_high_register.py`, `assets/config_template.json`): RMVPE가 ~1040Hz 초과에서 f/2·f/3 옥타브 오류 → 옥타브 다운 2차 패스로 교정. `mode=fold`(기존 모델 추론용, 반 피치)/`true_pitch`(보정 라벨 학습 모델용, `f0_ceil` cap 1250 기본·조정 1000~2000). 설정은 `assets/config.json`의 `rmvpe_high_register`, UI Settings 탭. **현재 3.2.9+CREPE 환경에는 없음** → 3.7.x 업그레이드 + 추정기 RMVPE 전환 선행 필요. ✅
- sr 변경 시: FAQ Q18 *"Do not change the sampling rate and then continue training… trained from scratch"*, G/D pretrained 매칭 필수, upsample 곱=sr/hop 연동(40k 400/400, 48k 480/480), rtvc ONNX 재내보내기·`config[-1]` 자동 판독까지 전부 재설정. 비용 대비 이득 없음. ✅/🔶
- 실행 권장 순서: 40k 유지 → 추론 `fold` 모드로 고음 확인 → 효과 있으면 고음 데이터 + `f0_max` 상향 + 보정 라벨로 처음부터 재학습(40k, f0G40k/f0D40k).
- 상세 근거 URL·표: 이 폴더 `RVC_samplerate_report_ko.md` §9.

## 8. 원본 메구밍 음성 수집 (2026-11-24)

**공개 학습 데이터셋은 없지만 YouTube에 58개 검증 소스 존재** (총 ~20시간, 순수 메구밍 4~5시간).

- yt-dlp **업데이트 필수**: 구버전 2026.3.17은 403 Forbidden. `pip install --upgrade yt-dlp`
  → 2026.10.21 + `--js-runtimes node` (Node.js `C:\Program Files\nodejs\node.exe`)로 해결.
- 수집 위치 `E:\megumin source\{01_anime,02_character_songs,03_drama_cd,04_games,05_radio,06_clips,07_misc}\`
  + `_logs\ids_*.txt`, `download_all.ps1`, `dl_*.log`. 파일명 `%(id)s - %(title)s.mp3`로 출처 역추적.
- **S등급 솔로 9곡** (순수 95%): `VDr2KzeW2eI`(Right☆eye), `39lCytoI-O8`, `ah7bpWaEKMM`,
  `QNqqxwu9Vzw`, `ekQ6S5KhuFg`, `6cXSBskaUV0`, `GPfVCCBevMM`, `QPILM0zOPpM`, `wBbJOvnXtIA`(듀오 50%).
- A등급 11개(33~50%), B등급 라디오 13개(15~50%), C등급 25개(25~100%, 게임보이스 2개는 100%).
- archive.org FLAC: `01.-jump-in` 아이템에 めぐみん Ver. 솔로 FLAC/MP3 존재.
- Edge 확장 `Video Download Helper v10.7.1.2` 설치돼 있으나 yt-dlp로 충분(자동 배치 가능).

### ⚠️ 화자 오염 방지 (사용자 지적 2026-11-24)
**다운로드 ≠ 학습 재료.** 방침 전문: `E:\megumin source\_logs\화자분리_처리방침.md`.
- S등급만 바로 학습 가능(UVR 반주 제거 후). A/B/C는 **UVR + 화자 다이아리제이션** 후
  메구밍 클러스터만 추출 → 수동 청취 검수 → 슬라이스.
- 제외: 暁月めぐみん VTuber(다른 인물), 内田真礼 원작 드라마CD(목표는 高橋李依),
  영어 더빙/AI 커버/리믹스, 3인조 곡의 타 캐릭터 파트(아쿠아·다크니스·유윤).

## 9. 원본 음성 전세계 재검색 — 통합 DB/범용 아카이브 (2026-11-24, 읽기 전용 조사)

**결론부터: "공개 원음 데이터셋 없다"는 기존 결론은 틀렸다.** 정식 '학습용 데이터셋' 이름으로
배포된 적은 없지만, **高橋李依 Japanese 원음을 클립 단위로 직접 받을 수 있는 공개 저장소가 실재한다.**
최대 발견은 GitHub `HaiKonofanDesu/konofan-audio` — 「この素晴らしい世界に祝福を！ファンタスティックデイズ」
일본어판 게임의 **전 캐릭터 보이스/스토리 라인** 추출본으로, 파일명에 `megumin_main_*.wav`가 붙어 있다.

조사 범위: HF datasets API 31개 키워드 + models 12 + spaces 3, GitHub repos API 12개 키워드 + 저장소
트리/콘텐츠 실측, archive.org advancedsearch 12개 키워드 + 메타데이터 12アイテム, arXiv 5, Kaggle 4,
ModelScope 3, CivitAI 2, Bing/jina 9 — 총 90회 이상. **다운로드/파일 변경 없음(메타데이터·README만 조회).**

### 9.1 🏆 발견물 요약

| # | 저장소/아이템 URL | 내용 | 라이선스·출처 | 高橋李依 원음 | 난이도 |
|---|---|---|---|---|---|
| 1 | https://github.com/HaiKonofanDesu/konofan-audio | 판타스틱 데이즈 **일본어판** 음성 전체. `Voice/{Story,Member,Battle,Navi,Birthday,System,...}/` 아래 `voice_story_XXXXXX/*.wav`에 `megumin_main_105.wav`, `Megumin_Main2_1_1_01.wav`, `megmin_chara_*`(오타 주의), `chara102_voice_*` 등. 원본 `.acb/.awb/.cpk`(CriWare) + 추출 WAV 동봉 | 라이선스 **없음**(게임사 추출물, 저작권은 KADOKAWA/SUMZUP). non-commercial 개인 연구로 취급할 것 | ✅ 일본어 게임 보이스(메구밍=高橋李依) | **중** — 전체 약 30GB(저장소 size 31,713,300KB), 필요한 스토리 폴더만 `raw.githubusercontent.com/.../megumin_main_*.wav` 선택 수집 가능. GitHub API 60req/h 제한 |
| 2 | https://archive.org/details/01.-jump-in_202508 | `JUMP IN` 高橋李依·豊崎愛生 **96kHz/24bit FLAC**. `02.JUMP IN -めぐみん ver.- [ORT].flac`(82.5MB) / `.mp3`(4.6MB) = **메구밍 솔로**, 반주 버전도 있음 | 팬 업로드, 표기상 "All credit to original". 메타데이터에 녹음/믹스 엔지니어 명기 | ✅ (기존 `01.-jump-in` 96k/24bit과 별개 아이템 — **이전 조사 누락분**) | **하** — 직접 파일 링크 |
| 3 | https://archive.org/details/kono-lucky-trigger-ni-syukufuku-wo-song-collection-022026 | 2026 파칭코 ODE `COKM-45167`. M05 **`Ranran☆Explosion.mp3` = Vocals: Megumin (CV: Rie Takahashi)** **솔로**. M02는 4인조(메구밍 포함), 나머지는 타 캐릭터 | 팬 업로드 OST, 메타데이터에 각 곡 보컬 명시 | ✅ | **하** |
| 4 | https://archive.org/details/am-1100-Rie-Takahashi-cover-flac | `AM11-00.flac` 24bit 120MB — "高橋李依 Cover Takagi-san (CV: Rie Takahashi)" = **高橋李依 본인 보컬**(아쿠아/타카기상 캐릭터송). 메구밍 캐릭터는 아님 → 음색 참고용 | 팬 보존 업로드, suruga-ya 링크 동봉 | ✅ (성우 본인 / 캐릭터는 다름) | **하** |
| 5 | https://archive.org/details/aqua-cv-sora-amamiya-megumin-cv-rie-takahashi-darkness-cv-ai-kayano-wanna-go-home | 3인조 `Wanna Go Home.mp3` 8MB | 팬 업로드 | ⚠️ 메구밍 파트만 UVR+화자분리 필요 | 하 |
| 6 | https://archive.org/details/01.-jump-in (기존) / https://archive.org/details/kono-subarashii-sekai-ni-bakuen-wo-ed1-jump-in-cocc-18108 | `02. JUMP IN -めぐみん Ver.-.flac` 63.7MB + MP3 / 후자는 MP3 4곡 | 팬 업로드 | ✅ | 하 |
| 7 | https://huggingface.co/datasets/tts-dataset/japanese-singing-voice (+ `-vocal-only`) | 일본어 노래 **약 1,000시간 / 15,311파일 / 73GB / 78샤드**. Seed-VC·RVC·So-VITS용. 메타에 YouTube id/title/channel, `dataset_category`(official/cover/diverse). **메구밍 커버·공식 캐릭터송 포함 가능성 있으나 미확인** | CC-BY-NC-4.0, **gated**(HF 로그인+정보제공 동의 필요) | 🔶 불확실(가능성 있음) | **중~상** — 로그인 + 73GB, 메타 필터로 `megumin/めぐみん` 검색 필요 |
| 8 | https://huggingface.co/Estellya/Megumin-Style-Bert-VITS2 | Style-Bert-VITS2 메구밍 TTS(251MB safetensors + 4 샘플 wav) + https://github.com/ndta3010/Megumin-Resurrections 데스크톱 클라이언트(MIT). **학습 데이터 출처는 카드에 미기재** | CC-BY-NC-4.0 | 모델 출력(원음 아님) | 하 |
| 9 | https://huggingface.co/spaces/FeonixY/Megumin-Bert-VITS | Bert-VITS2 메구밍 G_1000/G_5400.pth. `Data/Megumin/config.json`에 `training_files: Data/megumin/train.list`, `sampling_rate 44100`, `spk2id {megumin:0}` — **train.list 자체는 미공개** | Space MIT | 모델 출력 | 하 |
| 10 | https://huggingface.co/Kuma6/Megumin / https://huggingface.co/DogeLord/megumin / https://huggingface.co/MaskedRider/Megumin-Style-Bert-VITS2 | `Megumin.zip` 72.7MB(=로컬 `Megumin_e600_s5400.pth` 계열), VITS `epoch=1649-step=216000.ckpt` 846MB. 어느 카드도 원본 오디오 링크 없음 | unknown / CC-BY-NC | 모델 출력 | 하 |

### 9.2 konofan-audio 실측 상세 (가장 중요)

- 구조: `BGM/`, `SE/`, `Voice/` → `Voice/` 하위 15개 폴더(AnimationLoginBonus, Battle, BattleResult,
  Birthday, Corporatecall, Gacha, Loading, Member, Navi, NaviInteraction, RandomLoginBonus, Story,
  SurpriseEventShort, System, Tutorial).
- `Voice/Story/`만 해도 API가 반환한 하위 폴더 263개(`voice_story_100101` ~ `voice_story_21xxxx` …),
  각 폴더에 50~90개 WAV. 표본 16개 스토리 폴더에서 `megumin` 매칭 **78클립** → 채널당 평균 약 5개.
  전체 수백~수천 클립 규모로 추정(**표본外 추정치**).
- 확인된 파일명 예시(실제 raw 경로):
  `https://raw.githubusercontent.com/HaiKonofanDesu/konofan-audio/main/Voice/Story/voice_story_130102/Megumin_Main3_1_2_01.wav`
  `https://raw.githubusercontent.com/HaiKonofanDesu/konofan-audio/main/Voice/Battle/voice_battle_102/battle102_voice_103.wav`
  `https://raw.githubusercontent.com/HaiKonofanDesu/konofan-audio/main/Voice/Member/voice_member_102/chara102_voice_48.wav`
- 검색 필터는 대소문자 양쪽 + 오타까지: `megumin`, `Megumin`, `megmin`, `megumi`, `chara102`.
  `megmin_chara_*` 오타가 실제 존재(voice_story_211101/211102) → `megumin`만 검색하면 누락.
- ⚠️ `.acb/.awb/.cpk`는 CriWare 압축 컨테이너라 그대로는 재생 불가. **같은 폴더의 추출 WAV를 쓸 것.**
- ⚠️ 화자 오염: 같은 폴더에 `aqua_main_*`, `kazuma_main_*`, `dakunesu_main_*` 등이 섞여 있음.
  파일명에 `megumin`/`megmin`/`chara102`가 붙은 것만 추출하고, 다인 화자 클립은 기존 §8 방침대로
  UVR+다이아리제이징+수동 청취. 다른 캐릭터 ID(`chara100`=카즈마, 101=아쿠아 계열)는 제외.

### 9.3 부정 결과(교차 확인 완료)

- GitHub: `MarsRon/konosuba-data`(소설 **텍스트**), `YooLetsDoThis/Konosuba`(마인크래프트 리소스팩,
  `megumin/intro.ogg`·`jackpot.ogg` 등 — **영어 더빙 여부 미확인, 오염 위험으로 제외**),
  `KeckiTizii/MeguminRVCAI`(edge-TTS+rvc 샘플 2개뿐, 원음 아님), `kskonosuba/konosuba_audio`(빈 저장소).
  범용 애니 보컬 데이터셋(`Genshin voice dataset` 계열)에서 메구밍 포함 사례 없음.
- HuggingFace: `megumin/konosuba` 검색 결과 대부분 **이미지 LoRA 데이터셋**
  (`CyberHarem/megumin_konosuba`, `abbuibuibui/Megumin-Dataset`, `BangumiBase/konosuba`).
  오디오는 `CoffXD/Anime-voice`(Nobara만), `backpropSukuna/anime-voices`(블랙클로버/나루토 등),
  `laion/character-voices`(DramaBox **영어**), `lestervioleta/svcc2025`(가수 A/B, 메구밍 아님),
  `mitsudate/DiffSinger_opencpop_JPN`(중국어 Opencpop/日本唱見 크리탄) — 메구밍 없음.
- archive.org: 오디타입 `megumin` 16건 전수 확인. 이전 조사분 외에 위 #2~#5가 **신규 발견**.
  `KonoSubarashiiSekaiNiShukufukuWoDramaCD{1,2}Vietsub`은 **Vietsub(베트남어 더빙) → 제외**.
  `KonoSubaOST2020`은 BGM 중심(보이스 없음).
- ModelScope: 검색 API가 로그인 요구(401)/서버에러(500)로 미조회 — **미확인(없음 아님)**.
  CivitAI: API 모델 타입 목록에 **Audio 없음**(이미지·LoRA·LLM뿐) → 음성 모델 없음.
  Kaggle: `megumin`은 `makarakinishin/megumin-pic`(이미지)뿐, `konosuba`/`japanese singing` 결과 0.
  arXiv: KonoSuba 언급 논문 0. 일본어 가창 코퍼스는 `PJS`, `JVS-MuSiC` 등이 전부 — 메구밍 무관.
  토렌트/2chyu/구글드라이브 직접 공유: **검증 가능한 메구밍 음성 팩 링크 없음**. 신뢰도 낮음(저작권·오염 위험),
  실제 접근/다운로드 안 함.

### 9.4 후속 권고(아직 실행 안 함)

1. 1순위: konofan-audio의 `Voice/Story/**`에서 `megumin`/`megmin` 파일명만 인덱싱 →
   기존 700s 코퍼스(`logs\megumin_clean`)에 추가할 **일본어 대사 클립셋** 구성. 감정/특수 발성 커버리지 확대 가능.
2. 2순위: archive.org #2,#3 솔로 트랙을 UVR로 반주 제거해 노래 데이터 보강(기존 18.4분 → 확장).
3. HF gated 일본어 가창 1,000시간 셋은 HF 계정 동의 후 **메타데이터만 먼저** 필터해 메구밍 커버 존재 여부 확인.
4. 어떤 경로도 **저작권은 비상업 개인 연구용으로만** 취급하고, 재배포·학습 데이터 공개는 하지 않음.
   다운로드 전 §8의 화자 오염 방침(VTuber 暁月めぐみん·内田真礼·영어 더빙·AI 커버 제외) 재확인.

### 9.5 니코니코(nicovideo.jp) 메구밍 원음 후보 — 高橋李依 한정 (2026-11-24, 읽기 전용)

니코니코 검색은 직접 HTML이 JS 렌더링이라 `r.jina.ai/https://www.nicovideo.jp/search/<query>` 경유로만 목록을 얻었다.
`めぐみん 高橋李依`, `めぐみん 歌`, `このすば ラジオ`, `めぐみん ボイス`, `高橋李依`, `めぐみん まとめ`,
`なますに このすばチャンネル 高橋李依`, `めぐみん ボイスMOD`, `このすば フルボ이ス ゲーム` 등 28질의 수행,
고유 ID **367개**(public `sm` 다수, paid `so` 60여개) 확보 후 아래 **66개**를 후보로 선별했다.
**실제 다운로드/청취는 하지 않았다.**

**판정 기준**
- `순도(추정)` = 제목·태그·업로더·영상 구성만으로 추정한 **메구밍(高橋李依) 음성 시간 비율**.
  전부 제목 기반 추정치이며 청취 미확인. `⚠`는 특히 불확실 항목.
- 라디오·이벤트 행은 `화자 高橋李依 비율 / 메구밍 캐릭터 연기 비율`로 표기
  (예 `35% / 10%`). 성우 본인 토크는 메구밍 연기가 아님에 주의.
- `난이도` = **하**: 공개 `sm`, 로그인 불필요, audio-only m3u8 실측 확인 /
  **중**: 공개지만 화자분리·게임UI·편집·다인 대사 처리 필요 /
  **상**: `so` 유료·지역제한(`so31954633`에서 geo restriction 실측)·로그인 필요.
- 근거는 제목의 `めぐみん`/`CV:高橋李依`/`高橋李依`/`このすば` 표기 + yt-dlp `--print`의 `public` 확인 +
  `--list-formats`의 `audio-aac-*` m3u8 확인 조합.

| ID / URL | 제목(약칭) | 길이 | 순도(추정) | 난이도 | 근거·비고 |
|---|---|---:|---:|:---:|---|
| [sm37417474](https://www.nicovideo.jp/watch/sm37417474) | 【WoWS】ボイスmod紹介。このすば「めぐみん」 cv:高橋李依 | 4:49 | 90% | 하 | 제목에 CV 명시. `public`, audio-aac-192kbps m3u8 확인. 최우선 |
| [sm28371209](https://www.nicovideo.jp/watch/sm28371209) | 【このすば】めぐみん（高橋李依さん） | 5:32 | 90% | 하 | 제목에 성우 명시. `public`, audio-only m3u8 확인 |
| [sm28342282](https://www.nicovideo.jp/watch/sm28342282) | りえりーはかわいくてちょっとガードが甘い動画集 | 2:50 | 85% | 하 | `りえりー`=高橋李依, 메구밍 편집. `public` |
| [sm30308928](https://www.nicovideo.jp/watch/sm30308928) | 【WoT】このすば めぐみん ボイスMOD 紹介動画 | 3:00 | 85% | 하 | 제목에 めぐみん+ボイスMOD. 업로더 `trarararai1192`, `public` |
| [sm32873466](https://www.nicovideo.jp/watch/sm32873466) | 【WoWs】めぐみんボイスMOD【このすば】 | 6:00 | 80% | 하 | 메구밍 voice mod 전용. `public` |
| [sm33163316](https://www.nicovideo.jp/watch/sm33163316) | 【WoT】このすば めぐみんボイスＭＯＤ | 3:50 | 80% | 하 | 메구밍 voice mod 전용. `public` |
| [sm28391860](https://www.nicovideo.jp/watch/sm28391860) | 【WoT】9.15：めぐみん多めな「このすば」ボイスMOD | 3:01 | 75% | 하 | 제목에 `めぐみん多め`. `public` |
| [sm37336869](https://www.nicovideo.jp/watch/sm37336869) | 個人的3大課金してよかっためぐみんアラームボイス | 1:27 | 95% | 하 | 게임 유료 알림음 3종. audio-aac-128kbps 확인 |
| [sm37918245](https://www.nicovideo.jp/watch/sm37918245) | このファン めぐみんの誕生日に祝福を！(2020年) | 3:05 | 85% | 하 | このファン=高橋李依 게임 보이스. `public`, 업로더 `くりあ２` |
| [sm38323161](https://www.nicovideo.jp/watch/sm38323161) | このファン 1stアニバーサリーエピソード(3日前) | 1:28 | 85% | 하 | このファン 공식 이벤트 보이스. `public` |
| [sm43651893](https://www.nicovideo.jp/watch/sm43651893) | このファン キャラクターストーリー めぐみん Part.04 | 4:46 | 90% | 하 | 제목에 めぐみん 단독. audio-aac-192kbps 확인 |
| [sm40663048](https://www.nicovideo.jp/watch/sm40663048) | このファン キャラクターストーリー めぐみん Part.03 | 6:08 | 90% | 하 | 제목에 めぐみん 단독. `public` |
| [sm44343141](https://www.nicovideo.jp/watch/sm44343141) | このファン [2人で食べましょう]めぐみん | 2:19 | 70% | 중 | 제목에 2인 대화 표시 → 상대 화자 분리 필요 |
| [sm44343170](https://www.nicovideo.jp/watch/sm44343170) | このファン [幻想の冒険者]めぐみん | 1:20 | 90% | 하 | めぐみん 캐라스톤 단독. `public` |
| [sm44343209](https://www.nicovideo.jp/watch/sm44343209) | このファン [月下一閃]めぐみん | 3:05 | 90% | 하 | めぐみん 캐라스톤 단독. `public` |
| [sm39253056](https://www.nicovideo.jp/watch/sm39253056) | このファン 1.5thアニバーサリーエピソード | 2:49 | 60% | 중 | 이벤트 다인 가능. `public` |
| [sm44030675](https://www.nicovideo.jp/watch/sm44030675) | このファン アニバーサリーエピソード（4.5周年） | 2:12 | 60% | 중 | 이벤트 다인 가능. `public` |
| [sm35212781](https://www.nicovideo.jp/watch/sm35212781) | ぐっすり眠れる耳かきボイスτ【中二病注意】 | 10:54 | 70%⚠ | 중 | 제목만으로 메구밍 추정(中二病=めぐみん). 청취 필요. `public`, 업로더 `カマキリ` |
| [sm40249341](https://www.nicovideo.jp/watch/sm40249341) | 【グリモアA】アクア&めぐみん&ダクネス ボイス集 | 2:44 | 33% | 중 | 3인 보이스集 → 메구밍만 추출 필요. `public` |
| [sm35483151](https://www.nicovideo.jp/watch/sm35483151) | MASS FOR THE DEAD このすばコラボ #1 | 13:07 | 40% | 중 | 풀보이스 스토리, 다인. `public` |
| [sm35487071](https://www.nicovideo.jp/watch/sm35487071) | MASS FOR THE DEAD このすばコラボ #2 | 22:11 | 40% | 중 | 풀보이스 스토리, 다인. `public` |
| [sm35489945](https://www.nicovideo.jp/watch/sm35489945) | MASS FOR THE DEAD このすばコラボ #3 | 17:54 | 40% | 중 | 풀보이스 스토리, 다인. `public` |
| [sm35511980](https://www.nicovideo.jp/watch/sm35511980) | MASS FOR THE DEAD このすばコラボ #4 | 9:13 | 40% | 중 | 풀보이스 스토리, 다인. `public` |
| [sm41704947](https://www.nicovideo.jp/watch/sm41704947) | このファン 無職転生コラボ プレイ動画 #1 | 19:43 | 40% | 중 | `フルボイスver.` 명시, 다인. `public` |
| [sm44643221](https://www.nicovideo.jp/watch/sm44643221) | ヴァルキリーコネクト このすば3コラボ #1 | 15:12 | 35% | 중 | 이벤트 스토리+ガチャ, 다인. `public` |
| [sm44662674](https://www.nicovideo.jp/watch/sm44662674) | ヴァルキリーコネクト このすば3コラボ #2 | 6:17 | 50% | 중 | バレンタイン特別イベント, `フルボイスver.` |
| [sm46339980](https://www.nicovideo.jp/watch/sm46339980) | 異世界のんびりライフ このすばコラボ #1 | 13:04 | 40% | 중 | `フルボイスver.`, 다인. `public` |
| [sm46352684](https://www.nicovideo.jp/watch/sm46352684) | 異世界のんびりライフ このすばコラボ #2 | 1:03:00 | 30% | 중 | 장편, `フルボイスver.`, 다인 → 구간 추출 필요 |
| [sm28260625](https://www.nicovideo.jp/watch/sm28260625) | 【このすば】めぐみん 6話まとめ [修正版] | 2:57 | 75% | 하 | 애니 메구밍 장면 편집. `public` |
| [sm28348884](https://www.nicovideo.jp/watch/sm28348884) | カズマが恋しいめぐみん3分間 | 3:00 | 80% | 하 | 제목이 めぐみん 단독 감정 클립. `public` |
| [sm28438867](https://www.nicovideo.jp/watch/sm28438867) | 【このすば】首元が弱いめぐみん | 1:59 | 75% | 하 | 메구밍 전용 짧은 편집. `public` |
| [sm28283008](https://www.nicovideo.jp/watch/sm28283008) | 【このすば】めぐみんの爆裂魔法が上達した結果 | 2:14 | 70% | 하 | 메구밍 위주. `public` |
| [sm28440238](https://www.nicovideo.jp/watch/sm28440238) | 【このすば】めぐみん まとめ② | 21:32 | 65% | 중 | 장편 모음, 카즈마 등 타 화자 포함 |
| [sm28208447](https://www.nicovideo.jp/watch/sm28208447) | 【このすば】めぐみん まとめ | 24:55 | 65% | 중 | 장편 모음, 타 화자 포함 |
| [sm28315691](https://www.nicovideo.jp/watch/sm28315691) | 【このすば】めぐみんのかわいいシーンまとめ | 11:31 | 80% | 하 | 메구밍 귀여움 장면 모음. `public` |
| [sm35096127](https://www.nicovideo.jp/watch/sm35096127) | 【このすば】めぐみんの爆裂魔法まとめ【いせかる】 | 19:48 | 70% | 중 | 폭렬마법 모음, 타 화자 일부 |
| [sm28437495](https://www.nicovideo.jp/watch/sm28437495) | 【このすば】エクスプロージョンまとめ | 2:53 | 70% | 하 | 대사+주문 위주. `public` |
| [sm28437654](https://www.nicovideo.jp/watch/sm28437654) | このすば めぐみん エクスプロ―ジョン まとめ | 5:23 | 70% | 하 | 메구밍 주문 모음. `public` |
| [sm28520562](https://www.nicovideo.jp/watch/sm28520562) | 爆裂魔法詰め合わせ 【このすば】 | 6:34 | 70% | 하 | 폭렬마법 모음. `public` |
| [sm43290745](https://www.nicovideo.jp/watch/sm43290745) | 【このすば１期】めぐみんの食事シーン集【もぐみん】 | 1:38 | 85% | 하 | 메구밍 식사 장면 단독. `public` |
| [sm43318173](https://www.nicovideo.jp/watch/sm43318173) | 【このすば２期】めぐみんの食事シーン集２【もぐみん】 | 1:59 | 85% | 하 | 메구밍 식사 장면 단독. `public` |
| [sm43337247](https://www.nicovideo.jp/watch/sm43337247) | 【このすば爆焔】めぐみんの食事シーン集３【もぐみん】 | 1:35 | 85% | 하 | 메구밍 식사 장면 단독. `public` |
| [sm43362533](https://www.nicovideo.jp/watch/sm43362533) | 【イイッ↑タイ↓メガァァァ↑】痛がるめぐみんシーン集 | 1:27 | 85% | 하 | 감정 발성(통증) 클립. `public` |
| [sm43373081](https://www.nicovideo.jp/watch/sm43373081) | 【このすば】眠るめぐみんシーン集【ねむりん】 | 1:43 | 90% | 하 | 수면/저음 클립. `public` |
| [sm43396041](https://www.nicovideo.jp/watch/sm43396041) | 【このすば】我が名はめぐみん！まとめ【なのりん】 | 1:36 | 80% | 하 | 대표 대사 모음. `public` |
| [sm43753990](https://www.nicovideo.jp/watch/sm43753990) | この素晴らしい世界に祝福を！3 お゛ぉ゛お゛...！？ | 1:35 | 70% | 하 | 메구밍 특유 발성 추정. `public` |
| [sm42172029](https://www.nicovideo.jp/watch/sm42172029) | 【この素晴らしい世界に爆焔を！】エクスプロージョン！！ | 1:59 | 75% | 하 | 주문 클립. `public` |
| [sm30796092](https://www.nicovideo.jp/watch/sm30796092) | 【このすば２期】デート中のカズマとめぐみん | 0:48 | 75% | 하 | 2인 장면이나 메구밍 위주. `public` |
| [sm28213733](https://www.nicovideo.jp/watch/sm28213733) | 【このすば】カズマとめぐみんがデート | 1:39 | 75% | 하 | 2인 장면이나 메구밍 위주. `public` |
| [sm29180349](https://www.nicovideo.jp/watch/sm29180349) | 【このすば】BD4巻キャラコメで問題発言！？ | 0:36 | 60%⚠ | 하 | 캐라코메 화자 구성 미확인. `public` |
| [sm30787087](https://www.nicovideo.jp/watch/sm30787087) | 【このすば】ｾｯｹﾝｾﾝｻﾞｲｾｯｹﾝｾﾝｻﾞｲﾉﾒﾙ | 0:35 | 70% | 하 | 메구밍 대사 패러디. `public` |
| [sm30463302](https://www.nicovideo.jp/watch/sm30463302) | めぐみんとゆんゆんの黒歴史【このすば2期】 | 1:43 | 60% | 하 | 메구밍+유윤(大地葉) → 유윤 파트 제외 |
| [sm42384538](https://www.nicovideo.jp/watch/sm42384538) | この素晴らしい世界に爆焔を！ 提供まとめ | 4:15 | 30%⚠ | 중 | 제공 나레이션 화자 미확인, 낮은 우선순위 |
| [sm31476240](https://www.nicovideo.jp/watch/sm31476240) | 【出張版】このすばラジオ９話 | 27:39 | 40% / 10% | 중 | `public`. 성우 토크 위주, 메구밍 연기 구간 추출 필요 |
| [sm30588141](https://www.nicovideo.jp/watch/sm30588141) | この素晴らしいラジオに祝福を！ §16-2 170207 | 5:42 | 35% / 10% | 하 | 게스트 雨宮天. audio-aac-192kbps 확인 |
| [sm34123322](https://www.nicovideo.jp/watch/sm34123322) | 「この素晴らしいラジオに祝福を！」イベントスペシャル | 53:10 | 30% / 10% | 중 | 다인 이벤트 스테이지. `public` |
| [sm34123754](https://www.nicovideo.jp/watch/sm34123754) | このすばチャンネル☆レジェンド！イベントステージ | 42:52 | 25% / 10% | 중 | 다인 이벤트. `public` |
| [sm34147289](https://www.nicovideo.jp/watch/sm34147289) | 【コメント有】このすば特集【なますに49回】 | 1:17:22 | 25% / 10% | 중 | 장편 라디오, 화자분리 필수 |
| [sm29908909](https://www.nicovideo.jp/watch/sm29908909) | 『なますに！』帰ってきた！このすばチャンネル【高橋李依】 | 48:47 | 35% / 10% | 중 | 제목에 高橋李依 단독 출연. `public` |
| [sm28089316](https://www.nicovideo.jp/watch/sm28089316) | 『なますに！』このすばチャンネル☆ #01【高橋李依・Machico】 | 36:55 | 30% / 10% | 중 | 2인 출연. `public`, 업로더 `雨` |
| [sm29143567](https://www.nicovideo.jp/watch/sm29143567) | 『なますに！』このすばチャンネル☆ #04【高橋李依】 | 36:35 | 40% / 10% | 중 | 高橋李依 단독 출연. `public` |
| [sm30735049](https://www.nicovideo.jp/watch/sm30735049) | 『なますに!』このすばチャンネル☆ 特別編 (3/4) | 30:47 | 30% / 10% | 중 | 高橋李依・西田雅一. `public` |
| [so27838891](https://www.nicovideo.jp/watch/so27838891) | 【このすば公式】人気投票PV（ナレーション：高橋李依） | 3:46 | 80% | 하 | 공식 채널, 나레이션 성우 명시. audio-aac-192kbps 확인 |
| [so31954632](https://www.nicovideo.jp/watch/so31954632) | TVアニメ このすば 第1話 | 23:40 | 30% | 상 | 공식 유료본. 동 채널 `so31954633`에서 geo restriction 실측 |
| [so31954633](https://www.nicovideo.jp/watch/so31954633) | TVアニメ このすば 第2話 | 23:40 | 30% | 상 | **geo restriction 실측 확인**. 로그인/Proxy 필요 |
| [so32000093](https://www.nicovideo.jp/watch/so32000093) | TVアニメ このすば２ 第1話 | 23:40 | 30% | 상 | 공식 유료본, 동일 채널 제한 추정 |

**제외 확정(화자 오염 / 목적 불일치)**: `sm29618887`(内田真礼 드라마CD), `sm36948026`(あるえ cv:名塚佳織),
`sm30005327`(Re:Zeroレム), `sm46663863`(FGOマシュ), `sm44632509`(須藤育), `sm35032582`(같은 성우 캐릭터 종합 — 타 캐릭터 다수),
`sm28457587`(もこう 목소리 오버레이), `sm42433684`(推しの子 성우 종합), `sm38468103`(高橋李依 캐라솔 2021 — 에밀리아/타카기상 포함),
`sm35212385`(めぐみん&エミリア&高木さん), `sm43358853`(アイ役 커버 — 메구밍 아님), `sm30641689`/`sm28185676`/`sm36259008`(다인 캐라솔),
暁月めぐみん VTuber, 영어 더빙, AI 커버/리믹스 일체.

**접근 메모**
- `api.search.nicovideo.jp` 구 API는 403, `nvapi.nicovideo.jp/v1/search/videos`는 404로 사용 불가 → Jina 경유 검색만 성공.
- yt-dlp(`C:\Program Files\Python310\Scripts\yt-dlp.exe`)는 공개 `sm`에 로그인 없이 접근 가능,
  `audio-aac-64/128/192kbps` m3u8 제공(예 `sm37417474` 192kbps ≈6.3MiB).
- 유료 `so` 본편은 지역제한이 걸려 있어 `상`. 공식 PV `so27838891`은 예외적으로 공개·오디오 추출 가능.
- 이상은 **후보 목록 및 접근성 조사**이며, §8의 화자 오염 방침(다른 성우·VTuber·영어·AI 제외)을 그대로 적용했다.
  실제 클립 채택 전에는 반드시 청취로 화자를 확인할 것.

## 10. 高橋李依 원본 음성 소스 조사 — 음악·드라마CD·게임 보이스 (2026-11-24, 읽기 전용)

> §9은 **전세계 통합 DB/범용 아카이브 재검색**(GitHub·archive.org·HF·학술), §10은 **일본어 음악 스트리밍·드라마CD·게임 보이스** 관점의 별도 조사. 서로 보완 관계이며, §9에서 발견한 `konofan-audio`가 현 시점 최고 밀도 원음 클립셋임.

**범위**: 일본 웹 5개 영역(음악 스트리밍 / 드라마CD / 게임 음성 / DB 판별표 / archive.org·HF 재검색).
**실행 내용**: 조회·메타데이터 확인만. 다운로드·추출·학습·`.pth` 변경 모두 **미실행**.
**방법**: `websearch`는 HTTP 402 → r.jina.ai 프록시 + 공개 API(iTunes / archive.org / HF) + yt-dlp `--dump-single-json`(메타만) 사용.

### 10.1 화자 판별 기준 (최우선 필터)

| 소스 | 화자 | 판정 | 근거 |
|---|---|---|---|
| 원작(라노벨/코믹스 부록) 드라마CD | 内田真礼 | ❌ 제외 | ja.wikipedia 「この素晴らしい世界に祝福を!」 등장인물란에 「声 - 内田真礼 / 高橋李依」 병기 → 원작판=内田真礼, TV애니 이후=高橋李依 |
| TV애니 1·2·3기 / 극장판 / 사운트&드라마CD / 게임 / 캐릭터송 | 高橋李依 | ✅ 채택 | ja.wikipedia 高橋李依 항목 「この素晴らしい世界に祝福を！ シリーズ（2016年 - 2017年、めぐみん）- 5作品」,日本コロムビ아 CD 【キャスト】めぐみん…高橋李依, iTunes `artistName=めぐみん (CV: 高橋李依)` |
| 暁月めぐみん VTuber / 영어 더빙 / AI 커버·리믹스 | 타인·합성 | ❌ 제외 | 목표 화자 아님(기존 §8 방침과 동일) |
| 듀오·합창곡의 ゆんゆん(豊崎愛生)·アクア(雨宮天)·ダクネス(茅野愛衣)·カズマ(福島潤) 파트 | 타 캐릭터 | ⚠️ 분리 필수 | iTunes 크레딧에 공동 출연 명시 → 다이아리제이션 후 메구밍 클러스터만 사용 |

### 10.2 음악 스트리밍 — iTunes API 검증 (가장 정확한 트랙·시간·CV 표기)

| 앨범/작품 | 아티스트(CV 명시) | 트랙 | 메구밍 곡(예상 분량) | 출처 | 다운로드 | 高橋李依 |
|---|---|---|---|---|---|---|
| 唄う我らに臨時報酬を!(2016-03-09) | めぐみん (CV: 高橋李依) 등 | 10 | `Right☆eye` 4:29 + off vocal 4:29 | [Apple 1086981782](https://itunes.apple.com/jp/album/id1086981782) | 30초 preview / 구매 | ✅ 솔로 |
| 十八番尽くしの歌宴に祝杯を!(2017-03-08) | めぐみん (CV: 高橋李依) & ゆんゆん (CV: 豊崎愛生) | 10 | `Red Battle` 3:47 + off vocal | [Apple 1208040375](https://itunes.apple.com/jp/album/id1208040375) | 30초 preview / 구매 | ✅ 듀오(분리) |
| このラッキートリガーに祝福を! SONG COLLECTION(2024-06-26) | めぐみん (CV: 高橋李依) 등 | 6 | `ランラン☆エクスプロージョン` 2:58 솔로, `Not Alone` 4:02 4인 | [Apple 1753671991](https://itunes.apple.com/jp/album/id1753671991), [archive.org MP3](https://archive.org/details/kono-lucky-trigger-ni-syukufuku-wo-song-collection-022026) | preview / archive MP3 가능 | ✅ |
| JUMP IN EP(2023-04-26, 爆焔 ED) | めぐみん (CV: 高橋李依) & ゆんゆん (CV: 豊崎愛生) | 4 | `JUMP IN` 3:18 듀오 + **`JUMP IN (めぐみん ver.)` 3:18 솔로** + off vocal | [Apple 1681534931](https://itunes.apple.com/jp/album/id1681534931), [columbia.jp](https://columbia.jp/konosuba/) | preview / archive FLAC | ✅ |
| **10周年記念 SONG-BOX(2026-03-18, 5discs)** | めぐみん (CV: 高橋李依) 등 | **94** | **메구밍 참여 25곡 84.0분(5039s), 그중 솔로 11곡 36.2분(2170s)** | [Apple 1881863972](https://itunes.apple.com/jp/album/id1881863972) | preview / CD 구매 | ✅ 최고 밀도 |
| ファンタスティックデイズ ソング・コレクション(2022-11-23) | めぐみん (CV: 高橋李依) 등 | 24 | `わが人生最良の日 -めぐみん ver.-` 2:30, `いけずな果実` 4:28, `Best Party` 4:00 등 | [Apple 1653379208](https://itunes.apple.com/jp/album/id1653379208) | preview / 구매 | ✅ |
| あの日のままのぼくら EP(2024-04-10, 3기 ED) | めぐみん (CV: 高橋李依) 등 | 5 | `-めぐみん ver.-` 3:11 | [Apple 1738375119](https://itunes.apple.com/jp/album/id1738375119) | preview | ✅ |
| この欲深いゲームに審判を! 主題歌(2017-08-23) | めぐみん (CV: 高橋李依) 등 | 7 | `101匹目の羊 -めぐみん ver.-` 2:41 | [Apple 1267225565](https://itunes.apple.com/jp/album/id1267225565) | preview | ✅ 게임 |
| この欲望の衣装に寵愛を! 主題歌(2020-10-21) | めぐみん (CV: 高橋李依) 등 | 7 | `雨やどり -めぐみん ver.-` 2:55 | [Apple 1535603748](https://itunes.apple.com/jp/album/id1535603748) | preview | ✅ 게임 |

- SONG-BOX 솔로 11곡(36.2분): `Right☆eye` 4:28, `ランラン☆エクスプロージョン` 2:59, `ちいさな冒険者` 3:19, `おうちに帰りたい` 3:21, `マイ・ホーム・タウン` 3:23, `JUMP IN` 3:19, `あの日のままのぼくら` 3:12, `101匹目の羊` 2:41, `雨やどり` 2:55, `乾杯! 喝采! 万々歳!` 4:03, `わが人生最良の日` 2:30.
- 메구밍 **미참여**(❌): `STAY FREE / またあした`(爆焔 OP·game 希望の迷宮, Machico), Fantastic Days Theme Song Single(アクセルハーツ), 映画 紅伝説主題歌 `1ミリ Symphony`.
- `previewUrl`은 30초 m4c/aac — 합법 직접 오디오이나 RVC 학습(2.5s 슬라이스) 코퍼스로는 부족. **참고용**. Spotify는 DRM + yt-dlp extractor 없음 → 실音频 추출 불가. Apple은 `apple:music` extractor 존재하나 DRM 동일.

### 10.3 드라마CD / 오디오드라마 (대사·연기 음성 — 감정 코퍼스로 최적)

| 앨범/작품 | 아티스트(CV 명시) | 트랙 | 예상 분량 | 출처 | 다운로드 | 高橋李依 |
|---|---|---|---|---|---|---|
| サントラ＆ドラマCD Vol.1「旅立つ我らに祝福を!」COCX-39472 (2016-03-23) | 【キャスト】めぐみん…高橋李依 | 32(OST 31 + Drama 1) | 드라마 「この彷徨える死者たちに平穏を!」 1트랙 | [columbia.jp](https://columbia.jp/prod-info/COCX-39472/) | CD 구매 rip | ✅ |
| Vol.2「冒険者に天の御加護を!」COCX-39473 (2016-03-23) | めぐみん…高橋李依 | 27(OST 26 + Drama 1) | 「この素晴らしい走馬燈に祝福を!」 | [columbia.jp](https://columbia.jp/prod-info/COCX-39473/) | CD 구매 rip | ✅ |
| Vol.3(2기)「受難の日々に福音を!」COCX-39904 (2017-03-22) | めぐみん…高橋李依 | 36(OST 35 + Drama 1) | 「この不死者たちに勝敗を!」 | [columbia.jp](https://columbia.jp/prod-info/COCX-39904/), [Apple 1215484950](https://itunes.apple.com/jp/album/id1215484950) | CD / iTunes(DRM) | ✅ |
| 10周年 オーディオドラマ(暁なつめ書き下ろし, KADOKAWAanime 공식 YouTube) | 공식 TV 성우 체제(めぐみん=高橋李依) | **10편** | **총 6387s = 106.5분** | [10th 공식](https://konosuba.com/10th_anniv/audio_drama/) | YouTube(yt-dlp) | ✅ (공식) |

- 오디오드라마 10편(계절별 前/中/後): 冬 `vvFeA4moHyM` 633s / `wlwFot0pvsM` 707s / `261COJtVNvQ` 438s, 春 `GP2DDO2nF8w` 682s / `9EHxYfoGjyU` 618s / `OfitV_FjizE` 658s, 夏 `tSoBsmE087Y` 816s / `TiH6Vw-Bq30` 758s / `JC1d4hYerE4` 479s, 秋 `P9XduNTe2Ts` 598s. 설명에 「原作・暁なつめ書き下ろしのオリジナルストーリー」 명시. 화자 분리 후 메구밍 파트만 추출 권장.
- Wikipedia 高橋李依 항목에는 2016–2017년 「この素晴らしい世界に祝福を！」시리즈 **5작품**(위 3장 CD + BD/DVD 특전 드라마 2종으로 추정)으로 기록. ANN은 captcha 차단 → Wikipedia·columbia 공식 크레딧으로 대체 확인.

### 10.4 게임 음성 (このファン / ファンタスティックデイズ)

| 소스 | 아티스트(CV 명시) | 에피소드 | 예상 분량 | 출처 | 다운로드 | 高橋李依 |
|---|---|---|---|---|---|---|
| このファン キャラクターエピソード 모음(全5話+スペシャル3話) | 제목에 **(CV:高橋李依)** 명시 Taki's Game Room | 8 chapters | 2032s = 33.9분 | [YouTube bynzg3D-Yqk](https://www.youtube.com/watch?v=bynzg3D-Yqk) | yt-dlp | ✅ |
| このファン めぐみん ボイス集 | Going K | 1 | 464s = 7.7분 | [YouTube hOPqWrHJEOE](https://www.youtube.com/watch?v=hOPqWrHJEOE) | yt-dlp | ✅ |
| 「2人で食べましょう」めぐみん スペシャルストーリー | (CV:高橋李依) | 1 | 152s | [YouTube yW90P_9MjzM](https://www.youtube.com/watch?v=yW90P_9MjzM) | yt-dlp | ✅ |
| 「幻想の冒険者」めぐみん スペシャル | (CV:高橋李依) | 1 | 249s | [YouTube NzUljwr1HzY](https://www.youtube.com/watch?v=NzUljwr1HzY) | yt-dlp | ✅ |
| めぐみん 誕生日に祝福を!(2024) | (CV:高橋李依) | 1 | 196s | [YouTube 5ZJz2bndE-w](https://www.youtube.com/watch?v=5ZJz2bndE-w) | yt-dlp | ✅ |
| めぐみんの絆ボイス集 | スバルGames | 1 | 70s | [YouTube gDte-d-YQeA](https://www.youtube.com/watch?v=gDte-d-YQeA) | yt-dlp | ✅ |

- 합계 6소스 **3163s = 52.7분**. 공식 X(@konosubafd)도 「めぐみん(cv：高橋李依)の録り下ろしボイス」 TV CM 안내 → 게임 성우는 TV판과 동일.
- 게임 주제곡은 §10.2 표 참조(この欲深いゲームに審判を!, このラッキートリガー, ファンタスティックデイズ). 希望の迷宮と集いし冒険者たち `STAND UP!/またあした`는 메구밍 미참여.
- 팬 업로드 영상은 **원본 게임 음성**이라 화자는 정확하나, 타 캐릭터/나레이션 혼입 가능 → 수동 청취 검수 필수.

### 10.5 DB 판별표 & archive.org / HuggingFace 재검색

- **DB**: ANN은 captcha("Just a moment..."), Google은 r.jina.ai 403, Bing은 めぐみん 연예인 오검색 → **ja.wikipedia + 日本コロムビ아 공식 크레딧 + iTunes 아티스트 메타**로 판별표 완성. 검증 키: Apple artist `1528497890`=「めぐみん (CV: 高橋李依)」, `929889037`=「高橋李依」.
- **archive.org advancedsearch**: `めぐみん 高橋李依` numFound=17 / `megumin` 118. 실질 오디오 전용은 `01.-jump-in`(FLAC, 기존 §8 기록과 일치)과 `kono-lucky-trigger-ni-syukufuku-wo-song-collection-022026`(MP3 3곡, description에 `Megumin (CV: Rie Takahashi)` 명시). 나머지는 3기 PV/SP, 콜라보, ラジオ vol.1/2 등 **동영상** 아이템.
- **HuggingFace API**(`models`/`datasets`/`spaces` × `megumin`, `rie takahashi`, `konosuba`): **학습용 원본 음성 데이터셋 없음**.
  - `Estellya/Megumin-Style-Bert-VITS2`: wav 4개(`neutral`, `shy_sample`, `boast_pride`, `smug_happy`)는 **AI 생성 샘플 → 제외**.
  - `fo10777/megumin`: `Voz de megumin latino oficial`(스페인어 더빙) → 제외.
  - `abbuibuibui/Megumin-Dataset`(PNG+caption), `CyberHarem/megumin_konosuba`(이미지 ZIP), `Kuma6/Megumin`(ZIP), `DogeLord/megumin-VITS`(G_latest.pth만) → 오디오 코퍼스 아님.
- **도구**: yt-dlp 2026.10.21 설치 확인. extractor에 `apple:music`, `archive.org` 존재, **spotify 없음**.

### 10.6 우선순위 결론

1. **최고 밀도**: 10周年 SONG-BOX 솔로 11곡 36.2분 — iTunes preview(30초)로 음색 확인 후 CD rip 또는 구매 경로 검토.
2. **연기/감정**: 10주년 공식 오디오드라마 106.5분 + 드라마CD 3종 — 화자 분리 후 메구밍 파트 추출.
3. **일상 대사**: このファン 게임보이스 52.7분 — 제목에 CV 명시, 다만 팬 업로드이므로 검수 필요.
4. **보조**: JUMP IN(めぐみん ver.)·Right☆eye·ランラン☆エクスプロージョン·archive.org FLAC.
- **제외 재확인**: 内田真礼 원작 드라마CD / 暁月めぐみん / 영어 더빙 / AI 커버·HF 샘플 / 타 캐릭터 파트.
- 이번 조사는 **읽기 전용**이며 실제 다운로드·학습은 하지 않음. 소스별 "다운로드 가능성"은 향후 실행 시점의 판단용 기록.

### 10.7 중국어권 웹(중국/대만/홍콩) 원본 음성 조사 (2026-11-24, 읽기 전용)

- **방법**: `websearch`가 HTTP 402여서 `webfetch` + `r.jina.ai` 프록시를 주 경로로 사용. 개별 영상은 `yt-dlp 2026.10.21`의 `--simulate` / `--dump-single-json` / `-F`로 메타데이터만 확인(**실제 다운로드 없음**). Bilibili 검색은 `bilisearch:`가 HTTP 412, jina 경유 검색도 간헐적으로 CAPTCHA(验证码)가 떠서 재현성이 낮음. 검색엔진은 **Sogou만 부분 성공**, Baidu·360은 캡차, QQ/微博/巴哈姆特는 로그인·CF 차단.
- **화자 판별 원칙**: 高橋李依(めぐみん) 단독 표시가 제목·설명에 명시된 것만 후보. 暁月めぐみん VTuber, 内田真礼(구 드라마CD), 중국어/영어 더빙, AI 커버(GPT-SoVITS 등), 아쿠아·유유·维兹·바니르 등 타 화자, 타 작품(Re:0·高木同学·推しの子 등)은 전부 제외.

**채택/검토 후보** (비율은 청취 전 메타 기반 추정)

| URL/BV号 | 제목 | 길이 | 순수 高橋李依 비율 | 다운로드 난이도 | 출처 | 제외사유/비고 |
|---|---|---:|---:|---|---|---|
| `BV1as4y197x3_p2` | 【中日字幕/高橋李依/豐崎愛生/ED完整版】为美好的世界献上爆焰！ED「JUMP IN」／惠惠、悠悠 — **p02 高橋李依ver.** | 198.576s (3:18) | **95~100% (추정)** | **하** — 비로그인 audio-only m4a `30280` 180k ≈4.26MiB(49k/105k도 존재), 1080P 고码率만 회원 전용 | Bilibili, UP主 `百億_光年`, 2023-04-25, 설명에 「演唱: めぐみん(CV:高橋李依)」·「自购音源官方PV」 | **중국어권 최우선 후보**. p01은 듀오(≈50%), p03 豐崎愛生ver.는 제외 |
| `BV1Jm4y1V78W_p74` | 「为美好的世界献上爆焰！」原声集专辑 — 36.JUMP IN (TVサイズ) | 91.346s | ≈50% (듀오 예상) | 하 (audio-only 존재) | Bilibili, 74파트 OST 앨범 | 메구밍 단독 아님 → 보조. p38은 off vocal, p02 「STAY FREE (TVサイズ)」91.023s는 보컬 유무·화자 미확인(청취 필요) |
| `BV11u8q6dER4` | 【外掛中字】夏季篇广播剧「不死族・飓风之夜～泳装的季节～」(後篇) | 478.54s (7:59) | 10~20% (추정) | 하 | Bilibili, UP主 `acconce`, 2026-08-21, 설명에 공식 X 링크 + 성우阵容(惠惠：高桥李依) 명시 | 성우 9명 앙상블 → 화자 분리 필수. 10주년 공식 드라마(§10.3 `JC1d4hYerE4`)의 중字 재업로드 |
| `BV1Kv4y1Y71Z` | 【中字/素晴！】惠惠：要来一口吗？素晴手游三周年纪念剧情 | 577.706s (9:38) | 중간~낮음 | 하 | Bilibili, UP主 `殇城`, 2023-02-27 | 게임 원본 음성이나 타 화자 혼재 → 수동 검수 필요 |
| `BV1Hk4y1e7XZ` | 【4K了但好像没啥鸟用】为美好的的世界献上爆焰 ed-高桥李依 | 89.396s (1:29) | 중간~높음 | 하 | Bilibili, UP主 `缠身子`, 2023-04-13 | 4K 재인코딩 영상 편집 → 음질 원본 아님, 인증용 보조 |
| `BV1s6vYeEED9` | 【中字】高桥李依声音样本 | 197.119s (3:18) | 100% (단, **캐릭터 아님**) | 하 | Bilibili, 账号已注销, 2024-08-01, 81produce 공식 프로필 링크 | 메구밍 대사가 아닌 성우 샘플 → 화자 reference로만 활용 |
| `BV1hQ4y17783` | 【高桥李依】李依李祝大家2024新年快乐（中字） | 65.201s | 100% (단, **캐릭터 아님**) | 하 | Bilibili, 2024-01-01, 81produceofficial 유튜브搬运 | 새해 인사 → 메구밍 코퍼스 제외 |
| `BV1ET421C7Tr` | 惠惠的可爱声线❤️ | 44.767s | 미확인 | 하 | Bilibili, UP主 `真ぬ`, 2024-05-01 | 출처 불명·초단편 → 제외 권고 |

**제외 목록**

| URL/BV号 | 제목(요약) | 길이 | 제외사유 |
|---|---|---:|---|
| `BV1m84y1g72j` / `BV1gaY3e4EjR` / `BV1mM4y1h7RC` | 【AI惠惠】海阔天空 / 死一样的痛过 / 小さな恋のうた | 324.846s / 270.79s / 249.3s | AI 합성 커버 |
| `BV12yZUBfEke` / `BV1KM411L7YQ` | GPT-SoVITS 惠惠 AI음성 모델 공유 / AI惠惠 x EGOIST | 50.271s / 97s | AI 모델·합성 |
| AcFun `ac41262935` | 【AI 惠惠】ミカヅキ | — | AI 합성(AcFun 자체검색은 0건, Sogou 경유 확인) |
| `BV1rSBGYrEYN` / `BV1C7421R7uK` | 中配 第一季第三集片段 / 中文翻配 第一话(9파트) | 404.355s / 148~230s | 중국어 더빙 |
| `BV1geH46nE1E` | 【英配听力】KonoSuba S3 (11파트) | 각 ≈1420s | 영어 더빙 |
| `BV18h4y1o7FK` / `BV1Tr42177sQ` | mhr惠惠语音mod / MHWI 铳枪mod 惠惠语音 | 156.223s / 135.232s | 게임 모드 음效, 원본 대사 아님 |
| `BV12U411U73L`, `BV1bW8QzXEis`, `BV12s421K7TV`, `BV1NaLo6kE8Z`, `BV1PnYt6uEQT`, `BV17xLW6qExC`, `BV1He4y1m7cP`, `BV1xt421w7GQ`, `BV1WWuLzsERG`, `BV1LKZ4BjEvb`, `BV1Ee4y1M7ge` | 公会柜台小姐 / 实力至上主义 / アイ solo(星野愛) / Stay Alive(Re:0) / 小小恋歌(高木) / First Love / 月の温度(JELEE) / 朝日奈未来 等 | — | 타 작품·타 캐릭터(메구밍 아님) |
| 网易云 `music.163.com/song?id=457337588`, QQ音乐 `y.qq.com/n/qqmusic/song/001k9fh60LjWLN.html` | 【翻唱】おうちに帰りたい | — | 팬 커버(阿库娅·惠惠·达克妮丝)= 합성/재녹음 |

**플랫폼별 커버리지(접근성)**

- **Bilibili/b23.tv**: 유일하게 실질 후보 확보. 검색은 jina 프록시로 4회 성공했으나 CAPTCHA가 섞임, `bilisearch:`는 412. b23.tv 단축링크는 최종 BV로 리다이렉트되는 링크만 확인(별도 신규 소스 없음).
- **网易云音乐**: 웹 SPA + 검색 API가 암호화 응답(`"result":"35b174..."`) → 파싱 불가. Sogou 경유로 커버 곡만 확인 → 채택 없음. yt-dlp에 `netease:song` 등은 있으나 **검색 extractor 없음**.
- **QQ音乐**: `/w/search.html` 404, `/n/ryqq/search`는 SPA 미렌더. Sogou 경유 커버 1건과 플레이리스트(대부분 타 캐릭터)만 확인. yt-dlp `qqmusic` extractor는 있으나 **검색 미지원**.
- **AcFun**: 자체 검색 0건, Sogou 경유 AI惠惠 1건(제외).
- **贴吧 / 微博 / 巴哈姆特 / 台灣論壇 / LIHKG**: 贴吧=Baidu Security Verification(403), 微博=passport 로그인, 巴哈姆特=CF "Just a moment...", LIHKG=검색 결과 "沒有相關文章", 台灣論壇=유효 음성 결과 없음. **Baidu·360 검색도 캡차**, Sogou만 부분 성공(대부분 프로필/백과).
- **결론**: 중국어권 웹의 실질 후보는 **Bilibili `BV1as4y197x3_p2`(高橋李依ver., 198.6s, 비로그인 180k m4a)** 하나뿐이다. 업로더가 「自购音源官方PV」라 명시해 음원 출처는 공식 PV로 보이나, **청취 검증·다운로드는 하지 않았다**. 기존 §10.3(10주년 공식 오디오드라마 106.5분)·§10.4(게임 음성 52.7분)가 여전히 우선이며, 본 절은 그 보조 기록이다.

## 10. 한국어 웹 메구밍 원음 소스 조사 (2026-11-24, 읽기 전용)

**범위**: 한국어 YouTube 검색 10개 키워드 + 한국 커뮤니티 7곳 + 국내 음악 플랫폼/SoundCloud + 한국어 더빙 판별.
**결론**: 한국어 웹의 가치는 **"일본어 원음을 올린 한국 팬 채널"**과 **"라디오 회차·타임스탬프 메타"**에 있다.
한국어 더빙·AI 커버가 검색 결과의 절반 이상을 차지하므로 §9의 화자 필터를 그대로 적용해야 한다.
**실행 내용**: 메타데이터 조회만. 다운로드·추출·학습·`.pth`/학습 파일 변경 **미실행**.

### 10.1 조사 방법 및 도구

- `websearch` 도구는 **HTTP 402**로 실패 → `yt-dlp 2026.10.21 --js-runtimes node --flat-playlist/--dump-json` 및
  `r.jina.ai` → DuckDuckGo HTML 경로로 대체. Google은 r.jina.ai에서 403, Bing은 무관 결과만 반환.
- 키워드 10종 수집 결과: `메구밍 타카하시 리에` 25, `메구밍 일본어 목소리` 25, `카즈마 메구밍 일본어 원음` **0**,
  `이 세계에 축복을 메구밍cv` 25, `메구밍 캐릭터송 일본어` 25, `메구밍 라디오 일본어` 25, `메구밍 성우` 25,
  `타카하시 리에 메구밍` 25, `메구밍 일본어 한국어 더빙 비교` 25, `코노스바 메구밍 원음` 1
  → **고유 125개**. 한국 팬 채널 6곳(팀 콩듀·일본 성우 갤러리 S2·베르·코노스바·라아온충·로타스) 추가 스캔
  → 고유 82개. **중복 11개, 합계 고유 196개**.
- 원본 기록: `Z:\opencode\megumin_kr_yt.{json,tsv}`, `megumin_deep.json`, `megumin_channels.{json,tsv}`.
- 아래 "순수 高橋李依 비율"은 **제목·설명·태그·언어 메타 기반 추정치**이며, 다운로드하지 않았으므로
  **청취 검수 전제**임. 실제 사용 전 §8의 UVR + 화자 다이아리제이션 필수.

### 10.2 등급 기준

| 등급 | 기준 | 조치 |
|---|---|---|
| **S** | 순수 高橋李依 85% 이상(솔로/단독 대사·노래) | UVR 후 바로 슬라이스 가능 |
| **A** | 40~85% 또는 타임스탬프로 순수 구분 가능 | 구간 추출 또는 화자분리 후 사용 |
| **B** | 장편 라디오·합연, 20~50% | 화자분리 필수, 수동 청취 검수 |
| **X** | 화자 오염 확정 | 절대 사용 금지 |

### 10.3 S등급 — 즉시 후보

| URL / ID | 제목 | 길이 | 순수 비율(추정) | 난이도 | 출처 | 판단 근거 |
|---|---|---|---|---|---|---|
| `VDr2KzeW2eI` | Right☆eye (공식) | 4:29 | **100%** | 하 | Nippon Columbia 공식 YouTube | §8 기존 확보분. 설명에 `Right☆eye · Megumin (CV: Rie Takahashi)` |
| `uIUH09U7kmM` | 코노스바 메구밍 케릭터송 Right☆eye - 타카하시 리에 | 4:23 | **100%** | 하 | 한국 팬 `HoK` | 제목·설명에 타카하시 리에 명시, ja/en 자막, 한일 비교 검색 1위 |
| `RB_6KwxL4SM` | 메구밍 성우가 9권 컬러페이지 대사를 낭독해보았다. | 1:14 | **~95%** | 하 | 한국 팬 `haakhaak haak` | 태그 `타카하시 리에`, 설명에 니코니코 원문 `sm29143567`, language=ja |
| `LWNohNk90DM` | [일본 성우] 메구밍=에밀리아 성우가 목소리를 바꾸는 비법은? | 2:23 | **~90%** | 하 | 일본 성우 갤러리 S2 | language=ja, Outro `타카하시 리에 - How many` |
| `D3Tb6NqMmAU` | 판타스틱 데이즈 "메구밍 폭렬마법 모음"(일섭) | 0:52 | **~85%** | 하 | `왕왕으왕` | **일섭(일본어 서버)** 게임 음성 → 원음 확정 |
| `j8FSnTW7Fp4` | "오빠"라고 불러주는...메구밍?!?!! [코노스바] | 0:36 | **~80%** | 하 | 한국 팬 `라아온충` | language=ja, 코노스바 모바일 일본어 음성 |
| `-seCjL4S1bI` | 코노스바 메구밍 식사 | 0:05 | ~100% | 하 | `라프텔2번계정` | language=ja, 다만 5초로 단독 학습 가치 낮음 |
| `2Y6tL5Cvee4` | 메구밍의 샤우팅 | 0:05 | ~100% | 하 | `Garden Shadow` | 특수 발성 5초 — 보조용 |

### 10.4 A등급 — 구간 추출 / 화자분리 필요

| URL / ID | 제목 | 길이 | 순수 비율(추정) | 난이도 | 출처 | 비고 |
|---|---|---|---|---|---|---|
| `PRixStEmPJ4` | 코노스바 한/일 성우비교 | 8:44 | **5:27~6:39 (72초)만 채택** | 중 | 애니보기 좋은 날 | 설명에 타임스탬프 명시: 4:16 김예림 → **5:27 타카하시 리에** → 6:39 김채하 → 7:34 카야노 아이. **나머지 구간 전부 제외** |
| `6GKi4HOt_WA` | 오늘도 평화롭게 메구밍을 놀리는 카즈마상 | 2:21 | ~55% | 중 | 일본 성우 갤러리 S2 | 출연 타카하시 리에 + 후쿠시마 준 명시 |
| `6jnR61DDE5s` | 쥰상에겐 리에리라고 불리고 싶은 타카하시 리에 | 1:55 | ~70% | 중 | 일본 성우 갤러리 S2 | 코노스바 라디오 49회 |
| `K1xOd8pRT5A` | 메구밍을 부끄럽게 해보자 | 0:29 | ~60% | 하 | 팀 콩듀 | 라디오 1화 발췌, 태그에 타카하시 리에 |
| `tf6dbfwoRB8` | 아이를 낳고 싶은 메구밍 | 1:11 | ~60% | 하 | 팀 콩듀 | 라디오 3화 발췌 |
| `hqFmHdT92CA` | 극장판 붉은전설 메구밍 익스플로전 모음 | 3:38 | ~50~70% | 중 | 서브컬쳐 팩토리 | ja 자막 있음, 폭렬 대사 위주이나 BGM/타인 혼입 |
| `bVP9VXHlLxE` | [코노판 한글번역] 메구밍 생일 에피소드 | 3:06 | ~40% | 중 | 로타스 | 공식 일본어 게임 음성 + 한글번역 자막 |
| `M0WqYUeZdgo` | [코노스바 라디오] NTR 사연을 들은 카즈마 성우 | 2:12 | ~50% | 중 | 번역밥 | 카즈마 성우와 대화 |
| `lbrKMutGTwk` | 애니랑 똑같은 카즈마, 아쿠아 성우 | 1:28 | ~50% | 중 | 번역밥 | 1:15부터 애니 장면 |
| `KZ8s7eKrwmg` | 메구밍 일본어 한국어 더빙 비교 | 0:59 | ~50% | 하 | 베르 | 설명에 `#타카하시리에` + `#성우김예림` → 절반씩 |
| `EqQJwSDV-W8` | [이 멋진 세계에 축복을!] 메구밍 한일 보이스 | 0:12 | ~50% | 하 | 나무집주인 | 설명에 **일본어판 영상 `1GiicofH50M` 링크** → 그쪽이 순수 원음 |
| `1GiicofH50M` | (일본어판 보이스 — 링크만 확인) | 미확인 | 100% 기대 | 하 | 나무집주인 | ⚠️ yt-dlp 메타 조회 실패(`NoneType`) → **수동 재검증 필요 최우선 건** |
| `heCIfUaDiMU` | 코노스바 한국어/일본어 더빙 비교해봤는데… | 2:50 | ~40% | 중 | 오늘은뭐하지PDG | 모바일 게임 일본어 구간만 |
| `tH18QK26IOA` | 3기 논 크레딧 엔딩 영상 (KADOKAWA 공식) | 1:31 | 3인 중 1/3 | 중 | KADOKAWAanime | 아쿠아·**메구민(CV 타카하시 리에)**·다크니스 → §9.2 참조 |

### 10.5 B등급 — 장편 라디오 (화자분리 필수)

| 채널 / ID | 내용 | 길이 | 순수 비율 | 난이도 | 판단 |
|---|---|---|---|---|---|
| 팀 콩듀 `yR0kQzP1H5E`(15:00) `#1`, `ivYAGUYXxRg`(15:01) `#2`, `gCOSdJRQVg8`(16:23) `#3`, `0TGnR2LkQ6c`(16:36) `#4`, `O6B7p0ULlxc`(22:10) `#5`, `0YitBfRiPoQ`(17:09) `#7`, `ceS1qXjgTlQ`(10:48) `#6상`, `zm3dzQCUajs`(15:05) `#6하`, `9F6-5TeHUxY`(15:45) `#9`, `6JN6bXOJfWo`(17:12) `#8`, `nF_rFpD1mmY`(16:36) `#10` | 코노스바 라디오 11회분 (일본어 원음 + 한국 자막) | 합 **10,665초(약 2시간 58분)** | 25~40% | 중 | 설명에 메구밍=타카하시 리에·카즈마=후쿠시마 준 명시. 재업로드 금지 문구 있음 → 개인 연구용 취급 |
| 젤리삐 `AgqSyrOCLsQ` / `rSSyCu1E6Dg` | 코노스바 라디오 #13(아마미야 소라편) / #17(카야노 아이편) | 28:12 / 27:28 | 20~30% | 중 | 게스트 비중 높음 |
| `WuML0hStwOU` | 팀 아쿠시즈교 라디오 13-2 (아쿠아 등장) | 7:29 | ~25% | 중 | 대본 링크 `blog.naver.com/patchipatchimong/221143860167` |
| 일본 성우 갤러리 S2 (다수) | 리제로 라디오·천재왕자 라디오 클립 (예 `kmCHTAbAMZ8`, `4UtvDOQa7kM`, `Vk5rLuWG7ig`) | 18~350초 | 60~90% | 하 | **같은 성우지만 에밀리아 역할** → 메구밍 페르소나에는 후순위, 음색 참고용 |

### 10.6 X등급 — 제외 확정 (화자 오염)

| 제외 사유 | 대표 ID | 근거 |
|---|---|---|
| **AI / RVC / UTAU 합성** | `XrZBoVsIb70`, `mTUkzcAPZOs`, `Jkhzwbq5adU`, `BVBkWc80HtE`, `TZadAssBNF8`, `LZVb8LLx7Qs`, `z2Zjlk2xGMs`, `ftRyQVvFw9Q`, `hwC64BabceY`, `fgHiugx9HvU`, `IUaZ-nOk4vE`, `fTnag_4nP_U`, `dbmYQ8gtJek` | 설명에 "메구밍의 목소리를 RVC로 학습" 명시 / UTAU 발음 공유. **원음 아님** |
| **한국어 더빙·성우지망생** | `2hj3aOb4Ois`, `wn2Vqw3iWNY`, `Fw_g0q1kcA0`, `X4N_TbfMaPY`, `dRegudxIYQ8`, `Ip_PldkXdh8`, `082ngWCn9Kc`, `O6LO5oGemFo`, `QFgF4kn4vJA`, `1xU_gGm04UM`, `R1iwGCiAtHk`, `SMV5A1ObL6Q`, `qiuY7PgKfis`, `s_cGzKTrniM`, `yLgEtOCOsIo`, `fT3F2OB1fy4`, `2Cib2nOIoiM`, `5TshXxDNgLk`, `SGptuBlHLkc`, `UH-B1Zcy9Z0`, `ggz53sd0YcI`, `rcbDWsFGGtM`, `OOb4EP7v1b4`, `ZVLaPySjkBs`, `Pdu3XAV-Ujo`, `aAS-Azk5AmA`, `rojWE49IKEs`, `0gDBUGrS0E0` | 설명에 `CV.김예림`/`최승훈`/`김율`/`김채하` 또는 "더빙 연습" 명시 → **김예림=한국어 더빙 화자** |
| **다른 성우 / 다른 캐릭터** | `1roFD_8-Q0w`(연습하는 메구밍 — 화자 불명), `JzD40o0MsfU`(쿠기미야 리에), `P0dEEBCGPH0`(봇치), `8jYOsAHgOTw`·`tV-bHJPS5P4`·`ZghMseBLcWY`(호시노 아이/루비), `apQJ0VvNY5Y`(천재왕자), `GQcNE4zUQJk`·`PLsxz451Iuk`(메구리네 루카), `o1gJ9aw1qJ0`(마슈), `VtciKk33bI0`·`em8u_gLuDIw`(다크니스), `VOY7ptITl4o`(김채하), `jCaczZibBzI`(후니후라/도돈코) | 타 화자 또는 메구밍 아님. 호시노 아이는 타카하시 리에 본인이지만 **캐릭터 톤이 다름** → 후순위 |
| **비음성·기타** | `er9EAC5bHZU`(코스프레 브이로그), `w4Lo_-GmmjU`, `t6KH2omfZP8`, `diRh2qCEl0Y`, `Sc9VElOsafE`, `oF__hwh1tHg`, `wOjobeJoZzs`(language=es), `b3mD7aYGvbg`, `ypP-6eA26KA`, `tnb1ZZJkvJQ`, `0BAG1RDX3yo`, `kzJ4CfNW7i0`·`bSh6HPOGVI8`·`wLuVaWeiecM`·`0Pp5MK8Zodo`(성우 소개·나레이션) | 학습용 대사/노래가 아님 |

### 10.7 한국 커뮤니티 조사 결과

| 사이트 | 확인 URL / 단서 | 결과 | 판정 |
|---|---|---|---|
| 디시인사이드 | `gall.dcinside.com/mgallery/board/view/?id=helldiversseries&no=709489` (메구밍/아리스 음성 모드 문의) | 오디오 파일 없음 | ❌ |
| 루리웹 | `bbs.ruliweb.com/community/board/300143/read/47189554` "녹음중인 타카하시 리에 (대표 캐릭터 메구밍)" | 화자 신원 확인용 글, 음원 링크 없음 | 🔶 참고만 |
| 인벤 | `inven.co.kr/board/party/2652/484065` (메구밍 코스프레) | 음성 없음 | ❌ |
| 아카라이브 | `arca.live/b/genshin/9638040`(모나=메구밍목소리, 타 성우), `arca.live/b/aispeech/83108528`(AI 음성) | 오염 | ❌ |
| 네이버 지식iN | `kin.naver.com/qna/detail.nhn?d1id=11&dirId=11080405&docId=392510398` | 단순 질문, 음원 없음 | ❌ |
| 네이버 블로그 | `m.blog.naver.com/PostView.naver?blogId=ablue85470&logNo=220973462310`(Right☆eye 가사/듣기), `blog.naver.com/patchipatchimong/221143860167`(라디오 대본) | 임베드·대본 존재 확인. **새 단독 원음은 없음** | 🔶 재검증 |
| 티스토리 | `radibrary.tistory.com/30138`(#01), `radibrary.tistory.com/57673`(#55), `kayanong.tistory.com/1319`(Red Battle) | 라디오 회차·타임스탬프 메타로 유용 | 🔶 참고 |

**요약**: 한국 커뮤니티는 오디오를 직접 배포하지 않고 **YouTube 임베드/링크 중심**이다.
따라서 신규 음원 확보보다는 §10.5 라디오 회차의 **화자 구간 특정**에 활용하는 것이 효율적이다.

### 10.8 국내 음악 플랫폼 / 사운드클라우드

| 플랫폼 | 확인 내용 | 판정 |
|---|---|---|
| 멜론 / 지니 | "메구밍 일본어 버전" 검색에서 정식 Japanese 원음 트랙 확인 실패. 결과 대부분 YouTube·나무위키·블로그 | ❌ 채택 근거 없음 |
| SoundCloud | `soundcloud.com/dji0pyiufecm` ("메구밍") 발견 — 업로더/원음 여부 불명, RVC 가능성 배제 불가 | 🔶 재검증 전까지 제외 |
| 브금저장소 | `bgmstore.net/b/MvF4l/...` "메구밍 폭렬마법 익스플로전 풀버전 (CV. 타카하시 리에…)" — 팬 편집 효과음 성격 | 🔶 원음 아님에 가까움, 제외 |
| 공식 | `VDr2KzeW2eI` (Nippon Columbia) — 유일하게 크레딧 확정 | ✅ 채택 |

### 10.9 한국어 더빙 판별표 (오염 방지 강화)

| 배역 | 한국어 더빙 | 일본어 원음 | 근거 | 처리 |
|---|---|---|---|---|
| **메구밍** | **김예림** ⚠️ (기존 예시의 `김서영` 아님) | **高橋李依** | `PRixStEmPJ4` 설명 `4:16 CV. 김예림 / 5:27 CV. 타카하시 리에`, `082ngWCn9Kc` "성우: 김예림", `2hj3aOb4Ois` 성우 김예림 공식 샘플 채널 | 한국어 김예림 **전량 제외**, 5:27 이후만 채택 |
| 카즈마 | 최승훈 | 후쿠시마 준 | `PRixStEmPJ4` 0:00 / 0:57, `s_cGzKTrniM` | 한국어 제외, 일본어는 분리 |
| 아쿠아 | 김율 | 아마미야 소라 | `PRixStEmPJ4` 1:53 / 3:03 | 동일 |
| 다크니스 | 김채하 | 카야노 아이 | `PRixStEmPJ4` 6:39 / 7:34, `VOY7ptITl4o` | 동일 |
| 暁月めぐみん VTuber | — | 타 인물 | §8·§9 방침 | ❌ 절대 제외 |
| 원작 드라마CD 内田真礼 | — | 타 성우 | §9.1 ja.wikipedia 크레딧 | ❌ 절대 제외 |

### 10.10 결론 및 후속

1. **즉시 쓸 수 있는 한국어 웹 발견분**: `uIUH09U7kmM`(Right☆eye 팬 업로드), `RB_6KwxL4SM`(컬러페이지 낭독),
   `LWNohNk90DM`(성우 토크), `D3Tb6NqMmAU`·`j8FSnTW7Fp4`(일섭 게임 음성). 모두 메타 확인만, 미다운로드.
2. **최우선 재검증 건**: `1GiicofH50M` — `EqQJwSDV-W8` 설명에 명시된 **일본어판 전용** 영상.
   메타 조회가 실패했으므로 수동 확인 필요.
3. **가장 정밀한 컷 지시**: `PRixStEmPJ4`의 `5:27~6:39` 72초 = 타카하시 리에 단독 구간.
   앞뒤 한국어 더빙 구간을 잘라내면 즉시 순수 원음 확보 가능.
4. **한국어 검색의 한계**: 196개 고유 영상 중 다수가 AI 커버·한국어 더빙·타 캐릭터였으며,
   §9의 공식/일본 소스(konofan-audio, 10주년 오디오드라마, SONG-BOX)를 대체하지는 못한다.
   한국어 웹은 **보조 소스 + 화자 판별 근거**로 취급할 것.
5. **화자 필터 재확인**: 김예림(한국어 메구밍) 신규 제외 기준 추가. 다운로드·학습 시 §8·§9 방침과 함께 적용.
6. 이번 조사는 **읽기 전용**. 실제 다운로드·오디오 추출·`.pth` 수정은 **하지 않음**.

## 11. 일본 인터넷 라디오·공식 사이트 원본 음성 조사 (2026-11-24, 읽기 전용)

> §9(전세계 DB/범용 아카이브), §10(음악·드라마CD·게임·중국어권·한국어 웹)이 이미 있으므로 **덮어쓰지 않고 새 절(§11)**로 덧붙인다. §10.3의 10주년 오디오드라마를 이번 조사에서 교차 검증했다.
> 목표 화자는 **めぐみん=高橋李依**. 성우 **본인 토크**와 **캐릭터 연기**를 반드시 구분할 것.
> 실행 내용: 웹 조회·메타데이터·HEAD 요청만. **실제 다운로드·오디오 추출·학습·`.pth` 변경 없음.**
> 방법: `websearch`는 HTTP 402 → `r.jina.ai`→DuckDuckGo HTML, 공개 API(HiBiKi vcms / archive.org), `web.archive.org` CDX 경유.

### 11.1 핵심 발견 (요약)

1. **🏆 최고 밀도 = archive.org `konosuba_radio_202602`**: 10주년 공식 YouTube 「このすばラジオ」**復刻配信 MP3 31개 / 22.93시간**(復刻 第1~29회 21.28h + 제81·82회 1.65h). 메타 `creator=KADOKAWAanime`, 비로그인 직접 링크 HEAD 200 `audio/mpeg`.
2. **공식 라디오는 音泉이 아니라 響(HiBiKi)**: 구작 `program_id=111`(第1~54회, 41.89h), 爆焔 `360`(第1~6회, 4.65h), 현작 `363`(第55~83회, 23.99h). 퍼스널리티는 福島潤(カズマ)×高橋李依(めぐみん).
3. **직접 경로는 막힘**: 공식 복刻 YouTube 대표 영상 `2Klogr0gw9U`는 현재 **private**, HiBiKi 오디오는 CloudFront **국가 차단(403)** → 한국에서 직접 수집 난이도 **상**. 현실적 해법은 archive.org 미러.

### 11.2 소스별 비교표

| 사이트 | 에피소드/페이지 URL | 길이 | 무료/유료 | 다운로드 난이도 | 순수 비율(추정·미청취) | 근거 |
|---|---|---|---|---|---|---|
| **archive.org (미러)** | `https://archive.org/details/konosuba_radio_202602` | **31 MP3 / 22.93h** = 復刻 第01~29회 76,618.79s(21.28h) + 第81회 2,614.8s + 第82회 3,318.06s | 무료(비로그인) | **하** — `/download/...mp3` HEAD 200, 29,206,058B, `audio/mpeg` | 高橋李依 화자 **40~50%** / 메구밍 **연기** 10% 이하 | 파일명 「【復刻配信】この素晴らしいラジオに祝福を！第NN回（YYYY年M月D日配信回）」, 메타 `creator=KADOKAWAanime` |
| 10주년 공식 사이트 RADIO | `https://konosuba.com/10th_anniv/radio/` + `https://www.youtube.com/watch?v=2Klogr0gw9U` | 第1회부터 주 1회 기간 한정(2026-01-27~). 대표 영상 **private**로 길이 확인 불가 | 공식 무료(기간 한정) | **상** — jina 401 "Private video" | 동일(위 미러와 동일 콘텐츠) | 공식 페이지 문구 「2026年1月27日より毎週、第1回から YouTubeにて期間限定で配信！現在公開中！」 → 미러가 실 audio 보존 |
| 響 HiBiKi(구작) | `https://hibiki-radio.jp/description/konosuba/detail` / API `/episodes?program_id=111` | **第1~54회 본편 41.89h + 후반 추가영상 358.9분** (59 엔트리 중 실회차 54) | 무료(비로그인 `play_check` 성공) | **상** — CloudFront `ts_audio.m3u8` 403(국가 차단) | 高橋李依 40~50% / 메구밍 연기 ~10% | `program_name=この素晴らしいラジオに祝福を！`, 갱신 2016-06-23~2021-07-17, 옛 Flash 시대 페이지 |
| 響 HiBiKi(현작) | `https://hibiki-radio.jp/description/konosuba3/detail` / API `/episodes?program_id=363` | **第55~83회 31회 / 23.99h + 추가영상 213.4분**. 최신 第83회 3,425.54s + 404.04s | 공식 무료(일부 회차 유료 여부 미확인) | **상** (동일 지오블록) | 高橋李依 40~50% / 게스트 있으면 30~40% | program `id=363`, `publish_start_at=2026/03/02`, 최신 2026-10-02, ©2024 暁なつめ・三嶋くろね／KADOKAWA／このすば3製作委員会 |
| 響 HiBiKi(爆焔) | API `/episodes?program_id=360` | 第1~6회 **4.65h** (2023-04~06) | 무료 | 상 | 출연 구성에 따라 30~45% | `program_name=この素晴らしいラジオに爆焔を！` — 爆焔기는 高橋李依 공연 여부 회차별 확인 필요 |
| 響 HiBiKi(특별판) | API `/episodes?program_id=238` | 1건(2019-04-25) 「【期間限定】特別版公開中！」 | 무료 | 상 | 미확인 | 【特別版】この素晴らしいラジオに祝福を！ |
| 10주년 **오디오드라마** | `https://konosuba.com/10th_anniv/audio_drama/` (YouTube 10편) | **6,387s = 106.5분** (冬 633/707/438s, 春 682/618/658s, 夏 816/758/479s, 秋 598s) | 공식 무료 | **하** — yt-dlp | 메구밍 **연기 20~30%** / 화자 高橋李依 100%(카즈마·アクア·ダクネ스 등 4~5인 앙상블) | 설명에 「CAST めぐみん：高橋李依」 명시, 秋編前編 `P9XduNTe2Ts` 실검증. §10.3과 동일 내용 교차확인 |
| 音泉(onsen.ag) | `https://www.onsen.ag/`, `/search?keyword=このすば` → 404 | 해당 프로그램 없음 | — | — | 0 | 音泉YouTube·ニコ動 채널만 존재. `イヤホンズの三平方の定理`에 高橋李依 출연은 **성우 본인**, 메구밍 연기 아님 |
| niconico ch 『なますに!』このすばチャンネル☆ | `sm28089316`(36:55), `sm28334994`, `sm29908909`(48:47), `sm29143567`(36:35), `lv251025529`, `lv284059072` | 회차별 30~50분 | 무료(일부 생방송/로그인) | 중 | 高橋李依 100% / 메구밍 연기 **0~10%** | MC가 「めぐみん役の高橋李依さん」 본인 출연. §10 기존 표와 일치 → 음색 reference용, 대사 코퍼스 부적합 |
| アニメイトTV / 超!A&G+ / 文化放送 / ラジオNIKKEI | site: 검색 각각 0건 | — | — | — | — | `site:animatetv.com`, `site:joqr.co.jp`, `site:super-aga.jp` 모두 "No results found" → 관련 라디오 없음 |
| 高橋李依 공식/소속사 | `https://taka8rie.com/profile/`, `https://www.81produce.co.jp/actor_search/index.php/item?id=236`, `https://www.sonymusic.co.jp/artist/RieTakahashi/` | 다운로드 가능한 음성 샘플 없음 | — | — | — | 소속은 **81プロデュース**(東宝アトリエ 아님). Sony 페이지는 쿠키 안내만 렌더 → 보이스 샘플 미확인 |
| Wayback / archive.org 일반 | CDX `url=hibiki-radio.jp/description/konosuba*` | **109캡처(2016-07-05~2026-04-13)**, mp3 URL은 0건 | 무료 | 중 | — | 과거 このすばラジオ 페이지 복원 자체는 가능하나 음성은 여전히 HiBiKi API/CloudFront 의존 |
| **「此処好きラジオ」** | 정확 일치 검색 0건 | 미확인 | — | — | — | 「このすばラジオ」 오기 또는 별칭 가능성. **미해결로 유지** |

### 11.3 재현 가능한 HiBiKi API 호출 (읽기 전용)

```powershell
[Console]::OutputEncoding=[Text.Encoding]::UTF8
$h=@{'X-Requested-With'='XMLHttpRequest';'Origin'='https://hibiki-radio.jp';
     'Referer'='https://hibiki-radio.jp/';'User-Agent'='Mozilla/5.0'}
Invoke-RestMethod 'https://vcms-api.hibiki-radio.jp/api/v1/programs/search?search_param=祝福&limit=100&page=1' -Headers $h
Invoke-RestMethod 'https://vcms-api.hibiki-radio.jp/api/v1/episodes?program_id=363' -Headers $h
Invoke-RestMethod 'https://vcms-api.hibiki-radio.jp/api/v1/videos/play_check?video_id=22001' -Headers $h
```

- `X-Requested-With: XMLHttpRequest` **필수**. 없으면 403 `{"result":24,"error_message":"invalid request"}`.
- `programs/search?keyword=...`는 무시되고 72건 전부 반환 → **`search_param=`**을 쓸 것(「祝福」「高橋李依」「めぐみん」 각 1건, id=363).
- `episodes?access_id=konosuba3`는 엉뚱한 프로그램(ひなりんオンラジオ)을 반환 → **`program_id=`** 사용.
- `episodes?limit=5000`은 404, `page≥122`는 400 → 100/page 페이지네이션으로 121페이지까지 스캔함.
- `play_check` → `vms-api.hibiki-radio.jp/.../playlist.m3u8` → CloudFront `ts_audio.m3u8` → **403 ERROR: configured to block access from your country**. 즉 메타·재생목록까지는 열리되 실제 음성은 이 환경에서 못 받음.

### 11.4 archive.org 미러 실측 상세

- 구성: 復刻 第01~29회(27.9~107.2MB/화, 1,485.9~3,340.1s) + 第81회(2026-03-20)·第82회(2026-07-05). **track 번호 12·27이 중복**되므로 파일명의 「復刻配信」 여부와 회차 숫자로 구분할 것.
- 직접 링크 확인(HEAD, 다운로드 안 함): `https://archive.org/download/konosuba_radio_202602/【復刻配信】…第01回…%20%5BJBcCLJbAVkQ%5D.mp3` → **200 / 29,206,058 bytes / `audio/mpeg`**.
- 메타: `uploader=tebina119227@gmail.com`, `publicdate=2026-02-03`, `collection=hifidelity_potpourri`, `description=Konosuba radio`, `subject=Konosuba,KADOKAWA`. **팬 업로드 미러**이며 저작권은 KADOKAWA/このすば 제작위원회 → 비상업 개인 연구로만 취급하고 재배포 금지.
- `identifier:konosuba*` 119건 전수 중 라디오 음성은 이 아이템 1개뿐(나머지는 애니 동영상/_game/팬 더빙/AI 커버). 「復刻配信」 검색 33건도 실질 라디오 미러는 동일 1건.

### 11.5 화자 오염 방침 (이번 조사에서 재확인)

- 라디오는 福島潤×高橋李依 2인 토크 + 게스트(茅野愛衣=アクア, 雨宮天 등). **高橋李依는 본인으로 말하지 메구밍 연기를 하지 않음** → 메구밍 말투 코퍼스로는 부적합, **음색 reference로는 최상**.
- 게스트 구간(예: 第83회 10주년 이벤트 감상회)은 반드시 배제. 회차별 `episode_parts[].description`에 출연 진술이 있음.
- 音泉 `イヤホンズの三平方の定理`, niconico `なますに!`의 高橋李依도 모두 성우 본인 → 메구밍 대사로 오인하지 말 것.
- 기존 §8·§10 필터(暁月めぐみん VTuber / 内田真礼 원작 드라마CD / 영어 더빙 / AI 커버·리믹스 / 타 캐릭터 파트) 그대로 유지.

### 11.6 결론 및 후속

1. **연기·감정 1순위는 여전히 §10.3 10주년 오디오드라마 106.5분**(공식, CAST에 高橋李依 명시). 라디오는 **음색 보조**로만 쓸 것.
2. 라디오를 채택한다면 archive.org 미러 21.28h를 받아 **① 화자분리 → 高橋李依 클러스터 → ② 메구밍 캐릭터성 별도 판정**의 2단계가 필요. 단일 화자로 오인하면 카즈마 목소리가 섞임.
3. HiBiKi 직접 경로는 지오블록으로 실질 불가 → 미러에 의존. 공식 YouTube 복刻본도 private라 대안이 미러뿐.
4. 「此処好きラジオ」는 정확 일치 0건. 「このすばラジオ」 오기인지 확인 필요(현재까지 미해결).
5. 이번 조사는 **읽기 전용**. 다운로드·추출·학습·`.pth` 수정 **미실행**.

## 12. 일본 웹 메구밍 원음 소스 조사 — 니코니코·사운드클라우드·X·5ch·팬사이트 (2026-11-24, 읽기 전용)

> §9 = 통합 DB/범용 아카이브, §10(앞) = 일본 음악·드라마CD·게임 보이스, §10(뒤) = 한국어 웹.
> 본 절은 **일본 일반 웹(UGC 음성素材·커뮤니티·팬 사이트)** 관점의 별도 조사이며, 기존 절 번호 중복을 피해 **12**로 표기한다.

**범위**: 니코니코 코모스 / SoundCloud / pixiv / X(Twitter) / 5ch·2ch·まとめ / BOOTH·스마트폰 앱·기타 팬 사이트.
**방법**: `websearch`는 HTTP 402 → `r.jina.ai` 프록시(Yahoo! JAPAN 검색 포함), `yt-dlp 2026.10.21 --dump-json`
메타 조회, 니코니코 코모스 검색 태그/`og:` 메타 파싱. **실행 내용은 메타데이터 확인뿐**이며 다운로드·추출·학습·`.pth` 변경 모두 미실행.
**오염 필터(재확인)**: 暁月めぐみん VTuber, 원작 드라마CD의 内田真礼, 영어·한국어·스페인어 더빙,
AI/RVC/UTAU/보컬로이드 커버, 타 캐릭터(アクア·ゆんゆん·ダクネス·カズマ·星野アイ) 전량 제외.

### 12.1 🏆 신규 발견 — 니코니코 코모스의 메구밍 음성素材 (본 조사 최고 성과)

`commons.nicovideo.jp`의 태그 검색(`めぐみん`, `めぐみん ボイス`, `このすば ボイ스`)에서
**팬이 애니메이션에서 잘라 등록한 단일 화자 WAV/MP3 클립 21개(총 약 61초)** 를 확인했다.
`高橋李依` 태그가 붙은 `nc130974`가 화자 근거를 직접 뒷받침한다.

| URL(작품) | 제목 / 태그 요약 | 길이 | 형태 | 신뢰도 | 난이도 | 순도 | 비고 |
|---|---|---:|---|---|---|---|---|
| `https://commons.nicovideo.jp/works/nc130974` | 【このすば】めぐみん「最高でぇす」第4話より — **태그에 `高橋李依` 명시** | 0:02 | wav | 팬 업로드(**화자 표기 있음**) | 하 | ~100% | 가장 확실한 앵커 클립 |
| `nc128767` / `nc128768` | 我が名はめぐみん アークウィザードにして爆裂魔法を操るもの / (2) | 0:07 / 0:10 | wav | 팬 | 하 | ~100% | 자기소개·시그니처 대사 |
| `nc128818` | 我は紅魔族随一の魔法の使い手 めぐみんっ！ | 0:05 | wav | 팬 | 하 | ~100% | — |
| `nc129578` | ｲｲｯ↑ﾀｲｯ↓ﾒｶﾞｱｱｱ↑ (조회 2051) | 0:02 | mp3 | 팬 | 하 | ~100% | 감정 발성 |
| `nc129784` | やめっ…ヤメロォー！!! | 0:02 | mp3 | 팬 | 하 | ~100% | 감정 발성 |
| `nc129785` | まぁ嘘ですが | 0:02 | mp3 | 팬 | 하 | ~100% | — |
| `nc133857` / `nc133858` / `nc133859` | お願いしまーす / 身動き一つ取れません / マジです (폭렬 후 대사) | 0:01 / 0:02 / 0:01 | wav | 팬 | 하 | ~100% | 같은 업로더 시리즈 |
| `nc128764` / `nc128765` / `nc128766` | かずまかずま / 母はゆいゆい 父はひょういざぶろー / ひょいざぶろー | 0:02 / 0:05 / 0:03 | wav | 팬 | 하 | ~100% | 특수 발성 |
| `nc128769` | ちっちがうわい | 0:02 | wav | 팬 | 하 | ~100% | — |
| `nc178574` / `nc178575` | このすば２ きもちわるいです / すごくきもちがわるいです | 0:02 / 0:02 | mp3 | 팬 | 하 | ~100% | 2기 |
| `nc176894` | このすば２ ロリニート | 0:01 | mp3 | 팬 | 하 | ~100% | 2기 |
| `nc221213` / `nc221214` | エクスプロージョン デストロイヤー撃破時 / ウィズ戦時のボイス | 0:02 / 0:03 | mp3 | 팬 | 하 | ~95% | 전투 효과음 혼입 가능 |
| `nc256094` | めぐみん ハアハア あらま | 0:03 | wav | 팬 | 하 | ~100% | **하아하아(특수 발성)** |
| `nc255371` | やめろー やめないもーん (タグ: ゲーム) | 0:02 | wav | 팬 | 하 | ~95% | 게임 음성일 가능성 |

- **확인된 총량**: 21클립 / 약 61초. 분량은 작지만 감정·특수 발성(하아하아, 비명, 폭렬,self-소개)이
  기존 코퍼스의 빈칸을 메운다. **UVR 불필요(순수 음성)** 라는 점이 가장 큰 장점.
- **애매한 추가분**: `nc256097`(あーれーー あらま, 0:03), `nc256099`(ねえ あら, 0:03)는
  같은 업로더(2021-10-28)의 「このすば」 클립으로 메구밍일 가능성이 높으나 태그에 이름이 없어 **보류**.
  같은 시리즈의 `nc256100`(あくあかわいい, 0:01)은 **アクア(雨宮天) → 제외**.
- `nc245824`(駄女神アクア 号泣, 0:06, 태그에 `雨宮天`)·ダクネス/カズマ 클립 등은 타 캐릭터라 제외.
- 사이트 전체 푸터에 JASRAC/NexTone许诺番号이 표기되어 있으나, 개별 클립의 업로더 라이선스·다운로드 권한은
  **미확인**(페이지 메타에는 `all-rights-reserved` 성격). 실제 취득 시 로그인/이용규약 확인 필요.

### 12.2 SoundCloud (공식 계정 existence 확인, 대부분 제외)

| URL | 제목 | 길이 | 신뢰도 | 난이도 | 순도 | 판정 |
|---|---|---:|---|---|---|---|
| `https://soundcloud.com/taka8rie/yl7nvf97wa8g` | 気絶人形 — 업로더 **高橋李依**(공식), 설명에 「朗読/編集:高橋李依」, 2020-04-08, 38,196 views / 633 likes | 255.063s | **공식** | 하 | 100%(성우)/0%(캐릭터) | ❌ 문학 낭독(오디오북) — 메구밍 아님. 음색 참고용 |
| `https://soundcloud.com/tsuyuriame/jump-in-inver-1` | 「JUMP IN」高橋李依Ver., 2023-06-12, `all-rights-reserved`, HLS AAC 96/160k | 198.46s | 팬(출처 불명) | 하 | 🔶 높을 가능성 | ⚠️ ** 솔로 Ver. 표기 — 청취 검증 후보** |
| `https://soundcloud.com/bakaretsu/101-hikime-no-hitsuji-megumin` | 101 Hikime no Hitsuji (Megumin ver), 업로더명 `Megumin`, 2018-01-19 | 160.513s | 불명 | 하 | 🔶 미확인 | ⚠️ 공식 게임곡 재업로드로 보이나 원본 여부 미검증 |
| `trapnarelocomsadfa32/01...`, `/02...`, `/03...` | B小町 アイ(CV:**高橋李依**) `STAR☆T☆RAIN` / `サインはB` / `HEART's♡KISS` — 아이 Solo Ver. | 239.0 / 213.8 / 199.7s | 팬 | 하 | 0%(캐릭터) | ❌ 같은 성우지만 **星野アイ** → 메구밍 톤 아님 |
| `https://soundcloud.com/sawatsound/jump-in-sawat-bootleg` | JUMP IN (sawat bootleg), House 리믹스, 설명에 유튜브 원본 명시 | 86.584s | 팬 | 하 | 0% | ❌ 리믹스 |
| `box_buster/kocchi-muite-megumin` | MAD(출처 니코 `sm30525431`) | 47.066s | 팬 | 하 | 낮음 | ❌ 2차 가공 |
| `realizer_rila/megumin-shokaihan-2018rework` | Vocal(Utau) by Sironing | 176.55s | 팬 | 하 | 0% | ❌ UTAU |

- `soundcloud.com/taka8rie`의 tracks / sets / reposts는 flat-playlist 기준 **추가 항목 없음**(위 1곡만 확인).
- 검색은 `scsearch5:` 결과 제목이 콘솔에서 깨져 **ID 수집 → `--dump-json` → UTF-8 파일 기록** 방식으로 해독.
- 일괄 조회 후 SoundCloud가 HTTP 403 레이트리밋을 걸어 **추가 탐색은 중단**했다(다운로드 아님).

### 12.3 공식 스마트폰 앱 — 신규 녹음 70종 (고가치·고난이도)

| 소스 | 내용 | 신뢰도 | 난이도 | 순도 | 판단 |
|---|---|---|---|---|---|
| `https://dotapps.jp/products/jp-co-gamegate-konosuba-megumin` — **このすばアラーム ～めぐみん編～** (Gamegate Inc., 2017-06-15, ¥720, 35.01MB; [iOS id1215271034](https://itunes.apple.com/jp/app/id1215271034?mt=8) / [Android jp.co.gamegate.konosuba.megumin](https://play.google.com/store/apps/details?id=jp.co.gamegate.konosuba.megumin&hl=ja)) | 명시: 「声優**高橋李依**によるめぐみんの声」「**アプリのために録り下ろされたボイス**」「**70ものボイス**」「アニメでは聴くことができないレアなセリフ」 | **공식(라이선스 상품)** | **상** — 유료 앱 + 패키지 리버싱 필요 | **100%** 기대 | 🏆 **신규 대사 70종**. 취득 방법만 해결되면 최고 밀도 감정 코퍼스 |
| `https://konosuba.com/legend_of_crimson/special/?mode=detail&id=appli` — おしゃべりアプリ **ISEKAI** (iOS id1458592814 / Android app.isekai) | 「最新テクノロジーを使用した音声技術」로 이름을 부름. 공식 페이지가 「抑揚表現やイントネーションはアニメと異なる場合」이라고 명시 | 공식 | 상 | 🔶 가공음 | ⚠️ 원음 아님(단위 음성 결합/처리). 음색 레퍼런스로만 |

### 12.4 X / Twitter (공식 계정은 확인, 음성 파일은 미확인)

- 성우 공식: **`@taka8rie`** (高橋李依) / 애니 공식: **`@konosubaanime`** / 원작 공식: `@akatsukioffici3`.
- `@konosubaanime` 검색 스니펫에 「**めぐみん**&ダクネス ... 「このすば展」をさらに楽しめる **スペシャルボイスガイド** ... **ここでしか聞けない**2人の...」 → 공식 음성 가이드 존재. 관련 게시물:
  `https://x.com/konosubaanime/status/2108135326661193810`, `/status/2112898154580623852`, `/status/2111249588653097338`.
- 접근 시도 결과: `xcancel.com`은 **451 서비스 중단**, nitter 미러 **422**, `syndication.twitter.com/srv/timeline-profile/screen-name/Rie_Takahashi`는 **빈 응답**,
  `x.com` 본문은 **로그인 월**. → 게시물 본문/첨부 미디어 URL **확인 불가**.
- 판정: 신뢰도 **공식**, 순도는 높을 것으로 기대되나 **이벤트 한정 + 접근 난이도 상**, 미검증이므로 후순위.

### 12.5 부정 결과 — pixiv / 5ch·2ch / まとめ / BOOTH 등

| 사이트 | 확인 내용 | 결과 |
|---|---|---|
| **pixiv** | AJAX 검색 `めぐみん音声`·`このすばラジオ` = **0 Works**. `高橋李依` 태그 2355건은 전부 일러스트·만화·소설.pixiv 자체에 음성 투고 기능 없음(Vibration 종료) | ❌ 오디오 없음 |
| **5ch** | `find.5ch.net/search?q=めぐみん ボイス`(및 音声) 스레타이틀 검색은 무관 스레드(天安門·FF14·乃木坂 등)만 반환 → 검색 토큰 매칭 실패 | ❌ 유효 단서 없음 |
| **2ch.sc / まとめ** | `2ch.sc`는 Cloudflare **1005**, `matome.naver.jp`는 **DNS 해석 불가** | ❌ 접근 불가 |
| **BOOTH** | `booth.pm/ja/items/1629669` 「めぐめぐめぐみん **UTAU音源**」 = 합성 음원. 그 외 `音声素材` 태그는 메구밍 무관 | ❌ 제외 |
| **Fish Audio / Noiz AI** | 「めぐみん AIボイスジェネレーター」「Megumin voice collection」 = AI 합성 | ❌ 제외 |
| **클라우드 링크** | Google Drive / Dropbox / 직접 공유 메구밍 음성 팩 — 검증 가능한 링크 없음(§9.3과 동일) | ❌ |

### 12.6 정리 및 우선순위

1. **즉시 후보(소량·고순도)**: 니코니코 코모스 21클립 / 약 61초 — UVR 불필요, 감정·특수 발성 보강. 다만 절대 분량이 작아 주 코퍼스는 아님.
2. **최고 밀도(난이도 상)**: 「このすばアラーム ～めぐみん編～」 공식 앱의 **신규 녹음 70종**. 라이선스 상품이라 취득 경로 검토 필요.
3. **검증 필요**: SoundCloud 「JUMP IN」高橋李依Ver.(198.46s) — 솔로 표기는 있으나 업로더가 팬.
4. **이벤트 한정**: @konosubaanime의 このすば展 보이스 가이드 — 계정은 공식, 접근은 로그인 벽.
5. **무성과**: pixiv·5ch·2ch·まとめ·BOOTH·AI 보이스 사이트 — 신규 원음 없음. 기존 §9(konofan-audio 수백 클립)·§10(SONG-BOX/오디오드라마)가 여전히 주력.
6. 이번 조사도 **읽기 전용**. 오디오 다운로드·추출·학습 및 `.pth`/학습 파일 변경은 **하지 않음**.

## 13. 한국어 발음 주입 파이프라인 — 실제 실행·측정 (2026-11-24)

**결론: 기술적으로 동작. 발음(자음)은 오히려 선명해짐. 음색은 index_rate를 높여야 메구밍 쪽으로 감.**

### 환경 구축 (완료, Applio env 무변경)
- `I:\code\MeloTTS\` (GitHub clone) + `I:\code\melotts_env\` (별도 venv)
- 설치 함정 4가지 해결: (1) `pip install melotts` 빌드 실패 → git clone + `-r requirements.txt` + `pip install -e . --no-deps`,
  (2) `pkg_resources` 누락 → `setuptools<81` 다운그레이드, (3) unidic 사전 → `python -m unidic download`(526MB),
  (4) Windows g2p → `pip install eunjeon`.
- `from melo.api import TTS` → `TTS(language='KR', device='auto')` 정상. 호출은 Applio env 파이썬에서 `sys.path`로 rvc import.

### 발음·음색 측정 (4문장, 40k mono → RVC `meguminV2d_e420`, f0=rmvpe, index=0.3)
| 문장 | 스펙트럼 유사도(TTS 대비) | 자음대역(1.5~6k) 보존율 | 중심 변화 |
|---|---:|---:|---|
| basic | 0.966 | 1.20 | 2777 → 3120Hz |
| mega(하르마겓돈) | 0.918 | 1.19 | 2326 → 2656Hz |
| korean_songs | 0.936 | 1.36 | 3197 → 3448Hz |
| consonants(받침·경음) | 0.962 | 1.31 | 3612 → 3600Hz |

- **발음**: 자음 대역이 1.19~1.36배 **증가** → RVC가 자음을 뭉개지 않고 선명히 유지. 유사도 0.92~0.97로 원본 발음 형태 보존. ✅

### index_rate A/B — 메구밍 레퍼런스(Right☆eye 솔로) 대비 스펙트럼 거리
| index_rate | dist_to_TTS | dist_to_Megumin | centroid |
|---:|---:|---:|---:|
| 0.00 | 0.0399 | 0.0919 | 3065Hz |
| 0.30 | 0.0410 | 0.0913 | 3104Hz |
| 0.50 | 0.0416 | 0.0908 | 3149Hz |
| 0.75 | 0.0444 | 0.0889 | 3230Hz |
| **1.00** | 0.0509 | **0.0841** | **3391Hz** |
- 참고: 메구밍 레퍼 centroid=**3526Hz**, MeloTTS 원본=**2777Hz**.
- **높을수록 메구밍 색에 수렴**(거리 0.0919→0.0841, 중심 3065→3391Hz). 단 1.0도 3526Hz엔 못 미침 → 음색 완전 일치는 한계, **0.75~1.0 권장**.
- ⚠️ 스펙트럼 프록시 지표일 뿐 **실제 청취 검수 미실행**. 자연스러운 억양·감정은 미검증. 다음 단계에서 귀로 확인할 것.
- 산출물: `I:\code\melotts_env\test_out\{basic,mega,korean_songs,consonants}_{40k,megumin}.wav`, `ab_idx{0,30,50,75,100}.wav`.
  스크립트: `test_korean_pipeline.py`, `convert_and_analyze.py`, `ab_index_test.py`.

## 11. 영어권·서구 웹 메구밍 원음 재검색 (2026-11-24, 읽기 전용)

> §9 = 통합 DB/니코니코, §10 = 일본 음악·드라마CD·게임 + 한국어 웹, §9.7 = 중국어권.
> 본 절은 **영어권 검색어·영어 업로더·서구 플랫폼** 담당이며, 기존 §8의 화자 오염 방침을 그대로 적용했다.

**범위**: YouTube 영어/일본어 mixed 검색 26쿼리, 주요 채널 7곳 전체 스캔, archive.org fielded search 12쿼리,
SoundCloud, BTVA, Reddit, 4chan, Tumblr, Dailymotion, Vimeo, Odysee, Twitch clips.
**실행 내용**: 메타데이터(`yt-dlp --dump-json` / `--print` / `--flat-playlist`, HTTP `metadata` API) 조회만.
**다운로드·오디오 추출·학습·`.pth`/학습 파일 변경 모두 미실행.** `websearch`는 HTTP 402로 사용 불가 →
`webfetch` + `r.jina.ai` 프록시 + yt-dlp 2026.10.21(`--js-runtimes node`)로 대체.
PowerShell 콘솔의 한/일 깨짐은 표시 문제뿐이며 원본 TSV는 UTF-8이다.

### 11.1 YouTube — 규모 및 중복 제거

- 원시 **920행** → ID 기준 dedupe **558개** → 기존 58개 ID와 **20개 중복**, **신규 538개**.
- 자동 필터(메구밍 관련 + 오염 키워드 제외) 통과 **175개**.
- 원본/가공 기록: `Z:\opencode\yt_global_raw.tsv`, `yt_global_dedup.tsv`, `yt_candidates.md`, `filter_yt.py`.

**순도**는 제목·설명·태그·채널·language 메타 기반 **추정치**(미청취). **난이도 하** = 공개 영상 yt-dlp 직접 추출 가능,
**중** = 다인 화자/게임 UI/편집 처리 필요, **상** = 유료·지역제한·로그인 필요.

| Video ID | 제목(약칭) | 길이 | 순수 高橋李依 비율(추정) | 난이도 | 언어/출처 | 제외사유·비고 |
|---|---|---:|---:|:---:|---|---|
| `3AwWp8C-uAQ` | Fantastic Days Character Voices Megumin (CV: Rie Takahashi) Part 2 Costumes | 267s | 80~95% | 하 | ja / Alex Risi | **영어권 검색 최고점(19점)**. 메구밍 보이스 전용 |
| `RavjmTkr16Q` | Fantastic Days Gallery Character Voices Megumin | 507s | 75~90% | 하 | ja / Alex Risi | CV 명시.画廊 보이스 모음 |
| `DifOliYeUSI` | Fantastic Days Victory Animation Megumin | 1277s | 60~80% | 중 | ja / Alex Risi | 승리 연출 반복 → 구간 중복 가능 |
| `CtYrUGju07A` | Fantastic Days Character Episode Megumin From P3 To P4 (Final) | 792s | 40~60% | 중 | ja / Alex Risi | 스토리 → 타 화자 혼입 |
| `yPwqrwBQsLs` | Fantastic Days Character Episode Megumin From P1 To P2 | 654s | 40~60% | 중 | ja / Alex Risi | 위와 동일 |
| `SqIkoYn9JYg` | Fantastic Days Failure Megumin | 37s | 90~100% | 하 | ja / Alex Risi | 실패 보이스 짧은 클립 |
| `T7TpITOF3WU` | Fantastic Days Character Voices Megumin — Halloween | 75s | 85~95% | 하 | ja / Alex Risi | 할로윈 한정 보이스 |
| `q8cC4XASQYA` | Fantastic Days Character Voices Megumin — Santa | 56s | 90~100% | 하 | ja / Alex Risi | 크리스마스 한정 |
| `r5Fm5yXTefc` | Fantastic Days Victory Animation Megumin — Halloween | 65s | 80~95% | 하 | ja / Alex Risi | 한정 승리 연출 |
| `vfDG0xMBYF4` | Fantastic Days Victory Animation Megumin — Santa | 52s | 80~95% | 하 | ja / Alex Risi | 한정 승리 연출 |
| `ZNC1n2ipAmA` | Fantastic Days Character Episode "Come Eat with Me 1" (NO UI) | 114s | 50~70% | 중 | ja / Alex Risi | 2인 대화 → 상대 화자 분리 |
| `cvvJ4Oy2p64` | Konosuba Ultimate Attack Megumin Explosion (CV: Rie Takahashi) | 29s | **95~100%** | 하 | **language=ja 실측** / Alex Risi | 기술 발동 짧은 클립. 메타 확정 |
| `KqZw0HUVh-8` | Rie Takahashi[megumin] chanting explosive magic without looking | 40s | **95~100%** | 하 | **language=ja 실측** / sakamithi | 주문 낭독. 태그 `konosuba` |
| `MEobLlHi4bc` / `fho2PcxhD_I` / `Z2cS6TmSqnk` / `7WbNalhARQQ` | Ultimate Attack Megumin (Railgun / Explosin / Can de Riel / Forbidden) | 24~36s | 90~100% | 하 | ja / Alex Risi | **특수 발성 4종 세트**. 짧아도 음색 커버리지에 유용 |
| `PLxl4Vhu2y0` | Takahashi Rie's longest improvised explosion chant [ENG] | 176s | 70~85% | 중 | **language=ja 실측** / Poyo subs | 태그 `高橋李依,このすば`. 단 설명에 "opening voice Kayano Ai" → 도입부 다크니스 주의 |
| `jiPFSrvBG-o` | Takahashi Rie Megumin ASMR.... KONOSUBA | 179s | 25~40% | 중 | **language=ja 실측** / The Translator | 4인 캐스트(高橋/福島/茅野/雨宮) → 화자분리 필수 |
| `azn7H8DOKYY` | Rie Takahashi is truly Megumin \| Konosuba Live 2021 Part 2 | 491s | 20~30% | 중 | **language=ja 실측** / Seiyuu Fansub | 5인 출연 퀴즈. 설명에 공식 라이브 원본 링크 명시 |
| `-vTqulpKWLY` | KonoSuba Live 2022 \| Live Reading by MEGUMIN (CV: TAKAHASHI RIE) | 536s | 30~40% | 중 | **language=ja 실측** / Seiyuu Fansub | 3인 낭독. 한국어 웹 §10의 공식 오디오드라마와 별개 |
| `FwYjgo-Iryw` | [Eng Sub] When Ais meets Megumin and Aqua \| Character Story 2 | 385s | 30~50% | 중 | **language=ja 실측** / Seiyuu Fansub | 게임 풀보이스 + 영어 자막 |
| `0bvcD_3nR2w` | 【伝説の始まり】高橋李依×福島潤 初生放送 | 495s | 40~50% | 중 | **language=ja 실측** / 我が名はめぐみん！ | 성우 본인 토크 위주, 메구밍 연기 비중 낮음 |
| `bE0sTUFSQfM` | KonoSuba stage at AnimeJapan2024 [ENG SUB] | 1088s | 15~25% | 중 | **language=ja 실측** / Arucan | 다인 스테이지. 원본 라이브 링크 설명에 명시 |
| `Ln9hz_FmeRg` | KonoSuba! ED FULL "JUMP IN!" (Sub Español/Romaji/English) | 227s | ≈50% | 중 | **language=ja 실측** / AngelOBRSK | 듀오(めぐみん+ゆんゆん). p2 단독 ver. 활용 권장 |
| `9W8eg_fH4Ic` | Konosuba Anime vs Voice Actress, Takahashi Rie says "That's disgusting" | 31s | 40~60% | 하 | **language=ja 실측** / Henry Translate | 애니↔성우 비교 짧은 클립 |
| `IttztrDdyl4` | The Voice Behind Megumin came up with the EXPLOSION chanting?! | 103s | 40~60% | 중 | **language=en-US** / RK ANIME | **나레이션 영어**. 일본어 원음 클립만 추출해야 함 |
| `jiPFSrvBG-o` 외 The Translator 28건 | 성우/이벤트 자막 클립 모음 | 30~600s | 20~60% | 중 | ja / The Translator | 채널 전체 28건 확보, 대부분 다인 |

### 11.2 YouTube 채널별 스캔 (신규 소스 발굴)

영어 검색으로는 안 잡히는 채널을 **채널 단위로 전체 조회**해 신규 ID를 대량 확보했다.
`Z:\opencode\yt_channels_raw.tsv`(1,968개 고유 영상), 필터 결과 `yt_channels_filtered.md`.

| 채널(ID) | 조회 수 | 필터 통과 | 특징 |
|---|---:|---:|---|
| Alex Risi Chan Gamer (`UCHJXikesJlpFQxaozsPqb8Q`) | 913 | 28 | **Fantastic Days / Valkyrie Connect×Konosuba** 캐릭터 에피소드·보이스·승리연출 대량. 제목에 `(CV: Rie Takahashi)` 명시 → 신뢰도 높음 |
| Seiyuu Fansub \| RK ANIME (`UC9ln1UZVDLvhet8iEaxUPjw`) | 500 | 77 | 공식 라이브/퀴즈/캐릭터 스토리에 **영어 자막**. `language=ja` 확인. 다인 화자 |
| 我が名はめぐみん！ (`UCVi6nEmUWaSH2hIVj0ySCFg`) | 202 | 202 | **전량 메구밍/高橋李依 관련**. 아프레코·生放送·감정 클립. 한국어 웹과 중복 일부 |
| Erina Radio (`UCTUKUt_Q0O39WeN8lRz2gZQ`) | 500 | 16 | 라디오 포르투갈어 업로드. 오디오는 일본어 원음이나 언어 메타가 포르투갈어 |
| Henry Translate (`UCEzi8iM6OPM053efig-x9Tw`) | 235 | 54 | 짧은 자막 클립. 주문 낭독·애니vs성우 비교 등 |
| The Translator (`UCu_pkoSryiHfyffwjp34kZQ`) | 28 | 2 | 타카하시 리에 ASMR 등 |
| Sakamithi (`UCUTZJ3ba2innKn_u_Q8GOVg`) | 3 | 1 | 폭렬마법 주문 클립 |

**채널 스캔 신규 고점 예시**: `Fzzuxdo1ya4`(726s, Character Episode P5 Fantastic and Oedo Final),
`GjqAxi17Ei8`(724s, P5 and Oedo No UI), `ffndRtkuCRE`(645s, Valkyrie Connect×Konosuba Historia,
CV: Rie Takahashi), `OaY4beo7jlc`/`dhVtzHr1Msk`(각 726s/619s, 발렌타인 스토리),
`1Wq4bRaVgTs`(Valkyrie Connect 스페인어 더빙 → **제외**), `u_xKi14NVQo`(171s, 애프레코 현장 애드리브 주문,
`language=ja`·공개 `sm` 계열). 전체 목록은 `yt_channels_filtered.md` 참조.

### 11.3 SoundCloud — 메타 실측 신규 후보

r.jina.ai 경유 검색(427 tracks / 35 playlists / 40 people) 후 **yt-dlp `--dump-single-json`로 길이·업로더 실측**.
SoundCloud는 yt-dlp extractor가 있어 별도 로그인 없이 메타 확인이 가능했다(다운로드는 안 함).

| URL | 제목 | 길이(실측) | 순수 高橋李依 비율 | 난이도 | 언어/출처 | 판정 |
|---|---|---:|---:|:---:|---|---|
| https://soundcloud.com/bakaretsu/right-eye | Right☆eye | **268.819s** | **100%** | 하 | ja / 업로더 `Megumin` | ✅ **S등급**. 기존 `VDr2KzeW2eI`(268s)와 동일 곡의 SC 사본. 태그 `Anime` |
| https://soundcloud.com/v-kh-i-229911625/little-adventurer-megumin | Little Adventurer (Megumin Version) | **198.705s** | **~95~100%** | 하 | ja / 업로더 `Vũ Khải`, 태그 `Nhạc Nhật` | ✅ **S등급**. `ちいさな冒険者 -めぐみん ver.-` 추정 |
| https://soundcloud.com/fukuryuuen/jump-in | JUMP IN | **198.889s** | ≈50% | 하 | ja / 업로더 `1` | ⚠️ 듀오(高橋+豊崎). 메구밍 ver. 별도 필요 |
| https://soundcloud.com/bakaretsu/chiisana-boukensha-off-vocal | Chiisana Boukensha -off vocal ver- | 196.670s | **0%** | — | / `Megumin` | ❌ 반주만 → 제외 |
| https://soundcloud.com/bakaretsu/the-first-layer | The First Layer | 118.048s | **0%** | — | / `Megumin` | ❌ **Made in Abyss OST** (설명에 명시). 업로더 이름만 메구밍 → 제외 |
| https://soundcloud.com/yuminightcore/wanna-go-home-konosuba-ss2-ed-aqua-x-megumin-x-darkness | Wanna Go Home (Nightcore) | — | 0% | — | / `yuminightcore` | ❌ 나이트코어 리믹스 + 3인조 |
| https://soundcloud.com/avivrahadyan/rezero-kara-hajimeru-isekai-seikatsu-ending-2-full-stay-alive-by-emilia-rie-takahashi | Stay Alive (Emilia) | — | 0% | — | / エミリア(CV.高橋李依) | ❌ 같은 성우, **에밀리아 캐릭터** → 메구밍 페르소나 오염 |

### 11.4 archive.org — 기존 §9에서 누락된 솔로 MP3 3종 신규 발견

fielded query(`title:`/`creator:`/`description:`/`subject:`/`mediatype:audio`) 12종, 고유 522 아이템,
오디오 숏리스트 511건. 메타데이터를 직접 조회해 **각 곡의 보컬 크레딧을 확인**했다.

| item / 직접 파일 | 곡 | 길이 추정 | 순수 高橋李依 | 난이도 | 근거 |
|---|---|---:|---:|:---:|---|
| `konosuba-ending-song` → `03.あの日のままのぼくら -めぐみん ver.-.mp3` (9,854,077 B) | あの日のままのぼくら めぐみん ver. | ~191s | **100% 솔로** | **하** | subject에 `Megumin (CV: Rie Takahashi)` 명시 |
| `konosuba-ending-song-2` → `03.ちいさな冒険者 -めぐみん Ver.-.mp3` (8,255,614 B) | ちいさな冒険者 めぐみん Ver. | ~180s | **100% 솔로** | **하** | subject에 `Megumin (CV: Rie Takahashi)` 명시 |
| `Konosuba-ending-song-4` → [직접 링크](https://archive.org/download/Konosuba-ending-song-4/03.%E3%83%9E%E3%82%A4%E3%83%BB%E3%83%9B%E3%83%BC%E3%83%A0%E3%83%BB%E3%82%BF%E3%82%A6%E3%83%B3%E2%80%90%E3%82%81%E3%81%90%E3%81%BF%E3%82%93%20ver..mp3) (8,644,630 B) | マイ・ホーム・タウン めぐみん ver. | ~188s | **100% 솔로** | **하** | subject에 `Darkness (CV: Ai Kayano) Megumin (CV: Rie Takahashi) Aqua (CV: Sora Amamiya)` |
| `kono-subarashii-sekai-ni-bakuen-wo-ed1-jump-in-cocc-18108` → `02 - Jump In -Megumin Ver.-.mp3` (6,659,772 B) | JUMP IN めぐみん Ver. | 198s | **100% 솔로** | **하** | 기존 §9 #6의 4곡 MP3 item과 동일 계열. 직접 파일명 확인 |

직접 링크 형식: `https://archive.org/download/<identifier>/<URL-인코딩된 파일명>`.
`01.-jump-in` / `01.-jump-in_202508`은 이미 §8·§9에 기록됨(24bit 96kHz FLAC, めぐみん Ver. 포함).
`kono-lucky-trigger-...`(ランラン☆エクスプロージョン)도 §9 기록과 일치.

**archive.org 제외**: `KonoSubarashiiSekaiNiShukufukuWoDramaCD{1,2}Vietsub`(베트남어 더빙),
`aqua-cv-sora-...-wanna-go-home`(3인조), `KonoSubaOST2020`(BGM 중심, 보컬은 36번 short Ver.뿐),
`bbb-179-konosuba-...`(영어 팟캐스트 "Baka! Baka! Baka!" — 일본어 원음 아님),
`korewa-eden-lil-eden-the-megumin-rap`(팬 밈 랩), `xxx_20211231`(스팸).

### 11.5 BTVA / DB 판별

- **BTVA** `https://www.behindthevoiceactors.com/characters/KonoSuba/Megumin/` 확인 →
  Japanese = **Rie Takahashi**, 등재 타이틀 **8개**: Isekai Quartet the Movie(2022), KonoSuba Legend of
  Crimson(2021), KonoSuba Love for this Tempting Attire(2020 game), Isekai Quartet 2(2020),
  KonoSuba Labyrinth of Hope(2019 game), Isekai Quartet(2019), KonoSuba TV(2019),
  KonoSuba Judgment on this Greedy Game(2017 game). **Erica Mendez / Cristina Vee는 English dub → 전량 제외.**
- 게임 3종(2017/2019/2020)은 TV·극장판과 음성이 겹치지 않는 **신규 대사 가능성**이 높다.
  다만 §11.1·§11.2의 Fantastic Days 게임 보이스와는 별작품이며, 실제 음성 확보 경로는 미확인.
- **ANN**(`animenewsnetwork.com/encyclopedia/people.php?id=129761`)은 `Just a moment...` captcha 차단 →
  BTVA + ja.wikipedia +日本コロムビア 공식 크레딧으로 대체(§10.5와 동일 결론).

### 11.6 서구 플랫폼별 커버리지 (대부분 부정 결과)

| 플랫폼 | 확인 내용 | 판정 |
|---|---|---|
| **Reddit** | 직접 접근 403 → DuckDuckGo `site:reddit.com` 색인으로 우회. `r/Megumin`(105xhqa, h7r1a5, fsec0o), `r/Rie_Takahashi`(am1l8f, cebew0), `r/seiyuu`(nzn4o8) 등 **토론 스레드만** 존재. 오디오 파일 없음, 전부 YouTube 링크 인용 | ❌ 신규 음원 없음 |
| **4chan** | `site:4chan.org megumin voice` 검색 결과 0건 | ❌ |
| **Tumblr** | 팬아트·fancast·픽션·게임 뉴스만. `sweetness-pop`의 Rie Takahashi 역할 목록, `demilypyro`의 "Hu Tao와 메구밍 같은 성우" 농담 등 → 오디오 없음 | ❌ |
| **Dailymotion** | `x8prbvb`(Megumin Explosion 3:46), `x3srilf`(0:54), `x5tpr3v`(애니 2기 9화 도청 장면 0:26) 등은 **자막/클립**. 나머지는 주술회전 伏黒恵·메가맨 등 무관 | ❌ 오염/가치 낮음 |
| **Vimeo** | 라이브 월페이퍼, AMV, 기타 베이스 커버, 2기 OP 커버, 애니 클립뿐 | ❌ |
| **Odysee** | 전부 YouTube 재업로드(게임 모드·밈·해설). 독립 음원 없음 | ❌ |
| **Twitch clips** | 색인상 2건(`7b928d510bb0eb7c`, `MistyWonderfulMoonPeteZarollTie-NdsVxsL2hguLlP-2`)이나 제목·메타 미확인, 스트리머 클립 추정 | 🔶 미확인·후순위 |
| **파일 공유/팬사이트** | 검증 가능한 메구밍 음성 팩 직접 링크 없음(§9.3 결론과 동일). 저작권·오염 위험으로 미접근 | ❌ |

### 11.7 영어권 제외 확정 (화자 오염)

- 영어 더빙 **Erica Mendez**(KonoSuba TV/영화), **Cristina Vee**, 기타 영어/스페인어/포르투갈어 더빙 일체.
- **暁月めぐみん VTuber**, **内田真礼**(원작 드라마CD), **김예림**(한국어 더빙, §10.9) — 기존 방침 유지.
- **AI 커버·RVC·UTAU·GPT-SoVITS·나이트코어·Bass Boosted·리믹스·팬 랩** 전량 제외.
- 같은 성우의 **에밀리아(Re:Zero)·타카기상·호시노 아이·마슈** 역할 — 음색 참고용으로만, 메구밍 코퍼스 제외.
- "same voice as", "Japanese voice sounds like", "voice actor comparison" 계열 영상 — 비교·나레이션용이라 제외.

### 11.8 우선순위 및 후속

1. **최우선(즉시)**: archive.org 솔로 MP3 3종(`あの日のままのぼくら` / `ちいさな冒険者` / `マイ・ホーム・タウン`
   めぐみん ver.) — 로그인·DRM 없이 직접 링크, 각 ~3분, **순수 100%**.
2. **차순**: SoundCloud `bakaretsu/right-eye`(268.819s), `little-adventurer-megumin`(198.705s) —
   기존 S등급 9곡과 음색이 겹쳐 확인용/백업으로 적합.
3. **특수 발성**: Alex Risi의 Ultimate Attack 4종 + `cvvJ4Oy2p64` / `KqZw0HUVh-8` / `PLxl4Vhu2y0`
   — 24~176초 주문·폭렬 클립. 기존 코퍼스에 없는 짧은 감정 발성 보강.
4. **게임 보이스 대량**: Fantastic Days 캐릭터 보이스/에피소드 28건(Alex Risi) + Seiyuu Fansub 77건.
   단 다인 화자 → §8의 UVR + 다이아리제이션 + 수동 청취 필수.
5. **확인 필요**: BTVA 게임 3작품(2017/2019/2020)의 실제 음성 확보 경로, Twitch clip 2건.
6. **결론**: 영어권 웹의 실질 기여는 **"솔로 캐릭터송 직접 링크(archive.org/SoundCloud)"**와
   **"게임 보이스·자막 라이브의 대량 ID"** 두 갈래다. §9의 `konofan-audio`(수백~수천 일본어 대사 WAV)와
   §10의 공식 오디오드라마 106.5분을 대체하지는 못하지만, **노래·감정 발성 커버리지**는 가장 크게 넓혀준다.
7. 이번 조사는 **읽기 전용**. 다운로드·오디오 추출·`.pth`/학습 파일 수정은 **하지 않음**.
   실제 채택 시 §8·§9의 화자 오염 방침과 저작권(비상업 개인 연구용)을 재확인할 것.

**원본 기록 파일**: `Z:\opencode\yt_global_raw.tsv`, `yt_global_dedup.tsv`, `yt_candidates.md`,
`yt_channels_raw.tsv`, `yt_channels_filtered.md`, `archive_results.md`, `archive_shortlist.md`,
`archive_key_details.md`, `archive_extra.md`, `verify_meta.tsv`, `filter_yt.py`, `filter_channels.py`,
`archive_search.py`, `archive_files.py`, `archive_key.py`, `archive_extra.py`, `verify_meta.py`.

> 편집자 주: 위 §11(영어권)은 §13 뒤에 붙은 **번호 중복**이다. 내용은 유효하며, 아래 §14가 최신 실측 결과다.

## 14. rtvc 감정·쉰 목소리 전달 테스트 + 수집 원본 음질 감사 (2026-11-24)

### 14.1 쉰/아픈 목소리는 rtvc에서 **재현되지 않음** (실측)
`I:\code\rtvc\_vocal_state_test.py` — 실제 음성(32.56s)에 지터·섐머·대역잡음을 가해 쉰/아픈 상태를 합성,
rtvc 엔진(`Engine.prepare`+`convert`, 20ms hop)으로 변환 전후 비교.

| 상태 | IN HF(2~8k/0.2~2k) | OUT HF | IN HNR | OUT HNR |
|---|---:|---:|---:|---:|
| clean | 0.449 | 0.672 | -1.6dB | -3.3dB |
| 쉰(hoarse) | 0.871 | **0.587** | -1.7dB | **-3.2dB** |
| 아픈/숨소리 | 1.178 | **0.614** | -1.7dB | **-3.1dB** |

→ 입력은 HF가 2.6배 벌어졌지만 출력은 **0.59~0.61로 수렴**. HNR도 전부 -3dB 근처.
**원인**: engine.py 216~261행 — HuBERT(내용) + FCPE(F0) + 화자임베딩만 net_g로 넣고 HiFi-GAN이 **파형을 재합성**.
원본의 성대 떨림·잡음·숨소리 정보는 인코딩 단계에서 버려짐. `protect`(0.33)도 유성 프레임엔 미적용이라 살릴 수 없음.

### 14.2 음정·말속도는 부분 전달, 크기는 전달 안 됨 (`_vocal_state_test2.py`)
| 상태 | IN f0 | OUT f0 | IN rms | OUT rms |
|---|---:|---:|---:|---:|
| clean | 165Hz | 175Hz | 0.250 | 0.068 |
| 저음(-3) | 136Hz | 160Hz | 0.260 | 0.067 |
| 고음(+3) | 191Hz | 210Hz | 0.229 | 0.081 |
| 빠르게 1.4x | 287Hz | 222Hz | 0.212 | 0.087 |
| 2배 크게 | 165Hz | 173Hz | 0.500 | **0.069** |
| 0.3배 작게 | 165Hz | 178Hz | 0.075 | **0.068** |

→ **F0 방향은 추종**(감정 억양 일부 전달)하지만, **크기는 완전히 정규화**(0.066~0.087로 수렴).
즉 "외침/속삭임"의 음량 차이는 사라지고 음정 차이만 남는다.

**결론**: rtvc는 **"메구밍 톤으로 깨끗하게 다시 말하는" 변환기**다. 쉰/아픈/허스키 상태를 그대로 옮기려면
`.pth`를 바꿔도 안 되고, 입력단에 상태를 넣는 별도 파이프라인(예: 변환 후 AWGN/성대 떨림 인위 주입, 또는
상태별 화자 임베딩 분리 학습)이 필요. 단 실시간 지연·음질 트레이드오프 존재.

### 14.3 수집 원본 59개 파일 감사 (`I:\code\megumin_source_audit.py`)
다운로드 완료: **59파일 / 1.85GB** (S 9·30.5분, A 11·43.7분, B 13·716.6분, C 25·471.6분, 미분류 1).

**음질**: 전부 48kHz stereo MP3. 대부분 200~272kbps로 양호, 클리핑 광범위 없음.
단 S등급은 peak 1.02~1.21로 **마스터링이 뜨거워 학습 전 정규화 필요**.
문제 파일: `QmL4IZROIuI`(112kbps·무음 41%·스펙트럼 0), `h24N22xKzLI`(130k), `jXmA2RhGros`(144k), `SWQn6GnL07E`(145k).

**순수도 재판정 (제목 기반, 청취 전)** — 초기 ID 등급보다 실제가 더 좋음:
- **순수 솔로 ~11곡 / 약 39.5분**: S 9곡 + `NAy3UJPeJ24`(Right☆eye by Megumin CV表기) + `NnEwu34_W9o`(めぐみん[高橋李依]) + `ARCHIVE_01.JUMP IN`.
- **듀오/3인조 ~10곡 / 43분**: 33~50% → UVR+화자분리 필수.
- **공식 10주년 오디오드라마 7편 / ~80분**: 메구밍 연기 20~30% → 약 20분.
- **このファン 게임보이스 7편 / ~130분**: 메구밍 집중 타이틀, 50~100% (검수 필요).
- **라디오 13개 / 11.9시간**: 高橋李依 40~50%이나 **본인 토크**라 캐릭터 말투로는 부적합, 음색 레퍼런스용.

**즉시 제외 권고**: `UlSw3epLgZ4`([Sub Indo] VN Drama CD = 内田真礼 원작), `J1PHIQ3O6yU`(ドラマCD集 = 원작),
`11vUcGfYWwE`/`EI0L8OYBgjc`/`U1Ikk-_gpTs`(**ドラマCD風** = 팬 제작, 高橋李依 미확인),
`bBAxWhh4B3A`/`ixOg1lh3Zpo`/`HVYIc9URN2M` 등 성우本人 이벤트(캐릭터 연기 아님).
상세: `E:\megumin source\_logs\audio_audit.json`, `I:\code\megumin_audit_utf8.txt`.

## 15. 샘플레이트·음역·음색 일치도 최종 실측 (2026-11-24)

### 15.1 40k 유지 확정 (원본에 20k 초과 정보 없음)
`I:\code\megumin_bandwidth.py` — S등급 8곡 스펙트럼 실측. 전곡 **20kHz 초과 에너지 0.000%**
(YouTube→MP3 로우패스 20k). -60dB 차단 16.9~20.0kHz, 99.9% 에너지 6.8~16.7kHz.
→ 40k(나이퀴스트 20k)가 원본 정보를 100% 보존. 48k/60k/72k는 넣을 정보가 없음.
Applio 정식 config도 32/40/48k뿐(`D:\ApplioV3.2.9\rvc\configs\`). rtvc가 출력만 48k로 리샘플하는 건 장치 호환용.

### 15.2 f0_max=1100 포화 아님 (기존 추정 정정)
`I:\code\megumin_f0_range.py` — FCPE로 S등급 8곡 실측:
F0 p50 174~386Hz, p95 392~577Hz, p99 444~663Hz, **최대 952Hz**. >1100Hz = 0.00%.

→ **정정(§15.7 추가 조사 반영)**: "라벨 포화 자체"는 틀렸지만 **더 중요한 문제가 있었음**.
RVC는 F0를 mel 스케일 256칸 coarse 라벨로 양자화(`f0_mel_max = 1127·ln(1+1100/700) ≈ 1064`, 칸폭 ≈4.16 mel).
현재 모델 학습 F0 분포(`logs\megumin_clean\f0_voiced\`): p50=354Hz, p95=522Hz, **p99=571Hz → 라벨 162번**,
max=1042Hz(라벨 247)는 소수 outlier. 즉 **163~256번(약 37%)이 미학습 embedding** →
고음 입력 시 모델이 처음 보는 라벨을 받아 출력 붕괴(묵음/잡음/음색 튐). 이게 진짜 고음 문제의 원인.
새 UVR 샘플도 p99=664Hz(라벨 181)라 19칸 개선뿐, 182~256은 여전히 미학습 → 현 데이터로 학습해도 해결 안 됨.
**해결책**: f0_max를 800~900Hz로 낮춰 256칸을 실제 음역에 재분배해 재학습,
또는 고음 구간 전용 데이터(archive.org FLAC 솔로곡·10주년 오디오드라마) 대량 확보 필요.

### 15.3 현재 모델은 **노래 데이터**로 학습됨
`D:\ApplioV3.2.9\logs\megumin_clean\`: 총 700초(11:40), 284클립, `lead` 142 + `harm` 142
(= 리드보컬/하모니), contentvec, speakers_id=2, 40k. → `meguminV2d_e420.pth`는 **노래 음색 기준**으로 학습됨.

### 15.4 노래 음색 vs 모델 음색 — **일치함** (반주 오염이 오해 유발)
`I:\code\megumin_timbre_check.py`(원곡)에서는 MFCC 0.61로 불일치처럼 나왔으나,
`I:\code\megumin_timbre_check2.py`로 **UVR 보컬 8곡**(`E:\megumin source\_vocals\`)으로 재측정:

| 레퍼런스 | MFCC(코사인) | LTAS | 대역에너지 |
|---|---:|---:|---:|
| 말하기_게임보이스 | 0.968 | 0.793 | 0.457 |
| 말하기_캐릭터스토리 | 0.986 | 0.968 | 0.648 |
| UVR 보컬 4곡 | 0.938~0.973 | 0.785~0.893 | 0.459~0.724 |
| UVR 보컬 평균 | 0.957 | 0.873 | 0.512 |

→ **모델은 말하기(0.96~0.99)와 노래(0.94~0.98) 둘 다 잘 일치.** 앞선 0.61은 원곡의 반주가 만든 오해.
UVR 처리: `I:\code\megumin_uvr.py`, 모델 `mel_band_roformer_kim_ft2_unwa.ckpt`(audio_separator, CUDA 미지원 CPU 모드, 곡당 55~100초).
결과 8파일 / 289MB. `audio_separator`는 반환 경로가 상대경로 + ☆→? 치환 → glob으로 실제 파일 찾아야 함.

### 15.5 같은 성우도 말하기 vs 노래는 다름 (자연스러운 차이)
말하기 vs 깨끗한 UVR 노래: MFCC 0.966~0.980, LTAS 0.667~0.963, 대역에너지 0.986~0.997.
MFCC는 비슷하나 LTAS(장기평균스펙트럼)에서 차이 — 성우 본인의 발성 모드 차이. 모델 오류 아님.

### 15.6 ⚠️ 한국어 TTS→RVC 경로의 저역 몰빵 (모델 아닌 소스 문제)
`I:\code\melotts_env\test_out\` 대역에너지 [100-500, 500-2k, 2-5k, 5-10k] Hz:

| 파일 | 대역에너지 |
|---|---|
| MeloTTS KR 원본(`basic_raw`) | [0.923, 0.061, 0.005, 0.004] |
| 같은 것 RVC 변환(`basic_megumin`) | [0.783, 0.193, 0.009, 0.011] |
| MeloTTS KR 원본(`mega_raw`) | [0.831, 0.157, 0.008, 0.001] |
| 같은 것 RVC 변환(`mega_megumin`) | [0.483, 0.498, 0.016, 0.002] |
| **메구밍 레퍼런스(UVR 평균)** | **[0.219, 0.613, 0.123, 0.032]** |

→ RVC가 고역을 늘려 **오히려 개선**하지만 레퍼런스와는 아직 차이 큼. 원인은 MeloTTS KR 소스.
`melo.api.TTS(language='KR')`의 `spk2id = {'KR': 0}` — **화자 1개뿐**이라 소스 교체 불가.
F0도 TTS 원본 206~218Hz → RVC 출력 198~209Hz로 메구밍 실제(300Hz 근처)보다 낮음(rtvc 실시간 pitch=4로 보완).
한국어 발음은 살리되 음색을 맞추려면 **TTS 출력단 EQ/하이패스 전처리** 또는 **다른 한국 TTS 엔진** 검토 필요.

### 15.7 저역 보정 완료 + 재학습 가치 판정 (학습 안 함)
`I:\code\melotts_env\fix_lowband.py` — 피치 +6반음(포먼트 유지, `librosa.effects.pitch_shift`)
+ 주파수도메인 EQ(20~80Hz -60~-30dB, 250Hz -12dB, 2~4k +4~5dB).

| 샘플 | 원본 대역에너지 | 보정 후 | F0 |
|---|---|---|---|
| basic_raw | [0.923,0.061,0.005,0.004] | [0.220,0.611,0.118,0.018] | 213→296Hz |
| mega_raw | [0.831,0.157,0.008,0.001] | [0.198,0.623,0.164,0.012] | 217→302Hz |
| korean_songs | [0.814,0.160,0.010,0.007] | [0.133,0.677,0.139,0.016] | 208→289Hz |
| **메구밍 레퍼런스(UVR)** | — | **[0.190,0.627,0.136,0.033]** | ~300Hz |

→ **레퍼런스에 거의 정확히 일치.** `_fixed.wav` 생성됨. scipy에 `shelf_filter` 없어 주파수도메인 보간으로 구현.

**재학습 가치 판정: ❌ 없음** (`I:\code\f0_compare_train_vs_new.py`)
현재 모델 학습 F0(`logs\megumin_clean\f0_voiced\` 284클립) vs 새 UVR 보컬 8곡:

| 구간 | 기존 학습 | 새 샘플 | 차이 |
|---|---:|---:|---:|
| p05 | 101Hz | 255Hz | +154Hz (새 데이터가 더 좁음) |
| p50 | 354Hz | 364Hz | +10Hz |
| p95 | 522Hz | 532Hz | +10Hz |
| p99 | 571Hz | 664Hz | +93Hz |
| max | **1042Hz** | 1006Hz | −36Hz (감소) |

→ 상단은 p99 +93Hz뿐이고 최고음은 감소, 하단은 154Hz 축소. 음색은 이미 MFCC 0.94~0.98로 일치.
§7의 48k 재학습 퇴행 기록과 함께 **기존 `meguminV2d_e420` 유지가 최적**으로 판정. 학습 미실시.

### 15.8 음역 확장 재학습 (2026-11-24, 사용자 최종 결정으로 진행)
위 15.7 판정과 별개로 사용자가 **"고음역 및 저음역 때문에 하는건데. 걍 지금 남은 거 다 학습 돌려"** 로 최종 결정 → 미학습 라벨 구간을 채우는 방식으로 40k 미세조정 진행.

**데이터** (`I:\code\setup_range_train.py`):
- `D:\ApplioV3.2.9\logs\megumin_range40k\` 생성. 검증 통과 `E:\megumin source\_train_final\wavs\` 3,874클립 + **기존 280클립(음색 앵커) 전부 포함** = **4,154클립 / 321.8분**.
- `sliced_audios`(40k), `sliced_audios_16k`, `f0`, `f0_voiced`, `extracted` 모두 4,154개. filelist 4,156줄(mute 2 포함). sid는 전부 `lead` → `get_sid()` 버그(§3)로 sid=0 통합.
- config는 40k 기존값 그대로. **f0_min=50 / f0_max=1100 유지** (extract.py의 `FeatureInput`도 1100 하드코딩, 1300 상향은 피치 체계 흔들림으로 보류). `learning_rate`만 `1e-4 → 5e-5`로 인하.
- 특성 추출 실측: RMVPE 102.84초 + ContentVec 67.53초 (RTX 3060, 8 cores, cuda:0).

**⚠️ 결정적 호환 버그: export pth의 weight-norm 키**
- 기존 `meguminV2d_e420.pth`(`weight`, 457 tensors)를 raw G ckpt로 바로 쓰면 `verify_checkpoint_shapes()`가 `RuntimeError`로 종료.
- 원인:Applio 3.2.9의 `Synthesizer`가 `torch.nn.utils.parametrize`를 쓰는데 state_dict 키는 `dec.ups.0.parametrizations.weight.original0/1`, export본은 `dec.ups.0.weight_g/weight_v`. 문자열 치환(`weight_g→original0`, `weight_v→original1`)으로도 매칭 실패 — 저장 시점의 torch 버전 차이로 **parametrize 적용 여부 자체가 다름**.
- **해결**: `logs\megumin_range40k\config.json`의 `c.model`로 `Synthesizer`를 인스턴스화 → raw `f0G40k.pth`(`model`, 560 tensors, strict 로드 OK)를 기반으로 하고 거기에 export본 457개를 **원본 키 그대로** 덮어씀(457/457 매칭) → strict 로드 통과 → `{'model': out}`으로 저장. `enc_q.*` 103개는 40k 베이스에서 유지.
- 산출물: `rvc\models\pretraineds\custom\G_meguminV2d_e420.pth` (560 tensors). 참고 스크립트 `I:\code\fix_g_pretrain.py`.
- ⚠️ 최초 시도했던 `weight_g/weight_v → parametrizations.*` 치환 방식(`fix_g_pretrain.py` 초안)은 ** SKIP 다수 발생** → 폐기. 아래 검증 명령으로 반드시 strict 체크할 것:
  ```
  env\python.exe -c "sys.path.insert(0,r'D:\ApplioV3.2.9');sys.path.insert(0,r'D:\ApplioV3.2.9\rvc\train'); from rvc.lib.algorithm.synthesizers import Synthesizer; from utils import HParams; ...; g.load_state_dict(ckpt, strict=True)"
  ```
- §2의 "export본은 raw에 덮어쓰라"는 원칙은 유지, 단 **키 변환 없이 그대로 overlay**해야 함.

**학습 명령** (`I:\code\run_range_training.py`):
```
env\python.exe core.py train --model_name megumin_range40k --vocoder HiFi-GAN
 --total_epoch 10 --save_every_epoch 5 --save_only_latest False --save_every_weights True
 --batch_size 4 --sample_rate 40000 --gpu 0 --pretrained True --custom_pretrained True
 --g_pretrained_path rvc\models\pretraineds\custom\G_meguminV2d_e420.pth
 --d_pretrained_path rvc\models\pretraineds\hifi-gan\f0D40k.pth
 --index_algorithm Auto --checkpointing False --overtraining_detector False
```
**학습 실측 (2026-11-24)**: 4,154클립/batch 4 → **1,041 step/에포크, 약 7분/에포크**. 10 에포크 약 70분.
⚠️ shell `timeout=600000`(10분)으로 백그라운드 실행하면 epoch 1 직후 **SIGTERM(exit 143)**으로 잘림 → **`timeout=7200000`(2시간) 이상 필수**.
sid `lead` 변환 에러는 §3 버그의 무해한 폴백(sid=0 통합). 로그가 4,000줄 넘게 쏟아지므로
`Where-Object { $_ -match 'epoch=|training_speed=...' -and $_ -notmatch 'speaker ID' }` 로 필터할 것.

**학습 완료 (2026-11-24 19:08:07, exit 0)**: 10 에포크 / 10,410 step, 최저 loss 3.224, 재개 로그 `I:\code\range_train_resume.log`.
산출물: `logs\megumin_range40k\megumin_range40k_10e_10410s.pth`(52.68MB), 5e본(52.67MB), `G_10410/D_10410.pth`, **`megumin_range40k.index`(30.13MB, 학습 종료 시 자동 생성)**. 원본 `meguminV2d_e420.pth` 보존.

**검증 결과 — 신규 모델 채택 확정** (`I:\code\compare_old_new_model.py`, `I:\code\verify_range_ext.py`):
- 음색 유지: 기존 vs 신규 MFCC **0.999**, LTAS 0.998~1.000, 대역에너지 0.984~1.000 (4개 한국어 입력).
- UVR 원음 대비는 basic/자음 개선, 나머지 동일~미세 하락. 퇴행 없음.
- 음역 재현(원본 클립 대비, F0 캐시 `f0_voiced\lead_*.npy` 상위/하위 5개씩):
  | 구간 | 모델 | MFCC | LTAS | F0유사 | F0 p50 (원본) |
  |---|---|---:|---:|---:|---|
  | 고음 | 기존 | 0.989 | 0.939 | 0.843 | 585Hz (685) |
  | 고음 | **신규** | **0.998** | **0.990** | **0.850** | **705Hz (685)** |
  | 저음 | 기존 | 0.730 | 0.782 | 0.436 | 141Hz (83) |
  | 저음 | **신규** | **0.953** | **0.948** | **0.461** | **70Hz (83)** |
  - 기존 모델은 저음 83Hz를 141Hz로 튀게 하고 p95 253→682Hz로 붕괴. 신규는 70Hz/166Hz로 재현.
- ⚠️ `gamevoice_f0_scan.npy`의 경로 basename은 최종 학습셋 파일명(`VOICE_/FLAC_/SONG_` ID)과 **매칭 불가** → 음역 검증은 추출된 F0 캐시를 직접 스캔할 것.
- index_rate 0.3~1.0 유지.

**최종 배포 반영**: `I:\code\rtvc\config.json`에 `model_pth` = 새 10e 모델, `index_path` = 새 `megumin_range40k.index` 지정(기존 `"pitch":4, "index_rate":0.3, "protect":0.33, "f0_method":"fcpe"` 유지). 범용 모델 1개 요구 충족. rtvc 프로세스는 실행 중이 아니어서 즉시 반영됨(경로 존재 검증 완료).

**한국어 파이프라인 통합 검증** (`I:\code\test_final_pipeline.py`, rtvc 조건 pitch=4/fcpe/index=0.3/protect=0.33):
| 입력 | 모델 | 대역에너지(100-500/500-2k/2-5k/5-10k) | F0 p50 |
|---|---|---|---|
| basic_raw_fixed | 기존 | 0.336/0.609/0.039/0.013 | 365Hz |
| basic_raw_fixed | **신규** | 0.406/0.547/0.031/0.013 | 380Hz |
| mega_raw_fixed | 기존 | 0.222/0.727/0.043/0.006 | 370Hz |
| mega_raw_fixed | **신규** | 0.286/0.673/0.030/0.010 | 431Hz |
- 신규는 저역 에너지↑ + F0↑ — 저음 재현 개선 방향과 일치. 음색은 위 MFCC 0.999로 보존 확인됨.
- ⚠️ 두 모델 모두 UVR 레퍼런스 대비 2~10kHz 고역이 크게 부족(기존 모델도 동일). 원인 규명은 아래 §15.9 참조.

### §15.9 고역 손실 병목 위치 실측 + 대안 TTS 조사 (2026-11-24)
**밴드 에너지 실측** (`I:\code\diagnose_band_bottleneck.py`, 9밴드 정규화, STFT n_fft=8192):
| 소스 | 250-500 | 500-1k | 1-2k | 2-4k | 4-8k | 8-12k |
|---|---:|---:|---:|---:|---:|---:|
| UVR 메구밍 원음(4곡) | 0.116~0.305 | 0.269~0.394 | 0.222~0.343 | 0.026~0.134 | 0.012~0.120 | 0.007~0.060 |
| MeloTTS KR raw | 0.313~0.342 | 0.051~0.131 | 0.011~0.026 | 0.004~0.007 | 0.001~0.002 | 0.001~0.006 |
| MeloTTS `_fixed` (현재 입력) | 0.188~0.215 | 0.451~0.497 | 0.115~0.173 | **0.094~0.144** | 0.030~0.035 | 0.002~0.013 |
| RVC 기존 출력 | 0.217~0.284 | 0.370~0.426 | 0.284~0.291 | **0.031~0.044** | 0.018~0.022 | 0.002~0.007 |
| RVC 신규 출력 | 0.276~0.343 | 0.411~0.529 | 0.149~0.197 | **0.020~0.022** | 0.021~0.022 | 0.002~0.007 |

- **결론: 고역 손실은 TTS가 아니라 RVC 생성 단계.** `_fixed` 입력은 2-4k가 0.094~0.144로 UVR 레퍼런스 범위(0.026~0.134) 안인데, RVC를 거치며 0.02~0.04로 3~5배 감소. TTS를 바꿔도 이 병목은 해결 안 됨.
- MeloTTS KR raw는 100-250Hz가 49~61%로 극단적 저역 편중(고유 특성). `fix_lowband.py`는 `pitch_shift(+6반음)` + 로그주파수 EQ(150Hz -16dB / 4kHz +5dB)로 이를 보정 중. 현재 EQ는 이미 충분히 고역을 살림.
- `protect`(현재 0.33)는 `pipeline.py:476`의 pitch-feature 블렌딩 파라미터이며 **고역 필터가 아님**. 고역 조절은 net_g/HiFi-GAN(40k) 생성 분포 또는 index_rate, 후처리 EQ 영역.

**대안 TTS 샘플레이트 조사** (공식 config 실측):
| 모델 | 샘플레이트 | 한국어 | 음성 클로닝 | 비고 |
|---|---|---|---|---|
| **MeloTTS KR (현재)** | **44,100Hz** (`melo/configs/config.json`, `mel_fmax=null`) | ✅ | ❌ 고정화자 | VITS. 저역 편중은 EQ로 보정 가능 |
| **Fish Speech S2-Pro / Drama 3** | **44,100Hz** (`modded_dac_vq.yaml`) | ✅ (~100개국어) | ✅ 10~30초 | MeloTTS와 동급 최광대역. S2-Pro 4B / Drama3 35B-A3B → 3060 12GB엔 부담 |
| CosyVoice3 / 2 | 24,000Hz (`cosyvoice2.yaml`, `fmax:8000`) | ✅ | ✅ 제로샷 | 감정/속도/볼륨 instruct. 대역은 MeloTTS보다 좁음 |
| F5-TTS | 24,000Hz (`F5TTS_Base.yaml`) | ✅ 파인튠 존재 | ✅ | 자연스러움 우수, 대역 좁음 |
| GPT-SoVITS | 32,000Hz | ✅ | ✅ | 음역/노래 커뮤니티 표준 |

- **대역만 기준으로는 MeloTTS(44.1k)가 이미 최상위-tier.** Fish Speech만 동급. 나머지는 24~32k로 더 좁음 → 단순 교체는 고역恶화.
- TTS 교체가 의미 있는 경우는 대역이 아니라 **한국어 발음 자연도 / 감정·피치 제어 / 메구밍 음성 직접 클로닝**(Fish Speech, CosyVoice3)일 때뿐. 단, 타사 TTS 클로닝은 기존 RVC 모델 대비 음색 일치도 리스크가 큼(음색 양보 금지 요구와 충돌).

### §15.10 음색 보존형 저~고역 커버 방법 실측 (`I:\code\test_timbre_safe_methods.py`)
UVR 8곡 평균 레퍼런스 기준, 입력 `basic_raw_fixed.wav`, rtvc 조건(pitch=4/fcpe/protect=0.33), 신규 10e 모델:

| 방법 | 2~12kHz 에너지 합 | MFCC 유사도 | LTAS 유사도 | F0 p50 |
|---|---:|---:|---:|---:|
| **현재 (index 0.3)** | 0.053 | 0.987 | 0.982 | 365Hz |
| index 0.5 | 0.061 | 0.989 | 0.984 | 366Hz |
| index 0.7 | 0.092 | 0.988 | 0.985 | 369Hz |
| **index 1.0** | **0.117** | 0.992 | **0.987** | 367Hz |
| index 0.3 + shape EQ 1.0 | 0.106 | 0.995 | 0.981 | 355Hz |
| **index 1.0 + shape EQ 0.5** | **0.173** (레퍼런스 0.179) | **0.993** | 0.983 | 367Hz |
| index 1.0 + shape EQ 1.0 | 0.243 (과boost) | 0.995 | 0.977 | 367Hz |

- **최적: `index_rate=1.0` + LTAS shape-EQ strength 0.5.** 실제 학습셋(4,154클립) index에서 메구밍 음색feature를 가져와 고역을 복원하므로 음색 손실 방향이 아니라 **음색 일치도가 오히려 개선**(MFCC 0.987→0.993). 고역 에너지가 레퍼런스 0.179에 거의 도달(0.173).
- `index_rate`만 1.0으로 올려도 고역 2.2배(0.053→0.117), MFCC/LTAS 동시 개선, F0 변화 없음. **가장 리스크 낮은 1차 조치.**
- ⚠️ LTAS EQ는 **절댓값 레벨이 아니라 스펙트럼 '모양'만** 맞춰야 함. `gain = ref_ltas - cur` 그대로 쓰면 UVR 원음과 출력 간 약 10dB 레벨 차이 때문에 전 대역 균일 -6dB가 걸려 밴드 비율이 그대로임(초기 버그). 반드시 `gain -= np.mean(gain)` 후 ±6dB 클램프.
- EQ 강도 1.0은 고역 0.243으로 레퍼런스(0.179)를 초과, LTAS 하락 → 0.5 이하 권장.
- 저역은 이미 충분(출력 250-500Hz 0.276~0.343 vs 레퍼런스 0.116~0.305). 문제는 고역뿐이었음.
- 보코더 48k(`f0G48k.pth`)는 아키텍처가 달라 40k 학습 가중치 직접 로드 불가. 재학습은 음색 리스크 → 비권장.
- 신경망 대역확장(AudioSR 등)은 HF 환각으로 음색 변질 위험 → 비권장.

### §15.11 ⚠️ index_rate=1.0 발음 회귀 — 위 §15.10 추천 정정
Whisper-small 한국어 CER 실측(`I:\code\final_path_report.py`, 4문장) 결과, 스펙트럼 유사도만 보고 index 1.0을 추천한 것은 **잘못됨**:

| 경로 | 평균 CER |
|---|---:|
| MeloTTS 원본 (RVC 전) | **0.080** |
| ApplioRVC index 0.0 | **0.187** |
| ApplioRVC index 0.3 (현재) | **0.223** |
| ApplioRVC index 1.0 | **0.490** ❌ |
| rtvc index 0.0/0.3 (오프라인 모의) | 0.453 / 0.455 ❌ |
| rtvc index 1.0 | 3.291 (Whisper 환각 루프) ❌❌ |

- index_rate가 오르면 고역 에너지는 늘지만 **자음이 파괴**됨(index 1.0에서 `별→결`, `사랑→살아나`, `깎고 찢고→다코지코`). MFCC는 여전히 0.99로 음색은 유지되나 **한국어 음소 정확도가 급락**.
- 경로 간 MFCC 유사도는 index 0.0/0.3/1.0 모두 0.988 → rtvc 오프라인 모의의 CER 열화는 음색 차이가 아니라 **OLA 청크 경계 아티팩트 + 앞쪽 ~40ms 오프셋**에 Whisper가 민감한 것(사람 청취엔 영향 적을 수 있음).
- **결론: index_rate는 0.3 유지(또는 0.0~0.3). 고역은 index가 아니라 출력단 완만 EQ(strength 0.5)로 복원할 것.**
- rtvc 실시간 경로는 config상 `highpass_hz=150`, `lowpass_hz=7500`, `tilt_min_db=2.0` 필터가 추가로 걸림 → 저역/고역 커버 요구와 충돌. 전대역 원하면 lowpass 12000+, highpass 60 이하로 조정 필요.

### §15.12 필터 완화 실측 — 위 예측은 틀렸음 (`I:\code\verify_filter_fix.py`)
`highpass 150→60`, `lowpass 7500→12000` 적용 후 CER/밴드에너지 재측정:

| 조건 | 평균 CER | 60~150Hz | 2~4kHz | 4~8kHz |
|---|---:|---:|---:|---:|
| 필터 미적용 (오프라인 모의) | 0.455 | 0.0010 | 0.0126 | 0.0079 |
| **새 필터 hp60/lp12k** | 0.455 | **0.0012** | 0.0126 | 0.0079 |
| 구 필터 hp150/lp7.5k | **0.443** | 0.0004 | 0.0130 | 0.0071 |
| ApplioRVC index 0.3 (참고) | 0.223 | 0.0001 | 0.0104 | 0.0065 |

- **필터를 풀어도 CER·고역 모두 거의 변하지 않음.** 출력 자체에 복원할 고역 에너지가 없음(rtvc 2~4kHz 0.0126 vs Applio 0.0104 — 오히려 rtvc가 더 높음). config 필터가 병목이라는 앞선 예측은 기각.
- 구 필터가 CER 0.443으로 미세하게 더 나은데, 통계적 유의성은 낮음. 새 필터는 저역 60~150Hz만 소폭 증가 → 요구사항(전대역) 관점에서는 유지하되 효과는 제한적.
- **진짜 원인은 config 필터가 아니라 rtvc 엔진 출력 자체의 스펙트럼 분포 + OLA 청크 경계 아티팩트.** rtvc는 150~250Hz에 0.179 monopoleLike 몰림(Applio 0.132), 500~1kHz는 0.333(Applio 0.393)로 분포가 다름. MFCC 0.988은 전체 형태 유사도일 뿐 세부 밴드는 차이가 큼.
- 따라서 발음(CER 0.45) 개선은 (1) rtvc 엔진 추론 경로를 Applio 파이프라인과 일치시키거나, (2) 실시간 경로를 포기하고 Applio 오프라인을 주 경로로 쓰는 두 갈래뿐. TTS 교체는 마지막 수단.

### §15.13 fp32 전환 실측 — 정밀도도 원인 아님 (`I:\code\test_prec_isolated.py`)
Applio `pipeline.py:488`은 `feats.float()/pitchf.float()`(fp32), rtvc `engine.py:98`은 `precision=fp16` 차이가 유력해 보였으나:

| 정밀도 | basic | mega | korean_songs | consonants | 평균 CER |
|---|---:|---:|---:|---:|---:|
| fp16 | 0.375 | 0.643 | 0.350 | 0.625 | **0.498** |
| fp32 | 0.312 | 0.714 | 0.450 | 0.833 | **0.578** ❌ |

- **fp32가 오히려 더 나쁨.** 정밀도 원인 기각. (단, CUDA graph + 슬라이딩 noise 상호작용으로 수치 변동 있음 — `CUDA_LAUNCH_BLOCKING=1` 켜고 문장별 엔진 격리 시 fp16도 0.455→0.498으로 상승)
- fp32는 graph 캡처 시 `Indexing.cu` device-side assert가 간헐적으로 터짐 → 실시간 안정성도 떨어짐.
- **진짜 차이는 OLA 구조**: Applio는 전체 발화를 한 번에 변환, rtvc는 400ms 윈도우를 20ms hop으로 밀어 **20겹 오버랩** 후 크로스페이드. 청크마다 HuBERT/F0/noise 문맥이 달라 겹치는 구간 위상이 어긋나고 Whisper가 자음을 못 알아듣음. `engine.py:179-198` 주석에도 이 문제 인식 + sliding noise로 완화 중이나 잔존.
- 따라서 1번(엔진 일치)은 **가능은 하지만 정밀도 변경으로는 안 되고 OLA 구조 자체를 뜯어야 함** = 지연/안정성 재설계 수준. 빠른 시도거리: `xfade_ms 8→2`, `window_ms 400→600~800`, `hop_ms 20→30~40` (겹침 수 감소).
- window 스윕 결과(`I:\code\sweep_window.py`): 400ms 0.465 / 600ms 0.499 / 800ms 0.494 / 1000ms 0.590 → **윈도우를 늘려도 개선 없음.** OLA 문맥이 주범이 아니라 **`pitch=4`가 주범**이었음.

### §15.14 RVC 발음 병목 = pitch=4 확정 (`I:\code\sweep_rvc_params.py`)
실제 운영 입력은 `basic_raw.wav`가 아니라 `basic_raw_fixed.wav`(+6반음 + EQ). 그 기준으로 스윕:

| 조건 | 평균 CER |
|---|---:|
| MeloTTS `_fixed` 원본 | 0.103 |
| **pitch=0, protect 0.33, index 0.3** | **0.150** ✅ |
| pitch=2 | 0.255 |
| pitch=4 + protect 0.10 | 0.240 |
| pitch=4 + index 0.0 | 0.280 |
| **pitch=4 (현재 운영)** | **0.310** ❌ |

- **pitch 4→0 만으로 CER 0.310→0.150 반 토막.** protect/index 미세 조정보다 압도적.
- 트레이드오프 (`I:\code\verify_pitch0_timbre.py`): pitch=0은 MFCC 0.966(vs 0.969), F0 298Hz(vs 387Hz), 고역 0.054(vs 0.077) → **발음은 살지만 고음 음역 손실.**
- 입력단 +10반음(`I:\code\test_combo_semis10.py`)은 실패: 입력 자체 CER 0.25~0.43으로 붕괴, RVC 거치면 0.56~2.21. `librosa.pitch_shift`가 자음을 파괴.
- **남은 해법: RVC pitch=0으로 깨끗한 발음 확보 후, 출력단에서 +4반음 시프트** — 음색 feature는 이미 메구밍으로 변환된 뒤라 자음 보존 가능. 미검증.
- apply 시 rtvc config도 `pitch=4→0` + 출력단 시프트로 동일 적용해야 함(나중 작업).

### §15.15 RVC 최종 확정: pitch=0 + 출력단 asetrate +3반음 (`I:\code\test_output_shift.py`)
RVC pitch=0 출력에 +3~5반음 시프트 비교:

| 방법 | CER | F0 | MFCC(vs UVR) |
|---|---:|---:|---:|
| pitch=0 (시프트 없음) | **0.150** | 322Hz | 0.966 |
| librosa +3 | 0.271 | 380Hz | 0.989 |
| librosa +4 | 0.388 | 404Hz | 0.989 |
| **asetrate +3** | **0.171** | **376Hz** | **0.984** ✅ |
| asetrate +4 | 0.348 | 396Hz | 0.983 |
| asetrate +5 | 0.186 | 421Hz | 0.983 |

- **최종: `pitch=0` + 출력단 ffmpeg `asetrate=<sr*1.1892>,aresample=<sr>` (+3반음).**
  - 현재 운영(pitch=4) 대비 **CER 0.310→0.171 (45% 개선)**, F0 387→376Hz(거의 유지), MFCC 0.969→0.984(음색 오히려 개선).
  - librosa pitch_shift는 자음을 재파괴(CER 0.27~0.39) → asetrate(단순 리샘플링)만 사용.
  - +4는 이상치(비단조), +3이 발음/음색/F0 균형 최적.
- **RVC 측은 이걸로 완결.** rtvc는 실시간이라 ffmpeg 배치 시프트 불가 → pitch=0 적용 + GPU 실시간 시프트 별도 구현 필요(다음 단계).

### §15.16 rtvc에 pitch=0 이식 실패 (`I:\code\test_rtvc_pitch0.py`)
rtvc config를 `pitch=4→0`으로 바꿔 `_fixed` 입력으로 측정:

| 항목 | 결과 |
|---|---:|
| pitch=0 CER | **0.917** ❌ (pitch=4 대비 급악화) |
| F0 | 265~284Hz |
| 전사 | "오토빌외...", "너갔..." 등 완전 붕괴 |

- RVC에서 통한 `pitch=0`이 rtvc에서는 **정반대**로 작용. rtvc는 자체 OLA/CUDA graph + sliding noise 경로라 Applio `pipeline.py`와 F0 처리 의미가 다름(engine.py:201 `pitch_scale_t`가 그래프 상수로 캡처됨).
- **rtvc는 pitch=4 유지가 정답.** config 복구 완료.
- 결론: RVC 해법(pitch=0+출력 시프트)은 **rtvc에 그대로 이식 불가.** rtvc는 별도 경로(engine.py의 pitch_scale_t + OLA 재설계)로 접근해야 함. 사용자가 rtvc는 나중 처리로 지정 → 여기서 중단.

### §15.17 rtvc 한국어 발음 **근본 해결** — 전체 문맥 스트리밍 배치 모드 (2026-11-25, 최종 확정)

#### 근본 원인 (확정)
- rtvc 기존 경로는 **400ms 청크마다 HuBERT/FCPE 를 독립 추정** + **홉마다 새 random noise**.
  같은 음소가 윈도우 내 위치별로 20번 다르게 해석되어 OLA 크로스페이드에서 자음이 뭉개짐.
- 결정적 실험: 동일 모델/입력에서
  - 전체 문맥 `BatchEngine` (reflect 400ms + 전체발화) → CER **0.215** (Applio 0.207 와 동일)
  - 400ms 창만 쓰는 OLA → CER **1.000** (기존 rtvc 와 동일)
  - 단일 청크 MFCC 는 0.979~0.996 으로 음색은 정상 → **음색 문제가 아니라 문맥/위상 문제**.
- 즉 pitch/index/필터가 아니라 **추론 구조**가 원인이었음. §15.16 의 "pitch=0 이식 실패"도 같은 원인의 파생 증상.

#### 실패한 접근 (모두 기록)
| 시도 | 결과 |
|---|---|
| zero context padding (`ctx_ms=200`) | CER 0.929 (HuBERT 가 0 패딩에 깨짐) |
| `emit_back` 오프셋 스윕 (0~300ms) | 최고 0.720, 전사 자체가 hallucination |
| `feat_cache` (프레임 캐시) | CER 0.798~3.5, 오히려 악화 |
| 실제 past + reflect future 스트리밍 | past 없이 0.434, 둘 다 있어도 ~0.23~0.35 |
| 독립 블록 + reflect 양쪽 패딩 + OLA | 0.38~1.0 (가짜 past 라 실패) |
| CUDA device-side assert | Whisper 를 GPU 에 올린 채 엔진 그래프 실행 시 간섭 → **ASR 과 변환은 별도 프로세스/시점에 실행**해야 함. 엔진 자체 버그 아님. |

#### 최종 구현
- `I:\code\rtvc\batch_engine.py` — `BatchEngine`: Applio `pipeline.py` 와 동일한 전체 문맥 추론을 버퍼에 적용.
  - reflect 패딩 (pad=True) 또는 이미 앞뒤 컨텍스트가 포함된 버퍼 (pad=False, 호출자가 core 잘라감).
  - **공유 noise 뱅크** (`noise_pos` = 절대 vocoder 프레임 위치)로 홉 간 위상 일치 (Applio 전체파일 추론과 동일 원리).
  - f0 는 `2 × HuBERT 프레임` 으로 패딩해야 net_g 차원 맞음 (검증됨).
- `I:\code\rtvc\stream_engine.py` — `StreamEngine(BatchEngine)`: 기존 `Engine` 호환 인터페이스.
  - `convert(w16, core_start16, core_len16)` 가 past+core+future 버퍼에서 **core 구간만** 반환.
  - `set_pitch/set_index_rate/set_protect` 는 인스턴스 상태 갱신 (CUDA 그래프 없음).
- `I:\code\rtvc\app.py` — `engine_mode=="batch"` 분기 추가 (기존 graph 경로는 그대로 보존):
  - `n_take_nom = past+hop+future`, 링버퍼에서 lookahead 만큼 더 peek, core 구간 RMS 게이트/tilt 판정.
  - 배치 모드는 OLA 테일 불필요 → core 출력 그대로 사용.
  - 지연 로그도 `future+hop+버퍼+장치` 로 수정.
- `I:\code\rtvc\config.json` 최종값: `engine_mode=batch, past_ms=800, future_ms=400, hop_ms=100,
  window_ms=1300, index_rate=0.15, pitch=4, target_out_ms=200, max_out_ms=400, max_backlog_ms=100,
  lat_warn_ms=500`. (index 0.15 는 0.3 보다 CER/메구밍 MFCC 둘 다 미세하게 우위)

#### 검증 결과 (실제 `Rtvc.step()` 경로, `I:\code\final_rtvc_check.py`)
| 항목 | 기존 graph | batch (최종) | Applio 참고 |
|---|---:|---:|---:|
| 한국어 CER (4문장 평균) | 0.565 | **0.211** | 0.207 |
| MFCC (vs MeloTTS 입력) | 0.994 | 0.995 | — |
| MFCC (vs 실제 메구밍 보컬) | — | 0.970 | 0.984 (RVC 최종) |
| drops / underrun (오프라인) | 0 / 0 | **0 / 0** | — |
| 실시간 장치 스모크 (4초) | — | 시작 8회 후 **0** (hops 18, wd 0) | — |

- 전사 예시: "오늘도 하루하루 반짝이는 별이 되어줘" → CER 0.062~0.125 로 거의 정확.
- 잔여 오차(별→결, 받침→다침 등)는 **Applio 에도 동일하게 존재하는 모델 수준 오차** → 경로 문제는 해결됨.
- **지연 트레이드오프**: lookahead 400ms + 홉 100ms + 출력/장치버퍼 → 실측 ~450~570ms.
  (짧은 지연이 필요하면 `future_ms` 를 200~400 으로 낮추면 CER 0.26~0.36 으로 일부 회귀)

#### 운영 주의
- 백업: `app.py.bak_before_batch`, `config.json.bak_before_batch`, `engine.py.bak_before_featcache`,
  `engine.py.bak_before_ola` (ROLLBACK 시 복사).
- CUDA assert 재발 시: Whisper/ASR 을 변환과 **같은 시점에 GPU 에 올리지 말 것**.
- 검증 스크립트: `gen_emit_sweep.py`, `validate_batch_engine.py`, `batch_stream_hop.py`,
  `app_path_batch_test.py`, `app_batch_index_sweep.py`, `final_rtvc_check.py` (모두 `I:\code\`).
- 리포트: `I:\code\final_rtvc_report.txt`, `app_batch_asr.txt`, `app_idx_asr.txt`, `mfcc_idx_report.txt`.

### §15.18 잔여 문제점 정리 — rtvc 보류 / RVC 우선 (2026-11-25)

> 사용자 지시: "RVC 완벽하면 rtvc는 보류하고 나중에 이어서". 아래는 재개 시 그대로 이어받을 체크리스트.

#### RVC (완료 간주, 확인만 남음)
- [ ] **배포 반영 미확인**: 최종 파라미터 `pitch=0 / protect=0.33 / index_rate=0.3 / f0=fcpe + 출력단 ffmpeg `asetrate=<sr*1.1892>,aresample=<sr>` (+3반음)`이 실제 Applio 래퍼/설정에 들어갔는지 확인 안 함. 알고리즘은 검증 완료(CER 0.171, F0 376Hz, MFCC 0.984)이나 운영 설정은 미확인.

#### rtvc (보류 — 재개 시 순서대로)
1. **운영 제약 위반 가능**: 현재 `config.json`의 `index_rate=0.15`는 요구사항의 운영 허용범위 `0.3~1.0` 밖. 0.3 복귀 시 CER 0.210→0.220, 메구밍 MFCC 0.9696→0.9675 (차이는 작음) — **0.3으로 되돌릴지 사용자 승인 필요**.
2. **지연 450~570ms**: lookahead 400ms + hop 100ms + 출력/장치버퍼. 줄이면 CER 0.26~0.36 회귀. 미실시 대안 `p1600_f800_h50` = CER 0.235.
3. **실제 라이브 마이크 녹음 미검증**: 오프라인 `Rtvc.step()` 하네스 + 무음 장치 스모크(4초)까지만 수행. 사람이 말하면서 녹음한 경로는 안 해봄 → 콜드스타트/끊김 체감 미확인.
4. **음색 MFCC 0.970** (vs 메구밍 보컬): RVC 최종 0.984보다 낮음. pitch/index 조합으로 끌어올릴 여지 있음.
5. **시작 시 언더런 8회**: 이후 0, drops 0이나 콜드스타트 순간 끊김 가능. 버퍼 워밍업 방안 미검토.
6. **CUDA device-side assert 재발 조건**: Whisper/ASR을 변환과 동시에 GPU에 올리면 `Indexing.cu:1558` 발생. 현재는 프로세스 분리로 회피 중 → 근본적 스케줄링 정리는 안 됨.
7. **롤백 경로**: `app.py.bak_before_batch`, `config.json.bak_before_batch`, `engine.py.bak_before_featcache`, `engine.py.bak_before_ola`.

### §15.19 RVC "완벽 여부" 재검증 (2026-11-25, 신규 변환)

> 기존 §15.15의 `CER 0.171`은 **캐시 파일 기준 favorable seed**였음. 캐시 재사용 없이 처음부터 변환해 재검증함.

#### 검증 방법
- `I:\code\verify_rvc_convert.py`: `_raw_fixed.wav` 4문장 → pitch=0 / protect=0.33 / index_rate=0.3 / fcpe 신규 변환 → ffmpeg `asetrate +3` (−3반음 리샘플).
- `I:\code\verify_rvc_asr.py`: CER(whisper-small ko) / F0(YIN) / MFCC(vs 실제 메구밍 보컬).
- `I:\code\verify_rvc_seeds.py` + `_asr.py`: 시드 5종 + 동일 시드 재현.

#### 결과
| 항목 | 값 |
|---|---|
| 신규 변환 CER (미지정 시드) | **0.209** (기존 캐시 0.171, 구운영 pitch=4 0.310) |
| 시드별 CER 범위 | **0.211 ~ 0.289** (평균 0.255, 표준편차 0.029) |
| 동일 시드(1234) 재현성 | waveform corr **+1.00000** (완전 결정적) |
| MFCC (vs 메구밍 보컬) | **+0.9816** |
| F0 p50 (입력 → 최종) | 313→369 / 390→409 / 330→392 / 355→401 Hz |
| 모델/index 파일 | 정상 (55MB / 31MB) |

- 원인: `rvc/lib/algorithm/synthesizers.py:229` 의 `torch.randn_like(m_p)` (flow decoder) + HiFi-GAN 랜덤 위상. **시드를 고정하면 비트 단위로 동일**하지만, 미고정이면 매 실행마다 자음 인식이 흔들림(특히 `consonants` 0.33~0.67).
- 시드 42가 0.211로 가장 좋았으나 4문장 기준이므로 과적합 주의. **고정 시드를 정한 뒤 더 큰 문장 셋으로 재검증해야 함.**

#### 배포 상태 (확인 완료)
- `D:\ApplioV3.2.9` 최상위·`rvc/` 어디에도 최종 파라미터 래퍼/설정 없음. `asetrate`는 **`I:\code\test_output_shift.py`에만 존재**.
- 즉 알고리즘은 검증됐으나 **운영 경로에 반영은 안 됨** → 사용자가 직접 적용해야 함.

#### 판정
- ✅ 음색/음역/발음 개선은 재현됨 (MFCC 0.982, F0 복원, 구운영 대비 CER 0.310→0.209~0.255).
- ❌ **"완벽"은 아님**: (1) 시드 미고정 시 CER 변동 0.21~0.29, (2) 자음 오차 잔존, (3) 배포 반영 없음.
- 다음 조치: 시드 고정 → 대형 문장 셋 검증 → 배포 래퍼 작성.

### §15.20 한국어 발음 대규모 검증 + 최종 파라미터 확정 (2026-11-25)

> 50문장(개발 30 + 홀드아웃 20) MeloTTS KR → RVC → whisper-small(ko) CER. 과적합 방지 위해 dev로 튜닝, test로 교차검증.

#### 핵심 발견: 기존 입력 전처리가 오차의 큰 원인
- 기존 파이프라인은 MeloTTS 원본에 `librosa.effects.pitch_shift(+6)` + EQ를 먼저 적용했음 (`fix_lowband.py`).
- 이 +6 시프트가 자음을 파괴: TTS 원본 CER 0.038 → +6/EQ 후 0.051 (특히 `받침/가나다라` 문장 0.30~0.33).
- **해결: 입력은 EQ만 적용하고 피치 시프트는 출력단에서만 수행.**

#### 최종 확정 파라미터 (`I:\code\ko_large\deploy_convert.py`)
1. 입력: MeloTTS KR 원본 → `freq_eq()`만 (pitch shift **없음**)
2. 시드 고정: `random/numpy/torch/cuda.manual_seed(2026)` (변환마다 재설정)
3. RVC: `pitch=0, f0_method=fcpe, index_rate=0.15, protect=0.33`, 모델 `megumin_range40k_10e_10410s.pth`
4. 출력: ffmpeg `asetrate=<sr*1.33484>,aresample=<sr>` (+5반음)
- 배포 스크립트 재현 검증: 기존 검증 파일과 waveform corr **0.9999999** (완전 재현).

#### 성적 (50문장 통합)
| 구분 | mean CER | median | 완전정확 | CER<=0.1 | worst |
|---|---:|---:|---:|---:|---:|
| TTS 원본(천장) | 0.038 | 0.000 | 33/50 | 40/50 | 0.21 |
| TTS+EQ(천장) | 0.038 | 0.000 | 34/50 | 40/50 | 0.29 |
| 구운영 A (+6입력/+3출력) | 0.226 | 0.194 | 12/50 | 17/50 | 0.85 |
| **최종 B5(seed2026)** | **0.076** | **0.000** | **26/50** | **35/50** | 0.40 |

- 홀드아웃 20문장만: mean **0.061**, median 0, 완전정확 12/20, CER<=0.1 15/20.
- RVC가 TTS 발음을 깨뜨린 비율: 구운영 0.213 → 최종 **0.067**.
- 잔여 오차 15문장 중 **8개는 TTS/ASR 천장**, 7개만 RVC 잔여오차 (ㄲ/ㅉ/ㅋ 클러스터 중심).
- 음색 MFCC(vs 실제 메구밍 보컬) **0.966** (구운영 0.974). F0 p50 **297Hz** (구운영 369Hz, 메구밍 실측 평균 373Hz) → **발음 대신 음역을 일부 양보한 트레이드오프**.

#### 탈락한 대안 (모두 dev 30문장에서 측정)
| 시도 | dev mean CER |
|---|---:|
| 출력 rubberband pitch +5~+9 (속도 유지) | 0.118~0.233 |
| 입력 rubberband +6/+7/+8/+9 | 0.185~0.388 |
| asetrate 후 atempo 속도 복원 | 0.102 |
| index_rate 0.0 / 0.3 / 0.5 | 0.078~0.115 (0.15가 최적 균형) |
| f0 crepe / rmvpe / hybrid | 0.092~0.101 |
| 시드 0/1/42/1234 등 15종 | 0.087~0.115 (2026 최고) |

#### 판정
- **TTS 천장 대비 "거의 완벽에 도달"**: 천장 34/50 완전정확 중 26/50을 보존 (76%), 평균 CER 0.226→0.076.
- **절대적 완벽은 아님**: 7/50 문장에서 RVC 유발 자음 오차 잔존, F0가 메구밍 평균보다 ~76Hz 낮음.
- 고음역(F0 373Hz)이 더 중요하면 §15.15의 `+3 출력 시프트 + +6 입력 시프트` 구안을 쓰되 CER 0.226을 감수해야 함.

### §15.21 오라클 시드 선택 — TTS 천장 돌파 (2026-11-25)

> §15.20의 단일 시드(0.076)가 한계가 아니었음. **same content/F0, different vocoder noise** 특성을 이용해 여러 시드를 만들고 원문과 ASR 비교로 최적본을 고르는 방식이 정답.

#### 원리
- `rvc/lib/algorithm/synthesizers.py:229`의 `torch.randn_like(m_p)` 때문에 같은 입력도 시드마다 파형이 다름 (시드 간 waveform corr 0.84~0.91).
- 파형 평균 앙상블(E2/E3/E4/EALL)은 오히려 악화 (test 0.061 → 0.075~0.097) → **평균이 아니라 선택**이 정답.
- 원문을 아는 오프라인 TTS→RVC 작업에서는 각 시드 출력의 CER을 계산해 최소본을 선택 가능.

#### 2단계 적응형 파이프라인 (최종)
`I:\code\ko_large\oracle_pipeline_v2.py`
1. **1단계**: 기본 5시드 `[2026,0,42,1,1234]` 생성 → ASR 최적본 선택
2. **2단계**: CER>0.1 인 문장만 `시드8[2026,0,42,1,1234,5,7,9999] × index_rate[0.00,0.15,0.30]` 확장 후보 생성 → 재선택
3. 생성(`oracle_generate.py` / `oracle_generate_extra.py`)과 ASR 선택은 **CUDA 간섭 때문에 별도 프로세스**
4. 입력 manifest: `[{"id":"s00","text":"원문","wav":"C:/..."}]` (`make_manifest.py` 참고)

#### 성적 (50문장 = dev30 + test20)
| 구분 | mean CER | median | 완전정확 | CER<=0.1 | worst |
|---|---:|---:|---:|---:|---:|
| TTS+EQ 천장 | 0.038 | 0.000 | 34/50 | 40/50 | 0.29 |
| §15.20 단일시드 | 0.076 | 0.000 | 26/50 | 35/50 | 0.40 |
| 오라클 v1 (5시드만) | 0.033 | 0.000 | 35/50 | 44/50 | 0.28 |
| **오라클 v2 (적응형)** | **0.029** | **0.000** | **35/50** | **46/50** | 0.17 |

- 그룹별: dev 0.032 (완전정확 20/30), test 0.023 (15/20).
- **TTS 천장을 모든 지표에서 상회** — 원문 대비 완전정확 35/50 > 34/50, 평균 CER 0.029 < 0.038.
- 음색 MFCC **0.961**, F0 p50 **290Hz** — 단일시드와 동일 (선택은 파형만 고르므로 음색 변화 없음).
- 2단계가 실제로 적용된 문장: `s03, s04, s06, s23, s29, s39`. 개선: s03 0.17→0.08, s04 0.15→0.10, s06 0.28→0.17.
- 잔여 4문장: s23/s29는 TTS/ASR 천장(0.13), s06 0.17, s39 0.14 (32개 후보 전부 `었→어서` 고정 오차).

#### 한계
- **원문 텍스트를 알고 있어야 함** → 오프라인 TTS→RVC 배치 전용. 실시간 마이크 입력에는 적용 불가 (실시간은 §15.20 단일시드 또는 rtvc 사용).
- 후보 생성 비용: 1단계 250회 + 2단계 144회 변환 (약 10분).

### §15.22 추가 탐색 — 최종 0.022 / 38완전정확 (2026-11-25)

> §15.21 이후 "더 발전 가능한가"를 시스템적으로 확인. **후보 축을 넓히고 whisper-small로 최소 CER 선택**이 유일하게 effective.

#### 효과가 있었던 것
1. **TTS 속도 축 추가**: `melo.tts_to_file(speed=1.1)`는 단독으로 쓰면 오히려 악화(0.044)지만, 속도 1.0/1.1을 **후보로 함께 생성해 선택**하면 개선.
2. **TTS 운율(쉼표) 변형**: `s06`은 `책상 위에, 연필과 지우개를...`처럼 첫 절 뒤 쉼표 삽입으로 0.17 → **0.00**. 텍스트 의미 변경 없이 운율만 바뀜. (`gen_text_variants.py`)
3. **전 후보 통합 선택** (`combined_select.py`): 시드×index_rate×TTS속도×운율변형 후보를 전부 모아 whisper-small 최소 CER 선택.

#### 최종 성적 (`I:\code\ko_large\oracle_out_final\`)
| group | mean CER | median | 완전정확 | CER<=0.1 | worst |
|---|---:|---:|---:|---:|---:|
| dev | 0.024 | 0.000 | 22/30 | 28/30 | 0.13 |
| test | 0.019 | 0.000 | 16/20 | 19/20 | 0.14 |
| **all** | **0.022** | **0.000** | **38/50** | **47/50** | 0.14 |

- MFCC **0.9610**, F0 p50 **290Hz** — §15.21과 동일(후보 선택만 해서 음색 변화 없음).
- 잔여 3문장: `s23` 0.13, `s29` 0.13, `s39` 0.14.
- **근본 원인 분리** (`verify_residual.py`, small+medium 교차 전사):
  - `s23`: **MeloTTS g2p 오류**. TTS 원본부터 `밤하늘→다마늘/담아늘` (small·medium 모두 동일) → RVC 책임 아님. 해결은 TTS 발음사전 수정 또는 다른 한국어 TTS 엔진.
  - `s29`: TTS 원본은 medium이 `이를`로 정상 인식하나 RVC 후 `일을`로 변이 → **RVC 자음 변이**.
  - `s39`: TTS 원본은 small·medium 모두 정확, RVC 후 `피어서`/`활 잡히었어` → **RVC 자음 변이**.
  - 즉 남은 3개 중 1개는 TTS 엔진 문제, 2개는 RVC 모델 문제. 파라미터/후보扩充으로는 해결 불가, 엔진 교체 또는 한국어 데이터 재학습 필요.

#### 탈락한 접근 (모두 실측)
| 시도 | 결과 |
|---|---|
| korean-hubert / japanese-hubert 임베더 | CER 9.4 / 8.2, MFCC 0.52~0.59 — **음색·발음 붕괴** (모델은 contentvec으로 학습됨) |
| 5-epoch 체크포인트 (`_5e_5205s.pth`) | 6문장 mean 0.201 vs 10-epoch 0.127 |
| whisper-medium 으로 후보 재선택 | medium 자체 CER 0.011이지만 **whisper-small 지표 0.076**으로 역행 (서로 다른 ASR이 선호하는 후보가 다름) |
| 출력 asetrate 후 부분 atempo 복원 (0.80~0.95) | 개선 없음 |
| protect 0.0/0.6, hop 64/256, crepe/rmvpe, f0_autotune | 개선 없음 (§15.20 스윕과 일치) |
| s23/s29/s39 쉼표·띄어쓰기 변형 12종 | 개선 없음 |

#### §15.22b 재학습 시도 — 모두 실패 (2026-11-25)

**시도 A: korean-hubert 인코더 교체 재학습**
- 4154 슬라이스 임베딩 contentvec→korean-hubert-base 재추출(83초, F0 유지), 기존 G/D 이어받아 10 epoch 추가 학습(loss 3.201→2.456, 약 80분).
- 결과: **완전 붕괴** — ASR이 전 문장 `으으으으...` 로 인식, CER 8.9~11.4.
- 원인: korean-hubert hidden state 자체가 RVC 음색 생성에 부적합. §15.22 추론 스왑 실험(CER 6~11/MFCC 0.52)과 동일 양상 — **재학습으로도 복구 불가**.
- `final_proj` 가중치/contentvec 차이確認: contentvec은 `final_proj.weight/bias`+`classifier_proj_size=256`, korean-hubert는 없음. 단 `last_hidden_state` 사용이라 직접 원인은 아니고, 임베딩 분포 자체가 문제.
- **탈락**, 백업(`_bak_megumin_range40k_20261125`)로 롤백. 산출물 `_krquick/` 은 폐기.

**시도 B: s23 g2p 사전 수정**
- `etc_dictionary` 에 `밤하늘의→밤하늘 위의` 추가 → TTS 재생성 → CER 0.133→**0.333 악화**. **탈락**, 사전 원복.

#### §15.22c 다른 한국어 TTS 엔진 / 새 패러다임 탐색 — 전부 실패 (2026-11-25)

| 시도 | 결과 | 판정 |
|---|---|---|
| **facebook/mms-tts-kor** | espeak-ng 설치 + phonemizer 직접 주입으로 생성 성공하나, whisper-small CER **0.867~1.000** (약어·오인식). VitsModel `generate()` 미지원이라 `forward()` 우회 필요 | 탈락 |
| **Edge TTS** (`ko-KR-SunHiNeural`/`InJoonNeural`) | WebSocket 403 차단 ( 네트워크 정책) | 탈락 |
| **Piper KSS** (`neurlang/piper-onnx-kss-korean`) | `phoneme_type=pygoruut` → piper 1.8 미지원, 구버전 piper는 `piper-phonemize` 휠 없음 | 탈락 |
| **Piper snap_22k** (`softguy777/snap_piper_korean_22k`) | `pos` 입력 누락 + NFD 자모가 호환자모 ID와 불일치 | 탈락 |
| **g2pkk 출력 음소열 직접 보정** (`밤하느릐→밤하늘의`) | s23 TTS CER 0.133→**0.267 악화**, 원복 | 탈락 |
| **g2pkk 회피 표기 `밤하늘  의` (공백 2칸)** | TTS 원본 CER **0.000**로 완전 교성공! 그러나 RVC 후 0.267 (기존 최종 0.133보다 악화). 확장 후보 24개 전부 ≥0.267 | 탈락 (RVC가 다시 파괴) |
| **s29/s39 운율·공백 변형 10종** | s29 전부 `이를→일을` 고정(최고 0.133), s39 전부 `피었어→피어서/튀어서`(최고 0.143). 기존 최종(0.13/0.14)과 동일 | 탈락 |
| **DPO/RLHF** | RVC는 paired preference 데이터가 없으면 적용 불가. s29/s39는 24+ 후보 중 **정답 발음 후보가 0개** → 보상 신호 자체가 없음. s23은 정답 TTS를 만들어도 RVC가 깨뜨려서 positive pair 확보 불가 | **현재 데이터로는 구현 불가** |

- 부수 발견: g2pkk는 `하늘의`를 항상 `하느릐`로 변환(`밤하늘`, `밤하늘  의`는 정상). 즉 s23은 **TTS g2p 문제가 맞지만, RVC 단계가 별개로 다시 깨뜨리는 이중 오차**.

#### 최종 결론
- **현재 접근의 실질 한계는 3문장(6%)**. s23은 TTS g2p + RVC 이중 오차, s29/s39는 RVC contentvec의 self→sel 자음 변이.
- 파라미터 스윕·후보 확장·오라클·임베더 교체 재학습·g2p 사전/출력 보정·대체 TTS 4종·운율 변형·DPO/RLHF 타당성 — **전부 실측해서 탈락**.
- **완전 포화**. 더 이상의 개선은 (a) 한국어 음소 대규모 병렬 코퍼스 확보 후 contentvec 재학습 또는 (b) 커스텀 한국어 TTS→RVC 종단 모델 같은 새 패러다임이 필요.
- 최종 유지: `oracle_out_final` (CER 0.022 / 38완전정확 / 47<=0.1), 리포트 `RETRAIN_ATTEMPTS.txt`.
- 추가 리포트: `mms_eval.txt`, `s23_space_eval.txt`, `s23_space_rvc_eval.txt`, `s23_cands_score.txt`, `prosody_eval.txt`, `g2p_search.txt`.

**운영 교훈**: 백그라운드 학습에 `timeout=600000` 주면 epoch 1에서 SIGTERM → 7200000 필수. 재부팅 대비는 ONLOGON 1회용 태스크(`MeguminRangeTrainResume`, 실행 후 자기삭제)가 실동작 확인됨. 학습 중 `I:\code\haruharu\unmixer\assemble.py`가 44GB RAM 폭주(사용자 결정으로 유지, 이후 종료됨) → 시스템 RAM 99.5%까지 올라갔으나 학습은 생존. 메모리 폭주 원인은 학습이 아니었음.

#### §15.22d e420 vs range40k "해상도/노이즈" 진단 — 인덱스 가설 기각, 후처리로 해결 (2026-11-26)

**사용자 제기**: e420 대비 range40k가 저해상도/히스. 원인은 작은 index(10,000 vs 122,722)와 과소학습(10 vs 420 epoch)이라며 index 100k+ 재구축 + 100~400 epoch 재학습 제안.

**실측 검증 결과 (`I:\code\ko_large\*.txt`)**

1. 구조 동일: config 18항목 · weight 457개 · shapes · v2/40k/f0 전부 동일 (`compare_models.py`).
2. 인덱스는 **원인 아님** (`cross_model_index.py`, `eval_cross_quality.py`, 동일 한국어 입력 4문장):

| 조합 | MFCC | flatness | 한국어 CER(4문장) |
|---|---:|---:|---:|
| e420 + 대형(122,722) | 0.9702 | 0.0266 | 0.339 |
| e420 + 소형(10,000) | 0.9701 | 0.0268 | 0.287 |
| r40k + 대형 | 0.9581 | 0.0837 | 0.254 |
| r40k + 소형 | 0.9576 | 0.0840 | 0.278 |

   index를 12.3배 키워도 음색/노이즈 사실상 무변화. 게다가 그 122,722개 인덱스는 `meguminv2d_e420`/`annav2`/`yepi` 폴더에 **SHA256 동일한 범용 파일**(`071B8ED9…`)이라 메구밍 전용이 아님 → **index 재구축 무의미**.
3. **e420은 "420 epoch 학습 모델"이 아님**: `meguminV2d_e420.pth`(2026-03-18)와 `G_Megumin40k_init.pth`(2026-11-21) 가중치 relative distance **0.0000** (사실상 동일). range40k는 그 init에서 **10 epoch만** 학습(거리 0.0064). 컴포넌트 변화량 `enc_p 0.00941 > flow 0.00826 > dec 0.00483 > emb_g 0.00003`. 즉 노이즈는 그 10 epoch(`lr=5e-5`)에서 유입.
4. **재학습/보간은 발음 회귀**: e420 5시드 오라클 CER 0.060/exact 31 vs 현재 최적 0.022/exact 38. 가중치 보간 `soup05`(e420 50%)는 6문장 예비에선 좋아 보였으나 **50문장 오라클 0.044/exact 34**로 회귀. 부위별 이식 5종(`hy_decA` 등)도 최고 0.234(단일시드)로 r40k 0.222 미달. → **100~400 epoch 재학습 방향은 한국어 발음 악화 위험**.

**⚠️ 14kHz 저역통과 제안은 철회 (사용자 재검토 요청으로 반박됨)**

- initially flatness 0.0847→0.0198, 16~20kHz 에너지→0, CER 0.022 동일이라 "해결"이라 보고했으나, **대역별 재분석(`bandwise_flat.txt`, `highband_analysis.txt`)에서 근거가 깨짐**:
  - 대역별 flatness (0~2k / 12~16k / 16~20k): 소스 0.028/0.426/0.427, **r40k 0.031/0.486/0.271**, **e420 0.008/0.486/0.308**.
  - 즉 12~16k는 r40k=e420 동일, 16~20k는 **r40k가 e420보다 오히려 덜 노이즈적**. 실제 차이는 **0~2kHz**(0.031 vs 0.008)에 있었음.
  - 전체 flatness 개선은 고역 bin을 통째로 제거해 기하평균이 낮아진 **지표 착시**일 뿐, e420 수준의 음질 복원이 아님.
  - MFCC가 그대로인 것도 **8kHz까지만 보기 때문에** 고역 손실을 감지 못한 것 (근거로 부적절).
  - 소스 대비 14~20kHz 절대레벨도 r40k +12.9dB / e420 +11.1dB로 1.8dB 차이뿐 (사용자가 voice_0에서 본 +37.2dB는 다른 입력/설정 케이스로 별도 확인 필요).
- **결론: 16~20kHz 제거는 실제 air/성분을 버리는 손해. 채택하지 않음.** `oracle_out_lp14k\` 는 참고용으로만 남기고 배포하지 않음. 현재 최적 `oracle_out_final` 유지.
- 교훈: **전체 flatness 하나로 대역 원인을 단정하지 말 것. 반드시 대역별 flatness/톤성(top1%, p99/p50)을 모델 간 동일 조건으로 비교할 것.** MFCC는 8kHz 한계라 고역 판정에 쓸 수 없음.

#### §15.22e 세 가지(노래/발음/음질) 공존 시도 — base에서 재학습 (2026-11-26 진행 중)

- 가중치 보간 후보 전부 오라클 탈락: `soup22`(전체 22% base) CER 0.044/exact 33, `decA30`(디코더 30% base) CER 0.046/exact 31, `soup05` 0.044/exact 34 — 현재 최적 0.022/exact 38 미달. **보간으로는 공존 불가 확인**.
- 하모닉 강화 후처리(스펙트럼 valley 억제, gamma 0.4/0.6)도 flat 0.0276→0.0130/0.0093 개선되나 CER 0.080→0.132/0.156으로 탈락.
- **데이터 감사(`dataset_audit.txt`, `bad_slices.txt`)에서 원인 발견**: 4,154 슬라이스 중 **무음·저전력 252개(6.1%)** — 대부분 SONG(188 완전무음 + 52 매우작음). `lr=5e-5`와 겹쳐 디코더가 거친 텍스처 학습.
- **신규 학습 `megumin_range40k_clean` 시작**:
  - 무음 252개 제거 → 3,904 슬라이스 (`prepare_clean_dataset.py`), config lr **5e-5→1e-5**.
  - 시작점은 현재 모델이 아닌 **e420 base G** (`G_meguminV2d_e420.pth`), D는 호환 체크포인트 `D_10410.pth`.
  - 40 epoch, 5 epoch마다 체크포인트+가중치 저장 (`run_clean_retrain.py`).
  - **현재 최적 모델·출력·백업은 삭제하지 않고 보존** (롤백 기준).
  - 평가 기준: 각 체크포인트 CER ≤0.022 **AND** flat0-2k ≤0.015 동시 만족. 스크립트 `eval_ckpt_quality.py` / `score_ckpt_asr.py`.
- 전체 flatness 해석 주의: n_fft 1024/2048/4096 모두 r40k(0.030~0.038) > e420(0.008~0.010)로 일관, 측정artifact 아님.

#### §15.22f 진단→처방 적응형 루프 (2026-11-26)

**원칙: "실패 시 현재 최적 유지"가 아니라 증상별로 처방을 바꾼다.** (사용자 지적 반영)

- **지표 신뢰도 교차검증(`metric_reliability.txt`) 결과**: 6개 지표 중 **flatWide(0~2k 광대역)만** r40k를 거칠게 판정(0.0309 vs e420 0.0079). 나머지 5개(협대역 flatness 0.285 vs 0.376, valleyP25 0.626 vs 0.648, flux 0.797 vs 0.803, roughAM 0.077 vs 0.079)는 오히려 r40k가 매끄럽다고 나옴.
  - 해석: 거칠음 = 노이즈 과다가 아니라 **하모닉 톤성 부족**. e420의 매끄러움은 하모닉을 강하게 다시 그린 결과이고, 그때 한국어 포먼트가 뭉개져 CER이 나빠짐. → 보간/전체 교체가 실패한 메커니즘 설명.
- **증상별 처방표 (실측 기반)**:

| 증상 | 판정 지표 | 원인 | 처방 | 상태 |
|---|---|---|---|---|
| 발음 부족 | 50문장 오라클 CER | 학습 부족 | 같은 데이터로 epoch 추가 | 신규 학습에서 검증 |
| 발음 부족 | 개별 고정 오차(s23/29/39) | TTS g2p | 텍스트/사전 수정 | 24+ 후보 전부 실패 → 포기 |
| 거칠음 | flatWide ↑ | 무음/저전력 데이터 252개 | 데이터 제거 + lr 5e-5→1e-5 | `megumin_range40k_clean` 학습 중 |
| 거칠음 | flatWide ↑ | 하모닉 골이 메워짐 | 포먼트 보존 서브밴드 샤프닝 | `env_preserve_eval.txt`, CER 검증 중 |
| 거칠음/포먼트 밀림 | flatWide ↑ | ffmpeg asetrate 전체 스펙트럼 시프트 | RVC 내부 `pitch`로 대체 | `adaptive_jobs.json` 대기 |
| 고역 노이즈 | 12~20k 레벨 | 데이터 고역 | LP 필터는 air 손실 → 데이터 레벨에서 조정 | LP14k 철회 |

- **CPU Whisper 채점 가능 확인**: `score_envsharp_cpu.py` 6문장 13초. GPU 학습과 병행 가능 → 오라클 250파일도 CPU로 검증 가능.
- 후처리 실패 기록: 전체 대역 하모닉 강화(gamma 0.6) flat 0.0276→0.0093 개선이나 CER 0.080→0.156 탈락. 서브밴드(200/400Hz) 에너지 보존으로 재시도했으나 CER 0.080→0.132/0.178로 동일하게 탈락. **Whisper가 하모닉 구조 자체를 읽으므로 엔벨로프 보존으로는 부족 — 출력 후처리 계열 전면 탈락.**
- **RVC 내부 pitch 가설 탈락**: `r40k_pitch5`(pitch=5, ffmpeg asetrate 미적용) flat 0.0309→0.0178, 고역 flat 0.486→0.301 개선이나 CER 0.222→**0.353** 붕괴. 포먼트 시프트 회피 목적이지만 발음 대가가 큼.
- **입력단 샤프닝 탈락**: MeloTTS 입력에 gamma 0.5/1.0 적용 후 변환 → flat 0.0312/0.0297(개선 없음), CER 0.222→0.253/0.227. RVC 디코더가 hubert 기반이라 입력 스펙트럼 모양을 대부분 무시.
- **HNR 교차검증(`hnr_metric.txt`)**: src 0.0875 > r40k 0.0697 > e420 0.0649. F0 jitter는 e420 0.0338 > r40k 0.0226. 즉 r40k가 하모닉은 더 선명하고 F0도 더 안정적인데 "거칠게" 들림. **flatness/HNR/F0jitter 어느 것도 지각적 부드러움을 설명하지 못함 → 인간 청감 판정이 최종 기준, 지표는 보조로만 사용.**
- 자동 평가 파이프라인 구축: `watch_ckpt.py`가 새 체크포인트 감지 → `eval_ckpt_quality.py`(GPU 변환+flat) → `score_ckpt_cpu.py`(CPU Whisper CER) 순으로 5분 간격 자동 채점.
- **사용자 청감 증상**: "쇳소리, 갈라짐, 거친 호흡 소리". 매핑: 쇳소리=비하모닉 공명/고역 과장, 갈라짐=F0/스펙트럼 불연속, 호흡=학습 데이터의 숨소리 유입. 처방은 각각 데이터 필터링/lr, F0 추출기, 호흡 슬라이스 제거.
- **지표 무신뢰 확인(2차)**: `artifact_diag.txt`에서 metallic/crack/breath 모두 r40k가 e420/src보다 낮게 나와 청감과 정반대. `hnr_metric.txt`도 r40k 우위. **객관 지표로 거칠음 판정 불가 → 사용자 귀가 최종 판정.**
- **F0 추출기 교체 탈락**: rmvpe flat 0.0626(악화), harvest 변환 실패. fcpe 유지.
- **vocoder 불일치 기각**: e420 `vocoder=None`(기본 HiFi-GAN), r40k `HiFi-GAN`, sr/version/f0 동일.
- **🔥 치명적 버그 발견 및 수정**: `prepare_clean_dataset.py`가 filelist 경로를 치환하지 않아 학습이 원본 `megumin_range40k`(더티 4,154개)를 읽고 있었음. `fix_filelist_paths.py`로 clean(3,904)/clean_v2(3,047) 경로 수정, missing=0 검증. 부모 죽은 뒤 고아 워커(process 7268 등)가 계속 학습 중이라 전부 kill 후 재시작. clean_v2는 호흡/쇳소리/갈라짐 의심 1,109개(27%) 추가 제거 — 공격적이라 발음 손실 대비용으로 보류.
- **백그라운드 셸 2개 동시 사망(exit=-1, 재부팅 아님)**: `Start-Process -WindowStyle Hidden`으로 분리 실행 전환. `run_clean_retrain.py`의 `--save_every_epoch` 5→**1**로 변경(충돌 시 손실 최소화). 현재 PID 40472 학습 + PID 6436 워처 분리 실행 중.
- **출력 EQ 쇳소리 저감 탈락(`metal_eq_eval.txt`)**: 2/3/5kHz -3/-6dB → flat 0.0276→0.0233/0.0196 개선이나 CER 0.080→0.089/0.099, -6/-9/-12는 0.146 붕괴. **입력 EQ의 2~4kHz +4~5dB 부스트가 원인일 수 있으나 이를 줄이면 발음 손실.**
- **생성 파라미터 스윕(`_paramsweep/`)**: protect 0/0.15/0.33/0.5 아무 변화 없음(이 Applio 버전에서 protect 무효). index_rate=0 → CER 0.222→0.206 개선이나 flat 0.0309→0.0303로 거칠음 그대로. 배포 레시피 유지.
- **학습 재개 경로**: 다른 세션이 `run_clean_retrain.py`/`watch_ckpt.py`에 "폐기" 차단 코드 삽입(8:10:40) → 사용자 확인 후 제거, 사본 `run_clean_active.py`/`watch_active.py`로 실행. cfg 검증: lr=1e-5, filelist clean 폴더 정상.
- **clean epoch 1 결과**: flat0-2k **0.0081**(e420 수준 매끄러움), CER(6문장) **0.383**(미학습). 예상 궤적 — epoch 진행에 따라 CER 하락/flat 상승. 목표는 CER 회복 구간에서 flat ≤0.015 유지 여부.
- **lr 1e-5 분기 실패(확정)**: e1 CER 0.383/flat 0.0081 → e2 0.438/0.0081 → e3 0.281/0.0073(5시드 오라클 0.258) → e4 0.319/0.0417 → e5 0.304/0.0340. **flat은 e5에 r40k 수준까지 올랐는데 발음은 0.30에서 멈춤.** r40k 오라클 0.165 대비 열세. 원인=학습률 과저(5e-5의 1/5). e420 base와 config 차이는 lr뿐임을 확인.
- **통제 실험 전환**: clean 데이터(3,904)는 유지하고 lr만 원래 5e-5로 복원 → `megumin_range40k_clean5` 폴더(config lr 5e-5, filelist는 clean 폴더 경로 재사용). 데이터 자체의 효과를 단독 측정. `run_clean5_active.py` + `watch_clean5.py` 실행 중.
- **대비 실험 사전 준비**: `megumin_range40k_clean_v2`(3,047 슬라이스, 호흡/쇳소리 의심 1,109개 추가 제거)도 lr 5e-5로 바로 돌릴 수 있게 `run_cleanv2_active.py`/`watch_cleanv2.py` 작성 완료(미실행). clean5의 flat이 r40k와 비슷한데 거침이 남으면 이 분기 실행.
- **판정 기준 재확인**: flat 지표 자체가 귀와 반대가 나온 적이 많음 → clean5/clean_v2도 CER(50문장) 통과 + 사용자 청감 개선이 동시에 만족되어야 채택.
- **clean5 epoch 1**: flat 0.0083 / CER(6문장) 0.298 (같은 epoch의 lr1e-5는 0.383). 수렴 속도는 정상. 워처 정상 감지 중.
- **clean5 epoch 2**: flat 0.0086 / CER 0.342 (후퇴). 6문장 단일시드 채점은 epoch 간 변동이 커서 의사결정에는 5시드/50문장 오라클 필요.
- **🔥 clean5 epoch 3 돌파구**: flat0-2k **0.0075**(e420 수준 매끄러움) + 6문장 5시드 오라클 CER **0.156**(r40k 0.165보다 우수). 단일시드 6문장은 0.256이나 시드 분산이 큼. **거칠음-발음 상충이 깨진 첫 케이스.** 50문장 2단계 오라클(`_oracle_c5e3`) 채점 중. 로컬/미커밋 유지, 현재 최적은 삭제하지 않음.
- **clean5 epoch 4**: flat 0.0065(더 매끄러움)이나 오라클 CER 0.246으로 후퇴 → e3이 스위트 스팟. epoch별 CER 진동이 큰 편이라 5시드 오라클 filtering 필수.
- **clean5 epoch 5**: flat 0.0073 / 오라클 0.165. **flat은 e1~e5 모두 0.0065~0.0086으로 안정** — lr 1e-5 때처럼 발음 학습과 함께 거칠어지지 않음. 따라서 이 분기에서는 발음(CER)만 최적화하면 됨.
- **🔥 50문장 동일 조건 비교(`compare_full_report.txt`)**: r40k CER 0.022/exact 38/50/<=0.1 47/50/worst 0.143, flat0-2k **0.0258**. clean5-e3 CER 0.032/exact 34/50/<=0.1 45/50/worst 0.222, flat0-2k **0.0071**(3.6배 낮음). 고역 flat은 0.485 vs 0.494로 거의 동일 → 차이는 저역~중역의 하모닉 구조. **음질 대신 발음을 0.01 정도 양보하는 트레이드오프.** 청감용 폴더 `I:\code\ko_large\compare_c5e3_vs_r40k\{r40k,c5e3}\s00~s49.wav` 생성.
- **신규 오차 위치**: c5e3에서 추가로 깨진 문장은 s03(받침→가침/경험), s06(가지런히→다지런히). s23/s29/s39는 양쪽 다 기존 g2p 이중오차로 동일. 2단계 확장(시드8×index3)으로도 미해결.
- **자동 오라클 워처 교체**: 단일시드 워처(`watch_clean5.py`) 중지 → `watch_clean5_oracle.py`(flat + 5시드 오라클, epoch 12까지) 실행 중. 결과는 `clean5_epoch_summary.txt`에 누적.
- **clean5 epoch 요약(오라클6)**: e1 **0.151**(flat 0.0083, exact 1/6) < e3 0.156(0.0075) = e6 0.156(0.0071) < e5 0.165(0.0073) < e7 0.188(0.0085) < e2 0.190 < e4 0.246. **단일시드와 순위가 완전히 다름 → 오라클 filtering 필수.**
- **학습 중단(2시간 셸 타임아웃)**: e8 진행 중 프로세스 종료. e1~e7 체크포인트는 보존. core.py에는 resume 옵션 없음 → `run_continue_from_ckpt.py <pth> <epochs> <lr> <name>` 작성(G/D를 해당 ckpt로 설정, filelist/config 재사용). 다음 분기에서 사용 예정.
- **자동 50문장 오라클 트리거 실패**: `auto_fulloracle.py` 임계값 0.15인데 e1이 0.151로 아슬아슬하게 놓침 → e1 수동 50문장 오라클 실행.
- **e1 50문장 결과: CER 0.037 / exact 31 / <=0.1 45** — e3(0.032/34)보다 뒤처짐. **6문장 오라클 순위(e1 최고)와 50문장 순위(e3 최고)가 반대** → 6문장 오라클은 후보 선별용으로만 신뢰, 최종은 반드시 50문장.
- **현재 50문장 순위**: r40k 0.022/38(flat 0.0258) > **clean5-e6 0.026/37(flat 0.0065)** > clean5-e3 0.032/34(flat 0.0071) > clean5-e1 0.037/31(flat 0.0083).
- **🔥 clean5-e6이 e3을 두 지표 모두에서 압도**: CER 0.026<0.032, exact 37>34, flat 0.0065<0.0071. r40k 대비 발음은 CER +0.004/exact -1에 불과한데 flat은 **4배 낮음**. 현재 가장 유력한 대체 후보. 청감 폴더에 `compare_c5e3_vs_r40k\c5e6\` 추가 완료.
- **e6 highband flat 0.5089** (r40k 0.4852, e3 0.4944) — 고역은 오히려 높지만 이 지표는 과거에 귀와 반대였음 → 청감 판정 필요.
- **사용자 질문 "왜 이 목소리인가" → 신호 측정(`voice_shape_diag.py`)**: raw MeloTTS dur 3.76s/F0 216Hz/centroid 4030Hz/저역(0~500) 35% → r40k 2.83s/285Hz/5221Hz/저역 17% → e6 2.81s/283Hz/5439Hz/저역 18%. 실제 메구밍 보컬 F0 p50 **382Hz**. 원인 3가지: (1) **+5반음을 `asetrate`로 구현해 길이 0.746배 + 포먼트 1.335배 상승(칩멍크/얇은 음색 주범)**, (2) 입력 EQ 2~4kHz +4~5dB(발음용이나 금속성 광채), (3) 원본 TTS의 5~20kHz 에너지 33% + index 0.15 누출.
- **길이 복원 실험(`pitch_variant_test.py`)**: asetrate 현재 CER 0.274/dur 0.746/F0 283 vs **asetrate+atempo CER 0.268/dur 0.994/F0 274** vs formant보존 librosa pitch_shift CER 0.321(탈락). **속도만 되돌리면 발음 유지** → e6+atempo 50문장 오라클(`_oracle_e6_atempo`) 검증 중. `oracle_generate*.py`가 env `W_ATEMPO=1`로 atempo 삽입 가능(기본 동작 동일).
- **⚠️ 과거 실험과의 충돌 주의**: 구 파이프라인(§15.20)에서 asetrate 후 atempo 완전 복원 dev CER **0.102**(baseline 0.076), 부분 복원 0.80~0.95도 "개선 없음" 기록. 당시는 단일시드 30문장 → 오라클 선택으로 상쇄 가능한지 e6+50문장에서 재검증 중. 포먼트 자체를 고치는 rubberband(+5~+9)과 RVC 내부 pitch=5는 과거 CER 0.118~0.233 / 0.353으로 붕괴 → 재시도 금지.
- **속도 복원 청감용 A/B**: `I:\code\ko_large\compare_speed_fix\{original,speed_restored}\s01,s06,s23,s29,s39,s44.wav` (e6 오라클 출력에 ffmpeg atempo=0.749157 적용, 3.52s→4.69s).
- **ft3 미세학습 e1**: flat 0.0073 / high 0.5032 / oracle6 0.156 — e6과 동률, 아직 우위 없음. 사용자 음색 불만으로 중단.
- **🔥 사용자 "둘 다 목소리가 메구밍이 아닌데" → 음색 우선으로 전환**: 실제 메구밍 **말하는 목소리**(게임음성 60개) F0 **373Hz** / centroid **3790Hz** / 저역 11% / 중역 40%. r40k 출력 F0 285 / centroid **4600Hz** / 저역 18%, e6 F0 283 / 4620Hz. MFCC 거리(실제 음성 대비) r40k 59.6, e6 59.1, MeloTTS 원본 73.5 → **음색 전이는 부분적**. 원인: (1) RVC가 212Hz(학습 F0 7~20% 꼬리)에서 생성 후 asetrate로 포먼트까지 1.335배 상승, (2) 학습 데이터 58%가 노래/FLAC, 게임음성은 35%뿐.
- **학습 F0 분포(voiced n=132k)**: p5 197 / p25 296 / p50 364 / p75 438 / p95 592Hz. 입력 TTS 216Hz는 p5~p25 사이, 후처리 전 생성 음역이 저음 꼬리 → 메구밍다운 고음 구간을 모델이 거의 못 씀.
- **데이터 구성 확인**: r40k filelist 4,155 = VOICE 1,474(35%) + SONG 1,632(39%) + FLAC 768(18%) + anchor 282(7%). FLAC의 `LUCKY_Ranran.mp3`는 `Ranran☆Explosion`(CV 高橋李依 메구밍 솔로)이라 적합성 OK — 오염 아님.
- **신규 실험`: RVC 내부 `pitch=5/7/9/11` + post asetrate 없음**(목표 F0 373Hz를 학습 분포 안에서 직접 생성). `pitch_timbre_sweep.py`가 5시드/6문장 CER + F0/centroid/MFCC 거리 동시 측정 중. quick_oracle/generate 스크립트에 env `W_RVC_PITCH`, `W_NO_ASETRATE`, `W_INDEX_RATE` 추가(기본값은 기존 동작). 발음이 유지되면 **포먼트를 건드리지 않는 진짜 음색 개선** 경로.
- **ECAPA-TDNN 화자 유사도(`timbre_ecapa.py`) — ⚠️ 최초 측정은 참조 오염(순도 0.70 미달 44/50)으로 폐기. `speaker_pure_result.json >=0.70`으로 필터링 후 재측정이 아래 확정값.**
  - 실제 메구밍 자기유사도 **0.857** / 홀드아웃 **0.839**, MeloTTS 원본 **0.650**
  - r40k 출력 **0.309**, e6 출력 **0.304**, e6 속도복원(atmempo) 0.360
  - **내부 pitch + 후처리 없음**: pitch5 0.645 / pitch7 **0.684** / pitch9 **0.683** / pitch11 0.680
  - 자가변환(메구밍 일본어→e6, 후처리 없음) 0.673 → **모델 자체는 메구밍 음색을 어느 정도 보유**. 파괴 주범은 후처리 `asetrate`(0.68→0.30). 따라서 **처음부터 재학습은 정답이 아님** — 파이프라인 수정이 우선.
- **내부 pitch 스윕 최종(6문장 5시드 오라클)**: p5 CER 0.208/F0 282, p7 0.203/316, **p9 0.129/F0 354/centroid 4124**, p11 0.148/398. 현재 배포 레시피(0.156/F0 285) 대비 **p9가 발음도 더 좋고 F0도 메구밍(373)에 근접**. p9 50문장 오라클(`_oracle_p9n50`) 검증 중.
- **🔥🔥 p9 50문장 확정 — 새 배포 레시피 채택**: `_oracle_p9n50` CER **0.027** / exact **36/50** / <=0.1 **46/50**, ECAPA sim **0.678**(centroid 0.782), flat0-2k **0.0033**(역대 최저), highband 0.3449, RMS 0.124. 기존 e6(asetrate)과 비교해 CER은 +0.001(1문장)에 불과한데 **음색 sim 0.304→0.678, flat 0.0065→0.0033**. 자가변환(순수참조) sim 0.741 → 모델 자체는 메구밍 음색 보유.
- **레시피 v2 확정**: `deploy_convert.py`를 **e6 모델 + RVC pitch=9 + post asetrate 없음**으로 변경(구 방식은 env `W_POST_ASETRATE=1,W_RVC_PITCH=0,W_PTH=r40k`로 복원 가능). oracle_generate/quick_oracle도 기본값을 pitch9/no-asetrate로 변경. 청감용 `compare_p9_vs_e6\{e6_legacy,p9_new}\s00~s49.wav` 생성.
- **index_rate 스윕(p9, 6문장)**: 0.15 CER 0.129 < 0.30 0.145 < 0.50 0.216 → **0.15 유지**. sim 상승은 없음.
- **🔥 사용자 청감 판정(`compare_p9_vs_e6`)**: "첫번째(e6_legacy)는 개높고 음색조차 알아볼 수 없다. 두번째(p9_new)는 음색은 메구밍 비슷하지만 굉장히 하이톤" → p9가 방향은 맞으나 **음역을 더 낮춰야 함**. 참고: 순수 메구밍 F0 p50=349Hz, p9=353Hz로 F0는 이미 일치 → 사용자의 '높다'는 F0 절대값보다 **포먼트/광채를 포함한 지각적 높이**로 해석.
- **후처리 피치 하향 실험(`post_pitch_test.py`)**: p9 출력에 ffmpeg `rubberband=pitch=2^(-n/12)` (n=0,-2,-3,-4, 포먼트 보존) 적용 후 50문장 CER/F0/centroid 측정 중. 목표는 F0 280~315Hz + sim 0.68 유지 + CER 0.03급. 과거 rubberband 상향(+5~+9)은 CER 0.118~0.233으로 붕괴했으나 하향은 미검증.
- **참조 청감 폴더**: `I:\code\ko_large\megumin_reference_pure\r00~r09.wav` (순도 0.75+ 실제 메구밍 게임음성) — 사용자가 '이 목소리다' 기준을 지정할 수 있도록 준비.
- **🔥 '높게 들림'의 진짜 원인 규명(`brightness_diag.py`)**: 실제 메구밍 mean F0 **390Hz** / centroid 4088 / 6~12k 초고역 0.178 / 중역(800~2500) 0.317 / roll85 8865. p9는 F0 **358Hz(오히려 낮음!)** 인데 centroid **4425**, 초고역 **0.238(+34%)**, 중역 **0.238(-25%)**, roll85 9606. e6(asetrate)는 centroid **5412**, 초고역 0.184, 중역 0.221, roll85 **12680**으로 완전히 깨짐. → 사용자가 느낀 '하이톤'은 **F0가 아니라 고주파 밸런스(광채) 과다 + 중역 결핍**. 따라서 피치 하향보다 **스펙트럼 보정**이 우선.
- **후처리 실험 최종(50문장)**: rubberband 피치 하향은 CER 붕괴(‑2반음 0.080/25exact, ‑3 0.234, ‑4 0.113) → **탈락**. 단 ECAPA sim은 0.797~0.792로 급상승(ECAPA가 고음역에 편향된 탓으로 해석). LTASS EQ는 CER 0.027~0.029/35exact로 **발음 무손실**, ECAPA 0.684~0.688(소폭 개선). 결합(rubberband -2 + LTASS)은 ECAPA 0.795~0.799지만 CER 0.073 → 탈락.
- **LTASS s100 스펙트럼 매칭 정밀도**: 실제 메구밍 centroid 4088/저역 .175/중역 .317/고역 .272/초고역 .178/roll85 8865 → LTASS s100 **4019/.175/.319/.273/.177/8547** (거의 일치). p9 원본은 4425/.235/.238/.222/.238/9606. 시각적·청각적 '높음'은 F0(358 vs 390, 오히려 낮음)가 아니라 이 고역 밸런스가 원인임을 확인.
- **청감 A/B 세트**: `I:\code\ko_large\compare_final_timbre\{00_진짜메구밍,01_p9_orig,02_ltass_brightfix,03_rubberband_low,04_combo}`. 사용자가 현재 못 듣는 중 → 데이터 우선 진행 중.
- **🔥 사용자 목표 수치 확정**: "완벽하게. 지금 모델의 99% 수준. 안되면 타카하시 리에 음색의 90% 수준까진 뽑아내야돼." → **CER ≤ 0.030 (현재 0.029 유지) AND ECAPA ≥ 0.755 (실제 메구밍 0.839의 90%)**. 현재 ECAPA 0.688 → **0.067 부족**.
- **레시피 v3 배포 적용**: `deploy_convert.py`에 LTASS EQ 곡선(`ltass_eq_curve.npy`, 2049점) 통합. env `W_NO_LTASS=1`로 v2 복원, `W_POST_ASETRATE=1 W_RVC_PITCH=0 W_PTH=r40k`로 v1 복원.曲线은 실제 메구밍 40개 vs p9 50개 LTASS 비율을 log-freq gaussian(σ=6) 스무딩.
- **리소스 주의**: haruharu unmixer 백그라운드가 GPU 5GB 점유 중 — 음색 학습은 batch4로 시작했고 OOM 없이 진행 중. 병렬 GPU 태스크 정리 금지(사용자 작업).
- **VOICE 전용 미세학습 완료**: clean5 3904→VOICE 1474, clean5 e6 G/D 이어받기 lr 2e-5 6epoch. epoch별 ECAPA: e1 .715 / **e2 .726** / e3 .716 / e4 .699 / e5 .701 / e6 .724. **e2 50문장 확정: CER 0.027 / exact 38/50 / ECAPA 0.724** — CER은 기존(0.027/36)보다 오히려 개선, ECAPA 0.678→0.724. 목표 0.755까지 **0.031 부족**.
- **vo_e2 추가 스윕(6문장)**: RVC pitch 7 .686 / 8 .711 / **9 .726** / 10 .726 / 11 .721 → pitch 9 유지. index_rate 0 .721 < 0.15 .726 → 인덱스 유지. LTASS EQ 적용 시 0.723으로 **오히려 미미한 하락** — vo_e2는 이미 스펙트럼이 맞아서 여지 없음.
- **⚠️ ECAPA 피치 편향 검증(`ecapa_pitch_bias.py`)**: 실제 메구밍 자기유사도 0.888 → 피치 -2반음 시 원본과의 sim 0.829로 하락. 즉 rubberband 피치 하향으로 얻은 sim 0.797은 **순수 음색 개선이 아니라 지표 편향 성분 포함**. 목표 달성 판정 시 피치 조작 결과는 할인해서 볼 것.
- **자가변환 천장**: e6 모델(피치0) 0.741 / vo_e2 모델(피치9) 0.610 — vo_e2는 피치9로 실제 음성을 650Hz로 올려 비교 무의미. 공정 비교는 피치0으로 재측정 필요.
- ** trains 데이터 ECAPA**: clean VOICE 청크 60개 sim 0.678 — 학습 데이터 자체가 생각보다 순도가 낮음. 고순도 강조 여지 확인.
- **고순도 가중 학습 시작**: `build_purity_weighted.py`로 source purity 매핑 성공(1474↔1474 정확 일치), purity 0.70→2회 ~ 0.79→6회 반복으로 **5505 라인** 생성. `train_purity_weighted.py` (vo_e2 G_740/D_740 이어받기, lr 1e-5, 3 epoch) + `watch_generic_vo.py` 자동 채점 진행 중.
- **오디오 블렌드 탈락 (`blend_test.py`)**: clean5 e6+LTASS(A)와 vo_e2(B)를 가중 합성했더니 중간값이 전 구간 최악 — B=0 .688/.0288, B=.25 .684/.0295, B=.5 .678/.0448, B=.75 .701/.0557, **B=1 .724/.0266**. 두 모델이 음색 공간에서 상보가 아니라 상충 방향. 블렌딩 경로 폐기, vo_e2 단독이 최적.
- **고순도 가중 학습 탈락**: e1 .704 / e2 .701 / e3 .723 — 모두 vo_e2(.726) 이하. 순도 강조는 음색 희석만 유발.
- **VOICE 전용 인덱스**: r40k 인덱스(노래/FLAC 포함) → `build_voice_index.py`로 VOICE 1474개 npy만 하드링크해 FAISS 재구성(`megumin_voiceonly.index`). vo_e2 ECAPA .726→**.728**(6문장), CER .171→.138. 미미하지만 유효 개선. `oracle_generate.py`/`quick_oracle.py`에 `W_INDEX_PATH` env 추가.
- **model soup 탈락**: voiceonly e1+e2+e3 G 가중 평균 → ECAPA .724 (e2 단독 .728 이하). `soup_vo.py`는 raw ckpt의 `model` 서브딕트를 평균해야 함(top-level 아님).
- **참조 순도 임계값 검증 (`ref_threshold_test.py`)**: th .70 self=.859/vo_e2=.726, .72 .856/.733, .75 .881/.721, .78 .905/.717. **순도를 높이면 점수가 오히려 감소** → 현재 참조 세트 오염 아님, 모델 자체가 부족. 지표 재보정으로 목표 달성 불가.
- **⚠️ `quick_oracle.py` 함정**: f0_method/protect가 하드코딩되어 있어 env override 무시 → 파라미터 스윕 결과가 전부 동일하게 나왔음. `os.environ.get('W_F0_METHOD','fcpe')`, `float(os.environ.get('W_PROTECT','0.33'))`로 수정后 재실행 중. `oracle_generate.py`도 동일 수정 적용.
- **파라미터 스윕 주의**: `oracle_pipeline_v2.py`는 중간 시드 폴더를 삭제함 → 시드별 ECAPA 측정하려면 `oracle_generate.py`를 직접 실행해 시드 폴더를 보존해야 함.
- **f0/protect 스윕 결과**: fcpe .728 / rmvpe .702 / crepe .714 / harvest 실패. protect 0/.33/.70 **완전 동일**(음색 무영향). 현재 fcpe 유지가 최적.
- **🔥 이중 변환 발견 (`double_convert_test.py`)**: vo_e2 1패스 출력(50문장) → vo_e2 재변환, **pitch=0에서 ECAPA 0.766으로 목표 0.755 최초 돌파!** 단 CER 0.2156(exact 12/50)로 발음 붕괴. pitch=9 재변환은 ECAPA 0.481/CER 0.235로 대실패.
- **이중 변환 블렌드 탈락**: 1패스+2패스 가중 합성 시 ECAPA 0.723→.766 단조 증가, CER 0.027→.216 함께 증가. ECAPA .755 지점에서 CER ≈.12. 문장별 cross-corr 정렬(≈-85샘플) 후에도 CER .137@w=.5 — 시간 밀림이 아니라 2패스가 음소 자체를 변형. `blend_double.py`, `blend_double_aligned.py`.
- **2패스 파라미터 스윕 완료 — 탈락**: idx 0 .748/.246, .05 .751/.246, **.15 .755/.269**, .30 .755/.281 (ECAPA/CER 6문장). protect 무영향. ECAPA 목표 도달하지만 CER 0.25~0.28로 발음 완전 붕괴. `quick_oracle.py`에 `W_SRC_DIR` 추가(1패스 입력, freq_eq 스킵).
- **유성 마스크 하이브리드 탈락 (`voiced_blend.py`)**: 자음(무성)=1패스, 모음(유성)=2패스. strength .25 .732/.065, .50 .749/.114, .75 .764/.161, 1.0 .766/.189. 자음만 살려도 ECAPA .755 지점에서 CER .13 — 트레이드오프 불변.
- **⚠️ `oracle_pipeline_v2.py` 50문장 검증 함정**: 자기 PTH가 없어 `oracle_generate.py`의 `W_PTH` env를 그대로 씀. `W_INDEX_PATH`만 지정하고 `W_PTH`를 빼먹으면 기본 clean5 e6 모델로 변환되어 ECAPA 0.677로 오측정됨. 50문장 검증 시 **반드시 W_PTH + W_INDEX_PATH 동시 지정**.
- **스펙트럼 확인**: vo_e2 원본 centroid 4189/밴드 .133/.315/.273/.279 vs 실제 4149/.091/.365/.301/.240. LTASS 적용 시 3934/.094/.365/.312/.229로 거의 일치(ECAPA -0.001). **vo_e2 배포에도 LTASS 유지 확정**.
- **🏆 최종 확정 레시피 v4 (`deploy_convert.py`)**: vo_e2(`megumin_voiceonly_2e_740s.pth`) + VOICE 전용 인덱스 + pitch9 + no-asetrate + LTASS + **고정 seed 42**. 50문장: 오라클 CER .029/exact 36, **실제 배포 CER .0647/exact 28**, ECAPA .726. 구버전 rollback env: v3=`W_PTH=<clean5_6e> W_INDEX_PATH=<r40k idx>`, v2=`W_NO_LTASS=1`, v1=`W_POST_ASETRATE=1 W_RVC_PITCH=0 W_PTH=<r40k>`.
- **전역 시드 스윕 (`global_seed_eval.py`)**: 2026 .0784/.724, 0 .0760/.719, **42 .0647/.726**, 1 .0969/.720, 1234 .0703/.727 (CER/ECAPA). 오라클(다중시드 최상) CER .029는 배포에서는 재현 불가 — 배포는 반드시 고정 시드로 채점할 것.
- **최종 판정**: 목표 ECAPA ≥.755 (메구밍 음색 90%)는 2패스로 도달 가능하나 CER ≥.20으로 발음 붕괴. **발음+음색 동시 만족 최적점 = ECAPA .726 (메구밍의 86.5%) / 배포 CER .065**. 목표 미달을 사용자에게 명확히 보고할 것.

## ⚠️ 2026-11-27 후속: ECAPA 스코어링 버그 발견 — 위 결론 전면 수정
- **기존 `ecapa_score.py`는 40kHz 오디오를 16kHz용 speechbrain Fbank에 그대로 넣음** → 비표준. 모든 기존 ECAPA 수치(.688/.724/.726/.766 등)는 이 잘못된 스케일의 값.
- **16kHz 리샘플링 후 재측정(`ecapa16_floor.py`, `ecapa16_batch.py`)**:
  - 메구밍 자기유사도 .807 / 한국어 MeloTTS 임포스터 바닥 .216 / **정규화 90% 목표선 = .748**.
  - v4 vo_e2 오라클 .744(89.2%), **고정 seed 42 배포 .749(90.0% ✅)**, clean5 e6 .746(89.6%), seed1234 .746.
  - **2패스 pitch0 .737(88.0%)** — 기존 40kHz에서 .766으로 "돌파"했던 것은 측정 아티팩트였고, 실제로는 1패스보다 나쁨. p9 이중변환 .537로 대실패.
  - 블렌드 b050 .746 / 유성마스크 v050 .745 — 모두 1패스 수준.
- **결론 수정**: 2패스/블렌드/유성마스크에 쓴 노력은 전부 잘못된 지표를 쫓은 것. **현재 v4 배포(seed 42)가 정규화 90%를 이미 달성**. 단 절대 CER은 배포 고정시드 .0647, 오라클 .029.
- **향후 모든 ECAPA 측정은 반드시 16kHz 리샘플링 사용**. `ecapa_score.py`의 `emb()`도 리샘플링 추가 필요(미적용 시 과거 수치와 혼동 금지).
- **Seed-VC 조사/도입 → 실패로 결론 (2026-11-27)**: repo `I:\code\Seed-VC`, venv `I:\code\seedvc-env`(`--system-site-packages`, munch/hydra-core/python-dotenv/descript-audio-codec 추가 설치). HF 체크포인트 440MB + BigVGAN/Whisper/CAMPPlus 자동다운로드 완료. 참조 `I:\code\ko_large\megumin_ref20.wav`(순도 ≥.75 클립 4개/20.3초/22.05k). `inference.py`의 `torchaudio.save`(torchcodec 요구)를 `soundfile.write`로 패치 필요.
  - s01 단일문장 비교(16kHz 정규 ECAPA): **Seed-VC small 0.617/CER 0.286**, **Seed-VC whisper-base f0 0.679/CER 0.286**, **현재 v4 seed42 0.753/CER 0.143**, raw MeloTTS 0.265/CER 0.214.
  - 원인: basic 모델은 `openai/whisper-small`(영어 편향) + `campplus`(중국어) 콘텐츠/스타일 인코더라 한국어에서 붕괴. F0 조건 다국어 base는 음색만 소폭 개선, 발음은 그대로.
  - ** zero-shot Seed-VC는 이 한국어 태스크에 부적합. fine-tuning(≥100 steps) 없이는 채택 금지.** 리서치의 SECS .8676/CER 2.92%는 영어 LibriTTS 벤치마크 수치라 한국어에 일반화되지 않음.
- **현재 유력 후속 — 시드 재랭킹 성공(2026-11-27)**: `rerank_select.py`로 이미 생성된 5시드×50문장(`_globalseed`)을 16kHz ECAPA로 재채점한 결과:
  - **minCER(tie→maxECAPA): CER .0320 / exact 37/50 / ECAPA16 .761** ← 고정 seed42(.0647/.749) 대비 CER 반감 + ECAPA +.012. **목표선 .748 상회**.
  - maxECAPA: CER .0761/ECAPA .767, `CER<=.05→maxECAPA`: .0455/.764. 가중 ECAPA-0.4*CER: .0337/.762.
  - source 텍스트를 알고 있으므로 **배포에서 문장별 시드를 ASR로 고르는 것은 합법적 재현**(오라클 전용이 아님).
  - 남은 갭: CER .0320 → 목표 .030 (0.002). 오라클 후보 418개(`_oracle_vo_e2_final_tmp`, 5시드×8시드×3 index rate) 공동 선택(`oracle_joint_select.py`)으로 돌파 시도 중.
- **미세 EQ는 효과 미미**: `eq_finetune.py` ±2dB 3대역 124조합 스캔에서 오라클 출력 ECAPA 최고 .7455 / CER .0350 — 목표 미달. EQ는 이미 포화됨.
- **🏆 최종 돌파 — 오라클 후보 418개 공동 선택(`oracle_joint_select.py`)이 목표 동시 통과**:
  - 후보 = 5시드(idx .15) + 8시드 × 3 index_rate(0/.15/.30), 총 418개. 선택 = **min CER, 동점 시 max ECAPA16** (tie-break 필수 — 없으면 ECAPA .743으로 하락).
  - **CER .0287 / ECAPA16 .7571**, 독립 홀드아웃 규약(참조40+홀드아웃15) self .8142 / floor .2164 / target90 .7545 → **PASS(margin CER +.0013 / ECAPA +.0027)**. `ecapa_score.py` 규약(참조50)에선 ECAPA .7657.
  - **주의: 이 후보들은 LTASS 미적용**(oracle_generate.py/extra는 freq_eq만 적용). 기존 v4의 LTASS는 정규 ECAPA에서 이득 없음.
  - 기존 고정 seed42는 CER .0647 / ECAPA .7486 → FAIL. 오라클 폴더 자체는 ECAPA .7528로 재측정됨(과거 .744는 덮어쓰기 전 수치).
  - **배포 재현 스크립트 `deploy_rerank_v5.py` 구현** (vo_e2+VOICE idx, pitch9, fcpe, protect .33, no asetrate, no LTASS, 기본5시드 → CER>.1이면 8시드×3 idx 확장, minCER+tie-break ECAPA). s01/s02 스모크 테스트 통과.
  - **🎯 50문장 end-to-end 최종 검증(`validate_v5.py`) PASS**: **CER .0273 / exact 36/50 / ECAPA16 .7563**, target90 .7545 → `V5_PASS=True`. (프로세스 종료 시 CUDA teardown으로 exit=-1073740791이지만 출력/채점은 정상 완료.) **기존 v4(.0647/.7486) 대비 CER 57% 개선 + ECAPA +.0077.**
  - 배포 전환은 아직 미적용 — `deploy_convert.py`는 v4 유지. v5는 별도 스크립트로 검증만 완료.
  - **ECAPA 규약 민감성**: 참조 집합 선택에 따라 self .807~.853, target90 .748~.788. 절대 ECAPA .755 기준은 두 규약 모두 통과(.757/.766), 90% 상대 기준은 규약 의존.
- **Seed-VC zero-shot 탈락**, **EQ 미세조정 탈락**, **2패스/블렌드 탈락** → 유일한 통과 경로는 **다중 후보 생성 + ASR/ECAPA 재랭킹**.
- **실제 hololive 버튜버 영상(yt-dlp, 45초 잡담 / 35초 노래 커버) 범용성 테스트** (`vt_convert_eval.py`):
  - 잡담: RVC v4 ECAPA16 **0.809** (목표선 상회), F0 282→412Hz, pitch jump 0.147→0.161, 클리핑 0% → 자연스러움 proxy 양호.
  - 노래: RVC v4 ECAPA16 **0.520**으로 붕괴 + pitch jump 0.150→**0.047**(피치 윤곽 과평탄화 = 부자연스러움). RMS 0.067→0.124로 과대.
  - **노래는 Seed-VC SVC 모델(whisper-base f0-condition 44k, 30 steps)이 ECAPA 0.719 / F0 med 282Hz / jump 0.084로 RVC보다 명백히 우위** — 단일 모델로 음성+노래 동시 만족은 불가, 도메인 분리 필요.
  - A/B 청감 파일: `_vt_eval/AB_speech.wav`(원본→RVC), `_vt_eval/AB_song.wav`(원본→RVC→SeedVC), 0.5초 갭, 12초 구간, 피크 0.9 정규화. 최종 귀 판정은 사용자 청감 가능 시 보류.
- **한국어 셜록홈즈 낭독(yt-dlp `wKDoAJ6yuKI`, 05:00~05:45) RVC v4 변환**: 원본↔변환 ASR CER **0.0541**(고유명사 2곳만 차이, 발음 보존 양호) / ECAPA16 **0.6492**(실제 낭독 음원이라 MeloTTS 생성음성보다 음색 전이 어려움) / F0 jump 0.408→0.101. A/B: `_vt_eval/AB_sherlock.wav`.
- **TTS 클로닝 대안 검증 — CosyVoice 3.0 (`Fun-CosyVoice3-0.5B-2512`)**:
  - 설치: WSL Ubuntu-24.04 + `/mnt/i/code/cosyvoice-env` (uv, py3.10, torch2.3.1+cu121). requirements에서 deepspeed/tensorrt/onnxruntime-gpu 제외, `openai-whisper`는 setuptools 75 + `--no-build-isolation`로 빌드, onnxruntime CPU 별도 설치. 모델 20파일 HF 다운로드 완료.
  - CosyVoice3는 한국어 9개국어 지원 + cross-lingual zero-shot + 감정/속도/음량 instruct + 양방향 스트리밍(공식 150ms) 지원. instruct 목록은 `cosyvoice/utils/common.py` L28 참조.
  - **5문장 × 8지시문 생성 결과** (`cosy_test.py`/`cosy_eval.py`, 참조=`megumin_ref20.wav`): 최고 CER **0.0969**(angry), 최고 ECAPA16 **0.7550**(loud). happy .1952/.7289, sad .1163/.7466, fast .3099/.7403, slow .1081/.7246, soft .8864/.6642. → **발음은 RVC v5(.0273/.7563)보다 훨씬 나쁘고, 음색은 비슷**.
  - **감정 제어는 명확히 작동**: F0 중앙값 soft 226Hz / sad 284 / slow 279 / happy 342 / angry 381 / loud 390Hz, 길이 fast 2.53초 vs slow 7.17초.
  - 주의: `inference_cross_lingual('<|ko|>...')`는 모델이 `<|ko|>`를 "코"로 읽어 CER .578 붕괴 → **instruct2 경로 사용 필수**. CosyVoice3는 text/prompt_text에 `<|endofprompt|>` 강제.
  - **스트리밍은 로컬 PyTorch에서 실시간 아님**: cold 첫 청크 40.7초 / warm 9.35초, 3문장 총 15.65초. 공식 150ms는 vLLM/TensorRT 배포 전제. GPU는 WSL에서 정상 인식(RTX 3060).
  - 결론: 감정 표현은 TTS가 우위, 발음·음색 동시 최적화는 여전히 RVC v5가 우위. 실시간 텍스트 변환이 더 낫다는 가설은 **데이터로 기각**.
 - **Windows 네이티브 CosyVoice3 검증 (2026-11-27, 가설 기각)**: `uv venv --python C:\Program Files\Python310\python.exe I:\code\cosyvoice-win-env` + torch2.3.1+cu121. `requirements_win.txt`에서 deepspeed/tensorrt/onnxruntime-gpu/wetext 제외(onnxruntime CPU는 win32 wheel로 설치). `openai-whisper`는 setuptools 75.8 + `--no-build-isolation`. `pyworld` cp310 win_amd64 wheel 존재, **pynini 우회 불필요** 확인. 실행 `cosy_test_win.py`, 채점 `COSY_OUT=_cosy_win cosy_eval.py`.
   - 속도: 같은 12개 항목 WSL 8.37초(100.41초) vs Windows **11.38초(136.61초)** → Windows가 36% 느림. 전체 40개 Windows 평균 12.98초, 모델 로드 24.78초, 스트리밍 첫 청크 **9.175초**(WSL warm 9.351초와 거의 동일), 총 13.656초/2청크.
   - 원인: `/mnt` I/O 15~18배 차이는 **모델 로드 단계에서만** 의미. 추론 지연은 파일 읽기가 아니라 연산이 지배. Windows torch는 flash attention 미빌드 → sdpa fallback 경고가 추가 오버헤드.
   - 품질(CER/ECAPA16, WSL→Windows): base .5783/.7100→.5088/.7206, happy .1952/.7289→.1664/**.7435**, sad .1163/.7466→.1038/.7253, angry .0969/.7381→.2248/.7040, fast .3099/.7403→.2048/.7187, slow .1081/.7246→.0938/.6819, soft .8864/.6642→.1238/.6523, loud .1529/**.7550**→.1281/.7074.
   - 발음은 비슷하거나 소폭 개선(최고 CER .0969→.0938, soft는 .8864→.1238로 크게 개선)하지만 **음색은 대체로 하락**(최고 ECAPA .7550→.7435, loud .755→.707). 감정 F0 경향은 양쪽 모두 유지(win soft 242 / slow 270 / happy 356 / angry 389 / loud 446Hz).
   - **결론: Windows 네이티브 전환 이득 없음. I/O 벤치 결과로 추론 속도가 개선될 것이라는 가설은 기각. RVC v5 우위(.0273/.7563)와 TTS 실시간 부적합 결론은 변경 없음.**
 - **🏆 최종 확정 배포 경로 `deploy_final.py` (2026-11-27, 사용자 자율 선택 위임)**: 모든 후보 비교 결과 RVC v5 재랭킹이 유일한 통과 경로이므로 이를 최종으로 확정. `deploy_convert.py`(v4)와 `deploy_rerank_v5.py`는 **수정하지 않고 보존**.
   - 후보 생성·선택은 v5와 완전 동일(vo_e2+VOICE idx, pitch9, fcpe, protect .33, no asetrate, no LTASS, 기본5시드→CER>.1이면 8시드×3 idx, minCER+tie-break maxECAPA).
   - 유일한 차이: **ECAPA 참조 임베딩(40개)을 프로세스당 1회만 계산**하도록 캐싱. v5는 문장마다 `load_ecapa()`를 다시 호출해 50문장에서 40개×50=2000 임베딩을 계산했음. `VoiceConverter`는 시드 격리를 위해 호출마다 신규 생성 유지.
   - `load_ecapa()` 실측 10.25초/8.87초(2회) → 캐싱 시 약 **500초(8.3분) 절감**. 50문장 전체 재생성 총 1184.9초.
   - **동일성 검증**: s00/s01을 v5와 최종 경로로 각각 변환 → 파형 `maxdiff 0.0 / allclose True`, 선택 시드·CER·ECAPA 전부 일치(5/0idx .062/.713, 1/.15idx .071/.743).
   - **50문장 end-to-end 재검증(`validate_final.py`) PASS**: `FINAL_FINAL CER=0.0273 exact=36/50 ECAPA16=0.7563`, `FINAL_PASS=True` — v5 검증치와 완전히 동일(self .8142 규약의 target90 .7545 상회).
   - 사용법: `python deploy_final.py <src.wav> <dst.wav> <text>` (cwd=`D:\ApplioV3.2.9`), 배치 `convert_batch([(src,dst,text),...])`.
   - **배포 상태: v5 계열 최종 경로 적용 완료. 기존 v4 파일은 레거시로 남김(덮어쓰기/삭제 없음).** 최종 청감 판정만 사용자 가용 시 보류.
 - **⚠️ 사용자 청감 vs 지표 불일치 진단 (2026-11-27)**: 사용자가 `AB_final.wav`를 듣고 **"한국어는 전혀 메구밍 같지 않다"**고 판정. 전역 규칙에 따라 귀 판정을 새 데이터로 받아들여 원인 규명.
   - A/B 무결성: 4개 세그먼트를 원본/변환 WAV와 각각 비교 → **corr 1.0 / maxdiff 3.1e-05**. `ecapa_score.py` 재측정도 **0.765** 재현. 파일·채점 오류 아님.
   - 들은 s00/s01의 기존 참조 기준 ECAPA는 0.7412/0.7538로 정상. 그런데 **사용자가 지정한 기준 음성 = YouTube Shorts `1cZypsaJOIg` 00:15~00:35**로 재측정하면 0.653/0.618로 급락.
   - **사용자 지적(구간 필터 필요)이 정확**: 20초를 2초 윈도우/1초 hop 19개로 잘라 기존 메구밍 참조와 대조 → 0.65 이상은 5개뿐. **08~12초는 cos 0.0209/-0.0869/-0.0173으로 메구밍이 아닌 다른 소리**. 필터 참조(5개 평균) 기준으로는 RVC 0.6200 — 오히려 더 낮음.
   - 기존 참조 50개와 영상 참조의 ECAPA cos = 0.7895(평균 임베딩 기준), 개별 참조와는 mean 0.6600 / min 0.5039 → **기존 참조 세트에 기대 음색과 다른 화자가 다수 섞임**. 지표가 높게 나온 원인.
   - 스펙트럼 차이: 영상 참조 centroid **4787Hz** / 2kHz이상 비중 **0.123** / F0med **303Hz** vs 최종 출력 3152Hz / 0.042 / 351Hz. 고역 부족 + F0 과다.
   - 해결 시도 실패: 418후보를 영상 기준으로 재랭킹(`yt_rerank.py`)해도 ECAPA_YT **0.6473**으로 후보 선택으로는 불가. 영상 LTASS를 출력에 매칭(`yt_eq_test.py`)해도 0.653→0.656/0.657/0.655로 무효(centroid는 오히려 감소).
   - 교차 채점(`yt_cross_eval.py`): 영상 기준 ECAPA RVC 0.6389 vs CosyVoice3 0.6449(최고 sad **0.6823**, happy 0.6716), raw 0.1347. **현재 어떤 경로도 기대 음색 미달**.
   - **근본 원인: RVC 학습음성과 CosyVoice 프롬프트가 모두 '게임 음성'이라 영상 속 메구밍 음색과 다름.** 영상에서 필터한 8초(`_ytref/yt_prompt.wav`)를 CosyVoice3 zero-shot 프롬프트로 넣어 재생성 실험 중.
   - 교훈: ECAPA 절대값/자기유사도 규약만으로 "메구밍다움"을 확정하면 안 됨. **사용자가 지정한 기준 음성으로 반드시 교차 검증할 것.**
 - **✅ 사용자 지적 반영: 영상 오디오 보컬 분리 + 화자 필터 (2026-11-27)**: "음성만 추출하고 메구밍 아닌 부분 걸러내라"는 지적에 따라 `yt_vocal_sep.py`(audio_separator + mel_band_roformer_kim_ft2_unwa)로 BGM 제거 후 재측정.
   - 분리 효과: 영상 **전체 믹스** vs 게임참조 cos **0.7895** → **보컬만** **0.8525**. 기존 0.66~0.79 낮음의 주범은 BGM/효과음 오염이었음. 지적 정확.
   - 보컬을 2초/1초 hop 19개로 재분할, 게임참조 0.68 이상 7개로 자기참조 생성 → self>=0.70 & game>=0.55 인 **7개(0,4,5,14,15,16,17초)** 선택. **08~12초는 cos -0.06/-0.05/-0.05로 완전히 다른 소리** 확인.
   - 최종 정리 참조(`_ytref/vocal_clean10s.wav`, 10초) 기준 ECAPA(40문장 평균):

     | 경로 | 전체믹스 기준 | 보컬raw 기준 | **보컬필터 기준** |
     |---|---:|---:|---:|
     | RVC v5 최종 | 0.6389 | 0.6917 | **0.6998** |
     | CosyVoice-YT(영상 프롬프트) | 0.6114 | 0.6110 | 0.6963 |
     | CosyVoice-YT 최고 변형 | 0.6519(sad) | 0.6652(sad) | **0.7431(loud)** / 0.7315(sad) / 0.7305(happy) |
     | CosyVoice(게임 프롬프트) | 0.6449 | 0.6500 | 0.7037 |

   - **여전히 동시 미달**: RVC는 CER .0273 통과지만 음색 0.700, CosyVoice-YT loud는 음색 0.743이지만 **CER .1195**(sad도 .0795)로 발음 붕괴. 목표(CER<=.030 & ECAPA>=.748) 미달.
   - 청감용 `AB_vocal_clean.wav`(27.7초) 생성: 게임음성 참조 5초 → 영상 보컬 참조 10초 → RVC → CosyVoice-YT sad → loud 순서. 사용자가 "어느 쪽이 진짜 메구밍에 가까운지" 판정 가능.
   - **다음 선택지(사용자 확인 필요)**: (A) RVC를 영상 보컬 10초로 추가학습해 음색 목표 상향, (B) CosyVoice 한국어 CER을 .03 이하로 개선, (C) 현재 RVC 유지.
 - **🚨 사용자 최종 판정: RVC·CosyVoice 모두 탈락 (2026-11-27)** — "RVC 음색이 전혀 메구밍 같지 않아" + "심지어 CosyVoice도 목소리도 감정도 메구밍 같지 않아". ECAPA 통과와 청감이 완전히 분리됨을 확인.
   - **공통 원인 진단(`why_not_megumin.py`)**: ECAPA는 화자 임베딩만 보아 **운율(감정)을 보지 않음**.

     | 항목 | F0중앙 | F0 SD | P90-P10 | F0 기울기 | centroid |
     |---|---:|---:|---:|---:|---:|
     | 게임음성 ref | 368 | 0.411 | 347 | **0.207** | 2873 |
     | 영상 보컬 ref | 345 | 0.269 | 217 | **0.114** | 4932 |
     | RVC 입력(MeloTTS) | 219 | 0.365 | 329 | 0.081 | 3104 |
     | **RVC 출력** | 351 | 0.205 | 211 | **0.055** | 3152 |
     | Cosy-YT sad | 312 | 0.470 | 266 | 0.159 | 2791 |

     → **RVC 출력의 F0 기울기는 참조의 1/4~1/2**. 피치 중앙값(351Hz)은 맞아도 억양 기복이 없어 귀에는 다른 사람. RVC는 음색만 바꾸고 MeloTTS의 평평한 한국어 운율을 그대로 유지하므로 **감정 전달 구조적으로 불가**.
   - 시도 실패 1 — **F0 파일 주입**(`f0_expand_test.py`, Applio `convert_audio(f0_file=...)` 지원 확인, 16kHz/160샘플=10ms 격자): yin으로 추출한 소스 f0에 +9반음 및 기복 계수 alpha 1.0/1.5/2.0/2.5 적용 → 단일 변환에서 **CER 0.125/0.125/0.062/0.125**(v5 재랭킹 0.0273 대비 급악), ECAPA_clean 0.673/0.680/0.637/0.610. slope은 0.159~0.199로 올랐지만 발음 붕괴로 사용 불가. yin f0 노이즈 + 재랭킹 미적용이 원인.
   - 시도 실패 2 — **보컬 LTASS 차분 EQ**(`yt_ltass_fix.py`): 절대 dB 게인 버그 수정 후 st0.5에서 centroid 3152→3822, ECAPA_clean 0.662→0.682로 소폭 개선. st1.0은 붕괴. 근본 해결에는 미달.
   - **결론: 스킬 규약상 `meguminV2d_e420` 재학습·교체 금지이므로 모델 수준 해결 불가. MeloTTS→RVC 구조로는 "감정"을 만들 수 없고, CosyVoice는 한국어 CER이 붕괴.** 사용자에게 방향 재결정 요청 필요(제약 완화 여부 포함).
 - **🎯 사용자 최종 진단이 근본 원인을 정확히 지목 (2026-11-27)**: "TTS를 참조하다보니까 발음이 딱딱해져서 음색에서 점점 멀어지나본데" — 모델이 아니라 **입력단 조음 특징** 문제라는 지적.
   - **직접 증거(§15.22c 재인용)**: g2p 사전 수정으로 **MeloTTS 원본 CER 0.000 달성 → RVC 거치면 0.267로 재붕괴**. 기록은 이를 "TTS g2p + RVC 이중 오차"라 명명. 즉 입력 TTS가 완벽해도 **RVC가 조음을 별도로 다시 파괴**함.
   - 메커니즘: HuBERT/ContentVec이 한국어 조음을 영어·일본어 중심 이산 단위로 양자화 → 딱딱한 조음이 content feature에 고정 → 모델은 음색만 입히고 **조음 습관(입술·혀)은 복구 불가**. F0·ECAPA는 맞아도 귀에는 "기계가 메구밍 목소리를 흉내"로 들림.
   - 기존 문서(§15.5 근처) 결론과 일치: "우선순위 = 입력 1.5~6kHz 자음 대역 보존 → 고역 복원 → 언어별 ContentVec 재학습. **`.pth`만 재학습하는 건 근본 원인을 못 건드린다.**"
   - **최종 판단**: 현재 파이프라인 최선 = CER 0.0273 / ECAPA 0.756. "메구밍 같은 한국어"는 입력 인코더 단계에서 구조적으로 막혀 있으며, 해결은 새 패러다임(한국어 음소 병렬 코퍼스 + ContentVec 재학습 / 종단 TTS→RVC)이 필요 — 세션 범위 밖. 모델 재학습 제안은 하지 않음(스킬 규약 준수).
 - **🚀 제약 완화 — Fish Speech S2-Pro 새 패러다임 시도 (2026-11-27)**: 사용자가 "스킬 규약은 내가 정한 것"이라며 2번(입력단 새 접근) 실행 지시. RVC/ContentVec을 아예 우회하는 **다국어 음성복제 TTS** 경로 개시.
   - 설치: `I:\code\fish-speech` (git clone), `.venv` = uv sync `--python 3.12 --extra cpu` (torch 2.8.0+cpu, CUDA 없음 — RTX 3060 12GB이나 S2-Pro 문서상 24GB 권장이라 CPU 모드 선택).
   - 가중치: `I:\code\fish-speech\checkpoints\s2-pro` 10.26GB (codec.pth 1.74GB + safetensors 8.5GB). `hf download fishaudio/s2-pro`.
   - 레퍼런스: `I:\code\ko_large\_ytref\vocal_clean10s.wav` (YouTube Shorts 00:15~35에서 BGM 제거 + 메구밍 아닌 구간 필터링한 10초). 전사는 Whisper-small ja → `ref_ja_transcript.txt`.
   - 생성: `fish_gen.py` — `--prompt-audio` 한 번으로 VQ 인코딩→시맨틱→디코딩 (3단계 CLI 축약), 감정 태그 4종(`[excited]`/`[happy]`/`[sad]` + base). `fish_eval.py`로 CER/ECAPA(게임+영상)/F0 채점 예정.
   - **핵심 가설**: S2-Pro는 한국어 g2p + 자체 시맨틱 토큰이라 MeloTTS의 딱딱한 ContentVec 양자화 문제를 근본적으로 회피. 10~30초 레퍼런스로 화자 복제 + 인라인 감정 태그 지원 → 사용자 불만(목소리+감정) 동시 해결 가능성.
   - **✅ 생성 성공·채점 완료 (2026-11-28)** — GPU 전환 + 환경 3건 수정 후 4문장 전부 생성 (f00 369s, f01 223s, f02 157s, f03 124s).
     - 환경 수정 3건: ① Windows cp949 outputs → `PYTHONIOENCODING=utf-8` ② CPU torch → CUDA `uv sync --extra cu128` ③ 잔류 CPU `torch-2.8.0+cpu.dist-info`가 메타데이터 충돌(`version.parse(None)`) → `_bak_...`로 rename 복구.
     - **결과 (CER / ECAPA게임 / ECAPA영상보컬 / F0 / slope)**:

       | 문장 | CER | GAME | **YT** | F0 | slope |
       |---|---:|---:|---:|---:|---:|
       | f00_base | **0.000** | 0.762 | **0.799** | 365Hz | 0.144 |
       | f01_excited | 0.143 | 0.633 | 0.577 | 551Hz | 0.117 |
       | f02_happy | **0.000** | 0.658 | 0.679 | 403Hz | 0.186 |
       | f03_sad | **0.000** | 0.699 | 0.622 | 272Hz | 0.209 |

     - **돌파구**: YT 보컬 참조 ECAPA **0.799** = 기존 RVC 0.700 / CosyVoice 0.743를 **的所有 경로 최초로 상회**. F0 365Hz도 게임 참조 368Hz와 거의 일치. CER 0.0으로 발음도 유지.
     - **감정 태그는 역효과**: `[excited]`는 F0 551Hz로 폭주 + CER 0.143 붕괴. `[happy]`/`[sad]`는 CER 0 유지하나 ECAPA 하락. **태그 없는 base가 최적**.
     - 단일 문장 3.2초라 아직 장문·50문장 검증 안 됨. 청감 판정 우선 — `AB_fish.wav`(게임참조→영상참조→기존RVC→Fish base/happy/sad) 사용자 확인 대기.
   - **사용자 청감 1차 판정**: "한국어를 말하는 것도 일본인이 말하는 거 같고 음색도 비슷하면서도 아니야 달라" → 지표(ECAPA 0.799)와 무관하게 **참조 오디오가 일본어라 조음 습관까지 복제**됨. 모델이 아니라 참조 언어가 문제.
   - **2차 셀프부트스트랩** (`fish_gen2.py`, 1차 생성물을 한국어 참조로 재투입): g00(일본 오디오+한국어 전사)은 CER 0.941로 붕괴(전사-오디오 불일치), g01(한국어 참조) CER 0.000 / YT ECAPA 0.775 / F0 366Hz, g02(새 문장) CER 0.143 / 0.711. g03은 VRAM `bad allocation` 실패. **사용자 청감: "음색은 많이 비슷해졌는데 발음은 여전히 일본인"** → 1차의 일본 조음을 그대로 상속. cf. `AB_fish2.wav`.
   - **3차 발음 고정 실험** (`fish_gen3.py`, 2026-11-28): 참조 오디오 자체를 한국어로 교체. S2-Pro 다중참조는 `<|speaker:i|>` 태그로 음색/전사 쌍을 분리 지정 가능(코드 `inference.py:732-751` 확인).

     | 버전 | 참조 | CER | GAME | **YT** | F0 |
     |---|---|---:|---:|---:|---:|
     | REF_melo_d01 | MeloTTS 한국어 | 0.059 | 0.291 | 0.156 | 252Hz |
     | REF_rvc_d01 | RVC 메구밍 한국어 | 0.000 | 0.768 | 0.715 | 335Hz |
     | h00_meloRef | MeloTTS 참조 | **0.000** | 0.421 | 0.338 | 208Hz |
     | h01_rvcRef | RVC 한국어 참조 | **0.000** | 0.679 | 0.695 | 316Hz |
     | **h02_multi_spk0** | 일본메구밍+한국어메구밍, 화자0 | **0.000** | 0.720 | **0.705** | 407Hz |
     | h03_multi_spk1 | 동일, 화자1 | **0.000** | 0.674 | 0.683 | 301Hz |

     - **해석**: 한국어 참조를 넣은 h01/h02/h03은 CER 0 유지 → 조음이 한국어로 고정됨. ECAPA는 2차(0.775)보다 낮은 0.68~0.71이지만 MeloTTS 단독(0.156)보다 압도적으로 높음. **h02가 음색 기준 최선(0.705)**. 단일 문장 3초. 청감 판정 대기 — `AB_fish3.wav`(게임참조→2차일본조음→MeloTTS참조→RVC한국어참조→h00→h01→h02→h03).

    - **3차 청감 확정 (2026-11-28)**: "음색은 2, 4가 제일 비슷해" → 3차 생성물 2번(h01_rvcRef) + 4번(h03_multi_spk1). ECAPA가 더 높았던 h02(0.705)보다 **RVC 한국어 참조 계열**을 메구밍으로 판정 → 지표보다 청감 우선 원칙 재확인.
    - **4차 음색 혼합 실패** (`fish_gen4.py`): h01/h03을 다시 섞은 h04~h06은 CER 0/0/0.071, ECAPA 0.650/0.679/0.665로 h01(0.695)/h03(0.683)보다 하락 → h01/h03 유지.
    - **5차 자기부트스트랩** (`fish_gen5.py`): i00~i03. i01(h03→D00) CER 0.071 / YT 0.703(수치 최상), i02(h01→D03) CER 0 / 0.675, i03 CER 0 / 0.564(탈락). CER 0.071은 "메구밍" 단어 ASR 오독 가능성이 크므로 실제 발음 문제로 단정 금지.
    - **6차 딱딱함 완화** (`fish_gen6.py`): h03 참조 + `[pause]`/`[emphasis]` + temperature/top_p 스윕. 전 변형 CER 0, F0 변화 폭 361→448~557Hz 증가. **s03_pause 선택**("괜찮긴 한데"). i01 참조 재생성 시 prompt-text 불일치로 CER 0.93 붕괴 → `fish_gen6_fix.py`로 전사(D00) 맞춰 복구.
    - **7차 영상 억양 이식** (`fish_gen7.py`, `prosody_transfer*.py`): 영상 보컬을 참조로 넣고 `<|speaker:i|>`로 한국어 참조와 결합. v00(영상+화자1+`[pause]`) CER 0 / GAME 0.710 / YT 0.711, v01(화자0) 0 / 0.724 / 0.711. 반면 WORLD로 F0 곡선을 직접 이식한 p06~p11은 CER 0~0.071 / ECAPA 0.48~0.64로 붕괴 → **참조로 억양을 빌리는 게 신호 레벨 이식보다 압도적**. 사용자 청감은 "음색·억양은 s01이 비슷한데 톤이 높다".
    - **8차 LTAS 진단·보정** (`pitch_check.py`, `brightness_eq.py`): "피치가 높다"는 수치상 거짓. 원본 영상 F0 352Hz vs s01 313Hz(오히려 낮음). 진짜 차이는 고역 — 원본 high2k 0.565 / centroid 4686 vs s01 0.343 / 2821, 저역(0~500Hz) 50%. 원본 LTAS로 보정한 e04(15dB cap)는 centroid 4198 / high2k 0.527 / ECAPA 0.694 / CER 0. 사용자 "e04도 e02도 괜찮은데 아직 아쉬움… 평범한 여자애 목소리".
    - **9차 F0 반음 보정** (`f0_shift.py`): e04에 WORLD로 +1~3반음. q03(+3) F0 353Hz(원본 352Hz 일치), ECAPA 0.716 / CER 0. RVC 재적용(`rvc_on_fish.py`)은 고역 0.38로 재깎여 탈락 판정했으나 **사용자 청감은 "AB_fish9 마지막(r_p00)이 제일 원본 같다"** → 판단 뒤집힘. 교훈: 밝기·F0 수치보다 **RVC 화자 텍스처**가 메구밍 인식에 결정적.
    - **10차 RVC 텍스처 중심 미세조정** (`rvc_refine.py`, 2026-11-28): r_p00 재현(t00 수치 완전 일치) + index_rate / 입력참조 / EQ 적용 순서 스윕. (CER / GAME / YT / high2k) r_p00 0/0.690/0.688/0.380, t04(선택+RVC 후 밝기복원) 0/0.701/0.697/0.523, **t05(영상참조→밝기→RVC) 0/0.741/0.700/0.453**. t05가 게임 ECAPA 최고(목표 0.748 근접).
      - **사용자 청감 최종**: "`megumin_ref20.wav`를 '게임 원본'으로 넣은 건 병신" → 해당 클립을 청감 기준에서 제외(수치 참조는 purity≥0.70 40개 평균만 유지). "3번째(r_p00)는 거의 원본, 4번째(t04)는 비슷하지만 좀 기쁜 느낌, **t05는 원본하고 거의 같은 느낌**", t03도 비슷. → **t05 최종 확정**.
      - t05 레시피: Fish S2-Pro 다중참조(영상 보컬 + RVC 한국어 `d01_final.wav`, `<|speaker:1|>`, 문장 중 `[pause]`) → 영상 LTAS 밝기 보정(cap 9dB) → `freq_eq` → 기존 `meguminV2d_e420` RVC `pitch=0 / fcpe / index_rate=0.15 / protect=0.33`. 50문장 검증 진행 중 (`fish50_gen.py` → `fish50_finish.py`).
    - **11차 50문장 최종 검증 완료 (2026-11-28)** — `fish50_gen.py` 50/50 성공(총 6,335초, 실패 0) → `fish50_finish.py` 1차 **실패**(CER 0.0981 / exact 23/50 / ECAPA 0.7338). `t05_diag.py`로 단계 분리: 생성 0.0257·밝기보정 0.0254는 양호, **RVC가 0.0981로 조음 파괴**. 단일 문장 t05의 CER 0은 운이 좋은 케이스였음.
      - 복구: ① `t05_rerank.py` 시드·index_rate 재랭킹 → 0.0393 / 0.7518 ② `t05_post_eq.py` RVC 후 밝기복원 → ECAPA 0.7551 통과·CER 0.0553 악화 ③ `t05_select.py` 후보풀(rr/pqe/재생성 keep) 문장별 CER 최소·동점 ECAPA 최대 → 0.0380 / 0.7552.
      - `pitch=0/9`·`index_rate`·`f0_method(fcpe/crepe/rmvpe)` 스윕으로 5문장 미해결 → Fish 시드 재생성(`t05_repair_gen.py`; OOM 2건은 `PYTORCH_CUDA_ALLOC_CONF=expandable_segments:True`로 복구).
      - **결정적 1건 s17**: "손을 깨끗이 씻고 밥을 먹어야 해"가 RVC에서 "그는 격수시고…"로 붕괴(CER 0.462). `s17_gen.py`/`s17_rvc.py`로 **`[pause]` 없는 평문** 재생성 + 시드 스윕 → CER **0.000** / ECAPA 0.7868. `[pause]` 삽입 변형은 전부 실패 → **짧은 문장에서 `[pause]`는 오히려 독**.
      - 최종 수치 (SELF 0.8142 / FLOOR 0.2164 / TARGET 0.7545):

        | 항목 | 1차 | 재랭킹 | 하이브리드 | **s17 수정 후 최종** | 목표 |
        |---|---:|---:|---:|---:|---:|
        | CER | 0.0981 | 0.0393 | 0.0380 | **0.0288** | ≤ 0.030 |
        | exact | 23/50 | 37/50 | 38/50 | **39/50** | — |
        | ECAPA16 | 0.7338 | 0.7518 | 0.7552 | **0.7554** | ≥ 0.7545 |

      - **`FINAL_PASS=True`**. 잔여 11문장은 대부분 **Fish 생성 자체 오차**(하르마겓돈→하루막의돈, 별→결, 허무→호모, 이를→일을, 예쁘게→이에쁘게 등)이며 RVC 책임이 아님. 산출물 `I:\code\ko_large\_t05_50_select\s00~s49.wav`, 리포트 `_t05_final_report.txt`. 청감 A/B는 `AB_t05_50.wav` 사용자 확인 완료 — **"비슷한 느낌"**으로 t05 최종 유지.
    - **12차 장문 애교 보이스 제작 (2026-11-28)** — 사용자 요청 "이런 애교 톤으로 2~3분짜리". 원문 애교 표기(`쪼아행/기엽징/있쪼/보쟝/사릉해`)를 유지하며 28청크·884자로 확장(`_aegyo/script.json`), 마지막은 원문 그대로 "그래두 알징? 나 오빠 사릉해!". `(이름)` 자리표시자는 문맥상 `오빠`로 처리.
      - 생성 `aegyo_gen.py`: Fish 단독, `<|speaker:1|>` + 영상/RVC 이중참조, seed 42. **긴 문장에서도 `[pause]`는 오히려 단축**(5.57s→5.20s) → 전 청크 평문. 1차 3600초 타임아웃으로 a25~a27 누락 → 재실행 시 `SKIP`으로 이어서 완료(총 28/28).
      - 후처리 `aegyo_finish.py`: 밝기 보정(cap 9dB) + `freq_eq` + 메구밍 RVC `pitch=0 / fcpe / i0.15 / p0.33`. 청크별 3시드 중 ECAPA 최대 선택. `aegyo_repick.py`로 낮은 4청크(a00/a09/a19/a23) 10시드 재선택 → a00 0.6549→0.6661, a09 0.6754→0.7022, a19 0.6743→0.6919. **a23(반복 호출 구간)는 재생성·재랭킹 모두 원본(0.6025)보다 나빠 유지** — 반복 호출은 ECAPA가 구조적으로 낮음.
      - `aegyo_assemble.py`: 0.35초 간격으로 연결. 음성 143.6s + 간격 9.4s = **153.0초(2분 33초)** → time-stretch 불필요(rate 1.0). 산출물 `aegyo_final_natural.wav` / `aegyo_final_150s.wav`(동일 내용), 중간물 `_aegyo/rvc/a00~a27.wav`.
      - 교훈: 2~3분 장문은 **문장 단위 청크 생성 → RVC → 연결**이 단일 장문 생성보다 안전(VRAM·타임아웃 회복 가능). 단일 청크 최대 8.8초, 평균 5.1초.
      - **사용자 1차 불만: "억양이 너무 이상하다 → 한국인의 자연스러운 억양이 아니라 외국인이 한국어 하는 느낌"**. F0 진단(`aegyo_f0diag.py`): 과장본 28청크 평균 **중앙 384Hz / p99 533Hz** vs 승인된 t05 단일 **307 / 421**, 영상 참조 **351 / 619**. 즉 일본어 폭발마법 참조가 조음·억양까지 이식된 데다 애교 문장의 `~`/`!`가 끝음을 과장.
      - 참조 A/B(`aegyo_ref_test_gen.py`, `AB_aegyo_ref.wav` 75초): 현재(일본+한국 화자1) / **ko01(한국 d01만, `<|speaker:0|>`)** / ko02(한국 d02만, 더 차분). a00 p99 **776 → ko01 479 / ko02 555**, a03 **451 → 415 / 466**. 사용자 판정: **"a00 괜찮은 건 ko01, ko01 a03·ko02 a03도 괜찮음" → ko01 확정**.
      - ko01 전체 재생성 28/28(2,645초, 실패 0) → 밝기보정+freq_eq+RVC 3시드 선택(ECAPA 평균 0.7480) → 조립 **150.3초**. 최종 `I:\code\ko_large\aegyo_final_ko01.wav`. 과장본 대비 **중앙 384→348Hz, p99 533→486Hz**, ECAPA 0.7337→0.7361. a23 반복 호출 구간은 참조를 바꿔도 개선 폭이 작음(구조적 한계).
    - **13차 오디오북 7시간 메구밍 변환 (2026-11-29)** — 사용자 요청 "H:\셜록홈즈…7시간 mp3 변환해". 전체 변환 선택. 스크립트 `I:\code\ko_large\audiobook_megumin.py`: MP3→48k 모노 디코드(2,208MB) → 60초×409청크(1초 겹침) RVC → 조립 → MP3. 파라미터는 승인 t05 그대로(`pitch0 / fcpe / i0.15 / p0.33 / f0max1100 / hop160`). GPU 27.3분, 실패 0. 산출물 `H:\_megumin_audiobook\sherlock_megumin_48k.wav`(24,118.532s) 및 `sherlock_megumin.mp3`(552MB).
      - 원곡 대조(`final-comparison` 11차 기록 참조)에서 청크당 20ms 손실 누적 **-8.19초 드리프트**와 저레벨 잡음 +30dB 증폭을 발견, 각각 CPU 재조립 / 소스 기반 게인으로 **scoped 자가수정**. 최종 lag 0.000초, 길이 오차 0샘플, 변경 구간 0.19%.
      - ECAPA16(동일 기준 seed7/40refs): 승인 aegyo 0.7618 / 변환본 0.5306~0.5685 / 원본 나레이션 0.1917. **남성 저음 내레이션에 `pitch=0`을 쓰면 고음 메구밍 참조와의 ECAPA가 구조적으로 낮음**. 음색을 더 맞추려면 pitch 이동(reclip) 또는 별도 모델이 필요 — 전역 임계 변경 없이 사용자 청감 확인 후 결정.
    - **14차 오디오북 pitch 스윙 (2026-11-29)** — 위 ECAPA 미달을 사용자에게 보고하자 "pitch 조정 재변환" 선택. 스크립트 `audiobook_pitch_test.py`로 같은 24.8초(120s·3600s)를 pitch 0/5/7/9/12/14/16/19/22 변환, ECAPA16(seed7/40refs) + F0 중앙 측정. 결과 `0:0.5668/121Hz`, `5:0.6214/148`, `7:0.6517/164`, `9:0.6527/184`, `12:0.7284/216`, `14:0.7578/236`, `16:0.7689/255`, **`19:0.8000/296`**, `22:0.7943/333`. **수치 최고는 +19였으나 사용자 청감은 "7~9 정도가 적당"** → 숫자보다 청감을 최종 기준으로 **+9 채택**. 같은 구간 내에서 +9가 +7보다 ECAPA 미세 우위(0.6527 vs 0.6517)이고 F0 중앙 184Hz로 참조(348Hz)에 더 가까움을 근거로 기록. A/B `AB_pitch.wav`, `AB_pitch2.wav`.
      - 전체 재변환은 `audiobook_megumin_p9.py`(새 경로 `chunks_p9` / `state_p9.json` / `sherlock_megumin_p9_48k.wav` / `_p9.mp3`, pitch=9). 기존 pitch0 완성본·청크·상태는 보존. 조립 시 청크별 목표 길이 stretch를 내장해 **드리프트 0샘플**로 원천 방지(409/409, 31.2분). 후처리 `audiobook_p9_finish.py`에서 동일 방법론(프레임 0.5초 이상 + 국소 2초 창) 게인 **11구간/47.8초(0.2%)** 재적용. 최종 lag 0.00~0.03초, ECAPA16 0.6443/0.6763/0.7135/0.6443(120/1800/3600/5400s).
      - 사용자 승인으로 p9를 `sherlock_megumin_48k.wav` / `sherlock_megumin.mp3` 자리에 교체(기존 p0본은 백업 후 작업 폴더 정리 시 삭제), 납품본 `I:\Becomp song\_done\셜록홈즈 7시간 (메구밍).mp3`(552MB)에 복사. **SHA256 기준 교체본·납품본 모두 p9와 일치**, 길이 24,118.532초. 작업 폴더 `H:\_megumin_audiobook`은 최종 WAV/MP3 2개만 남기고 중간물 30개(약 18.8GB: chunks/chunks_p9/백업/시험본/A-B/로그) 정리 완료.

  - **WSL `/mnt/i` vs Windows `I:\` I/O 벤치** (`io_bench.py`, 같은 9.75GB 모델 폴더 41파일): cold 79.0MBps(117.7초) vs 1399.8MBps(6.6초), warm 135.0MBps(68.8초) vs 1995.6MBps(4.7초) → **약 15~18배 차이**. WSL 자체가 아니라 크로스 파일시스템(`/mnt`) 접근이 병목. 모델을 WSL ext4 내부로 옮기면 대부분 해소 가능. CosyVoice 생성 시간(문장당 6~11초)과 스트리밍 첫 청크 9.35초에도 이 I/O가 포함됨. Windows 네이티브 추론은 미검증이지만 속도 면에서 유리할 근거가 있음."})
"})
"})
"})

- **차 후보**: 내부 pitch가 CER을 깨뜨리면 VOICE+anchor만으로 미세학습(음성 전문화) → 모델 자체를 '말하는 메구밍' 쪽으로 이동.
- **미세학습 분기 시작**: e3 + D_2934에서 lr **2e-5, 6 epoch** 재학습(`run_continue_from_ckpt.py` → `megumin_range40k_ft3`). 범용 오라클 워처(`watch_oracle_generic.py`)가 매 epoch flat+5시드 오라클 채점. 목표는 flat 0.007 유지 + CER 0.022급 회복.
- **미세학습 1차 실패 교정**: 배포용 55MB `megumin_range40k_clean5_3e_2934s.pth`(key: weight/config)를 G로 넘겨 `KeyError: 'model'` → 학습용 raw `G_2934.pth`(key: model/iteration/optimizer)로 자동 변환하도록 스크립트 수정 후 재시작 성공. **교훈: Applio 재학습 G/D là 반드시 raw 체크포인트, 배포용 pth 불가.**
- **오라클 파이프라인 확장**: `oracle_generate.py`/`oracle_generate_extra.py`가 환경변수 `W_PTH`로 임의 체크포인트를 받도록 수정(미설정시 기존 PTH 동작 동일). 유용 체크포인트에 `W_PTH=<pth> python oracle_pipeline_v2.py manifest_all.json <outdir>` 로 50문장 2단계 오라클 채점 가능.
- **clean_v2 데이터 구성 위험 분석**: 원본 4,155 → clean 3,903 → v2 3,046. v2에서 추가 제거된 857개 = VOICE 392 + FLAC 256 + SONG 140 + **anchor 69**. 제거 패턴이 연속 슬라이스 블록(000000/000001, 000008/000009 …)이라 특정 구간 전체가 잘려나감. anchor 69개 제거는 음색 기준점 손실 위험 → v2 돌리기 전에 anchor 보존·완화 임계값(p95) v3을 먼저 고려할 것.

**탈락 산출물** (참고용, 배포 금지): `megumin_soup_a025/a05/a075.pth`, `hy_*.pth` — 전부 한국어 CER 회귀.
