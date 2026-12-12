---
name: pthmod
description: RVC/Applio .pth 보컬 모델 파일 자체를 관리·조사·개조할 때. 모델 인벤토리, state_dict/tgt_sr 메타데이터 검사, index(Nearest-Neighbor) 관리, 음역·감정 커버리지 진단, 재학습/추가학습(meguminV2d → Megumin_e600_s5400 등), generator-only ckpt 구분, 멀티모델 라우팅을 담당. "pth 모델", "모델 음역", "감정 표현 안 됨", "모델 재학습", "모델 교체", "index 재생성", "가중치 수정" 요청에 로드. 음악 믹싱(music-mixing)·언믹싱(unmixing)과 연계되지만 별개 도메인.
metadata:
  opencode/slash: "true"
---

# pthmod — 보컬 모델(.pth) 관리 스킬

**mix ≠ unmix ≠ pthmod.**
- `music-mixing` / `mixing-toolkit`: 모델을 **쓰는** 쪽 (분리→변환→믹스→납품)
- `unmixing`: 입력을 **레인으로 쪼개는** 쪽
- **`pthmod`: 모델 파일 자체를 소유·조사·개조하는 쪽** (이 스킬)

사용자 정의(2026-11-24): "이건 pth 모델이지 음악 문제가 아니긴 해. pthmod 라는 스킬로 따로 관리해."

### ⛔ 모델 사용 범위 (2026-11-26 확정)
- 변환에는 **`meguminV2d_e420`만 사용**한다.
- **`megumin_range40k` 계열은 중단·폐기** (재학습 프로세스도 모두 종료됨). 문서에 남아 있는
  range40k 학습 기록은 **참고용 이력**이며 현재 파이프라인에서 쓰지 않는다.
- 재학습/교체 제안은 하지 않는다. 모델 수준 판단은 `pthmod`에서 조사만 수행.

- **상세 기록**: 이 폴더의 `pth-모델.md` (갱신 규칙은 해당 파일 상단)
- **모델/인덱스 실물 위치**: `D:\ApplioV3.2.9\rvc\models\pretraineds\custom\`,
  `C:\Users\dal04\AppData\Roaming\Replay\com.replay.Replay\models\`,
  `I:\code\haruharu\bam\sixth\work\kuma6\Megumin\`,
  `I:\code\rtvc\models\` (ONNX)

## 언제 이 스킬을 쓰는가

- "메구밍 모델 음역이 좁다 / 감정이 안 실린다 / 특수 발성이 안 된다"는 **모델 수준** 진단
- .pth 파일 내부(state_dict, tgt_sr, version, f0 관련 설정) 확인
- 모델 후보 비교·교체·A/B (구버전 vs 자체학습 vs generator-only)
- index 재생성/교체/다른 화자 index 실험
- 재학습·추가학습 데이터/설계/비용 검토
- 실시간용 ONNX(`megumin_net_g.onnx`)와 학습용 .pth의 차이 관리

## 절대 원칙

1. **원본 .pth를 직접 덮어쓰지 않는다** — 항상 복사본(`*_mod.pth`, 버전 폴더)으로 실험하고 원본은 보존.
2. **"음역/감정 문제"를 곧바로 모델 탓으로 단정하지 않는다** — 파이프라인(f0_method, f0_max, 게이트, 청크, 소스 스템) 요인과 모델 요인을 분리 계측한 뒤 분류한다.
3. **generator-only ckpt는 get_vc() 실패** — `G_Megumin*_init.pth`는 초기화용 가중치라 추론 모델이 아님. 구분할 것.
4. **인덱스는 다른 화자 것도 물리적으로 존재한다** — megumin 폴더에 anna/YEPI/kobov2/RieTakahashi/IUs_KLM 인덱스가 섞여 있음. 잘못 물리면 음색 오염.
5. **Windows에서는 UTF-8** — 스크립트 첫 줄 `# -*- coding: utf-8 -*-`, 출력 전 `sys.stdout.reconfigure(encoding='utf-8')`.
6. **샘플레이트는 40k 유지** (2026-11-24 확정) — 고음(892~1061Hz) 병목은 Nyquist가 아니라
   `f0_max=1100` 하드코딩 + 256칸 coarse F0 라벨 포화 + 학습 데이터 고음 부족.
   48k로 바꿔도 고음 해결 근거 없고 기존 48k 재학습본은 퇴행. 96k는 미지원. 상세 `pth-모델.md` §7 +
   `RVC_samplerate_report_ko.md`. 단, **전환 자체**는 쉬움(Applio 무수정, rtvc `config.json`의
   `"model_pth"`만 교체) — 필요할 때만 참고.
7. **한국어 발음은 `.pth`가 만들지 않는다** — HuBERT/ContentVec의 영어 음소 편향이 근본.
   MeloTTS(KR)로 발음을 만들고 기존 메구밍 RVC로 음색만 입히는 경로가 정답. `.pth` 재학습은 근본 해결 아님.
