---
name: data-survey
description: 가설을 검증할 데이터셋·API가 존재하는지, 몇 개나 있는지, 그 규모·라이선스·접근 조건으로 유의미하게 쓸 수 있는지 조사하고 레지스트리에 기록·요약한다. "사용할 수 있는 데이터셋 조사", "공개 API 조사", "데이터가 충분한지", "데이터 적합성 평가", "data survey" 요청 시 사용. 데이터 본문을 수집·저장하지 않고 메타데이터만 다룬다.
---

# data-survey — 데이터 소스 조사와 적합성 평가

CLI: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/skit.py"` — 데이터는 vault의 `11_datasources/`에 기록된다(`skit.py where`로 위치 확인).

핵심: **소스 수와 유의미성은 다른 질문이다.** 많아도 라벨·분할·라이선스가 안 맞으면 못 쓰고, 적어도 필요 조건을 만족하면 충분하다. 판단 기준은 가설에서 도출한다.

## 1. 필요 데이터를 먼저 정의한다 (조사 전)

조사 대상 가설(예: `TOPIC-###`의 `H-ID`, 또는 `EXPERIMENT-###`)에서 다음을 뽑아 사용자에게 한 번 확인받는다.
- 측정 지표와 비교 베이스라인
- 입력 형식, 정답/근거 라벨의 종류, 분할(train/validation/test, 환경 변화 세트)
- **필요 표본 수와 산정 근거** — 실험이 "데이터 확보 후 확정"이라 했다면 임시 가정값임을 밝히고 `HYPOTHESIS`로 둔다. 근거 없는 숫자를 만들지 않는다.
- 서로 다른 데이터를 짝지어야 하는지(예: 센서 시계열 + 매뉴얼 텍스트). 짝지음이 가능한지 자체가 조사 항목이다.

정의가 없으면 "충분한지"를 판단할 수 없으므로 조사에 들어가지 않는다.

## 2. 소스를 찾는다

- 카탈로그·저장소·학술 데이터 사이트·제공자의 공식 문서를 검색해 **후보 단서**를 모은다. 검색 결과나 블로그의 숫자는 단서일 뿐 근거가 아니다.
- 후보마다 제공자의 **공식 페이지를 직접 열어** 확인한다: 접근 방식(OPEN/KEY/PAID/RESTRICTED), 라이선스와 상업 이용 가능 여부, 규모(레코드 수), 기간, 갱신 주기, rate limit, 사람·생체 데이터 포함 여부, 개인정보 위험.
- 페이지가 막혀 열리지 않으면 같은 URL을 반복하지 않고 해당 항목을 `UNKNOWN`으로 둔다.

## 3. 조회는 최소한으로 한다 (반드시 지킬 것)

- 이용약관·robots·rate limit을 지킨다. 소스당 **메타데이터 조회나 소량 샘플**만 한다. 대량 수집·크롤링은 하지 않는다.
- **데이터 본문을 vault나 `.agent/`에 저장하지 않는다.** URL, 라이선스, 규모, 확인일 같은 메타데이터만 기록한다(AGENTS.md 8번).
- 계정 가입, API 키 발급, 유료 호출은 사용자 승인 후에만 한다. 키·토큰은 어디에도 적지 않는다. 유료면 `pricing-add`로 비용을 남긴다.
- **사람·생체 데이터**(환자·생리 신호·생체 실험 등)는 내려받지 않고 메타데이터만 기록한다. `FIT`로 기록할 수 없다(AGENTS.md 9번, 도구가 거부한다).

## 4. 레지스트리에 기록한다

각 소스의 문서 페이지를 먼저 `source-add`로 등록해 `S-###`를 받은 뒤:

```
skit.py datasource-add --name "<이름>" --provider "<제공자>" --kind DATASET|API|BENCHMARK|CORPUS \
  --url "<URL>" --source-id S-### --topic "TOPIC-001;IDEA-002" --modality text|timeseries|... \
  --access OPEN|KEY|PAID|RESTRICTED|UNKNOWN --license "<라이선스 또는 UNKNOWN>" --commercial-use YES|NO|UNKNOWN \
  --n-records <정수, 모르면 생략> --time-span ".." --update-freq ".." --rate-limit ".." \
  --human-or-bio YES|NO|UNKNOWN --pii-risk NONE|LOW|HIGH|UNKNOWN \
  --probed NONE|META|SAMPLE --verdict FIT|PARTIAL|UNFIT|UNKNOWN --evidence VERIFIED|REPORTED|UNKNOWN [--dry-run]
```

- **먼저 `--dry-run`**. 행은 **추가만** 한다. 같은 소스를 다시 확인하면 새 `--checked-on`으로 행을 추가한다. **같은 날짜에 내용이 다른 행**을 추가하면 최신 행이 이전 행을 대체하고(이전 행은 이력으로 보존), 내용이 완전히 같은 행은 거부된다. 새 사실로 정정할 때는 `--ds-id`를 지정해 같은 소스의 새 스냅샷을 추가한다.
- `--probed`: NONE=문서만 읽음, META=메타데이터·랜딩 조회, SAMPLE=소량 조회. `--evidence VERIFIED`는 `META`/`SAMPLE`일 때만 쓸 수 있다. 문서에 적힌 값은 `REPORTED`.
- `FIT`는 access·license·human_or_bio가 모두 확인됐을 때만, evidence가 `UNKNOWN`이 아닐 때만 가능하다(도구가 강제).
- `--verdict`는 **해당 주제(필요 데이터 정의)에 대한** 판단이다. 소스 자체의 품질 평가가 아니다.

## 5. 요약하고 평가한다

```
skit.py datasource-summary --topic TOPIC-001 [--need-n <필요 표본 수 가정값>]
```

- 고유 소스 수, 적합도·접근·근거 상태 분포, 소스별 n과 재확인 필요 여부가 나온다. `--need-n`은 입력한 가정값과 n을 비교만 한다.
- 출력 그대로 `add-doc datafit --title ".."`로 만든 `FIT-###` 문서의 후보 비교 표에 옮기고, **충분성 판단**(규모, 라벨·분할 충족, 짝지음 가능성, 실제 확인한 품질 점검)을 쓴다.
- 등록된 소스가 0건이면 "조사되지 않음"이지 "데이터가 없음"이 아니다. 둘을 구분해 보고한다.

## 보고 방식

열어서 확인한 URL, 등록한 `DS-###`, `UNKNOWN`으로 남은 항목과 이유, 결론(FIT/PARTIAL/UNFIT/UNKNOWN)과 근거를 짧게 보고한다. 결론이 `UNKNOWN`이면 무엇을 확인하면 판단할 수 있는지 적는다. 재확인은 `recheck-scan`(데이터 소스 90일)이 알려준다.
