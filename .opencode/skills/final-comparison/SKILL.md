---
name: final-comparison
description: 완성된 변환곡과 원곡을 프레임 단위로 통합 비교하는 독립 검증 스킬. "완성본 비교", "원곡이랑 뭐가 달라", "뭐가 다른지", "음색 빼고 같은지", "구성 차이", "효과 차이", "프레임별 비교", "최종 검증", "수정할 부분 찾아줘", "납품본 검사", "14대조항목", "대조 항목 추가", "작업 로그 원인", "어떤 작업이 문제인지", "최종 관리자", "최종 검열자", "다시 믹스 스킬에 던져" 요청에 로드. 음색은 의도된 변화로 제외하고 멜로디·리듬·다이내믹·효과·공간감·음량·가사의 차이를 구간별로 검출해 처방 스킬까지 연결. 14항목 감사와 곡별 로그 복원으로 원인을 규명하고 믹싱 스킬에 되던진다.
metadata:
  opencode/slash: "true"
---

# 최종 통합 비교 (Final Comparison)

2026-11-28 등록. 실행 코드: `I:\code\haruharu\unmixer\final_compare.py`
상세 기록: `최종-비교.md` (날짜·수치·실패 근거는 이 문서 상단에 추가)

## 이 스킬이 소유하는 것 / 아닌 것

| 구분 | 소유 |
|---|---|
| **이 스킬** | **완성본 mp3 ↔ 임의 원곡 경로**의 프레임 단위 통합 비교. 음색 제외. "어느 구간의 어떤 축이 다른지" + 수정 처방. |
| `effect-verification` | mix 직후 5축(과적용/깨짐/음색죽음/보컬묻힘/밋밋함) + strength 되먹임 재조립 |
| `rvc-verification` | RVC 직후 원본 **스텀** 대비 음정·타이밍·아티팩트 |
| `phoneme-verification` | 발음 라벨·포먼트 거리 |
| `master-volume` | 완성본의 절대 규격(−9 LUFS / TP −1), 원곡 비교 없음 |

- 이 스킬은 파이프라인 **밖**에서 동작한다. 체인 중간을 바꾸거나 `skill_cases` 임계를 오염시키지 않는다.
- 믹싱 스킬과 **별개**다. 믹싱은 만들고, 이 스킬은 완성본과 원곡을 대조한다.

## 체인 위치

```
unmix → RVC → effect → mix → effect-verification → supplement → 검증
  → gate → master-volume → I:\completesong 저장
                                │
                                └─(독립, 저장 후 언제든)─ final-comparison(이 스킬)
                                      → 8축 비교 + 14항목 감사 + 작업로그 복원
                                       → 최종 관리자(final_manager) 판정
                                       → blocking/보류는 막고, 처방만 해당 단계 스킬로 되돌림
```

## 핵심 원칙

1. **음색은 의도된 변화다.** MFCC·포먼트·화자임베딩 거리는 `intentional_timbre_change`에만 기록하고
   `distance`/`verdict` 계산에서 제외한다. "목소리가 달라졌다"는 결함이 아니다.
2. **절대 임계 신설 금지.** 모든 판정은 원곡 대비 상대값(dB 차·비율)과 곡 내부 z-score를 쓴다.
3. **프레임 단위 + 구간 클러스터.** 20ms 격자로 계산하고 3프레임 이상 연속 이상만 구간으로 병합한다.
   0.1초 미만 단발은 무시해 과검출을 막는다.
4. **시간 정렬 먼저.** envelope 교차상관으로 lag(±2초)를 구한 뒤 겹치는 구간만 비교한다.
   리샘플 없이 48k↔44.1k를 비교하면 "구조 붕괴" 오탐이 난다.
5. **처방까지 내놓는다.** 차이만 보고 끝내지 않고 `fix_skill` / `fix_hint`를 붙인다.
   단, 실제 재처리는 사용자 확인 후 다른 스킬에서 수행한다(파괴적 작업 금지).
