---
name: api-cost
description: AI 모델·API 가격을 날짜별 스냅샷으로 PRICING.csv에 기록(pricing-add)하고, 토큰 수와 단가로 비용을 계산·비교(cost-calc)한다. "API 가격 기록", "모델 단가 추가", "비용 계산", "모델 비용 비교", "비용 대비 효율" 요청 시 사용. 가격을 기억에서 쓰지 않는다.
---

# api-cost — 가격 스냅샷과 비용 계산

CLI: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/skit.py"` — 데이터는 vault의 `10_costs/PRICING.csv`.

## 가격 기록: `pricing-add`

```
skit.py pricing-add --provider <공급자> --model <모델ID> \
  --input-per-mtok <100만 토큰당 입력가> --output-per-mtok <100만 토큰당 출력가> \
  [--cached-input-per-mtok ..] [--batch-discount-pct ..] [--currency USD] [--context-window <정수>] \
  --source-id S-### --effective-date YYYY-MM-DD [--checked-on YYYY-MM-DD] [--notes ".."] [--dry-run]
```

### 반드시 지킬 것
1. **가격은 공식 가격 페이지를 실제로 열어 확인한 값만 쓴다.** 기억·추정·2차 요약 글의 숫자는 쓰지 않는다. 확인할 수 없으면(네트워크 없음 등) 행을 추가하지 않고 `needs-verification`으로 보고한다.
2. 그 가격 페이지를 `source-add`로 먼저 등록해 `S-###`를 받는다(`--type OFFICIAL_DOC`). 등록되지 않은 ID는 거부된다.
3. **행은 추가만 한다.** 가격이 바뀌면 새 `--effective-date`로 새 행을 추가한다. 같은 (공급자, 모델, 적용일) 행은 거부된다. 기존 행을 직접 수정하지 않는다.
4. 단가 단위는 **100만 토큰당**이다. 페이지가 1K 토큰당이나 다른 단위면 환산 과정을 `--notes`에 적는다.
5. API 키·계정 ID·청구서 정보는 어디에도 넣지 않는다.

## 비용 계산: `cost-calc`

```
skit.py cost-calc --model <공급자:모델> [--model ...] --in-tokens N --out-tokens N \
  [--cached-in-tokens N] [--requests R] [--success-rate 0.8] [--as-of YYYY-MM-DD]
```

- `--in-tokens`는 요청당 **캐시 미적중** 입력, `--cached-in-tokens`는 캐시 적중 입력이다.
- 계산은 Decimal로 하며 식과 적용 스냅샷(적용일·확인일·출처)을 출력한다. **손계산하지 말고 출력을 그대로 COST 문서에 붙인다.**
- 가격 확인일이 30일을 넘었으면 `recheck-needed` 경고가 나온다. 경고를 숨기지 않는다.
- `--success-rate`는 사용자가 준 **가정값**이다. 측정값처럼 쓰지 않는다.

## 해석 규칙

- 출력은 **단가 기반 계산**이다. 같은 과제에서 품질 지표를 함께 측정하지 않았다면 "효율이 더 좋다"고 결론 내리지 않고 `HYPOTHESIS`로 표시한다.
- 통화가 다르면 합산·비교하지 않는다(경고가 나온다).
- 효율을 말하려면 vault의 `04_validation/RESULTS_TEMPLATE.md` 형식의 실험(정답 지표, Recall@k, p95, 질문당 비용)이 필요하다.