8. **원본 수집 = YouTube 58개 소스 (2026-11-24 확인)** — 공개 데이터셋은 없지만
   yt-dlp로 확보 가능(업데이트 2026.10.21 + `--js-runtimes node` 필수; 구버전은 403).
   `E:\megumin source\` 에 수집 중. 상세 목록/명령은 `pth-모델.md` §8.
9. **화자 오염 방지 필수** — 다운로드 ≠ 학습 데이터. S등급 솔로(95%)만 바로 사용,
   3인조·라디오·드라마CD는 UVR + 화자 분리 후 메구밍 클러스터만 추출.
   VTuber 暁月めぐみん·内田真礼(드라마CD)·영어더빙은 제외. 방침:
   `E:\megumin source\_logs\화자분리_처리방침.md`.

## 모델 인벤토리 (초기 스캔 2026-11-24, 상세는 pth-모델.md)

| 모델 | 경로(대표) | 크기 | 비고 |
|---|---|---|---|
| `meguminV2d_e420.pth` | `D:\ApplioV3.2.9\rvc\models\pretraineds\custom\` / Replay models | 52.7MB | 기존 주력, **`sr='40k'` / config 마지막 40000** (`tgt_sr` 키 없음 — 실측 우선). 메타 `info='420epoch'`, 457 tensors, 27,537,346 params |
| `Megumin_e600_s5400.pth` | `I:\code\haruharu\bam\sixth\work\kuma6\Megumin\` | 54.9MB | **다운로드 원본**(48k init 소스) + 전용 index 29.6MB. 48k 전곡 시 퇴행 |
| `G_Megumin40k_init.pth` / `G_Megumin48k_init.pth` | Applio custom | 69.7 / 72MB | **generator-only, 추론 불가** |
| `megumin_net_g.onnx` | `I:\code\rtvc\models\` | 105.5MB | 실시간 변환기용 (contentvec.onnx 360MB 동봉) |
| 비교 후보 | `ANNAv2`, `YEPI`, `winter`, `EBD/model`, `Intcat_800e_2400s_best_epoch` | 52~55MB | 같은 아키텍처, 음역/스타일 비교용 |
| 대형 ckpt | `G_2333333.pth` 431MB / `D_2333333.pth` 817MB | — | architecture 상이, 조사 필요 |
| ~~내 학습 산출물 36개~~ | `D:\ApplioV3.2.9\logs\{kuma40_hi,kuma48_hi,kuma48b_hi,megumin_clean}\` | ~15.5GB | 🗑️ 2026-11-24 사용자 지시로 **전량 삭제**. 재학습 레시피도 폐기(상세: `pth-모델.md`) |

## 기본 조사 명령 (읽기 전용)

```powershell
# 1) .pth 내부 메타데이터 ( Applio env 사용 ) — ⚠️ tgt_sr 없음, sr/config 사용할 것
& 'D:\ApplioV3.2.9\env\python.exe' -c "import torch,sys; sys.stdout.reconfigure(encoding='utf-8'); p=r'D:\ApplioV3.2.9\rvc\models\pretraineds\custom\meguminV2d_e420.pth'; c=torch.load(p,map_location='cpu',weights_only=False); print(type(c)); print(list(c.keys())); print('info',c.get('info'),'sr',c.get('sr'),'f0',c.get('f0'),'version',c.get('version'),'config[-1]',c['config'][-1])"

# 2) 인덱스 파일 크기/개수
Get-ChildItem 'C:\Users\dal04\AppData\Roaming\Replay\com.replay.Replay\models\meguminv2d_e420' | Select-Object Name,@{n='MB';e={[math]::Round($_.Length/1MB,1)}}
```

## 한계 분류 프레임워크 (조사 결과에 따라 갱신)

| 분류 | 의미 | 대응 |
|---|---|---|
| A. 추론 파라미터 | f0_max/f0_method/protect/index_rate/청크/게이트 | 파이프라인 쪽 (`voice-conversion` 참조) |
| B. 전처리·후처리 우회 | 구간 스플라이스, 포먼트, 엔벨로프 보상 | `pitch-adjust` / `tone-adjust` |
| C. .pth 재학습 필요 | 학습 분포 밖 음역/발성, 주기성 붕괴 | 이 스킬 — 데이터 확장·추가학습 |
| D. 아키텍처 한계 | 단일 화자·감정 조건부 입력 없음 | 멀티모델 라우팅 또는 다른 아키텍처 |

## 상위 / 하위 스킬

- 상위 진입점: `mixing-toolkit` (파이프라인 전체)
- 연계: `music-mixing` (변환본 사용), `voice-conversion` (추론 파라미터),
  `pitch-adjust` (f0/옥타브), `tone-adjust` (EQ/리버브), `unmixing` (레인 분리)

작업 종료 시 반드시 `pth-모델.md`에 새 발견(경로·수치·명령·결론)을 추가 갱신하고 사용자에게 변경 파일을 보고한다.
