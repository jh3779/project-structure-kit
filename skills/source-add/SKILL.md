---
name: source-add
description: 조사한 출처를 SOURCES.md·references.csv·references.bib 세 파일에 같은 S-### ID로 한 번에 등록하고, 재확인한 출처의 확인일을 갱신한다. "출처 추가", "논문 등록", "S-### 등록", "출처 재확인 날짜 갱신", "source add" 요청 시 사용. 출처를 새로 만들거나 URL을 지어내지 않는다.
---

# source-add — 출처 등록·확인일 갱신

CLI: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/skit.py"`
데이터는 vault에 기록된다. `--dest`를 주지 않으면 현재 폴더의 `.structure.json`에 적힌 `vault`를, 그것도 없으면 현재 폴더를 쓴다. 어디를 쓰는지는 `skit.py where`로 확인한다.

## 등록: `source-add`

```
skit.py source-add --title "<자료 제목>" --url "<URL>" --type <TYPE> \
  --date "<발표/자료 시기>" --purpose "<참고 목적>" [--summary ...] [--validation ...] [--checked YYYY-MM-DD] [--bibkey KEY] [--dry-run]
```

- `--type`: `PEER_REVIEWED` `PREPRINT` `OFFICIAL_DOC` `VENDOR_CLAIM` `OFFICIAL_NEWS` `REPOSITORY` 중 하나. 동료심사 여부, 제조사 주장, 코드 저장소를 하나로 합치지 않는다.
- ID(`S-###`)는 자동 부여된다. 같은 URL이 이미 있으면 거부하고 기존 ID를 알려 준다.
- **먼저 `--dry-run`** 으로 삽입될 행을 보여 주고, 사용자가 맞다고 하면 실제 등록한다.
- 세 파일의 ID가 어긋나 있으면 등록을 거부한다. 먼저 어긋남을 사용자에게 보고하고 맞춘 뒤 진행한다.
- 인코딩은 보존된다(CSV의 BOM·CRLF). 표 뒤의 설명 bullet은 건드리지 않는다.

## 입력값 규칙 (가장 중요)

- **제목·URL·날짜는 실제로 열어 확인한 1차 자료에서만 가져온다.** 기억이나 추정으로 URL·DOI·저자를 만들어 넣지 않는다. 확인하지 못했으면 등록하지 않고 `needs-verification`으로 사용자에게 알린다.
- `--checked`는 **내가 그 자료를 실제로 연 날**이다. 오래전 날짜를 임의로 넣지 않는다.
- `--validation`은 기본값이 "독립 재현 주장 없음" 문구다. 실제로 재현이 확인된 경우가 아니면 바꾸지 않는다.

## 재확인: `source-touch`

```
skit.py source-touch S-001 S-002 [--date YYYY-MM-DD] [--append-note "Reverified YYYY-MM-DD: full-text|full-page|abstract-only|metadata-only|UNVERIFIED"] [--note "<교체 문구>"] [--dry-run]
```

`--append-note`는 기존 `availability_or_validation` 문구를 보존하고 뒤에 덧붙인다(권장). `--note`는 문구 전체를 교체하므로 기존 문구를 잃어도 되는지 확인하고 쓴다.

자료를 다시 열어 **내용이 그대로임을 확인한 뒤에만** 확인일(`last_checked`)을 갱신한다. 내용이 바뀌었으면 날짜만 올리지 말고 카드의 해당 서술을 먼저 사용자와 정리한다.

## 등록 후

- 카드·기술 문서 본문에 `[S-###]`를 달고 `확인일:`을 적는다. INDEX는 자동 갱신되지 않는다.
- 원문 전체 복제, PDF·이미지 저장은 하지 않는다(요약과 짧은 직접 인용만).
