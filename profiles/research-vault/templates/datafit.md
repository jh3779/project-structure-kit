---
type: datafit
requires: [필요 데이터, 후보 비교, 충분성, 제약, 결론|판단]
requires_text: [DS-, 근거 상태|evidence]
---
# {{id}} | {{title}}

- 작성일: {{date}}
- 확인일: {{date}}
- 연결: `TOPIC-###`, 가설 `H-ID`, `IDEA-###`, `EXPERIMENT-###`
- 상태: DRAFT / REVIEW / FINAL

## 필요 데이터 (가설에서 도출)
- 측정 지표:
- 비교 베이스라인:
- 입력 형식과 정답/근거 라벨:
- 분할(train / validation / test, 환경 변화 세트):
- 필요 표본 수와 산정 근거: (측정 전 가정이면 `HYPOTHESIS`)

## 후보 비교
| DS-ID | 이름 | 접근 | 라이선스·상업 이용 | 규모(n) | 갱신 주기 | 사람·생체 데이터 | 확인 수준(probed) | 근거 상태 | 적합도 |
|---|---|---|---|---|---|---|---|---|---|
| DS-XXX | | OPEN / KEY / PAID / RESTRICTED | | | | YES / NO / UNKNOWN | NONE / META / SAMPLE | VERIFIED / REPORTED / UNKNOWN | FIT / PARTIAL / UNFIT / UNKNOWN |

> 표는 `datasource-summary --topic <주제>` 출력을 근거로 채운다. 값을 지어내지 않는다.

## 충분성 판단
- 후보 소스 수(유효한 것만):
- 규모가 필요 표본 수를 넘는가(근거):
- 라벨·분할이 필요 데이터 정의를 만족하는가:
- 품질·편향·누락 점검(**실제로 확인한 것만**):
- 서로 다른 소스를 짝지어야 하는가(예: 센서 로그와 매뉴얼)와 그 가능성:

## 제약과 위험
- 라이선스·이용약관:
- 개인정보·사람·생체 데이터 여부:
- 비용·쿼터(유료면 [PRICING.csv](../10_costs/PRICING.csv) 스냅샷 링크):
- 재현성(버전·접근일·스냅샷):

## 결론
FIT / PARTIAL / UNFIT / UNKNOWN — 이유:
- 다음 행동(추가 조사, 가설 수정, 보류):
