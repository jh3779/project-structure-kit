# Costs — API 가격 스냅샷과 비용·효율 분석

| 구성 | 내용 |
|---|---|
| [PRICING.csv](PRICING.csv) | 모델·API 가격 스냅샷. **행 추가만 하고 덮어쓰지 않는다.** |
| `COST-###_*.md` | 시나리오별 비용·효율 분석 ([템플릿](../05_templates/cost.md)) |

## 규칙
- 단가는 **100만 토큰(MTok)당** 금액이다. 열 이름: `input_per_mtok`, `output_per_mtok`, `cached_input_per_mtok`.
- 모든 행에 `source_id`(`06_sources/SOURCES.md`에 등록된 `S-###`)와 `effective_date`(적용일), `checked_on`(확인일)이 있어야 한다.
- 가격을 기억에서 쓰지 않는다. 공식 가격 페이지를 확인한 값만 넣고, 확인하지 못했으면 행을 추가하지 않고 `needs-verification`으로 남긴다.
- 재확인 주기는 30일이다. 계산은 `cost-calc`로 하고 손계산하지 않는다.
- **단가 비교와 효율 비교를 구분한다.** 효율(성공 한 건당 비용)은 같은 과제에서 품질을 함께 측정하기 전까지 `HYPOTHESIS`다.
- API 키·계정 ID·청구서 같은 결제·식별 정보는 넣지 않는다.