6. **오판 가능성은 scoped 자가수정한다 (2026-11-29 사용자 확정)**. 이 스킬의 존재 목적은
   "모든 변환 후 원곡과 대조해 최대한 닮게 만드는 것"이다. 따라서 판정 중 아래 신호가
   보이면 그 항목에 한해 즉시 자기 검증·수정한다.
   - deep/스텀 값이 없는데 다른 축 값으로 폴백했을 때(LUPIN의 `energy`→리듬·강세 오진)
   - 값이 `clamp` 상한(1.0)에 걸려 배율을 알 수 없을 때
   - 정상 `0`이 MAD 분포를 끌어내려 무해 항목까지 이상으로 세일 때
   - 한 축만 튀고 나머지 축·forms_check(mapping_ok)·가사가 정렬되어 있을 때
   **수정 범위는 최소 단위**(항목 key / 특정 axis / 특정 구간 / 특정 곡)로 한정하고,
   다른 항목·다른 곡에 전파하는 전역 임계·기본값 변경은 하지 않는다.
   자가수정은 ① 오판 근거 수치 확인 ② 해당 범위만 보정 ③ before/after 재검증
   ④ 악화 시 롤백 ⑤ 날짜·수치·근거를 `최종-비교.md`에 기록의 5단계로 한다.
   전역 수정이 정말 필요하면 별도 확인을 받고, 그 경우에도 다른 곡의 pass/fail을
   뒤집지 않는지 전체 재검증한다. 놓친 차이(과소판정)와 만든 차이(과대판정) 모두 결함이다.

## 환경 주의 (2026-12-12 감사)

- `final_gate`/`rr_verify`는 Applio env(`D:\ApplioV3.2.9\env\python.exe`)로 실행한다.
  **mutagen 미설치 시 id3·lyrics_sanity가 전곡 FAIL**로 나오므로 먼저 설치를 확인할 것
  (`pip install mutagen`, 2026-12-12 설치 완료 — 새 환경에서는 필수).
- 게이트는 seen(파일 지문 동일) 파일을 건너뛴다. 전수 재검증이 필요해도 파일이
  실제로 바뀌지 않으면 재평가되지 않는다.
- 원곡이 모노면 pan_wobble 비율(분모≈0)이 폭발한다 (소녀: 커버 절대값 0.008dB인데 비율 59.66).
  비율이 아닌 절대값으로 판정할 것.
- 라이브 곡의 `completesong\라이브\` 분리 승격은 게이트가 지원하지 않는다.
  promote()와 동일 순서(백업→복사→MD5→rr 기록)를 수동 적용한다.

## 실행

```powershell
# 1) 한 쌍 직접 비교 (원곡 경로는 사용자가 지정 — H:\, I:\다운로드 폴더 등)
python I:\code\haruharu\unmixer\final_compare.py "I:\completesong\첫사랑.mp3" "H:\백아 - 첫사랑 가사Lyrics.mp3" --title 첫사랑

# 2) 배치 (매니페스트: 제목|원곡경로|완성본경로|work폴더(선택), # 주석 허용)
python I:\code\haruharu\unmixer\final_compare.py --manifest I:\code\haruharu\unmixer\_delivery_manifest.txt

