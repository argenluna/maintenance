---
name: key-shift
description: 남성 보컬곡을 메구밍 키로 변환할 때 곡 전체(반주 포함)의 키를 자연스럽게 올리는 선택형 스킬. "남자 노래 반주 키", "반주 키 올려", "반주 키 맞춰", "메구밍 키에 맞춰", "원곡 키랑 다른데", "키 매칭", "반주 자연스럽게 키 올림" 요청에 로드. 여성 보컬곡은 사용하지 않는다(key_shift=0). 체인: **key-shift(이 스킬)** → unmix → RVC(pitch=0) → effect → mix → effect-verification → master-volume.
metadata:
  opencode/slash: "true"
---

# 반주 키 조정 (Key Shift)

2026-11-27 등록. 실행 코드: `I:\code\haruharu\unmixer\key_match.py`,
`auto_chain.py::transpose()` / `auto_chain.py --key-shift`.
상세 기록: `반주-키조정.md`

## 언제 쓰는가 (선택형)

| 곡 | 사용 | 이유 |
|---|---|---|
| **남성 보컬곡** (BIGBANG 거짓말/하루하루 등) | ✅ 필수 | 메구밍(여성) 키로 변환하려면 원곡 반주도 함께 올려야 조화됨 |
| 여성 보컬곡 (aespa, T-ara 등) | ❌ | `key_shift=0`, RVC pitch=0이면 이미 메구밍 키 |

**추측 금지.** 반음 수는 반드시 `key_match.py`로 실측한다. 사용자가 지정한 값이 있으면 그 값을 우선한다.

## 체인 위치

```
key-shift(이 스킬)  ← 곡 전체 transpose (반주 + 보컬, key_match.py 사전 실측 후 --key-shift 전달)
  → unmix → RVC(pitch=0) → rvc-verification → effect → mix
  → effect-verification → supplement → converge → master-volume → I:\Becomp song(신규) → mk-cover
```

- `auto_chain.py`는 `key_match.py`를 자동 호출하지 않으므로, 남성 솔로곡은 반드시 분리 보컬로 먼저 `key_match.py`를 실측한 뒤 `--key-shift N`으로 넘긴다.
- **RVC보다 먼저** 실행. transpose 후 분리·변환해야 반주와 보컬 키가 일치한다.
- transpose한 곡을 RVC에 넣고 `pitch=0`으로 변환한다. RVC에서 다시 pitch를 주면 **이중 보정**이 된다.

## ⚠️ 실측 규칙 — 최대음 기준 (2026-11-27 정본)

**남성 보컬곡은 "곡 중 최대음"을 "메구밍 최대음"에 맞춘다.** (`key_match.py --mode max` 기본값)
median/백분위수 방식은 참고용 `--mode percentiles`로만 남긴다.
- ref 최대음: `865.2Hz` (p99.5 746.7 / median 343.4, voiced 1699)
- 거짓말: 최대음 `417.9Hz` → **+13반음** (expected 885.4Hz, dist 0.0333)
- 하루하루: 최대음 `482.8Hz` → **+10반음** (expected 860.2Hz, dist 0.0083)

1. **분리된 보컬 레인만 입력**으로 쓴다.
   - 풀믹스 mp3을 그대로 넣으면 반주 때문에 f0를 못 뽑아 `voiced 부족`으로 실패하거나,
     고주파 배음을 잡아 **8반음이나 틀린 값**이 나온다 (실제 사고: 거짓말 753Hz 오검출).
   - `sep_gpu.py`로 분리한 `*_step1/*(vocals)*.wav`를 쓴다.
2. **단위 버그 주의 (2026-11-27 수정)**: `logpct`는 `log2(Hz)`=옥타브 단위.
   후보 반음 `st`를 그대로 더하면 안 되고 **`st/12`** 를 더해야 한다.
   예전 코드는 `st=1`을 1옥타브로 계산해 거짓말에 −1반음만 적용됐다.
