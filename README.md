# project-structure-kit

프로필 단위로 프로젝트 폴더 구조·스켈레톤·문서 템플릿을 만들고, 번호를 붙여 문서를 추가하고, 구조 준수 여부를 점검하는 Claude Code 플러그인. 연구 지식 저장소(vault)를 위한 **출처 등록·재확인 탐지·API 가격 스냅샷·비용 계산** 도구와 조사 절차 스킬도 포함한다. 지식(연구 내용) 자체는 담지 않는다 — 구조와 도구만 담는다.

## 설치

```bash
claude plugin marketplace add jh3779/project-structure-kit
claude plugin install project-structure-kit@project-structure-kit
```

## 사용 (로컬)

```bash
git clone https://github.com/jh3779/project-structure-kit
claude --plugin-dir ./project-structure-kit   # 세션 단위로 로드
claude plugin validate ./project-structure-kit
```


## 스킬

| 스킬 | 역할 |
|---|---|
| `scaffold` | 프로필로 구조 생성 (기존 파일 덮어쓰지 않음, `--dry-run` 지원) |
| `add-doc` | 템플릿으로 문서 생성 + 다음 번호 자동 부여 |
| `structure-check` | 폴더·필수 파일·필수 섹션/문구·번호·확인일 점검 (읽기 전용) |
| `profile-from` | 기존 프로젝트 구조에서 프로필 뼈대 추출 |
| `source-add` | 출처를 SOURCES.md·references.csv·references.bib에 같은 ID로 등록, 확인일 갱신(`source-touch`) |
| `recheck-scan` | 확인일이 기준(출처 90일·가격 30일)을 넘은 항목 탐지 (읽기 전용) |
| `api-cost` | 가격 스냅샷 추가(`pricing-add`, 행 추가만) + 비용 계산(`cost-calc`) |
| `tech-research` | 1차 자료 조사 → 출처 등록 → 카드 작성 / 기존 출처 재검증 절차 |
| `data-survey` | 가설 검증에 쓸 데이터셋·API가 충분하고 유의미한지 조사 → 레지스트리 기록(`datasource-add`) → 주제별 요약(`datasource-summary`) → 적합성 평가 문서 |
| `tech-lookup` | 주제에 맞는 후보 기술을 vault에서 찾아 근거 상태와 함께 보여주고 가설·주제 카드로 연결 (읽기 전용) |

CLI 직접 사용: `python3 scripts/skit.py --help` (Python 3, 표준 라이브러리만).

## 프로필

```text
profiles/<name>/
├── profile.json   # dirs, required_files, templates_dir, slug_case, doc_types, sources, costs, recheck_days ...
├── skeleton/      # 그대로 복사할 파일 (*.tmpl 은 {{project_name}}, {{date}} 치환 후 .tmpl 제거)
└── templates/     # 문서 유형별 템플릿 (frontmatter: type, requires, requires_text)
```

탐색 순서(앞선 것이 이김): `$SKIT_PROFILES_DIR` → `~/.claude/structure-profiles/` → 플러그인 내장.

내장:

- **research-vault** — 연구 지식 저장소(00~11 폴더). 문서 유형: `tech`, `prior-art`, `idea`, `experiment`, `decision`, `topic`, `proposal`, `cost`, `datafit`.
- **game-project** — 게임 프로젝트 문서·협업 구조(실제 게임 프로젝트 저장소의 `docs/` 구조에서 추출). `docs/00_project-overview`~`07_art`·`TEAM`·`99_archive/{notion-originals,deprecated}`, `docs/README.md`(폴더 목적·읽기 순서·파일명 불변·우선순위 틀), `07_art/` 색인, `CONTRIBUTING.md`, 역할별 PR 템플릿(developer/designer), lefthook 훅(`commit-msg` 형식 검사 · `pre-push` main 직접 push 차단·브랜치명·`skit.py check`; 키트가 없으면 점검만 건너뜀). 문서 유형: `canonical`, `tech-design`, `system-design`, `ui-spec`, `handoff`, `meeting`, `qa-plan`. 엔진 코드 폴더와 `.agent/`는 만들지 않는다(`.agent/`는 toolbelt의 `handoff init`). 필수 섹션은 원본 프로젝트 문서에서 실제로 공통이던 `문서 정보` 하나뿐이다.