# 3) 자기검증 (같은 신호≈0 / 고역 +6dB / 0.3s 드롭 3건)
python I:\code\haruharu\unmixer\final_compare.py --self-test
```

출력 기본 위치: 원곡 파일 디렉터리 아래 `<제목>_compare\`
(`--out`으로 변경 가능. `I:\completesong`는 읽기만 하고 쓰지 않는다.)

| 파일 | 내용 |
|---|---|
| `<제목>_compare.json` | `axes`별 수치, `distance`, `verdict`, `segments`, `prescriptions`, `intentional_timbre_change` |
| `<제목>_compare.md` | 한글 리포트: 종합 등급 + 축별 요약 + 상위 차이 구간 + 처방 표 |
| `<제목>_diff.csv` | 20ms 프레임별 모든 축 + `flags` + `distance` |
| `<제목>_diff.png` | 멀티패널 차이 맵 (`--no-plot`으로 생략) |

## 결과 해석

- `distance` 0~1 (음색 제외 가중평균). 등급은 현재 버전의 **보고용** 구분이며 절대 진리는 아니다.
  - `ok` < 0.15 / `warn` < 0.30 / `fail` ≥ 0.30
- `segments[]`: `{start_sec, end_sec, axis, direction, magnitude, frames, likely_cause, fix_skill, fix_hint}`
- `low_confidence=true`인 f0 구간은 풀믹스라 피치 추정 신뢰도가 낮다는 뜻이다. 과점수하지 말고
  `rvc-verification`(스텀 기준)으로 재확인한다.

## 처방 매핑

| 차이 축 | 되돌릴 스킬 |
|---|---|
| f0/멜로디 | `pitch-adjust` |
| 밴드 EQ / 고역·자음 | `tone-adjust` |
| 리버브 / 공간감 / 게이트 / 팬 / 딜레이 | `effect` 또는 `supplement-effect` |
| 보컬 묻힘 / 레인 밸런스 | `lane-balance` |
| 가사 누락·생성 실패 | `pitch-adjust`(같은 멜로디 이식) + `tone-adjust`(게이트) |
| 음량 / LUFS / 피크 | `master-volume` |
| 프레임 드롭·무음 돌출 | `tone-adjust`(`spur_clamp`) |

## 14대조항목 감사 / 작업로그 복원 / 최종 관리자

사용자가 지정한 14개 대조항목을 기존 8축 위에 얹고, 곡별 변환 로그까지 읽어
"어떤 작업을 했고 어디가 문제인지"를 복원한 뒤 처방만 믹싱 스킬로 되던진다.

| 영역 | 항목 | 되돌릴 스킬 |
|---|---|---|
| 1. 퍼포먼스(최우선) | 음정 궤적 / 극단 음역 / 리듬·타이밍 / 다이나믹스·엔벨로프 / 프레이징·강세 | `pitch-adjust`, `master-volume`, `lane-balance` |
| 2. 발성 디테일 | 발성 모드·텐션 / 호흡·비언어 / 원곡 보컬 이펙트 | `rvc-verification`, `effect` |
| 3. 신호 무결성 | V·UV / 아티팩트·대역폭 / 무음·환각 / 청크 경계 / 화음·MR 누출 / 공간감·MR 위상 | `pitch-adjust`, `tone-adjust`, `lane-balance`, `effect` |

- 음색(MFCC·포먼트·임베딩)과 **딕션·억양 라벨은 점수에서 제외**한다.
- 새 절대 임계를 만들지 않는다. 원곡 대비 상대값 + 곡 내부 `median + 2*MAD`만 쓴다.
- **false PASS 금지**: 스템 파일이 있어도 계측이 실패하면 `0점`이 아니라 `needs_stem`이다.
  변환 보컬은 병합 풀믹스(`CONVERGED.wav`)가 아니라 `BUS_handoff/work_*/conv_*.wav`를 쓴다.
- 로그 매칭은 `auto_chain_report.song` + 한글↔영문 별칭(`Childlike`, `Lullaby`,
  `Unlucky`, `Above the Time`, `Last Night`, `This Night`, `Palette`, `Love is Good`)으로 한다.
  초기값 0점에 `>=` 비교를 쓰면 마지막 리포트를 물려받으므로 **`>`만 허용**하고,
  매칭 실패는 `로그 없음`(`matched_work=false`)으로 남긴다.
- `global_mismatch=true`(triage 판정) → `blocked`. 원곡 매핑 확인 전 자동 처방 금지.
  단 `final_form_check.py` 실오디오 대조(길이·lag·f0·가사)가 `mapping_ok`면 즉시 해제하고
  triage를 다시 분류한다(`입춘`, `Sixth Sense` 사례). 대체 원곡도 없고 작업 로그도
  없으면 `blocked` 유지(`Cry Cry`, `I'm Not the Only One`, `그 사람`, `홀씨`).
- 제목에 `자동화전`이 들어간 산출물은 사용자 확정으로 **버린다**: manager·audit·form_check
  스캔에서 제외하고 기존 처방도 정리(단 `manual-opencode`는 절대 보존). 폴더 삭제는 하지 않는다.
- **클리핑 차이 하나는 매핑 불일치가 아니다.** lag·f0·가사가 정렬되고 다른 축이 동시
  열화가 아니면 `master_form_mismatch`로 분류한다. 승격은 막되, **A/B 실측으로 개선이
  확인된 경우에만** `master-volume` CPU 처방을 허용한다(`_master_ab.json`).
  악화면 `hold`(현상 유지), 미측정이면 `review`(A/B 대기) — 무조건 처방 금지.
  라일락 실측: v4 후보 `0.4543 → 0.5177` 악화 → `hold`, 납품 미교체.
  마스터 처방 시 계측된 14항목 이상도 함께 되던진다(단, needs_stem 우선).
