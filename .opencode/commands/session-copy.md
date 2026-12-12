---
description: opencode에서 다른 세션을 찾아 워크스페이스로 복사(마크다운 대본)
---

다음 명령으로 OpenCode 세션을 복사한다. 검색어(제목 일부) 또는 ses_로 시작하는 세션 ID가 $ARGUMENTS다.

1. 목록 확인 (여러 건이면 가장 최근을 사용):
   `python tools/session_copy.py --list "$ARGUMENTS"`

2. 복사 실행:
   `python tools/session_copy.py "$ARGUMENTS"`
   - 도구 출력까지 필요하면 `--full`, reasoning 포함은 `--reasoning`
   - 기본 출력은 `I:\code\session_copies\<제목>_<세션ID>.md`

3. 결과 파일을 읽고, 사용자가 요청한 내용(요약/특정 구간/작업 재개 등)에 맞춰 처리한다.

DB(`~\.local\share\opencode\opencode.db`)는 읽기 전용으로만 열린다. 다른 세션의 내용을 아래 세션에 그대로 길게 인용하지 말고 필요한 부분만 발췌해 전달한다.
