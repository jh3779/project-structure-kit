---
name: add-doc
description: 프로필의 템플릿으로 새 문서(아이디어·실험·결정·선행연구 등)를 만들고 IDEA-003처럼 다음 번호를 자동으로 부여한다. "새 아이디어 문서", "ADR 추가", "실험 문서 만들어줘", "add doc" 요청 시 사용.
---

# add-doc — 템플릿으로 문서 생성

CLI: `python3 "${CLAUDE_PLUGIN_ROOT}/scripts/skit.py"`

## 절차

1. 대상 프로젝트 루트에 `.structure.json`이 있는지 확인한다. 없으면 `--profile <name>`을 준다(프로필을 모르면 `scaffold` 스킬의 `profiles` 단계로).
2. 문서 유형과 제목을 확정한다. 유형은 프로필의 `doc_types` 키(game-project: `canonical`, `tech-design`, `system-design`, `ui-spec`, `handoff`, `meeting`, `qa-plan` — `handoff`·`meeting`은 파일명에 작성일이 자동으로 붙는다. research-vault: `tech`, `prior-art`, `idea`, `experiment`, `decision`, `topic`, `proposal`, `cost`, `datafit`).
   - `topic`: 주제별 후보 기술·모델과 효과 가설 / `proposal`: 근거를 갖춘 기획서 / `cost`: 비용·효율 분석(가격은 `api-cost` 스킬 참조) / `datafit`: 데이터 소스 적합성 평가(`data-survey` 스킬 참조).
3. 실행: `skit.py add-doc <type> --title "<제목>" [--slug SLUG] [--dest <dir>]`
   - 번호는 해당 폴더의 기존 파일 최대값 + 1. 폴더만 보고 정하므로 번호 파일을 따로 두지 않는다.
   - slug는 제목에서 만든다(research-vault: `UPPER_SNAKE`). 마음에 안 들면 `--slug`로 지정.
4. 생성된 문서를 열어 템플릿 자리(`S-XXX`, 빈 항목)를 채운다. **채우지 않은 항목을 근거인 것처럼 쓰지 않는다.**
5. INDEX 같은 목록 문서는 자동 갱신되지 않는다. 필요하면 해당 INDEX에 행을 추가한다.

## 동작 규칙

- 이미 존재하는 경로는 덮어쓰지 않고 오류로 끝낸다.
- 생성 경로가 프로젝트 폴더 밖으로 나가면 거부된다.
- 템플릿의 frontmatter(`type`, `requires`)는 생성 문서에 복사되지 않는다. `requires`는 `check`가 읽는다.