- 보류·차단 곡의 예전 자동 처방은 매 실행마다 정리한다(수동 항목은 보존).
  전체 배치는 현재 결과로 보고를 재구성해 사라진 후보 제목이 남지 않게 한다.
- `final_triage`의 `sync_manual_dispatch`는 **dry-run에서 쓰지 않고**, 이미 존재하는
  `manual-opencode` 항목은 내용을 갱신하지 않는다(이 지금 항목 reason이 바뀌던 결함 수정).
- 관리자 보고 **및 `_manager_prompts.json`은 제목별 병합**한다. 단일 곡 `--compare`/`--title`
  실행이 다른 곡의 보고·프롬프트를 지우지 않는다(해당 제목만 갱신).
  추가 처방이 0건이면 `_fix_dispatch.json`을 다시 쓰지 않는다(수동 항목 바이트 보호).
- `needs_stem`이 하나라도 있으면 **MAD 이상 여부와 무관하게 무조건 `hold`**이고
  마스터 형태 분류보다 우선한다. 계측 실패는 0점이 아니다. 로그 복원 결과는
  프롬프트에만 남기고 dispatch에는 넣지 않는다. 보류·차단 곡의 예전 자동 처방은 정리한다.
- 예전 포맷 triage 파일에 `master_form_mismatch`가 없으면 메모리에서 재계산한다
  (오래된 산출물로 마스터 처방이 사라지는 문제 방지).
- 8축 `fail`인데 14항목 상대이상이 없으면 `review`로 두고, **기존 axes error 상위 2개**로
  최소 처방을 만든다(새 임계 아님).
- `queue`는 `pitch-adjust`/`rvc-verification`만 `gpu`(순차 큐), 나머지는 `cpu`.
- `queue == "manual-opencode"` 항목은 삭제·변경하지 않는다(사용자 확정).
- 사용자가 청취 후 **"현상 유지"로 확정한 곡**(`Lullaby`, `자장가`, `너랑 나` 등
  `_verification_registry.json`의 `user_holds`)은 `user_hold` 상태로 분리해 자동 처방·임의 덮어쓰기·승격에서 제외한다. 과거 결정을 검열자가 뒤집지 않는다.
- **통합 단일 진실 원천(`verification_registry.py` / `_verification_registry.json`, v2.0)**:
  승인 음량 예외(`loudness_exceptions`: Baby Baby −13.7, 스토커 −13.7, 별 보러 가자 −9.9),
  `user_holds`, `excluded_from_move`, `title_aliases`, `song_overrides`, `compare_roots`,
  MAD/크로마 정책을 한 파일에서 소유한다. 모든 검증 도구는 여기서 정책·경로를 읽는다.
- **6대 승격 관문 + 원자적 승격(2026-12-02 강화)**: `final_gate.py`·`verify_pipeline.py`는
  ① `final_form_check` 실오디오 매핑+크로마 통과(`mapping_ok`) ② `global_mismatch`/`master_form_mismatch` 없음
  ③ 최신 `final_manager` `status == "pass"`(SHA-256 일치) ④ `rr_verify` 8항목 전부 OK(구조 크로마·가사 언어 포함)
  ⑤ `non_worsening`(기준선 대비 비악화) ⑥ `user_hold`/`excluded_from_move` 아님 —
  **전부 통과한 경우에만** `promote()`를 호출한다. 미통과 시 절대 승격하지 않는다.
- 승격 목적지는 `I:\completesong\<제목>.mp3`(최종 납품 폴더)이다. `I:\Becomp song`은
  검증 대기 staging이므로 `D.find()`를 그대로 타깃으로 쓰면 "이미 표준 경로"로 끝난다.
  승격 순서: 기존 납품본 있으면 오디오 MD5 비교(동일 시 덮어쓰기 생략, 상이 시 `--overwrite` 사용자 확인 필요)
  → 백업 → 복사 → 누락 태그만 보충(staging 정상 태그 보호) → 오디오 MD5 + `rr_verify` 재검증(실패 시 즉시 롤백).
  **staging(`I:\Becomp song`) 원본은 삭제하지 않는다**(2026-12-01 전역 `AGENTS.md` 확정).
