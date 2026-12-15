# Changelog

## Unreleased
- `game-project` 프로필에 lefthook 스켈레톤 추가: `lefthook.yml`, `scripts/check-{branch,commit-msg,docs-structure}.sh`. 훅은 Conventional Commits 형식, main 직접 push 차단, 브랜치명 규칙, `skit.py check`(키트가 없으면 건너뜀)를 검사한다. `CONTRIBUTING.md`에 §0 훅 설정 안내를 추가.
- 공개 마켓플레이스 등록(`.claude-plugin/marketplace.json`): `claude plugin marketplace add jh3779/project-structure-kit`.
- 프로필 `game-project` 추가: 실제 게임 프로젝트 저장소의 `docs/` 구조에서 추출한 게임 프로젝트 문서·협업 구조(번호 폴더 00~07·TEAM·99_archive, `docs/README.md`·`07_art/README.md`·`CONTRIBUTING.md`·역할별 PR 템플릿 스켈레톤, 문서 유형 7종).
- 경로 자리표시자 `{date}` 추가(`add-doc`은 작성일로 채우고, `check`는 `YYYY-MM-DD`로 매칭). 기존 프로필 동작은 그대로.

## v0.3.1 — 2026-10-18
- `datasource-add`: 같은 날짜의 내용이 다른 스냅샷은 최신 행이 대체(이력 보존), 완전히 같은 행만 거부. 같은 날 정정을 가능하게 함.

## v0.3.0 — 2026-10-18
- 데이터 소스 조사 준비: `datasource-add`(스냅샷 추가, 정직성 규칙 강제), `datasource-summary`(주제별 소스 수·적합도·규모 요약, `--need-n` 비교), `recheck-scan`에 데이터 소스(90일) 추가.
- 문서 유형 `datafit`(`11_datasources/FIT-###`), 폴더·레지스트리 `11_datasources/`, 스킬 `data-survey`.
- `source-touch --append-note`와 확인 수준 규약(`full-text`/`full-page`/`abstract-only`/`metadata-only`/`UNVERIFIED`).

## v0.2.0 — 2026-10-18
- 문서 유형 추가: `tech`, `topic`, `proposal`, `cost` (+ 폴더 `08_topics`, `09_proposals`, `10_costs`, `01_technology/INDEX.md`).
- CLI: `source-add`, `source-touch`, `recheck-scan`, `pricing-add`, `cost-calc`, `where`. 공통 로직을 `skit_common.py`로 분리.
- 스킬 5종: source-add, recheck-scan, api-cost, tech-research, tech-lookup.
- `.structure.json`의 `vault` 키(다른 프로젝트에서 vault 데이터 사용), 템플릿 `requires_text`, 프로필 `require_date`(확인일 WARN).
- 스켈레톤의 AGENTS.md·RESEARCH_RULES.md를 vault v0.2.0과 동기화(주제 누적, 가설 3요건, 가격 스냅샷, 가격 30일 재확인).

## v0.1.0 — 2026-10-18
- 플러그인 뼈대(`.claude-plugin/plugin.json`)와 CLI(`scripts/skit.py`: profiles, scaffold, add-doc, check, profile-from).
- 스킬 4종: scaffold, add-doc, structure-check, profile-from.
- 내장 프로필 research-vault (실제 연구 저장소 구조에서 추출).
- 프로젝트별 덮어쓰기: `.structure.json`의 `paths`, `templates_dir`.
