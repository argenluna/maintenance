---
name: mk-cover
description: 검증·마스터를 마친 mp3에 앨범 커버·아티스트·가사 메타데이터를 넣는 스킬. "커버 넣어", "앨범커버", "가사 넣어", "태그 정리", "mk cover" 요청에 로드. 체인: unmix→RVC→effect→mix→effect-verification→supplement→검증→게이트→master-volume→I:\completesong 저장→**mk-cover(이 스킬)**.
metadata:
  opencode/slash: "true"
---

# 커버·태그·가사 삽입 (mk-cover)

2026-11-25 등록. 실행 코드: `I:\code\haruharu\unmixer\mk_cover.py`
상세 기록: `커버-태깅.md`

## ⚠️ 체인 위치 (반드시 마지막)

```
unmix → RVC → effect → mix → effect-verification 1차 → supplement-effect
 → effect-verification 2차 → safety gate → master-volume
 → I:\Becomp song\<곡이름>.mp3 저장(신규) → mk-cover(이 스킬)
```

- ⭐ 2026-11-28 경로 변경: 신규 작업은 `I:\Becomp song`, 기존 29곡·대기 4곡은
  `I:\completesong` 보관. 스킬은 인자로 받은 mp3 파일만 태깅하므로 경로를 바꿔도 동작한다.

- **master-volume 이후에만** 태깅한다. 태그 작업은 오디오 데이터를 건드리지 않지만,
  마스터 전에 하면 재인코딩 과정에서 태그가 유실될 수 있다.
- 제목(TIT2)은 **기존 파일명/기존 태그를 그대로 유지**한다.
- 가수(TPE1)는 `LUN`으로 통일한다.
- 커버(APIC)는 곡별 `_covers\<파일명>.png` → 공통 `_covers\cover.png`(1200×1200 업스케일)
  → `H:\cover.png` 순으로 우선. 플레이어 표시 문제는 커버 1200×1200 업스케일로 해결.
- 가사(USLT)는 **각 곡의 실제 가사**를 넣는다. **`lang="kor"`**, ID3 **v2.3** 저장.
  ⚠️ 실제 코드(`mk_cover.py`) 실측: v2.4에서는 USLT/APIC를 안 읽는 플레이어가 많고,
  v2.3이면 `lang='kor'`도 정상 표시된다. (예전 문서의 `lang=eng`는 폐기)

## 핵심 명령

```powershell
cd I:\code\haruharu\unmixer

# completesong 전체 (기본)
python mk_cover.py

# 지정 파일만
python mk_cover.py "I:\completesong\Sixth Sense.mp3"

# 드라이런 (쓰지 않고 태그만 출력)
python mk_cover.py --dry-run
```

## 동작

1. `I:\completesong\*.mp3` 전부 또는 지정 파일을 순회.
2. `mutagen.mp3.MP3`으로 태그 로드.
3. `TIT2` = 기존 값 유지 (없으면 파일명에서 확장자 제거).
4. `TPE1 = LUN`, `TPE2 = LUN` (album artist).
5. `APIC` = `_covers\<파일명>.png` → `_covers\cover.png` → `H:\cover.png` 순으로 우선 (image/png, type 3 front cover). 기존 APIC는 교체.
6. `USLT` = `_lyrics\<파일명>.txt` 또는 `_lyrics\<제목>.txt`가 있으면 그 내용, 없으면 스킵 (`fetch_lyrics.py`는 `--duration`·한글 가중치로 동명 타곡 오매칭을 차단).
7. **`ID3v2.3`** 저장. **오디오 프레임은 재인코딩하지 않는다.**

## 검증

```powershell
python -c "from mutagen.mp3 import MP3; from mutagen.id3 import ID3; m=ID3(r'I:\Becomp song\홀씨.mp3'); print(m['TIT2'].text, m['TPE1'].text, len(m.getall('APIC')), bool(m.getall('USLT')))"
```

## 규칙

- 곡마다 제목이 다르므로 제목을 덮어쓰지 않는다. `LUN`은 가수만.
- 커버는 한 장 재사용. 곡별 다른 커버가 생기면 `<곡>.png`를 `_covers\`에 두고 우선.
- 가사는 파일마다 다르므로 `_lyrics\`에 곡명별 txt로 관리한다. 자동 전사/웹 수집 결과는
  한글 포함 여부·원곡 길이·전사 대조로 확인한 뒤 txt에 넣는다 (오가사 방지).
- 태깅 후 `master_unify_v3.py`를 다시 돌리면 태그가 날아간다. 순서 유지.