## 프로젝트별 설정 (`.structure.json`)

```json
{
  "profile": "research-vault",
  "vault": "~/Developer/my-research-vault",
  "paths": { "idea": "docs/ideas/IDEA-{nnn}_{slug}.md" },
  "templates_dir": ".structure/templates"
}
```

- `vault`: 출처·가격 데이터가 사는 저장소. 다른 프로젝트 폴더에서 `source-add`, `pricing-add`, `cost-calc`, `recheck-scan`을 실행하면 이 경로를 쓴다(`--dest`로 덮어쓸 수 있음). 환경변수 `SKIT_VAULT`로도 지정 가능. 확인은 `skit.py where`.
- `paths`: 문서 유형별 경로 덮어쓰기. `{nnn}`(자릿수만큼 0 채움), `{slug}`, `{date}`(작성일 YYYY-MM-DD) 사용. 디렉터리 부분에는 자리표시자 불가.
- 템플릿 우선순위: 프로젝트 `templates_dir` → 프로필 내장 `templates/`.
- 경로는 대상 폴더 밖으로 나갈 수 없다.

## 점검 규칙

- `requires: [문제, 가설, 범위|스코프]` — 문서가 가져야 할 **최소 헤딩**. 항목 문구가 헤딩에 포함되면 통과, `A|B`는 하나만 맞아도 통과. 쉼표는 구분자라 항목에 쓸 수 없다.
- `requires_text: [...]` — 헤딩이 아니라 본문 어디든 문구가 있으면 통과(표의 열 이름 등).
- 프로필의 `require_date: true` 문서 유형은 `확인일: YYYY-MM-DD` 표기가 없으면 WARN.
- 템플릿 본문 전체를 요건으로 쓰지 않는다.

## 출처·비용 데이터

- 출처 등록은 세 파일 동기화 + 중복 URL 거부 + ID 불일치 시 중단. CSV의 BOM·CRLF를 보존하고 SOURCES.md 표의 마지막 행 뒤에 삽입한다.
- 가격은 `10_costs/PRICING.csv`에 날짜별 스냅샷으로 **추가만** 한다. 모든 행에 `source_id`, `effective_date`, `checked_on`이 필요하고 등록되지 않은 출처 ID는 거부된다. 단가는 100만 토큰당.
- `cost-calc`는 Decimal로 계산하고 식과 적용 스냅샷을 출력한다. 효율은 품질 측정 전까지 `HYPOTHESIS`.
- 데이터 소스는 `11_datasources/DATASOURCES.csv`에 스냅샷으로 **추가만** 한다(재확인 90일, 같은 날짜의 내용이 다른 행은 최신 행이 대체하고 이력은 보존). 도구가 정직성 규칙을 강제한다: 사람·생체 데이터와 개인정보 위험 HIGH는 `FIT` 불가, `FIT`는 접근·라이선스·사람/생체 여부가 확인돼야 가능, `evidence=VERIFIED`는 직접 조회(`probed=META|SAMPLE`)했을 때만. 데이터 본문은 저장하지 않고 메타데이터만 기록한다. `datasource-summary`는 소스 수·적합도·규모를 보여주되 `n`을 합산하지 않는다.
- 테스트용: 환경변수 `SKIT_TODAY=YYYY-MM-DD`로 "오늘"을 고정할 수 있다.

## 범위

- 이번 버전: 프로필 2개(research-vault, game-project), 스킬 10개.
- 나중에: 앱/게임/데스크톱/웹 프로필, INDEX 자동 갱신, 인용 개수·증거 라벨 본문 검사, 마켓플레이스 등록.
- 제외: 연구 내용·출처 데이터 보관(vault의 몫), 벡터 DB·자동 수집.
