---
name: tech-lookup
description: 풀려는 주제·문제를 받아 vault에 쌓인 기술·모델 카드에서 후보를 고르고, 근거 상태와 한계를 함께 보여준 뒤 주제 카드(TOPIC)·아이디어·기획서 초안으로 이어 준다. 읽기 전용 조회. "이 주제에 쓸 기술 찾아줘", "후보 기술 정리", "효과 가설 세워줘", "기획서 근거 모아줘", "tech lookup" 요청 시 사용.
---

# tech-lookup — vault에서 후보 기술을 찾아 주제·가설로 연결

vault에 쌓인 자료만으로 후보를 고른다. 어느 프로젝트 폴더에서 실행해도 되며, vault는 `.structure.json`의 `vault` 또는 `SKIT_VAULT`로 찾는다(`skit.py where`로 확인).

## 절차

1. **주제를 한 문장으로 확인한다**: 누가 어떤 환경에서 무엇을 못하는가, 현재 대안(베이스라인)은 무엇인가. 모호하면 한 번만 묻는다.
2. vault의 `AGENTS.md`, `01_technology/INDEX.md`, `02_prior_art/INDEX.md`, `08_topics/INDEX.md`, `10_costs/PRICING.csv`를 읽고, 관련 카드를 열어 근거·한계 섹션까지 확인한다. 이미 같은 주제의 `TOPIC-###`가 있으면 새로 만들지 않고 그 문서를 갱신하자고 제안한다.
3. 후보를 표로 보여 준다: **후보 / 종류(BIO·INSPIRED·ROUTING·MODEL) / 적용 방식 / 근거 `[S-###]` / 근거 상태 / 한계 / 카드의 확인일.**
4. **vault에 없는 후보**는 따로 "vault 밖 후보"로 분리해 `UNKNOWN`·`needs-verification`으로 표시한다. 출처를 새로 확인해 등록(`tech-research` → `source-add`)하기 전에는 `VERIFIED`·`REPORTED`로 쓰지 않는다. 내가 아는 모델의 성능·가격을 근거인 것처럼 쓰지 않는다.
5. **효과 가설을 제안한다**: 각 가설에 기술 조합, 기대 효과, **측정 지표, 비교 베이스라인, 반증 조건**을 모두 채운다. 하나라도 채울 수 없으면 가설로 올리지 않고 "정의 필요"로 남긴다. 모든 가설은 `HYPOTHESIS`다.
6. 비용이 관련되면 `10_costs/PRICING.csv`의 최신 스냅샷 날짜와 확인일을 함께 적는다. 30일이 지났으면 `recheck-needed`로 표시한다. 필요하면 `api-cost`의 `cost-calc` 출력을 인용한다(직접 계산하지 않는다).
7. 사용자가 원하면 `add-doc topic`으로 `TOPIC-###` 초안을 만든다. 이 단계에서만 파일이 생긴다. 이후 `IDEA`·`EXPERIMENT` 승격이나 `proposal` 작성은 별도 요청으로 받는다.

## 하지 않는 것

- CL1 등 특정 기술이 RAG/LLM을 개선했다고 단정하기.
- BIO와 INSPIRED 혼용, 근거 없는 수치·출처 생성.
- 범위 확장: 최소 구현 범위 / 나중에 / 이번에 제외를 구분해 제안하고, 무리하게 키우지 않는다.

## 출력 끝에 붙일 것

참조한 vault 파일 목록(경로), 근거로 쓴 `[S-###]`, 확인일이 오래된 항목, `UNKNOWN`으로 남은 항목.