3. **ref 고정**: 변환본 중 하나를 고정 ref로 정해 재사용한다
   (과거 특정 wav를 ref로 고정했던 사례가 있었으나 파일이 정리돼 사라짐 — 특정 경로에 의존하지 말 것).
   곡마다 바뀌는 ref를 쓰면 결과가 흔들린다.
4. 자기검증 `self-check shift=0`이 나와야 정상.

## ⚠️ transpose 방식 — rubberband 필수

`auto_chain.py::transpose()` 기본값:

```
rubberband=pitch=<2^(semis/12)>:formant=preserved:transients=crisp:phase=laminar
```

거짓말 +8반음 실측 비교(2026-11-27):

| 방식 | 길이 | 스펙트럼 중심 | 판정 |
|---|---:|---:|---|
| 원곡 | 294.48s | 4675Hz | 기준 |
| `asetrate+atempo` (구 방식) | **320.47s (+8.8%)** | 6258Hz | ❌ 리듬 어긋남·얇아짐 |
| `rubberband formant=shifted` | 294.45s | 6873Hz | ❌ 고역 과잉 |
| **`rubberband formant=preserved`** | **294.45s** | **4476Hz** | ✅ 길이·포먼트 보존 |

- `asetrate+atempo`는 `atempo`가 0.5~2.0 범위를 벗어나 분할되며 길이가 늘어난다. **사용 금지.**
- `formant=shifted`도 길이는 유지되지만 중심이 47% 올라 "깡 올린" 느낌. **사용 금지.**
- `formant=preserved`가 "원곡 느낌 + 자연스러운 키올림"을 동시에 만족한다.

## 핵심 명령

```powershell
cd I:\code\haruharu\unmixer

# 1) 키 실측 (분리 보컬 입력!)
& 'D:\ApplioV3.2.9\env\python.exe' -u key_match.py `
  "_bb02_out\_sep\step1\하루하루_(vocals)_mel_band_roformer_kim_ft2_unwa.wav" `
  --mode max --json _bb02_keymatch_max.json

# 2) 곡 전체 transpose + 전체 체인 (반주 키도 함께 올라감)
python -u auto_chain.py <원곡.mp3> <작업폴더> <제목> --key-shift 10
```

- 실측 결과(최대음 기준): 거짓말 **+13반음**, 하루하루 **+10반음** (2026-11-27).
- `p99.5`도 같이 출력해 spike 여부를 확인한다 (거짓말 417.8, 하루하루 463.6 — max와 거의 같아 안정).
- `transpose()`는 출력이 이미 있으면 건너뛴다. **다시 처리할 때는 `KEY_SHIFT.wav`와 `_sep/`을 먼저 지울 것.**

## 검증 (절대 임계 금지, 전부 원곡 대비 상대값)

| 검증 | 도구 | 통과 기준 |
|---|---|---|
| 길이 보존 | `sf.info` | 원곡 대비 ±0.1% |
| 스펙트럼 중심 | FFT 가중평균 | 원곡과 같은 방향(급상승 금지) |
| 밴드/다이내믹 | `fx_verify.analyze()` (`apply_local_fix` 금지) | 원곡 대비 상대 판정 |
| 가사 생존 | `lyric_match.py` (Whisper A/B) | 생존율 ≥ 0.6, 미만이면 `lyric_survival` 경고 |
| 키 일치 | `key_match.py` self-check | transpose 후 재측정 시 ref와 가까워야 함 |

`auto_chain.py::final_check()`가 `lyric_match.check_lyrics()`를 자동 호출한다 (2026-11-27 추가).

## 규칙

- 남성 보컬곡은 반주를 원키로 두고 보컬만 올리면 **반주-보컬 키 불일치**가 생긴다. 반드시 곡 전체를 transpose.
- 완성본 교체 전 기존 납품본(`I:\Becomp song` 또는 `I:\completesong`)은 `_bak`에 백업하고 A/B를 남긴다. 신규 작업은 `I:\Becomp song`에 저장한다.
- 결과는 `반주-키조정.md`와 `음악-믹싱.md`에 기록한다.
