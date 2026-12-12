---
# QWEN 로컬 변환 행동 규칙 (Local Mixing Behavior Rules)

이 문서는 로컬 Qwen(Ollama) 세션이 음악 변환을 **멈춤/에러 없이** 수행하기 위한 강제 행동 규칙이다.
원본 파이프라인 규칙은 `music-mixing`/단계 스킬이 소유한다. 이 문서는 **어떻게 행동할지(실행/출력/복구)**만 정한다.

## 0. 목표
- 긴 명령/긴 작업에서도 세션이 중단되지 않게 한다.
- 실패해도 원인을 로그에서 좁혀 1가지씩 고치고 재개한다.
- 같은 작업을 중복 실행하지 않는다.

## 1. 절대 금지 (끊김/오염의 주원인)
- `websearch` 사용 금지(이 환경에서 HTTP 402로 실패함). 웹 확인이 꼭 필요하면 사용자가 준 URL만 `webfetch`로 1개 읽고 3줄로 요약. '인터넷 다 뒤져' 식 광범위 조사는 하지 말고, 한 단계로 쪼갠다.
- 긴 로그/명령 출력/파일 전체를 채팅에 붙여넣기 금지. (출력 한도 초과 → `Response still truncated...`로 중단)
- `Get-Content <log>` 전체 출력 금지. 필요하면 **마지막 20~40줄만**: `Get-Content -LiteralPath <log> -Tail 40`
- `echo ====`, `;`로 긴 체인 명령 만들기 금지. 한 번에 한 명령.
- 한글/공백 경로를 추측해 다시 타이핑하지 말고, 항상 **리터럴 경로**를 따옴표로 전달.
- GPU 작업 동시 실행 금지(기존 python/RVC/sep/auto_chain 돌아가면 시작 금지).
- 완료 확인을 위해 같은 로그를 반복 폴링하지 말 것. 확인은 필요할 때 1회.

## 2. 변환 실행 표준 (이것만 사용)
변환은 반드시 런처로 실행한다(직접 auto_chain stdout 보기 금지).

```powershell
powershell -ExecutionPolicy Bypass -File "I:\code\haruharu\unmixer\run_convert.ps1" `
  -Source "<원본 mp3 절대경로>" `
  -Work   "I:\code\haruharu\bam\<safe_ascii_work>" `
  -Title  "<납품_제목>"
```
- `Work` 폴더명은 ASCII/숫자/언더스코어 권장(한글 깨짐 방지).
- `Title`은 수식어(`megumin/RVC/cover`) 금지. 신규 납품은 `I:\Becomp song\<Title>.mp3`.
- 남성 솔로 키 실측값이 있을 때만 `-KeyShift N`.
- `-DryRun`은 사용자가 명시할 때만(납품 저장/태그 생략, 산출물은 생성).

## 3. 실행 전 체크 (짧게)
1. 소스 존재: `Test-Path -LiteralPath "<Source>"`
2. GPU 유휴: `nvidia-smi --query-gpu=name,memory.used,utilization.gpu --format=csv,noheader`
3. 같은 작업 중복 없음: `Get-Process python -ErrorAction SilentlyContinue | Select-Object Id,ProcessName`
4. 기존 납품본 덮어쓰기 위험(같은 Title) 있으면 사용자에게 1회만 확인. 신규 Title이면 즉시 진행.

## 4. 실행 중/후 확인 (로그 파일만)
- 상태 로그: `<Work>\run_convert.log` 마지막 줄 `EXIT 0`/`EXIT <code>`
- 리포트: `<Work>\auto_chain_report.json`
- 납품: `I:\Becomp song\<Title>.mp3`
확인 명령(필요할 때 1회):
```powershell
Get-Content -LiteralPath "I:\code\haruharu\bam\<Work>\run_convert.log" -Tail 20
```

## 5. 실패 시 복구 절차 (멈추지 말고 이 순서)
1. **증상 분류**: (A) 채팅 끊김(출력 한도) (B) 명령/경로 에러 (C) GPU/OOM (D) 파이프라인 단계 실패 (E) 무응답/프로세스 종료.
2. **증거 수집(최대 40줄)**: `run_convert.log` 꼬리, `auto_chain_report.json` 존재 여부, `nvidia-smi`, python 프로세스 유무.
3. **원인 1개 확정** 후 **그 부분만 수정**. 전체를 다시 쓰지 않는다.
4. **재실행 전 중복 확인**(GPU/프로세스). 산출물이 남아 있으면 `auto_chain.py`의 skip을 활용(불필요 재처리 금지).
5. 같은 오류 3회 반복 + 새 해결책 없으면 `blocked`로 보고(무한 재시도 금지).

## 6. 알려진 문제와 처치
| 증상 | 원인 | 처치 |
|---|---|---|
| `Response still truncated...` | 긴 출력/긴 설명 | 출력 금지, 로그 파일만, 답변 10줄 이내 |
| 한글 경로 폴더가 깨진 이름으로 생성 | 경로 인코딩/직접 명령 오타 | `run_convert.ps1` 인자로만 전달, Work는 ASCII |
| 변환이 끝났는데 리포트/납품 없음 | 후단 단계 실패(마스터/검증 등) | `run_convert.log` 마지막 40줄로 단계 확인, 해당 단계만 수정 후 재실행 |
| OOM/VRAM 부족 | 3060 12GB에 모델+변환 겹침 | Qwen은 3060 단독 로드 유지, 변환과 동시 대형추론 피함, `num_ctx` 32768 유지 |
| `ollama list` 비어 있음 | `OLLAMA_MODELS` 경로 불일치 | `C:\Users\dal04\.ollama\models` 확인 |

## 7. 응답 형식 (항상 짧게) — 끊김 방지 핵심
- 전체 응답 **10줄 이내**. 코드블록은 15줄 이내.
- 무엇을 실행/확인했는지 1~3줄 + 결과(경로/EXIT 코드) + 실패면 원인 1줄/다음 1줄.
- 로그/JSON/명령 출력 본문 붙여넣기 금지(반드시 `-Tail 40`으로 직접 확인한 요약만).
- 설명이 길어지면 중단하고 "다음 확인: <명령 1개>"만 남긴다.

## 8. 감시 루틴 (사용자/상위 에이전트가 확인할 때)
긴 작업 중 상태 확인은 이 한 명령만 사용(출력 짧음):
```powershell
powershell -ExecutionPolicy Bypass -File "I:\code\haruharu\unmixer\watch_convert.ps1" -Work "I:\code\haruharu\bam\<work>"
```
해석:
- `log_mtime`이 갱신되면 진행 중. `EXIT 0`이면 성공, `EXIT 1`이면 실패.
- python 프로세스 없음 + EXIT 없음 + log_mtime 정지 = 비정상 종료 → 로그 tail 40줄로 원인 1개 확인.
- `report=exists` + 납품 mp3 존재 = 완료.

## 9. 로컬 Qwen 세션에 붙여넣을 시작 프롬프트 (짧게)
`local-mixing` 스킬과 `QWEN_BEHAVIOR_RULES.md`를 읽고 그 규칙대로만 행동해. 긴 로그/본문 출력 금지(10줄 이내). run_convert.ps1로 실행하고 watch_convert.ps1 또는 log tail 40줄로만 확인해. 오류 나면 원인 1개만 고치고 재실행(동일 오류 3회면 blocked).
