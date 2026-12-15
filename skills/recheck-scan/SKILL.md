---
name: recheck-scan
description: 확인일이 기준을 넘은 출처(공식 문서·제조사 주장·저장소 등 변하는 유형 90일)와 API 가격 스냅샷(30일)을 찾아 재확인 대상 목록을 만든다. 읽기 전용. "재확인 대상", "낡은 자료 찾기", "가격 갱신 필요한 것", "recheck", "신선도 점검" 요청 시 사용.
---

# recheck-scan — 재확인 대상 탐지 (읽기 전용)

CLI: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/skit.py" recheck-scan [--days N] [--pricing-days N] [--strict] [--dest <dir>]`

## 동작

- `references.csv`의 `last_checked`가 기준일을 넘은 출처를 `[recheck-needed]`로 나열한다.
- 대상 유형은 프로필의 `volatile_source_types`(OFFICIAL_DOC, VENDOR_CLAIM, OFFICIAL_NEWS, REPOSITORY). 논문(PEER_REVIEWED, PREPRINT)은 내용이 바뀌는 사양이 아니라서 대상이 아니다.
- 가격은 모델별 **가장 최근 스냅샷의 `checked_on`** 으로 판단한다(기준 30일).
- 데이터 소스(`11_datasources/DATASOURCES.csv`)도 소스별 최신 스냅샷의 `checked_on`으로 판단한다(기준 90일, `--datasource-days`로 조정). `DATASOURCE`로 표시된다.
- `--strict`면 대상이 있을 때 종료 코드 1.

## 보고 방식

1. 목록을 오래된 순으로 그대로 보고한다(ID, 제목, 경과일, 기준일).
2. 재확인은 이 스킬이 하지 않는다. 사용자가 원하면 `tech-research` 스킬의 재검증 절차로 넘기고, 확인된 항목만 `source-touch` / `pricing-add`로 갱신한다.
3. **이 스캔은 날짜만 본다.** "아직 낡지 않았다"가 "내용이 맞다"는 뜻은 아니라고 덧붙인다.