- `final_gate` 데몬(`--track-seen`)은 동일 파일·동일 사유 `fail`을 3회까지만 재시도하고
  3회째 `seen`에 `blocked`로 고정한다(2026-11-30 수정, 무한 재시도 금지). 파일 지문이
  바뀌면 카운트를 초기화해 새 산출물을 다시 검토한다. 원곡 매핑이 없는 곡은 매핑을
  추측해 보강하지 말고 `fail/hold`를 유지한다(`Fun Fun Shout` 13차 사례).
  커밋·푸시 없음.

```powershell
# 0) 완전 통합 7단계 검증·승격 단일 진입점 (권장, v2.0)
python -X utf8 -u I:\code\haruharu\unmixer\verify_pipeline.py --staging                # dry-run
python -X utf8 -u I:\code\haruharu\unmixer\verify_pipeline.py --staging --apply        # 산출물·감사 갱신
python -X utf8 -u I:\code\haruharu\unmixer\verify_pipeline.py --title "곡명" --apply --promote
python -X utf8 -u I:\code\haruharu\unmixer\verify_pipeline.py --self-test              # 8/8 회귀 자체검증

# 14항목 감사 (원곡 대비 + 곡 내부 MAD, 스텀 있으면 스텀 계측)
python I:\code\haruharu\unmixer\final_performance.py <cmp.json> --apply [--no-deep]
python I:\code\haruharu\unmixer\final_performance.py --batch <compare_dir> --apply

# 어떤 작업을 했고 어디가 문제인지 (auto_chain_report / BUS_manifest / f0_v / dispatch)
python I:\code\haruharu\unmixer\final_provenance.py <제목> --compare <cmp.json> --performance <perf.json> --apply
python I:\code\haruharu\unmixer\final_provenance.py --batch <compare_dir> --apply

# 최종 관리자: dry-run 먼저, 확인 후 --apply (dispatch/manager report 기록)
python I:\code\haruharu\unmixer\final_manager.py --batch I:\code\haruharu\unmixer\_final_gate_out Z:\opencode\verify_run Z:\opencode\old_compare --no-deep
python I:\code\haruharu\unmixer\final_manager.py --batch I:\code\haruharu\unmixer\_final_gate_out Z:\opencode\verify_run Z:\opencode\old_compare --apply

# 후처리 완료 → 사슬 전체 재검증 (manager pass 갱신)
python -X utf8 -u I:\code\haruharu\unmixer\final_reverify.py --apply
python -X utf8 -u I:\code\haruharu\unmixer\final_reverify.py --apply --promote  # 6관문 pass 곡만 승격
python -X utf8 -u I:\code\haruharu\unmixer\final_gate.py --once --promote-only --apply

# 사슬 감사: 누락·구버전·digest 불일치·staging SHA 불일치·중복 처방 확인
python I:\code\haruharu\unmixer\final_audit.py
python I:\code\haruharu\unmixer\final_audit.py --fix   # 작업 산출물만 재생성, 납품본/수동항목 무변경
```

출력: `<제목>_performance.json/.md`, `_provenance/<제목>_provenance.json/.md`,
`_fix_dispatch.json`(추가분만), `_final_manager_report.json`, `_manager_prompts.json`.
**승격·납품본 교체는 이 스킬이 하지 않는다.** `final_gate` + 사용자 확인 후 별도 단계에서 수행.

## 기존 도구와의 관계

- `fx_verify.py` / `rr_verify.py` / `lyric_drop_scan.py`는 이미 일부 지표를 갖고 있지만
  **전곡 집계** 또는 **곡명·캐시 의존**이라 "임의 경로 쌍의 프레임별 통합 리포트"는 없다.
  이 도구는 그 공백을 메우며, 기존 도구의 `skill_cases`를 호출하지 않는다.
- 결함이 확인되면 **CPU에서 즉시 가능한 코드·검증 수정을 먼저** 끝내고,
  RVC 재변환 등 GPU 작업은 순차 큐에 등록한다(전역 지침 `복수 결함 대응` 참조).
- **스케줄 규칙(사용자 확정 2026-11-28)**:
  - GPU idle → CPU 필요 잡도 **GPU 먼저**, CPU는 그 후.
  - GPU busy + CPU 대기 → **CPU에 먼저 예약**, CPU 끝나도 GPU 대기 중이면 GPU 예약 대기.
  - GPU busy + CPU 대기 없음 → CPU 불필요 잡은 **GPU 선행대기**, CPU 필요 잡은
    **CPU로 예약대기**.
  `gpu_fix_queue_v3.schedule_decision(job)`이 `gpu_busy()` + `pending_cpu_work()` +
  잡의 `needs_cpu`/`cpu_done`으로 판정하고 큐가 따른다. CPU 필요 잡을 GPU에서
  대기시키지 않고 CPU 큐로 넘기는 것이 핵심.
- **`fix`는 처방 생성으로 끝내지 않는다(사용자 지적 2026-11-28)**: 판정이 `fix`면
  곧바로 `final_resolve.py <triage> --apply --dispatch --approve`로 해당 단계 스킬에
  던져 CPU 후보 생성 → before/after 재검증 → 백업→교체→태그→`rr_verify`까지 수행한다.
  `fix`를 "처방만 뽑고 승인 대기"로 남겨두지 않는다. 사용자가 "바로 진행"을
  선언했다면 확인을 반복해서 묻지 않는다(확인은 실행당 1회).
- **교체 후 처리 3종은 필수(2026-11-28 회귀)**: 납품본을 `candidate_trim.mp3`로
  바꾼 뒤에는 `postprocess_delivery()`로 ① master-volume(−9 LUFS / TP −1)
  ② 백업 ID3(TIT2/TPE1/APIC/USLT kor) 그대로 복원 ③ 최종 거리 재검증 →
  악화 시 백업 롤백을 한다. `mk_cover.tag(final, dry=True)`만 호출하면
  LUFS·태그가 사라진다. 이미 교체된 건은 `final_resolve.py --finalize`로 재처리.
- **실 청감 허용치(사용자 승인 2026-11-28)**: −9 LUFS ±1 LU / TP ≤ −0.5 dBFS.
  후보가 이미 허용치 안이면 재인코딩 없이 통과, 밖이면 게인만 맞춘 뒤
  최종 거리를 다시 본다. 게인을 맞춰도 거리가 악화하면 롤백한다 —
  음량 차이로 작아진 거리는 진짜 개선으로 인정하지 않는다.
- **rr_verify는 work를 반드시 명시**: `live()`가 원곡을 `BUS_manifest.json`에서만
  읽으므로 `work=""`이면 신규 곡은 전 항목이 `None`(측정불가)이 된다.
  곡별 `<title>_rr_out` → `_final_recheck` 순으로 fallback한다.
- **needs_stem은 사람 확인 사유가 아니라 즉시 처리 대상**: 원곡이 있고 GPU가
  idle이면 `sep_gpu.py`로 원곡·완성본 보컬 스텀을 바로 분리해 `<title>_rr_out/`
  (`BUS_manifest.json`, `_sep/vocal_bus.wav`, `BUS_handoff/work_voice_0_s0/conv_*.wav`)
  에 두고 `final_performance.py --apply` 재측정 → `final_manager.py --apply`.
  `pitch_trajectory`도 스텀 f0 궤적 상대오차로 해제한다(풀믹스 `f0_low`만 보고
  무조건 needs_stem으로 두던 버그 수정, 2026-11-28).
- **GPU 유휴 판정은 VRAM 여유 기준**: `gpu_busy()`가 `nvidia-smi`의
  `memory.total/used/free`를 읽어 여유 < 25%면 busy(순차 큐), 여유 ≥ 25%면
  idle(바로 진행). 프로세스 이름으로 "사용 중"을 추정하지 않는다.
  dwm/GCC/INZONEHub 상주 앱과 상시 게이트의 `final_compare`가 CUDA를 잠깐
  점유해도 VRAM 여유면 병렬 가능하므로 idle. nvidia-smi 판독 실패 시에만 보수적 busy.
- 납품본 교체가 필요하면 `auto_chain --dry-run` 검증 → 백업 → 교체 → 태그 → `rr_verify` 순서를 지킨다.
  교체 자체는 사용자 확인이 필요하다.
